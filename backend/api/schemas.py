"""
Pydantic schemas for API request and response validation.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, field_validator
import uuid


# Request schemas
class CreateMemoryRequest(BaseModel):
    """Request model for creating a new memory."""
    text: str = Field(..., min_length=1, max_length=10000, description="Memory text content")

    @field_validator('text')
    @classmethod
    def validate_text(cls, v: str) -> str:
        """Validate text is not just whitespace."""
        if not v or not v.strip():
            raise ValueError("Text cannot be empty or whitespace only")
        return v.strip()


class UpdatePositionRequest(BaseModel):
    """Request model for updating user position."""
    memory_id: Optional[str] = Field(None, description="Memory ID to move to")
    strategy: Optional[str] = Field("last_memory", description="Position strategy: origin, centroid, last_memory")


class RecordInteractionRequest(BaseModel):
    """Request model for recording memory interaction."""
    interaction_type: str = Field("view", description="Type of interaction: view, edit, share")


class AddCommentRequest(BaseModel):
    """Request model for adding a comment to a memory."""
    text: str = Field(..., min_length=1, max_length=5000, description="Comment text")


class AddTagRequest(BaseModel):
    """Request model for adding a tag to a memory."""
    tag: str = Field(..., min_length=1, max_length=100, description="Tag name")


# Response schemas
class EntityResponse(BaseModel):
    """Entity information in memory response."""
    text: str
    type: str
    start_pos: int
    end_pos: int

    class Config:
        from_attributes = True


class KeywordResponse(BaseModel):
    """Keyword information in memory response."""
    keyword: str
    score: float

    class Config:
        from_attributes = True


class EdgeResponse(BaseModel):
    """Edge information in memory response."""
    connected_memory_id: str
    edge_type: str
    weight: float


class ProjectionResponse(BaseModel):
    """3D projection coordinates."""
    x: float
    y: float
    z: float


class MemoryResponse(BaseModel):
    """Complete memory response with all enrichments."""
    id: str
    raw_text: str
    created_at: datetime
    interaction_count: int
    last_interacted: Optional[datetime]
    sentiment: Optional[float]
    word_count: int
    metadata: Dict[str, Any]

    # NLP enrichments
    entities: List[EntityResponse] = []
    keywords: List[KeywordResponse] = []

    # Graph connections
    edges: List[EdgeResponse] = []

    # Visualization
    projection: Optional[ProjectionResponse] = None

    class Config:
        from_attributes = True


class CreateMemoryResponse(BaseModel):
    """Response for memory creation."""
    id: str
    status: str = "created"
    message: str = "Memory created successfully"


class SurfaceMemoryResponse(BaseModel):
    """Individual memory in surface results."""
    id: str
    raw_text: str
    preview: str  # First 20 words
    created_at: datetime
    depth: float
    distance: float
    sentiment: Optional[float]
    interaction_count: int
    word_count: int
    keywords: List[str] = []

    class Config:
        from_attributes = True


class SurfaceMemoriesResponse(BaseModel):
    """Response for surface memories endpoint."""
    memories: List[SurfaceMemoryResponse]
    count: int
    depth_threshold: float
    user_position_initialized: bool


class PositionResponse(BaseModel):
    """Response for position update."""
    status: str
    message: str
    position: Optional[List[float]] = None
    last_memory_id: Optional[str] = None
    last_updated: Optional[datetime] = None


class InteractionResponse(BaseModel):
    """Response for interaction recording."""
    status: str
    message: str
    memory_id: str
    interaction_count: int


class VisualizationDataPoint(BaseModel):
    """Single memory point in visualization."""
    id: str
    x: float
    y: float
    z: float
    preview: str
    created_at: datetime
    interaction_count: int
    word_count: int
    sentiment: Optional[float]
    depth: Optional[float] = None


class VisualizationResponse(BaseModel):
    """Response for visualization projection endpoint."""
    memories: List[VisualizationDataPoint]
    count: int
    user_position: Optional[List[float]] = None


class ExportData(BaseModel):
    """Complete data export structure."""
    exported_at: datetime
    memory_count: int
    memories: List[MemoryResponse]
    faiss_index_stats: Dict[str, Any]


class HealthCheckResponse(BaseModel):
    """Health check response."""
    status: str
    service: str
    database: str
    faiss_index: Dict[str, Any]
    celery: str
    timestamp: datetime


class ErrorResponse(BaseModel):
    """Standard error response."""
    error: str
    detail: Optional[str] = None
    status_code: int
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ImportRequest(BaseModel):
    """Request model for importing data."""
    data: ExportData
    merge_strategy: str = Field(
        "skip_existing",
        description="Import strategy: skip_existing, overwrite, or fail_on_duplicate"
    )
    rebuild_faiss: bool = Field(True, description="Rebuild FAISS index from embeddings")


class ImportResponse(BaseModel):
    """Response for data import."""
    status: str
    message: str
    memories_imported: int
    memories_skipped: int
    errors: List[str] = []
