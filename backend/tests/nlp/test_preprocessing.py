"""
Unit tests for text preprocessing module.
"""
import pytest
from ingestion.nlp.preprocessing import TextPreprocessor, get_preprocessor


class TestTextPreprocessor:
    """Test cases for TextPreprocessor."""

    def setup_method(self):
        """Set up test fixtures."""
        self.preprocessor = TextPreprocessor()

    def test_clean_basic_text(self):
        """Test basic text cleaning."""
        text = "  Hello   world!  "
        cleaned = self.preprocessor.clean(text)
        assert cleaned == "Hello world!"

    def test_clean_html_tags(self):
        """Test HTML tag removal."""
        text = "<p>Hello <strong>world</strong>!</p>"
        cleaned = self.preprocessor.clean(text)
        assert cleaned == "Hello world!"
        assert "<" not in cleaned

    def test_clean_markdown_links(self):
        """Test markdown link conversion."""
        text = "Check out [this link](https://example.com)"
        cleaned = self.preprocessor.clean(text)
        assert cleaned == "Check out this link"
        assert "https://" not in cleaned

    def test_clean_urls(self):
        """Test URL handling."""
        text = "Visit https://example.com for more info"

        # With URL removal (default)
        cleaned = self.preprocessor.clean(text, preserve_urls=False)
        assert "https://example.com" not in cleaned
        assert "[URL]" in cleaned

        # With URL preservation
        cleaned = self.preprocessor.clean(text, preserve_urls=True)
        assert "https://example.com" in cleaned

    def test_clean_multiple_spaces(self):
        """Test multiple space normalization."""
        text = "Hello    world    !"
        cleaned = self.preprocessor.clean(text)
        assert "    " not in cleaned
        assert cleaned == "Hello world !"

    def test_clean_multiple_newlines(self):
        """Test newline normalization."""
        text = "Line 1\n\n\n\nLine 2"
        cleaned = self.preprocessor.clean(text)
        assert "\n\n\n" not in cleaned
        assert cleaned == "Line 1\n\nLine 2"

    def test_normalize_smart_quotes(self):
        """Test smart quote normalization."""
        text = ""Hello" and 'world'"
        normalized = self.preprocessor.normalize(text)
        assert """ not in normalized
        assert "'" not in normalized
        assert '"' in normalized
        assert "'" in normalized

    def test_normalize_dashes(self):
        """Test dash normalization."""
        text = "Hello—world and hello–world"
        normalized = self.preprocessor.normalize(text)
        assert "—" not in normalized
        assert "–" not in normalized
        assert "-" in normalized

    def test_normalize_ellipsis(self):
        """Test ellipsis normalization."""
        text = "Wait… for it"
        normalized = self.preprocessor.normalize(text)
        assert "…" not in normalized
        assert "..." in normalized

    def test_preprocess_full_pipeline(self):
        """Test full preprocessing pipeline."""
        text = "  <p>Check out [this link](https://example.com)…</p>  "
        processed = self.preprocessor.preprocess(text)

        assert "<p>" not in processed
        assert "https://" not in processed
        assert "…" not in processed
        assert "..." in processed

    def test_preprocess_empty_text(self):
        """Test preprocessing empty text."""
        assert self.preprocessor.preprocess("") == ""
        assert self.preprocessor.preprocess("   ") == ""
        assert self.preprocessor.preprocess(None) == ""

    def test_get_word_count(self):
        """Test word counting."""
        assert self.preprocessor.get_word_count("Hello world") == 2
        assert self.preprocessor.get_word_count("One") == 1
        assert self.preprocessor.get_word_count("") == 0
        assert self.preprocessor.get_word_count("Word1 Word2 Word3") == 3

    def test_validate_valid_text(self):
        """Test validation of valid text."""
        is_valid, error = self.preprocessor.validate("Hello world")
        assert is_valid
        assert error == ""

    def test_validate_empty_text(self):
        """Test validation of empty text."""
        is_valid, error = self.preprocessor.validate("")
        assert not is_valid
        assert "non-empty" in error.lower()

    def test_validate_whitespace_only(self):
        """Test validation of whitespace-only text."""
        is_valid, error = self.preprocessor.validate("   ")
        assert not is_valid
        assert "empty" in error.lower()

    def test_validate_min_length(self):
        """Test validation with minimum length."""
        is_valid, error = self.preprocessor.validate("Hi", min_length=3)
        assert not is_valid
        assert "at least 3" in error

    def test_validate_max_length(self):
        """Test validation with maximum length."""
        text = " ".join(["word"] * 20)
        is_valid, error = self.preprocessor.validate(text, max_length=10)
        assert not is_valid
        assert "not exceed 10" in error

    def test_get_preprocessor_singleton(self):
        """Test that get_preprocessor returns a singleton."""
        p1 = get_preprocessor()
        p2 = get_preprocessor()
        assert p1 is p2
