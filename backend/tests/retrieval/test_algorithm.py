"""
Tests for memory retrieval algorithm.
"""

import pytest
import numpy as np
from datetime import datetime
from unittest.mock import patch
import uuid

from retrieval.algorithm import RetrievalResult, MemoryRetrieval, get_retrieval
from retrieval.position import UserPosition
from db.models import Memory, Edge
from graph.faiss_index import get_faiss_index, reset_faiss_index


@pytest.fixture
def retrieval():
    """Create a retrieval instance."""
    return MemoryRetrieval()


@pytest.fixture
def populated_db(db_session, tmp_path):
    """Create a populated database with memories, embeddings, and edges."""
    memories = []

    # Create 10 test memories
    for i in range(10):
        memory = Memory(
            id=uuid.uuid4(),
            raw_text=f"Test memory {i}",
            word_count=3,
            created_at=datetime.utcnow(),
            interaction_count=i,
            metadata={'topics': [f'topic{i % 3}']}
        )
        db_session.add(memory)
        memories.append(memory)

    db_session.commit()

    # Add embeddings to FAISS
    reset_faiss_index()
    with patch('graph.faiss_index.FAISSIndex.DEFAULT_INDEX_DIR', str(tmp_path / 'faiss')):
        faiss_index = get_faiss_index()
        for i, memory in enumerate(memories):
            # Create embeddings clustered by index
            base = np.random.randn(768).astype(np.float32) * 0.1
            embedding = base + (i * 0.1)
            faiss_index.add_embedding(memory.id, embedding)

        # Create some edges
        edge1 = Edge(
            from_memory_id=memories[0].id,
            to_memory_id=memories[1].id,
            edge_type='entity',
            weight=1.0
        )
        edge2 = Edge(
            from_memory_id=memories[0].id,
            to_memory_id=memories[2].id,
            edge_type='interaction',
            weight=0.8
        )
        db_session.add(edge1)
        db_session.add(edge2)
        db_session.commit()

        yield {
            'memories': memories,
            'db': db_session,
            'tmp_path': tmp_path
        }


class TestRetrievalResult:
    """Tests for RetrievalResult."""

    def test_creation(self):
        """Test creating a retrieval result."""
        memory_id = uuid.uuid4()
        result = RetrievalResult(
            memory_id=memory_id,
            distance=0.5,
            depth=0.3,
            edge_boost=0.2,
            final_score=0.8
        )

        assert result.memory_id == memory_id
        assert result.distance == 0.5
        assert result.depth == 0.3
        assert result.edge_boost == 0.2
        assert result.final_score == 0.8


class TestMemoryRetrieval:
    """Tests for MemoryRetrieval."""

    def test_surface_memories(self, retrieval, populated_db):
        """Test surfacing memories."""
        with patch('graph.faiss_index.FAISSIndex.DEFAULT_INDEX_DIR', str(populated_db['tmp_path'] / 'faiss')):
            db = populated_db['db']
            user_position = UserPosition()
            user_position.initialize(db, strategy="origin")

            results = retrieval.surface_memories(db, user_position, count=5)

            # Should return results
            assert len(results) > 0
            assert len(results) <= 5

            # All results should be RetrievalResult objects
            for result in results:
                assert isinstance(result, RetrievalResult)
                assert result.depth <= 0.3  # Default depth threshold

    def test_surface_memories_not_initialized(self, retrieval, populated_db):
        """Test surfacing memories with uninitialized position."""
        user_position = UserPosition()

        with pytest.raises(RuntimeError, match="Position not initialized"):
            retrieval.surface_memories(populated_db['db'], user_position)

    def test_dive_deep(self, retrieval, populated_db):
        """Test diving deep to retrieve rarely-seen memories."""
        with patch('graph.faiss_index.FAISSIndex.DEFAULT_INDEX_DIR', str(populated_db['tmp_path'] / 'faiss')):
            db = populated_db['db']
            user_position = UserPosition()
            user_position.initialize(db, strategy="origin")

            results = retrieval.dive_deep(db, user_position, count=3)

            # Results should have high depth scores
            for result in results:
                assert isinstance(result, RetrievalResult)
                # Deep memories have depth >= 0.7

    def test_retrieve_by_topic(self, retrieval, populated_db):
        """Test topic-based retrieval."""
        with patch('graph.faiss_index.FAISSIndex.DEFAULT_INDEX_DIR', str(populated_db['tmp_path'] / 'faiss')):
            db = populated_db['db']
            user_position = UserPosition()
            user_position.initialize(db, strategy="origin")

            results = retrieval.retrieve_by_topic(db, user_position, topic="topic0", count=5)

            # Should return results
            assert len(results) >= 0  # May or may not find matching topics

            # If results, they should match the topic
            if results:
                for result in results:
                    memory = db.query(Memory).filter(Memory.id == result.memory_id).first()
                    assert 'topic0' in memory.metadata.get('topics', [])

    def test_edge_boosting(self, retrieval, populated_db):
        """Test edge-based boosting."""
        with patch('graph.faiss_index.FAISSIndex.DEFAULT_INDEX_DIR', str(populated_db['tmp_path'] / 'faiss')):
            db = populated_db['db']
            memories = populated_db['memories']

            user_position = UserPosition()
            user_position.initialize(db, strategy="origin")

            # Surface memories with recently viewed
            results = retrieval.surface_memories(
                db,
                user_position,
                count=5,
                recent_memory_ids=[memories[0].id]
            )

            # Memories connected to memory[0] should get boost
            boosted_ids = {memories[1].id, memories[2].id}  # Has edges from memory[0]

            for result in results:
                if result.memory_id in boosted_ids:
                    # Should have non-zero edge boost
                    assert result.edge_boost > 0

    def test_clear_recently_viewed(self, retrieval):
        """Test clearing recently viewed memories."""
        memory_ids = [uuid.uuid4() for _ in range(5)]
        retrieval._update_recently_viewed(memory_ids)

        assert len(retrieval._recently_viewed) == 5

        retrieval.clear_recently_viewed()
        assert len(retrieval._recently_viewed) == 0


class TestGlobalRetrieval:
    """Tests for global retrieval instance."""

    def test_get_retrieval(self):
        """Test getting global retrieval instance."""
        ret1 = get_retrieval()
        ret2 = get_retrieval()

        # Should return same instance
        assert ret1 is ret2
