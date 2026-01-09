# Change: Add Memory Jar Core System

## Why

Personal knowledge management tools are either too rigid (explicit graphs requiring manual organization) or too utilitarian (LLM memory systems optimized for task completion). There's no tool that treats personal knowledge as a living, evolving ecosystem - where notes become entities that drift, cluster, and surface through probabilistic encounters based on multi-layered semantic relationships.

Memory Jar creates an organic, poetic experience for storing and re-encountering thoughts. Users send notes into a simulated environment where they transform into "organisms" that self-associate, respond to environmental conditions, and surface through peripheral vision as users navigate the space. The goal is delight, surprise, and organic knowledge enrichment rather than deterministic retrieval.

## What Changes

This change introduces the core Memory Jar system from scratch:

- **Memory ingestion pipeline**: Transform user text input into multi-dimensional memory nodes with embeddings, extracted entities, metadata, and graph position
- **Hybrid spatial architecture**: Memories exist in continuous embedding space (768-dim) with layered explicit edges for entity/temporal/interaction relationships
- **Multi-layered NLP processing**: Keyword extraction, named entity recognition, embedding generation, topic modeling, temporal grouping, sentiment analysis
- **Spatial navigation system**: User-controlled movement through the "jar" with depth-based encounter probability
- **Memory retrieval engine**: Surface memories based on spatial proximity, explicit relationships, and experimental tunable parameters
- **Visualization system**: 2D/3D projection of high-dimensional embedding space for "looking into the jar"
- **Minimalist interface**: White screen with text input and peripheral memory encounters
- **Interaction mechanics**: User actions (comment, tag, revisit) affect memory properties and ecosystem state

## Impact

- **New capability**: `memory-jar-core` - complete core system
- **New code areas**:
  - `/backend/ingestion/` - NLP pipeline and memory node creation
  - `/backend/graph/` - Hybrid spatial graph management
  - `/backend/retrieval/` - Encounter probability and surfacing algorithms
  - `/backend/visualization/` - Dimensionality reduction and projection
  - `/backend/api/` - REST API for memory CRUD and navigation
  - `/frontend/` - Minimal web interface
  - `/db/` - Database schema and migrations
- **External dependencies**: sentence-transformers, spaCy, FAISS, scikit-learn, SQLite/PostgreSQL
- **Testing scope**: NLP pipeline components, graph operations, retrieval algorithms, API endpoints

## Future Exploration

The following are explicitly out of scope for this initial implementation but planned for future experimentation:

- Environmental parameters (temperature, pH, light, currents) and their effects on memory behavior
- "Wild organism" - endemic or foreign entity that terraforms the ecosystem
- Advanced interaction types beyond basic tagging/commenting
- Organism biology traits that respond differently to environmental conditions
- Automatic "currents" that pull users deeper into dense regions
