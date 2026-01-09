"""
Database seed script with sample data for testing.

This script creates sample memories, entities, keywords, edges, and projections
for development and testing purposes.
"""

import uuid
from datetime import datetime, timedelta
import random
import logging

from sqlalchemy.orm import Session

from .models import Memory, Entity, Keyword, Edge, Projection
from .session import get_db_session

logger = logging.getLogger(__name__)

# Sample memory texts for testing
SAMPLE_MEMORIES = [
    "Attended the GraphQL conference in San Francisco. Met Sarah Chen who works on Apollo at Netflix. Interesting insights about schema design.",
    "Read 'Designing Data-Intensive Applications' by Martin Kleppmann. Chapter on replication patterns was mind-blowing. Need to revisit CAP theorem.",
    "Morning walk in Golden Gate Park. Noticed the fog rolling in differently today. Reminded me of childhood in Seattle.",
    "Team meeting about Q4 roadmap. Discussed microservices migration strategy. John raised concerns about increased operational complexity.",
    "Idea: What if personal knowledge graphs could visualize emotional connections between concepts, not just semantic ones?",
    "Coffee chat with Alex about career transitions. They moved from engineering to product management. Key advice: focus on communication skills.",
    "Debugging session: PostgreSQL query planner choosing wrong index. Solution was to add composite index on (user_id, created_at).",
    "Watched 'Everything Everywhere All at Once'. Multiverse concept reminds me of quantum computing lecture from college. Beautiful cinematography.",
    "Recipe experiment: sourdough with rye flour. 30% rye, 70% bread flour. Fermentation took longer but flavor was incredible.",
    "Reflecting on 2025 goals. Want to write more, build in public, and contribute to open source. Maybe start with documentation.",
    "Meeting notes: API versioning strategy. Team agreed on header-based versioning. Need to document migration path for v1 to v2.",
    "Nature photography at Point Reyes. Captured amazing shots of elephant seals. Nikon D850 with 200-500mm lens performed beautifully.",
    "Book idea: 'Organic Software' - treating codebases as living ecosystems rather than rigid architectures. Would need to explore emergence.",
    "Conversation with Mom about family history. Grandmother emigrated from Italy in 1952. Need to record these stories.",
    "Workout: 5k run + core exercises. Realized I think better after physical activity. Should schedule creative work post-exercise.",
]


def create_sample_data(db: Session, num_memories: int = 15) -> None:
    """
    Create sample memories with related entities, keywords, edges, and projections.

    Args:
        db: Database session
        num_memories: Number of sample memories to create (default: 15)
    """
    logger.info(f"Creating {num_memories} sample memories...")

    # Create memories
    memories = []
    base_time = datetime.utcnow() - timedelta(days=30)

    for i in range(num_memories):
        text = SAMPLE_MEMORIES[i % len(SAMPLE_MEMORIES)]
        word_count = len(text.split())
        created_at = base_time + timedelta(hours=random.randint(1, 720))

        memory = Memory(
            id=uuid.uuid4(),
            raw_text=text,
            created_at=created_at,
            interaction_count=random.randint(0, 10),
            last_interacted=created_at + timedelta(days=random.randint(1, 15))
            if random.random() > 0.3
            else None,
            sentiment=round(random.uniform(-0.5, 0.8), 3),
            word_count=word_count,
            metadata={
                "source": "manual_entry",
                "tags": random.sample(
                    ["work", "personal", "technical", "creative", "learning"],
                    k=random.randint(1, 3),
                ),
            },
        )
        memories.append(memory)
        db.add(memory)

    db.flush()  # Flush to get IDs
    logger.info(f"Created {len(memories)} memories")

    # Create entities for each memory
    entity_patterns = [
        ("San Francisco", "GPE", 32, 45),
        ("Sarah Chen", "PERSON", 51, 61),
        ("Apollo", "ORG", 75, 81),
        ("Netflix", "ORG", 85, 92),
        ("Martin Kleppmann", "PERSON", 51, 68),
        ("CAP theorem", "CONCEPT", 147, 158),
        ("Golden Gate Park", "GPE", 19, 36),
        ("Seattle", "GPE", 106, 113),
        ("PostgreSQL", "PRODUCT", 17, 27),
        ("Nikon D850", "PRODUCT", 88, 98),
        ("Point Reyes", "GPE", 26, 37),
        ("Italy", "GPE", 95, 100),
    ]

    for i, memory in enumerate(memories[:12]):  # Add entities to first 12 memories
        pattern = entity_patterns[i]
        entity = Entity(
            memory_id=memory.id,
            text=pattern[0],
            type=pattern[1],
            start_pos=pattern[2],
            end_pos=pattern[3],
        )
        db.add(entity)

    db.flush()
    logger.info("Created sample entities")

    # Create keywords for each memory
    keyword_sets = [
        [("graphql", 0.85), ("conference", 0.72), ("schema", 0.68), ("apollo", 0.61)],
        [
            ("data-intensive", 0.91),
            ("replication", 0.84),
            ("cap-theorem", 0.79),
            ("database", 0.65),
        ],
        [("morning", 0.73), ("fog", 0.81), ("park", 0.69), ("childhood", 0.77)],
        [("roadmap", 0.82), ("microservices", 0.88), ("migration", 0.74)],
        [("knowledge-graph", 0.93), ("emotional", 0.76), ("visualization", 0.71)],
        [("career", 0.89), ("product-management", 0.84), ("communication", 0.78)],
        [("debugging", 0.87), ("postgresql", 0.81), ("index", 0.79), ("query", 0.72)],
        [
            ("multiverse", 0.85),
            ("quantum-computing", 0.71),
            ("cinematography", 0.68),
        ],
        [("sourdough", 0.92), ("rye", 0.84), ("fermentation", 0.79), ("baking", 0.73)],
        [
            ("goals", 0.88),
            ("open-source", 0.82),
            ("writing", 0.76),
            ("documentation", 0.71),
        ],
    ]

    for i, memory in enumerate(memories[:10]):
        for keyword_text, score in keyword_sets[i]:
            keyword = Keyword(
                memory_id=memory.id,
                keyword=keyword_text,
                score=score,
            )
            db.add(keyword)

    db.flush()
    logger.info("Created sample keywords")

    # Create edges between memories
    # Entity edges (same named entity)
    if len(memories) >= 3:
        # Memories 0 and 3 both mention tech/conferences
        edge1 = Edge(
            from_memory_id=memories[0].id,
            to_memory_id=memories[3].id,
            edge_type="entity",
            weight=0.75,
            created_at=datetime.utcnow(),
        )
        db.add(edge1)

    # Temporal edges (created close in time)
    for i in range(len(memories) - 1):
        time_diff = abs(
            (memories[i + 1].created_at - memories[i].created_at).total_seconds()
        )
        if time_diff < 86400:  # Within 24 hours
            weight = max(0.3, 1.0 - (time_diff / 86400))
            edge = Edge(
                from_memory_id=memories[i].id,
                to_memory_id=memories[i + 1].id,
                edge_type="temporal",
                weight=round(weight, 3),
                created_at=datetime.utcnow(),
            )
            db.add(edge)

    # Interaction edges (user viewed both in same session)
    if len(memories) >= 5:
        interaction_pairs = [(0, 4), (1, 6), (2, 8)]
        for from_idx, to_idx in interaction_pairs:
            edge = Edge(
                from_memory_id=memories[from_idx].id,
                to_memory_id=memories[to_idx].id,
                edge_type="interaction",
                weight=random.uniform(0.6, 1.0),
                created_at=datetime.utcnow(),
            )
            db.add(edge)

    # Semantic edges (algorithmically detected similarity)
    if len(memories) >= 8:
        semantic_pairs = [(1, 6), (4, 9), (7, 12)]
        for from_idx, to_idx in semantic_pairs:
            if to_idx < len(memories):
                edge = Edge(
                    from_memory_id=memories[from_idx].id,
                    to_memory_id=memories[to_idx].id,
                    edge_type="semantic",
                    weight=random.uniform(0.5, 0.85),
                    created_at=datetime.utcnow(),
                )
                db.add(edge)

    db.flush()
    logger.info("Created sample edges")

    # Create 3D projections (simulated UMAP coordinates)
    # Cluster memories by topic for realistic visualization
    clusters = {
        "tech": [0, 1, 3, 6, 10],
        "personal": [2, 8, 13, 14],
        "creative": [4, 7, 12],
        "career": [5, 9, 11],
    }

    cluster_centers = {
        "tech": (2.0, 1.5, 0.5),
        "personal": (-1.5, 2.0, -1.0),
        "creative": (0.5, -2.0, 1.5),
        "career": (-2.0, -0.5, -0.5),
    }

    for cluster_name, memory_indices in clusters.items():
        center = cluster_centers[cluster_name]
        for idx in memory_indices:
            if idx < len(memories):
                # Add random offset around cluster center
                x = center[0] + random.uniform(-0.8, 0.8)
                y = center[1] + random.uniform(-0.8, 0.8)
                z = center[2] + random.uniform(-0.8, 0.8)

                projection = Projection(
                    memory_id=memories[idx].id,
                    x=round(x, 3),
                    y=round(y, 3),
                    z=round(z, 3),
                    updated_at=datetime.utcnow(),
                )
                db.add(projection)

    db.commit()
    logger.info("Created sample projections")
    logger.info(f"Sample data creation complete: {len(memories)} memories created")


def clear_all_data(db: Session) -> None:
    """
    Delete all data from the database.

    Warning: This will permanently delete all memories, entities, keywords, edges, and projections.

    Args:
        db: Database session
    """
    logger.warning("Clearing all data from database...")

    # Delete in order to respect foreign key constraints
    # (though CASCADE should handle this)
    db.query(Projection).delete()
    db.query(Edge).delete()
    db.query(Keyword).delete()
    db.query(Entity).delete()
    db.query(Memory).delete()

    db.commit()
    logger.info("All data cleared from database")


def seed_database(clear_existing: bool = False) -> None:
    """
    Main entry point for seeding the database.

    Args:
        clear_existing: If True, clear all existing data before seeding
    """
    with get_db_session() as db:
        if clear_existing:
            clear_all_data(db)

        create_sample_data(db, num_memories=15)


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    # Seed database with sample data
    seed_database(clear_existing=True)
