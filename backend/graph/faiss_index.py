"""
FAISS vector index for efficient k-nearest-neighbor search in 384-dimensional embedding space.

This module provides:
- FAISS IndexFlatL2 initialization for 384-dimensional vectors
- Adding embeddings to the index with UUID mapping
- k-NN spatial queries
- Index persistence (save/load from disk)
- Index rebuild and corruption detection
"""
import logging
import os
import pickle
from pathlib import Path
from typing import List, Optional, Tuple, Dict
import uuid

import faiss
import numpy as np

logger = logging.getLogger(__name__)


class FAISSIndex:
    """
    FAISS vector index manager for semantic search in embedding space.

    Uses IndexFlatL2 for exact L2 (Euclidean) distance search.
    Maintains a mapping from FAISS internal indices to memory UUIDs.
    """

    EMBEDDING_DIM = 384  # sentence-transformers all-MiniLM-L6-v2 dimension (corrected)
    DEFAULT_INDEX_DIR = "data/faiss"
    INDEX_FILE = "index.faiss"
    MAPPING_FILE = "id_mapping.pkl"

    def __init__(self, index_dir: Optional[str] = None):
        """
        Initialize FAISS index manager.

        Args:
            index_dir: Directory to store index files (default: data/faiss/)
        """
        self.index_dir = Path(index_dir or self.DEFAULT_INDEX_DIR)
        self.index_path = self.index_dir / self.INDEX_FILE
        self.mapping_path = self.index_dir / self.MAPPING_FILE

        # FAISS index
        self.index: Optional[faiss.IndexFlatL2] = None

        # Bidirectional mapping between FAISS indices and memory UUIDs
        self.idx_to_uuid: Dict[int, uuid.UUID] = {}  # FAISS index -> UUID
        self.uuid_to_idx: Dict[uuid.UUID, int] = {}  # UUID -> FAISS index

        # Track next available index position
        self.next_idx = 0

        # Initialize or load index
        self._initialize()

    def _initialize(self):
        """Initialize or load existing index from disk."""
        # Create directory if it doesn't exist
        self.index_dir.mkdir(parents=True, exist_ok=True)

        # Try to load existing index
        if self.index_path.exists() and self.mapping_path.exists():
            try:
                self._load_from_disk()
                logger.info(f"Loaded FAISS index with {self.index.ntotal} vectors")
                return
            except Exception as e:
                logger.error(f"Failed to load index from disk: {e}")
                logger.info("Creating new index...")

        # Create new index
        self._create_new_index()
        logger.info(f"Created new FAISS index for {self.EMBEDDING_DIM}-dimensional vectors")

    def _create_new_index(self):
        """Create a new empty FAISS index."""
        self.index = faiss.IndexFlatL2(self.EMBEDDING_DIM)
        self.idx_to_uuid = {}
        self.uuid_to_idx = {}
        self.next_idx = 0

    def _load_from_disk(self):
        """Load index and mapping from disk."""
        # Load FAISS index
        self.index = faiss.read_index(str(self.index_path))

        # Verify dimension
        if self.index.d != self.EMBEDDING_DIM:
            raise ValueError(
                f"Index dimension mismatch: expected {self.EMBEDDING_DIM}, got {self.index.d}"
            )

        # Load UUID mapping
        with open(self.mapping_path, 'rb') as f:
            mapping_data = pickle.load(f)
            self.idx_to_uuid = mapping_data['idx_to_uuid']
            self.uuid_to_idx = mapping_data['uuid_to_idx']
            self.next_idx = mapping_data['next_idx']

        # Verify consistency
        if self.index.ntotal != len(self.idx_to_uuid):
            raise ValueError(
                f"Index size mismatch: FAISS has {self.index.ntotal} vectors "
                f"but mapping has {len(self.idx_to_uuid)} entries"
            )

    def save_to_disk(self):
        """Persist index and mapping to disk."""
        try:
            # Save FAISS index
            faiss.write_index(self.index, str(self.index_path))

            # Save UUID mapping
            mapping_data = {
                'idx_to_uuid': self.idx_to_uuid,
                'uuid_to_idx': self.uuid_to_idx,
                'next_idx': self.next_idx
            }
            with open(self.mapping_path, 'wb') as f:
                pickle.dump(mapping_data, f)

            logger.debug(f"Saved FAISS index with {self.index.ntotal} vectors to {self.index_path}")

        except Exception as e:
            logger.error(f"Failed to save index to disk: {e}")
            raise

    def add_embedding(self, memory_id: uuid.UUID, embedding: np.ndarray) -> bool:
        """
        Add a memory embedding to the FAISS index.

        Args:
            memory_id: UUID of the memory
            embedding: 384-dimensional embedding vector

        Returns:
            True if successfully added, False otherwise
        """
        if embedding is None:
            logger.warning(f"Cannot add None embedding for memory {memory_id}")
            return False

        # Validate embedding
        if not isinstance(embedding, np.ndarray):
            logger.warning(f"Embedding must be numpy array, got {type(embedding)}")
            return False

        if embedding.shape[0] != self.EMBEDDING_DIM:
            logger.error(
                f"Embedding dimension mismatch: expected {self.EMBEDDING_DIM}, "
                f"got {embedding.shape[0]}"
            )
            return False

        # Check if memory already exists
        if memory_id in self.uuid_to_idx:
            logger.warning(f"Memory {memory_id} already in index, skipping")
            return False

        try:
            # Reshape to 2D array for FAISS (1 vector)
            vector = embedding.reshape(1, -1).astype(np.float32)

            # Add to FAISS index
            self.index.add(vector)

            # Update mapping
            faiss_idx = self.next_idx
            self.idx_to_uuid[faiss_idx] = memory_id
            self.uuid_to_idx[memory_id] = faiss_idx
            self.next_idx += 1

            logger.debug(f"Added embedding for memory {memory_id} at index {faiss_idx}")

            # Persist to disk
            self.save_to_disk()

            return True

        except Exception as e:
            logger.error(f"Failed to add embedding for memory {memory_id}: {e}")
            return False

    def k_nearest_neighbors(
        self,
        query_vector: np.ndarray,
        k: int = 50,
        exclude_ids: Optional[List[uuid.UUID]] = None
    ) -> List[Tuple[uuid.UUID, float]]:
        """
        Find k-nearest neighbors for a query vector.

        Args:
            query_vector: 384-dimensional query embedding
            k: Number of neighbors to return
            exclude_ids: Optional list of memory UUIDs to exclude from results

        Returns:
            List of (memory_id, distance) tuples, sorted by distance (closest first)
        """
        if self.index.ntotal == 0:
            logger.warning("Cannot query empty index")
            return []

        # Validate query vector
        if query_vector is None or not isinstance(query_vector, np.ndarray):
            logger.error("Query vector must be a numpy array")
            return []

        if query_vector.shape[0] != self.EMBEDDING_DIM:
            logger.error(
                f"Query vector dimension mismatch: expected {self.EMBEDDING_DIM}, "
                f"got {query_vector.shape[0]}"
            )
            return []

        try:
            # Limit k to available vectors
            k = min(k, self.index.ntotal)

            # If we need to exclude IDs, query more results
            query_k = k * 3 if exclude_ids else k
            query_k = min(query_k, self.index.ntotal)

            # Reshape to 2D array for FAISS
            query = query_vector.reshape(1, -1).astype(np.float32)

            # Search
            distances, indices = self.index.search(query, query_k)

            # Convert to list of (memory_id, distance) tuples
            results = []
            exclude_set = set(exclude_ids) if exclude_ids else set()

            for idx, dist in zip(indices[0], distances[0]):
                # Map FAISS index to UUID
                if idx in self.idx_to_uuid:
                    memory_id = self.idx_to_uuid[idx]

                    # Skip excluded IDs
                    if memory_id in exclude_set:
                        continue

                    results.append((memory_id, float(dist)))

                    # Stop when we have k results
                    if len(results) >= k:
                        break

            logger.debug(f"Found {len(results)} neighbors (k={k})")
            return results

        except Exception as e:
            logger.error(f"Failed to query k-NN: {e}")
            return []

    def get_embedding_by_id(self, memory_id: uuid.UUID) -> Optional[np.ndarray]:
        """
        Retrieve the embedding for a specific memory.

        Args:
            memory_id: UUID of the memory

        Returns:
            384-dimensional embedding vector, or None if not found
        """
        if memory_id not in self.uuid_to_idx:
            logger.warning(f"Memory {memory_id} not found in index")
            return None

        try:
            faiss_idx = self.uuid_to_idx[memory_id]

            # Reconstruct vector from index
            vector = self.index.reconstruct(int(faiss_idx))

            return vector

        except Exception as e:
            logger.error(f"Failed to retrieve embedding for {memory_id}: {e}")
            return None

    def remove_embedding(self, memory_id: uuid.UUID) -> bool:
        """
        Remove a memory embedding from the index.

        Note: FAISS IndexFlatL2 doesn't support efficient removal.
        This requires rebuilding the entire index.

        Args:
            memory_id: UUID of the memory to remove

        Returns:
            True if successfully removed, False otherwise
        """
        if memory_id not in self.uuid_to_idx:
            logger.warning(f"Memory {memory_id} not in index")
            return False

        logger.warning(
            "Removing from IndexFlatL2 requires rebuild. "
            "Consider using remove_multiple for batch operations."
        )
        return self.remove_multiple([memory_id])

    def remove_multiple(self, memory_ids: List[uuid.UUID]) -> bool:
        """
        Remove multiple embeddings by rebuilding the index.

        Args:
            memory_ids: List of memory UUIDs to remove

        Returns:
            True if successfully removed, False otherwise
        """
        if not memory_ids:
            return True

        try:
            remove_set = set(memory_ids)

            # Collect vectors to keep
            vectors_to_keep = []
            ids_to_keep = []

            for faiss_idx in range(self.index.ntotal):
                memory_id = self.idx_to_uuid[faiss_idx]

                if memory_id not in remove_set:
                    vector = self.index.reconstruct(int(faiss_idx))
                    vectors_to_keep.append(vector)
                    ids_to_keep.append(memory_id)

            # Rebuild index
            self._create_new_index()

            if vectors_to_keep:
                vectors_array = np.array(vectors_to_keep, dtype=np.float32)
                self.index.add(vectors_array)

                # Rebuild mapping
                for i, memory_id in enumerate(ids_to_keep):
                    self.idx_to_uuid[i] = memory_id
                    self.uuid_to_idx[memory_id] = i

                self.next_idx = len(ids_to_keep)

            # Persist
            self.save_to_disk()

            logger.info(f"Removed {len(memory_ids)} embeddings, {len(ids_to_keep)} remaining")
            return True

        except Exception as e:
            logger.error(f"Failed to remove embeddings: {e}")
            return False

    def rebuild_from_embeddings(
        self,
        embeddings: List[Tuple[uuid.UUID, np.ndarray]]
    ) -> bool:
        """
        Rebuild the entire index from a list of (memory_id, embedding) tuples.

        Useful for recovery from corruption or database sync.

        Args:
            embeddings: List of (memory_id, embedding) tuples

        Returns:
            True if successfully rebuilt, False otherwise
        """
        try:
            logger.info(f"Rebuilding index with {len(embeddings)} embeddings")

            # Create new index
            self._create_new_index()

            if not embeddings:
                self.save_to_disk()
                return True

            # Validate all embeddings first
            valid_embeddings = []
            for memory_id, embedding in embeddings:
                if embedding is None:
                    logger.warning(f"Skipping None embedding for {memory_id}")
                    continue

                if not isinstance(embedding, np.ndarray):
                    logger.warning(f"Skipping non-array embedding for {memory_id}")
                    continue

                if embedding.shape[0] != self.EMBEDDING_DIM:
                    logger.warning(f"Skipping invalid dimension embedding for {memory_id}")
                    continue

                valid_embeddings.append((memory_id, embedding))

            if not valid_embeddings:
                logger.warning("No valid embeddings to rebuild")
                self.save_to_disk()
                return True

            # Extract vectors and IDs
            vectors = np.array(
                [emb for _, emb in valid_embeddings],
                dtype=np.float32
            )
            memory_ids = [mid for mid, _ in valid_embeddings]

            # Add all vectors at once
            self.index.add(vectors)

            # Build mapping
            for i, memory_id in enumerate(memory_ids):
                self.idx_to_uuid[i] = memory_id
                self.uuid_to_idx[memory_id] = i

            self.next_idx = len(memory_ids)

            # Persist
            self.save_to_disk()

            logger.info(f"Successfully rebuilt index with {self.index.ntotal} vectors")
            return True

        except Exception as e:
            logger.error(f"Failed to rebuild index: {e}")
            return False

    def detect_corruption(self) -> Tuple[bool, Optional[str]]:
        """
        Detect if the index is corrupted.

        Returns:
            (is_corrupted, error_message) tuple
        """
        try:
            # Check if index exists
            if self.index is None:
                return True, "Index is None"

            # Check dimension
            if self.index.d != self.EMBEDDING_DIM:
                return True, f"Dimension mismatch: {self.index.d} != {self.EMBEDDING_DIM}"

            # Check mapping consistency
            if self.index.ntotal != len(self.idx_to_uuid):
                return True, (
                    f"Size mismatch: index has {self.index.ntotal} vectors "
                    f"but mapping has {len(self.idx_to_uuid)} entries"
                )

            if len(self.idx_to_uuid) != len(self.uuid_to_idx):
                return True, "Bidirectional mapping inconsistency"

            # Check if all mappings are valid
            for faiss_idx, memory_id in self.idx_to_uuid.items():
                if self.uuid_to_idx.get(memory_id) != faiss_idx:
                    return True, f"Mapping inconsistency for memory {memory_id}"

            # Try a simple query if index is not empty
            if self.index.ntotal > 0:
                test_vector = np.zeros(self.EMBEDDING_DIM, dtype=np.float32).reshape(1, -1)
                self.index.search(test_vector, 1)

            return False, None

        except Exception as e:
            return True, f"Exception during corruption check: {e}"

    def get_stats(self) -> Dict[str, any]:
        """
        Get index statistics.

        Returns:
            Dictionary with index statistics
        """
        return {
            'total_vectors': self.index.ntotal if self.index else 0,
            'dimension': self.EMBEDDING_DIM,
            'index_type': 'IndexFlatL2',
            'mapping_size': len(self.idx_to_uuid),
            'next_idx': self.next_idx,
            'index_path': str(self.index_path),
            'index_exists': self.index_path.exists(),
        }


# Global index instance
_index: Optional[FAISSIndex] = None


def get_faiss_index(index_dir: Optional[str] = None) -> FAISSIndex:
    """
    Get or create the global FAISS index instance.

    Args:
        index_dir: Optional custom index directory

    Returns:
        FAISSIndex instance
    """
    global _index
    if _index is None:
        _index = FAISSIndex(index_dir)
    return _index


def reset_faiss_index():
    """Reset the global FAISS index instance (useful for testing)."""
    global _index
    _index = None
