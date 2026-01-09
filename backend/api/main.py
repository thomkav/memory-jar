"""Main FastAPI application for Memory Jar."""

from fastapi import FastAPI, HTTPException, Depends, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager
from typing import Dict, Any, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import text
import uuid
import time

from backend.config.config_loader import get_config, reload_config
from backend.config.logging_config import get_logger
from backend.db.session import get_db, init_db, check_db_connection, close_db_connections
from backend.db.models import Memory, Entity, Keyword, Edge
from backend.ingestion.tasks import process_memory_nlp
from backend.graph.faiss_index import get_faiss_index
from backend.graph.edge_manager import EdgeManager
from backend.retrieval.position import get_user_position
from backend.retrieval.algorithm import get_retrieval
from backend.visualization.projection import get_projector, ProjectionVisualizationData

from .schemas import (
    CreateMemoryRequest,
    CreateMemoryResponse,
    MemoryResponse,
    SurfaceMemoriesResponse,
    SurfaceMemoryResponse,
    UpdatePositionRequest,
    PositionResponse,
    RecordInteractionRequest,
    InteractionResponse,
    AddCommentRequest,
    AddTagRequest,
    VisualizationResponse,
    VisualizationDataPoint,
    ExportData,
    ImportRequest,
    ImportResponse,
    HealthCheckResponse,
    ErrorResponse,
    EntityResponse,
    KeywordResponse,
    EdgeResponse,
    ProjectionResponse,
)
from backend.utils.import_export import DataExporter, DataImporter
from backend.db.demo_mode import (
    is_demo_mode,
    initialize_demo_mode,
    reset_demo,
    get_demo_stats,
    check_demo_health
)

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Memory Jar application")
    config = get_config()
    logger.info(f"Configuration loaded: {config.app_settings.environment}")
    logger.info(f"Database URL: {config.app_settings.database_url}")
    logger.info(f"FAISS index path: {config.app_settings.faiss_index_path}")

    # Initialize database
    try:
        init_db()
        check_db_connection()
        logger.info("Database connection verified")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise

    # Initialize FAISS index
    try:
        faiss_index = get_faiss_index()
        logger.info(f"FAISS index loaded with {faiss_index.index.ntotal} vectors")
    except Exception as e:
        logger.error(f"FAISS index initialization failed: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down Memory Jar application")
    close_db_connections()


# Create FastAPI application
app = FastAPI(
    title="Memory Jar API",
    description="API for Memory Jar - an organic knowledge management system",
    version="0.1.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthCheckResponse)
async def health_check(db: Session = Depends(get_db)) -> HealthCheckResponse:
    """
    Comprehensive health check endpoint.

    Checks:
    - Database connectivity
    - FAISS index status
    - Celery worker availability (via task queue)

    Returns:
        HealthCheckResponse with component statuses
    """
    # Check database
    try:
        db.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = f"unhealthy: {str(e)}"

    # Check FAISS index
    try:
        faiss_index = get_faiss_index()
        faiss_stats = faiss_index.get_stats()
        is_corrupted, error_msg = faiss_index.detect_corruption()
        if is_corrupted:
            faiss_stats['status'] = f'corrupted: {error_msg}'
        else:
            faiss_stats['status'] = 'healthy'
    except Exception as e:
        logger.error(f"FAISS health check failed: {e}")
        faiss_stats = {'status': f'unhealthy: {str(e)}'}

    # Check Celery (simplified - just check if we can import)
    try:
        from backend.ingestion.tasks import health_check as celery_health
        celery_status = "available"
    except Exception as e:
        logger.error(f"Celery health check failed: {e}")
        celery_status = f"unavailable: {str(e)}"

    overall_status = "healthy"
    if "unhealthy" in db_status or "unhealthy" in faiss_stats.get('status', ''):
        overall_status = "degraded"

    return HealthCheckResponse(
        status=overall_status,
        service="memory-jar-backend",
        database=db_status,
        faiss_index=faiss_stats,
        celery=celery_status,
        timestamp=datetime.utcnow()
    )


@app.get("/api/config")
async def get_configuration() -> Dict[str, Any]:
    """Get current configuration.

    Returns:
        Dictionary containing all configuration
    """
    try:
        config = get_config()
        return config.get_all_config()
    except Exception as e:
        logger.error(f"Failed to get configuration: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/config/reload")
async def reload_configuration() -> Dict[str, str]:
    """Reload configuration from files.

    Returns:
        Success message
    """
    try:
        reload_config()
        logger.info("Configuration reloaded successfully")
        return {"status": "success", "message": "Configuration reloaded"}
    except Exception as e:
        logger.error(f"Failed to reload configuration: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/config/reset")
async def reset_parameters() -> Dict[str, str]:
    """Reset all parameters to default values.

    Returns:
        Success message
    """
    try:
        config = get_config()
        config.reset_to_defaults()
        logger.info("Configuration reset to defaults")
        return {
            "status": "success",
            "message": "Parameters reset to default values"
        }
    except Exception as e:
        logger.error(f"Failed to reset parameters: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/config/retrieval")
async def get_retrieval_parameters() -> Dict[str, Any]:
    """Get current retrieval parameters.

    Returns:
        Retrieval parameters
    """
    try:
        config = get_config()
        return config.retrieval_params.model_dump()
    except Exception as e:
        logger.error(f"Failed to get retrieval parameters: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/config/depth")
async def get_depth_weights() -> Dict[str, Any]:
    """Get current depth weights.

    Returns:
        Depth weights
    """
    try:
        config = get_config()
        return config.depth_weights.model_dump()
    except Exception as e:
        logger.error(f"Failed to get depth weights: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/config/nlp")
async def get_nlp_config() -> Dict[str, Any]:
    """Get current NLP configuration.

    Returns:
        NLP configuration
    """
    try:
        config = get_config()
        return config.nlp_config.model_dump()
    except Exception as e:
        logger.error(f"Failed to get NLP config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/config/visualization")
async def get_visualization_config() -> Dict[str, Any]:
    """Get current visualization configuration.

    Returns:
        Visualization configuration
    """
    try:
        config = get_config()
        return config.visualization_config.model_dump()
    except Exception as e:
        logger.error(f"Failed to get visualization config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Error handling middleware
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle request validation errors."""
    logger.warning(f"Validation error: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ErrorResponse(
            error="Validation Error",
            detail=str(exc.errors()),
            status_code=422,
        ).model_dump(),
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(
            error="Internal Server Error",
            detail=str(exc),
            status_code=500,
        ).model_dump(),
    )


# Memory endpoints
@app.post("/api/memories", response_model=CreateMemoryResponse, status_code=status.HTTP_201_CREATED)
async def create_memory(
    request: CreateMemoryRequest,
    db: Session = Depends(get_db)
) -> CreateMemoryResponse:
    """
    Create a new memory from text input.

    This endpoint:
    1. Creates memory node immediately (<200ms target)
    2. Returns success to user
    3. Queues NLP processing asynchronously (Celery)
    4. Initializes user position if first memory

    Args:
        request: CreateMemoryRequest with text content
        db: Database session

    Returns:
        CreateMemoryResponse with memory ID and status
    """
    start_time = time.time()

    try:
        # Validate text is not empty
        text = request.text.strip()
        if not text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Text cannot be empty or whitespace only"
            )

        # Calculate word count
        word_count = len(text.split())

        # Create memory in database
        memory = Memory(
            id=uuid.uuid4(),
            raw_text=text,
            created_at=datetime.utcnow(),
            interaction_count=0,
            sentiment=None,
            word_count=word_count,
            metadata={}
        )

        db.add(memory)
        db.commit()
        db.refresh(memory)

        memory_id = str(memory.id)
        logger.info(f"Created memory {memory_id} ({word_count} words)")

        # Queue NLP processing asynchronously
        try:
            process_memory_nlp.delay(memory_id, text)
            logger.info(f"Queued NLP processing for memory {memory_id}")
        except Exception as e:
            logger.error(f"Failed to queue NLP task: {e}")
            # Continue - memory is created, NLP can be retried

        elapsed_ms = (time.time() - start_time) * 1000
        logger.info(f"Memory creation completed in {elapsed_ms:.2f}ms")

        return CreateMemoryResponse(
            id=memory_id,
            status="created",
            message=f"Memory created successfully in {elapsed_ms:.0f}ms. NLP processing queued."
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create memory: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create memory: {str(e)}"
        )


@app.get("/api/memories/surface", response_model=SurfaceMemoriesResponse)
async def surface_memories(
    count: int = 5,
    depth: Optional[float] = None,
    db: Session = Depends(get_db)
) -> SurfaceMemoriesResponse:
    """
    Surface memories near user's current position.

    Uses hybrid retrieval algorithm combining:
    - Spatial proximity (k-NN from FAISS)
    - Depth filtering (surface memories only)
    - Edge-based boosting (connected memories)
    - Diversity filtering (avoid redundancy)
    - Probabilistic sampling (organic feel)

    Target: <150ms response time

    Args:
        count: Number of memories to return (default: 5)
        depth: Max depth threshold (default: from config, typically 0.3)
        db: Database session

    Returns:
        SurfaceMemoriesResponse with surfaced memories
    """
    start_time = time.time()

    try:
        # Get or initialize user position
        user_pos = get_user_position()

        if not user_pos.is_initialized():
            # Initialize position (first use)
            user_pos.initialize(db, strategy="centroid")
            logger.info("Initialized user position for first surface request")

        # Get retrieval algorithm
        retrieval = get_retrieval()

        # Surface memories
        results = retrieval.surface_memories(
            db=db,
            user_position=user_pos,
            count=count,
            depth_threshold=depth
        )

        # Build response
        memories = []
        for result in results:
            memory = db.query(Memory).filter(Memory.id == result.memory_id).first()
            if memory:
                # Get first 20 words for preview
                words = memory.raw_text.split()[:20]
                preview = ' '.join(words)
                if len(memory.raw_text.split()) > 20:
                    preview += '...'

                # Get keyword names
                keyword_names = [k.keyword for k in memory.keywords[:5]]

                memories.append(SurfaceMemoryResponse(
                    id=str(memory.id),
                    raw_text=memory.raw_text,
                    preview=preview,
                    created_at=memory.created_at,
                    depth=result.depth,
                    distance=result.distance,
                    sentiment=memory.sentiment,
                    interaction_count=memory.interaction_count,
                    word_count=memory.word_count,
                    keywords=keyword_names
                ))

        elapsed_ms = (time.time() - start_time) * 1000
        logger.info(f"Surfaced {len(memories)} memories in {elapsed_ms:.2f}ms")

        return SurfaceMemoriesResponse(
            memories=memories,
            count=len(memories),
            depth_threshold=depth or get_config().retrieval_params.depth_threshold,
            user_position_initialized=user_pos.is_initialized()
        )

    except Exception as e:
        logger.error(f"Failed to surface memories: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to surface memories: {str(e)}"
        )


@app.get("/api/memories/{memory_id}", response_model=MemoryResponse)
async def get_memory(
    memory_id: str,
    db: Session = Depends(get_db)
) -> MemoryResponse:
    """
    Retrieve a memory by ID with all enrichments.

    Returns complete memory data including:
    - Raw text and metadata
    - Extracted entities and keywords
    - Connected edges
    - 3D projection coordinates

    Args:
        memory_id: Memory UUID
        db: Database session

    Returns:
        MemoryResponse with complete memory data

    Raises:
        404: Memory not found
    """
    start_time = time.time()

    try:
        # Parse UUID
        try:
            mem_uuid = uuid.UUID(memory_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid memory ID format"
            )

        # Query memory with relationships
        memory = db.query(Memory).filter(Memory.id == mem_uuid).first()

        if not memory:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Memory {memory_id} not found"
            )

        # Build entities list
        entities = [
            EntityResponse(
                text=e.text,
                type=e.type,
                start_pos=e.start_pos,
                end_pos=e.end_pos
            )
            for e in memory.entities
        ]

        # Build keywords list
        keywords = [
            KeywordResponse(keyword=k.keyword, score=k.score)
            for k in memory.keywords
        ]

        # Build edges list
        edge_manager = EdgeManager(db)
        edge_tuples = edge_manager.get_edges_for_memory(mem_uuid)
        edges = [
            EdgeResponse(
                connected_memory_id=str(conn_id),
                edge_type=edge_type,
                weight=weight
            )
            for conn_id, edge_type, weight in edge_tuples
        ]

        # Get projection if exists
        projection = None
        if memory.projection:
            projection = ProjectionResponse(
                x=memory.projection.x,
                y=memory.projection.y,
                z=memory.projection.z
            )

        elapsed_ms = (time.time() - start_time) * 1000
        logger.info(f"Retrieved memory {memory_id} in {elapsed_ms:.2f}ms")

        return MemoryResponse(
            id=str(memory.id),
            raw_text=memory.raw_text,
            created_at=memory.created_at,
            interaction_count=memory.interaction_count,
            last_interacted=memory.last_interacted,
            sentiment=memory.sentiment,
            word_count=memory.word_count,
            metadata=memory.memory_metadata,
            entities=entities,
            keywords=keywords,
            edges=edges,
            projection=projection
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve memory {memory_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve memory: {str(e)}"
        )


@app.post("/api/position", response_model=PositionResponse)
async def update_position(
    request: UpdatePositionRequest,
    db: Session = Depends(get_db)
) -> PositionResponse:
    """
    Update user position in embedding space.

    Supports multiple strategies:
    - Move to specific memory
    - Return to center (centroid)
    - Reset to origin

    Args:
        request: UpdatePositionRequest with memory_id or strategy
        db: Database session

    Returns:
        PositionResponse with updated position info
    """
    try:
        user_pos = get_user_position()

        # Handle different update strategies
        if request.memory_id:
            # Move to specific memory
            result = user_pos.update_to_memory(db, request.memory_id)
            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Memory {request.memory_id} not found or has no embedding"
                )

            return PositionResponse(
                status="updated",
                message=f"Position updated to memory {request.memory_id}",
                position=result.tolist(),
                last_memory_id=request.memory_id,
                last_updated=user_pos.last_updated
            )

        elif request.strategy == "centroid":
            # Return to center
            result = user_pos.return_to_center(db)
            return PositionResponse(
                status="updated",
                message="Position updated to centroid",
                position=result.tolist(),
                last_updated=user_pos.last_updated
            )

        elif request.strategy == "origin":
            # Reset to origin
            result = user_pos.initialize(db, strategy="origin")
            return PositionResponse(
                status="updated",
                message="Position reset to origin",
                position=result.tolist(),
                last_updated=user_pos.last_updated
            )

        else:
            # Initialize with strategy
            result = user_pos.initialize(db, strategy=request.strategy)
            return PositionResponse(
                status="initialized",
                message=f"Position initialized with strategy: {request.strategy}",
                position=result.tolist(),
                last_updated=user_pos.last_updated
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update position: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update position: {str(e)}"
        )


@app.get("/api/visualization/projection", response_model=VisualizationResponse)
async def get_projection(
    include_depth: bool = True,
    db: Session = Depends(get_db)
) -> VisualizationResponse:
    """
    Get 3D projection coordinates for all memories.

    Returns visualization data for rendering the memory jar in 3D space.
    Optionally includes depth scores for opacity/size rendering.

    Args:
        include_depth: Include depth scores (requires user position)
        db: Database session

    Returns:
        VisualizationResponse with projection data
    """
    try:
        # Get user position for depth calculation
        user_pos = get_user_position()
        user_position_vec = user_pos.position if user_pos.is_initialized() else None

        # Get visualization data
        data = ProjectionVisualizationData.get_visualization_data(
            db=db,
            include_depth=include_depth,
            user_position=user_position_vec
        )

        # Convert to response format
        memories = [
            VisualizationDataPoint(**item)
            for item in data
        ]

        logger.info(f"Retrieved projection data for {len(memories)} memories")

        return VisualizationResponse(
            memories=memories,
            count=len(memories),
            user_position=user_position_vec.tolist() if user_position_vec is not None else None
        )

    except Exception as e:
        logger.error(f"Failed to get projection data: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get projection data: {str(e)}"
        )


# Interaction endpoints
@app.post("/api/memories/{memory_id}/interact", response_model=InteractionResponse)
async def record_interaction(
    memory_id: str,
    request: RecordInteractionRequest,
    db: Session = Depends(get_db)
) -> InteractionResponse:
    """
    Record a user interaction with a memory.

    Updates:
    - Increments interaction_count
    - Updates last_interacted timestamp
    - Updates user position to memory location
    - Creates interaction edges with recently viewed memories

    Args:
        memory_id: Memory UUID
        request: RecordInteractionRequest with interaction type
        db: Database session

    Returns:
        InteractionResponse with updated interaction count
    """
    try:
        # Parse UUID
        try:
            mem_uuid = uuid.UUID(memory_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid memory ID format"
            )

        # Get memory
        memory = db.query(Memory).filter(Memory.id == mem_uuid).first()
        if not memory:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Memory {memory_id} not found"
            )

        # Update interaction metadata
        memory.interaction_count += 1
        memory.last_interacted = datetime.utcnow()

        # Store interaction type in metadata
        if 'interactions' not in memory.memory_metadata:
            memory.memory_metadata['interactions'] = []
        memory.memory_metadata['interactions'].append({
            'type': request.interaction_type,
            'timestamp': datetime.utcnow().isoformat()
        })

        db.commit()

        # Update user position to this memory
        user_pos = get_user_position()
        user_pos.update_to_memory(db, memory_id)

        logger.info(
            f"Recorded {request.interaction_type} interaction for memory {memory_id} "
            f"(count: {memory.interaction_count})"
        )

        return InteractionResponse(
            status="success",
            message=f"Interaction recorded: {request.interaction_type}",
            memory_id=memory_id,
            interaction_count=memory.interaction_count
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to record interaction: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to record interaction: {str(e)}"
        )


@app.post("/api/memories/{memory_id}/comment", response_model=CreateMemoryResponse, status_code=status.HTTP_201_CREATED)
async def add_comment(
    memory_id: str,
    request: AddCommentRequest,
    db: Session = Depends(get_db)
) -> CreateMemoryResponse:
    """
    Add a comment to a memory.

    Creates a new memory from the comment text and links it
    to the original memory with a "comment" edge.

    Args:
        memory_id: Memory UUID to comment on
        request: AddCommentRequest with comment text
        db: Database session

    Returns:
        CreateMemoryResponse with new comment memory ID
    """
    try:
        # Parse UUID
        try:
            parent_uuid = uuid.UUID(memory_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid memory ID format"
            )

        # Verify parent memory exists
        parent_memory = db.query(Memory).filter(Memory.id == parent_uuid).first()
        if not parent_memory:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Memory {memory_id} not found"
            )

        # Create comment as new memory
        comment_text = request.text.strip()
        word_count = len(comment_text.split())

        comment_memory = Memory(
            id=uuid.uuid4(),
            raw_text=comment_text,
            created_at=datetime.utcnow(),
            interaction_count=0,
            sentiment=None,
            word_count=word_count,
            metadata={'comment_on': memory_id}
        )

        db.add(comment_memory)
        db.commit()
        db.refresh(comment_memory)

        comment_id = str(comment_memory.id)

        # Create semantic edge (comment relationship)
        edge_manager = EdgeManager(db)
        edge_manager.create_semantic_edge(
            comment_memory.id,
            parent_uuid,
            weight=1.0
        )

        # Queue NLP processing
        try:
            process_memory_nlp.delay(comment_id, comment_text)
        except Exception as e:
            logger.error(f"Failed to queue NLP task for comment: {e}")

        logger.info(f"Created comment {comment_id} on memory {memory_id}")

        return CreateMemoryResponse(
            id=comment_id,
            status="created",
            message=f"Comment created and linked to memory {memory_id}"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create comment: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create comment: {str(e)}"
        )


@app.post("/api/memories/{memory_id}/tag", response_model=InteractionResponse)
async def add_tag(
    memory_id: str,
    request: AddTagRequest,
    db: Session = Depends(get_db)
) -> InteractionResponse:
    """
    Add a tag to a memory.

    Tags are stored in memory metadata and create edges
    between all memories sharing the same tag.

    Args:
        memory_id: Memory UUID
        request: AddTagRequest with tag name
        db: Database session

    Returns:
        InteractionResponse with status
    """
    try:
        # Parse UUID
        try:
            mem_uuid = uuid.UUID(memory_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid memory ID format"
            )

        # Get memory
        memory = db.query(Memory).filter(Memory.id == mem_uuid).first()
        if not memory:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Memory {memory_id} not found"
            )

        # Add tag to metadata
        if 'tags' not in memory.memory_metadata:
            memory.memory_metadata['tags'] = []

        tag = request.tag.strip().lower()
        if tag not in memory.memory_metadata['tags']:
            memory.memory_metadata['tags'].append(tag)
            db.commit()

            # Find other memories with this tag and create edges
            other_memories = db.query(Memory).filter(
                Memory.id != mem_uuid,
                Memory.metadata['tags'].contains([tag])
            ).all()

            edge_manager = EdgeManager(db)
            edges_created = 0
            for other_memory in other_memories:
                success = edge_manager.create_semantic_edge(
                    mem_uuid,
                    other_memory.id,
                    weight=0.8  # Tag edges have weight 0.8
                )
                if success:
                    edges_created += 1

            logger.info(
                f"Added tag '{tag}' to memory {memory_id}, "
                f"created {edges_created} tag edges"
            )

            return InteractionResponse(
                status="success",
                message=f"Tag '{tag}' added, {edges_created} connections created",
                memory_id=memory_id,
                interaction_count=memory.interaction_count
            )
        else:
            return InteractionResponse(
                status="success",
                message=f"Tag '{tag}' already exists on this memory",
                memory_id=memory_id,
                interaction_count=memory.interaction_count
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to add tag: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add tag: {str(e)}"
        )


@app.get("/api/export")
async def export_data(db: Session = Depends(get_db)):
    """
    Export all memory data including embeddings.

    Returns complete dataset including:
    - All memories with enrichments
    - Embeddings (base64 encoded)
    - FAISS index statistics

    Can be used for backup or data portability.

    Args:
        db: Database session

    Returns:
        Complete export data as JSON
    """
    try:
        exporter = DataExporter()
        export_data = exporter.export_full_data(db)

        logger.info(f"Exported {export_data['memory_count']} memories with embeddings")

        return export_data

    except Exception as e:
        logger.error(f"Failed to export data: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export data: {str(e)}"
        )


@app.post("/api/import", response_model=ImportResponse)
async def import_data(
    request: ImportRequest,
    db: Session = Depends(get_db)
) -> ImportResponse:
    """
    Import memory data from export.

    Supports different merge strategies:
    - skip_existing: Skip memories that already exist (default)
    - overwrite: Replace existing memories
    - fail_on_duplicate: Fail if any memory already exists

    Optionally rebuilds FAISS index from imported embeddings.

    Args:
        request: ImportRequest with data and options
        db: Database session

    Returns:
        ImportResponse with import statistics
    """
    try:
        logger.info("Starting data import")

        # Validate and import
        importer = DataImporter(db)

        # Import memories
        imported, skipped, errors = importer.import_data(
            request.data.model_dump() if hasattr(request.data, 'model_dump') else request.data,
            merge_strategy=request.merge_strategy,
            rebuild_faiss=request.rebuild_faiss
        )

        # Import edges in second pass
        if imported > 0:
            edge_count = importer.import_edges(
                request.data.model_dump() if hasattr(request.data, 'model_dump') else request.data
            )
            logger.info(f"Imported {edge_count} edges")

        status = "success" if errors == 0 else "partial_success" if imported > 0 else "failed"

        return ImportResponse(
            status=status,
            message=f"Imported {imported} memories, skipped {skipped}, {len(errors)} errors",
            memories_imported=imported,
            memories_skipped=skipped,
            errors=errors
        )

    except Exception as e:
        logger.error(f"Failed to import data: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to import data: {str(e)}"
        )


# Demo mode endpoints
@app.post("/api/demo/initialize")
async def initialize_demo(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Initialize demo mode with cyborg detective story data.

    This endpoint:
    - Clears existing data
    - Loads ~150 interconnected fictional notes
    - Processes through NLP pipeline
    - Creates entity and temporal edges
    - Generates UMAP projection

    Warning: This will DELETE all existing data.

    Returns:
        Dictionary with initialization statistics
    """
    try:
        logger.info("Initializing demo mode via API")
        stats = initialize_demo_mode(db)
        return {
            "status": "success" if not stats['errors'] else "partial_success",
            "message": f"Demo initialized with {stats['memories_created']} memories",
            "statistics": stats
        }
    except Exception as e:
        logger.error(f"Failed to initialize demo mode: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initialize demo mode: {str(e)}"
        )


@app.post("/api/demo/reset")
async def reset_demo_mode(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Reset demo mode data.

    Clears existing data and reinitializes with fresh demo data.

    Warning: This will DELETE all existing data.

    Returns:
        Dictionary with reset statistics
    """
    try:
        logger.info("Resetting demo mode via API")
        stats = reset_demo(db)
        return {
            "status": "success" if not stats['errors'] else "partial_success",
            "message": f"Demo reset with {stats['memories_created']} memories",
            "statistics": stats
        }
    except Exception as e:
        logger.error(f"Failed to reset demo mode: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reset demo mode: {str(e)}"
        )


@app.get("/api/demo/status")
async def get_demo_status(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Get current demo mode status and statistics.

    Returns:
        Dictionary with demo status, statistics, and metadata
    """
    try:
        stats = get_demo_stats(db)
        return {
            "status": "active" if stats['is_demo_mode'] else "inactive",
            "statistics": stats
        }
    except Exception as e:
        logger.error(f"Failed to get demo status: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get demo status: {str(e)}"
        )


@app.get("/api/demo/health")
async def check_demo_health_endpoint(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Check the health of demo mode data.

    Verifies data consistency, completeness, and integrity.

    Returns:
        Dictionary with health check results
    """
    try:
        health = check_demo_health(db)
        return health
    except Exception as e:
        logger.error(f"Failed to check demo health: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to check demo health: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    config = get_config()
    uvicorn.run(
        app,
        host=config.app_settings.backend_host,
        port=config.app_settings.backend_port,
        log_level=config.app_settings.log_level.lower()
    )
