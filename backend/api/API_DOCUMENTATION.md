# Memory Jar API Documentation

Complete REST API documentation for the Memory Jar backend.

**Base URL**: `http://localhost:8000`

**OpenAPI/Swagger**: Available at `http://localhost:8000/docs`

---

## Table of Contents

1. [Health and Status](#health-and-status)
2. [Memory Operations](#memory-operations)
3. [Memory Retrieval](#memory-retrieval)
4. [Position Management](#position-management)
5. [Visualization](#visualization)
6. [Interactions](#interactions)
7. [Configuration](#configuration)
8. [Data Export](#data-export)

---

## Health and Status

### GET /health

Check system health status.

**Response**: 200 OK
```json
{
  "status": "healthy",
  "service": "memory-jar-backend",
  "database": "healthy",
  "faiss_index": {
    "status": "healthy",
    "total_vectors": 150,
    "dimension": 768
  },
  "celery": "available",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

---

## Memory Operations

### POST /api/memories

Create a new memory from text input.

**Performance Target**: <200ms response time

**Request Body**:
```json
{
  "text": "Your memory text here (1-10000 characters)"
}
```

**Response**: 201 Created
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "created",
  "message": "Memory created successfully in 87ms. NLP processing queued."
}
```

**Validation**:
- Text must not be empty or whitespace only
- Max length: 10,000 characters

**Errors**:
- 400: Empty or invalid text
- 500: Server error

**Process Flow**:
1. Memory created in database immediately
2. NLP processing queued asynchronously (Celery)
3. User receives instant response
4. Background: Embedding generation, entity extraction, keyword extraction, sentiment analysis
5. FAISS index updated with embedding
6. Entity and temporal edges created automatically

---

### GET /api/memories/{memory_id}

Retrieve a memory by ID with all enrichments.

**Performance Target**: <150ms response time

**Path Parameters**:
- `memory_id` (string, UUID): Memory identifier

**Response**: 200 OK
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "raw_text": "Machine learning is a subset of AI that focuses on...",
  "created_at": "2024-01-15T10:00:00Z",
  "interaction_count": 5,
  "last_interacted": "2024-01-15T11:30:00Z",
  "sentiment": 0.65,
  "word_count": 42,
  "metadata": {
    "topics": ["machine-learning", "ai"],
    "tags": ["important"]
  },
  "entities": [
    {
      "text": "Machine learning",
      "type": "CONCEPT",
      "start_pos": 0,
      "end_pos": 16
    }
  ],
  "keywords": [
    {
      "keyword": "machine learning",
      "score": 0.92
    },
    {
      "keyword": "artificial intelligence",
      "score": 0.85
    }
  ],
  "edges": [
    {
      "connected_memory_id": "660e8400-e29b-41d4-a716-446655440001",
      "edge_type": "entity",
      "weight": 1.0
    }
  ],
  "projection": {
    "x": 12.5,
    "y": -3.2,
    "z": 8.7
  }
}
```

**Errors**:
- 400: Invalid UUID format
- 404: Memory not found
- 500: Server error

---

## Memory Retrieval

### GET /api/memories/surface

Surface memories near user's current position.

**Performance Target**: <150ms response time

**Query Parameters**:
- `count` (integer, default: 5): Number of memories to return
- `depth` (float, optional): Max depth threshold (default: 0.3 from config)

**Response**: 200 OK
```json
{
  "memories": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "raw_text": "Full text content...",
      "preview": "First 20 words of the memory text...",
      "created_at": "2024-01-15T10:00:00Z",
      "depth": 0.15,
      "distance": 0.42,
      "sentiment": 0.65,
      "interaction_count": 5,
      "word_count": 42,
      "keywords": ["machine-learning", "ai", "neural-networks"]
    }
  ],
  "count": 1,
  "depth_threshold": 0.3,
  "user_position_initialized": true
}
```

**Algorithm**:
1. **Spatial Proximity**: k-NN query in FAISS (k=50 candidates)
2. **Depth Filtering**: Keep memories with depth < threshold
3. **Edge Boosting**: Prioritize memories connected to recently viewed
4. **Diversity Filtering**: Avoid too many similar memories
5. **Probabilistic Sampling**: Temperature-based selection for organic feel

**Errors**:
- 500: Server error

---

## Position Management

### POST /api/position

Update user position in embedding space.

**Request Body**:
```json
{
  "memory_id": "550e8400-e29b-41d4-a716-446655440000",
  "strategy": "centroid"
}
```

**Strategies**:
- `origin`: Reset to zero vector
- `centroid`: Move to center of all memories
- `last_memory`: Move to most recent memory
- Provide `memory_id`: Move to specific memory

**Response**: 200 OK
```json
{
  "status": "updated",
  "message": "Position updated to memory 550e8400-e29b-41d4-a716-446655440000",
  "position": [0.123, -0.456, 0.789, ...],
  "last_memory_id": "550e8400-e29b-41d4-a716-446655440000",
  "last_updated": "2024-01-15T10:30:00Z"
}
```

**Errors**:
- 404: Memory not found or has no embedding
- 500: Server error

---

## Visualization

### GET /api/visualization/projection

Get 3D projection coordinates for all memories.

**Query Parameters**:
- `include_depth` (boolean, default: true): Include depth scores for opacity rendering

**Response**: 200 OK
```json
{
  "memories": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "x": 12.5,
      "y": -3.2,
      "z": 8.7,
      "preview": "First 50 chars...",
      "created_at": "2024-01-15T10:00:00Z",
      "interaction_count": 5,
      "word_count": 42,
      "sentiment": 0.65,
      "depth": 0.25
    }
  ],
  "count": 150,
  "user_position": [0.123, -0.456, 0.789, ...]
}
```

**UMAP Projection**:
- 768-dimensional embeddings projected to 3D
- Preserves global structure and local relationships
- Regenerates when corpus grows >50%
- Incremental updates for new memories

**Errors**:
- 500: Server error

---

## Interactions

### POST /api/memories/{memory_id}/interact

Record a user interaction with a memory.

**Request Body**:
```json
{
  "interaction_type": "view"
}
```

**Interaction Types**:
- `view`: User viewed the memory
- `edit`: User edited the memory
- `share`: User shared the memory

**Response**: 200 OK
```json
{
  "status": "success",
  "message": "Interaction recorded: view",
  "memory_id": "550e8400-e29b-41d4-a716-446655440000",
  "interaction_count": 6
}
```

**Side Effects**:
- Increments `interaction_count`
- Updates `last_interacted` timestamp
- Updates user position to memory location
- May create interaction edges with recently viewed memories

**Errors**:
- 400: Invalid UUID format
- 404: Memory not found
- 500: Server error

---

### POST /api/memories/{memory_id}/comment

Add a comment to a memory.

**Request Body**:
```json
{
  "text": "This is my comment on the memory (1-5000 characters)"
}
```

**Response**: 201 Created
```json
{
  "id": "660e8400-e29b-41d4-a716-446655440001",
  "status": "created",
  "message": "Comment created and linked to memory 550e8400-e29b-41d4-a716-446655440000"
}
```

**Process**:
1. Comment is created as a new memory
2. Semantic edge links comment to original memory (weight 1.0)
3. Comment memory queued for NLP processing
4. Comment memory ID returned

**Errors**:
- 400: Invalid UUID or empty text
- 404: Parent memory not found
- 500: Server error

---

### POST /api/memories/{memory_id}/tag

Add a tag to a memory.

**Request Body**:
```json
{
  "tag": "important"
}
```

**Response**: 200 OK
```json
{
  "status": "success",
  "message": "Tag 'important' added, 3 connections created",
  "memory_id": "550e8400-e29b-41d4-a716-446655440000",
  "interaction_count": 5
}
```

**Process**:
1. Tag stored in memory metadata (lowercase)
2. Semantic edges created to all memories with same tag (weight 0.8)
3. Returns count of new connections

**Errors**:
- 400: Invalid UUID format
- 404: Memory not found
- 500: Server error

---

## Configuration

### GET /api/config

Get complete configuration.

**Response**: 200 OK
```json
{
  "app_settings": { ... },
  "retrieval_params": { ... },
  "depth_weights": { ... },
  "nlp_config": { ... },
  "visualization_config": { ... }
}
```

---

### GET /api/config/retrieval

Get retrieval algorithm parameters.

**Response**: 200 OK
```json
{
  "k_neighbors": 50,
  "depth_threshold": 0.3,
  "deep_dive_threshold": 0.7,
  "diversity_enabled": true,
  "diversity_threshold": 0.85,
  "min_diverse_memories": 2,
  "probabilistic_sampling": true,
  "temperature": 0.5,
  "edge_boost_weights": {
    "entity": 0.5,
    "temporal": 0.2,
    "interaction": 0.8,
    "semantic": 0.6
  }
}
```

---

### GET /api/config/depth

Get depth calculation weights.

**Response**: 200 OK
```json
{
  "weights": {
    "distance_from_position": 0.4,
    "inverse_local_density": 0.3,
    "time_since_interaction": 0.2,
    "inverse_pin_weight": 0.1
  },
  "distance_normalization": { ... },
  "local_density": { ... },
  "time_decay": { ... }
}
```

---

### POST /api/config/reset

Reset all parameters to default values.

**Response**: 200 OK
```json
{
  "status": "success",
  "message": "Parameters reset to default values"
}
```

---

### POST /api/config/reload

Reload configuration from files.

**Response**: 200 OK
```json
{
  "status": "success",
  "message": "Configuration reloaded"
}
```

---

## Data Export

### GET /api/export

Export all memory data for backup or portability.

**Response**: 200 OK
```json
{
  "exported_at": "2024-01-15T12:00:00Z",
  "memory_count": 150,
  "memories": [
    { ... full memory objects with enrichments ... }
  ],
  "faiss_index_stats": {
    "total_vectors": 150,
    "dimension": 768,
    "index_type": "IndexFlatL2"
  }
}
```

**Use Cases**:
- Backup before major changes
- Data portability between instances
- Analysis and debugging

---

## Error Responses

All endpoints return standard error format:

```json
{
  "error": "Error Type",
  "detail": "Detailed error message",
  "status_code": 400,
  "timestamp": "2024-01-15T10:30:00Z"
}
```

**Common Status Codes**:
- 200: Success
- 201: Created
- 400: Bad Request (invalid input)
- 404: Not Found
- 422: Validation Error
- 500: Internal Server Error
- 503: Service Unavailable (database down)

---

## Performance Targets

| Endpoint | Target | Typical |
|----------|--------|---------|
| POST /api/memories | <200ms | 50-150ms |
| GET /api/memories/{id} | <150ms | 30-100ms |
| GET /api/memories/surface | <150ms | 50-120ms |
| POST /api/position | <100ms | 20-80ms |
| GET /api/visualization/projection | <500ms | 100-300ms |

---

## Rate Limiting

Currently no rate limiting implemented. Recommended for production:
- 100 requests/minute per IP for memory creation
- 1000 requests/minute per IP for reads

---

## Authentication

Currently no authentication required (local-first MVP).

For production deployment, consider:
- JWT tokens for API access
- Session-based authentication
- OAuth2 for third-party integrations

---

## WebSocket Support (Future)

Real-time updates for:
- NLP processing completion
- New memory surfacing
- Position changes

Endpoint: `ws://localhost:8000/ws/memories`

---

## Pagination (Future)

For large datasets, pagination will be added:

```
GET /api/memories?page=1&size=50
```

---

## Generated OpenAPI Documentation

Interactive API documentation available at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- OpenAPI JSON: http://localhost:8000/openapi.json

---

## Client Libraries

Example clients:

**Python**:
```python
import requests

# Create memory
response = requests.post(
    "http://localhost:8000/api/memories",
    json={"text": "My memory text"}
)
memory_id = response.json()["id"]

# Surface memories
response = requests.get(
    "http://localhost:8000/api/memories/surface",
    params={"count": 5}
)
memories = response.json()["memories"]
```

**JavaScript**:
```javascript
// Create memory
const response = await fetch('http://localhost:8000/api/memories', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({text: 'My memory text'})
});
const {id} = await response.json();

// Surface memories
const surfaceResponse = await fetch(
  'http://localhost:8000/api/memories/surface?count=5'
);
const {memories} = await surfaceResponse.json();
```

---

## Testing

Run integration tests:

```bash
cd backend
pytest api/test_api.py -v
```

Test coverage:
- Memory CRUD operations
- Position management
- Retrieval algorithm
- Interaction tracking
- Error handling
- Performance benchmarks

---

## Development

Start development server:

```bash
cd backend
uvicorn api.main:app --reload --port 8000
```

Enable debug logging:

```bash
export LOG_LEVEL=DEBUG
uvicorn api.main:app --reload
```

---

## Production Deployment

Recommended setup:
- Gunicorn with 4-8 workers
- Nginx reverse proxy
- Redis for Celery broker
- PostgreSQL connection pooling
- FAISS index caching
- Structured logging (JSON)

Example:

```bash
gunicorn backend.api.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile - \
  --error-logfile -
```

---

## Monitoring

Key metrics to monitor:
- Request latency (p50, p95, p99)
- Error rate
- Memory creation throughput
- FAISS query time
- Database connection pool usage
- Celery queue length
- NLP processing time

---

## Support

For issues or questions:
- Check OpenAPI docs: http://localhost:8000/docs
- Review logs: `backend/logs/`
- Run health check: `GET /health`

---

*Last Updated: 2024-01-15*
*API Version: 0.1.0*
