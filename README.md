# Memory Jar

An organic, poetic knowledge management system where notes become living entities in a multi-dimensional semantic space.

## Overview

Memory Jar is a personal knowledge management system that:

- **Automatically organizes** your notes using AI and semantic understanding
- **Surfaces memories organically** based on context and relevance, not manual search
- **Creates connections** between related notes automatically
- **Visualizes your knowledge** as an explorable 3D space
- **Runs locally** with complete privacy and control

Unlike traditional note-taking apps, Memory Jar doesn't require folders, tags, or manual organization. It uses natural language processing, vector embeddings, and graph relationships to understand your notes and surface the right information at the right time.

## Project Structure

```
memory-jar/
├── backend/               # Python FastAPI backend
│   ├── api/              # REST API endpoints
│   ├── config/           # Configuration loading and logging
│   ├── graph/            # FAISS index and graph management
│   ├── ingestion/        # NLP pipeline for memory processing
│   ├── models/           # SQLAlchemy database models
│   ├── retrieval/        # Memory retrieval algorithms
│   ├── utils/            # Utility functions
│   └── visualization/    # UMAP projection and 3D rendering
├── frontend/             # Minimal web interface
│   ├── css/             # Styling
│   └── js/              # JavaScript application
├── config/              # YAML configuration files
│   ├── retrieval_parameters.yaml
│   ├── depth_weights.yaml
│   ├── nlp_config.yaml
│   └── visualization_config.yaml
├── db/                  # Database initialization
├── data/                # FAISS index and projections (created at runtime)
├── tests/               # Test suites
├── docker-compose.yml   # Docker orchestration
└── requirements.txt     # Python dependencies
```

## Demo Mode

Want to explore Memory Jar without creating your own notes? Try **demo mode** with pre-populated data featuring a cyborg detective investigating algae farm sabotage!

```bash
# Quick demo setup
cp .env.demo .env
docker-compose up

# Or initialize via script
python scripts/init_demo.py
```

See [DEMO_MODE.md](DEMO_MODE.md) for full documentation, interesting queries to try, and the complete story.

## Quick Start

### Prerequisites

- Docker and Docker Compose (v2.0+)
- Git
- 4GB RAM minimum, 8GB recommended
- 2GB free disk space

### Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd memory-jar
   ```

2. **Create environment file:**
   ```bash
   cp .env.example .env
   # Edit .env if needed (defaults work for local development)
   ```

3. **Start the system:**
   ```bash
   docker-compose up -d
   ```

4. **Wait for services to be ready:**
   ```bash
   # Check service status
   docker-compose ps

   # Watch logs until "Application startup complete"
   docker-compose logs -f backend
   ```

5. **Verify installation:**
   ```bash
   # Health check (should return status: "healthy")
   curl http://localhost:5000/health

   # Should see database, FAISS, and Celery all healthy
   ```

6. **Access the application:**
   - **Frontend**: http://localhost:3000
   - **Backend API**: http://localhost:5000
   - **API Documentation**: http://localhost:5000/docs

### First Use

1. Open http://localhost:3000 in your browser
2. You'll see a minimalist white screen with a text input
3. Type your first note and press Enter
4. After adding 5-10 notes, memories will start surfacing automatically

See **USER_GUIDE.md** for detailed usage instructions.

### Stopping the System

```bash
# Stop services but keep data
docker-compose stop

# Stop and remove containers (data persists in volumes)
docker-compose down

# Stop and remove everything including data (CAUTION)
docker-compose down -v
```

## Configuration

The system uses YAML configuration files for tunable parameters:

### Retrieval Parameters (`config/retrieval_parameters.yaml`)

Controls how memories are surfaced and retrieved:
- `k_neighbors`: Number of candidates from FAISS query (default: 50)
- `surface_count`: Number of memories to display (default: 5)
- `depth_threshold`: Maximum depth for surfaced memories (default: 0.3)
- `edge_boost_weights`: Weights for different edge types
- `temperature`: Randomness in probabilistic selection (default: 0.7)

### Depth Weights (`config/depth_weights.yaml`)

Controls depth calculation:
- `weights.distance_from_position`: 0.4
- `weights.inverse_local_density`: 0.3
- `weights.time_since_interaction`: 0.2
- `weights.inverse_pin_weight`: 0.1

### NLP Configuration (`config/nlp_config.yaml`)

Controls natural language processing:
- Embedding model: `all-MiniLM-L6-v2` (768-dim)
- spaCy model: `en_core_web_sm`
- Keyword extraction method: RAKE
- Entity types to extract

### Visualization (`config/visualization_config.yaml`)

Controls 3D projection and rendering:
- UMAP parameters for dimensionality reduction
- Particle rendering settings
- Camera configuration

## Core Features

### 1. Automatic Memory Organization

- **NLP Processing**: Extracts keywords, entities, sentiment from every note
- **Semantic Embeddings**: 768-dimensional vector representations
- **Graph Edges**: Automatic connections based on shared entities, temporal proximity, and interaction patterns

### 2. Organic Memory Surfacing

- **Depth-Based Retrieval**: Recent, relevant memories surface naturally
- **Context-Aware**: Surfaces memories related to what you're currently writing
- **Probabilistic Selection**: Adds serendipity and discovery

### 3. 3D Visualization

- **UMAP Projection**: High-dimensional space reduced to explorable 3D
- **Interactive**: Rotate, zoom, click memories to view
- **Cluster Discovery**: See how your knowledge naturally organizes

### 4. Data Portability

- **Export**: Complete backup including embeddings and connections
- **Import**: Restore from backup or migrate between systems
- **Local-First**: All data stays on your machine

## API Endpoints

### Memory Operations

- `POST /api/memories` - Create new memory
- `GET /api/memories/{id}` - Get memory with all enrichments
- `GET /api/memories/surface` - Surface memories (depth + proximity filtering)
- `POST /api/memories/{id}/interact` - Record interaction
- `POST /api/memories/{id}/comment` - Add comment (creates linked memory)
- `POST /api/memories/{id}/tag` - Add tag (creates edges)

### Navigation

- `POST /api/position` - Update user position in space
- `GET /api/visualization/projection` - Get 3D coordinates for all memories

### Data Management

- `GET /api/export` - Export all data (memories, embeddings, edges)
- `POST /api/import` - Import data with validation

### Configuration

- `GET /api/config` - Get all configuration
- `POST /api/config/reload` - Reload configuration from files
- `POST /api/config/reset` - Reset parameters to defaults
- `GET /api/config/retrieval` - Get retrieval parameters
- `GET /api/config/depth` - Get depth weights
- `GET /api/config/nlp` - Get NLP configuration
- `GET /api/config/visualization` - Get visualization config

### System

- `GET /health` - Health check (database, FAISS, Celery)

See API documentation at http://localhost:5000/docs for interactive testing.

## Development

### Backend Development

1. Install dependencies locally (optional, for IDE support):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Run tests:
   ```bash
   docker-compose exec backend pytest
   ```

3. View logs:
   ```bash
   docker-compose logs -f backend
   ```

### Frontend Development

The frontend is served via nginx. To modify:

1. Edit files in `frontend/`
2. Refresh browser (nginx serves files directly)

### Database Access

```bash
docker-compose exec postgres psql -U memory_jar_user -d memory_jar
```

## Documentation

- **USER_GUIDE.md** - Comprehensive user guide with usage patterns and best practices
- **CONFIGURATION.md** - Detailed parameter documentation and tuning guide
- **API Documentation** - Interactive docs at http://localhost:5000/docs

## Data Backup & Recovery

### Backup Your Data

```bash
# Export all data including embeddings
curl http://localhost:5000/api/export > backup-$(date +%Y%m%d).json

# Backup Docker volumes (alternative)
docker-compose stop
tar -czf volumes-backup.tar.gz -C /var/lib/docker/volumes .
docker-compose start
```

### Restore from Backup

```bash
# Import from export file
curl -X POST http://localhost:5000/api/import \
  -H "Content-Type: application/json" \
  -d @backup-20260109.json

# Or restore volumes
docker-compose down
tar -xzf volumes-backup.tar.gz -C /var/lib/docker/volumes
docker-compose up -d
```

## Performance

Memory Jar is designed to meet these performance targets:

- **Memory creation**: < 200ms (database write + queue)
- **NLP processing**: < 5 seconds (background)
- **Retrieval**: < 150ms total (including depth calculation)
- **Visualization**: 30+ FPS with 1000 memories

Tested with corpora up to 10,000 memories.

## Troubleshooting

### Services won't start

```bash
# Check logs
docker-compose logs backend

# Rebuild from scratch
docker-compose down -v
docker-compose up --build
```

### Backend fails to start

Common issues:
- **Database not ready**: Wait 30 seconds, check `docker-compose logs postgres`
- **Port conflict**: Change ports in `.env` file
- **Out of memory**: Increase Docker memory limit (4GB minimum)
- **Missing models**: First run downloads NLP models, may take 5-10 minutes

### Memories not surfacing

- Need at least 10 memories before retrieval works well
- Check position: `curl http://localhost:5000/api/position`
- Verify FAISS index: Check health endpoint shows vectors indexed

### Slow performance

- Check Docker resource allocation
- Monitor with: `docker stats`
- Reduce `initial_k` in `config/retrieval_params.yaml`
- Use smaller NLP models in `config/nlp_config.yaml`

### Frontend can't connect to backend

1. Check nginx: `docker-compose logs frontend`
2. Verify backend: `curl http://localhost:5000/health`
3. Check CORS in browser console
4. Verify ports in docker-compose.yml

### Database connection errors

```bash
# Check database is running
docker-compose ps postgres

# Try connecting manually
docker-compose exec postgres psql -U memory_jar_user -d memory_jar

# Reset database (CAUTION: deletes all data)
docker-compose down -v
docker-compose up -d
```

## Architecture

### Components

```
┌─────────────┐
│  Frontend   │  Minimalist UI, Three.js visualization
│  (nginx)    │
└──────┬──────┘
       │ HTTP
┌──────▼───────────────────────────────┐
│  Backend (FastAPI)                   │
│  ┌────────────┐  ┌────────────┐    │
│  │ REST API   │  │   NLP      │    │
│  │ Endpoints  │  │ Pipeline   │    │
│  └────────────┘  └────────────┘    │
│  ┌────────────┐  ┌────────────┐    │
│  │ Retrieval  │  │   Graph    │    │
│  │ Algorithm  │  │ (FAISS)    │    │
│  └────────────┘  └────────────┘    │
└───────┬────────────────┬────────────┘
        │                │
┌───────▼────────┐  ┌───▼─────────┐
│   PostgreSQL   │  │   Redis     │
│   (memories)   │  │   (queue)   │
└────────────────┘  └─────────────┘
        │
┌───────▼────────┐
│    Celery      │  Background NLP processing
│   Workers      │
└────────────────┘
```

### Data Flow

1. **Create Memory**: Frontend → API → Database → Celery (async NLP)
2. **NLP Processing**: Celery → Extract entities/keywords/sentiment → Update DB → Add to FAISS
3. **Surface Memories**: API → Calculate user position → FAISS k-NN → Depth filter → Rank → Return
4. **Visualization**: API → FAISS embeddings → UMAP projection → 3D coordinates → Frontend

### Technologies

- **Backend**: FastAPI, SQLAlchemy, Celery
- **NLP**: sentence-transformers, spaCy, RAKE, scikit-learn
- **Vector Search**: FAISS (Facebook AI Similarity Search)
- **Visualization**: UMAP, Three.js
- **Database**: PostgreSQL, Redis
- **Deployment**: Docker, Docker Compose

## Development

### Running Tests

```bash
# All tests
docker-compose exec backend pytest

# With coverage
docker-compose exec backend pytest --cov=backend --cov-report=html

# Specific test file
docker-compose exec backend pytest backend/tests/test_import_export.py

# Integration tests only
docker-compose exec backend pytest backend/tests/test_integration.py -v
```

### Development Mode

```bash
# Backend with hot reload
docker-compose up backend

# Watch logs
docker-compose logs -f backend

# Run linting
docker-compose exec backend flake8 backend/
docker-compose exec backend black backend/ --check

# Type checking
docker-compose exec backend mypy backend/
```

### Database Migrations

```bash
# Create new migration
docker-compose exec backend alembic revision -m "description"

# Run migrations
docker-compose exec backend alembic upgrade head

# Rollback
docker-compose exec backend alembic downgrade -1
```

### Adding Dependencies

```bash
# Add to requirements.txt
echo "new-package==1.0.0" >> backend/requirements.txt

# Rebuild backend
docker-compose up -d --build backend
```

## Project History

This project was built using a multi-agent development approach:

- **Agent 1-3**: DevOps, Database, NLP (completed)
- **Agent 4-5**: Graph, Core Logic (completed)
- **Agent 6-8**: API, Frontend, Visualization (completed)
- **Agent 9**: Integration, Testing, Documentation (this work)

See `openspec/changes/add-memory-jar-core/tasks.md` for complete task breakdown.

## Contributing

Memory Jar is a demonstration project for agentic SDLC practices. Contributions welcome:

1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Submit a pull request

## License

MIT License - see LICENSE file for details

## Acknowledgments

- Built with Claude Code (Anthropic)
- Inspired by Memex, Zettelkasten, and human memory research
- Uses open-source models from Hugging Face and spaCy
