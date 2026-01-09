# Technical Design: Memory Jar Core

## Context

Memory Jar transforms personal notes into a living ecosystem where knowledge entities drift through multi-dimensional space. The system must balance several competing concerns:

- **Semantic richness**: Multiple layers of NLP analysis (keywords, entities, embeddings, topics)
- **Spatial continuity**: Ability to navigate smoothly through the knowledge space
- **Performance at scale**: Handle thousands of memories beyond LLM context limits
- **Emergence**: Allow unpredictable, organic patterns to form
- **Simplicity**: Start with MVP that validates core mechanics before adding complexity

**Stakeholders**: Solo developer exploring artistic/experimental knowledge management

## Goals / Non-Goals

### Goals
- Validate the hybrid spatial + graph model for knowledge representation
- Create smooth, continuous navigation through embedding space
- Support multi-layered NLP without over-engineering
- Build tunable parameters for experimentation with retrieval/surfacing
- Enable scale beyond what fits in a single LLM context window
- Deliver minimalist, delightful user experience

### Non-Goals
- Production-ready authentication/multi-user support (single-user MVP)
- Mobile apps or advanced UI frameworks (web-first, minimal interface)
- Real-time collaboration or syncing
- Environmental parameter system (future exploration)
- "Wild organism" feature (future exploration)

## Decisions

### 1. Hybrid Spatial Architecture

**Decision**: Memories exist in continuous 768-dimensional embedding space (via sentence-transformers) with explicit edges layered on top for specific relationship types.

**Rationale**:
- **Embedding space** provides automatic semantic clustering and continuous navigation
- **Explicit edges** add interpretable, non-semantic relationships (entity co-occurrence, temporal proximity, user-reinforced connections)
- Hybrid model supports both "drift through space" and "follow explicit paths"

**Alternatives considered**:
- Pure graph: Too rigid, hard to model continuous "drifting"
- Pure embedding space: Loses non-semantic relationships (temporal, entity-based)

**Implementation**:
- Use FAISS for efficient k-nearest-neighbor search in embedding space
- Store explicit edges in relational DB with edge types and weights
- Retrieval combines spatial queries (k-NN) with edge-based boosting

### 2. Memory Data Model

**Decision**: Each memory node stores:
```python
{
  "id": str,
  "raw_text": str,
  "embedding": np.array(768),  # sentence-transformer vector
  "entities": List[{"text": str, "type": str, "start": int, "end": int}],
  "keywords": List[str],
  "created_at": datetime,
  "interaction_count": int,
  "last_interacted": datetime,
  "sentiment": float,  # -1 to 1
  "length": int,  # word count
  "topics": List[str],  # from topic modeling
  "metadata": dict  # extensible
}
```

**Edges**:
```python
{
  "from_id": str,
  "to_id": str,
  "edge_type": "entity" | "temporal" | "interaction" | "semantic",
  "weight": float,
  "created_at": datetime
}
```

**Rationale**: Balance between structured data (queryable) and flexibility (metadata dict for experiments).

### 3. NLP Pipeline

**Decision**: Sequential multi-layered processing:

1. **Text preprocessing**: Clean, normalize
2. **Keyword extraction**: TF-IDF or RAKE (fast, interpretable)
3. **Entity extraction**: spaCy NER (people, places, orgs, custom concepts)
4. **Embedding generation**: sentence-transformers (`all-MiniLM-L6-v2` - good balance of quality/speed)
5. **Sentiment analysis**: Simple pre-trained model
6. **Topic modeling**: LDA or clustering (run periodically on corpus, not per-note)

**Rationale**:
- Layers ordered by dependency (embedding doesn't need keywords, but topic modeling benefits from full corpus)
- Choose lightweight models for MVP (can upgrade later)
- Topic modeling as batch process (expensive, doesn't need to run on every ingestion)

**Alternatives considered**:
- LLM-based entity extraction: Too slow and expensive for MVP
- More sophisticated embeddings (OpenAI): Cost and API dependency

### 4. Depth and Position

**Decision**:
- **Position in jar**: Derived from embedding via UMAP/t-SNE projection to 3D space (for visualization)
- **Depth**: Computed metric based on encounter probability factors:
  - Distance from user's current position
  - Local density (deep = sparse regions)
  - Recency of interaction (unvisited memories drift deeper)
  - Explicit "pinning" by user (stays surfaced)

**Rationale**: Depth is emergent property, not assigned. Creates organic feel where memories naturally drift based on engagement.

**Implementation**:
```python
depth_score = (
  0.4 * distance_from_current_position +
  0.3 * (1 / local_density) +
  0.2 * time_since_interaction +
  0.1 * (1 - pin_weight)
)
```

Weights are tunable parameters for experimentation.

### 5. Navigation and Retrieval

**Decision**: User has explicit position in embedding space (768-dim), which can be:
- Center of recently added memories
- Last interacted memory
- Explicitly set via navigation commands

**Retrieval algorithm** (MVP):
1. Query k-NN around current position (FAISS)
2. Filter by depth threshold
3. Boost memories with explicit edges to recently viewed
4. Apply diversity (don't show too many similar memories at once)
5. Return probabilistically (not deterministic top-N)

**Rationale**: Combines spatial proximity with graph relationships. Probabilistic selection creates organic "what will I encounter?" feel.

### 6. Visualization

**Decision**:
- 2D/3D projection using UMAP (better preserves global structure than t-SNE)
- Real-time web visualization using Three.js or similar
- Memories render as points/particles in space
- User's position highlighted
- Depth visualized via opacity/size

**Rationale**: UMAP gives interpretable clusters while maintaining performance. Three.js widely supported, good for minimal aesthetic.

**Alternatives considered**:
- t-SNE: Good local structure, poor global
- PCA: Too linear for semantic space

### 7. Technology Stack

**Decision**:
- **Backend**: Python (FastAPI for REST API)
- **Storage**: PostgreSQL (structured data) + FAISS (vector index)
- **NLP**: sentence-transformers, spaCy, scikit-learn
- **Frontend**: Vanilla JS + Three.js (avoid framework complexity for MVP)
- **Deployment**: Local-first (Docker Compose)

**Rationale**: Python dominates NLP ecosystem. PostgreSQL + FAISS is pragmatic (can migrate to Pinecone/Weaviate later if needed). Minimal frontend keeps focus on experience, not engineering.

## Risks / Trade-offs

### Risk: Embedding space doesn't feel "natural" to navigate
- **Mitigation**: Make position updates smooth (interpolate), add "drift" animations
- **Fallback**: If spatial navigation fails, fall back to explicit graph traversal

### Risk: Performance degrades with >10k memories
- **Mitigation**: FAISS is optimized for this. Monitor query latency, use approximate NN if needed
- **Acceptance**: 10k memories is far beyond MVP needs

### Risk: Multi-layered NLP is too slow
- **Mitigation**: Process asynchronously (user sees memory immediately, enrichment happens in background)
- **Tuning**: Profile each layer, remove or simplify bottlenecks

### Risk: "Depth" feels arbitrary or broken
- **Trade-off**: This is core experiment. Expose depth parameters as tunable sliders in dev mode
- **Validation**: Manual testing with real personal notes

## Migration Plan

Not applicable - greenfield project.

## Open Questions

1. **How to handle user position initialization?**
   - Option A: Start at centroid of all memories
   - Option B: Start at most recent memory
   - **Decision**: Defer to user testing

2. **What interaction types affect memory properties?**
   - Minimum: view, comment, tag
   - **Decision**: Start with these three, add more based on experimentation

3. **How to visualize explicit edges in 3D space?**
   - Could draw lines between connected memories, but might clutter
   - **Decision**: Start without, add as toggle if desired

4. **Batch processing for topic modeling - how often?**
   - **Decision**: Manual trigger in MVP, can automate later (e.g., nightly)

5. **How much of a memory to show in "peripheral vision"?**
   - Full text vs. snippet vs. first sentence?
   - **Decision**: First sentence (20 words max) for MVP
