## Configuration Parameters

Memory Jar exposes many tunable parameters for experimentation and optimization. This document describes all configuration options and their effects.

## Configuration Files

Configuration is split across several files in the `config/` directory:

```
config/
├── retrieval_params.yaml     # Retrieval algorithm settings
├── depth_weights.yaml         # Depth calculation weights
├── nlp_config.yaml           # NLP processing settings
└── visualization_config.yaml  # Visualization parameters
```

## Retrieval Parameters

File: `config/retrieval_params.yaml`

Controls how memories are surfaced and ranked.

```yaml
# Initial candidate pool size
initial_k: 50
  # How many neighbors to fetch from FAISS before filtering
  # Higher = more diverse options but slower
  # Lower = faster but might miss relevant memories
  # Range: 10-200, Default: 50

# Maximum depth for surface memories
depth_threshold: 0.3
  # Memories with depth > this won't surface normally
  # Lower = only very recent/relevant memories
  # Higher = more memories eligible to surface
  # Range: 0.0-1.0, Default: 0.3

# Edge weight boost multiplier
edge_boost_multiplier: 1.5
  # How much to boost ranking when memories share edges
  # Higher = prioritize connected memories more
  # Range: 1.0-3.0, Default: 1.5

# Diversity threshold
diversity_threshold: 0.85
  # Similarity threshold for diversity filtering
  # Higher = allows more similar memories
  # Lower = enforces more diversity
  # Range: 0.5-0.95, Default: 0.85

# Minimum different clusters in results
min_clusters: 2
  # Ensures at least N memories from different clusters
  # Higher = more topic diversity
  # Range: 1-5, Default: 2

# Probabilistic sampling temperature
temperature: 0.8
  # Controls randomness in final selection
  # 0 = deterministic (always top-N)
  # 1+ = more random, organic feel
  # Range: 0.0-2.0, Default: 0.8
```

### Tuning for Different Use Cases

**For focused work (minimize distractions):**
```yaml
depth_threshold: 0.2
diversity_threshold: 0.7
temperature: 0.3
```

**For creative exploration (maximize serendipity):**
```yaml
depth_threshold: 0.5
diversity_threshold: 0.9
temperature: 1.2
```

**For research (balanced discovery):**
```yaml
depth_threshold: 0.3
diversity_threshold: 0.85
temperature: 0.8
```

## Depth Weights

File: `config/depth_weights.yaml`

Controls how depth score is calculated. Total should sum to 1.0.

```yaml
# Distance from user position
distance_weight: 0.4
  # How much physical distance in embedding space matters
  # Higher = prioritize nearby memories more
  # Range: 0.0-1.0, Default: 0.4

# Inverse local density (sparse = deeper)
density_weight: 0.3
  # How much isolation affects depth
  # Higher = memories in sparse regions feel deeper
  # Range: 0.0-1.0, Default: 0.3

# Time since last interaction
time_weight: 0.2
  # How much recency matters
  # Higher = prioritize recently accessed memories
  # Range: 0.0-1.0, Default: 0.2

# Inverse pin weight (pinned = surface)
pin_weight: 0.1
  # How much manual pinning affects depth
  # Higher = pinned memories stay surface longer
  # Range: 0.0-1.0, Default: 0.1
```

### Effect on Memory Surfacing

**Example: High distance weight (0.6)**
- Memories very close to your position surface almost always
- Great for focused work on one topic
- May create "bubbles" where you don't discover distant content

**Example: High time weight (0.5)**
- Recently accessed memories keep surfacing
- Good for ongoing projects
- May neglect older but relevant content

**Example: Balanced (current defaults)**
- Mix of nearby, dense, recent content
- Most "organic" feel
- Recommended for general use

## NLP Configuration

File: `config/nlp_config.yaml`

Controls natural language processing pipeline.

```yaml
# Sentence transformer model
embedding_model: "sentence-transformers/all-MiniLM-L6-v2"
  # Which model to use for embeddings
  # Alternatives:
  #   - all-MiniLM-L6-v2 (fast, 768-dim, default)
  #   - all-mpnet-base-v2 (slower, better quality)
  #   - multi-qa-MiniLM-L6-cos-v1 (optimized for Q&A)

# spaCy model
spacy_model: "en_core_web_sm"
  # For entity recognition
  # Alternatives:
  #   - en_core_web_sm (small, fast, default)
  #   - en_core_web_md (medium, better accuracy)
  #   - en_core_web_lg (large, best accuracy, slower)

# Keyword extraction
keyword_extractor: "rake"
  # Algorithm for keyword extraction
  # Options: "rake", "tfidf"
  # RAKE = better for short texts
  # TF-IDF = better for corpus-wide importance

max_keywords: 10
  # Maximum keywords per memory
  # Range: 5-20, Default: 10

# Sentiment analysis
enable_sentiment: true
  # Whether to analyze sentiment
  # Disable for performance if not needed

# Topic modeling
enable_topics: true
  # Whether to perform LDA topic modeling
  # Computationally expensive, run periodically
  # Useful for large corpora (1000+ memories)

topic_count: 10
  # Number of topics for LDA
  # Higher = more granular topics
  # Range: 5-50, Default: 10
```

### Performance vs. Quality Trade-offs

**Fast processing (lower quality):**
```yaml
embedding_model: "sentence-transformers/all-MiniLM-L6-v2"
spacy_model: "en_core_web_sm"
max_keywords: 5
enable_topics: false
```

**High quality (slower):**
```yaml
embedding_model: "sentence-transformers/all-mpnet-base-v2"
spacy_model: "en_core_web_lg"
max_keywords: 15
enable_topics: true
```

## Visualization Configuration

File: `config/visualization_config.yaml`

Controls UMAP projection and 3D visualization.

```yaml
# UMAP parameters
umap_n_neighbors: 15
  # How many neighbors UMAP considers
  # Higher = more global structure
  # Lower = more local structure
  # Range: 5-50, Default: 15

umap_min_dist: 0.1
  # Minimum distance between points
  # Higher = more spread out
  # Lower = tighter clusters
  # Range: 0.0-1.0, Default: 0.1

umap_metric: "cosine"
  # Distance metric for UMAP
  # Options: "cosine", "euclidean", "manhattan"
  # Cosine recommended for embeddings

# Projection regeneration threshold
regeneration_threshold: 0.5
  # Rebuild projection when corpus grows by this fraction
  # 0.5 = rebuild when 50% more memories added
  # Range: 0.2-1.0, Default: 0.5

# Particle rendering
particle_base_size: 0.05
  # Base size of memory particles
  # Range: 0.01-0.2, Default: 0.05

particle_opacity_min: 0.1
  # Minimum opacity for deep memories
  # Range: 0.0-0.5, Default: 0.1

particle_opacity_max: 1.0
  # Maximum opacity for surface memories
  # Range: 0.5-1.0, Default: 1.0

# Camera settings
camera_fov: 75
  # Field of view in degrees
  # Range: 45-120, Default: 75

camera_near: 0.1
camera_far: 1000
```

### Visualization Tuning

**For large corpora (1000+ memories):**
```yaml
umap_n_neighbors: 30
umap_min_dist: 0.2
particle_base_size: 0.03
```

**For small, detailed exploration:**
```yaml
umap_n_neighbors: 10
umap_min_dist: 0.05
particle_base_size: 0.08
```

**For performance on slower machines:**
```yaml
particle_base_size: 0.03
# Reduce render distance
camera_far: 500
```

## Runtime Configuration Changes

### Via API

Update configuration without restarting:

```bash
# Get current config
curl http://localhost:5000/api/config

# Reload from files
curl -X POST http://localhost:5000/api/config/reload

# Reset to defaults
curl -X POST http://localhost:5000/api/config/reset
```

### Via Files

1. Edit the YAML file
2. Either:
   - Call reload API (above)
   - Restart the backend service

Changes take effect immediately for new operations.

## Environment Variables

File: `.env`

System-level configuration:

```bash
# Database
DATABASE_URL=postgresql://user:pass@db:5432/memory_jar
  # PostgreSQL connection string

# Backend
BACKEND_HOST=0.0.0.0
BACKEND_PORT=5000
LOG_LEVEL=INFO
  # Options: DEBUG, INFO, WARNING, ERROR

# Redis (for Celery)
REDIS_URL=redis://redis:6379/0

# Celery
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

# FAISS
FAISS_INDEX_PATH=data/faiss
  # Where to store vector index

# NLP Models
MODEL_CACHE_DIR=data/models
  # Where to cache downloaded models
```

## Performance Tuning

### Memory Ingestion Target: < 200ms

Current bottlenecks:
1. Database write (10-50ms)
2. Celery task queue (50-100ms)

To optimize:
- Ensure PostgreSQL has adequate resources
- Monitor Redis connection pool
- Check Celery worker count

### Retrieval Target: < 150ms total

Breakdown:
- FAISS k-NN search: ~10ms
- Depth calculation: ~30ms
- Database queries: ~50ms
- Ranking & filtering: ~20ms
- Response serialization: ~40ms

To optimize:
- Reduce `initial_k` if corpus is large
- Add database indexes on frequently queried fields
- Use connection pooling

### NLP Processing Target: < 5s

Breakdown:
- Embedding generation: ~1-2s
- Entity recognition: ~1-2s
- Keyword extraction: ~0.5-1s
- Sentiment analysis: ~0.5s

To optimize:
- Use smaller models (en_core_web_sm, all-MiniLM-L6-v2)
- Disable sentiment if not needed
- Run topic modeling separately/periodically

## Monitoring

Check performance metrics:

```bash
# Health check
curl http://localhost:5000/health

# FAISS index stats
curl http://localhost:5000/api/config | jq '.faiss_index'

# Current parameters
curl http://localhost:5000/api/config/retrieval
curl http://localhost:5000/api/config/depth
```

## Experimental Parameters

### Edge Creation Thresholds

Not yet exposed in config files, but defined in code:

- `EntityEdgeManager.MIN_ENTITY_SIMILARITY`: 0.8
- `TemporalEdgeManager.TIME_WINDOW_HOURS`: 24
- `InteractionEdgeManager.SESSION_TIMEOUT_MINUTES`: 30

To modify, edit `backend/graph/edge_manager.py`.

### UMAP Incremental Updates

Currently full rebuild at regeneration_threshold. For incremental updates:

```python
# In backend/visualization/projection.py
USE_INCREMENTAL_UMAP = True  # Experimental
```

May cause projection drift over time.

## Backup Configuration

Before making significant changes:

```bash
# Backup current config
tar -czf config-backup.tar.gz config/

# Export current data
curl http://localhost:5000/api/export > backup.json
```

## Getting Help

- Default configurations work well for most users
- Start with defaults, tune based on observed behavior
- Monitor performance via health check endpoint
- See USER_GUIDE.md for usage patterns that affect performance
