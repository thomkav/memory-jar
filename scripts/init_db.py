#!/usr/bin/env python3
"""
Database initialization script for Memory Jar.

This script:
1. Checks database connection
2. Runs Alembic migrations
3. Optionally loads sample data

Usage:
    python scripts/init_db.py                    # Just run migrations
    python scripts/init_db.py --seed             # Run migrations and load sample data
    python scripts/init_db.py --seed --clear     # Clear existing data and load fresh samples
"""

import argparse
import logging
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alembic import command
from alembic.config import Config
from backend.db.session import check_db_connection, init_db
from backend.db.seed_data import seed_database

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def run_migrations():
    """Run Alembic migrations to latest version."""
    logger.info("Running database migrations...")

    try:
        # Create Alembic config
        alembic_cfg = Config("alembic.ini")

        # Run migrations
        command.upgrade(alembic_cfg, "head")
        logger.info("Migrations completed successfully")

    except Exception as e:
        logger.error(f"Migration failed: {e}")
        raise


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Initialize Memory Jar database",
    )
    parser.add_argument(
        "--seed",
        action="store_true",
        help="Load sample data after migrations",
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Clear existing data before seeding (requires --seed)",
    )
    parser.add_argument(
        "--skip-migrations",
        action="store_true",
        help="Skip running migrations (only seed data)",
    )

    args = parser.parse_args()

    try:
        # Check database connection
        logger.info("Checking database connection...")
        check_db_connection()
        logger.info("Database connection successful")

        # Run migrations unless skipped
        if not args.skip_migrations:
            run_migrations()
        else:
            logger.info("Skipping migrations (--skip-migrations)")

        # Load sample data if requested
        if args.seed:
            logger.info("Loading sample data...")
            seed_database(clear_existing=args.clear)
            logger.info("Sample data loaded successfully")

        logger.info("Database initialization complete!")

    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
