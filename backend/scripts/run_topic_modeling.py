#!/usr/bin/env python3
"""
Batch script for running topic modeling on the memory corpus.

This script:
1. Fetches all memories from the database
2. Trains an LDA model to discover topics
3. Assigns topics to each memory
4. Updates memory metadata with topic assignments

Usage:
    python run_topic_modeling.py [--num-topics N] [--min-memories M]
"""
import argparse
import logging
import sys
from pathlib import Path

# Add backend to Python path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from ingestion.nlp.topic_modeling import get_topic_modeler, reset_topic_modeler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def fetch_all_memories():
    """
    Fetch all memories from the database.

    This is a placeholder - actual implementation will use database models.

    Returns:
        List of (memory_id, text, metadata) tuples
    """
    # TODO: Implement database query when DB models are ready
    # For now, return mock data for testing

    logger.warning("Using mock data - database integration not yet implemented")

    return [
        ('mem1', 'This is a test memory about machine learning and AI.', {}),
        ('mem2', 'Another memory discussing natural language processing.', {}),
        ('mem3', 'A note about cooking pasta and Italian recipes.', {}),
        ('mem4', 'Thoughts on quantum physics and particle acceleration.', {}),
        ('mem5', 'Travel memories from visiting Paris and Rome.', {}),
    ]


def update_memory_metadata(memory_id: str, topics: list):
    """
    Update memory metadata with topic assignments.

    This is a placeholder - actual implementation will use database models.

    Args:
        memory_id: Memory UUID
        topics: List of topic assignment dicts
    """
    # TODO: Implement database update when DB models are ready
    logger.info(f"Would update memory {memory_id} with topics: {topics}")


def run_topic_modeling(
    num_topics: int = 10,
    min_memories: int = 10,
    topic_threshold: float = 0.1
):
    """
    Run topic modeling on the entire memory corpus.

    Args:
        num_topics: Number of topics to discover
        min_memories: Minimum number of memories required
        topic_threshold: Minimum probability to assign a topic
    """
    logger.info("Starting topic modeling batch process...")

    # Fetch all memories
    logger.info("Fetching memories from database...")
    memories = fetch_all_memories()

    if len(memories) < min_memories:
        logger.error(
            f"Not enough memories for topic modeling: {len(memories)} found, "
            f"need at least {min_memories}"
        )
        return False

    logger.info(f"Fetched {len(memories)} memories")

    # Extract texts
    memory_ids = [m[0] for m in memories]
    texts = [m[1] for m in memories]

    # Initialize topic modeler
    logger.info(f"Initializing topic modeler with {num_topics} topics...")
    modeler = get_topic_modeler(num_topics=num_topics)

    # Train model
    logger.info("Training LDA model...")
    success = modeler.train(texts)

    if not success:
        logger.error("LDA model training failed")
        return False

    # Display discovered topics
    logger.info("\nDiscovered topics:")
    topics = modeler.get_topics(num_words=10)
    for topic_id, words in topics:
        word_str = ", ".join([f"{word}({prob:.3f})" for word, prob in words[:5]])
        logger.info(f"  Topic {topic_id}: {word_str}")

    # Assign topics to each memory
    logger.info("\nAssigning topics to memories...")
    for memory_id, text in zip(memory_ids, texts):
        topic_assignments = modeler.get_topic_assignments_with_labels(
            text,
            threshold=topic_threshold
        )

        if topic_assignments:
            logger.info(f"  Memory {memory_id}:")
            for assignment in topic_assignments:
                logger.info(
                    f"    - Topic {assignment['topic_id']} ({assignment['label']}): "
                    f"{assignment['probability']:.3f}"
                )

            # Update database
            update_memory_metadata(memory_id, topic_assignments)
        else:
            logger.info(f"  Memory {memory_id}: No topics above threshold")

    logger.info("\nTopic modeling complete!")
    return True


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Run topic modeling on memory corpus'
    )
    parser.add_argument(
        '--num-topics',
        type=int,
        default=10,
        help='Number of topics to discover (default: 10)'
    )
    parser.add_argument(
        '--min-memories',
        type=int,
        default=10,
        help='Minimum number of memories required (default: 10)'
    )
    parser.add_argument(
        '--threshold',
        type=float,
        default=0.1,
        help='Minimum probability to assign a topic (default: 0.1)'
    )
    parser.add_argument(
        '--reset',
        action='store_true',
        help='Reset and retrain the model'
    )

    args = parser.parse_args()

    if args.reset:
        logger.info("Resetting topic modeler...")
        reset_topic_modeler()

    success = run_topic_modeling(
        num_topics=args.num_topics,
        min_memories=args.min_memories,
        topic_threshold=args.threshold
    )

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
