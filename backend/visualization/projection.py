"""
UMAP projection for visualizing high-dimensional embeddings in 2D/3D space.

Reduces 384-dimensional embeddings to 3D coordinates for visualization.
Supports:
- Initial projection generation
- Incremental updates for new memories
- Full regeneration when corpus grows significantly
- Persistence to database
"""

import logging
import numpy as np
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
import uuid

try:
    import umap
    UMAP_AVAILABLE = True
except ImportError:
    UMAP_AVAILABLE = False
    logging.warning("UMAP not available. Install with: pip install umap-learn")

from backend.db.models import Memory, Projection
from backend.graph.faiss_index import get_faiss_index
from backend.config.config_loader import get_config

logger = logging.getLogger(__name__)


class UMAPProjector:
    """
    UMAP dimensionality reduction for memory visualization.

    Projects 384-dimensional embeddings to 3D space while preserving
    global structure and local relationships.
    """

    def __init__(self):
        """Initialize UMAP projector with configuration."""
        self.config = get_config()
        self.umap_config = self.config.visualization_config.umap

        # UMAP model (created on-demand)
        self.model: Optional[umap.UMAP] = None

        # Track when projection was created
        self.projection_created_at: Optional[datetime] = None
        self.projection_memory_count: int = 0

    def generate_projection(
        self,
        db: Session,
        force_recompute: bool = False
    ) -> bool:
        """
        Generate UMAP projection for all memories.

        Args:
            db: Database session
            force_recompute: Force recomputation even if projection exists

        Returns:
            True if projection was generated, False otherwise
        """
        if not UMAP_AVAILABLE:
            logger.error("UMAP not available, cannot generate projection")
            return False

        # Check minimum memories requirement
        min_memories = self.umap_config.get('min_memories_for_projection', 10)
        faiss_index = get_faiss_index()

        if faiss_index.index.ntotal < min_memories:
            logger.info(
                f"Not enough memories for projection: {faiss_index.index.ntotal} < {min_memories}"
            )
            return False

        # Check if we need to recompute
        if not force_recompute and not self._should_recompute(db):
            logger.info("Projection is up-to-date, skipping recomputation")
            return False

        logger.info(f"Generating UMAP projection for {faiss_index.index.ntotal} memories")

        try:
            # Collect all embeddings and memory IDs
            embeddings = []
            memory_ids = []

            for faiss_idx in range(faiss_index.index.ntotal):
                memory_id = faiss_index.idx_to_uuid[faiss_idx]
                embedding = faiss_index.index.reconstruct(int(faiss_idx))

                embeddings.append(embedding)
                memory_ids.append(memory_id)

            embeddings_array = np.array(embeddings, dtype=np.float32)

            # Create and fit UMAP model
            self.model = self._create_umap_model()
            projected = self.model.fit_transform(embeddings_array)

            # Store projections in database
            self._save_projections(db, memory_ids, projected)

            # Update tracking
            self.projection_created_at = datetime.utcnow()
            self.projection_memory_count = len(memory_ids)

            logger.info(
                f"Successfully generated UMAP projection for {len(memory_ids)} memories"
            )
            return True

        except Exception as e:
            logger.error(f"Failed to generate UMAP projection: {e}")
            return False

    def update_incremental(
        self,
        db: Session,
        new_memory_ids: List[uuid.UUID]
    ) -> bool:
        """
        Incrementally update projection for new memories.

        Uses UMAP's transform method to project new points into existing space.

        Args:
            db: Database session
            new_memory_ids: List of new memory UUIDs to project

        Returns:
            True if successfully updated, False otherwise
        """
        if not UMAP_AVAILABLE:
            logger.error("UMAP not available")
            return False

        if not self.umap_config.get('incremental_enabled', True):
            logger.info("Incremental updates disabled, use full regeneration")
            return False

        if self.model is None:
            logger.warning("No UMAP model exists, generating initial projection")
            return self.generate_projection(db)

        if not new_memory_ids:
            return True

        logger.info(f"Incrementally projecting {len(new_memory_ids)} new memories")

        try:
            faiss_index = get_faiss_index()

            # Collect embeddings for new memories
            embeddings = []
            valid_ids = []

            for memory_id in new_memory_ids:
                embedding = faiss_index.get_embedding_by_id(memory_id)
                if embedding is not None:
                    embeddings.append(embedding)
                    valid_ids.append(memory_id)
                else:
                    logger.warning(f"No embedding for memory {memory_id}")

            if not embeddings:
                logger.warning("No valid embeddings to project")
                return False

            embeddings_array = np.array(embeddings, dtype=np.float32)

            # Transform using existing UMAP model
            projected = self.model.transform(embeddings_array)

            # Save projections
            self._save_projections(db, valid_ids, projected)

            # Update count
            self.projection_memory_count += len(valid_ids)

            logger.info(f"Successfully projected {len(valid_ids)} new memories")
            return True

        except Exception as e:
            logger.error(f"Failed to incrementally update projection: {e}")
            return False

    def get_projection(
        self,
        db: Session,
        memory_id: uuid.UUID
    ) -> Optional[Tuple[float, float, float]]:
        """
        Get 3D projection coordinates for a memory.

        Args:
            db: Database session
            memory_id: UUID of the memory

        Returns:
            (x, y, z) tuple, or None if not projected
        """
        projection = db.query(Projection).filter(
            Projection.memory_id == memory_id
        ).first()

        if projection:
            return (projection.x, projection.y, projection.z)
        else:
            return None

    def get_all_projections(
        self,
        db: Session
    ) -> Dict[uuid.UUID, Tuple[float, float, float]]:
        """
        Get all projection coordinates.

        Args:
            db: Database session

        Returns:
            Dictionary mapping memory_id to (x, y, z) coordinates
        """
        projections = db.query(Projection).all()

        result = {}
        for proj in projections:
            result[proj.memory_id] = (proj.x, proj.y, proj.z)

        return result

    def _should_recompute(self, db: Session) -> bool:
        """
        Check if full projection recomputation is needed.

        Triggers recomputation if corpus has grown by > 50% since last projection.

        Args:
            db: Database session

        Returns:
            True if recomputation needed, False otherwise
        """
        # Check if any projection exists
        existing_count = db.query(Projection).count()

        if existing_count == 0:
            logger.info("No existing projections, recomputation needed")
            return True

        # Check growth threshold
        faiss_index = get_faiss_index()
        current_count = faiss_index.index.ntotal

        if self.projection_memory_count == 0:
            # Use existing projection count as baseline
            self.projection_memory_count = existing_count

        growth_ratio = (current_count - self.projection_memory_count) / max(
            self.projection_memory_count, 1
        )

        threshold = self.umap_config.get('recompute_threshold', 0.5)

        if growth_ratio > threshold:
            logger.info(
                f"Corpus grew by {growth_ratio*100:.1f}% "
                f"({self.projection_memory_count} -> {current_count}), "
                f"triggering recomputation"
            )
            return True

        return False

    def _create_umap_model(self):
        """
        Create a new UMAP model with configured parameters.

        Returns:
            Configured UMAP instance
        """
        if not UMAP_AVAILABLE:
            raise RuntimeError("UMAP not available")

        return umap.UMAP(
            n_components=self.umap_config.get('n_components', 3),
            n_neighbors=self.umap_config.get('n_neighbors', 15),
            min_dist=self.umap_config.get('min_dist', 0.1),
            metric=self.umap_config.get('metric', 'cosine'),
            random_state=self.umap_config.get('random_state', 42),
            low_memory=self.umap_config.get('low_memory', False),
            n_epochs=self.umap_config.get('n_epochs', 200),
            init=self.umap_config.get('init', 'spectral'),
            verbose=False
        )

    def _save_projections(
        self,
        db: Session,
        memory_ids: List[uuid.UUID],
        projected: np.ndarray
    ):
        """
        Save projection coordinates to database.

        Args:
            db: Database session
            memory_ids: List of memory UUIDs
            projected: Array of shape (N, 3) with projection coordinates
        """
        now = datetime.utcnow()

        for i, memory_id in enumerate(memory_ids):
            x, y, z = projected[i]

            # Check if projection already exists
            existing = db.query(Projection).filter(
                Projection.memory_id == memory_id
            ).first()

            if existing:
                # Update existing
                existing.x = float(x)
                existing.y = float(y)
                existing.z = float(z)
                existing.updated_at = now
            else:
                # Create new
                projection = Projection(
                    memory_id=memory_id,
                    x=float(x),
                    y=float(y),
                    z=float(z),
                    updated_at=now
                )
                db.add(projection)

        db.commit()
        logger.debug(f"Saved {len(memory_ids)} projections to database")

    def get_stats(self, db: Session) -> Dict[str, any]:
        """
        Get projection statistics.

        Args:
            db: Database session

        Returns:
            Dictionary with projection stats
        """
        return {
            'projection_exists': self.model is not None,
            'projection_created_at': (
                self.projection_created_at.isoformat()
                if self.projection_created_at else None
            ),
            'projected_memory_count': self.projection_memory_count,
            'stored_projections': db.query(Projection).count(),
            'umap_available': UMAP_AVAILABLE,
            'incremental_enabled': self.umap_config.get('incremental_enabled', True),
            'recompute_threshold': self.umap_config.get('recompute_threshold', 0.5),
        }


class ProjectionVisualizationData:
    """
    Helper class for preparing visualization data.

    Combines projection coordinates with memory metadata for rendering.
    """

    @staticmethod
    def get_visualization_data(
        db: Session,
        include_depth: bool = True,
        user_position: Optional[np.ndarray] = None
    ) -> List[Dict]:
        """
        Get complete visualization data for all projected memories.

        Args:
            db: Database session
            include_depth: Include depth scores in output
            user_position: Optional user position for depth calculation

        Returns:
            List of dictionaries with visualization data
        """
        from retrieval.depth import get_depth_calculator

        # Query all memories with projections
        memories = db.query(Memory).join(Projection).all()

        data = []
        depth_calculator = get_depth_calculator() if include_depth else None

        for memory in memories:
            proj = memory.projection

            item = {
                'id': str(memory.id),
                'x': proj.x,
                'y': proj.y,
                'z': proj.z,
                'created_at': memory.created_at.isoformat(),
                'interaction_count': memory.interaction_count,
                'word_count': memory.word_count,
                'sentiment': memory.sentiment,
                'preview': memory.raw_text[:50] + '...' if len(memory.raw_text) > 50 else memory.raw_text,
            }

            # Include depth if requested and user position provided
            if include_depth and user_position is not None and depth_calculator:
                depth = depth_calculator.compute_depth(
                    db, memory.id, user_position
                )
                item['depth'] = depth

            data.append(item)

        return data


# Global projector instance
_projector: Optional[UMAPProjector] = None


def get_projector() -> UMAPProjector:
    """
    Get or create the global UMAP projector instance.

    Returns:
        UMAPProjector instance
    """
    global _projector
    if _projector is None:
        _projector = UMAPProjector()
    return _projector


def reset_projector():
    """Reset the global projector instance (useful for testing)."""
    global _projector
    _projector = None
