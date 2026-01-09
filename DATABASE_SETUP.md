# Database Setup Guide

Quick reference for setting up and working with the Memory Jar database.

## Prerequisites

1. Install PostgreSQL:
```bash
# macOS
brew install postgresql
brew services start postgresql

# Ubuntu/Debian
sudo apt-get install postgresql postgresql-contrib
sudo systemctl start postgresql

# Verify installation
psql --version
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

## Initial Setup

### 1. Create Database and User

```bash
# Create database user
createuser -P memory_jar
# Enter password when prompted (e.g., "memory_jar")

# Create database
createdb memory_jar -O memory_jar

# Test connection
psql -U memory_jar -d memory_jar -c "SELECT 1;"
```

### 2. Configure Environment

Create a `.env` file in the project root:

```bash
DATABASE_URL=postgresql://memory_jar:memory_jar@localhost:5432/memory_jar
DB_ECHO=false
DB_POOL_SIZE=5
DB_MAX_OVERFLOW=10
```

Or export environment variables:

```bash
export DATABASE_URL="postgresql://memory_jar:memory_jar@localhost:5432/memory_jar"
```

### 3. Run Migrations

```bash
# Initialize database with migrations
alembic upgrade head
```

### 4. Load Sample Data (Optional)

```bash
# Using the init script
python scripts/init_db.py --seed

# Or directly
python -m backend.db.seed_data
```

## Quick Start Script

Use the all-in-one initialization script:

```bash
# Just migrations
python scripts/init_db.py

# Migrations + sample data
python scripts/init_db.py --seed

# Clear and reload sample data
python scripts/init_db.py --seed --clear
```

## Health Check

Verify database is working correctly:

```bash
python scripts/check_db.py
```

This checks:
- Database connection
- Table existence
- Index presence
- Basic query operations
- Data statistics

## Common Tasks

### Reset Database

```bash
# Drop and recreate database
dropdb memory_jar
createdb memory_jar -O memory_jar

# Run migrations
alembic upgrade head

# Load sample data
python scripts/init_db.py --seed
```

### Create New Migration

```bash
# Auto-generate from model changes
alembic revision --autogenerate -m "Add new column to memories"

# Create empty migration
alembic revision -m "Custom migration"

# Apply migration
alembic upgrade head
```

### Rollback Migration

```bash
# Rollback one migration
alembic downgrade -1

# Rollback to specific revision
alembic downgrade <revision_id>

# View migration history
alembic history
```

### Query Database Directly

```bash
# Connect to database
psql -U memory_jar -d memory_jar

# Useful queries
SELECT COUNT(*) FROM memories;
SELECT id, LEFT(raw_text, 50) FROM memories ORDER BY created_at DESC LIMIT 10;
SELECT edge_type, COUNT(*) FROM edges GROUP BY edge_type;
SELECT m.id, COUNT(e.id) as entity_count FROM memories m LEFT JOIN entities e ON m.id = e.memory_id GROUP BY m.id;
```

## Running Tests

```bash
# Run all database tests
pytest tests/unit/test_db_models.py -v

# Run with coverage
pytest tests/unit/test_db_models.py --cov=backend.db --cov-report=html

# View coverage report
open htmlcov/index.html
```

## Troubleshooting

### Connection Refused

```bash
# Check if PostgreSQL is running
brew services list | grep postgresql  # macOS
sudo systemctl status postgresql      # Linux

# Start PostgreSQL if not running
brew services start postgresql         # macOS
sudo systemctl start postgresql        # Linux
```

### Permission Denied

```bash
# Grant privileges to user
psql -U postgres -c "GRANT ALL PRIVILEGES ON DATABASE memory_jar TO memory_jar;"

# Or recreate user with superuser
dropuser memory_jar
createuser -s -P memory_jar
```

### Table Does Not Exist

```bash
# Check current migration version
alembic current

# Run migrations
alembic upgrade head

# If migrations are stuck, check history
alembic history
```

### JSONB Not Supported

SQLite doesn't support JSONB. For development with SQLite, the JSON type is used instead. For production, use PostgreSQL.

### Migration Conflicts

```bash
# If migrations are out of sync
alembic stamp head  # Mark as current (use with caution)

# Or reset migrations (destructive)
dropdb memory_jar
createdb memory_jar -O memory_jar
alembic upgrade head
```

## Database Schema Reference

### Tables

- **memories**: Core memory nodes (UUID primary key)
- **entities**: Named entities extracted from memories
- **keywords**: Keywords with relevance scores
- **edges**: Relationships between memories (entity, temporal, interaction, semantic)
- **projections**: 3D coordinates for visualization

### Key Relationships

```
Memory (1) ----< (*) Entity
Memory (1) ----< (*) Keyword
Memory (1) ----< (*) Edge (as from_memory)
Memory (1) ----< (*) Edge (as to_memory)
Memory (1) ----  (1) Projection
```

### Important Indexes

- `ix_memories_created_at`: Fast temporal queries
- `ix_memories_metadata`: GIN index for JSONB queries
- `ix_entities_memory_id`: Entity lookup by memory
- `ix_edges_from_type`: Composite index for edge queries
- `ix_keywords_keyword`: Keyword search

## Production Considerations

### Connection Pooling

The application uses connection pooling with:
- Pool size: 5 connections
- Max overflow: 10 connections
- Pre-ping: Validates connections before use
- Recycle: Connections recycled after 1 hour

Configure via environment variables:
```bash
export DB_POOL_SIZE=10
export DB_MAX_OVERFLOW=20
export DB_POOL_RECYCLE=3600
```

### Backups

```bash
# Backup database
pg_dump -U memory_jar memory_jar > backup.sql

# Backup with compression
pg_dump -U memory_jar memory_jar | gzip > backup.sql.gz

# Restore from backup
psql -U memory_jar memory_jar < backup.sql
```

### Performance Monitoring

Enable SQL query logging:
```bash
export DB_ECHO=true
```

Monitor slow queries in PostgreSQL:
```sql
-- Enable query logging in postgresql.conf
log_min_duration_statement = 100  # Log queries > 100ms

-- View slow queries
SELECT * FROM pg_stat_statements ORDER BY mean_time DESC LIMIT 10;
```

## Next Steps

After database setup:

1. Verify with health check: `python scripts/check_db.py`
2. Load sample data: `python scripts/init_db.py --seed`
3. Run tests: `pytest tests/unit/test_db_models.py -v`
4. Review schema: Read `backend/db/README.md`
5. Start building API endpoints (Agent 6)

## Resources

- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Alembic Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Database README](backend/db/README.md)
