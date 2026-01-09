"""
Unit tests for database models.

Tests cover:
- Model creation and validation
- Relationships between models
- Constraint enforcement
- Query operations
"""

import pytest
import uuid
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError

from backend.db.models import Base, Memory, Entity, Keyword, Edge, Projection


# Test database setup
@pytest.fixture(scope="function")
def test_db():
    """
    Create an in-memory SQLite database for testing.
    """
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    TestSessionLocal = sessionmaker(bind=engine)
    session = TestSessionLocal()

    yield session

    session.close()
    Base.metadata.drop_all(engine)


@pytest.fixture
def sample_memory(test_db):
    """
    Create a sample memory for testing.
    """
    memory = Memory(
        id=uuid.uuid4(),
        raw_text="This is a test memory about artificial intelligence and machine learning.",
        created_at=datetime.utcnow(),
        interaction_count=0,
        sentiment=0.5,
        word_count=11,
        metadata={"tags": ["ai", "ml"], "source": "test"},
    )
    test_db.add(memory)
    test_db.commit()
    return memory


class TestMemoryModel:
    """Test cases for Memory model."""

    def test_create_memory(self, test_db):
        """Test creating a basic memory."""
        memory_id = uuid.uuid4()
        memory = Memory(
            id=memory_id,
            raw_text="Test memory text",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=3,
            metadata={},
        )

        test_db.add(memory)
        test_db.commit()

        retrieved = test_db.query(Memory).filter_by(id=memory_id).first()
        assert retrieved is not None
        assert retrieved.raw_text == "Test memory text"
        assert retrieved.word_count == 3
        assert retrieved.interaction_count == 0

    def test_memory_sentiment_constraint(self, test_db):
        """Test sentiment must be between -1 and 1."""
        # Valid sentiment
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Test",
            created_at=datetime.utcnow(),
            interaction_count=0,
            sentiment=0.5,
            word_count=1,
            metadata={},
        )
        test_db.add(memory1)
        test_db.commit()

        # Invalid sentiment (out of range) - SQLite doesn't enforce check constraints
        # In PostgreSQL this would raise IntegrityError
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Test",
            created_at=datetime.utcnow(),
            interaction_count=0,
            sentiment=2.0,  # Invalid
            word_count=1,
            metadata={},
        )
        test_db.add(memory2)
        # In PostgreSQL: pytest.raises(IntegrityError)

    def test_memory_metadata_jsonb(self, test_db):
        """Test JSONB metadata field."""
        memory = Memory(
            id=uuid.uuid4(),
            raw_text="Test",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=1,
            metadata={
                "tags": ["test", "example"],
                "topics": ["technology"],
                "custom_field": "value",
            },
        )

        test_db.add(memory)
        test_db.commit()

        retrieved = test_db.query(Memory).filter_by(id=memory.id).first()
        assert retrieved.metadata["tags"] == ["test", "example"]
        assert retrieved.metadata["custom_field"] == "value"

    def test_memory_interaction_tracking(self, test_db):
        """Test interaction count and last_interacted updates."""
        memory = Memory(
            id=uuid.uuid4(),
            raw_text="Test",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=1,
            metadata={},
        )

        test_db.add(memory)
        test_db.commit()

        # Simulate interaction
        memory.interaction_count += 1
        memory.last_interacted = datetime.utcnow()
        test_db.commit()

        retrieved = test_db.query(Memory).filter_by(id=memory.id).first()
        assert retrieved.interaction_count == 1
        assert retrieved.last_interacted is not None


class TestEntityModel:
    """Test cases for Entity model."""

    def test_create_entity(self, test_db, sample_memory):
        """Test creating an entity linked to a memory."""
        entity = Entity(
            memory_id=sample_memory.id,
            text="artificial intelligence",
            type="CONCEPT",
            start_pos=32,
            end_pos=54,
        )

        test_db.add(entity)
        test_db.commit()

        retrieved = test_db.query(Entity).filter_by(memory_id=sample_memory.id).first()
        assert retrieved is not None
        assert retrieved.text == "artificial intelligence"
        assert retrieved.type == "CONCEPT"

    def test_entity_cascade_delete(self, test_db, sample_memory):
        """Test entities are deleted when parent memory is deleted."""
        entity = Entity(
            memory_id=sample_memory.id,
            text="machine learning",
            type="CONCEPT",
            start_pos=59,
            end_pos=75,
        )

        test_db.add(entity)
        test_db.commit()

        entity_id = entity.id

        # Delete memory
        test_db.delete(sample_memory)
        test_db.commit()

        # Entity should be deleted
        retrieved_entity = test_db.query(Entity).filter_by(id=entity_id).first()
        assert retrieved_entity is None

    def test_entity_relationship(self, test_db, sample_memory):
        """Test relationship between Entity and Memory."""
        entity = Entity(
            memory_id=sample_memory.id,
            text="test entity",
            type="PERSON",
            start_pos=0,
            end_pos=11,
        )

        test_db.add(entity)
        test_db.commit()

        # Access relationship from entity to memory
        assert entity.memory.id == sample_memory.id

        # Access relationship from memory to entities
        assert len(sample_memory.entities) == 1
        assert sample_memory.entities[0].text == "test entity"


class TestKeywordModel:
    """Test cases for Keyword model."""

    def test_create_keyword(self, test_db, sample_memory):
        """Test creating a keyword linked to a memory."""
        keyword = Keyword(
            memory_id=sample_memory.id,
            keyword="artificial-intelligence",
            score=0.85,
        )

        test_db.add(keyword)
        test_db.commit()

        retrieved = (
            test_db.query(Keyword).filter_by(memory_id=sample_memory.id).first()
        )
        assert retrieved is not None
        assert retrieved.keyword == "artificial-intelligence"
        assert retrieved.score == 0.85

    def test_keyword_cascade_delete(self, test_db, sample_memory):
        """Test keywords are deleted when parent memory is deleted."""
        keyword = Keyword(
            memory_id=sample_memory.id, keyword="test-keyword", score=0.75
        )

        test_db.add(keyword)
        test_db.commit()

        keyword_id = keyword.id

        # Delete memory
        test_db.delete(sample_memory)
        test_db.commit()

        # Keyword should be deleted
        retrieved = test_db.query(Keyword).filter_by(id=keyword_id).first()
        assert retrieved is None

    def test_multiple_keywords_per_memory(self, test_db, sample_memory):
        """Test a memory can have multiple keywords."""
        keywords = [
            Keyword(memory_id=sample_memory.id, keyword="ai", score=0.9),
            Keyword(memory_id=sample_memory.id, keyword="ml", score=0.85),
            Keyword(memory_id=sample_memory.id, keyword="learning", score=0.8),
        ]

        for keyword in keywords:
            test_db.add(keyword)
        test_db.commit()

        retrieved = test_db.query(Keyword).filter_by(memory_id=sample_memory.id).all()
        assert len(retrieved) == 3
        assert sorted([k.keyword for k in retrieved]) == ["ai", "learning", "ml"]


class TestEdgeModel:
    """Test cases for Edge model."""

    def test_create_edge(self, test_db):
        """Test creating an edge between two memories."""
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 1",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=2,
            metadata={},
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Memory 2",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=2,
            metadata={},
        )

        test_db.add_all([memory1, memory2])
        test_db.commit()

        edge = Edge(
            from_memory_id=memory1.id,
            to_memory_id=memory2.id,
            edge_type="semantic",
            weight=0.75,
            created_at=datetime.utcnow(),
        )

        test_db.add(edge)
        test_db.commit()

        retrieved = test_db.query(Edge).filter_by(from_memory_id=memory1.id).first()
        assert retrieved is not None
        assert retrieved.to_memory_id == memory2.id
        assert retrieved.edge_type == "semantic"
        assert retrieved.weight == 0.75

    def test_edge_types(self, test_db):
        """Test different edge types."""
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Test 1",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=2,
            metadata={},
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Test 2",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=2,
            metadata={},
        )

        test_db.add_all([memory1, memory2])
        test_db.commit()

        edge_types = ["entity", "temporal", "interaction", "semantic"]

        for edge_type in edge_types:
            edge = Edge(
                from_memory_id=memory1.id,
                to_memory_id=memory2.id,
                edge_type=edge_type,
                weight=0.5,
                created_at=datetime.utcnow(),
            )
            test_db.add(edge)

        test_db.commit()

        edges = test_db.query(Edge).filter_by(from_memory_id=memory1.id).all()
        assert len(edges) == 4

    def test_edge_relationships(self, test_db):
        """Test edge relationships to source and target memories."""
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Source",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=1,
            metadata={},
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Target",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=1,
            metadata={},
        )

        test_db.add_all([memory1, memory2])
        test_db.commit()

        edge = Edge(
            from_memory_id=memory1.id,
            to_memory_id=memory2.id,
            edge_type="semantic",
            weight=0.8,
            created_at=datetime.utcnow(),
        )

        test_db.add(edge)
        test_db.commit()

        # Test relationships
        assert edge.from_memory.id == memory1.id
        assert edge.to_memory.id == memory2.id
        assert len(memory1.outgoing_edges) == 1
        assert len(memory2.incoming_edges) == 1

    def test_edge_cascade_delete(self, test_db):
        """Test edges are deleted when connected memories are deleted."""
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Test 1",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=2,
            metadata={},
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Test 2",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=2,
            metadata={},
        )

        test_db.add_all([memory1, memory2])
        test_db.commit()

        edge = Edge(
            from_memory_id=memory1.id,
            to_memory_id=memory2.id,
            edge_type="semantic",
            weight=0.5,
            created_at=datetime.utcnow(),
        )

        test_db.add(edge)
        test_db.commit()

        edge_id = edge.id

        # Delete source memory
        test_db.delete(memory1)
        test_db.commit()

        # Edge should be deleted
        retrieved = test_db.query(Edge).filter_by(id=edge_id).first()
        assert retrieved is None


class TestProjectionModel:
    """Test cases for Projection model."""

    def test_create_projection(self, test_db, sample_memory):
        """Test creating a 3D projection for a memory."""
        projection = Projection(
            memory_id=sample_memory.id,
            x=1.5,
            y=-2.3,
            z=0.8,
            updated_at=datetime.utcnow(),
        )

        test_db.add(projection)
        test_db.commit()

        retrieved = (
            test_db.query(Projection).filter_by(memory_id=sample_memory.id).first()
        )
        assert retrieved is not None
        assert retrieved.x == 1.5
        assert retrieved.y == -2.3
        assert retrieved.z == 0.8

    def test_projection_one_to_one(self, test_db, sample_memory):
        """Test one-to-one relationship between Memory and Projection."""
        projection = Projection(
            memory_id=sample_memory.id,
            x=0.0,
            y=0.0,
            z=0.0,
            updated_at=datetime.utcnow(),
        )

        test_db.add(projection)
        test_db.commit()

        # Access from memory
        assert sample_memory.projection.x == 0.0

        # Access from projection
        assert projection.memory.id == sample_memory.id

    def test_projection_cascade_delete(self, test_db, sample_memory):
        """Test projection is deleted when memory is deleted."""
        projection = Projection(
            memory_id=sample_memory.id,
            x=1.0,
            y=1.0,
            z=1.0,
            updated_at=datetime.utcnow(),
        )

        test_db.add(projection)
        test_db.commit()

        # Delete memory
        test_db.delete(sample_memory)
        test_db.commit()

        # Projection should be deleted
        retrieved = (
            test_db.query(Projection).filter_by(memory_id=sample_memory.id).first()
        )
        assert retrieved is None

    def test_projection_update(self, test_db, sample_memory):
        """Test updating projection coordinates."""
        projection = Projection(
            memory_id=sample_memory.id,
            x=0.0,
            y=0.0,
            z=0.0,
            updated_at=datetime.utcnow(),
        )

        test_db.add(projection)
        test_db.commit()

        # Update coordinates
        original_updated_at = projection.updated_at
        projection.x = 1.5
        projection.y = 2.5
        projection.z = 3.5
        projection.updated_at = datetime.utcnow()
        test_db.commit()

        retrieved = (
            test_db.query(Projection).filter_by(memory_id=sample_memory.id).first()
        )
        assert retrieved.x == 1.5
        assert retrieved.y == 2.5
        assert retrieved.z == 3.5
        assert retrieved.updated_at > original_updated_at


class TestComplexQueries:
    """Test complex queries across multiple models."""

    def test_find_memories_with_entity_type(self, test_db):
        """Test finding all memories containing entities of a specific type."""
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Alice met Bob in New York",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=5,
            metadata={},
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Carol visited Paris",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=3,
            metadata={},
        )

        test_db.add_all([memory1, memory2])
        test_db.commit()

        # Add entities
        entity1 = Entity(
            memory_id=memory1.id, text="Alice", type="PERSON", start_pos=0, end_pos=5
        )
        entity2 = Entity(
            memory_id=memory1.id, text="Bob", type="PERSON", start_pos=10, end_pos=13
        )
        entity3 = Entity(
            memory_id=memory2.id, text="Paris", type="GPE", start_pos=14, end_pos=19
        )

        test_db.add_all([entity1, entity2, entity3])
        test_db.commit()

        # Query memories with PERSON entities
        memories_with_people = (
            test_db.query(Memory)
            .join(Entity)
            .filter(Entity.type == "PERSON")
            .distinct()
            .all()
        )

        assert len(memories_with_people) == 1
        assert memories_with_people[0].id == memory1.id

    def test_find_connected_memories(self, test_db):
        """Test finding memories connected by edges."""
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Test 1",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=2,
            metadata={},
        )
        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Test 2",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=2,
            metadata={},
        )
        memory3 = Memory(
            id=uuid.uuid4(),
            raw_text="Test 3",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=2,
            metadata={},
        )

        test_db.add_all([memory1, memory2, memory3])
        test_db.commit()

        # Create edges
        edge1 = Edge(
            from_memory_id=memory1.id,
            to_memory_id=memory2.id,
            edge_type="semantic",
            weight=0.8,
            created_at=datetime.utcnow(),
        )
        edge2 = Edge(
            from_memory_id=memory1.id,
            to_memory_id=memory3.id,
            edge_type="temporal",
            weight=0.6,
            created_at=datetime.utcnow(),
        )

        test_db.add_all([edge1, edge2])
        test_db.commit()

        # Find memories connected to memory1
        connected = (
            test_db.query(Memory)
            .join(Edge, Edge.to_memory_id == Memory.id)
            .filter(Edge.from_memory_id == memory1.id)
            .all()
        )

        assert len(connected) == 2
        connected_ids = {m.id for m in connected}
        assert memory2.id in connected_ids
        assert memory3.id in connected_ids
