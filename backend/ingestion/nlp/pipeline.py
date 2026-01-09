"""
NLP pipeline orchestrator that runs all processing layers sequentially.
"""
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import numpy as np

from .preprocessing import get_preprocessor
from .keyword_extraction import get_keyword_extractor
from .entity_extraction import get_entity_extractor
from .embeddings import get_embedding_generator
from .sentiment import get_sentiment_analyzer

logger = logging.getLogger(__name__)


@dataclass
class NLPResult:
    """
    Container for all NLP processing results.

    Matches the memory data model from the specification.
    """
    # Input
    raw_text: str

    # Preprocessing
    cleaned_text: str
    word_count: int

    # Layer 1: Text preprocessing
    # (already stored above)

    # Layer 2: Keyword extraction
    keywords: List[str]

    # Layer 3: Entity extraction
    entities: List[Dict[str, Any]]  # List of {text, type, start, end}

    # Layer 4: Embedding generation
    embedding: Optional[np.ndarray]  # 768-dim vector

    # Layer 5: Sentiment analysis
    sentiment: float  # -1 to 1
    sentiment_label: str  # positive, negative, neutral

    # Layer 6: Topic modeling (filled in later by batch process)
    topics: List[str]

    # Processing metadata
    processing_errors: List[str]
    processing_time_ms: float

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary, handling numpy arrays."""
        result = asdict(self)

        # Convert embedding to list for JSON serialization
        if self.embedding is not None:
            result['embedding'] = self.embedding.tolist()

        return result


class NLPPipeline:
    """
    Orchestrates all NLP processing layers.

    Sequential pipeline:
    1. Text preprocessing (cleaning, normalization)
    2. Keyword extraction (TF-IDF/RAKE)
    3. Entity extraction (spaCy NER)
    4. Embedding generation (sentence-transformers, 768-dim)
    5. Sentiment analysis
    6. Topic modeling (batch process, not per-memory)
    """

    def __init__(self):
        # Initialize all components (lazy loading)
        self.preprocessor = get_preprocessor()
        self.keyword_extractor = get_keyword_extractor()
        self.entity_extractor = get_entity_extractor()
        self.embedding_generator = get_embedding_generator()
        self.sentiment_analyzer = get_sentiment_analyzer()

    def process(
        self,
        text: str,
        skip_layers: Optional[List[str]] = None
    ) -> NLPResult:
        """
        Process text through all NLP layers.

        Args:
            text: Raw input text
            skip_layers: List of layer names to skip (for testing/debugging)
                       Options: 'keywords', 'entities', 'embedding', 'sentiment'

        Returns:
            NLPResult with all processing outputs
        """
        import time
        start_time = time.time()

        skip_layers = skip_layers or []
        errors = []

        # Initialize result
        result = NLPResult(
            raw_text=text,
            cleaned_text="",
            word_count=0,
            keywords=[],
            entities=[],
            embedding=None,
            sentiment=0.0,
            sentiment_label="neutral",
            topics=[],  # Filled by batch process later
            processing_errors=[],
            processing_time_ms=0.0
        )

        try:
            # Layer 1: Text preprocessing
            logger.debug("Layer 1: Text preprocessing")
            cleaned_text = self.preprocessor.preprocess(text)
            result.cleaned_text = cleaned_text
            result.word_count = self.preprocessor.get_word_count(cleaned_text)

            if not cleaned_text:
                errors.append("Text preprocessing resulted in empty text")
                result.processing_errors = errors
                result.processing_time_ms = (time.time() - start_time) * 1000
                return result

            # Layer 2: Keyword extraction
            if 'keywords' not in skip_layers:
                logger.debug("Layer 2: Keyword extraction")
                try:
                    keywords = self.keyword_extractor.extract_keywords(
                        cleaned_text,
                        top_n=10,
                        use_rake=True,
                        use_tfidf=True
                    )
                    result.keywords = keywords
                except Exception as e:
                    error_msg = f"Keyword extraction failed: {e}"
                    logger.error(error_msg)
                    errors.append(error_msg)

            # Layer 3: Entity extraction
            if 'entities' not in skip_layers:
                logger.debug("Layer 3: Entity extraction")
                try:
                    entities = self.entity_extractor.extract_entities_dict(cleaned_text)
                    result.entities = entities
                except Exception as e:
                    error_msg = f"Entity extraction failed: {e}"
                    logger.error(error_msg)
                    errors.append(error_msg)

            # Layer 4: Embedding generation
            if 'embedding' not in skip_layers:
                logger.debug("Layer 4: Embedding generation")
                try:
                    embedding = self.embedding_generator.generate_embedding(cleaned_text)
                    if embedding is None:
                        errors.append("Embedding generation returned None")
                    else:
                        result.embedding = embedding
                except Exception as e:
                    error_msg = f"Embedding generation failed: {e}"
                    logger.error(error_msg)
                    errors.append(error_msg)

            # Layer 5: Sentiment analysis
            if 'sentiment' not in skip_layers:
                logger.debug("Layer 5: Sentiment analysis")
                try:
                    sentiment_result = self.sentiment_analyzer.analyze(cleaned_text)
                    result.sentiment = sentiment_result['normalized_score']
                    result.sentiment_label = sentiment_result['label']
                except Exception as e:
                    error_msg = f"Sentiment analysis failed: {e}"
                    logger.error(error_msg)
                    errors.append(error_msg)

            # Layer 6: Topic modeling is done separately as a batch process
            # (see topic_modeling.py)

        except Exception as e:
            error_msg = f"Pipeline processing failed: {e}"
            logger.error(error_msg)
            errors.append(error_msg)

        finally:
            result.processing_errors = errors
            result.processing_time_ms = (time.time() - start_time) * 1000

            logger.info(
                f"NLP processing complete in {result.processing_time_ms:.2f}ms "
                f"({len(errors)} errors)"
            )

        return result

    def process_batch(
        self,
        texts: List[str],
        skip_layers: Optional[List[str]] = None
    ) -> List[NLPResult]:
        """
        Process multiple texts through the pipeline.

        More efficient for embeddings (uses batch processing).

        Args:
            texts: List of raw input texts
            skip_layers: List of layer names to skip

        Returns:
            List of NLPResult objects
        """
        if not texts:
            return []

        logger.info(f"Processing batch of {len(texts)} texts")

        # For now, process individually
        # TODO: Optimize by batching embedding generation
        results = []
        for text in texts:
            result = self.process(text, skip_layers=skip_layers)
            results.append(result)

        return results

    def validate_input(self, text: str) -> tuple[bool, str]:
        """
        Validate text input before processing.

        Args:
            text: Input text

        Returns:
            Tuple of (is_valid, error_message)
        """
        return self.preprocessor.validate(text, min_length=1)


# Global pipeline instance
_pipeline: Optional[NLPPipeline] = None


def get_nlp_pipeline() -> NLPPipeline:
    """Get or create the global NLP pipeline instance."""
    global _pipeline
    if _pipeline is None:
        _pipeline = NLPPipeline()
    return _pipeline
