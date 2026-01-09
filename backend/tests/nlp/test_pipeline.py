"""
Unit tests for NLP pipeline orchestrator.
"""
import pytest
from ingestion.nlp.pipeline import NLPPipeline, NLPResult, get_nlp_pipeline


class TestNLPPipeline:
    """Test cases for NLPPipeline."""

    def setup_method(self):
        """Set up test fixtures."""
        self.pipeline = NLPPipeline()

    def test_process_basic_text(self):
        """Test processing basic text through pipeline."""
        text = "Machine learning is transforming natural language processing."
        result = self.pipeline.process(text)

        assert isinstance(result, NLPResult)
        assert result.raw_text == text
        assert result.cleaned_text
        assert result.word_count > 0
        assert len(result.keywords) > 0
        assert result.embedding is not None
        assert result.embedding.shape == (768,)
        assert -1 <= result.sentiment <= 1
        assert result.sentiment_label in ['positive', 'negative', 'neutral']

    def test_process_with_entities(self):
        """Test that entity extraction works in pipeline."""
        text = "Apple Inc. was founded by Steve Jobs in Cupertino, California."
        result = self.pipeline.process(text)

        assert len(result.entities) > 0
        # Should extract at least organization and person
        entity_types = [e['type'] for e in result.entities]
        assert 'ORG' in entity_types or 'PERSON' in entity_types

    def test_process_skip_keywords(self):
        """Test pipeline with keywords layer skipped."""
        text = "Test sentence for pipeline"
        result = self.pipeline.process(text, skip_layers=['keywords'])

        assert len(result.keywords) == 0
        assert result.embedding is not None  # Other layers still run

    def test_process_skip_embedding(self):
        """Test pipeline with embedding layer skipped."""
        text = "Test sentence for pipeline"
        result = self.pipeline.process(text, skip_layers=['embedding'])

        assert result.embedding is None
        assert len(result.keywords) > 0  # Other layers still run

    def test_process_skip_multiple_layers(self):
        """Test pipeline with multiple layers skipped."""
        text = "Test sentence"
        result = self.pipeline.process(text, skip_layers=['keywords', 'sentiment'])

        assert len(result.keywords) == 0
        assert result.sentiment == 0.0
        assert result.embedding is not None  # Not skipped

    def test_process_empty_text(self):
        """Test pipeline with empty text."""
        result = self.pipeline.process("")

        assert result.cleaned_text == ""
        assert result.word_count == 0
        assert len(result.processing_errors) > 0

    def test_process_whitespace_only(self):
        """Test pipeline with whitespace-only text."""
        result = self.pipeline.process("   \n\n   ")

        assert result.cleaned_text == ""
        assert len(result.processing_errors) > 0

    def test_process_html_content(self):
        """Test pipeline with HTML content."""
        text = "<p>This is <strong>HTML</strong> content</p>"
        result = self.pipeline.process(text)

        assert "<p>" not in result.cleaned_text
        assert "<strong>" not in result.cleaned_text
        assert "HTML" in result.cleaned_text
        assert result.embedding is not None

    def test_process_long_text(self):
        """Test pipeline with longer text."""
        text = " ".join(["This is sentence number {}.".format(i) for i in range(100)])
        result = self.pipeline.process(text)

        assert result.word_count > 100
        assert result.embedding is not None
        assert len(result.keywords) > 0

    def test_process_batch(self):
        """Test batch processing."""
        texts = [
            "First document about machine learning",
            "Second document about data science",
            "Third document about AI"
        ]

        results = self.pipeline.process_batch(texts)

        assert len(results) == len(texts)
        assert all(isinstance(r, NLPResult) for r in results)
        assert all(r.embedding is not None for r in results)

    def test_process_batch_empty(self):
        """Test batch processing with empty list."""
        results = self.pipeline.process_batch([])
        assert results == []

    def test_validate_input_valid(self):
        """Test input validation with valid text."""
        is_valid, error = self.pipeline.validate_input("Valid text input")
        assert is_valid
        assert error == ""

    def test_validate_input_empty(self):
        """Test input validation with empty text."""
        is_valid, error = self.pipeline.validate_input("")
        assert not is_valid
        assert error

    def test_nlp_result_to_dict(self):
        """Test NLPResult to dict conversion."""
        text = "Test sentence"
        result = self.pipeline.process(text)
        result_dict = result.to_dict()

        assert isinstance(result_dict, dict)
        assert 'raw_text' in result_dict
        assert 'keywords' in result_dict
        assert 'embedding' in result_dict
        assert 'sentiment' in result_dict

        # Embedding should be converted to list
        if result.embedding is not None:
            assert isinstance(result_dict['embedding'], list)

    def test_processing_time_recorded(self):
        """Test that processing time is recorded."""
        text = "Test sentence for timing"
        result = self.pipeline.process(text)

        assert result.processing_time_ms > 0
        assert isinstance(result.processing_time_ms, float)

    def test_error_handling(self):
        """Test that errors are captured in processing_errors."""
        # This will trigger errors but should still return a result
        result = self.pipeline.process("")

        assert isinstance(result.processing_errors, list)
        assert len(result.processing_errors) > 0

    def test_get_nlp_pipeline_singleton(self):
        """Test that get_nlp_pipeline returns a singleton."""
        p1 = get_nlp_pipeline()
        p2 = get_nlp_pipeline()
        assert p1 is p2
