"""
Visualization system for memory jar.

Provides UMAP projection for dimensionality reduction and
visualization data preparation.
"""

from backend.visualization.projection import (
    UMAPProjector,
    ProjectionVisualizationData,
    get_projector,
    reset_projector,
    UMAP_AVAILABLE
)

__all__ = [
    "UMAPProjector",
    "ProjectionVisualizationData",
    "get_projector",
    "reset_projector",
    "UMAP_AVAILABLE",
]
