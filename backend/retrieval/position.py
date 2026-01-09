"""
User position tracking in the 384-dimensional embedding space.

This module manages the user's current position in the memory jar,
which determines spatial proximity for retrieval and navigation.
"""

import logging
import numpy as np
from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.db.models import Memory
from backend.graph.faiss_index import get_faiss_index

logger = logging.getLogger(__name__)


class UserPosition:
    """
    Tracks and manages a user's position in the embedding space.

    The user's position is a 384-dimensional vector that represents their
    current location in the memory jar. This position is used for:
    - Computing proximity to memories for retrieval
    - Updating after memory creation or interaction
    - Smooth interpolation for visualization
    """

    EMBEDDING_DIM = 384

    def __init__(self):
        """Initialize position tracking with in-memory session state."""
        self._position: Optional[np.ndarray] = None
        self._last_updated: Optional[datetime] = None
        self._last_memory_id: Optional[str] = None
        self._interpolation_enabled: bool = True
        self._interpolation_steps: int = 10  # For smooth transitions

    @property
    def position(self) -> Optional[np.ndarray]:
        """Get the current position vector."""
        return self._position

    @property
    def last_updated(self) -> Optional[datetime]:
        """Get the timestamp of last position update."""
        return self._last_updated

    @property
    def last_memory_id(self) -> Optional[str]:
        """Get the ID of the last memory that influenced position."""
        return self._last_memory_id

    def is_initialized(self) -> bool:
        """Check if position has been initialized."""
        return self._position is not None

    def initialize(
        self,
        db: Session,
        strategy: str = "centroid",
        embedding: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """
        Initialize user position using one of several strategies.

        Args:
            db: Database session
            strategy: Initialization strategy:
                - "origin": Start at zero vector
                - "centroid": Start at centroid of all memories
                - "last_memory": Start at most recently created memory
                - "custom": Use provided embedding vector
            embedding: Custom embedding vector (required if strategy="custom")

        Returns:
            Initialized position vector

        Raises:
            ValueError: If strategy is invalid or required args missing
        """
        if strategy == "origin":
            self._position = np.zeros(self.EMBEDDING_DIM, dtype=np.float32)
            logger.info("Initialized position at origin")

        elif strategy == "centroid":
            self._position = self._compute_centroid(db)
            logger.info("Initialized position at centroid of all memories")

        elif strategy == "last_memory":
            last_memory = self._get_last_memory(db)
            if last_memory:
                # Get embedding from FAISS
                faiss_index = get_faiss_index()
                embedding = faiss_index.get_embedding_by_id(last_memory.id)

                if embedding is not None:
                    self._position = embedding.astype(np.float32)
                    self._last_memory_id = str(last_memory.id)
                    logger.info(f"Initialized position at last memory: {last_memory.id}")
                else:
                    # Fallback to origin if embedding not in FAISS
                    self._position = np.zeros(self.EMBEDDING_DIM, dtype=np.float32)
                    logger.info("Last memory has no embedding, initialized position at origin")
            else:
                # Fallback to origin if no memories exist
                self._position = np.zeros(self.EMBEDDING_DIM, dtype=np.float32)
                logger.info("No memories found, initialized position at origin")

        elif strategy == "custom":
            if embedding is None:
                raise ValueError("Custom embedding required for 'custom' strategy")
            if embedding.shape[0] != self.EMBEDDING_DIM:
                raise ValueError(
                    f"Embedding dimension {embedding.shape[0]} does not match "
                    f"expected {self.EMBEDDING_DIM}"
                )
            self._position = embedding.astype(np.float32)
            logger.info("Initialized position with custom embedding")

        else:
            raise ValueError(
                f"Invalid strategy '{strategy}'. Must be one of: "
                "origin, centroid, last_memory, custom"
            )

        self._last_updated = datetime.utcnow()
        return self._position

    def update(
        self,
        new_position: np.ndarray,
        memory_id: Optional[str] = None,
        smooth: bool = True
    ) -> np.ndarray:
        """
        Update user position to a new location.

        Args:
            new_position: New position vector
            memory_id: ID of memory that triggered update (optional)
            smooth: Whether to use smooth interpolation (for visualization)

        Returns:
            Updated position vector

        Raises:
            ValueError: If new_position has wrong dimensions
        """
        if new_position.shape[0] != self.EMBEDDING_DIM:
            raise ValueError(
                f"Position dimension {new_position.shape[0]} does not match "
                f"expected {self.EMBEDDING_DIM}"
            )

        if smooth and self._interpolation_enabled and self._position is not None:
            # Store interpolation path for visualization
            self._interpolation_path = self._create_interpolation_path(
                self._position, new_position
            )

        self._position = new_position.astype(np.float32)
        self._last_updated = datetime.utcnow()
        if memory_id:
            self._last_memory_id = memory_id

        logger.debug(f"Updated position (smooth={smooth})")
        return self._position

    def update_to_memory(
        self,
        db: Session,
        memory_id: str,
        smooth: bool = True
    ) -> Optional[np.ndarray]:
        """
        Update position to a specific memory's embedding.

        Args:
            db: Database session
            memory_id: UUID of the memory (can be string or UUID)
            smooth: Whether to use smooth interpolation

        Returns:
            Updated position vector, or None if memory not found
        """
        # Convert string to UUID if needed
        if isinstance(memory_id, str):
            import uuid as uuid_module
            memory_id = uuid_module.UUID(memory_id)

        # Check if memory exists
        memory = db.query(Memory).filter(Memory.id == memory_id).first()
        if not memory:
            logger.warning(f"Memory {memory_id} not found")
            return None

        # Get embedding from FAISS
        faiss_index = get_faiss_index()
        embedding = faiss_index.get_embedding_by_id(memory_id)

        if embedding is None:
            logger.warning(f"Memory {memory_id} has no embedding in FAISS")
            return None

        return self.update(embedding, memory_id=str(memory_id), smooth=smooth)

    def return_to_center(self, db: Session, smooth: bool = True) -> np.ndarray:
        """
        Return user position to the centroid of all memories.

        This is the "home" or "center" of the jar.

        Args:
            db: Database session
            smooth: Whether to use smooth interpolation

        Returns:
            Updated position vector at centroid
        """
        centroid = self._compute_centroid(db)
        self.update(centroid, smooth=smooth)
        logger.info("Returned position to center (centroid)")
        return self._position

    def get_interpolation_path(self) -> Optional[np.ndarray]:
        """
        Get the interpolation path for smooth position transitions.

        Returns:
            Array of shape (steps, 768) representing the interpolation path,
            or None if no interpolation is in progress
        """
        return getattr(self, '_interpolation_path', None)

    def _compute_centroid(self, db: Session) -> np.ndarray:
        """
        Compute the centroid of all memory embeddings.

        Args:
            db: Database session

        Returns:
            Centroid vector (mean of all embeddings)
        """
        # Get FAISS index
        faiss_index = get_faiss_index()

        # Check if index is empty
        if faiss_index.index.ntotal == 0:
            logger.warning("No embeddings in FAISS index, returning zero vector")
            return np.zeros(self.EMBEDDING_DIM, dtype=np.float32)

        # Collect all embeddings from FAISS
        embeddings = []
        for faiss_idx in range(faiss_index.index.ntotal):
            vector = faiss_index.index.reconstruct(int(faiss_idx))
            embeddings.append(vector)

        embeddings_array = np.array(embeddings)

        # Compute mean (centroid)
        centroid = np.mean(embeddings_array, axis=0)
        logger.debug(f"Computed centroid from {len(embeddings)} memories")

        return centroid.astype(np.float32)

    def _get_last_memory(self, db: Session) -> Optional[Memory]:
        """
        Get the most recently created memory.

        Args:
            db: Database session

        Returns:
            Most recent Memory object, or None if no memories exist
        """
        return db.query(Memory).order_by(Memory.created_at.desc()).first()

    def _create_interpolation_path(
        self,
        start: np.ndarray,
        end: np.ndarray
    ) -> np.ndarray:
        """
        Create a smooth interpolation path between two positions.

        Uses linear interpolation (lerp) with configurable steps.

        Args:
            start: Starting position vector
            end: Ending position vector

        Returns:
            Array of shape (steps, 768) representing the interpolation path
        """
        steps = self._interpolation_steps
        path = np.zeros((steps, self.EMBEDDING_DIM), dtype=np.float32)

        for i in range(steps):
            t = i / (steps - 1) if steps > 1 else 0
            path[i] = (1 - t) * start + t * end

        return path

    def compute_distance(self, embedding: np.ndarray) -> float:
        """
        Compute L2 (Euclidean) distance from current position to an embedding.

        Args:
            embedding: Target embedding vector

        Returns:
            L2 distance (always non-negative)

        Raises:
            RuntimeError: If position is not initialized
        """
        if self._position is None:
            raise RuntimeError("Position not initialized")

        distance = np.linalg.norm(self._position - embedding)
        return float(distance)

    def to_dict(self) -> Dict[str, Any]:
        """
        Serialize position state to dictionary.

        Returns:
            Dictionary containing position state
        """
        return {
            "position": self._position.tolist() if self._position is not None else None,
            "last_updated": self._last_updated.isoformat() if self._last_updated else None,
            "last_memory_id": self._last_memory_id,
            "is_initialized": self.is_initialized(),
        }


# Session-based position storage
_position_store: Dict[str, UserPosition] = {}


def get_user_position(session_id: str = "default") -> UserPosition:
    """
    Get or create a UserPosition for a given session.

    Args:
        session_id: Session identifier (default: "default" for single-user MVP)

    Returns:
        UserPosition instance for this session
    """
    if session_id not in _position_store:
        _position_store[session_id] = UserPosition()
        logger.info(f"Created new UserPosition for session: {session_id}")

    return _position_store[session_id]


def clear_position(session_id: str = "default") -> None:
    """
    Clear the position for a given session.

    Args:
        session_id: Session identifier
    """
    if session_id in _position_store:
        del _position_store[session_id]
        logger.info(f"Cleared position for session: {session_id}")
