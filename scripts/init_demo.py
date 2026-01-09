#!/usr/bin/env python3
"""
Command-line script to initialize demo mode.

Usage:
    python scripts/init_demo.py [--reset]

Options:
    --reset    Reset existing demo data before initializing
"""

import sys
import os
import argparse
import logging

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from backend.db.session import get_db_session
from backend.db.demo_mode import initialize_demo_mode, reset_demo, get_demo_stats

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description='Initialize Memory Jar with demo data'
    )
    parser.add_argument(
        '--reset',
        action='store_true',
        help='Reset existing demo data before initializing'
    )
    parser.add_argument(
        '--stats',
        action='store_true',
        help='Show current demo statistics without initializing'
    )
    args = parser.parse_args()

    try:
        with get_db_session() as db:
            if args.stats:
                # Just show statistics
                logger.info("Fetching demo statistics...")
                stats = get_demo_stats(db)

                print("\n" + "="*60)
                print("DEMO MODE STATISTICS")
                print("="*60)
                print(f"Status: {'ACTIVE' if stats['is_demo_mode'] else 'INACTIVE'}")
                print(f"Memories: {stats['memories']}")
                print(f"Entities: {stats['entities']}")
                print(f"Keywords: {stats['keywords']}")
                print(f"Edges: {stats['edges']}")
                print(f"Projections: {stats['projections']}")
                print(f"Embeddings: {stats['embeddings']}")

                if stats['oldest_memory']:
                    print(f"Date Range: {stats['oldest_memory']} to {stats['newest_memory']}")

                print("\nScenario:", stats['metadata']['title'])
                print("="*60 + "\n")

            elif args.reset:
                # Reset demo data
                logger.info("Resetting demo data...")
                print("\n⚠️  WARNING: This will DELETE all existing data!")
                response = input("Are you sure you want to continue? (yes/no): ")

                if response.lower() != 'yes':
                    print("Operation cancelled.")
                    return

                stats = reset_demo(db)
                _print_results(stats, "RESET")

            else:
                # Initialize demo mode
                logger.info("Initializing demo mode...")
                print("\n⚠️  WARNING: This will DELETE all existing data!")
                response = input("Are you sure you want to continue? (yes/no): ")

                if response.lower() != 'yes':
                    print("Operation cancelled.")
                    return

                stats = initialize_demo_mode(db)
                _print_results(stats, "INITIALIZATION")

        logger.info("Operation completed successfully")

    except Exception as e:
        logger.error(f"Operation failed: {e}", exc_info=True)
        sys.exit(1)


def _print_results(stats: dict, operation: str):
    """Print initialization/reset results."""
    print("\n" + "="*60)
    print(f"DEMO MODE {operation} RESULTS")
    print("="*60)
    print(f"Memories Created: {stats['memories_created']}")
    print(f"Entities Extracted: {stats['entities_extracted']}")
    print(f"Keywords Extracted: {stats['keywords_extracted']}")
    print(f"Edges Created: {stats['edges_created']}")
    print(f"Embeddings Added: {stats['embeddings_added']}")
    print(f"Projections Generated: {stats['projections_generated']}")
    print(f"Processing Time: {stats['processing_time_seconds']}s")

    if stats['errors']:
        print(f"\n⚠️  Errors Encountered: {len(stats['errors'])}")
        for error in stats['errors'][:5]:  # Show first 5 errors
            print(f"  - {error}")
        if len(stats['errors']) > 5:
            print(f"  ... and {len(stats['errors']) - 5} more")
    else:
        print("\n✅ No errors encountered")

    print("="*60 + "\n")
    print("Demo mode is ready! Try these queries:")
    print("  - 'Tanaka' - Track the main suspect")
    print("  - 'cyborg identity' - Explore existential themes")
    print("  - 'Deepwater Station' - Discover the classified facility")
    print("  - 'neural implants failing' - Find personal struggles")
    print("\nAccess the API at: http://localhost:8000")
    print("Frontend available at: http://localhost:3000")
    print("="*60 + "\n")


if __name__ == '__main__':
    main()
