"""
Tests for depth calculation.
"""

import pytest
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import patch
import uuid

from retrieval.depth import DepthCalculator, DepthFilter, get_depth_calculator
from db.models import Memory
from graph.faiss_index import get_faiss_index, reset_faiss_index


@pytest.fixture
def depth_calculator():
    """Create a depth calculator instance."""
    return DepthCalculator()


@pytest.fixture
def sample_memory(db_session):
    """Create a sample memory."""
    memory = Memory(
        id=uuid.uuid4(),
        raw_text="Test memory",
        word_count=2,
        created_at=datetime.utcnow() - timedelta(days=10),
        last_interacted=datetime.utcnow() - timedelta(days=5),
        interaction_count=3,
        metadata={}
    )
    db_session.add(memory)
    db_session.commit()
    return memory


class TestDepthCalculator:
    """Tests for DepthCalculator."""

    def test_compute_distance_component(self, depth_calculator):
        """Test distance component calculation."""
        user_pos = np.zeros(768, dtype=np.float32)
        memory_emb = np.ones(768, dtype=np.float32)

        distance_comp = depth_calculator._compute_distance_component(user_pos, memory_emb)

        assert 0.0 <= distance_comp <= 1.0
        assert distance_comp > 0  # Should be non-zero

    def test_compute_time_component(self, depth_calculator, sample_memory):
        """Test time-based depth component."""
        time_comp = depth_calculator._compute_time_component(sample_memory)

        assert 0.0 <= time_comp <= 1.0
        # Should have some depth since it hasn't been interacted with in 5 days
        assert time_comp > 0

    def test_compute_pin_component_unpinned(self, depth_calculator, sample_memory):
        """Test pin component for unpinned memory."""
        pin_comp = depth_calculator._compute_pin_component(sample_memory)

        # Unpinned memory should have high inverse pin weight (approaching 1.0)
        assert pin_comp >= 0.0

    def test_compute_pin_component_pinned(self, depth_calculator, db_session):
        """Test pin component for pinned memory."""
        pinned_memory = Memory(
            id=uuid.uuid4(),
            raw_text="Pinned memory",
            word_count=2,
            created_at=datetime.utcnow(),
            interaction_count=0,
            metadata={'pinned': True}
        )
        db_session.add(pinned_memory)
        db_session.commit()

        pin_comp = depth_calculator._compute_pin_component(pinned_memory)

        # Pinned memory should have low inverse pin weight
        assert pin_comp < 0.5

    def test_compute_pin_component_high_interaction(self, depth_calculator, db_session):
        """Test pin component for high-interaction memory."""
        high_interaction = Memory(
            id=uuid.uuid4(),
            raw_text="High interaction memory",
            word_count=3,
            created_at=datetime.utcnow(),
            interaction_count=15,  # >= 10
            metadata={}
        )
        db_session.add(high_interaction)
        db_session.commit()

        pin_comp = depth_calculator._compute_pin_component(high_interaction)

        # High interaction should reduce depth
        assert pin_comp < 1.0

    def test_normalize_depth(self, depth_calculator):
        """Test depth normalization."""
        # Test clamping
        assert depth_calculator._normalize_depth(-0.5) == 0.0
        assert depth_calculator._normalize_depth(1.5) == 1.0
        assert depth_calculator._normalize_depth(0.5) == 0.5

    def test_compute_depths_batch(self, depth_calculator, db_session, sample_memory, tmp_path):
        """Test batch depth computation."""
        # Add more memories
        memories = [sample_memory]
        for i in range(3):
            memory = Memory(
                id=uuid.uuid4(),
                raw_text=f"Memory {i}",
                word_count=2,
                created_at=datetime.utcnow(),
                interaction_count=i,
                metadata={}
            )
            db_session.add(memory)
            memories.append(memory)
        db_session.commit()

        # Add embeddings to FAISS
        reset_faiss_index()
        with patch('graph.faiss_index.FAISSIndex.DEFAULT_INDEX_DIR', str(tmp_path / 'faiss')):
            faiss_index = get_faiss_index()
            for memory in memories:
                embedding = np.random.randn(768).astype(np.float32)
                faiss_index.add_embedding(memory.id, embedding)

            # Compute depths
            memory_ids = [m.id for m in memories]
            user_position = np.zeros(768, dtype=np.float32)

            depths = depth_calculator.compute_depths_batch(
                db_session, memory_ids, user_position
            )

            assert len(depths) == len(memories)
            for memory_id, depth in depths.items():
                assert 0.0 <= depth <= 1.0


class TestDepthFilter:
    """Tests for DepthFilter."""

    def test_filter_surface(self, db_session, tmp_path):
        """Test filtering surface memories."""
        # Create memories with varying characteristics
        memories = []
        for i in range(5):
            memory = Memory(
                id=uuid.uuid4(),
                raw_text=f"Memory {i}",
                word_count=2,
                created_at=datetime.utcnow() - timedelta(days=i*10),
                interaction_count=5-i,
                metadata={}
            )
            db_session.add(memory)
            memories.append(memory)
        db_session.commit()

        # Add embeddings
        reset_faiss_index()
        with patch('graph.faiss_index.FAISSIndex.DEFAULT_INDEX_DIR', str(tmp_path / 'faiss')):
            faiss_index = get_faiss_index()
            for i, memory in enumerate(memories):
                # Create embeddings with varying distances from origin
                embedding = np.random.randn(768).astype(np.float32) * (i + 1) * 0.1
                faiss_index.add_embedding(memory.id, embedding)

            # Filter
            depth_filter = DepthFilter()
            memory_ids = [m.id for m in memories]
            user_position = np.zeros(768, dtype=np.float32)

            surface_results = depth_filter.filter_surface(
                db_session, memory_ids, user_position
            )

            # Should return some results
            assert len(surface_results) > 0

            # All results should have depth <= threshold
            for memory_id, depth in surface_results:
                assert depth <= 0.3


class TestGlobalDepthCalculator:
    """Tests for global depth calculator."""

    def test_get_depth_calculator(self):
        """Test getting global depth calculator."""
        calc1 = get_depth_calculator()
        calc2 = get_depth_calculator()

        # Should return same instance
        assert calc1 is calc2
