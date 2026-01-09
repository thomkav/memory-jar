# Visualization Integration Guide

Quick reference for API Agent and other developers integrating with the 3D visualization.

## Required Backend Endpoint

### GET /api/visualization/projection

**Purpose**: Provide 3D projection data and user position for visualization

**URL**: `/api/visualization/projection`

**Method**: `GET`

**Query Parameters**: None

**Response Schema**:
```json
{
    "memories": [
        {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "x": 1.234,
            "y": -0.567,
            "z": 2.345,
            "depth": 0.45,
            "created_at": "2024-01-15T10:30:00Z",
            "interaction_count": 3,
            "word_count": 42,
            "sentiment": 0.7,
            "preview": "This is a sample memory text..."
        }
    ],
    "user_position": [0.5, 0.2, -0.3]
}
```

**Field Descriptions**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `memories` | Array | Yes | List of memory objects with projection data |
| `memories[].id` | String (UUID) | Yes | Unique memory identifier |
| `memories[].x` | Float | Yes | X coordinate from UMAP projection |
| `memories[].y` | Float | Yes | Y coordinate from UMAP projection |
| `memories[].z` | Float | Yes | Z coordinate from UMAP projection |
| `memories[].depth` | Float | Yes | Depth score (0=surface, 1=deep) |
| `memories[].created_at` | String (ISO-8601) | Yes | Creation timestamp |
| `memories[].interaction_count` | Integer | Yes | Number of user interactions |
| `memories[].word_count` | Integer | No | Word count of memory text |
| `memories[].sentiment` | Float | No | Sentiment score (-1 to 1) |
| `memories[].preview` | String | Yes | Preview text (first 50 chars) |
| `user_position` | Array[3] | Yes | User's current position [x, y, z] |

## Backend Implementation Example

```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List, Dict
from visualization.projection import get_projector, ProjectionVisualizationData
from retrieval.position import get_user_position_manager

router = APIRouter()

@router.get("/visualization/projection")
async def get_projection_data(
    db: Session = Depends(get_db)
):
    """
    Get 3D projection data for visualization.

    Returns all memories with their UMAP projection coordinates,
    depth scores, and metadata needed for rendering.
    """
    try:
        # Get user position manager
        position_mgr = get_user_position_manager()
        user_pos = position_mgr.get_position(db)

        # Get visualization data with depth scores
        viz_data = ProjectionVisualizationData.get_visualization_data(
            db,
            include_depth=True,
            user_position=user_pos
        )

        return {
            "memories": viz_data,
            "user_position": user_pos.tolist()
        }

    except Exception as e:
        logger.error(f"Failed to get projection data: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to generate visualization data"
        )
```

## Expected Data Sources

The endpoint combines data from:

1. **UMAP Projector** (`backend/visualization/projection.py`):
   - `get_projector().get_all_projections(db)` - Gets (x, y, z) coordinates
   - Already implemented by Core Logic Agent (Agent 5)

2. **Depth Calculator** (`backend/retrieval/depth.py`):
   - `get_depth_calculator().compute_depth(db, memory_id, user_position)` - Gets depth scores
   - Already implemented by Core Logic Agent (Agent 5)

3. **Position Manager** (`backend/retrieval/position.py`):
   - `get_user_position_manager().get_position(db)` - Gets current user position
   - Already implemented by Core Logic Agent (Agent 5)

4. **Memory Model** (`backend/db/models.py`):
   - `Memory` model with fields: `id`, `created_at`, `interaction_count`, `word_count`, `sentiment`, `raw_text`
   - Already implemented by Database Agent (Agent 2)

## Frontend Integration

### Automatic Integration

The visualization is already integrated with the main app:

1. **Toggle Button**: Floating button in bottom-right corner
2. **Global Controller**: Available as `window.vizController`
3. **Auto-refresh**: Calls backend when toggled on

### Manual Refresh

To refresh visualization after adding memories:

```javascript
// After creating a memory
await api.createMemory(text);

// Refresh visualization if visible
if (window.refreshVisualization) {
    await window.refreshVisualization();
}
```

### Testing Without Backend

Use `frontend/test-visualization.html` to test visualization with mock data before backend is ready.

## Error Handling

### Backend Errors

If endpoint returns error:
- Visualization will log error to console
- Will not display any particles
- User can close visualization and continue using main app

### Missing Data

The visualization gracefully handles:
- Empty memory list (shows user marker only)
- Missing optional fields (sentiment, word_count)
- Null depth scores (uses default opacity)

### Performance Issues

If FPS drops below 30:
- Warning logged to console
- Stats display shows red FPS counter
- User can close visualization to restore performance

## Coordination Checklist for API Agent

- [ ] Implement `/api/visualization/projection` endpoint
- [ ] Import required modules (projector, depth calculator, position manager)
- [ ] Query all memories with projection data
- [ ] Calculate depth scores for each memory
- [ ] Get current user position
- [ ] Format response according to schema
- [ ] Add error handling for missing projections
- [ ] Test with varying memory counts (10, 100, 1000)
- [ ] Verify JSON response structure
- [ ] Test integration with frontend visualization

## Testing Steps

1. **Backend Testing**:
   ```bash
   curl http://localhost:8000/api/visualization/projection
   ```

2. **Frontend Testing**:
   - Open Memory Jar UI
   - Click 3D toggle button
   - Verify particles appear
   - Test camera controls
   - Click particles to view memories

3. **Integration Testing**:
   - Add 10 memories
   - Click 3D button
   - Verify 10 particles appear
   - Add 10 more memories
   - Click refresh or re-open visualization
   - Verify 20 particles appear

## Common Issues

### Issue: "No projection data available"
**Cause**: UMAP projection hasn't been generated yet
**Solution**: Ensure at least 10 memories exist and `generate_projection()` has been called

### Issue: Empty visualization
**Cause**: Backend endpoint not implemented or returning empty data
**Solution**: Check backend logs, verify endpoint returns data

### Issue: Particles at origin (0,0,0)
**Cause**: Projection coordinates are null or zero
**Solution**: Regenerate UMAP projection, check projection table in database

### Issue: Low FPS
**Cause**: Too many particles or slow GPU
**Solution**: Test with fewer memories, check performance benchmarks

## Contact

For questions about visualization implementation:
- See `/frontend/VISUALIZATION.md` for detailed documentation
- Check `/frontend/IMPLEMENTATION_SUMMARY.md` for implementation details
- Review `/frontend/js/visualization.js` source code

---

**Status**: Visualization fully implemented and ready for API integration
**Blocking**: Requires API Agent to implement `/api/visualization/projection` endpoint
**Next Step**: API Agent (Agent 6) should implement the endpoint using existing backend systems
