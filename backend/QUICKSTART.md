# Quick Start Guide - Memory Jar NLP Pipeline

Get the NLP pipeline up and running in 5 minutes.

## Prerequisites

- Python 3.9+
- pip
- Redis (for async tasks)

## Step 1: Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

This will install:
- sentence-transformers (embeddings)
- spaCy (entity extraction)
- transformers (sentiment)
- scikit-learn (TF-IDF)
- gensim (topic modeling)
- celery (async tasks)
- pytest (testing)

## Step 2: Download NLP Models

```bash
python scripts/setup_models.py
```

This will:
- Download sentence-transformers model (~90MB)
- Download spaCy model (~12MB)
- Download sentiment model (~500MB)
- Verify all models are working

**Note**: First run may take 5-10 minutes to download models.

## Step 3: Test the Pipeline

Run the test suite:

```bash
pytest tests/nlp/ -v
```

You should see all tests passing:
```
tests/nlp/test_preprocessing.py ✓✓✓✓✓✓✓✓✓✓✓✓✓✓✓
tests/nlp/test_keyword_extraction.py ✓✓✓✓✓✓✓✓✓✓✓
tests/nlp/test_embeddings.py ✓✓✓✓✓✓✓✓✓✓✓✓✓
tests/nlp/test_pipeline.py ✓✓✓✓✓✓✓✓✓✓✓✓✓✓✓✓

55 passed in ~30s
```

## Step 4: Try the Pipeline

Create a simple test script:

```python
# test_nlp.py
from ingestion.nlp.pipeline import get_nlp_pipeline

# Get the pipeline
pipeline = get_nlp_pipeline()

# Process some text
text = """
Apple Inc. was founded by Steve Jobs in Cupertino, California.
The company revolutionized personal computing with products like
the Macintosh, iPhone, and iPad.
"""

result = pipeline.process(text)

# Print results
print(f"Word count: {result.word_count}")
print(f"Keywords: {result.keywords}")
print(f"Entities: {[e['text'] for e in result.entities]}")
print(f"Sentiment: {result.sentiment:.2f} ({result.sentiment_label})")
print(f"Embedding shape: {result.embedding.shape}")
print(f"Processing time: {result.processing_time_ms:.2f}ms")
```

Run it:
```bash
python test_nlp.py
```

Expected output:
```
Word count: 24
Keywords: ['apple inc', 'steve jobs', 'personal computing', 'cupertino', 'california']
Entities: ['Apple Inc.', 'Steve Jobs', 'Cupertino', 'California']
Sentiment: 0.45 (positive)
Embedding shape: (768,)
Processing time: 142.35ms
```

## Step 5: Set Up Async Processing (Optional)

For production use with background processing:

### Start Redis

```bash
docker run -d -p 6379:6379 redis
```

Or if you have Redis installed locally:
```bash
redis-server
```

### Start Celery Worker

```bash
celery -A ingestion.celery_config worker \
  --loglevel=info \
  -Q nlp_processing
```

### Submit Async Tasks

```python
from ingestion.tasks import process_memory_nlp

# Submit task
task = process_memory_nlp.delay(
    memory_id="test-123",
    text="Your text here"
)

# Get result (blocks until complete)
result = task.get()
print(result)
```

## Step 6: Run Topic Modeling

When you have enough memories (10+):

```bash
python scripts/run_topic_modeling.py --num-topics 5
```

This will:
- Train LDA model on your corpus
- Discover latent topics
- Assign topics to each memory
- Display topic labels

## Common Operations

### Check Pipeline Health

```python
from ingestion.nlp.pipeline import get_nlp_pipeline

pipeline = get_nlp_pipeline()
is_valid, error = pipeline.validate_input("Test text")
print(f"Valid: {is_valid}")
```

### Process Multiple Texts

```python
texts = ["Text 1", "Text 2", "Text 3"]
results = pipeline.process_batch(texts)

for i, result in enumerate(results):
    print(f"Text {i+1}: {len(result.keywords)} keywords")
```

### Extract Only Entities

```python
from ingestion.nlp.entity_extraction import get_entity_extractor

extractor = get_entity_extractor()
entities = extractor.extract_entities_dict("Apple Inc. in Cupertino")
print(entities)
```

### Generate Embeddings

```python
from ingestion.nlp.embeddings import get_embedding_generator

generator = get_embedding_generator()
embedding = generator.generate_embedding("Your text")
print(f"Shape: {embedding.shape}")
```

### Compute Similarity

```python
text1 = "Machine learning and AI"
text2 = "Artificial intelligence and ML"

emb1 = generator.generate_embedding(text1)
emb2 = generator.generate_embedding(text2)

similarity = generator.compute_similarity(emb1, emb2)
print(f"Similarity: {similarity:.3f}")  # Should be high (>0.8)
```

## Troubleshooting

### Models not downloading?

Check your internet connection and try:
```bash
python -c "from ingestion.models import preload_models; preload_models()"
```

### Tests failing?

Make sure models are downloaded first:
```bash
python scripts/setup_models.py
```

### Celery worker not starting?

Check Redis is running:
```bash
redis-cli ping
```

Should return: `PONG`

### Out of memory?

Models require ~1.5GB RAM. On low-memory systems, process one text at a time:
```python
# Don't do batch processing
result = pipeline.process(text)
```

## Performance Tips

1. **Preload models at startup**: Avoids lazy loading delays
   ```python
   from ingestion.models import preload_models
   preload_models()
   ```

2. **Use batch processing**: Much faster for multiple texts
   ```python
   results = pipeline.process_batch(texts)
   ```

3. **Skip unnecessary layers**: For testing or if you don't need all features
   ```python
   result = pipeline.process(text, skip_layers=['sentiment', 'keywords'])
   ```

4. **Cache TF-IDF corpus**: Update corpus periodically, not on every text
   ```python
   from ingestion.nlp.keyword_extraction import get_keyword_extractor
   extractor = get_keyword_extractor()
   extractor.update_corpus(all_texts)  # Do this once
   ```

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Check [NLP_AGENT_IMPLEMENTATION.md](NLP_AGENT_IMPLEMENTATION.md) for implementation details
- Review the test files in `tests/nlp/` for more usage examples
- Integrate with the Database Agent (Agent 2) for persistence
- Integrate with the Graph Agent (Agent 4) for FAISS indexing

## Need Help?

- Check the code comments - all functions are documented
- Run `pytest tests/nlp/ -v` to verify everything works
- Look at test files for usage examples
- Read the specification: `openspec/changes/add-memory-jar-core/spec.md`
