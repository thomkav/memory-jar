#!/usr/bin/env python3
"""
Setup script to download and verify all NLP models.

This script:
1. Downloads all required models
2. Verifies they are properly loaded
3. Runs basic health checks

Usage:
    python setup_models.py
"""
import sys
from pathlib import Path

# Add backend to Python path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main setup function."""
    logger.info("Starting NLP model setup...")

    try:
        # Import model loader
        from ingestion.models import get_model_loader

        loader = get_model_loader()

        # Download and load sentence-transformer model
        logger.info("Loading sentence-transformer model...")
        st_model = loader.get_sentence_transformer()
        logger.info(f"✓ Sentence-transformer loaded: {st_model}")

        # Download and load spaCy model
        logger.info("Loading spaCy model...")
        nlp = loader.get_spacy_nlp()
        logger.info(f"✓ spaCy model loaded: {nlp.meta['name']}")

        # Download and load sentiment model
        logger.info("Loading sentiment model...")
        sentiment = loader.get_sentiment_pipeline()
        logger.info(f"✓ Sentiment model loaded: {sentiment.model.name_or_path}")

        # Run basic health checks
        logger.info("\nRunning health checks...")

        # Test embedding generation
        logger.info("Testing embedding generation...")
        test_text = "This is a test sentence."
        embedding = st_model.encode(test_text)
        assert embedding.shape == (768,), f"Unexpected embedding shape: {embedding.shape}"
        logger.info(f"✓ Embedding generation works (768-dim)")

        # Test spaCy NER
        logger.info("Testing spaCy NER...")
        doc = nlp("Apple Inc. was founded by Steve Jobs.")
        entities = [(ent.text, ent.label_) for ent in doc.ents]
        logger.info(f"✓ spaCy NER works (found {len(entities)} entities)")

        # Test sentiment analysis
        logger.info("Testing sentiment analysis...")
        result = sentiment("This is great!")
        assert 'label' in result[0], "Sentiment result missing label"
        logger.info(f"✓ Sentiment analysis works (label: {result[0]['label']})")

        logger.info("\n" + "="*50)
        logger.info("All models loaded and verified successfully!")
        logger.info("="*50)

        return 0

    except Exception as e:
        logger.error(f"Model setup failed: {e}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
