"""
Sentiment analysis module using transformers.
"""
import logging
from typing import Optional, Dict
from backend.ingestion.models.model_config import get_model_loader

logger = logging.getLogger(__name__)


class SentimentAnalyzer:
    """
    Analyze sentiment of text using a pre-trained transformer model.

    Uses cardiffnlp/twitter-roberta-base-sentiment-latest which provides
    sentiment scores: NEGATIVE, NEUTRAL, POSITIVE
    """

    def __init__(self):
        self.pipeline = None

    def _ensure_model_loaded(self):
        """Lazy load sentiment analysis pipeline."""
        if self.pipeline is None:
            loader = get_model_loader()
            self.pipeline = loader.get_sentiment_pipeline()

    def analyze(self, text: str) -> Dict[str, float]:
        """
        Analyze sentiment of text.

        Args:
            text: Input text

        Returns:
            Dictionary with sentiment scores:
            {
                'label': 'positive' | 'negative' | 'neutral',
                'score': float (0-1, confidence of the label),
                'normalized_score': float (-1 to 1, for easy comparison)
            }
        """
        if not text or not text.strip():
            logger.warning("Cannot analyze sentiment of empty text")
            return {
                'label': 'neutral',
                'score': 0.0,
                'normalized_score': 0.0
            }

        try:
            self._ensure_model_loaded()

            # Truncate very long texts (model has max length)
            max_length = 512
            if len(text) > max_length * 4:  # Rough character estimate
                text = text[:max_length * 4]

            # Run sentiment analysis
            result = self.pipeline(text)[0]

            # Get label and score
            label = result['label'].lower()
            score = result['score']

            # Normalize to -1 (negative) to 1 (positive) scale
            normalized_score = self._normalize_score(label, score)

            return {
                'label': label,
                'score': score,
                'normalized_score': normalized_score
            }

        except Exception as e:
            logger.error(f"Error in sentiment analysis: {e}")
            return {
                'label': 'neutral',
                'score': 0.0,
                'normalized_score': 0.0
            }

    def _normalize_score(self, label: str, confidence: float) -> float:
        """
        Normalize sentiment to -1 to 1 scale.

        Args:
            label: Sentiment label (positive, negative, neutral)
            confidence: Confidence score (0-1)

        Returns:
            Normalized score: -1 (very negative) to 1 (very positive)
        """
        if label == 'positive':
            # Positive sentiment: map to 0 to 1
            return confidence
        elif label == 'negative':
            # Negative sentiment: map to -1 to 0
            return -confidence
        else:  # neutral
            # Neutral sentiment: close to 0
            return 0.0

    def get_sentiment_score(self, text: str) -> float:
        """
        Get normalized sentiment score (-1 to 1).

        Convenience method that returns just the score.

        Args:
            text: Input text

        Returns:
            Sentiment score from -1 (negative) to 1 (positive)
        """
        result = self.analyze(text)
        return result['normalized_score']

    def is_positive(self, text: str, threshold: float = 0.3) -> bool:
        """
        Check if text has positive sentiment.

        Args:
            text: Input text
            threshold: Minimum score to consider positive (default 0.3)

        Returns:
            True if sentiment is positive above threshold
        """
        score = self.get_sentiment_score(text)
        return score >= threshold

    def is_negative(self, text: str, threshold: float = -0.3) -> bool:
        """
        Check if text has negative sentiment.

        Args:
            text: Input text
            threshold: Maximum score to consider negative (default -0.3)

        Returns:
            True if sentiment is negative below threshold
        """
        score = self.get_sentiment_score(text)
        return score <= threshold

    def is_neutral(self, text: str, threshold: float = 0.3) -> bool:
        """
        Check if text has neutral sentiment.

        Args:
            text: Input text
            threshold: Max absolute score to consider neutral (default 0.3)

        Returns:
            True if sentiment is neutral (close to 0)
        """
        score = self.get_sentiment_score(text)
        return abs(score) < threshold


# Global analyzer instance
_analyzer: Optional[SentimentAnalyzer] = None


def get_sentiment_analyzer() -> SentimentAnalyzer:
    """Get or create the global sentiment analyzer instance."""
    global _analyzer
    if _analyzer is None:
        _analyzer = SentimentAnalyzer()
    return _analyzer
