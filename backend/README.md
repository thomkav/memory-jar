# Memory Jar Backend - NLP Pipeline

This is the NLP processing pipeline for the Memory Jar project. It transforms raw text into rich, multi-dimensional memory nodes with semantic embeddings, extracted entities, keywords, and sentiment.

## Architecture

The NLP pipeline consists of 6 sequential layers:

1. **Text Preprocessing** - Clean and normalize input text
2. **Keyword Extraction** - Extract important keywords using TF-IDF and RAKE
3. **Entity Extraction** - Identify named entities using spaCy NER
4. **Embedding Generation** - Generate 768-dim semantic embeddings using sentence-transformers
5. **Sentiment Analysis** - Analyze sentiment (-1 to 1 scale)
6. **Topic Modeling** - Discover latent topics (batch process)

## Setup

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Download NLP Models

Models are automatically downloaded on first use:
- `sentence-transformers/all-MiniLM-L6-v2` (768-dim embeddings)
- `en_core_web_sm` (spaCy NER)
- `cardiffnlp/twitter-roberta-base-sentiment-latest` (sentiment)

To preload all models:

```python
from ingestion.models import preload_models
preload_models()
```

## Usage

### Basic Pipeline Usage

```python
from ingestion.nlp.pipeline import get_nlp_pipeline

pipeline = get_nlp_pipeline()
result = pipeline.process("Your text here")

print(f"Keywords: {result.keywords}")
print(f"Entities: {result.entities}")
print(f"Sentiment: {result.sentiment}")
print(f"Embedding shape: {result.embedding.shape}")
```

### Async Processing with Celery

Start Redis:
```bash
docker run -d -p 6379:6379 redis
```

Start Celery worker:
```bash
celery -A ingestion.celery_config worker --loglevel=info -Q nlp_processing
```

Submit async task:
```python
from ingestion.tasks import process_memory_nlp

task = process_memory_nlp.delay(
    memory_id="uuid-here",
    text="Your text here"
)

result = task.get()  # Wait for completion
```

### Topic Modeling (Batch Process)

```bash
python scripts/run_topic_modeling.py --num-topics 10 --min-memories 20
```

## Testing

Run all tests:
```bash
pytest
```

Run specific test file:
```bash
pytest tests/nlp/test_pipeline.py
```

Run with coverage:
```bash
pytest --cov=ingestion --cov-report=html
```

## Components

### Text Preprocessing (`nlp/preprocessing.py`)
- HTML tag removal
- URL handling
- Whitespace normalization
- Unicode normalization
- Smart quote/dash conversion

### Keyword Extraction (`nlp/keyword_extraction.py`)
- RAKE algorithm for phrase extraction
- TF-IDF for corpus-based keyword ranking
- Hybrid approach combining both methods

### Entity Extraction (`nlp/entity_extraction.py`)
- spaCy NER for named entity recognition
- Supports: PERSON, ORG, GPE, LOC, DATE, TIME, EVENT, etc.
- Configurable entity type filtering

### Embedding Generation (`nlp/embeddings.py`)
- sentence-transformers with all-MiniLM-L6-v2
- 768-dimensional semantic vectors
- Batch processing support
- Cosine similarity computation

### Sentiment Analysis (`nlp/sentiment.py`)
- RoBERTa-based sentiment classification
- Normalized score: -1 (negative) to 1 (positive)
- Confidence scores included

### Topic Modeling (`nlp/topic_modeling.py`)
- LDA (Latent Dirichlet Allocation)
- Discovers latent topics in corpus
- Assigns topic probabilities to documents
- Human-readable topic labels

## Performance

Target performance metrics:
- Memory ingestion: < 200ms (immediate response)
- Background NLP processing: < 5 seconds
- Retrieval: < 100ms

## Error Handling

The pipeline includes:
- Automatic retry logic for transient errors
- Error capture in `NLPResult.processing_errors`
- Graceful degradation (missing entities/keywords won't fail embedding)
- Celery task retry with exponential backoff

## Configuration

Model paths and cache directories are configured in `models/model_config.py`.

Celery settings are in `celery_config.py`.

## Directory Structure

```
backend/
├── ingestion/
│   ├── models/
│   │   └── model_config.py      # Model loading and configuration
│   ├── nlp/
│   │   ├── preprocessing.py      # Text cleaning
│   │   ├── keyword_extraction.py # TF-IDF and RAKE
│   │   ├── entity_extraction.py  # spaCy NER
│   │   ├── embeddings.py         # sentence-transformers
│   │   ├── sentiment.py          # Sentiment analysis
│   │   ├── topic_modeling.py     # LDA topic modeling
│   │   └── pipeline.py           # Pipeline orchestrator
│   ├── celery_config.py          # Celery configuration
│   └── tasks.py                  # Async Celery tasks
├── scripts/
│   └── run_topic_modeling.py     # Batch topic modeling script
├── tests/
│   └── nlp/                      # Unit tests
├── requirements.txt
└── README.md
```

## Next Steps

This NLP pipeline is ready to be integrated with:
- Database models (Agent 2)
- FAISS vector index (Agent 4)
- REST API endpoints (Agent 6)

See `openspec/changes/add-memory-jar-core/tasks.md` for the complete task breakdown.
