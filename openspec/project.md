# Project Context

## Purpose
Memory Jar is a living ecosystem for personal knowledge - a space where thoughts become organisms that grow, connect, and drift through a simulated environment. Users send notes into the system, which transforms them into entities that self-associate, evolve, and surface through probabilistic encounters.

The goal is to create an experience that feels organic, poetic, and delightful - somewhere between a personal knowledge management tool and an artistic simulation.

## Tech Stack
- **Backend**: Python (NLP processing, graph/vector operations, simulation engine)
- **Vector Database**: FAISS or similar for embedding storage and similarity search
- **NLP Libraries**:
  - Sentence transformers for embeddings
  - spaCy or similar for entity extraction
  - scikit-learn for clustering/topic modeling
- **Storage**: SQLite or PostgreSQL for structured memory data
- **Frontend**: Minimal web interface (framework TBD, prioritize simplicity)

## Project Conventions

### Code Style
- Python: Follow PEP 8, use type hints
- Prioritize readability and simplicity over cleverness
- Document experimental parameters clearly

### Architecture Patterns
- **Hybrid spatial model**: Embedding space provides continuous spatial foundation, explicit edges layer on top for specific relationships
- **Multi-layered NLP**: Stack simple to complex (keyword extraction → entity detection → embeddings → topic modeling)
- **Experimentation-first**: Build tunable parameters, validate what works, then abstract to organic metaphors

### Testing Strategy
- Unit tests for NLP pipeline components
- Integration tests for memory ingestion and retrieval
- Manual experimentation for "feel" of the ecosystem

### Git Workflow
- Main branch for stable work
- Feature branches for experiments
- Commit messages: clear, imperative mood

## Domain Context
- **Memory/Note**: A piece of user input that becomes an entity in the ecosystem
- **Organism**: Metaphor for memory entities with properties that determine behavior
- **Depth**: Encounter probability - surface memories are frequently encountered, deep ones are rare
- **Jar**: The bounded ecosystem where memories exist and interact
- **Environmental Parameters**: Adjustable conditions (temperature, pH, light, etc.) that affect organism behavior
- **Zonal**: Environmental changes affect a region of the jar, not the whole ecosystem

## Important Constraints
- **Non-deterministic by design**: Embrace chaos and emergence at scale
- **User-as-energy**: System doesn't run autonomously - user interaction provides the stirring/energy
- **Scale beyond LLM context**: System must support more data than fits in a single LLM context window
- **Minimalist interface**: White screen + text input as primary entry point
- **Observation impacts system**: Interactions (not just views) should affect memory properties

## External Dependencies
- Sentence transformer models (e.g., all-MiniLM-L6-v2 or similar)
- Pre-trained NER models
- Vector similarity libraries
