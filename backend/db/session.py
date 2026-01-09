"""
Database session management and connection handling.

This module provides:
- Database engine creation with connection pooling
- Session factory for creating database sessions
- Dependency injection helper for FastAPI
- Connection failure handling and retry logic
"""

import os
import time
import logging
from typing import Generator
from contextlib import contextmanager

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from sqlalchemy.exc import OperationalError, DatabaseError

from .models import Base

# Configure logging
logger = logging.getLogger(__name__)

# Database configuration from environment
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://memory_jar:memory_jar@localhost:5432/memory_jar",
)

# Connection pool settings
POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "5"))
MAX_OVERFLOW = int(os.getenv("DB_MAX_OVERFLOW", "10"))
POOL_TIMEOUT = int(os.getenv("DB_POOL_TIMEOUT", "30"))
POOL_RECYCLE = int(os.getenv("DB_POOL_RECYCLE", "3600"))

# Retry settings
MAX_RETRIES = int(os.getenv("DB_MAX_RETRIES", "3"))
RETRY_DELAY = float(os.getenv("DB_RETRY_DELAY", "1.0"))


def create_db_engine(database_url: str = DATABASE_URL):
    """
    Create SQLAlchemy engine with connection pooling and event listeners.

    Args:
        database_url: PostgreSQL connection string

    Returns:
        SQLAlchemy Engine instance
    """
    engine = create_engine(
        database_url,
        poolclass=QueuePool,
        pool_size=POOL_SIZE,
        max_overflow=MAX_OVERFLOW,
        pool_timeout=POOL_TIMEOUT,
        pool_recycle=POOL_RECYCLE,
        pool_pre_ping=True,  # Verify connections before using
        echo=os.getenv("DB_ECHO", "false").lower() == "true",
    )

    # Event listener for connection validation
    @event.listens_for(engine, "connect")
    def receive_connect(dbapi_conn, connection_record):
        """Log successful database connections."""
        logger.debug("Database connection established")

    @event.listens_for(engine, "checkout")
    def receive_checkout(dbapi_conn, connection_record, connection_proxy):
        """Validate connection on checkout from pool."""
        logger.debug("Connection checked out from pool")

    return engine


# Global engine instance
engine = create_db_engine()

# Session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def init_db():
    """
    Initialize database by creating all tables.

    This should be called on application startup.
    Uses Alembic migrations in production.
    """
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


def get_db() -> Generator[Session, None, None]:
    """
    Dependency injection function for FastAPI.

    Yields a database session and ensures it's closed after use.

    Usage:
        @app.get("/memories")
        def get_memories(db: Session = Depends(get_db)):
            return db.query(Memory).all()

    Yields:
        SQLAlchemy Session instance
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """
    Context manager for database sessions.

    Usage:
        with get_db_session() as db:
            memory = db.query(Memory).first()

    Yields:
        SQLAlchemy Session instance
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def retry_on_connection_error(func):
    """
    Decorator to retry database operations on connection failures.

    Args:
        func: Function to wrap with retry logic

    Returns:
        Wrapped function with retry behavior
    """

    def wrapper(*args, **kwargs):
        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                return func(*args, **kwargs)
            except (OperationalError, DatabaseError) as e:
                last_error = e
                if attempt < MAX_RETRIES - 1:
                    logger.warning(
                        f"Database connection error (attempt {attempt + 1}/{MAX_RETRIES}): {e}"
                    )
                    time.sleep(RETRY_DELAY * (2**attempt))  # Exponential backoff
                else:
                    logger.error(
                        f"Database connection failed after {MAX_RETRIES} attempts: {e}"
                    )

        raise last_error

    return wrapper


@retry_on_connection_error
def check_db_connection() -> bool:
    """
    Check if database connection is healthy.

    Returns:
        True if connection is successful, raises exception otherwise
    """
    with get_db_session() as db:
        db.execute(text("SELECT 1"))
    return True


def close_db_connections():
    """
    Close all database connections and dispose of the engine.

    Should be called on application shutdown.
    """
    try:
        engine.dispose()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error(f"Error closing database connections: {e}")
