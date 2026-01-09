"""
Memory retrieval algorithm combining spatial proximity, depth filtering,
edge-based boosting, diversity, and probabilistic selection.

The retrieval process:
1. Query k-NN around current user position (FAISS)
2. Filter by depth threshold
3. Boost memories with explicit edges to recently viewed
4. Apply diversity filtering (avoid too many similar memories)
5. Return probabilistically (not deterministic top-N)
"""

import logging
import numpy as np
from typing import List, Dict, Optional, Set, Tuple
from sqlalchemy.orm import Session
import uuid
import random

from backend.db.models import Memory, Edge
from backend.graph.faiss_index import get_faiss_index
from backend.retrieval.position import UserPosition
from backend.retrieval.depth import DepthFilter, get_depth_calculator
from backend.config.config_loader import get_config

logger = logging.getLogger(__name__)


class RetrievalResult:
    """Container for a retrieved memory with its scores."""

    def __init__(
        self,
        memory_id: uuid.UUID,
        distance: float,
        depth: float,
        edge_boost: float = 0.0,
        final_score: float = 0.0
    ):
        self.memory_id = memory_id
        self.distance = distance
        self.depth = depth
        self.edge_boost = edge_boost
        self.final_score = final_score

    def __repr__(self):
        return (
            f"RetrievalResult(id={self.memory_id}, dist={self.distance:.3f}, "
            f"depth={self.depth:.3f}, boost={self.edge_boost:.3f}, "
            f"score={self.final_score:.3f})"
        )


class MemoryRetrieval:
    """
    Core retrieval algorithm for surfacing memories.

    Combines multiple signals:
    - Spatial proximity (FAISS k-NN)
    - Depth filtering (surface vs. deep)
    - Edge-based boosting (connected memories)
    - Diversity filtering (avoid redundancy)
    - Probabilistic sampling (organic feel)
    """

    def __init__(self):
        """Initialize retrieval algorithm with configuration."""
        self.config = get_config()
        self.depth_filter = DepthFilter()
        self.depth_calculator = get_depth_calculator()

        # Recently viewed memories for edge boosting
        self._recently_viewed: Set[uuid.UUID] = set()
        self._max_recent = 10

    def surface_memories(
        self,
        db: Session,
        user_position: UserPosition,
        count: int = 5,
        depth_threshold: Optional[float] = None,
        recent_memory_ids: Optional[List[uuid.UUID]] = None
    ) -> List[RetrievalResult]:
        """
        Surface memories near user's position.

        Args:
            db: Database session
            user_position: UserPosition instance with current location
            count: Number of memories to return
            depth_threshold: Maximum depth (default: from config)
            recent_memory_ids: Recently viewed memory IDs for edge boosting

        Returns:
            List of RetrievalResult objects

        Raises:
            RuntimeError: If user position is not initialized
        """
        if not user_position.is_initialized():
            raise RuntimeError("User position not initialized")

        # Update recently viewed set
        if recent_memory_ids:
            self._update_recently_viewed(recent_memory_ids)

        # Step 1: Spatial proximity query (FAISS k-NN)
        candidates = self._spatial_query(user_position.position)

        if not candidates:
            logger.info("No spatial candidates found")
            return []

        # Step 2: Filter by depth
        depth_threshold = depth_threshold or self.config.retrieval_params.depth_threshold
        filtered = self._filter_by_depth(
            db,
            candidates,
            user_position.position,
            depth_threshold
        )

        if not filtered:
            logger.info("No memories passed depth filter")
            return []

        # Step 3: Boost with edge scores
        boosted = self._apply_edge_boosting(db, filtered)

        # Step 4: Apply diversity filtering
        diverse = self._apply_diversity(db, boosted)

        # Step 5: Probabilistic selection
        selected = self._probabilistic_selection(diverse, count)

        logger.info(
            f"Retrieved {len(selected)}/{count} memories "
            f"(from {len(candidates)} candidates, {len(filtered)} after depth filter)"
        )

        return selected

    def dive_deep(
        self,
        db: Session,
        user_position: UserPosition,
        count: int = 5
    ) -> List[RetrievalResult]:
        """
        Retrieve deep memories (depth > 0.7).

        Used for "dive deeper" feature to encounter rarely-seen memories.

        Args:
            db: Database session
            user_position: UserPosition instance
            count: Number of memories to return

        Returns:
            List of RetrievalResult objects for deep memories
        """
        threshold = self.config.retrieval_params.deep_dive_threshold

        # Query spatial candidates
        candidates = self._spatial_query(user_position.position)

        if not candidates:
            return []

        # Filter for deep memories (reverse of surface)
        filtered = self._filter_by_depth(
            db,
            candidates,
            user_position.position,
            min_depth=threshold,
            max_depth=1.0
        )

        if not filtered:
            logger.info("No deep memories found")
            return []

        # Apply boosting and diversity
        boosted = self._apply_edge_boosting(db, filtered)
        diverse = self._apply_diversity(db, boosted)

        # Probabilistic selection
        selected = self._probabilistic_selection(diverse, count)

        logger.info(f"Retrieved {len(selected)} deep memories (depth > {threshold})")
        return selected

    def retrieve_by_topic(
        self,
        db: Session,
        user_position: UserPosition,
        topic: str,
        count: int = 5
    ) -> List[RetrievalResult]:
        """
        Retrieve memories filtered by topic.

        Args:
            db: Database session
            user_position: UserPosition instance
            topic: Topic string to filter by
            count: Number of memories to return

        Returns:
            List of RetrievalResult objects matching the topic
        """
        # Query spatial candidates
        candidates = self._spatial_query(user_position.position)

        if not candidates:
            return []

        # Filter by topic in metadata
        topic_filtered = []
        for memory_id, distance in candidates:
            memory = db.query(Memory).filter(Memory.id == memory_id).first()
            if memory and topic in memory.memory_metadata.get('topics', []):
                topic_filtered.append((memory_id, distance))

        if not topic_filtered:
            logger.info(f"No memories found for topic: {topic}")
            return []

        # Apply depth filtering
        depth_threshold = self.config.retrieval_params.depth_threshold
        filtered = self._filter_by_depth(
            db,
            topic_filtered,
            user_position.position,
            depth_threshold
        )

        # Apply boosting and diversity
        boosted = self._apply_edge_boosting(db, filtered)
        diverse = self._apply_diversity(db, boosted)

        # Probabilistic selection
        selected = self._probabilistic_selection(diverse, count)

        logger.info(f"Retrieved {len(selected)} memories for topic '{topic}'")
        return selected

    def _spatial_query(self, position: np.ndarray) -> List[Tuple[uuid.UUID, float]]:
        """
        Query FAISS for k-nearest neighbors.

        Args:
            position: Query position vector (768-dim)

        Returns:
            List of (memory_id, distance) tuples
        """
        k = self.config.retrieval_params.k_neighbors
        faiss_index = get_faiss_index()

        neighbors = faiss_index.k_nearest_neighbors(position, k=k)

        logger.debug(f"FAISS returned {len(neighbors)} spatial candidates")
        return neighbors

    def _filter_by_depth(
        self,
        db: Session,
        candidates: List[Tuple[uuid.UUID, float]],
        user_position: np.ndarray,
        max_depth: float,
        min_depth: float = 0.0
    ) -> List[RetrievalResult]:
        """
        Filter candidates by depth threshold.

        Args:
            db: Database session
            candidates: List of (memory_id, distance) tuples
            user_position: User position vector
            max_depth: Maximum depth threshold
            min_depth: Minimum depth threshold

        Returns:
            List of RetrievalResult objects passing depth filter
        """
        memory_ids = [mid for mid, _ in candidates]
        distance_map = {mid: dist for mid, dist in candidates}

        # Compute depths
        depth_map = self.depth_calculator.compute_depths_batch(
            db, memory_ids, user_position
        )

        # Filter and create results
        results = []
        for memory_id in memory_ids:
            depth = depth_map.get(memory_id, 0.5)
            if min_depth <= depth <= max_depth:
                result = RetrievalResult(
                    memory_id=memory_id,
                    distance=distance_map[memory_id],
                    depth=depth
                )
                results.append(result)

        return results

    def _apply_edge_boosting(
        self,
        db: Session,
        results: List[RetrievalResult]
    ) -> List[RetrievalResult]:
        """
        Boost memories connected to recently viewed memories.

        Args:
            db: Database session
            results: List of RetrievalResult objects

        Returns:
            Updated RetrievalResult objects with edge boost scores
        """
        if not self._recently_viewed:
            # No recent memories, no boosting
            for result in results:
                result.final_score = 1.0 - result.distance
            return results

        edge_weights = self.config.retrieval_params.edge_boost_weights

        # Query edges from recently viewed to candidates
        candidate_ids = [r.memory_id for r in results]

        edges = db.query(Edge).filter(
            Edge.from_memory_id.in_(self._recently_viewed),
            Edge.to_memory_id.in_(candidate_ids)
        ).all()

        # Build boost map
        boost_map: Dict[uuid.UUID, float] = {}
        for edge in edges:
            edge_weight = edge_weights.get(edge.edge_type, 0.0)
            boost = edge_weight * edge.weight

            if edge.to_memory_id in boost_map:
                boost_map[edge.to_memory_id] += boost
            else:
                boost_map[edge.to_memory_id] = boost

        # Apply boosts to results
        for result in results:
            edge_boost = boost_map.get(result.memory_id, 0.0)
            result.edge_boost = edge_boost

            # Combine distance and boost
            # Lower distance = higher score, higher boost = higher score
            distance_score = 1.0 - min(result.distance / 2.0, 1.0)
            result.final_score = distance_score + edge_boost

        # Sort by final score (descending)
        results.sort(key=lambda r: r.final_score, reverse=True)

        logger.debug(f"Applied edge boosting to {len(boost_map)} memories")
        return results

    def _apply_diversity(
        self,
        db: Session,
        results: List[RetrievalResult]
    ) -> List[RetrievalResult]:
        """
        Apply diversity filtering to avoid too many similar memories.

        Uses simple clustering based on embedding similarity.

        Args:
            db: Database session
            results: List of RetrievalResult objects

        Returns:
            Filtered RetrievalResult objects with diversity
        """
        if not self.config.retrieval_params.diversity_enabled:
            return results

        threshold = self.config.retrieval_params.diversity_threshold
        min_diverse = self.config.retrieval_params.min_diverse_memories

        if len(results) <= min_diverse:
            # Too few results to filter
            return results

        # Get embeddings for all results
        faiss_index = get_faiss_index()
        embeddings = []
        for result in results:
            embedding = faiss_index.get_embedding_by_id(result.memory_id)
            if embedding is not None:
                embeddings.append(embedding)
            else:
                embeddings.append(None)

        # Greedy diversity selection
        selected = []
        selected_embeddings = []

        for i, result in enumerate(results):
            if embeddings[i] is None:
                continue

            # Check similarity to already selected
            is_diverse = True
            for selected_emb in selected_embeddings:
                similarity = self._cosine_similarity(embeddings[i], selected_emb)
                if similarity > threshold:
                    is_diverse = False
                    break

            if is_diverse or len(selected) < min_diverse:
                selected.append(result)
                selected_embeddings.append(embeddings[i])

        logger.debug(
            f"Diversity filtering: {len(selected)}/{len(results)} memories selected"
        )
        return selected

    def _probabilistic_selection(
        self,
        results: List[RetrievalResult],
        count: int
    ) -> List[RetrievalResult]:
        """
        Probabilistically sample from results.

        Uses temperature-based sampling for organic feel.

        Args:
            results: List of RetrievalResult objects (sorted by score)
            count: Number of results to select

        Returns:
            Sampled RetrievalResult objects
        """
        if not self.config.retrieval_params.probabilistic_sampling:
            # Deterministic: return top-N
            return results[:count]

        if len(results) <= count:
            return results

        temperature = self.config.retrieval_params.temperature

        # Convert scores to probabilities using softmax with temperature
        scores = np.array([r.final_score for r in results])
        scores = scores / temperature  # Apply temperature
        exp_scores = np.exp(scores - np.max(scores))  # Numerical stability
        probabilities = exp_scores / np.sum(exp_scores)

        # Sample without replacement
        selected_indices = np.random.choice(
            len(results),
            size=min(count, len(results)),
            replace=False,
            p=probabilities
        )

        selected = [results[i] for i in selected_indices]

        logger.debug(
            f"Probabilistic sampling: selected {len(selected)} from {len(results)} "
            f"(temperature={temperature})"
        )
        return selected

    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """
        Compute cosine similarity between two vectors.

        Args:
            vec1: First vector
            vec2: Second vector

        Returns:
            Cosine similarity in [-1, 1]
        """
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return float(np.dot(vec1, vec2) / (norm1 * norm2))

    def _update_recently_viewed(self, memory_ids: List[uuid.UUID]):
        """
        Update the set of recently viewed memories.

        Args:
            memory_ids: List of memory IDs to add
        """
        for memory_id in memory_ids:
            self._recently_viewed.add(memory_id)

        # Keep only most recent
        if len(self._recently_viewed) > self._max_recent:
            # Remove oldest (FIFO approximation)
            excess = len(self._recently_viewed) - self._max_recent
            to_remove = list(self._recently_viewed)[:excess]
            for memory_id in to_remove:
                self._recently_viewed.discard(memory_id)

    def clear_recently_viewed(self):
        """Clear the recently viewed set."""
        self._recently_viewed.clear()


# Global retrieval instance
_retrieval: Optional[MemoryRetrieval] = None


def get_retrieval() -> MemoryRetrieval:
    """
    Get or create the global retrieval instance.

    Returns:
        MemoryRetrieval instance
    """
    global _retrieval
    if _retrieval is None:
        _retrieval = MemoryRetrieval()
    return _retrieval


def reset_retrieval():
    """Reset the global retrieval instance (useful for testing)."""
    global _retrieval
    _retrieval = None
