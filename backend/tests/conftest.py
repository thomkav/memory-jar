"""
Pytest configuration and fixtures for Memory Jar tests.
"""

import pytest
import tempfile
from pathlib import Path
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from backend.db.models import Base
from backend.graph.faiss_index import reset_faiss_index


@pytest.fixture(scope="function")
def temp_db():
    """Create a temporary database for testing."""
    # Create temporary database file
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name

    # Create engine
    engine = create_engine(f'sqlite:///{db_path}')

    # Create all tables
    Base.metadata.create_all(engine)

    yield engine

    # Cleanup
    engine.dispose()
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture(scope="function")
def db_session(temp_db) -> Session:
    """Create a database session for testing."""
    SessionLocal = sessionmaker(bind=temp_db)
    session = SessionLocal()

    yield session

    session.close()


@pytest.fixture(scope="function")
def temp_faiss_dir():
    """Create a temporary directory for FAISS index."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)

    # Reset global FAISS instance
    reset_faiss_index()
