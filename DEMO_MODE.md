# Memory Jar Demo Mode

Demo mode provides a rich, pre-populated dataset for demonstrating Memory Jar's capabilities without requiring users to create their own data. It features an interconnected narrative of a cyborg detective investigating sabotaged algae farms.

## Table of Contents

- [Overview](#overview)
- [The Story](#the-story)
- [Enabling Demo Mode](#enabling-demo-mode)
- [API Endpoints](#api-endpoints)
- [Interesting Queries to Try](#interesting-queries-to-try)
- [Data Characteristics](#data-characteristics)
- [Resetting Demo Data](#resetting-demo-data)

---

## Overview

Demo mode populates Memory Jar with ~150 fictional field notes spanning 90 days of a criminal investigation. The notes are:

- **Temporally distributed**: Clustered realistically across the investigation timeline
- **Richly interconnected**: Share entities (people, places, organizations, technologies)
- **Emotionally varied**: Range from analytical observations to personal reflections
- **Thematically coherent**: Follow a complete narrative arc from case opening to resolution

### What Gets Generated

- **150 memories**: Field notes from the investigation
- **~500-800 entities**: Named people, locations, organizations, technologies
- **~800-1200 keywords**: Extracted key terms and concepts
- **~2000-3000 edges**: Entity connections and temporal relationships
- **150 embeddings**: Semantic vectors in FAISS index
- **150 projections**: 3D UMAP coordinates for visualization

---

## The Story

### **Setting**

Near-future city with advanced biotechnology and widespread cybernetic enhancements. Industrial algae farming has become crucial for biofuels, pharmaceuticals, and food production.

### **Protagonist**

An unnamed cyborg detective with neural implants and synthetic enhancements. Enhanced perception and processing abilities make them an exceptional investigator, but at the cost of their humanity.

### **The Case**

A series of coordinated sabotage attacks on algae cultivation facilities. What begins as apparent eco-terrorism reveals deeper conspiracies involving corporate malfeasance, weaponized biotechnology, and ethical conflicts about progress.

### **Key Themes**

1. **Identity and Humanity**: What remains human when you're mostly machine?
2. **Means vs. Ends**: Can good intentions justify illegal actions?
3. **Corporate vs. Environmental Ethics**: Progress or preservation?
4. **Trust and Betrayal**: Moles, leaks, and hidden agendas
5. **Personal Sacrifice**: The cost of doing the right thing

### **Major Characters**

- **Cyborg Detective** (narrator) - Enhanced investigator struggling with identity
- **Dr. Kenji Tanaka** - Environmental activist, former corporate researcher
- **Dr. Eliza Park** - Tanaka's partner, brilliant biotech scientist
- **Chen Li** - Sector 7 facility manager, helpful witness
- **Agent Sarah Moss** - Federal investigator, distrustful of cyborgs
- **Marcus Webb** - Security guard, compromised insider
- **James Corrigan** - Corporate security chief with secrets
- **Detective Rivera** - Partner on biotech crimes task force
- **Dr. Reeves** - Medical specialist maintaining cyborg enhancements

### **Key Locations**

- **Sector 7 Algae Farm** - Primary crime scene
- **Meridian Farms** - Previous attack site
- **Nova Cultivation Center** - Third attack location
- **Deepwater Station** - Offshore classified facility
- **Industrial District 9** - Urban wasteland, operational base
- **Verdant Solutions warehouse** - Suspects' headquarters

### **Organizations**

- **Atlas BioCorp** - Biotech megacorporation, morally ambiguous
- **Verdant Solutions** - Environmental front company
- **Green Horizon Coalition** - International environmental consortium
- **Federal Biotech Crimes Task Force** - Government oversight

---

## Enabling Demo Mode

### Method 1: Environment Variable

Set the `DEMO_MODE` environment variable:

```bash
export DEMO_MODE=true
```

Or use the provided demo configuration:

```bash
cp .env.demo .env
```

### Method 2: API Endpoint

Initialize demo mode programmatically:

```bash
curl -X POST http://localhost:8000/api/demo/initialize
```

**Warning**: This will delete all existing data!

### Docker Compose

Demo mode is automatically enabled when using the demo configuration:

```bash
docker-compose --env-file .env.demo up
```

---

## API Endpoints

### POST `/api/demo/initialize`

Initialize demo mode with fresh data.

**Warning**: Deletes all existing data.

**Response**:
```json
{
  "status": "success",
  "message": "Demo initialized with 150 memories",
  "statistics": {
    "memories_created": 150,
    "entities_extracted": 547,
    "keywords_extracted": 892,
    "edges_created": 2341,
    "embeddings_added": 150,
    "projections_generated": 150,
    "processing_time_seconds": 45.23,
    "errors": []
  }
}
```

### POST `/api/demo/reset`

Reset demo data (clear and reinitialize).

**Response**: Same as initialize

### GET `/api/demo/status`

Get current demo mode status and statistics.

**Response**:
```json
{
  "status": "active",
  "statistics": {
    "is_demo_mode": true,
    "memories": 150,
    "entities": 547,
    "keywords": 892,
    "edges": 2341,
    "projections": 150,
    "embeddings": 150,
    "oldest_memory": "2025-10-11T06:23:00",
    "newest_memory": "2026-01-09T20:15:00",
    "metadata": {
      "title": "The Cyborg Detective: Algae Farm Sabotage",
      "protagonist": "Anonymous Cyborg Detective",
      "note_count": 150,
      "key_characters": [...],
      "key_locations": [...],
      "themes": [...]
    }
  }
}
```

### GET `/api/demo/health`

Check data integrity and completeness.

**Response**:
```json
{
  "healthy": true,
  "issues": [],
  "warnings": [],
  "counts": {
    "memories": 150,
    "embeddings": 150,
    "projections": 150,
    "edges": 2341,
    "entities": 547,
    "keywords": 892
  }
}
```

---

## Interesting Queries to Try

Demo mode is designed to showcase Memory Jar's retrieval and visualization capabilities. Try these searches:

### Entity-Based Queries

Explore interconnected characters and locations:

```
Search: "Tanaka"
Expected: Notes mentioning Dr. Kenji Tanaka throughout the investigation

Search: "Deepwater Station"
Expected: Notes about the offshore classified facility

Search: "Atlas BioCorp"
Expected: Corporate conspiracy and classified projects
```

### Thematic Queries

Discover notes by theme:

```
Search: "cyborg identity humanity"
Expected: Philosophical reflections on enhanced vs. human

Search: "environmental sabotage"
Expected: Investigation of eco-terrorism

Search: "neural implants degrading"
Expected: Personal struggle with technological enhancements

Search: "Green Horizon Coalition funding"
Expected: Money trail and conspiracy connections
```

### Temporal Clusters

Find notes from specific investigation phases:

```
Search: "case opens initial"
Expected: Early investigation notes (days 0-7)

Search: "breakthrough raid"
Expected: Climactic confrontation notes (days 22-34)

Search: "aftermath reflection surgery"
Expected: Post-case resolution notes (days 36-90)
```

### Emotional Range

Explore sentiment variety:

```
Search: "frustrated overwhelmed"
Expected: Negative sentiment notes about investigation challenges

Search: "breakthrough success"
Expected: Positive sentiment notes about progress

Search: "what am I still human"
Expected: Existential questioning, neutral-negative sentiment
```

### Technical Details

Discover specific investigative elements:

```
Search: "TK-47 solvent contamination"
Expected: Forensic evidence analysis

Search: "security footage encrypted communications"
Expected: Digital evidence gathering

Search: "bio-readouts cortisol deception"
Expected: Enhanced interrogation techniques
```

### Character Relationships

Map connections between people:

```
Search: "Chen Li Sector 7"
Expected: Primary witness interactions

Search: "Agent Moss federal task force"
Expected: Interagency cooperation and tension

Search: "Dr. Reeves surgery maintenance"
Expected: Medical support relationship
```

---

## Data Characteristics

### Temporal Distribution

Notes are realistically clustered:

- **Week 1 (Days 0-7)**: Dense activity (case opening)
- **Week 2-3 (Days 8-21)**: Regular investigation rhythm
- **Week 4 (Days 22-28)**: Breakthrough surge
- **Week 5-8 (Days 29-56)**: Closing in on suspects
- **Week 9+ (Days 57-90)**: Resolution and aftermath

### Entity Types

Entities span multiple categories:

- **PERSON**: Tanaka, Park, Chen Li, Marcus Webb, Agent Moss, Dr. Reeves, etc.
- **ORG**: Atlas BioCorp, Verdant Solutions, Green Horizon Coalition, etc.
- **GPE** (Geo-Political Entity): Sector 7, Industrial District 9, Riverside District, Deepwater Station
- **PRODUCT**: TK-47, neural implants, UMAP projections, bioreactors
- **TECHNOLOGY**: Neural interface, optical implants, bio-readouts, encryption

### Edge Distribution

Edges create a rich interconnected graph:

- **Entity edges** (~60%): Shared mentions of people, places, organizations
- **Temporal edges** (~40%): Time-based clustering within investigation phases

### Sentiment Distribution

Notes vary emotionally:

- **Negative** (~35%): Frustration, anxiety, existential doubt
- **Neutral** (~50%): Analytical observations, evidence documentation
- **Positive** (~15%): Breakthroughs, resolution, hope

---

## Resetting Demo Data

### When to Reset

Reset demo data when:

- Testing new features
- Demonstrating to new audiences
- Data becomes corrupted
- You want a clean slate

### Reset Methods

#### API

```bash
curl -X POST http://localhost:8000/api/demo/reset
```

#### Environment

Restart the application with `DEMO_MODE=true`:

```bash
docker-compose restart backend
```

#### Manual

Delete database and FAISS index, then reinitialize:

```bash
# Stop services
docker-compose down

# Remove volumes
docker volume rm memory-jar_postgres_data
rm -rf data/faiss_index/*

# Restart with demo mode
docker-compose --env-file .env.demo up
```

---

## Technical Details

### Processing Pipeline

Demo initialization follows the same pipeline as user-created memories:

1. **Create Memory**: Store raw text and timestamp
2. **NLP Processing**: Extract entities, keywords, sentiment
3. **Embedding Generation**: Create 768-dimensional semantic vectors
4. **FAISS Indexing**: Add embeddings for k-NN search
5. **Edge Creation**: Build entity and temporal connections
6. **UMAP Projection**: Generate 3D visualization coordinates

### Performance

Initialization typically takes 30-60 seconds:

- Memory creation: ~5 seconds
- NLP processing: ~20-30 seconds (CPU-dependent)
- Edge creation: ~5-10 seconds
- UMAP projection: ~5-10 seconds (corpus-dependent)

### Storage Requirements

Demo data requires approximately:

- **PostgreSQL**: ~5-10 MB (memories, entities, keywords, edges)
- **FAISS Index**: ~120 KB (150 × 768 × 4 bytes float32)
- **Total**: ~10 MB

---

## Troubleshooting

### Demo Mode Not Initializing

**Symptom**: API returns errors during initialization

**Solutions**:
1. Check database connectivity
2. Verify NLP models are downloaded (spaCy, sentence-transformers)
3. Review logs for specific errors
4. Ensure sufficient memory (minimum 4GB recommended)

### UMAP Projection Failed

**Symptom**: Projections not generated but other data exists

**Solutions**:
1. Install UMAP: `pip install umap-learn`
2. Verify minimum 10 memories exist
3. Check for sufficient memory (UMAP requires 2-4GB for 150 memories)
4. Review logs for scientific computing library errors

### Slow Initialization

**Symptom**: Initialization takes >2 minutes

**Solutions**:
1. Use GPU for sentence-transformers: Set `CUDA_VISIBLE_DEVICES`
2. Reduce NLP model size (use smaller spaCy model)
3. Increase CPU allocation in Docker
4. Check for I/O bottlenecks (slow disk)

### Memory Count Mismatch

**Symptom**: Health check shows count discrepancies

**Solutions**:
1. Run health check: `GET /api/demo/health`
2. Review specific issues reported
3. Reset demo data: `POST /api/demo/reset`
4. Check database and FAISS index consistency

---

## Contributing

Want to add more demo scenarios or improve the existing story?

1. Edit `backend/db/demo_fixtures.py`
2. Add notes following the existing structure
3. Maintain temporal clustering and entity richness
4. Test initialization: `POST /api/demo/initialize`
5. Verify health: `GET /api/demo/health`

### Creating Custom Demo Data

Follow these guidelines:

- **Note Count**: 100-200 for good visualization
- **Temporal Span**: 60-120 days for realistic clustering
- **Entity Overlap**: 30-50% of notes should share entities
- **Sentiment Variety**: Mix positive, negative, neutral
- **Word Count**: 30-200 words per note
- **Thematic Coherence**: Tell a compelling story

---

## License

Demo mode data is fictional and provided under the same license as Memory Jar. All characters, organizations, and events are entirely fictitious.
