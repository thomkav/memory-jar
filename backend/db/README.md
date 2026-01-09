# Database Module

This module provides the database layer for the Memory Jar application, including SQLAlchemy models, session management, migrations, and seed data.

## Overview

The database schema consists of five main tables:

- **memories**: Core memory nodes with text content and metadata
- **entities**: Named entities extracted from memories (people, places, organizations, concepts)
- **keywords**: Keywords extracted from memories with relevance scores
- **edges**: Explicit relationships between memories (entity, temporal, interaction, semantic)
- **projections**: 3D projection coordinates for visualization (UMAP dimensionality reduction)

## Database Schema

### Memories Table

```sql
CREATE TABLE memories (
    id UUID PRIMARY KEY,
    raw_text TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL,
    interaction_count INTEGER NOT NULL DEFAULT 0,
    last_interacted TIMESTAMP,
    sentiment FLOAT CHECK (sentiment >= -1.0 AND sentiment <= 1.0),
    word_count INTEGER NOT NULL CHECK (word_count >= 0),
    metadata JSONB NOT NULL DEFAULT '{}'
);
```

### Entities Table

```sql
CREATE TABLE entities (
    id SERIAL PRIMARY KEY,
    memory_id UUID NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
    text TEXT NOT NULL,
    type VARCHAR(50) NOT NULL,
    start_pos INTEGER NOT NULL,
    end_pos INTEGER NOT NULL,
    CHECK (start_pos >= 0 AND end_pos > start_pos)
);
```

### Keywords Table

```sql
CREATE TABLE keywords (
    id SERIAL PRIMARY KEY,
    memory_id UUID NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
    keyword TEXT NOT NULL,
    score FLOAT NOT NULL CHECK (score >= 0.0)
);
```

### Edges Table

```sql
CREATE TABLE edges (
    id SERIAL PRIMARY KEY,
    from_memory_id UUID NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
    to_memory_id UUID NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
    edge_type VARCHAR(50) NOT NULL,
    weight FLOAT NOT NULL CHECK (weight > 0.0),
    created_at TIMESTAMP NOT NULL,
    CHECK (from_memory_id != to_memory_id),
    CHECK (edge_type IN ('entity', 'temporal', 'interaction', 'semantic'))
);
```

### Projections Table

```sql
CREATE TABLE projections (
    memory_id UUID PRIMARY KEY REFERENCES memories(id) ON DELETE CASCADE,
    x FLOAT NOT NULL,
    y FLOAT NOT NULL,
    z FLOAT NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

## Usage

### Setting Up the Database

1. Install PostgreSQL:
```bash
# macOS
brew install postgresql

# Ubuntu
sudo apt-get install postgresql postgresql-contrib
```

2. Create the database:
```bash
createdb memory_jar
createuser -P memory_jar  # Set password when prompted
```

3. Set environment variables:
```bash
export DATABASE_URL="postgresql://memory_jar:password@localhost:5432/memory_jar"
```

4. Run migrations:
```bash
alembic upgrade head
```

### Using Models in Code

```python
from backend.db import get_db_session, Memory, Entity, Keyword

# Create a memory
with get_db_session() as db:
    memory = Memory(
        raw_text="This is a test memory about Python programming.",
        word_count=8,
        metadata={"source": "manual", "tags": ["python", "programming"]}
    )
    db.add(memory)
    db.commit()

    # Add entities
    entity = Entity(
        memory_id=memory.id,
        text="Python",
        type="PRODUCT",
        start_pos=32,
        end_pos=38
    )
    db.add(entity)
    db.commit()

# Query memories
with get_db_session() as db:
    recent_memories = db.query(Memory).order_by(Memory.created_at.desc()).limit(10).all()
    for memory in recent_memories:
        print(f"{memory.id}: {memory.raw_text[:50]}...")
```

### Using with FastAPI

```python
from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from backend.db import get_db, Memory

app = FastAPI()

@app.get("/memories")
def list_memories(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    memories = db.query(Memory).offset(skip).limit(limit).all()
    return memories

@app.post("/memories")
def create_memory(text: str, db: Session = Depends(get_db)):
    memory = Memory(raw_text=text, word_count=len(text.split()), metadata={})
    db.add(memory)
    db.commit()
    db.refresh(memory)
    return memory
```

## Migrations

This project uses Alembic for database migrations.

### Creating a New Migration

```bash
# Auto-generate migration from model changes
alembic revision --autogenerate -m "Description of changes"

# Create empty migration
alembic revision -m "Description of changes"
```

### Applying Migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Upgrade to specific revision
alembic upgrade <revision_id>

# Downgrade one revision
alembic downgrade -1

# Downgrade to specific revision
alembic downgrade <revision_id>
```

### Migration History

```bash
# Show current revision
alembic current

# Show migration history
alembic history

# Show pending migrations
alembic heads
```

## Seed Data

The `seed_data.py` module provides sample data for development and testing.

### Loading Sample Data

```bash
# From command line
python -m backend.db.seed_data

# Or in Python
from backend.db.seed_data import seed_database

# Seed with 15 sample memories
seed_database(clear_existing=True)
```

### Clearing All Data

```python
from backend.db.seed_data import clear_all_data
from backend.db import get_db_session

with get_db_session() as db:
    clear_all_data(db)
```

## Connection Management

### Configuration

Database connection is configured via environment variables:

- `DATABASE_URL`: PostgreSQL connection string (default: `postgresql://memory_jar:memory_jar@localhost:5432/memory_jar`)
- `DB_POOL_SIZE`: Connection pool size (default: 5)
- `DB_MAX_OVERFLOW`: Maximum overflow connections (default: 10)
- `DB_POOL_TIMEOUT`: Pool timeout in seconds (default: 30)
- `DB_POOL_RECYCLE`: Connection recycle time in seconds (default: 3600)
- `DB_MAX_RETRIES`: Maximum retry attempts on connection failure (default: 3)
- `DB_RETRY_DELAY`: Delay between retries in seconds (default: 1.0)
- `DB_ECHO`: Echo SQL statements (default: false)

### Connection Pooling

The module uses SQLAlchemy's `QueuePool` with:
- Pre-ping to verify connections before use
- Automatic connection recycling after 1 hour
- Exponential backoff retry on connection failures

### Health Check

```python
from backend.db.session import check_db_connection

try:
    check_db_connection()
    print("Database connection healthy")
except Exception as e:
    print(f"Database connection failed: {e}")
```

## Testing

### Running Unit Tests

```bash
# Run all database tests
pytest tests/unit/test_db_models.py -v

# Run specific test class
pytest tests/unit/test_db_models.py::TestMemoryModel -v

# Run with coverage
pytest tests/unit/test_db_models.py --cov=backend.db --cov-report=html
```

### Test Database

Tests use an in-memory SQLite database for isolation and speed. Each test gets a fresh database instance.

```python
import pytest
from backend.db.models import Memory

def test_create_memory(test_db):
    memory = Memory(raw_text="Test", word_count=1, metadata={})
    test_db.add(memory)
    test_db.commit()

    assert test_db.query(Memory).count() == 1
```

## Troubleshooting

### Common Issues

**"Cannot connect to PostgreSQL"**
- Check PostgreSQL is running: `pg_ctl status`
- Verify connection string in `DATABASE_URL`
- Check user permissions: `psql -U memory_jar -d memory_jar`

**"Table does not exist"**
- Run migrations: `alembic upgrade head`
- Verify migrations applied: `alembic current`

**"Constraint violation"**
- Check data meets constraints (e.g., sentiment between -1 and 1)
- Review error message for specific constraint name

**"Connection pool exhausted"**
- Increase `DB_POOL_SIZE` and `DB_MAX_OVERFLOW`
- Ensure connections are properly closed (use context managers)

### Debugging

Enable SQL echo to see all queries:
```bash
export DB_ECHO=true
```

Enable debug logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Architecture Decisions

### Why PostgreSQL?

- JSONB support for flexible metadata
- Strong ACID guarantees
- Excellent performance for complex queries
- Rich indexing options (GIN for JSONB)
- Wide ecosystem support

### Why SQLAlchemy?

- Pythonic ORM with type hints
- Automatic relationship management
- Connection pooling built-in
- Migration support via Alembic
- Easy testing with in-memory databases

### Why Separate Vector Index (FAISS)?

- PostgreSQL pgvector extension not mature enough for production
- FAISS optimized for high-dimensional similarity search
- Easier to experiment with different index types
- Can scale independently from relational data

### Cascading Deletes

All child tables (entities, keywords, edges, projections) cascade on delete to maintain referential integrity. When a memory is deleted, all related data is automatically removed.

## Future Enhancements

- [ ] Add full-text search indexes for raw_text
- [ ] Implement partitioning for large memory tables (>1M rows)
- [ ] Add database backup and restore utilities
- [ ] Create views for common query patterns
- [ ] Add database performance monitoring
- [ ] Implement soft deletes for memories
- [ ] Add audit trail for memory modifications
