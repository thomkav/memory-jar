# Memory Jar Core Specification

## ADDED Requirements

### Requirement: Memory Ingestion
The system SHALL accept text input from users and transform it into memory nodes with multi-layered semantic enrichment.

#### Scenario: User submits new note
- **WHEN** a user submits text via the input interface
- **THEN** the system creates a new memory node with a unique ID
- **AND** the raw text is stored unchanged
- **AND** the memory is queued for NLP processing
- **AND** the user receives immediate confirmation

#### Scenario: Text input validation
- **WHEN** a user submits empty or whitespace-only text
- **THEN** the system rejects the input with a clear error message
- **AND** no memory node is created

### Requirement: Memory Data Model
The system SHALL store each memory node with structured properties including raw text, embeddings, extracted entities, keywords, temporal metadata, and interaction history.

#### Scenario: Memory node creation
- **WHEN** a new memory is ingested
- **THEN** the system creates a record with:
  - Unique identifier (UUID)
  - Raw text content
  - Creation timestamp
  - Empty embedding vector (to be populated by NLP)
  - Empty entities list
  - Empty keywords list
  - Interaction count initialized to 0
  - Sentiment score initialized to null
  - Word count calculated from text
  - Extensible metadata dictionary

#### Scenario: Memory node retrieval
- **WHEN** the system queries a memory by ID
- **THEN** all properties are returned including raw text, embeddings, entities, keywords, and metadata

### Requirement: NLP Processing Pipeline
The system SHALL process each ingested memory through multiple NLP layers including keyword extraction, named entity recognition, embedding generation, and sentiment analysis.

#### Scenario: Keyword extraction
- **WHEN** a memory completes text preprocessing
- **THEN** the system extracts keywords using TF-IDF or RAKE algorithms
- **AND** stores the top 5-10 keywords in the memory node

#### Scenario: Named entity recognition
- **WHEN** a memory is processed for entities
- **THEN** the system identifies people, places, organizations, and custom concepts
- **AND** stores each entity with its text, type, start position, and end position

#### Scenario: Embedding generation
- **WHEN** a memory is processed for embeddings
- **THEN** the system generates a 768-dimensional vector using sentence-transformers
- **AND** stores the embedding for spatial indexing

#### Scenario: Sentiment analysis
- **WHEN** a memory is processed for sentiment
- **THEN** the system computes a sentiment score between -1 (negative) and 1 (positive)
- **AND** stores the score in the memory node

### Requirement: Asynchronous NLP Processing
The system SHALL process NLP enrichment asynchronously so users receive immediate feedback while computationally expensive operations complete in the background.

#### Scenario: Immediate memory creation
- **WHEN** a user submits a note
- **THEN** the system creates the memory node immediately
- **AND** returns success to the user within 200ms
- **AND** queues NLP processing as a background task

#### Scenario: Background enrichment completion
- **WHEN** NLP processing completes for a memory
- **THEN** the system updates the memory node with extracted keywords, entities, embeddings, and sentiment
- **AND** the memory becomes available for retrieval and spatial indexing

### Requirement: Hybrid Spatial Architecture
The system SHALL represent memories in a hybrid spatial model where nodes exist in continuous 768-dimensional embedding space with explicit edges layered on top for specific relationship types.

#### Scenario: Embedding space indexing
- **WHEN** a memory's embedding is generated
- **THEN** the system adds the embedding vector to the FAISS index
- **AND** the memory becomes queryable via k-nearest-neighbor search

#### Scenario: Explicit edge creation
- **WHEN** two memories share a named entity
- **THEN** the system creates an "entity" edge between them
- **AND** stores the edge type, weight (1.0 for entity co-occurrence), and creation timestamp

#### Scenario: Temporal edge creation
- **WHEN** two memories are created within 24 hours of each other
- **THEN** the system creates a "temporal" edge between them
- **AND** the edge weight decays based on time distance (closer in time = higher weight)

#### Scenario: Interaction edge creation
- **WHEN** a user interacts with two memories in the same session
- **THEN** the system creates an "interaction" edge between them
- **AND** strengthens existing interaction edges if they already exist

### Requirement: Edge Types and Weights
The system SHALL support multiple explicit edge types (entity, temporal, interaction, semantic) with configurable weights.

#### Scenario: Edge type differentiation
- **WHEN** querying a memory's connections
- **THEN** the system returns edges grouped by type
- **AND** each edge includes its type and weight

#### Scenario: Edge weight influence on retrieval
- **WHEN** surfacing related memories
- **THEN** the system uses edge weights to boost ranking
- **AND** higher-weight edges result in higher encounter probability

### Requirement: User Position in Space
The system SHALL maintain the user's current position in the 768-dimensional embedding space to enable spatial navigation and proximity-based retrieval.

#### Scenario: Initial position on first use
- **WHEN** a user first accesses the system with no prior memories
- **THEN** the system places the user at the origin (zero vector)

#### Scenario: Position update after adding memory
- **WHEN** a user adds a new memory
- **THEN** the system updates the user's position to the new memory's embedding location
- **AND** the position update is smooth (interpolated over 500ms for visualization)

#### Scenario: Position update after interaction
- **WHEN** a user interacts with an existing memory
- **THEN** the system updates the user's position to that memory's embedding location

#### Scenario: Explicit position reset
- **WHEN** a user requests to return to the "center" of their jar
- **THEN** the system computes the centroid of all memories
- **AND** updates the user's position to the centroid

### Requirement: Depth-Based Encounter Probability
The system SHALL compute a depth metric for each memory relative to the user's current position, where depth determines encounter probability (surface = high probability, deep = low probability).

#### Scenario: Depth calculation
- **WHEN** the system computes depth for a memory
- **THEN** depth is calculated as a weighted combination of:
  - Distance from user's current position (40% weight)
  - Inverse local density (30% weight - sparse regions are "deeper")
  - Time since last interaction (20% weight)
  - Inverse pin weight (10% weight - pinned memories stay surface)
- **AND** depth scores are normalized to 0-1 range (0 = surface, 1 = deep)

#### Scenario: Surface memories
- **WHEN** retrieving memories for display
- **THEN** the system prioritizes memories with depth < 0.3
- **AND** these memories are rendered prominently in the interface

#### Scenario: Deep memories
- **WHEN** a user explicitly requests to dive deeper
- **THEN** the system includes memories with depth > 0.7 in retrieval
- **AND** encounter probability increases for previously rare memories

### Requirement: Memory Retrieval Algorithm
The system SHALL surface memories using a hybrid retrieval algorithm that combines spatial proximity (k-NN in embedding space) with explicit edge relationships and depth filtering.

#### Scenario: Proximity-based retrieval
- **WHEN** the system retrieves memories near the user's position
- **THEN** it queries the FAISS index for k-nearest neighbors (k=50 initial candidates)
- **AND** filters candidates by depth threshold
- **AND** returns top 5-10 memories for display

#### Scenario: Edge-based boosting
- **WHEN** surfacing memories with explicit edges to recently viewed memories
- **THEN** the system boosts their ranking by edge weight
- **AND** prioritizes entity and interaction edges over temporal edges

#### Scenario: Diversity in retrieval
- **WHEN** selecting memories to display
- **THEN** the system applies diversity filtering to avoid showing too many semantically similar memories
- **AND** ensures at least 2 of the top 5 memories are from different clusters

#### Scenario: Probabilistic selection
- **WHEN** finalizing which memories to surface
- **THEN** the system samples probabilistically based on ranking scores rather than deterministic top-N
- **AND** introduces controlled randomness (temperature parameter) for organic feel

### Requirement: Tunable Retrieval Parameters
The system SHALL expose tunable parameters for retrieval algorithm experimentation including depth weights, diversity threshold, and probabilistic temperature.

#### Scenario: Parameter adjustment
- **WHEN** a developer modifies retrieval parameters via configuration
- **THEN** the system applies new parameters to subsequent retrieval operations
- **AND** parameters persist across sessions

#### Scenario: Parameter reset
- **WHEN** a developer requests to reset parameters to defaults
- **THEN** the system restores factory default values
- **AND** confirms the reset operation

### Requirement: 2D/3D Visualization
The system SHALL project the high-dimensional embedding space to 2D or 3D coordinates using UMAP for visualization of the "jar".

#### Scenario: Initial projection generation
- **WHEN** the system has at least 10 memories
- **THEN** it computes a UMAP projection from 768-dim to 3D
- **AND** stores projection coordinates for each memory

#### Scenario: Incremental projection update
- **WHEN** new memories are added after initial projection
- **THEN** the system incrementally updates the UMAP projection
- **AND** maintains relative positioning of existing memories

#### Scenario: Projection regeneration
- **WHEN** the memory corpus grows by more than 50% since last projection
- **THEN** the system triggers a full UMAP recomputation
- **AND** updates all projection coordinates

### Requirement: Visual Rendering
The system SHALL render memories as particles in 3D space using web-based visualization (Three.js) with depth indicated by opacity and size.

#### Scenario: Memory particle rendering
- **WHEN** the visualization loads
- **THEN** each memory is rendered as a particle at its projected 3D coordinates
- **AND** particle opacity reflects depth (surface = opaque, deep = translucent)
- **AND** particle size reflects recency or interaction frequency

#### Scenario: User position indicator
- **WHEN** the visualization displays
- **THEN** the user's current position is rendered as a distinct marker
- **AND** the marker is visually distinguished from memory particles

#### Scenario: Camera navigation
- **WHEN** the user drags or scrolls in the visualization
- **THEN** the camera moves smoothly through 3D space
- **AND** memories closer to the camera appear larger

### Requirement: Minimalist Input Interface
The system SHALL provide a minimalist input interface with a white background and single text input field as the primary entry point.

#### Scenario: Initial interface load
- **WHEN** the user opens the application
- **THEN** they see a white screen with a centered text input field
- **AND** no other UI elements are visible initially

#### Scenario: Text input focus
- **WHEN** the page loads
- **THEN** the text input field automatically receives focus
- **AND** the user can immediately start typing

#### Scenario: Input submission
- **WHEN** the user presses Enter or clicks a subtle submit button
- **THEN** the text is sent to the backend for ingestion
- **AND** the input field clears for the next note

### Requirement: Peripheral Memory Encounters
The system SHALL display surfaced memories in the "peripheral vision" of the interface, appearing and fading around the text input without disrupting the minimalist aesthetic.

#### Scenario: Memory drift into view
- **WHEN** the system surfaces a memory based on proximity and depth
- **THEN** the memory appears gradually (fade-in animation over 1 second)
- **AND** displays the first sentence or 20 words of the memory text
- **AND** positions itself in a non-intrusive area around the input field

#### Scenario: Memory fade out
- **WHEN** a memory has been visible for 10-15 seconds without interaction
- **THEN** it fades out gradually (fade-out animation over 1 second)
- **AND** is replaced by a new surfaced memory

#### Scenario: Multiple memories visible
- **WHEN** multiple memories are surfaced simultaneously
- **THEN** the system displays up to 3-5 memories at a time
- **AND** positions them to avoid overlapping
- **AND** rotates through the retrieval set over time

### Requirement: Memory Interaction Actions
The system SHALL support basic interaction actions (view full text, comment, tag) that affect memory properties and graph edges.

#### Scenario: View full memory
- **WHEN** a user clicks on a peripheral memory snippet
- **THEN** the system displays the full memory text in an overlay or expanded view
- **AND** increments the memory's interaction_count
- **AND** updates last_interacted timestamp

#### Scenario: Add comment to memory
- **WHEN** a user views a memory and adds a comment
- **THEN** the system creates a new memory node from the comment text
- **AND** creates a "comment" edge linking the new memory to the original
- **AND** processes the comment through the NLP pipeline

#### Scenario: Tag memory
- **WHEN** a user adds a tag to a memory
- **THEN** the system stores the tag in the memory's metadata
- **AND** creates "tag" edges between all memories sharing that tag

### Requirement: REST API for Memory Operations
The system SHALL provide a REST API with endpoints for creating memories, retrieving memories, navigating the space, and viewing visualizations.

#### Scenario: Create memory endpoint
- **WHEN** a POST request is sent to `/api/memories` with `{"text": "note content"}`
- **THEN** the system creates a new memory node
- **AND** returns `{"id": "uuid", "status": "created"}` with HTTP 201

#### Scenario: Retrieve memory endpoint
- **WHEN** a GET request is sent to `/api/memories/{id}`
- **THEN** the system returns the full memory object as JSON
- **AND** includes all properties (text, embeddings, entities, keywords, metadata)

#### Scenario: Surface memories endpoint
- **WHEN** a GET request is sent to `/api/memories/surface?depth=0.3&count=5`
- **THEN** the system runs the retrieval algorithm with depth threshold 0.3
- **AND** returns up to 5 memories as JSON array

#### Scenario: Update position endpoint
- **WHEN** a POST request is sent to `/api/position` with `{"memory_id": "uuid"}`
- **THEN** the system updates the user's position to that memory's embedding
- **AND** returns `{"status": "updated", "position": [...]}`

#### Scenario: Get projection endpoint
- **WHEN** a GET request is sent to `/api/visualization/projection`
- **THEN** the system returns all memories with their 3D projection coordinates
- **AND** includes memory IDs, coordinates, and depth scores

### Requirement: Database Schema
The system SHALL use a relational database (PostgreSQL) for storing memories and edges, with a separate FAISS index for embedding vectors.

#### Scenario: Memories table
- **WHEN** the database is initialized
- **THEN** a `memories` table is created with columns:
  - id (UUID primary key)
  - raw_text (TEXT)
  - created_at (TIMESTAMP)
  - interaction_count (INTEGER)
  - last_interacted (TIMESTAMP)
  - sentiment (FLOAT)
  - word_count (INTEGER)
  - metadata (JSONB)

#### Scenario: Entities table
- **WHEN** the database is initialized
- **THEN** an `entities` table is created with columns:
  - id (SERIAL primary key)
  - memory_id (UUID foreign key)
  - text (TEXT)
  - type (VARCHAR)
  - start_pos (INTEGER)
  - end_pos (INTEGER)

#### Scenario: Keywords table
- **WHEN** the database is initialized
- **THEN** a `keywords` table is created with columns:
  - id (SERIAL primary key)
  - memory_id (UUID foreign key)
  - keyword (TEXT)
  - score (FLOAT)

#### Scenario: Edges table
- **WHEN** the database is initialized
- **THEN** an `edges` table is created with columns:
  - id (SERIAL primary key)
  - from_memory_id (UUID foreign key)
  - to_memory_id (UUID foreign key)
  - edge_type (VARCHAR)
  - weight (FLOAT)
  - created_at (TIMESTAMP)

#### Scenario: Projection coordinates table
- **WHEN** the database is initialized
- **THEN** a `projections` table is created with columns:
  - memory_id (UUID primary key foreign key)
  - x (FLOAT)
  - y (FLOAT)
  - z (FLOAT)
  - updated_at (TIMESTAMP)

### Requirement: FAISS Vector Index
The system SHALL maintain a FAISS index for efficient k-nearest-neighbor search in 768-dimensional embedding space.

#### Scenario: Index initialization
- **WHEN** the system starts for the first time
- **THEN** it creates an empty FAISS IndexFlatL2 for 768-dimensional vectors
- **AND** persists the index to disk

#### Scenario: Adding embedding to index
- **WHEN** a memory's embedding is generated
- **THEN** the system adds the 768-dim vector to the FAISS index
- **AND** maintains a mapping from FAISS index position to memory UUID

#### Scenario: K-NN query
- **WHEN** the system queries for k-nearest neighbors
- **THEN** FAISS returns k memory IDs within 10ms (for corpus < 10k memories)
- **AND** distances are computed using L2 (Euclidean) metric

#### Scenario: Index persistence
- **WHEN** new memories are added to the index
- **THEN** the system persists the updated FAISS index to disk
- **AND** loads the index from disk on subsequent startups

### Requirement: Performance Targets
The system SHALL meet performance targets for memory ingestion, retrieval, and visualization rendering.

#### Scenario: Memory ingestion latency
- **WHEN** a user submits a note
- **THEN** the system returns success within 200ms
- **AND** background NLP processing completes within 5 seconds

#### Scenario: Retrieval latency
- **WHEN** the system surfaces memories
- **THEN** the retrieval algorithm completes within 100ms
- **AND** returns results to the frontend within 150ms total

#### Scenario: Visualization rendering
- **WHEN** the 3D visualization loads with up to 1000 memories
- **THEN** initial rendering completes within 2 seconds
- **AND** maintains 30+ FPS during camera navigation

### Requirement: Error Handling
The system SHALL handle errors gracefully and provide clear feedback for common failure scenarios.

#### Scenario: NLP processing failure
- **WHEN** NLP processing fails for a memory (e.g., model unavailable)
- **THEN** the system logs the error
- **AND** the memory remains accessible with raw text
- **AND** retries enrichment on next system restart

#### Scenario: FAISS index corruption
- **WHEN** the FAISS index file is corrupted or missing
- **THEN** the system rebuilds the index from all memory embeddings
- **AND** logs a warning about the rebuild

#### Scenario: Database connection failure
- **WHEN** the database is unavailable
- **THEN** the system returns HTTP 503 Service Unavailable
- **AND** provides a retry-after header with estimated recovery time

### Requirement: Local-First Deployment
The system SHALL run locally on the user's machine with all data stored locally, using Docker Compose for simplified setup.

#### Scenario: Initial setup
- **WHEN** a user runs `docker-compose up` for the first time
- **THEN** the system starts PostgreSQL, FastAPI backend, and frontend services
- **AND** initializes the database schema
- **AND** downloads required NLP models
- **AND** serves the interface on `localhost:3000`

#### Scenario: Data persistence
- **WHEN** the user stops and restarts the system
- **THEN** all memories, edges, and index data persist
- **AND** the user's position is restored to the last known location

#### Scenario: Backup and export
- **WHEN** a user requests a data export
- **THEN** the system exports all memories, edges, and metadata as JSON
- **AND** includes the FAISS index as a binary file
- **AND** provides import capability for restoring from backup
