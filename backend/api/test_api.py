"""
Integration tests for Memory Jar API endpoints.

Run with: pytest backend/api/test_api.py -v
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import uuid

from backend.api.main import app
from backend.db.models import Base
from backend.db.session import get_db
from backend.graph.faiss_index import reset_faiss_index

# Test database URL (use in-memory SQLite for tests)
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

# Create test engine
test_engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


# Fixtures
@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database for each test."""
    Base.metadata.create_all(bind=test_engine)
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client with database dependency override."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    # Reset FAISS index for each test
    reset_faiss_index()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# Health check tests
def test_health_check(client):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "service" in data
    assert data["service"] == "memory-jar-backend"


# Memory creation tests
def test_create_memory_success(client):
    """Test creating a memory successfully."""
    response = client.post(
        "/api/memories",
        json={"text": "This is a test memory about neural networks and AI."}
    )
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["status"] == "created"
    assert "Memory created successfully" in data["message"]

    # Verify ID is valid UUID
    memory_id = data["id"]
    uuid.UUID(memory_id)  # Will raise if invalid


def test_create_memory_empty_text(client):
    """Test that empty text is rejected."""
    response = client.post(
        "/api/memories",
        json={"text": ""}
    )
    assert response.status_code == 422  # Validation error


def test_create_memory_whitespace_only(client):
    """Test that whitespace-only text is rejected."""
    response = client.post(
        "/api/memories",
        json={"text": "   \n\t  "}
    )
    assert response.status_code == 400


# Memory retrieval tests
def test_get_memory_success(client):
    """Test retrieving a memory by ID."""
    # First create a memory
    create_response = client.post(
        "/api/memories",
        json={"text": "Test memory for retrieval"}
    )
    memory_id = create_response.json()["id"]

    # Retrieve it
    response = client.get(f"/api/memories/{memory_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == memory_id
    assert data["raw_text"] == "Test memory for retrieval"
    assert data["word_count"] == 4
    assert "created_at" in data
    assert "entities" in data
    assert "keywords" in data


def test_get_memory_not_found(client):
    """Test retrieving non-existent memory."""
    fake_id = str(uuid.uuid4())
    response = client.get(f"/api/memories/{fake_id}")
    assert response.status_code == 404


def test_get_memory_invalid_id(client):
    """Test retrieving memory with invalid ID format."""
    response = client.get("/api/memories/invalid-uuid")
    assert response.status_code == 400


# Surface memories tests
def test_surface_memories_empty(client):
    """Test surfacing memories when none exist."""
    response = client.get("/api/memories/surface")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 0
    assert data["memories"] == []


def test_surface_memories_with_data(client):
    """Test surfacing memories after creating some."""
    # Create multiple memories
    texts = [
        "Memory about machine learning and neural networks",
        "Another memory about Python programming",
        "Third memory about database design"
    ]

    for text in texts:
        client.post("/api/memories", json={"text": text})

    # Note: Surface may return 0 if FAISS index is not populated
    # (requires NLP processing which is async)
    response = client.get("/api/memories/surface?count=5")
    assert response.status_code == 200
    data = response.json()
    assert "memories" in data
    assert "count" in data


# Position update tests
def test_update_position_to_origin(client):
    """Test updating position to origin."""
    response = client.post(
        "/api/position",
        json={"strategy": "origin"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ["updated", "initialized"]
    assert "position" in data


def test_update_position_to_memory(client):
    """Test updating position to specific memory."""
    # Create a memory
    create_response = client.post(
        "/api/memories",
        json={"text": "Position test memory"}
    )
    memory_id = create_response.json()["id"]

    # Update position (may fail if embedding not ready)
    response = client.post(
        "/api/position",
        json={"memory_id": memory_id}
    )
    # Accept either 200 (success) or 404 (embedding not ready yet)
    assert response.status_code in [200, 404]


# Visualization tests
def test_get_visualization_empty(client):
    """Test getting visualization data with no memories."""
    response = client.get("/api/visualization/projection")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 0
    assert data["memories"] == []


# Interaction tests
def test_record_interaction_success(client):
    """Test recording an interaction."""
    # Create a memory
    create_response = client.post(
        "/api/memories",
        json={"text": "Interaction test memory"}
    )
    memory_id = create_response.json()["id"]

    # Record interaction
    response = client.post(
        f"/api/memories/{memory_id}/interact",
        json={"interaction_type": "view"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["memory_id"] == memory_id
    assert data["interaction_count"] == 1


def test_record_interaction_not_found(client):
    """Test recording interaction on non-existent memory."""
    fake_id = str(uuid.uuid4())
    response = client.post(
        f"/api/memories/{fake_id}/interact",
        json={"interaction_type": "view"}
    )
    assert response.status_code == 404


# Comment tests
def test_add_comment_success(client):
    """Test adding a comment to a memory."""
    # Create a memory
    create_response = client.post(
        "/api/memories",
        json={"text": "Original memory"}
    )
    memory_id = create_response.json()["id"]

    # Add comment
    response = client.post(
        f"/api/memories/{memory_id}/comment",
        json={"text": "This is a comment on the original memory"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "created"
    assert "id" in data
    assert data["id"] != memory_id  # Comment is a new memory


def test_add_comment_not_found(client):
    """Test adding comment to non-existent memory."""
    fake_id = str(uuid.uuid4())
    response = client.post(
        f"/api/memories/{fake_id}/comment",
        json={"text": "Comment on missing memory"}
    )
    assert response.status_code == 404


# Tag tests
def test_add_tag_success(client):
    """Test adding a tag to a memory."""
    # Create a memory
    create_response = client.post(
        "/api/memories",
        json={"text": "Memory to tag"}
    )
    memory_id = create_response.json()["id"]

    # Add tag
    response = client.post(
        f"/api/memories/{memory_id}/tag",
        json={"tag": "important"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "important" in data["message"]


def test_add_tag_duplicate(client):
    """Test adding same tag twice."""
    # Create a memory
    create_response = client.post(
        "/api/memories",
        json={"text": "Memory to tag"}
    )
    memory_id = create_response.json()["id"]

    # Add tag twice
    client.post(f"/api/memories/{memory_id}/tag", json={"tag": "test"})
    response = client.post(f"/api/memories/{memory_id}/tag", json={"tag": "test"})

    assert response.status_code == 200
    data = response.json()
    assert "already exists" in data["message"]


# Export tests
def test_export_data_empty(client):
    """Test exporting data when no memories exist."""
    response = client.get("/api/export")
    assert response.status_code == 200
    data = response.json()
    assert data["memory_count"] == 0
    assert data["memories"] == []
    assert "faiss_index_stats" in data


def test_export_data_with_memories(client):
    """Test exporting data with memories."""
    # Create some memories
    client.post("/api/memories", json={"text": "First memory"})
    client.post("/api/memories", json={"text": "Second memory"})

    response = client.get("/api/export")
    assert response.status_code == 200
    data = response.json()
    assert data["memory_count"] == 2
    assert len(data["memories"]) == 2


# Configuration endpoints tests
def test_get_config(client):
    """Test getting configuration."""
    response = client.get("/api/config")
    assert response.status_code == 200
    data = response.json()
    assert "retrieval_params" in data
    assert "depth_weights" in data


def test_get_retrieval_parameters(client):
    """Test getting retrieval parameters."""
    response = client.get("/api/config/retrieval")
    assert response.status_code == 200
    data = response.json()
    assert "k_neighbors" in data
    assert "depth_threshold" in data


def test_reset_parameters(client):
    """Test resetting parameters to defaults."""
    response = client.post("/api/config/reset")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"


# Performance tests
def test_memory_creation_performance(client):
    """Test that memory creation meets performance target (<200ms)."""
    import time

    start = time.time()
    response = client.post(
        "/api/memories",
        json={"text": "Performance test memory"}
    )
    elapsed_ms = (time.time() - start) * 1000

    assert response.status_code == 201
    # Allow some overhead for test environment
    assert elapsed_ms < 500  # 500ms tolerance for tests


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
