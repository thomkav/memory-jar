"""
Tests for FAISS index operations.

Tests cover:
- Index initialization
- Adding embeddings
- k-NN queries
- UUID mapping
- Persistence (save/load)
- Index rebuild
- Corruption detection
"""
import pytest
import numpy as np
import tempfile
import shutil
import uuid
from pathlib import Path

from graph.faiss_index import FAISSIndex, get_faiss_index, reset_faiss_index


@pytest.fixture
def temp_index_dir():
    """Create a temporary directory for test index files."""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def faiss_index(temp_index_dir):
    """Create a fresh FAISS index for testing."""
    return FAISSIndex(index_dir=temp_index_dir)


@pytest.fixture
def sample_embedding():
    """Generate a sample 768-dimensional embedding."""
    return np.random.randn(768).astype(np.float32)


@pytest.fixture
def sample_embeddings(n=10):
    """Generate multiple sample embeddings."""
    return [np.random.randn(768).astype(np.float32) for _ in range(n)]


class TestFAISSIndexInitialization:
    """Test FAISS index initialization."""

    def test_create_new_index(self, temp_index_dir):
        """Test creating a new empty index."""
        index = FAISSIndex(index_dir=temp_index_dir)

        assert index.index is not None
        assert index.index.d == 768
        assert index.index.ntotal == 0
        assert len(index.idx_to_uuid) == 0
        assert len(index.uuid_to_idx) == 0
        assert index.next_idx == 0

    def test_index_directory_creation(self, temp_index_dir):
        """Test that index directory is created if it doesn't exist."""
        nested_dir = Path(temp_index_dir) / "nested" / "path"
        index = FAISSIndex(index_dir=str(nested_dir))

        assert nested_dir.exists()
        assert index.index is not None

    def test_default_index_directory(self):
        """Test using default index directory."""
        reset_faiss_index()
        index = get_faiss_index()

        assert index.index_dir == Path("data/faiss")


class TestAddEmbedding:
    """Test adding embeddings to the index."""

    def test_add_single_embedding(self, faiss_index, sample_embedding):
        """Test adding a single embedding."""
        memory_id = uuid.uuid4()

        result = faiss_index.add_embedding(memory_id, sample_embedding)

        assert result is True
        assert faiss_index.index.ntotal == 1
        assert memory_id in faiss_index.uuid_to_idx
        assert 0 in faiss_index.idx_to_uuid
        assert faiss_index.idx_to_uuid[0] == memory_id
        assert faiss_index.next_idx == 1

    def test_add_multiple_embeddings(self, faiss_index):
        """Test adding multiple embeddings."""
        memory_ids = [uuid.uuid4() for _ in range(5)]
        embeddings = [np.random.randn(768).astype(np.float32) for _ in range(5)]

        for memory_id, embedding in zip(memory_ids, embeddings):
            result = faiss_index.add_embedding(memory_id, embedding)
            assert result is True

        assert faiss_index.index.ntotal == 5
        assert len(faiss_index.uuid_to_idx) == 5
        assert faiss_index.next_idx == 5

        # Verify all mappings
        for i, memory_id in enumerate(memory_ids):
            assert faiss_index.uuid_to_idx[memory_id] == i
            assert faiss_index.idx_to_uuid[i] == memory_id

    def test_add_duplicate_memory_id(self, faiss_index, sample_embedding):
        """Test that adding same memory ID twice is rejected."""
        memory_id = uuid.uuid4()

        result1 = faiss_index.add_embedding(memory_id, sample_embedding)
        result2 = faiss_index.add_embedding(memory_id, sample_embedding)

        assert result1 is True
        assert result2 is False
        assert faiss_index.index.ntotal == 1

    def test_add_none_embedding(self, faiss_index):
        """Test that None embedding is rejected."""
        memory_id = uuid.uuid4()

        result = faiss_index.add_embedding(memory_id, None)

        assert result is False
        assert faiss_index.index.ntotal == 0

    def test_add_wrong_dimension(self, faiss_index):
        """Test that embedding with wrong dimension is rejected."""
        memory_id = uuid.uuid4()
        wrong_dim_embedding = np.random.randn(512).astype(np.float32)

        result = faiss_index.add_embedding(memory_id, wrong_dim_embedding)

        assert result is False
        assert faiss_index.index.ntotal == 0

    def test_add_non_numpy_array(self, faiss_index):
        """Test that non-numpy array is rejected."""
        memory_id = uuid.uuid4()
        not_array = [1.0] * 768

        result = faiss_index.add_embedding(memory_id, not_array)

        assert result is False
        assert faiss_index.index.ntotal == 0


class TestKNearestNeighbors:
    """Test k-nearest neighbors queries."""

    def test_knn_single_result(self, faiss_index):
        """Test k-NN with single result."""
        # Add one embedding
        memory_id = uuid.uuid4()
        embedding = np.random.randn(768).astype(np.float32)
        faiss_index.add_embedding(memory_id, embedding)

        # Query with same embedding
        results = faiss_index.k_nearest_neighbors(embedding, k=1)

        assert len(results) == 1
        assert results[0][0] == memory_id
        assert results[0][1] < 0.01  # Distance should be very small

    def test_knn_multiple_results(self, faiss_index):
        """Test k-NN with multiple results."""
        # Add 10 embeddings
        memory_ids = []
        for _ in range(10):
            memory_id = uuid.uuid4()
            embedding = np.random.randn(768).astype(np.float32)
            faiss_index.add_embedding(memory_id, embedding)
            memory_ids.append(memory_id)

        # Query
        query = np.random.randn(768).astype(np.float32)
        results = faiss_index.k_nearest_neighbors(query, k=5)

        assert len(results) == 5
        # All results should be unique
        result_ids = [r[0] for r in results]
        assert len(result_ids) == len(set(result_ids))
        # All results should be in our memory_ids
        assert all(r[0] in memory_ids for r in results)

    def test_knn_exclude_ids(self, faiss_index):
        """Test k-NN with excluded IDs."""
        # Add 5 embeddings
        memory_ids = []
        for _ in range(5):
            memory_id = uuid.uuid4()
            embedding = np.random.randn(768).astype(np.float32)
            faiss_index.add_embedding(memory_id, embedding)
            memory_ids.append(memory_id)

        # Query excluding first 2 IDs
        query = np.random.randn(768).astype(np.float32)
        exclude = memory_ids[:2]
        results = faiss_index.k_nearest_neighbors(query, k=3, exclude_ids=exclude)

        assert len(results) == 3
        result_ids = [r[0] for r in results]
        assert all(rid not in exclude for rid in result_ids)

    def test_knn_empty_index(self, faiss_index):
        """Test k-NN on empty index."""
        query = np.random.randn(768).astype(np.float32)
        results = faiss_index.k_nearest_neighbors(query, k=5)

        assert len(results) == 0

    def test_knn_k_larger_than_index(self, faiss_index):
        """Test k-NN when k is larger than index size."""
        # Add 3 embeddings
        for _ in range(3):
            memory_id = uuid.uuid4()
            embedding = np.random.randn(768).astype(np.float32)
            faiss_index.add_embedding(memory_id, embedding)

        # Query with k=10
        query = np.random.randn(768).astype(np.float32)
        results = faiss_index.k_nearest_neighbors(query, k=10)

        # Should return only 3 results
        assert len(results) == 3

    def test_knn_wrong_dimension(self, faiss_index, sample_embedding):
        """Test k-NN with wrong dimension query."""
        # Add an embedding
        memory_id = uuid.uuid4()
        faiss_index.add_embedding(memory_id, sample_embedding)

        # Query with wrong dimension
        wrong_query = np.random.randn(512).astype(np.float32)
        results = faiss_index.k_nearest_neighbors(wrong_query, k=1)

        assert len(results) == 0

    def test_knn_results_sorted_by_distance(self, faiss_index):
        """Test that k-NN results are sorted by distance."""
        # Add embeddings
        for _ in range(10):
            memory_id = uuid.uuid4()
            embedding = np.random.randn(768).astype(np.float32)
            faiss_index.add_embedding(memory_id, embedding)

        # Query
        query = np.random.randn(768).astype(np.float32)
        results = faiss_index.k_nearest_neighbors(query, k=5)

        # Verify distances are sorted (ascending)
        distances = [r[1] for r in results]
        assert distances == sorted(distances)


class TestGetEmbedding:
    """Test retrieving embeddings by ID."""

    def test_get_existing_embedding(self, faiss_index):
        """Test retrieving an existing embedding."""
        memory_id = uuid.uuid4()
        original_embedding = np.random.randn(768).astype(np.float32)
        faiss_index.add_embedding(memory_id, original_embedding)

        retrieved = faiss_index.get_embedding_by_id(memory_id)

        assert retrieved is not None
        assert retrieved.shape == (768,)
        # Check embeddings are very close (accounting for float precision)
        assert np.allclose(retrieved, original_embedding, rtol=1e-5)

    def test_get_nonexistent_embedding(self, faiss_index):
        """Test retrieving a non-existent embedding."""
        memory_id = uuid.uuid4()

        retrieved = faiss_index.get_embedding_by_id(memory_id)

        assert retrieved is None


class TestPersistence:
    """Test saving and loading index from disk."""

    def test_save_and_load(self, temp_index_dir):
        """Test saving index and loading it in a new instance."""
        # Create and populate index
        index1 = FAISSIndex(index_dir=temp_index_dir)
        memory_ids = []
        embeddings = []

        for _ in range(5):
            memory_id = uuid.uuid4()
            embedding = np.random.randn(768).astype(np.float32)
            index1.add_embedding(memory_id, embedding)
            memory_ids.append(memory_id)
            embeddings.append(embedding)

        # Create new index instance (should load from disk)
        index2 = FAISSIndex(index_dir=temp_index_dir)

        # Verify loaded index matches
        assert index2.index.ntotal == 5
        assert len(index2.uuid_to_idx) == 5
        assert index2.next_idx == 5

        # Verify all mappings
        for memory_id in memory_ids:
            assert memory_id in index2.uuid_to_idx

        # Verify embeddings are preserved
        for memory_id, original_embedding in zip(memory_ids, embeddings):
            retrieved = index2.get_embedding_by_id(memory_id)
            assert np.allclose(retrieved, original_embedding, rtol=1e-5)

    def test_index_files_created(self, temp_index_dir):
        """Test that index files are created on disk."""
        index = FAISSIndex(index_dir=temp_index_dir)

        # Add an embedding to trigger save
        memory_id = uuid.uuid4()
        embedding = np.random.randn(768).astype(np.float32)
        index.add_embedding(memory_id, embedding)

        # Check files exist
        index_path = Path(temp_index_dir) / "index.faiss"
        mapping_path = Path(temp_index_dir) / "id_mapping.pkl"

        assert index_path.exists()
        assert mapping_path.exists()


class TestRemoveEmbeddings:
    """Test removing embeddings from the index."""

    def test_remove_single_embedding(self, faiss_index):
        """Test removing a single embedding."""
        # Add 3 embeddings
        memory_ids = []
        for _ in range(3):
            memory_id = uuid.uuid4()
            embedding = np.random.randn(768).astype(np.float32)
            faiss_index.add_embedding(memory_id, embedding)
            memory_ids.append(memory_id)

        # Remove middle one
        result = faiss_index.remove_embedding(memory_ids[1])

        assert result is True
        assert faiss_index.index.ntotal == 2
        assert memory_ids[1] not in faiss_index.uuid_to_idx
        assert memory_ids[0] in faiss_index.uuid_to_idx
        assert memory_ids[2] in faiss_index.uuid_to_idx

    def test_remove_multiple_embeddings(self, faiss_index):
        """Test removing multiple embeddings."""
        # Add 5 embeddings
        memory_ids = []
        for _ in range(5):
            memory_id = uuid.uuid4()
            embedding = np.random.randn(768).astype(np.float32)
            faiss_index.add_embedding(memory_id, embedding)
            memory_ids.append(memory_id)

        # Remove 2 embeddings
        to_remove = [memory_ids[1], memory_ids[3]]
        result = faiss_index.remove_multiple(to_remove)

        assert result is True
        assert faiss_index.index.ntotal == 3
        assert memory_ids[1] not in faiss_index.uuid_to_idx
        assert memory_ids[3] not in faiss_index.uuid_to_idx

    def test_remove_nonexistent_embedding(self, faiss_index):
        """Test removing a non-existent embedding."""
        memory_id = uuid.uuid4()

        result = faiss_index.remove_embedding(memory_id)

        # Should return False but not crash
        assert result is False


class TestRebuild:
    """Test rebuilding index from embeddings."""

    def test_rebuild_from_empty(self, faiss_index):
        """Test rebuilding from empty list."""
        result = faiss_index.rebuild_from_embeddings([])

        assert result is True
        assert faiss_index.index.ntotal == 0

    def test_rebuild_from_embeddings(self, faiss_index):
        """Test rebuilding index from list of embeddings."""
        # Create embeddings
        embeddings = []
        for _ in range(5):
            memory_id = uuid.uuid4()
            embedding = np.random.randn(768).astype(np.float32)
            embeddings.append((memory_id, embedding))

        # Rebuild
        result = faiss_index.rebuild_from_embeddings(embeddings)

        assert result is True
        assert faiss_index.index.ntotal == 5
        assert len(faiss_index.uuid_to_idx) == 5

        # Verify all embeddings are present
        for memory_id, original_embedding in embeddings:
            assert memory_id in faiss_index.uuid_to_idx
            retrieved = faiss_index.get_embedding_by_id(memory_id)
            assert np.allclose(retrieved, original_embedding, rtol=1e-5)

    def test_rebuild_skips_invalid_embeddings(self, faiss_index):
        """Test that rebuild skips invalid embeddings."""
        embeddings = [
            (uuid.uuid4(), np.random.randn(768).astype(np.float32)),
            (uuid.uuid4(), None),  # Invalid
            (uuid.uuid4(), np.random.randn(512).astype(np.float32)),  # Wrong dimension
            (uuid.uuid4(), np.random.randn(768).astype(np.float32)),
        ]

        result = faiss_index.rebuild_from_embeddings(embeddings)

        assert result is True
        assert faiss_index.index.ntotal == 2  # Only 2 valid embeddings


class TestCorruptionDetection:
    """Test corruption detection."""

    def test_healthy_index(self, faiss_index):
        """Test that healthy index passes corruption check."""
        # Add some embeddings
        for _ in range(5):
            memory_id = uuid.uuid4()
            embedding = np.random.randn(768).astype(np.float32)
            faiss_index.add_embedding(memory_id, embedding)

        is_corrupted, error_msg = faiss_index.detect_corruption()

        assert is_corrupted is False
        assert error_msg is None

    def test_detect_dimension_mismatch(self, faiss_index):
        """Test detecting dimension mismatch."""
        # Manually corrupt the dimension
        faiss_index.index.d = 512

        is_corrupted, error_msg = faiss_index.detect_corruption()

        assert is_corrupted is True
        assert "Dimension mismatch" in error_msg

    def test_detect_size_mismatch(self, faiss_index):
        """Test detecting size mismatch between index and mapping."""
        # Add embedding
        memory_id = uuid.uuid4()
        embedding = np.random.randn(768).astype(np.float32)
        faiss_index.add_embedding(memory_id, embedding)

        # Corrupt mapping
        faiss_index.idx_to_uuid.pop(0)

        is_corrupted, error_msg = faiss_index.detect_corruption()

        assert is_corrupted is True
        assert "Size mismatch" in error_msg

    def test_detect_mapping_inconsistency(self, faiss_index):
        """Test detecting bidirectional mapping inconsistency."""
        # Add embedding
        memory_id = uuid.uuid4()
        embedding = np.random.randn(768).astype(np.float32)
        faiss_index.add_embedding(memory_id, embedding)

        # Corrupt mapping
        wrong_id = uuid.uuid4()
        faiss_index.uuid_to_idx[memory_id] = 999

        is_corrupted, error_msg = faiss_index.detect_corruption()

        assert is_corrupted is True
        assert "Mapping inconsistency" in error_msg


class TestStats:
    """Test index statistics."""

    def test_stats_empty_index(self, faiss_index):
        """Test stats for empty index."""
        stats = faiss_index.get_stats()

        assert stats['total_vectors'] == 0
        assert stats['dimension'] == 768
        assert stats['index_type'] == 'IndexFlatL2'
        assert stats['mapping_size'] == 0

    def test_stats_with_data(self, faiss_index):
        """Test stats with data."""
        # Add 5 embeddings
        for _ in range(5):
            memory_id = uuid.uuid4()
            embedding = np.random.randn(768).astype(np.float32)
            faiss_index.add_embedding(memory_id, embedding)

        stats = faiss_index.get_stats()

        assert stats['total_vectors'] == 5
        assert stats['mapping_size'] == 5
        assert stats['next_idx'] == 5


class TestGlobalInstance:
    """Test global index instance management."""

    def test_get_global_instance(self):
        """Test getting global instance."""
        reset_faiss_index()

        index1 = get_faiss_index()
        index2 = get_faiss_index()

        assert index1 is index2  # Should be same instance

    def test_reset_global_instance(self):
        """Test resetting global instance."""
        reset_faiss_index()

        index1 = get_faiss_index()
        reset_faiss_index()
        index2 = get_faiss_index()

        assert index1 is not index2  # Should be different instances
