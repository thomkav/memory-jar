"""
Tests for user position tracking.
"""

import pytest
import numpy as np
from datetime import datetime
from unittest.mock import Mock, patch
import uuid

from retrieval.position import UserPosition, get_user_position, clear_position
from db.models import Memory
from graph.faiss_index import get_faiss_index, reset_faiss_index


@pytest.fixture
def db_session(tmp_path):
    """Create a mock database session."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from db.models import Base

    # Create in-memory SQLite database
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    Session = sessionmaker(bind=engine)
    session = Session()

    yield session

    session.close()


@pytest.fixture
def sample_memories(db_session):
    """Create sample memories for testing."""
    memories = []

    for i in range(5):
        memory = Memory(
            id=uuid.uuid4(),
            raw_text=f"Test memory {i}",
            word_count=3,
            created_at=datetime.utcnow(),
            metadata={}
        )
        db_session.add(memory)
        memories.append(memory)

    db_session.commit()
    return memories


@pytest.fixture
def sample_embeddings(sample_memories, tmp_path):
    """Create sample embeddings in FAISS index."""
    reset_faiss_index()

    # Override default index directory for testing
    with patch('graph.faiss_index.FAISSIndex.DEFAULT_INDEX_DIR', str(tmp_path / 'faiss')):
        faiss_index = get_faiss_index()

        embeddings = []
        for memory in sample_memories:
            # Create random embedding
            embedding = np.random.randn(768).astype(np.float32)
            faiss_index.add_embedding(memory.id, embedding)
            embeddings.append(embedding)

        yield embeddings


class TestUserPosition:
    """Tests for UserPosition class."""

    def test_initialization(self):
        """Test UserPosition initialization."""
        position = UserPosition()

        assert position.position is None
        assert position.last_updated is None
        assert position.last_memory_id is None
        assert not position.is_initialized()

    def test_initialize_origin(self, db_session):
        """Test initialization at origin."""
        position = UserPosition()
        result = position.initialize(db_session, strategy="origin")

        assert position.is_initialized()
        assert result.shape == (768,)
        assert np.allclose(result, np.zeros(768))
        assert position.last_updated is not None

    def test_initialize_centroid(self, db_session, sample_memories, sample_embeddings, tmp_path):
        """Test initialization at centroid."""
        with patch('graph.faiss_index.FAISSIndex.DEFAULT_INDEX_DIR', str(tmp_path / 'faiss')):
            position = UserPosition()
            result = position.initialize(db_session, strategy="centroid")

            assert position.is_initialized()
            assert result.shape == (768,)

            # Verify it's the mean of embeddings
            expected_centroid = np.mean(sample_embeddings, axis=0)
            assert np.allclose(result, expected_centroid, atol=1e-5)

    def test_initialize_last_memory(self, db_session, sample_memories, sample_embeddings, tmp_path):
        """Test initialization at last memory."""
        with patch('graph.faiss_index.FAISSIndex.DEFAULT_INDEX_DIR', str(tmp_path / 'faiss')):
            position = UserPosition()
            result = position.initialize(db_session, strategy="last_memory")

            assert position.is_initialized()
            assert result.shape == (768,)
            assert position.last_memory_id is not None

    def test_initialize_custom(self, db_session):
        """Test initialization with custom embedding."""
        custom_embedding = np.random.randn(768).astype(np.float32)

        position = UserPosition()
        result = position.initialize(
            db_session,
            strategy="custom",
            embedding=custom_embedding
        )

        assert position.is_initialized()
        assert np.allclose(result, custom_embedding)

    def test_initialize_invalid_strategy(self, db_session):
        """Test initialization with invalid strategy."""
        position = UserPosition()

        with pytest.raises(ValueError, match="Invalid strategy"):
            position.initialize(db_session, strategy="invalid")

    def test_update_position(self, db_session):
        """Test updating position."""
        position = UserPosition()
        position.initialize(db_session, strategy="origin")

        new_position = np.random.randn(768).astype(np.float32)
        result = position.update(new_position)

        assert np.allclose(position.position, new_position)
        assert np.allclose(result, new_position)

    def test_update_position_with_memory_id(self, db_session):
        """Test updating position with memory ID."""
        position = UserPosition()
        position.initialize(db_session, strategy="origin")

        memory_id = str(uuid.uuid4())
        new_position = np.random.randn(768).astype(np.float32)
        result = position.update(new_position, memory_id=memory_id)

        assert position.last_memory_id == memory_id

    def test_update_to_memory(self, db_session, sample_memories, sample_embeddings, tmp_path):
        """Test updating position to a specific memory."""
        with patch('graph.faiss_index.FAISSIndex.DEFAULT_INDEX_DIR', str(tmp_path / 'faiss')):
            position = UserPosition()
            position.initialize(db_session, strategy="origin")

            memory_id = sample_memories[0].id
            result = position.update_to_memory(db_session, str(memory_id))

            assert result is not None
            assert position.last_memory_id == str(memory_id)

    def test_return_to_center(self, db_session, sample_memories, sample_embeddings, tmp_path):
        """Test returning to center (centroid)."""
        with patch('graph.faiss_index.FAISSIndex.DEFAULT_INDEX_DIR', str(tmp_path / 'faiss')):
            position = UserPosition()
            position.initialize(db_session, strategy="origin")

            # Move to a different position
            new_pos = np.random.randn(768).astype(np.float32)
            position.update(new_pos)

            # Return to center
            result = position.return_to_center(db_session)

            # Should be at centroid
            expected_centroid = np.mean(sample_embeddings, axis=0)
            assert np.allclose(result, expected_centroid, atol=1e-5)

    def test_compute_distance(self, db_session):
        """Test computing distance from current position."""
        position = UserPosition()
        position.initialize(db_session, strategy="origin")

        target = np.ones(768, dtype=np.float32)
        distance = position.compute_distance(target)

        # Distance from origin to ones vector
        expected = np.linalg.norm(target)
        assert np.isclose(distance, expected)

    def test_compute_distance_not_initialized(self):
        """Test computing distance when not initialized."""
        position = UserPosition()
        target = np.ones(768, dtype=np.float32)

        with pytest.raises(RuntimeError, match="Position not initialized"):
            position.compute_distance(target)

    def test_to_dict(self, db_session):
        """Test serialization to dictionary."""
        position = UserPosition()
        position.initialize(db_session, strategy="origin")

        data = position.to_dict()

        assert 'position' in data
        assert 'last_updated' in data
        assert 'last_memory_id' in data
        assert 'is_initialized' in data
        assert data['is_initialized'] is True


class TestUserPositionGlobal:
    """Tests for global position management."""

    def test_get_user_position(self):
        """Test getting user position for a session."""
        clear_position("test_session")

        position = get_user_position("test_session")
        assert isinstance(position, UserPosition)
        assert not position.is_initialized()

        # Getting again should return same instance
        position2 = get_user_position("test_session")
        assert position is position2

    def test_clear_position(self):
        """Test clearing position for a session."""
        position = get_user_position("test_session")
        clear_position("test_session")

        # Should get a new instance
        position2 = get_user_position("test_session")
        assert position is not position2
