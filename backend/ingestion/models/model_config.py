"""
Model configuration and initialization for NLP pipeline.
"""
import os
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# Model paths
MODEL_DIR = Path(__file__).parent / "cached_models"
MODEL_DIR.mkdir(exist_ok=True)

# Model names
SENTENCE_TRANSFORMER_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
SPACY_MODEL = "en_core_web_sm"
SENTIMENT_MODEL = "cardiffnlp/twitter-roberta-base-sentiment-latest"

# Model cache paths
SENTENCE_TRANSFORMER_CACHE = MODEL_DIR / "sentence-transformers"
SPACY_CACHE = MODEL_DIR / "spacy"
SENTIMENT_CACHE = MODEL_DIR / "sentiment"


class ModelLoader:
    """Centralized model loading with caching and error handling."""

    def __init__(self):
        self._sentence_transformer = None
        self._spacy_nlp = None
        self._sentiment_pipeline = None

    def get_sentence_transformer(self):
        """Load sentence-transformer model (all-MiniLM-L6-v2, 768-dim)."""
        if self._sentence_transformer is None:
            try:
                from sentence_transformers import SentenceTransformer

                logger.info(f"Loading sentence-transformer model: {SENTENCE_TRANSFORMER_MODEL}")
                self._sentence_transformer = SentenceTransformer(
                    SENTENCE_TRANSFORMER_MODEL,
                    cache_folder=str(SENTENCE_TRANSFORMER_CACHE)
                )
                logger.info("Sentence-transformer model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load sentence-transformer model: {e}")
                raise

        return self._sentence_transformer

    def get_spacy_nlp(self):
        """Load spaCy NER model."""
        if self._spacy_nlp is None:
            try:
                import spacy

                logger.info(f"Loading spaCy model: {SPACY_MODEL}")
                # Try to load the model
                try:
                    self._spacy_nlp = spacy.load(SPACY_MODEL)
                except OSError:
                    # Model not downloaded, download it
                    logger.info(f"spaCy model not found, downloading: {SPACY_MODEL}")
                    os.system(f"python -m spacy download {SPACY_MODEL}")
                    self._spacy_nlp = spacy.load(SPACY_MODEL)

                logger.info("spaCy model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load spaCy model: {e}")
                raise

        return self._spacy_nlp

    def get_sentiment_pipeline(self):
        """Load sentiment analysis pipeline."""
        if self._sentiment_pipeline is None:
            try:
                from transformers import pipeline

                logger.info(f"Loading sentiment model: {SENTIMENT_MODEL}")
                self._sentiment_pipeline = pipeline(
                    "sentiment-analysis",
                    model=SENTIMENT_MODEL,
                    tokenizer=SENTIMENT_MODEL,
                    max_length=512,
                    truncation=True,
                    cache_dir=str(SENTIMENT_CACHE)
                )
                logger.info("Sentiment model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load sentiment model: {e}")
                raise

        return self._sentiment_pipeline

    def preload_all_models(self):
        """Preload all models at startup to avoid lazy loading delays."""
        logger.info("Preloading all NLP models...")
        self.get_sentence_transformer()
        self.get_spacy_nlp()
        self.get_sentiment_pipeline()
        logger.info("All NLP models preloaded successfully")


# Global model loader instance
_model_loader: Optional[ModelLoader] = None


def get_model_loader() -> ModelLoader:
    """Get or create the global model loader instance."""
    global _model_loader
    if _model_loader is None:
        _model_loader = ModelLoader()
    return _model_loader


def preload_models():
    """Preload all models at application startup."""
    loader = get_model_loader()
    loader.preload_all_models()
