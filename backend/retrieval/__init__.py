"""
Memory retrieval system.

Provides position tracking, depth calculation, and retrieval algorithms
for surfacing memories in the jar.
"""

from backend.retrieval.position import UserPosition, get_user_position, clear_position
from backend.retrieval.depth import (
    DepthCalculator,
    DepthFilter,
    get_depth_calculator,
    reset_depth_calculator
)
from backend.retrieval.algorithm import (
    RetrievalResult,
    MemoryRetrieval,
    get_retrieval,
    reset_retrieval
)

__all__ = [
    # Position tracking
    "UserPosition",
    "get_user_position",
    "clear_position",
    # Depth calculation
    "DepthCalculator",
    "DepthFilter",
    "get_depth_calculator",
    "reset_depth_calculator",
    # Retrieval algorithm
    "RetrievalResult",
    "MemoryRetrieval",
    "get_retrieval",
    "reset_retrieval",
]
