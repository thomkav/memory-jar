"""
Unit tests for keyword extraction module.
"""
import pytest
from ingestion.nlp.keyword_extraction import KeywordExtractor, get_keyword_extractor


class TestKeywordExtractor:
    """Test cases for KeywordExtractor."""

    def setup_method(self):
        """Set up test fixtures."""
        self.extractor = KeywordExtractor()

    def test_extract_rake_keywords(self):
        """Test RAKE keyword extraction."""
        text = "Machine learning and artificial intelligence are transforming natural language processing."
        keywords = self.extractor.extract_rake_keywords(text, top_n=5)

        assert len(keywords) > 0
        assert all(isinstance(kw, tuple) and len(kw) == 2 for kw in keywords)
        assert all(isinstance(kw[0], str) and isinstance(kw[1], float) for kw in keywords)

        # Check that scores are in descending order
        scores = [score for _, score in keywords]
        assert scores == sorted(scores, reverse=True)

    def test_extract_rake_keywords_empty_text(self):
        """Test RAKE with empty text."""
        keywords = self.extractor.extract_rake_keywords("", top_n=5)
        assert keywords == []

    def test_extract_tfidf_keywords_insufficient_corpus(self):
        """Test TF-IDF with insufficient corpus."""
        # First document - corpus too small
        keywords = self.extractor.extract_tfidf_keywords("Hello world", top_n=5)
        assert keywords == []

    def test_extract_tfidf_keywords_with_corpus(self):
        """Test TF-IDF with sufficient corpus."""
        # Add documents to corpus
        texts = [
            "Machine learning is a subset of artificial intelligence",
            "Natural language processing uses machine learning techniques",
            "Deep learning is a branch of machine learning"
        ]

        for text in texts:
            self.extractor.extract_tfidf_keywords(text, top_n=5, update_corpus=True)

        # Now corpus is large enough
        keywords = self.extractor.extract_tfidf_keywords(
            "Machine learning algorithms",
            top_n=5,
            update_corpus=False
        )

        assert len(keywords) > 0
        assert all(isinstance(kw, tuple) and len(kw) == 2 for kw in keywords)

    def test_extract_keywords_combined(self):
        """Test combined keyword extraction (RAKE + TF-IDF)."""
        text = "Natural language processing and machine learning are key technologies in AI."
        keywords = self.extractor.extract_keywords(text, top_n=5)

        assert len(keywords) > 0
        assert len(keywords) <= 5
        assert all(isinstance(kw, str) for kw in keywords)

        # Keywords should be lowercase
        assert all(kw == kw.lower() for kw in keywords)

    def test_extract_keywords_deduplication(self):
        """Test that combined extraction deduplicates keywords."""
        text = "Machine learning and machine learning algorithms are important."
        keywords = self.extractor.extract_keywords(text, top_n=10)

        # Check no duplicates
        assert len(keywords) == len(set(keywords))

    def test_extract_keywords_rake_only(self):
        """Test keyword extraction with only RAKE."""
        text = "Python programming language for data science."
        keywords = self.extractor.extract_keywords(text, top_n=5, use_rake=True, use_tfidf=False)

        assert len(keywords) > 0
        assert all(isinstance(kw, str) for kw in keywords)

    def test_extract_keywords_empty_text(self):
        """Test keyword extraction with empty text."""
        keywords = self.extractor.extract_keywords("", top_n=5)
        assert keywords == []

    def test_update_corpus(self):
        """Test corpus update functionality."""
        initial_size = len(self.extractor.corpus)

        texts = ["Document one", "Document two", "Document three"]
        self.extractor.update_corpus(texts)

        assert len(self.extractor.corpus) == initial_size + 3
        assert self.extractor.tfidf_fitted

    def test_reset_corpus(self):
        """Test corpus reset."""
        self.extractor.update_corpus(["Doc 1", "Doc 2"])
        assert len(self.extractor.corpus) > 0

        self.extractor.reset_corpus()
        assert len(self.extractor.corpus) == 0
        assert not self.extractor.tfidf_fitted

    def test_get_keyword_extractor_singleton(self):
        """Test that get_keyword_extractor returns a singleton."""
        e1 = get_keyword_extractor()
        e2 = get_keyword_extractor()
        assert e1 is e2
