"""
Unit tests for embedding generation module.
"""
import pytest
import numpy as np
from ingestion.nlp.embeddings import EmbeddingGenerator, get_embedding_generator


class TestEmbeddingGenerator:
    """Test cases for EmbeddingGenerator."""

    def setup_method(self):
        """Set up test fixtures."""
        self.generator = EmbeddingGenerator()

    def test_generate_embedding_basic(self):
        """Test basic embedding generation."""
        text = "This is a test sentence for embedding generation."
        embedding = self.generator.generate_embedding(text)

        assert embedding is not None
        assert isinstance(embedding, np.ndarray)
        assert embedding.shape == (768,)  # all-MiniLM-L6-v2 produces 768-dim
        assert not np.all(embedding == 0)  # Should not be all zeros

    def test_generate_embedding_empty_text(self):
        """Test embedding generation with empty text."""
        assert self.generator.generate_embedding("") is None
        assert self.generator.generate_embedding("   ") is None
        assert self.generator.generate_embedding(None) is None

    def test_generate_embedding_consistency(self):
        """Test that same text produces same embedding."""
        text = "Consistency test sentence"
        embedding1 = self.generator.generate_embedding(text)
        embedding2 = self.generator.generate_embedding(text)

        assert embedding1 is not None
        assert embedding2 is not None
        np.testing.assert_array_almost_equal(embedding1, embedding2)

    def test_generate_embeddings_batch(self):
        """Test batch embedding generation."""
        texts = [
            "First sentence about machine learning",
            "Second sentence about natural language",
            "Third sentence about data science"
        ]

        embeddings = self.generator.generate_embeddings_batch(texts)

        assert len(embeddings) == len(texts)
        assert all(emb is not None for emb in embeddings)
        assert all(isinstance(emb, np.ndarray) for emb in embeddings)
        assert all(emb.shape == (768,) for emb in embeddings)

    def test_generate_embeddings_batch_with_empty(self):
        """Test batch generation with some empty texts."""
        texts = ["Valid text", "", "Another valid text", "   "]

        embeddings = self.generator.generate_embeddings_batch(texts)

        assert len(embeddings) == len(texts)
        assert embeddings[0] is not None
        assert embeddings[1] is None  # Empty text
        assert embeddings[2] is not None
        assert embeddings[3] is None  # Whitespace only

    def test_generate_embeddings_batch_empty_list(self):
        """Test batch generation with empty list."""
        embeddings = self.generator.generate_embeddings_batch([])
        assert embeddings == []

    def test_compute_similarity_identical(self):
        """Test similarity computation for identical embeddings."""
        text = "Test sentence for similarity"
        embedding = self.generator.generate_embedding(text)

        similarity = self.generator.compute_similarity(embedding, embedding)
        assert 0.99 <= similarity <= 1.01  # Should be very close to 1

    def test_compute_similarity_related_texts(self):
        """Test similarity for semantically related texts."""
        text1 = "Machine learning is a field of artificial intelligence"
        text2 = "AI and machine learning are closely related"

        emb1 = self.generator.generate_embedding(text1)
        emb2 = self.generator.generate_embedding(text2)

        similarity = self.generator.compute_similarity(emb1, emb2)

        # Related texts should have positive similarity
        assert similarity > 0.3
        assert -1 <= similarity <= 1

    def test_compute_similarity_unrelated_texts(self):
        """Test similarity for unrelated texts."""
        text1 = "The quick brown fox jumps over the lazy dog"
        text2 = "Quantum mechanics describes the behavior of matter and energy"

        emb1 = self.generator.generate_embedding(text1)
        emb2 = self.generator.generate_embedding(text2)

        similarity = self.generator.compute_similarity(emb1, emb2)

        # Unrelated texts should have lower similarity
        assert similarity < 0.5
        assert -1 <= similarity <= 1

    def test_compute_similarity_matrix(self):
        """Test pairwise similarity matrix computation."""
        texts = [
            "Machine learning algorithms",
            "Deep learning neural networks",
            "Cooking pasta recipes"
        ]

        embeddings = self.generator.generate_embeddings_batch(texts)
        matrix = self.generator.compute_similarity_matrix(embeddings)

        # Check shape
        assert matrix.shape == (3, 3)

        # Check diagonal (self-similarity should be ~1)
        for i in range(3):
            assert 0.99 <= matrix[i, i] <= 1.01

        # Check symmetry
        assert np.allclose(matrix, matrix.T)

        # Check that ML-related texts are more similar to each other
        # than to cooking
        assert matrix[0, 1] > matrix[0, 2]

    def test_find_most_similar(self):
        """Test finding most similar embeddings."""
        query_text = "Machine learning and AI"
        candidate_texts = [
            "Deep learning neural networks",
            "Cooking pasta dishes",
            "Artificial intelligence systems",
            "Quantum physics theory"
        ]

        query_emb = self.generator.generate_embedding(query_text)
        candidate_embs = self.generator.generate_embeddings_batch(candidate_texts)

        similar = self.generator.find_most_similar(query_emb, candidate_embs, top_k=2)

        assert len(similar) == 2
        assert all(isinstance(item, tuple) and len(item) == 2 for item in similar)

        # Results should be sorted by similarity (descending)
        assert similar[0][1] >= similar[1][1]

        # Most similar should be AI-related (index 0 or 2)
        assert similar[0][0] in [0, 2]

    def test_get_embedding_generator_singleton(self):
        """Test that get_embedding_generator returns a singleton."""
        g1 = get_embedding_generator()
        g2 = get_embedding_generator()
        assert g1 is g2
