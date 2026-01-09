# Memory Jar Visualization System

## Overview

The visualization system projects 768-dimensional embeddings into 3D space using UMAP (Uniform Manifold Approximation and Projection). This enables users to "see" their memory jar and navigate through it visually.

## UMAPProjector Class

### Features

- **Initial Projection**: Generate 3D coordinates for all memories
- **Incremental Updates**: Add new memories without full recomputation
- **Automatic Regeneration**: Trigger full recomputation when corpus grows significantly
- **Database Persistence**: Store projection coordinates in the database

### Basic Usage

```python
from visualization import get_projector

projector = get_projector()

# Generate initial projection
success = projector.generate_projection(db_session)

# Add new memories incrementally
new_memory_ids = [uuid1, uuid2, uuid3]
projector.update_incremental(db_session, new_memory_ids)

# Get projection for a specific memory
coords = projector.get_projection(db_session, memory_id)
# Returns: (x, y, z) tuple

# Get all projections
all_coords = projector.get_all_projections(db_session)
# Returns: {memory_id: (x, y, z), ...}
```

## UMAP Configuration

Configure UMAP parameters in `config/visualization_config.yaml`:

```yaml
umap:
  n_components: 3           # 2D or 3D projection
  n_neighbors: 15           # Local neighborhood size
  min_dist: 0.1            # Minimum distance between points
  metric: "cosine"         # Distance metric
  random_state: 42         # Reproducibility

  # Update strategy
  min_memories_for_projection: 10
  recompute_threshold: 0.5  # Recompute at 50% growth
  incremental_enabled: true

  # Performance
  n_epochs: 200
  init: "spectral"
```

## Projection Generation

### Initial Projection

Generates UMAP projection for all memories:

```python
projector = get_projector()

# Check if enough memories exist
if faiss_index.index.ntotal >= 10:
    success = projector.generate_projection(db_session)

    if success:
        print("Projection created successfully")
```

**Process:**
1. Collect all embeddings from FAISS index
2. Create and fit UMAP model
3. Transform embeddings to 3D coordinates
4. Store coordinates in database

**Requirements:**
- Minimum 10 memories (configurable)
- Embeddings must exist in FAISS index

### Incremental Updates

Add new memories to existing projection:

```python
# After adding new memories with embeddings
new_ids = [memory1.id, memory2.id]
success = projector.update_incremental(db_session, new_ids)
```

**Process:**
1. Collect embeddings for new memories
2. Use existing UMAP model's `transform()` method
3. Project new points into existing space
4. Store coordinates in database

**Advantages:**
- Fast (no retraining)
- Maintains relative positions of existing memories
- Suitable for adding small batches of memories

**Limitations:**
- UMAP's transform is approximate
- Large corpus changes may degrade quality
- Triggers full regeneration at growth threshold

### Automatic Regeneration

Full recomputation triggers when corpus grows beyond threshold:

```python
# Configured in visualization_config.yaml
recompute_threshold: 0.5  # 50% growth

# Automatic check during generation
if projector._should_recompute(db_session):
    projector.generate_projection(db_session, force_recompute=True)
```

**Triggers:**
- No existing projections
- Corpus grew > 50% since last projection
- Manual force with `force_recompute=True`

## Database Storage

Projections are stored in the `projections` table:

```python
class Projection(Base):
    memory_id: UUID (primary key, foreign key to memories)
    x: float
    y: float
    z: float
    updated_at: datetime
```

**Access Pattern:**

```python
# Query projection for a memory
projection = db.query(Projection).filter(
    Projection.memory_id == memory_id
).first()

coords = (projection.x, projection.y, projection.z)

# Query all projections
projections = db.query(Projection).all()
```

## Visualization Data Preparation

### ProjectionVisualizationData Class

Helper for preparing complete visualization data:

```python
from visualization import ProjectionVisualizationData

# Get data for all projected memories
data = ProjectionVisualizationData.get_visualization_data(
    db_session,
    include_depth=True,
    user_position=position.position
)

# Returns list of:
# [
#   {
#     'id': 'uuid-string',
#     'x': 1.23,
#     'y': -0.45,
#     'z': 2.67,
#     'created_at': '2024-01-01T12:00:00',
#     'interaction_count': 5,
#     'word_count': 42,
#     'sentiment': 0.7,
#     'preview': 'First 50 characters of text...',
#     'depth': 0.25  # If include_depth=True
#   },
#   ...
# ]
```

**Use Case:**
Send this data to frontend for rendering in Three.js or similar 3D library.

## UMAP Installation

UMAP is an optional dependency:

```bash
pip install umap-learn
```

If not installed, projection features will be disabled but won't break the system.

```python
from visualization import UMAP_AVAILABLE

if UMAP_AVAILABLE:
    # Use projection features
    projector.generate_projection(db)
else:
    print("UMAP not available, skipping visualization")
```

## Statistics and Monitoring

Get projection system statistics:

```python
stats = projector.get_stats(db_session)

print(stats)
# {
#   'projection_exists': True,
#   'projection_created_at': '2024-01-01T12:00:00',
#   'projected_memory_count': 150,
#   'stored_projections': 150,
#   'umap_available': True,
#   'incremental_enabled': True,
#   'recompute_threshold': 0.5
# }
```

## Complete Workflow

### Initial Setup

```python
from visualization import get_projector
from graph.faiss_index import get_faiss_index

projector = get_projector()
faiss_index = get_faiss_index()

# Wait until enough memories exist
if faiss_index.index.ntotal >= 10:
    success = projector.generate_projection(db)

    if success:
        # Get visualization data
        viz_data = ProjectionVisualizationData.get_visualization_data(db)

        # Send to frontend
        return {"projection": viz_data}
```

### Adding New Memories

```python
# After ingesting a new memory with embedding
memory_id = new_memory.id

# Add to FAISS
faiss_index.add_embedding(memory_id, embedding)

# Update projection
projector.update_incremental(db, [memory_id])

# Get updated viz data
viz_data = ProjectionVisualizationData.get_visualization_data(db)
```

### Periodic Maintenance

```python
# Check if regeneration needed
if projector._should_recompute(db):
    print("Corpus grew significantly, regenerating projection...")
    projector.generate_projection(db, force_recompute=True)
```

## Performance Considerations

### Initial Projection

- **Time Complexity**: O(n²) for n memories (UMAP's approximate nearest neighbors)
- **Space Complexity**: O(n) for storing model and projections
- **Typical Duration**:
  - 100 memories: ~2-5 seconds
  - 1000 memories: ~10-30 seconds
  - 10000 memories: ~1-3 minutes

### Incremental Updates

- **Time Complexity**: O(m * log n) for m new memories in corpus of n
- **Typical Duration**: <1 second for batches <100 memories

### Database Storage

- **Size**: 32 bytes per projection (3 floats + metadata)
- **1000 memories**: ~32 KB
- **10000 memories**: ~320 KB

## Integration with Rendering

### Frontend Visualization (Three.js example)

```javascript
// Fetch projection data
const response = await fetch('/api/visualization/projection');
const data = await response.json();

// Create Three.js particles
data.forEach(memory => {
  const geometry = new THREE.SphereGeometry(0.1);

  // Color by depth
  const color = new THREE.Color().lerpColors(
    surfaceColor,
    deepColor,
    memory.depth
  );

  const material = new THREE.MeshBasicMaterial({
    color: color,
    opacity: 1.0 - memory.depth,
    transparent: true
  });

  const particle = new THREE.Mesh(geometry, material);
  particle.position.set(memory.x, memory.y, memory.z);

  scene.add(particle);
});
```

### Depth-Based Rendering

Combine projection with depth scores:

```python
from retrieval import get_depth_calculator

# Get visualization data with depth
viz_data = ProjectionVisualizationData.get_visualization_data(
    db,
    include_depth=True,
    user_position=position.position
)

# Memories will have depth scores for rendering:
# - Opacity: 1.0 - depth (surface = opaque, deep = transparent)
# - Size: scale by interaction_count
# - Color: gradient from surface to deep
```

## Testing

Run visualization tests:

```bash
pytest backend/tests/visualization/
```

## Troubleshooting

### UMAP Import Error

```
ImportError: No module named 'umap'
```

**Solution:** Install UMAP:
```bash
pip install umap-learn
```

### Projection Quality Issues

If projections look distorted or clustered:

1. **Adjust UMAP parameters:**
   - Increase `n_neighbors` for more global structure
   - Decrease `n_neighbors` for more local structure
   - Adjust `min_dist` for tighter/looser clusters

2. **Regenerate from scratch:**
   ```python
   projector.generate_projection(db, force_recompute=True)
   ```

### Performance Issues

If projection is too slow:

1. **Enable low memory mode:**
   ```yaml
   umap:
     low_memory: true
   ```

2. **Reduce epochs:**
   ```yaml
   umap:
     n_epochs: 100  # Default: 200
   ```

3. **Use incremental updates** instead of full regeneration

## Future Enhancements

Potential improvements:

1. **2D/3D Toggle**: Support both 2D and 3D projections
2. **Alternative Methods**: t-SNE, PaCMAP for comparison
3. **Animated Transitions**: Smooth animations when positions change
4. **Cluster Highlighting**: Automatic cluster detection and coloring
5. **Temporal Animation**: Show memory jar evolution over time
