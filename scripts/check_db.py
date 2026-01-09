#!/usr/bin/env python3
"""
Database health check script for Memory Jar.

This script checks:
1. Database connection
2. Table existence
3. Basic query operations
4. Index presence
5. Sample data statistics

Usage:
    python scripts/check_db.py
"""

import sys
import os
import logging
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import inspect, text
from backend.db.session import get_db_session, check_db_connection
from backend.db.models import Memory, Entity, Keyword, Edge, Projection

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def check_tables(db):
    """Check if all required tables exist."""
    inspector = inspect(db.bind)
    tables = inspector.get_table_names()

    required_tables = ["memories", "entities", "keywords", "edges", "projections"]

    logger.info("Checking database tables...")
    all_exist = True
    for table in required_tables:
        exists = table in tables
        status = "✓" if exists else "✗"
        logger.info(f"  {status} {table}")
        if not exists:
            all_exist = False

    return all_exist


def check_indexes(db):
    """Check if important indexes exist."""
    inspector = inspect(db.bind)

    expected_indexes = {
        "memories": ["ix_memories_created_at", "ix_memories_last_interacted"],
        "entities": ["ix_entities_memory_id", "ix_entities_text", "ix_entities_type"],
        "keywords": ["ix_keywords_memory_id", "ix_keywords_keyword"],
        "edges": ["ix_edges_from_memory_id", "ix_edges_to_memory_id"],
        "projections": ["ix_projections_updated_at"],
    }

    logger.info("Checking database indexes...")
    all_exist = True

    for table, expected in expected_indexes.items():
        indexes = inspector.get_indexes(table)
        index_names = {idx["name"] for idx in indexes}

        for expected_index in expected:
            exists = expected_index in index_names
            status = "✓" if exists else "✗"
            logger.info(f"  {status} {table}.{expected_index}")
            if not exists:
                all_exist = False

    return all_exist


def get_statistics(db):
    """Get statistics about current data."""
    logger.info("Database statistics:")

    # Count memories
    memory_count = db.query(Memory).count()
    logger.info(f"  Memories: {memory_count}")

    if memory_count > 0:
        # Count entities
        entity_count = db.query(Entity).count()
        logger.info(f"  Entities: {entity_count}")

        # Count keywords
        keyword_count = db.query(Keyword).count()
        logger.info(f"  Keywords: {keyword_count}")

        # Count edges
        edge_count = db.query(Edge).count()
        logger.info(f"  Edges: {edge_count}")

        # Count projections
        projection_count = db.query(Projection).count()
        logger.info(f"  Projections: {projection_count}")

        # Get oldest and newest memory
        oldest = db.query(Memory).order_by(Memory.created_at.asc()).first()
        newest = db.query(Memory).order_by(Memory.created_at.desc()).first()

        if oldest:
            logger.info(f"  Oldest memory: {oldest.created_at}")
        if newest:
            logger.info(f"  Newest memory: {newest.created_at}")

        # Get most interacted memory
        most_interacted = (
            db.query(Memory).order_by(Memory.interaction_count.desc()).first()
        )
        if most_interacted and most_interacted.interaction_count > 0:
            logger.info(
                f"  Most interacted: {most_interacted.interaction_count} interactions"
            )

        # Edge type distribution
        edge_types = db.query(Edge.edge_type, text("COUNT(*)")).group_by(
            Edge.edge_type
        ).all()
        if edge_types:
            logger.info("  Edge type distribution:")
            for edge_type, count in edge_types:
                logger.info(f"    {edge_type}: {count}")


def test_queries(db):
    """Test basic query operations."""
    logger.info("Testing basic queries...")

    try:
        # Test simple select
        db.query(Memory).first()
        logger.info("  ✓ Simple SELECT query")

        # Test join
        db.query(Memory).join(Entity, isouter=True).first()
        logger.info("  ✓ JOIN query")

        # Test filter
        db.query(Memory).filter(Memory.word_count > 0).first()
        logger.info("  ✓ FILTER query")

        # Test order by
        db.query(Memory).order_by(Memory.created_at.desc()).first()
        logger.info("  ✓ ORDER BY query")

        return True

    except Exception as e:
        logger.error(f"  ✗ Query test failed: {e}")
        return False


def main():
    """Main entry point."""
    logger.info("=" * 60)
    logger.info("Memory Jar Database Health Check")
    logger.info("=" * 60)
    logger.info("")

    try:
        # Check connection
        logger.info("Checking database connection...")
        check_db_connection()
        logger.info("✓ Database connection successful")
        logger.info("")

        with get_db_session() as db:
            # Check tables
            tables_ok = check_tables(db)
            logger.info("")

            if not tables_ok:
                logger.error("Some tables are missing. Run migrations first:")
                logger.error("  alembic upgrade head")
                sys.exit(1)

            # Check indexes
            indexes_ok = check_indexes(db)
            logger.info("")

            # Test queries
            queries_ok = test_queries(db)
            logger.info("")

            # Get statistics
            get_statistics(db)
            logger.info("")

        logger.info("=" * 60)
        if tables_ok and indexes_ok and queries_ok:
            logger.info("✓ Database health check PASSED")
        else:
            logger.warning("⚠ Database health check completed with warnings")
        logger.info("=" * 60)

    except Exception as e:
        logger.error("=" * 60)
        logger.error(f"✗ Database health check FAILED: {e}")
        logger.error("=" * 60)
        sys.exit(1)


if __name__ == "__main__":
    main()
