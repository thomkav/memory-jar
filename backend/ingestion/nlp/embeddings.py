"""
Embedding generation module using sentence-transformers.

Generates 384-dimensional embeddings using all-MiniLM-L6-v2 model.
"""
import logging
import numpy as np
from typing import List, Optional
from backend.ingestion.models.model_config import get_model_loader

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """
    Generate semantic embeddings for text using sentence-transformers.

    Uses all-MiniLM-L6-v2 which produces 384-dimensional vectors.
    This model provides a good balance of quality and speed.
    """

    EMBEDDING_DIM = 384

    def __init__(self):
        self.model = None

    def _ensure_model_loaded(self):
        """Lazy load sentence-transformer model."""
        if self.model is None:
            loader = get_model_loader()
            self.model = loader.get_sentence_transformer()

    def generate_embedding(self, text: str) -> Optional[np.ndarray]:
        """
        Generate embedding vector for a single text.

        Args:
            text: Input text

        Returns:
            384-dimensional numpy array, or None if generation fails
        """
        if not text or not text.strip():
            logger.warning("Cannot generate embedding for empty text")
            return None

        try:
            self._ensure_model_loaded()

            # Generate embedding
            embedding = self.model.encode(text, convert_to_numpy=True)

            # Verify dimensions
            if embedding.shape[0] != self.EMBEDDING_DIM:
                logger.error(f"Unexpected embedding dimension: {embedding.shape[0]}, expected {self.EMBEDDING_DIM}")
                return None

            logger.debug(f"Generated {self.EMBEDDING_DIM}-dim embedding for text")
            return embedding

        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            return None

    def generate_embeddings_batch(self, texts: List[str], batch_size: int = 32) -> List[Optional[np.ndarray]]:
        """
        Generate embeddings for multiple texts in batches.

        More efficient than calling generate_embedding() multiple times.

        Args:
            texts: List of input texts
            batch_size: Number of texts to process in each batch

        Returns:
            List of 384-dimensional numpy arrays (same length as input)
        """
        if not texts:
            return []

        try:
            self._ensure_model_loaded()

            # Filter out empty texts but preserve positions
            valid_indices = [i for i, text in enumerate(texts) if text and text.strip()]
            valid_texts = [texts[i] for i in valid_indices]

            if not valid_texts:
                logger.warning("No valid texts to generate embeddings for")
                return [None] * len(texts)

            # Generate embeddings in batches
            embeddings = self.model.encode(
                valid_texts,
                batch_size=batch_size,
                convert_to_numpy=True,
                show_progress_bar=False
            )

            # Create result list with None for invalid texts
            result = [None] * len(texts)
            for idx, embedding in zip(valid_indices, embeddings):
                result[idx] = embedding

            logger.info(f"Generated embeddings for {len(valid_texts)}/{len(texts)} texts")
            return result

        except Exception as e:
            logger.error(f"Error in batch embedding generation: {e}")
            return [None] * len(texts)

    def compute_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Compute cosine similarity between two embeddings.

        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector

        Returns:
            Similarity score between -1 and 1 (1 = identical, -1 = opposite)
        """
        try:
            # Normalize vectors
            norm1 = np.linalg.norm(embedding1)
            norm2 = np.linalg.norm(embedding2)

            if norm1 == 0 or norm2 == 0:
                logger.warning("Cannot compute similarity with zero vector")
                return 0.0

            # Compute cosine similarity
            similarity = np.dot(embedding1, embedding2) / (norm1 * norm2)
            return float(similarity)

        except Exception as e:
            logger.error(f"Error computing similarity: {e}")
            return 0.0

    def compute_similarity_matrix(self, embeddings: List[np.ndarray]) -> np.ndarray:
        """
        Compute pairwise cosine similarity matrix for a list of embeddings.

        Args:
            embeddings: List of embedding vectors

        Returns:
            N x N similarity matrix where N = len(embeddings)
        """
        try:
            n = len(embeddings)
            similarity_matrix = np.zeros((n, n))

            for i in range(n):
                for j in range(i, n):
                    sim = self.compute_similarity(embeddings[i], embeddings[j])
                    similarity_matrix[i, j] = sim
                    similarity_matrix[j, i] = sim

            return similarity_matrix

        except Exception as e:
            logger.error(f"Error computing similarity matrix: {e}")
            return np.zeros((len(embeddings), len(embeddings)))

    def find_most_similar(
        self,
        query_embedding: np.ndarray,
        candidate_embeddings: List[np.ndarray],
        top_k: int = 5
    ) -> List[tuple[int, float]]:
        """
        Find the most similar embeddings to a query embedding.

        Args:
            query_embedding: Query embedding vector
            candidate_embeddings: List of candidate embeddings
            top_k: Number of top results to return

        Returns:
            List of (index, similarity_score) tuples, sorted by similarity descending
        """
        try:
            similarities = []
            for i, candidate in enumerate(candidate_embeddings):
                sim = self.compute_similarity(query_embedding, candidate)
                similarities.append((i, sim))

            # Sort by similarity (descending)
            similarities.sort(key=lambda x: x[1], reverse=True)

            return similarities[:top_k]

        except Exception as e:
            logger.error(f"Error finding most similar embeddings: {e}")
            return []


# Global generator instance
_generator: Optional[EmbeddingGenerator] = None


def get_embedding_generator() -> EmbeddingGenerator:
    """Get or create the global embedding generator instance."""
    global _generator
    if _generator is None:
        _generator = EmbeddingGenerator()
    return _generator
