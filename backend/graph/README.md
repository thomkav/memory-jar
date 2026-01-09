# Graph Module

The graph module provides FAISS vector indexing and edge management for the Memory Jar project.

## Components

### 1. FAISS Vector Index (`faiss_index.py`)

Efficient k-nearest-neighbor search in 768-dimensional embedding space.

**Quick Start:**
```python
from graph.faiss_index import get_faiss_index
import numpy as np
import uuid

# Get index
index = get_faiss_index()

# Add embedding
memory_id = uuid.uuid4()
embedding = np.random.randn(768).astype(np.float32)
index.add_embedding(memory_id, embedding)

# Find similar memories
query = np.random.randn(768).astype(np.float32)
results = index.k_nearest_neighbors(query, k=10)

for mem_id, distance in results:
    print(f"{mem_id}: {distance:.3f}")
```

**Key Methods:**
- `add_embedding(memory_id, embedding)`: Add vector to index
- `k_nearest_neighbors(query, k, exclude_ids)`: Find k nearest neighbors
- `get_embedding_by_id(memory_id)`: Retrieve stored embedding
- `rebuild_from_embeddings(embeddings)`: Rebuild entire index
- `detect_corruption()`: Check for index corruption
- `save_to_disk()`: Persist index

### 2. Edge Manager (`edge_manager.py`)

Create and manage explicit relationships between memories.

**Quick Start:**
```python
from graph.edge_manager import EdgeManager
from sqlalchemy.orm import Session

# Create manager
manager = EdgeManager(db_session)

# Create all edges for new memory
edge_counts = manager.create_all_edges_for_memory(memory_id)
print(f"Created {edge_counts['total']} edges")

# Record user interaction
manager.create_interaction_edge(memory1_id, memory2_id)

# Query edges
edges = manager.get_edges_for_memory(memory_id)
for conn_id, edge_type, weight in edges:
    print(f"{edge_type}: {conn_id} (weight={weight})")
```

**Edge Types:**

1. **Entity Edges** (`"entity"`): Memories sharing named entities
   - Weight: 1.0 (fixed)
   - Auto-created on memory ingestion

2. **Temporal Edges** (`"temporal"`): Memories created within 24 hours
   - Weight: Decays with time (exp decay)
   - Auto-created on memory ingestion

3. **Interaction Edges** (`"interaction"`): User viewed both memories
   - Weight: 1.0 base, +0.5 per interaction
   - Created when user views memories

4. **Semantic Edges** (`"semantic"`): Manual semantic links
   - Weight: Custom (user-specified)
   - Created manually or algorithmically

**Key Methods:**
- `create_entity_edges(memory_id)`: Create entity co-occurrence edges
- `create_temporal_edges(memory_id)`: Create temporal proximity edges
- `create_interaction_edge(mem1, mem2)`: Create/strengthen interaction edge
- `create_semantic_edge(mem1, mem2, weight)`: Create custom edge
- `get_edges_for_memory(memory_id, edge_type)`: Query edges
- `get_edges_by_type(memory_id, edge_type)`: Filter by type
- `update_edge_weight(mem1, mem2, type, weight)`: Update weight
- `delete_edge(mem1, mem2, type)`: Remove edge
- `create_all_edges_for_memory(memory_id)`: Batch create edges

## Integration Examples

### With NLP Pipeline

After generating embeddings:

```python
from ingestion.nlp.embeddings import get_embedding_generator
from graph.faiss_index import get_faiss_index

# Generate embedding
generator = get_embedding_generator()
embedding = generator.generate_embedding(text)

# Add to FAISS index
index = get_faiss_index()
index.add_embedding(memory_id, embedding)
```

### With Database Models

After creating memory with entities:

```python
from db.models import Memory, Entity
from graph.edge_manager import EdgeManager

# Create memory (from API endpoint)
memory = Memory(raw_text=text, ...)
db.add(memory)

# Add entities (from NLP)
for entity_data in entities:
    entity = Entity(memory_id=memory.id, ...)
    db.add(entity)

db.commit()

# Create edges
manager = EdgeManager(db)
manager.create_all_edges_for_memory(memory.id)
```

### With Retrieval System

For proximity-based retrieval:

```python
from graph.faiss_index import get_faiss_index
from graph.edge_manager import EdgeManager

# Get user's current position embedding
user_position = get_user_position(session_id)

# Find nearby memories
index = get_faiss_index()
candidates = index.k_nearest_neighbors(user_position, k=50)

# Boost scores using edges
manager = EdgeManager(db)
boosted_scores = {}

for memory_id, distance in candidates:
    score = 1.0 / (1.0 + distance)

    # Check for edges to recently viewed memories
    edges = manager.get_edges_for_memory(memory_id, edge_type="interaction")
    edge_boost = sum(weight for _, weight in edges) * 0.2

    boosted_scores[memory_id] = score + edge_boost

# Return top memories
top_memories = sorted(boosted_scores.items(), key=lambda x: x[1], reverse=True)[:10]
```

## Data Storage

### FAISS Index
```
data/faiss/
├── index.faiss          # Binary FAISS index (768-dim vectors)
└── id_mapping.pkl       # UUID ↔ FAISS index mapping
```

### Database Edges
Stored in `edges` table (see `db/models.py`):
```sql
CREATE TABLE edges (
    id SERIAL PRIMARY KEY,
    from_memory_id UUID REFERENCES memories(id),
    to_memory_id UUID REFERENCES memories(id),
    edge_type VARCHAR(50),
    weight FLOAT,
    created_at TIMESTAMP
);
```

## Configuration

### FAISS Index
```python
# In faiss_index.py
EMBEDDING_DIM = 768              # Sentence-transformers dimension
DEFAULT_INDEX_DIR = "data/faiss"
```

### Edge Weights
```python
# In edge_manager.py
ENTITY_WEIGHT = 1.0              # Fixed weight for entity edges
INTERACTION_BASE_WEIGHT = 1.0    # Base interaction weight
INTERACTION_INCREMENT = 0.5       # Per-interaction increase
TEMPORAL_WINDOW_HOURS = 24       # Temporal edge window
```

### Temporal Decay Function
```python
weight = exp(-time_diff_hours / 8)
```

Results in:
- 0 hours: weight = 1.0
- 8 hours: weight = 0.368
- 16 hours: weight = 0.135
- 24 hours: weight = 0.05

## Testing

Run all graph tests:
```bash
pytest tests/graph/ -v
```

Run specific test file:
```bash
pytest tests/graph/test_faiss_index.py -v
pytest tests/graph/test_edge_manager.py -v
```

With coverage:
```bash
pytest tests/graph/ --cov=graph --cov-report=html
```

## Performance

### FAISS Index
- **Add vector**: ~1ms
- **k-NN query (k=50, 10k vectors)**: <10ms
- **Index rebuild (1k vectors)**: ~100ms
- **Persistence**: ~50ms

### Edge Creation
- **Entity edges**: O(E × M) where E = entities, M = memories with entity
- **Temporal edges**: O(M) where M = memories in 24h window
- **Interaction edge**: O(1) update
- **Batch creation**: ~100ms for typical memory

### Scalability
Current design optimized for:
- Single user, local deployment
- Up to 100,000 memories
- ~1M edges

For larger scale:
- Use FAISS IVF indexes for faster search
- Implement edge pruning
- Partition by user

## Error Handling

Both modules include comprehensive error handling:

```python
# FAISS Index
try:
    index.add_embedding(memory_id, embedding)
except Exception as e:
    logger.error(f"Failed to add embedding: {e}")
    # Index remains consistent, error is logged

# Edge Manager
try:
    manager.create_entity_edges(memory_id)
except Exception as e:
    logger.error(f"Failed to create edges: {e}")
    db.rollback()  # Automatic rollback on error
```

## Debugging

Enable debug logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

Get index statistics:
```python
stats = index.get_stats()
print(stats)
# {'total_vectors': 100, 'dimension': 768, ...}
```

Get edge statistics:
```python
stats = manager.get_edge_stats(memory_id)
print(stats)
# {'entity': 5, 'temporal': 3, 'interaction': 2, 'total': 10}
```

Check index health:
```python
is_corrupted, error = index.detect_corruption()
if is_corrupted:
    print(f"Index corruption detected: {error}")
    # Trigger rebuild
```

## Troubleshooting

### "Dimension mismatch" error
- Ensure embeddings are exactly 768 dimensions
- Check sentence-transformers model output

### "Index file corrupted"
- Run `index.detect_corruption()` to verify
- Use `index.rebuild_from_embeddings()` to rebuild

### "Edge already exists" warning
- Normal behavior, edges aren't duplicated
- Use `update_edge_weight()` to modify existing edge

### Slow k-NN queries
- Check index size (>100k vectors?)
- Consider upgrading to IVF index
- Reduce k parameter

## Further Reading

- [FAISS Documentation](https://github.com/facebookresearch/faiss)
- [Sentence Transformers](https://www.sbert.net/)
- [Memory Jar Specification](../../openspec/changes/add-memory-jar-core/specs/memory-jar-core/spec.md)
- [Implementation Details](../GRAPH_AGENT_IMPLEMENTATION.md)
