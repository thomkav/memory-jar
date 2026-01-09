"""
Text preprocessing module for cleaning and normalizing input text.
"""
import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class TextPreprocessor:
    """
    Handles text cleaning and normalization for memory ingestion.

    Performs:
    - Whitespace normalization
    - HTML/markdown cleanup
    - Special character handling
    - Unicode normalization
    """

    def __init__(self):
        # Patterns for cleaning
        self.url_pattern = re.compile(
            r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        )
        self.html_tag_pattern = re.compile(r'<[^>]+>')
        self.markdown_link_pattern = re.compile(r'\[([^\]]+)\]\([^\)]+\)')
        self.multiple_spaces_pattern = re.compile(r'\s+')
        self.multiple_newlines_pattern = re.compile(r'\n\s*\n+')

    def clean(self, text: str, preserve_urls: bool = False) -> str:
        """
        Clean and normalize text.

        Args:
            text: Raw input text
            preserve_urls: If True, keep URLs; if False, remove them

        Returns:
            Cleaned text
        """
        if not text or not isinstance(text, str):
            return ""

        # Unicode normalization
        text = text.encode('utf-8', errors='ignore').decode('utf-8')

        # Remove HTML tags
        text = self.html_tag_pattern.sub('', text)

        # Convert markdown links to just the link text
        text = self.markdown_link_pattern.sub(r'\1', text)

        # Handle URLs
        if not preserve_urls:
            text = self.url_pattern.sub('[URL]', text)

        # Normalize whitespace
        text = self.multiple_newlines_pattern.sub('\n\n', text)
        text = self.multiple_spaces_pattern.sub(' ', text)

        # Strip leading/trailing whitespace
        text = text.strip()

        return text

    def normalize(self, text: str) -> str:
        """
        Normalize text while preserving semantic content.

        Args:
            text: Input text

        Returns:
            Normalized text
        """
        if not text:
            return ""

        # Apply basic cleaning
        text = self.clean(text)

        # Additional normalization
        # Replace smart quotes with regular quotes
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace(''', "'").replace(''', "'")

        # Replace em/en dashes with regular dashes
        text = text.replace('—', '-').replace('–', '-')

        # Replace ellipsis
        text = text.replace('…', '...')

        return text

    def preprocess(self, text: str, preserve_urls: bool = False) -> str:
        """
        Full preprocessing pipeline: clean and normalize.

        Args:
            text: Raw input text
            preserve_urls: Whether to preserve URLs

        Returns:
            Preprocessed text ready for NLP analysis
        """
        try:
            cleaned = self.clean(text, preserve_urls=preserve_urls)
            normalized = self.normalize(cleaned)

            if not normalized:
                logger.warning("Preprocessing resulted in empty text")

            return normalized

        except Exception as e:
            logger.error(f"Error in text preprocessing: {e}")
            # Return original text if preprocessing fails
            return text.strip() if text else ""

    def get_word_count(self, text: str) -> int:
        """
        Count words in text.

        Args:
            text: Input text

        Returns:
            Number of words
        """
        if not text:
            return 0
        return len(text.split())

    def validate(self, text: str, min_length: int = 1, max_length: Optional[int] = None) -> tuple[bool, str]:
        """
        Validate text input.

        Args:
            text: Input text
            min_length: Minimum word count
            max_length: Maximum word count (optional)

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not text or not isinstance(text, str):
            return False, "Text must be a non-empty string"

        cleaned = self.clean(text)
        if not cleaned:
            return False, "Text is empty or whitespace-only"

        word_count = self.get_word_count(cleaned)

        if word_count < min_length:
            return False, f"Text must contain at least {min_length} word(s)"

        if max_length and word_count > max_length:
            return False, f"Text must not exceed {max_length} words"

        return True, ""


# Global preprocessor instance
_preprocessor: Optional[TextPreprocessor] = None


def get_preprocessor() -> TextPreprocessor:
    """Get or create the global text preprocessor instance."""
    global _preprocessor
    if _preprocessor is None:
        _preprocessor = TextPreprocessor()
    return _preprocessor
