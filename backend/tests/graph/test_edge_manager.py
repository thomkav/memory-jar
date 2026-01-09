"""
Tests for edge management operations.

Tests cover:
- Entity edge creation (co-occurrence)
- Temporal edge creation (24-hour window)
- Interaction edge creation and strengthening
- Edge queries by memory and type
- Edge weight updates
- Edge deletion
"""
import pytest
from datetime import datetime, timedelta
import uuid

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from db.models import Base, Memory, Entity, Edge
from graph.edge_manager import EdgeManager


@pytest.fixture
def db_session():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def edge_manager(db_session):
    """Create an EdgeManager instance."""
    return EdgeManager(db_session)


@pytest.fixture
def sample_memory(db_session):
    """Create a sample memory."""
    memory = Memory(
        id=uuid.uuid4(),
        raw_text="This is a test memory about New York.",
        created_at=datetime.utcnow(),
        word_count=7,
        metadata={}
    )
    db_session.add(memory)
    db_session.commit()
    return memory


@pytest.fixture
def memory_with_entities(db_session):
    """Create a memory with entities."""
    memory = Memory(
        id=uuid.uuid4(),
        raw_text="Apple Inc. is located in California.",
        created_at=datetime.utcnow(),
        word_count=6,
        metadata={}
    )
    db_session.add(memory)
    db_session.flush()

    # Add entities
    entity1 = Entity(
        memory_id=memory.id,
        text="Apple Inc.",
        type="ORG",
        start_pos=0,
        end_pos=10
    )
    entity2 = Entity(
        memory_id=memory.id,
        text="California",
        type="GPE",
        start_pos=25,
        end_pos=35
    )
    db_session.add(entity1)
    db_session.add(entity2)
    db_session.commit()

    return memory


class TestEntityEdgeCreation:
    """Test entity edge creation (co-occurrence detection)."""

    def test_create_entity_edges_no_entities(self, edge_manager, sample_memory):
        """Test creating entity edges for memory with no entities."""
        count = edge_manager.create_entity_edges(sample_memory.id)

        assert count == 0

    def test_create_entity_edges_no_matching_memories(self, edge_manager, memory_with_entities):
        """Test creating entity edges when no other memories share entities."""
        count = edge_manager.create_entity_edges(memory_with_entities.id)

        assert count == 0

    def test_create_entity_edges_with_match(self, edge_manager, db_session):
        """Test creating entity edges when memories share entities."""
        # Create first memory with entities
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Apple Inc. released a new product.",
            created_at=datetime.utcnow(),
            word_count=6,
            metadata={}
        )
        db_session.add(memory1)
        db_session.flush()

        entity1 = Entity(
            memory_id=memory1.id,
            text="Apple Inc.",
            type="ORG",
            start_pos=0,
            end_pos=10
        )
        db_session.add(entity1)
        db_session.commit()

        # Create second memory with same entity
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Apple Inc. stock is rising.",
            created_at=datetime.utcnow(),
            word_count=5,
            metadata={}
        )
        db_session.add(memory2)
        db_session.flush()

        entity2 = Entity(
            memory_id=memory2.id,
            text="Apple Inc.",
            type="ORG",
            start_pos=0,
            end_pos=10
        )
        db_session.add(entity2)
        db_session.commit()

        # Create entity edges for memory2
        count = edge_manager.create_entity_edges(memory2.id)

        assert count == 1

        # Verify edge was created
        edges = edge_manager.get_edges_for_memory(memory2.id, edge_type="entity")
        assert len(edges) == 1
        assert edges[0][0] == memory1.id
        assert edges[0][1] == "entity"
        assert edges[0][2] == 1.0

    def test_create_entity_edges_case_insensitive(self, edge_manager, db_session):
        """Test that entity matching is case-insensitive."""
        # Memory with "apple inc."
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="apple inc. is a tech company.",
            created_at=datetime.utcnow(),
            word_count=6,
            metadata={}
        )
        db_session.add(memory1)
        db_session.flush()

        entity1 = Entity(
            memory_id=memory1.id,
            text="apple inc.",
            type="ORG",
            start_pos=0,
            end_pos=10
        )
        db_session.add(entity1)
        db_session.commit()

        # Memory with "Apple Inc."
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Apple Inc. is innovative.",
            created_at=datetime.utcnow(),
            word_count=4,
            metadata={}
        )
        db_session.add(memory2)
        db_session.flush()

        entity2 = Entity(
            memory_id=memory2.id,
            text="Apple Inc.",
            type="ORG",
            start_pos=0,
            end_pos=10
        )
        db_session.add(entity2)
        db_session.commit()

        # Should create edge despite case difference
        count = edge_manager.create_entity_edges(memory2.id)

        assert count == 1

    def test_create_entity_edges_multiple_matches(self, edge_manager, db_session):
        """Test creating entity edges with multiple matching memories."""
        # Create 3 memories all sharing "Tesla"
        memories = []
        for i in range(3):
            memory = Memory(
                id=uuid.uuid4(),
                raw_text=f"Tesla note {i}",
                created_at=datetime.utcnow(),
                word_count=3,
                metadata={}
            )
            db_session.add(memory)
            db_session.flush()

            entity = Entity(
                memory_id=memory.id,
                text="Tesla",
                type="ORG",
                start_pos=0,
                end_pos=5
            )
            db_session.add(entity)
            memories.append(memory)

        db_session.commit()

        # Create edges for last memory
        count = edge_manager.create_entity_edges(memories[2].id)

        # Should create edges to both other memories
        assert count == 2

    def test_create_entity_edges_no_duplicates(self, edge_manager, db_session):
        """Test that duplicate edges are not created."""
        # Create memories with shared entity
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Tesla note 1",
            created_at=datetime.utcnow(),
            word_count=3,
            metadata={}
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Tesla note 2",
            created_at=datetime.utcnow(),
            word_count=3,
            metadata={}
        )
        db_session.add_all([memory1, memory2])
        db_session.flush()

        for memory in [memory1, memory2]:
            entity = Entity(
                memory_id=memory.id,
                text="Tesla",
                type="ORG",
                start_pos=0,
                end_pos=5
            )
            db_session.add(entity)

        db_session.commit()

        # Create edges twice
        count1 = edge_manager.create_entity_edges(memory2.id)
        count2 = edge_manager.create_entity_edges(memory2.id)

        assert count1 == 1
        assert count2 == 0  # No new edges


class TestTemporalEdgeCreation:
    """Test temporal edge creation (24-hour window)."""

    def test_create_temporal_edges_within_window(self, edge_manager, db_session):
        """Test creating temporal edges for memories within 24 hours."""
        base_time = datetime.utcnow()

        # Create memories at different times
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 1",
            created_at=base_time,
            word_count=2,
            metadata={}
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 2",
            created_at=base_time + timedelta(hours=6),
            word_count=2,
            metadata={}
        )
        memory3 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 3",
            created_at=base_time + timedelta(hours=12),
            word_count=2,
            metadata={}
        )

        db_session.add_all([memory1, memory2, memory3])
        db_session.commit()

        # Create temporal edges for memory2
        count = edge_manager.create_temporal_edges(memory2.id)

        # Should have edges to both memory1 and memory3
        assert count == 2

    def test_create_temporal_edges_outside_window(self, edge_manager, db_session):
        """Test that memories outside 24-hour window don't get edges."""
        base_time = datetime.utcnow()

        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 1",
            created_at=base_time,
            word_count=2,
            metadata={}
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 2",
            created_at=base_time + timedelta(hours=25),  # Outside window
            word_count=2,
            metadata={}
        )

        db_session.add_all([memory1, memory2])
        db_session.commit()

        count = edge_manager.create_temporal_edges(memory2.id)

        assert count == 0

    def test_temporal_edge_weight_decay(self, edge_manager, db_session):
        """Test that temporal edge weight decays with time."""
        base_time = datetime.utcnow()

        # Create memories at different time distances
        memory_center = Memory(
            id=uuid.uuid4(),
            raw_text="Center memory",
            created_at=base_time,
            word_count=2,
            metadata={}
        )
        memory_close = Memory(
            id=uuid.uuid4(),
            raw_text="Close memory",
            created_at=base_time + timedelta(hours=1),
            word_count=2,
            metadata={}
        )
        memory_far = Memory(
            id=uuid.uuid4(),
            raw_text="Far memory",
            created_at=base_time + timedelta(hours=20),
            word_count=2,
            metadata={}
        )

        db_session.add_all([memory_center, memory_close, memory_far])
        db_session.commit()

        # Create temporal edges
        edge_manager.create_temporal_edges(memory_center.id)

        # Get edges
        edges = edge_manager.get_edges_for_memory(memory_center.id, edge_type="temporal")

        # Find weights for close and far memories
        weights = {edge[0]: edge[2] for edge in edges}

        # Close memory should have higher weight than far memory
        assert weights[memory_close.id] > weights[memory_far.id]
        # Close memory should have weight close to 1.0
        assert weights[memory_close.id] > 0.9
        # Far memory should have significantly lower weight
        assert weights[memory_far.id] < 0.3


class TestInteractionEdgeCreation:
    """Test interaction edge creation and strengthening."""

    def test_create_interaction_edge_new(self, edge_manager, db_session):
        """Test creating a new interaction edge."""
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 1",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 2",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        db_session.add_all([memory1, memory2])
        db_session.commit()

        result = edge_manager.create_interaction_edge(memory1.id, memory2.id)

        assert result is True

        edges = edge_manager.get_edges_for_memory(memory1.id, edge_type="interaction")
        assert len(edges) == 1
        assert edges[0][2] == 1.0  # Base weight

    def test_strengthen_interaction_edge(self, edge_manager, db_session):
        """Test strengthening an existing interaction edge."""
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 1",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 2",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        db_session.add_all([memory1, memory2])
        db_session.commit()

        # Create edge
        edge_manager.create_interaction_edge(memory1.id, memory2.id)

        # Strengthen it
        edge_manager.create_interaction_edge(memory1.id, memory2.id)
        edge_manager.create_interaction_edge(memory1.id, memory2.id)

        # Check weight increased
        edges = edge_manager.get_edges_for_memory(memory1.id, edge_type="interaction")
        assert len(edges) == 1
        assert edges[0][2] == 2.0  # 1.0 + 0.5 + 0.5

    def test_interaction_edge_same_memory(self, edge_manager, db_session):
        """Test that interaction edge with same memory is rejected."""
        memory = Memory(
            id=uuid.uuid4(),
            raw_text="Memory",
            created_at=datetime.utcnow(),
            word_count=1,
            metadata={}
        )
        db_session.add(memory)
        db_session.commit()

        result = edge_manager.create_interaction_edge(memory.id, memory.id)

        assert result is False


class TestSemanticEdgeCreation:
    """Test semantic edge creation."""

    def test_create_semantic_edge(self, edge_manager, db_session):
        """Test creating a semantic edge."""
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 1",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 2",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        db_session.add_all([memory1, memory2])
        db_session.commit()

        result = edge_manager.create_semantic_edge(memory1.id, memory2.id, weight=0.8)

        assert result is True

        edges = edge_manager.get_edges_for_memory(memory1.id, edge_type="semantic")
        assert len(edges) == 1
        assert edges[0][2] == 0.8

    def test_create_semantic_edge_invalid_weight(self, edge_manager, db_session):
        """Test that negative weight is rejected."""
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 1",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 2",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        db_session.add_all([memory1, memory2])
        db_session.commit()

        result = edge_manager.create_semantic_edge(memory1.id, memory2.id, weight=-1.0)

        assert result is False


class TestEdgeQueries:
    """Test edge query functions."""

    def test_get_edges_for_memory(self, edge_manager, db_session):
        """Test getting all edges for a memory."""
        # Create memories
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 1",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 2",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        memory3 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 3",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        db_session.add_all([memory1, memory2, memory3])
        db_session.commit()

        # Create different edge types
        edge_manager.create_interaction_edge(memory1.id, memory2.id)
        edge_manager.create_semantic_edge(memory1.id, memory3.id)

        edges = edge_manager.get_edges_for_memory(memory1.id)

        assert len(edges) == 2
        edge_types = [e[1] for e in edges]
        assert "interaction" in edge_types
        assert "semantic" in edge_types

    def test_get_edges_by_type(self, edge_manager, db_session):
        """Test filtering edges by type."""
        # Create memories
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 1",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 2",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        memory3 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 3",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        db_session.add_all([memory1, memory2, memory3])
        db_session.commit()

        # Create edges
        edge_manager.create_interaction_edge(memory1.id, memory2.id)
        edge_manager.create_semantic_edge(memory1.id, memory3.id)

        # Query specific type
        interaction_edges = edge_manager.get_edges_by_type(memory1.id, "interaction")

        assert len(interaction_edges) == 1
        assert interaction_edges[0][0] == memory2.id

    def test_get_edges_bidirectional(self, edge_manager, db_session):
        """Test that edges are found regardless of direction."""
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 1",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 2",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        db_session.add_all([memory1, memory2])
        db_session.commit()

        # Create edge from memory1 to memory2
        edge_manager.create_interaction_edge(memory1.id, memory2.id)

        # Should find edge from both memories
        edges1 = edge_manager.get_edges_for_memory(memory1.id)
        edges2 = edge_manager.get_edges_for_memory(memory2.id)

        assert len(edges1) == 1
        assert len(edges2) == 1


class TestEdgeWeightUpdate:
    """Test updating edge weights."""

    def test_update_edge_weight(self, edge_manager, db_session):
        """Test updating an edge weight."""
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 1",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 2",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        db_session.add_all([memory1, memory2])
        db_session.commit()

        # Create edge
        edge_manager.create_interaction_edge(memory1.id, memory2.id)

        # Update weight
        result = edge_manager.update_edge_weight(
            memory1.id,
            memory2.id,
            "interaction",
            2.5
        )

        assert result is True

        # Verify new weight
        edges = edge_manager.get_edges_for_memory(memory1.id, edge_type="interaction")
        assert edges[0][2] == 2.5

    def test_update_nonexistent_edge(self, edge_manager, db_session):
        """Test updating a non-existent edge."""
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 1",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 2",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        db_session.add_all([memory1, memory2])
        db_session.commit()

        result = edge_manager.update_edge_weight(
            memory1.id,
            memory2.id,
            "interaction",
            2.0
        )

        assert result is False


class TestEdgeDeletion:
    """Test edge deletion."""

    def test_delete_edge(self, edge_manager, db_session):
        """Test deleting an edge."""
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 1",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 2",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        db_session.add_all([memory1, memory2])
        db_session.commit()

        # Create edge
        edge_manager.create_interaction_edge(memory1.id, memory2.id)

        # Delete it
        result = edge_manager.delete_edge(memory1.id, memory2.id, "interaction")

        assert result is True

        # Verify it's gone
        edges = edge_manager.get_edges_for_memory(memory1.id)
        assert len(edges) == 0


class TestEdgeStats:
    """Test edge statistics."""

    def test_get_edge_stats(self, edge_manager, db_session):
        """Test getting edge statistics."""
        # Create memories
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 1",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 2",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        memory3 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 3",
            created_at=datetime.utcnow(),
            word_count=2,
            metadata={}
        )
        db_session.add_all([memory1, memory2, memory3])
        db_session.commit()

        # Create different edge types
        edge_manager.create_interaction_edge(memory1.id, memory2.id)
        edge_manager.create_semantic_edge(memory1.id, memory3.id)

        stats = edge_manager.get_edge_stats(memory1.id)

        assert stats['total'] == 2
        assert stats['interaction'] == 1
        assert stats['semantic'] == 1
        assert stats['entity'] == 0
        assert stats['temporal'] == 0


class TestCreateAllEdges:
    """Test creating all edges at once."""

    def test_create_all_edges_for_memory(self, edge_manager, db_session):
        """Test creating all applicable edges for a memory."""
        base_time = datetime.utcnow()

        # Create memory with entity
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Tesla is innovative",
            created_at=base_time,
            word_count=3,
            metadata={}
        )
        db_session.add(memory1)
        db_session.flush()

        entity1 = Entity(
            memory_id=memory1.id,
            text="Tesla",
            type="ORG",
            start_pos=0,
            end_pos=5
        )
        db_session.add(entity1)
        db_session.commit()

        # Create new memory with same entity and close time
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Tesla stock rising",
            created_at=base_time + timedelta(hours=2),
            word_count=3,
            metadata={}
        )
        db_session.add(memory2)
        db_session.flush()

        entity2 = Entity(
            memory_id=memory2.id,
            text="Tesla",
            type="ORG",
            start_pos=0,
            end_pos=5
        )
        db_session.add(entity2)
        db_session.commit()

        # Create all edges for memory2
        result = edge_manager.create_all_edges_for_memory(memory2.id)

        # Should have both entity and temporal edges
        assert result['entity'] == 1
        assert result['temporal'] == 1
        assert result['total'] == 2

        # Verify edges exist
        all_edges = edge_manager.get_edges_for_memory(memory2.id)
        assert len(all_edges) == 2
        edge_types = [e[1] for e in all_edges]
        assert "entity" in edge_types
        assert "temporal" in edge_types
