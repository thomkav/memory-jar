"""
Depth calculation for memories in the jar.

Depth represents how "far down" a memory is in the jar, affecting its
encounter probability. Depth is computed as a weighted combination of:
- Distance from user's current position
- Inverse local density (sparse regions are deeper)
- Time since last interaction
- Inverse pin weight (pinned memories stay surfaced)

Depth scores are normalized to [0, 1] range where 0 = surface, 1 = deep.
"""

import logging
import numpy as np
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import uuid

from backend.db.models import Memory
from backend.graph.faiss_index import get_faiss_index
from backend.config.config_loader import get_config

logger = logging.getLogger(__name__)


class DepthCalculator:
    """
    Calculate depth scores for memories based on configurable weights.

    The depth formula is:
    depth_score = (
        w1 * distance_from_current_position +
        w2 * (1 / local_density) +
        w3 * time_since_interaction +
        w4 * (1 - pin_weight)
    )

    Where weights (w1, w2, w3, w4) are configurable and sum to 1.0.
    """

    def __init__(self):
        """Initialize depth calculator with configuration."""
        self.config = get_config()
        self.weights = self.config.depth_weights.weights
        self.distance_config = self.config.depth_weights.distance_normalization
        self.density_config = self.config.depth_weights.local_density
        self.time_config = self.config.depth_weights.time_decay
        self.pin_config = self.config.depth_weights.pin_weights
        self.norm_config = self.config.depth_weights.normalization

    def compute_depth(
        self,
        db: Session,
        memory_id: uuid.UUID,
        user_position: np.ndarray,
        faiss_index=None
    ) -> float:
        """
        Compute depth score for a single memory.

        Args:
            db: Database session
            memory_id: UUID of the memory
            user_position: Current user position vector (768-dim)
            faiss_index: Optional FAISS index (will fetch if not provided)

        Returns:
            Depth score in [0, 1] range (0 = surface, 1 = deep)
        """
        if faiss_index is None:
            faiss_index = get_faiss_index()

        # Get memory from database
        memory = db.query(Memory).filter(Memory.id == memory_id).first()
        if not memory:
            logger.warning(f"Memory {memory_id} not found")
            return 0.5  # Default mid-depth

        # Get embedding from FAISS
        embedding = faiss_index.get_embedding_by_id(memory_id)
        if embedding is None:
            logger.warning(f"No embedding for memory {memory_id}")
            return 0.5

        # Compute individual components
        distance_component = self._compute_distance_component(user_position, embedding)
        density_component = self._compute_density_component(
            memory_id, embedding, faiss_index
        )
        time_component = self._compute_time_component(memory)
        pin_component = self._compute_pin_component(memory)

        # Weighted combination
        depth_score = (
            self.weights.get('distance_from_position', 0.4) * distance_component +
            self.weights.get('inverse_local_density', 0.3) * density_component +
            self.weights.get('time_since_interaction', 0.2) * time_component +
            self.weights.get('inverse_pin_weight', 0.1) * pin_component
        )

        # Normalize and clamp to [0, 1]
        depth_score = self._normalize_depth(depth_score)

        logger.debug(
            f"Depth for {memory_id}: {depth_score:.3f} "
            f"(dist={distance_component:.3f}, dens={density_component:.3f}, "
            f"time={time_component:.3f}, pin={pin_component:.3f})"
        )

        return depth_score

    def compute_depths_batch(
        self,
        db: Session,
        memory_ids: List[uuid.UUID],
        user_position: np.ndarray
    ) -> Dict[uuid.UUID, float]:
        """
        Compute depth scores for multiple memories efficiently.

        Args:
            db: Database session
            memory_ids: List of memory UUIDs
            user_position: Current user position vector (768-dim)

        Returns:
            Dictionary mapping memory_id to depth score
        """
        faiss_index = get_faiss_index()
        depths = {}

        for memory_id in memory_ids:
            depth = self.compute_depth(db, memory_id, user_position, faiss_index)
            depths[memory_id] = depth

        return depths

    def _compute_distance_component(
        self,
        user_position: np.ndarray,
        memory_embedding: np.ndarray
    ) -> float:
        """
        Compute normalized distance from user position.

        Args:
            user_position: User's current position (768-dim)
            memory_embedding: Memory's embedding (768-dim)

        Returns:
            Normalized distance in [0, 1]
        """
        # Compute L2 distance
        distance = np.linalg.norm(user_position - memory_embedding)

        # Normalize based on configuration
        method = self.distance_config.get('method', 'minmax')

        if method == 'minmax':
            max_distance = self.distance_config.get('max_distance', 2.0)
            normalized = min(distance / max_distance, 1.0)
        else:
            # Default: simple division by expected max
            normalized = min(distance / 2.0, 1.0)

        return float(normalized)

    def _compute_density_component(
        self,
        memory_id: uuid.UUID,
        memory_embedding: np.ndarray,
        faiss_index
    ) -> float:
        """
        Compute inverse local density (sparse = deeper).

        Args:
            memory_id: UUID of the memory
            memory_embedding: Memory's embedding (768-dim)
            faiss_index: FAISS index for k-NN queries

        Returns:
            Inverse density score in [0, 1] (high = sparse/deep)
        """
        k = self.density_config.get('k_neighbors', 10)

        # Query k-nearest neighbors (excluding self)
        neighbors = faiss_index.k_nearest_neighbors(
            memory_embedding,
            k=k+1,  # +1 to account for self
            exclude_ids=[memory_id]
        )

        if not neighbors:
            # No neighbors = very sparse = maximum depth
            return 1.0

        # Compute mean distance to k-nearest neighbors
        distances = [dist for _, dist in neighbors[:k]]
        mean_distance = np.mean(distances) if distances else 0.0

        # Higher mean distance = sparser = deeper
        # Normalize by expected max distance
        max_density_distance = 1.0  # Typical max for normalized embeddings
        inverse_density = min(mean_distance / max_density_distance, 1.0)

        return float(inverse_density)

    def _compute_time_component(self, memory: Memory) -> float:
        """
        Compute time-based depth component.

        Memories that haven't been interacted with recently drift deeper.

        Args:
            memory: Memory database object

        Returns:
            Time-based depth in [0, 1]
        """
        if not self.time_config.get('enabled', True):
            return 0.0

        # Use last interaction time, or creation time if never interacted
        reference_time = memory.last_interacted or memory.created_at
        now = datetime.utcnow()

        days_elapsed = (now - reference_time).total_seconds() / 86400

        # Apply exponential decay
        half_life_days = self.time_config.get('half_life_days', 30)
        max_age_days = self.time_config.get('max_age_days', 365)

        # Exponential decay: 2^(-days / half_life)
        decay_factor = 2 ** (-days_elapsed / half_life_days)

        # Invert so older = deeper
        time_depth = 1.0 - decay_factor

        # Clamp to max age
        if days_elapsed > max_age_days:
            time_depth = 1.0

        return float(np.clip(time_depth, 0.0, 1.0))

    def _compute_pin_component(self, memory: Memory) -> float:
        """
        Compute pin-based depth component.

        Pinned memories stay surfaced (low depth).

        Args:
            memory: Memory database object

        Returns:
            Inverse pin weight in [0, 1] (high = unpinned/deep)
        """
        # Check for explicit user pin in metadata
        if memory.memory_metadata.get('pinned', False):
            pin_weight = self.pin_config.get('user_pinned', 1.0)
            return 1.0 - pin_weight

        # Check for high interaction count
        if memory.interaction_count >= 10:
            pin_weight = self.pin_config.get('high_interaction', 0.7)
            return 1.0 - pin_weight

        # Check for recent interaction (last 7 days)
        if memory.last_interacted:
            days_since_interaction = (
                datetime.utcnow() - memory.last_interacted
            ).total_seconds() / 86400

            if days_since_interaction < 7:
                pin_weight = self.pin_config.get('recent', 0.5)
                return 1.0 - pin_weight

        # No pinning
        return 1.0

    def _normalize_depth(self, depth_score: float) -> float:
        """
        Normalize depth score to [0, 1] range.

        Args:
            depth_score: Raw depth score

        Returns:
            Normalized depth in [0, 1]
        """
        min_depth = self.norm_config.get('min_depth', 0.0)
        max_depth = self.norm_config.get('max_depth', 1.0)
        clamp = self.norm_config.get('clamp', True)

        if clamp:
            return float(np.clip(depth_score, min_depth, max_depth))
        else:
            return depth_score


class DepthFilter:
    """
    Filter memories based on depth thresholds.

    Provides utilities for filtering retrieval results by depth.
    """

    def __init__(self, depth_calculator: Optional[DepthCalculator] = None):
        """
        Initialize depth filter.

        Args:
            depth_calculator: Optional DepthCalculator instance
        """
        self.depth_calculator = depth_calculator or DepthCalculator()
        self.config = get_config()

    def filter_by_depth(
        self,
        db: Session,
        memory_ids: List[uuid.UUID],
        user_position: np.ndarray,
        max_depth: float = 0.3,
        min_depth: float = 0.0
    ) -> List[Tuple[uuid.UUID, float]]:
        """
        Filter memories by depth threshold.

        Args:
            db: Database session
            memory_ids: List of candidate memory UUIDs
            user_position: Current user position vector
            max_depth: Maximum depth to include (default: 0.3 for surface)
            min_depth: Minimum depth to include (default: 0.0)

        Returns:
            List of (memory_id, depth_score) tuples for memories within threshold
        """
        # Compute depths for all candidates
        depths = self.depth_calculator.compute_depths_batch(
            db, memory_ids, user_position
        )

        # Filter by threshold
        filtered = [
            (memory_id, depth)
            for memory_id, depth in depths.items()
            if min_depth <= depth <= max_depth
        ]

        # Sort by depth (shallowest first)
        filtered.sort(key=lambda x: x[1])

        logger.debug(
            f"Filtered {len(filtered)}/{len(memory_ids)} memories "
            f"with depth in [{min_depth}, {max_depth}]"
        )

        return filtered

    def filter_surface(
        self,
        db: Session,
        memory_ids: List[uuid.UUID],
        user_position: np.ndarray
    ) -> List[Tuple[uuid.UUID, float]]:
        """
        Filter for surface memories (depth < 0.3).

        Args:
            db: Database session
            memory_ids: List of candidate memory UUIDs
            user_position: Current user position vector

        Returns:
            List of (memory_id, depth_score) tuples for surface memories
        """
        threshold = self.config.retrieval_params.depth_threshold
        return self.filter_by_depth(db, memory_ids, user_position, max_depth=threshold)

    def filter_deep(
        self,
        db: Session,
        memory_ids: List[uuid.UUID],
        user_position: np.ndarray
    ) -> List[Tuple[uuid.UUID, float]]:
        """
        Filter for deep memories (depth > 0.7).

        Args:
            db: Database session
            memory_ids: List of candidate memory UUIDs
            user_position: Current user position vector

        Returns:
            List of (memory_id, depth_score) tuples for deep memories
        """
        threshold = self.config.retrieval_params.deep_dive_threshold
        return self.filter_by_depth(db, memory_ids, user_position, min_depth=threshold)


# Global depth calculator instance
_depth_calculator: Optional[DepthCalculator] = None


def get_depth_calculator() -> DepthCalculator:
    """
    Get or create the global depth calculator instance.

    Returns:
        DepthCalculator instance
    """
    global _depth_calculator
    if _depth_calculator is None:
        _depth_calculator = DepthCalculator()
    return _depth_calculator


def reset_depth_calculator():
    """Reset the global depth calculator (useful for testing/config reload)."""
    global _depth_calculator
    _depth_calculator = None
