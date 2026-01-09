# Memory Jar Retrieval System

## Overview

The retrieval system implements the core logic for navigating the memory jar and surfacing memories based on spatial proximity, depth, edges, and diversity. It consists of three main modules:

1. **Position Tracking** (`position.py`) - User position in 768-dimensional embedding space
2. **Depth Calculation** (`depth.py`) - Computing how "deep" memories are in the jar
3. **Retrieval Algorithm** (`algorithm.py`) - Surfacing memories using hybrid signals

## Position Tracking

### UserPosition Class

Manages the user's current position in the embedding space.

```python
from retrieval import get_user_position

# Get position for a session
position = get_user_position("session_id")

# Initialize at origin
position.initialize(db, strategy="origin")

# Initialize at centroid of all memories
position.initialize(db, strategy="centroid")

# Initialize at last memory
position.initialize(db, strategy="last_memory")

# Update to a memory's location
position.update_to_memory(db, memory_id="uuid-string")

# Return to center
position.return_to_center(db)

# Compute distance to an embedding
distance = position.compute_distance(embedding)
```

### Initialization Strategies

- **origin**: Start at zero vector (neutral position)
- **centroid**: Start at mean of all memory embeddings
- **last_memory**: Start at most recently created memory
- **custom**: Use a provided embedding vector

### Smooth Interpolation

Position updates support smooth interpolation for visualization:

```python
position.update(new_position, smooth=True)
path = position.get_interpolation_path()  # Returns array of intermediate positions
```

## Depth Calculation

### DepthCalculator Class

Computes depth scores based on multiple factors:

```python
from retrieval import get_depth_calculator

calculator = get_depth_calculator()

# Compute depth for a single memory
depth = calculator.compute_depth(
    db=db_session,
    memory_id=memory_uuid,
    user_position=position.position
)

# Batch computation
depths = calculator.compute_depths_batch(
    db=db_session,
    memory_ids=[uuid1, uuid2, uuid3],
    user_position=position.position
)
```

### Depth Formula

```
depth_score = (
    0.4 * distance_from_current_position +
    0.3 * (1 / local_density) +
    0.2 * time_since_interaction +
    0.1 * (1 - pin_weight)
)
```

Weights are configurable via `config/depth_weights.yaml`.

### Depth Components

1. **Distance** (40% weight): L2 distance from user position
2. **Inverse Local Density** (30% weight): Sparse regions are "deeper"
3. **Time Since Interaction** (20% weight): Unvisited memories drift deeper
4. **Inverse Pin Weight** (10% weight): Pinned memories stay surfaced

### DepthFilter Class

Filter memories by depth threshold:

```python
from retrieval import DepthFilter

filter = DepthFilter()

# Get surface memories (depth < 0.3)
surface = filter.filter_surface(db, memory_ids, user_position)

# Get deep memories (depth > 0.7)
deep = filter.filter_deep(db, memory_ids, user_position)

# Custom threshold
filtered = filter.filter_by_depth(
    db, memory_ids, user_position,
    min_depth=0.2,
    max_depth=0.6
)
```

## Retrieval Algorithm

### MemoryRetrieval Class

Combines spatial proximity, depth, edges, diversity, and probabilistic selection:

```python
from retrieval import get_retrieval, UserPosition

retrieval = get_retrieval()
position = get_user_position()
position.initialize(db, strategy="centroid")

# Surface memories near user's position
results = retrieval.surface_memories(
    db=db_session,
    user_position=position,
    count=5
)

# Each result contains:
# - memory_id: UUID
# - distance: Spatial distance
# - depth: Depth score
# - edge_boost: Boost from edges
# - final_score: Combined score
```

### Retrieval Process

1. **Spatial Query**: Query k-NN from FAISS (default k=50)
2. **Depth Filtering**: Filter by depth threshold (default ≤ 0.3)
3. **Edge Boosting**: Boost memories connected to recently viewed
4. **Diversity**: Avoid too many similar memories
5. **Probabilistic Selection**: Sample with temperature for organic feel

### Retrieval Methods

#### Surface Memories

Standard retrieval for "what's nearby":

```python
results = retrieval.surface_memories(
    db=db_session,
    user_position=position,
    count=5,
    depth_threshold=0.3,
    recent_memory_ids=[recently_viewed_id]
)
```

#### Dive Deep

Retrieve rarely-seen memories:

```python
deep_results = retrieval.dive_deep(
    db=db_session,
    user_position=position,
    count=5
)
# Returns memories with depth > 0.7
```

#### Topic-Based Retrieval

Filter by topic metadata:

```python
topic_results = retrieval.retrieve_by_topic(
    db=db_session,
    user_position=position,
    topic="machine_learning",
    count=5
)
```

### Edge-Based Boosting

Memories connected to recently viewed memories get a boost:

```python
# Boost weights (configurable in retrieval_parameters.yaml)
edge_boost_weights = {
    'entity': 0.4,      # Shared entities
    'temporal': 0.2,    # Created near same time
    'interaction': 0.5,  # User interacted with both
    'semantic': 0.3      # Semantically similar
}

# Track recently viewed for boosting
retrieval.surface_memories(
    db, position, count=5,
    recent_memory_ids=[mem1, mem2, mem3]
)
```

### Diversity Filtering

Prevents too many similar memories:

```python
# Configuration (in retrieval_parameters.yaml)
diversity_enabled: true
diversity_threshold: 0.8  # Cosine similarity threshold
min_diverse_memories: 2   # Minimum from different clusters
```

### Probabilistic Selection

Uses temperature-based softmax sampling:

```python
# Configuration
probabilistic_sampling: true
temperature: 0.7  # 0 = deterministic, 1 = uniform random
```

Lower temperature = more emphasis on high-scoring memories
Higher temperature = more randomness, more surprises

## Configuration

### Depth Weights

Edit `config/depth_weights.yaml`:

```yaml
weights:
  distance_from_position: 0.4
  inverse_local_density: 0.3
  time_since_interaction: 0.2
  inverse_pin_weight: 0.1

local_density:
  k_neighbors: 10

time_decay:
  half_life_days: 30
```

### Retrieval Parameters

Edit `config/retrieval_parameters.yaml`:

```yaml
k_neighbors: 50
surface_count: 5
depth_threshold: 0.3
deep_dive_threshold: 0.7

edge_boost_weights:
  entity: 0.4
  interaction: 0.5

diversity_enabled: true
diversity_threshold: 0.8

probabilistic_sampling: true
temperature: 0.7
```

## Testing

Run tests:

```bash
# All retrieval tests
pytest backend/tests/retrieval/

# Specific test files
pytest backend/tests/retrieval/test_position.py
pytest backend/tests/retrieval/test_depth.py
pytest backend/tests/retrieval/test_algorithm.py
```

### Test Coverage

- **Position Tracking**: Initialization strategies, updates, distance computation, centroid calculation
- **Depth Calculation**: All components, normalization, batch processing, filtering
- **Retrieval**: Surface/deep/topic retrieval, edge boosting, diversity, probabilistic selection

## Usage Example

Complete workflow:

```python
from sqlalchemy.orm import Session
from retrieval import get_user_position, get_retrieval

# Setup
db: Session = ...
position = get_user_position("user_session_123")
retrieval = get_retrieval()

# Initialize position at centroid
position.initialize(db, strategy="centroid")

# Surface some memories
results = retrieval.surface_memories(db, position, count=5)

for result in results:
    print(f"Memory: {result.memory_id}")
    print(f"  Distance: {result.distance:.3f}")
    print(f"  Depth: {result.depth:.3f}")
    print(f"  Edge Boost: {result.edge_boost:.3f}")
    print(f"  Final Score: {result.final_score:.3f}")

# User views a memory - update position
memory_id_to_view = results[0].memory_id
position.update_to_memory(db, memory_id_to_view)

# Mark as recently viewed for edge boosting
retrieval._update_recently_viewed([memory_id_to_view])

# Surface again - connected memories will be boosted
new_results = retrieval.surface_memories(db, position, count=5)

# Dive deep to find forgotten memories
deep_results = retrieval.dive_deep(db, position, count=3)

# Return to center
position.return_to_center(db)
```

## Architecture Notes

### Dependencies

- **Database**: Uses SQLAlchemy ORM for Memory queries
- **FAISS**: Uses `graph.faiss_index` for k-NN search and embedding retrieval
- **Configuration**: Uses `config.config_loader` for parameters

### Session Management

Position tracking is session-based:

```python
# Multiple users/sessions
user1_position = get_user_position("user1")
user2_position = get_user_position("user2")

# Clear a session
clear_position("user1")
```

### Performance

- Depth calculation: O(k) for k-NN density queries
- Retrieval: O(k log k) for sorting and filtering
- Batch operations preferred for multiple memories

## Future Enhancements

Potential improvements (not yet implemented):

1. **Caching**: Cache depth scores for frequently accessed memories
2. **Adaptive Weights**: Learn depth/retrieval weights from user behavior
3. **Temporal Currents**: Automatic "drift" toward dense regions
4. **Multi-Modal Retrieval**: Combine text, image, audio embeddings
