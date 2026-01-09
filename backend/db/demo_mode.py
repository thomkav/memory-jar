"""
Demo mode initialization for Memory Jar.

Provides functions to initialize the application with rich demo data
featuring a cyborg detective investigating algae farm sabotage.
"""

import logging
import os
import time
from typing import Optional
from datetime import datetime

from sqlalchemy.orm import Session
import numpy as np

from backend.db.models import Memory, Entity, Keyword, Edge, Projection
from backend.db.demo_fixtures import generate_cyborg_detective_notes, get_demo_metadata
from backend.ingestion.nlp.pipeline import get_nlp_pipeline
from backend.graph.faiss_index import get_faiss_index
from backend.graph.edge_manager import EdgeManager
from backend.visualization.projection import get_projector

logger = logging.getLogger(__name__)


def is_demo_mode() -> bool:
    """
    Check if application is running in demo mode.

    Returns:
        True if DEMO_MODE environment variable is set to 'true', False otherwise
    """
    return os.getenv('DEMO_MODE', 'false').lower() in ('true', '1', 'yes')


def initialize_demo_mode(db: Session) -> dict:
    """
    Initialize the application with demo data.

    This function:
    1. Clears existing data
    2. Creates memories from demo fixtures
    3. Processes each through NLP pipeline
    4. Adds embeddings to FAISS index
    5. Creates entity and temporal edges
    6. Generates UMAP projection

    Args:
        db: Database session

    Returns:
        Dictionary with initialization statistics
    """
    logger.info("Starting demo mode initialization...")
    start_time = time.time()

    stats = {
        'memories_created': 0,
        'entities_extracted': 0,
        'keywords_extracted': 0,
        'edges_created': 0,
        'embeddings_added': 0,
        'projections_generated': 0,
        'processing_time_seconds': 0,
        'errors': []
    }

    try:
        # Step 1: Clear existing data
        logger.info("Clearing existing data...")
        _clear_all_data(db)

        # Step 2: Generate demo notes
        logger.info("Generating demo fixtures...")
        notes = generate_cyborg_detective_notes()
        logger.info(f"Generated {len(notes)} demo notes")

        # Step 3: Get NLP pipeline
        nlp_pipeline = get_nlp_pipeline()
        faiss_index = get_faiss_index()
        edge_manager = EdgeManager(db)

        # Step 4: Process each note
        logger.info("Processing notes through NLP pipeline...")
        memory_ids = []

        for idx, (note_text, timestamp) in enumerate(notes, 1):
            try:
                # Calculate word count
                word_count = len(note_text.split())

                # Create memory
                memory = Memory(
                    raw_text=note_text,
                    created_at=timestamp,
                    interaction_count=0,
                    sentiment=None,
                    word_count=word_count,
                    memory_metadata={'source': 'demo', 'demo_scenario': 'cyborg_detective'}
                )
                db.add(memory)
                db.flush()  # Get the ID

                memory_ids.append(memory.id)
                stats['memories_created'] += 1

                # Process through NLP pipeline
                nlp_result = nlp_pipeline.process(note_text)

                # Update memory with NLP results
                memory.sentiment = nlp_result.sentiment
                memory.word_count = nlp_result.word_count

                # Add entities
                for entity_dict in nlp_result.entities:
                    entity = Entity(
                        memory_id=memory.id,
                        text=entity_dict['text'],
                        type=entity_dict['type'],
                        start_pos=entity_dict['start'],
                        end_pos=entity_dict['end']
                    )
                    db.add(entity)
                    stats['entities_extracted'] += 1

                # Add keywords
                for keyword_text in nlp_result.keywords[:10]:  # Top 10 keywords
                    keyword = Keyword(
                        memory_id=memory.id,
                        keyword=keyword_text,
                        score=0.8  # Default score for demo
                    )
                    db.add(keyword)
                    stats['keywords_extracted'] += 1

                # Add embedding to FAISS
                if nlp_result.embedding is not None:
                    success = faiss_index.add_embedding(memory.id, nlp_result.embedding)
                    if success:
                        stats['embeddings_added'] += 1
                    else:
                        stats['errors'].append(f"Failed to add embedding for memory {idx}")

                # Commit after each memory to ensure data consistency
                db.commit()

                # Log progress
                if idx % 10 == 0:
                    logger.info(f"Processed {idx}/{len(notes)} notes...")

            except Exception as e:
                error_msg = f"Failed to process note {idx}: {str(e)}"
                logger.error(error_msg)
                stats['errors'].append(error_msg)
                db.rollback()
                continue

        logger.info("NLP processing complete")

        # Step 5: Create edges for all memories
        logger.info("Creating entity and temporal edges...")
        for memory_id in memory_ids:
            try:
                edge_counts = edge_manager.create_all_edges_for_memory(memory_id)
                stats['edges_created'] += edge_counts['total']
            except Exception as e:
                error_msg = f"Failed to create edges for memory {memory_id}: {str(e)}"
                logger.error(error_msg)
                stats['errors'].append(error_msg)

        logger.info(f"Created {stats['edges_created']} edges")

        # Step 6: Generate UMAP projection
        logger.info("Generating UMAP projection...")
        try:
            projector = get_projector()
            projection_success = projector.generate_projection(db, force_recompute=True)

            if projection_success:
                # Count projections
                stats['projections_generated'] = db.query(Projection).count()
                logger.info(f"Generated {stats['projections_generated']} projections")
            else:
                logger.warning("UMAP projection generation failed or was skipped")
                stats['errors'].append("UMAP projection not generated")

        except Exception as e:
            error_msg = f"Failed to generate projections: {str(e)}"
            logger.error(error_msg)
            stats['errors'].append(error_msg)

        # Calculate total time
        stats['processing_time_seconds'] = round(time.time() - start_time, 2)

        logger.info(f"Demo mode initialization complete in {stats['processing_time_seconds']}s")
        logger.info(f"Statistics: {stats}")

        return stats

    except Exception as e:
        error_msg = f"Demo mode initialization failed: {str(e)}"
        logger.error(error_msg, exc_info=True)
        stats['errors'].append(error_msg)
        stats['processing_time_seconds'] = round(time.time() - start_time, 2)
        db.rollback()
        return stats


def reset_demo(db: Session) -> dict:
    """
    Reset demo mode by clearing data and reinitializing.

    Args:
        db: Database session

    Returns:
        Dictionary with reset statistics
    """
    logger.info("Resetting demo mode...")
    return initialize_demo_mode(db)


def get_demo_stats(db: Session) -> dict:
    """
    Get current statistics about demo data.

    Args:
        db: Database session

    Returns:
        Dictionary with demo statistics
    """
    from sqlalchemy import func

    stats = {
        'is_demo_mode': is_demo_mode(),
        'memories': db.query(Memory).count(),
        'entities': db.query(Entity).count(),
        'keywords': db.query(Keyword).count(),
        'edges': db.query(Edge).count(),
        'projections': db.query(Projection).count(),
        'embeddings': get_faiss_index().index.ntotal,
        'oldest_memory': None,
        'newest_memory': None,
        'metadata': get_demo_metadata()
    }

    # Get date range
    oldest = db.query(Memory).order_by(Memory.created_at).first()
    newest = db.query(Memory).order_by(Memory.created_at.desc()).first()

    if oldest:
        stats['oldest_memory'] = oldest.created_at.isoformat()
    if newest:
        stats['newest_memory'] = newest.created_at.isoformat()

    return stats


def _clear_all_data(db: Session) -> None:
    """
    Delete all data from the database.

    Warning: This will permanently delete all memories, entities, keywords, edges, and projections.

    Args:
        db: Database session
    """
    logger.warning("Clearing all data from database...")

    # Delete in order to respect foreign key constraints
    db.query(Projection).delete()
    db.query(Edge).delete()
    db.query(Keyword).delete()
    db.query(Entity).delete()
    db.query(Memory).delete()

    db.commit()

    # Clear FAISS index
    faiss_index = get_faiss_index()
    faiss_index._create_new_index()
    faiss_index.save_to_disk()

    logger.info("All data cleared from database and FAISS index")


def check_demo_health(db: Session) -> dict:
    """
    Check the health of demo mode data.

    Verifies:
    - All memories have embeddings
    - All memories have projections
    - Entity and temporal edges exist
    - Data consistency

    Args:
        db: Database session

    Returns:
        Dictionary with health check results
    """
    health = {
        'healthy': True,
        'issues': [],
        'warnings': []
    }

    try:
        # Check memory count
        memory_count = db.query(Memory).count()
        faiss_count = get_faiss_index().index.ntotal

        if memory_count == 0:
            health['issues'].append("No memories in database")
            health['healthy'] = False
        elif memory_count != faiss_count:
            health['issues'].append(
                f"Memory count mismatch: {memory_count} in DB, {faiss_count} in FAISS"
            )
            health['healthy'] = False

        # Check projections
        projection_count = db.query(Projection).count()
        if projection_count == 0:
            health['warnings'].append("No projections generated (UMAP may not be available)")
        elif projection_count < memory_count:
            health['warnings'].append(
                f"Incomplete projections: {projection_count}/{memory_count}"
            )

        # Check edges
        edge_count = db.query(Edge).count()
        if edge_count == 0:
            health['issues'].append("No edges created")
            health['healthy'] = False
        else:
            # Check edge distribution
            entity_edges = db.query(Edge).filter(Edge.edge_type == 'entity').count()
            temporal_edges = db.query(Edge).filter(Edge.edge_type == 'temporal').count()

            if entity_edges == 0:
                health['warnings'].append("No entity edges created")
            if temporal_edges == 0:
                health['warnings'].append("No temporal edges created")

        # Check entities and keywords
        entity_count = db.query(Entity).count()
        keyword_count = db.query(Keyword).count()

        if entity_count == 0:
            health['warnings'].append("No entities extracted")
        if keyword_count == 0:
            health['warnings'].append("No keywords extracted")

        # Add counts to health report
        health['counts'] = {
            'memories': memory_count,
            'embeddings': faiss_count,
            'projections': projection_count,
            'edges': edge_count,
            'entities': entity_count,
            'keywords': keyword_count
        }

    except Exception as e:
        health['healthy'] = False
        health['issues'].append(f"Health check failed: {str(e)}")

    return health
