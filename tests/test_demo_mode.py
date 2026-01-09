"""
Tests for demo mode functionality.

Run with: pytest tests/test_demo_mode.py -v
"""

import pytest
from datetime import datetime, timedelta

from backend.db.demo_fixtures import generate_cyborg_detective_notes, get_demo_metadata
from backend.db.demo_mode import is_demo_mode


class TestDemoFixtures:
    """Test demo fixture generation."""

    def test_generate_notes_count(self):
        """Test that we generate the expected number of notes."""
        notes = generate_cyborg_detective_notes()
        assert len(notes) >= 140, "Should generate at least 140 notes"
        assert len(notes) <= 160, "Should not exceed 160 notes"

    def test_note_structure(self):
        """Test that notes have correct structure."""
        notes = generate_cyborg_detective_notes()

        for note_text, timestamp in notes:
            # Check text
            assert isinstance(note_text, str), "Note text should be string"
            assert len(note_text) > 20, "Note should have meaningful content"
            assert len(note_text.split()) >= 10, "Note should have at least 10 words"

            # Check timestamp
            assert isinstance(timestamp, datetime), "Timestamp should be datetime"

    def test_temporal_distribution(self):
        """Test that notes are distributed over expected timespan."""
        notes = generate_cyborg_detective_notes()
        timestamps = [ts for _, ts in notes]

        # Check date range
        min_date = min(timestamps)
        max_date = max(timestamps)
        date_range = (max_date - min_date).days

        assert date_range >= 80, "Notes should span at least 80 days"
        assert date_range <= 95, "Notes should not exceed 95 days"

    def test_entity_richness(self):
        """Test that notes contain diverse entities."""
        notes = generate_cyborg_detective_notes()

        # Check for key entities in the corpus
        all_text = " ".join([note for note, _ in notes])

        # Key characters
        assert "Tanaka" in all_text, "Should mention Tanaka"
        assert "Park" in all_text, "Should mention Park"
        assert "Chen Li" in all_text, "Should mention Chen Li"
        assert "Marcus Webb" in all_text, "Should mention Marcus Webb"
        assert "Agent Moss" in all_text or "Moss" in all_text, "Should mention Agent Moss"

        # Key locations
        assert "Sector 7" in all_text, "Should mention Sector 7"
        assert "Meridian Farms" in all_text, "Should mention Meridian Farms"
        assert "Deepwater Station" in all_text, "Should mention Deepwater Station"
        assert "Industrial District 9" in all_text, "Should mention Industrial District 9"

        # Key organizations
        assert "Atlas BioCorp" in all_text, "Should mention Atlas BioCorp"
        assert "Verdant Solutions" in all_text, "Should mention Verdant Solutions"
        assert "Green Horizon" in all_text, "Should mention Green Horizon Coalition"

    def test_thematic_variety(self):
        """Test that notes cover different themes."""
        notes = generate_cyborg_detective_notes()
        all_text = " ".join([note for note, _ in notes])

        # Investigation themes
        assert "investigation" in all_text.lower() or "case" in all_text.lower()
        assert "evidence" in all_text.lower() or "suspect" in all_text.lower()

        # Cyborg themes
        assert "cyborg" in all_text.lower() or "implant" in all_text.lower() or "neural" in all_text.lower()
        assert "human" in all_text.lower() or "humanity" in all_text.lower()

        # Environmental themes
        assert "algae" in all_text.lower()
        assert "environmental" in all_text.lower() or "ecosystem" in all_text.lower()

    def test_metadata_structure(self):
        """Test that metadata is well-formed."""
        metadata = get_demo_metadata()

        # Check required fields
        assert "title" in metadata
        assert "protagonist" in metadata
        assert "setting" in metadata
        assert "timespan" in metadata
        assert "note_count" in metadata
        assert "key_characters" in metadata
        assert "key_locations" in metadata
        assert "key_organizations" in metadata
        assert "themes" in metadata

        # Check field types
        assert isinstance(metadata["key_characters"], list)
        assert isinstance(metadata["key_locations"], list)
        assert isinstance(metadata["key_organizations"], list)
        assert isinstance(metadata["themes"], list)

        # Check content
        assert len(metadata["key_characters"]) >= 8, "Should have at least 8 key characters"
        assert len(metadata["key_locations"]) >= 6, "Should have at least 6 key locations"
        assert len(metadata["key_organizations"]) >= 4, "Should have at least 4 organizations"
        assert len(metadata["themes"]) >= 4, "Should have at least 4 themes"

    def test_temporal_clustering(self):
        """Test that notes are realistically clustered over time."""
        notes = generate_cyborg_detective_notes()
        timestamps = sorted([ts for _, ts in notes])

        # Calculate gaps between consecutive notes
        gaps = []
        for i in range(len(timestamps) - 1):
            gap = (timestamps[i + 1] - timestamps[i]).total_seconds() / 3600  # hours
            gaps.append(gap)

        # Most gaps should be less than 24 hours (same day activity)
        short_gaps = [g for g in gaps if g < 24]
        assert len(short_gaps) / len(gaps) > 0.6, "At least 60% of notes should be within 24 hours of next"

        # Should have some multi-day gaps (investigation pauses)
        long_gaps = [g for g in gaps if g > 48]
        assert len(long_gaps) > 5, "Should have some multi-day gaps"

    def test_word_count_variety(self):
        """Test that notes vary in length."""
        notes = generate_cyborg_detective_notes()
        word_counts = [len(note.split()) for note, _ in notes]

        # Check range
        assert min(word_counts) >= 20, "Shortest note should be at least 20 words"
        assert max(word_counts) <= 250, "Longest note should not exceed 250 words"

        # Check variety
        avg_length = sum(word_counts) / len(word_counts)
        assert 60 <= avg_length <= 120, "Average note length should be 60-120 words"


class TestDemoMode:
    """Test demo mode utilities."""

    def test_is_demo_mode(self, monkeypatch):
        """Test demo mode detection."""
        # Test with demo mode enabled
        monkeypatch.setenv("DEMO_MODE", "true")
        assert is_demo_mode() is True

        # Test with demo mode disabled
        monkeypatch.setenv("DEMO_MODE", "false")
        assert is_demo_mode() is False

        # Test with various true values
        for value in ["1", "yes", "True", "TRUE"]:
            monkeypatch.setenv("DEMO_MODE", value)
            assert is_demo_mode() is True

        # Test with no env var (default false)
        monkeypatch.delenv("DEMO_MODE", raising=False)
        assert is_demo_mode() is False


@pytest.mark.integration
class TestDemoIntegration:
    """Integration tests requiring database connection."""

    @pytest.fixture
    def db_session(self):
        """Provide database session for tests."""
        from backend.db.session import get_db_session

        with get_db_session() as session:
            yield session

    def test_initialize_creates_data(self, db_session):
        """Test that initialization creates expected data."""
        from backend.db.demo_mode import initialize_demo_mode
        from backend.db.models import Memory, Entity, Keyword, Edge

        # Initialize demo mode
        stats = initialize_demo_mode(db_session)

        # Verify statistics
        assert stats['memories_created'] >= 140
        assert stats['entities_extracted'] > 0
        assert stats['keywords_extracted'] > 0
        assert stats['edges_created'] > 0
        assert stats['embeddings_added'] >= 140

        # Verify database
        memory_count = db_session.query(Memory).count()
        assert memory_count >= 140

        entity_count = db_session.query(Entity).count()
        assert entity_count > 0

        keyword_count = db_session.query(Keyword).count()
        assert keyword_count > 0

        edge_count = db_session.query(Edge).count()
        assert edge_count > 0

    def test_demo_stats(self, db_session):
        """Test demo statistics retrieval."""
        from backend.db.demo_mode import get_demo_stats, initialize_demo_mode

        # Initialize first
        initialize_demo_mode(db_session)

        # Get stats
        stats = get_demo_stats(db_session)

        # Verify structure
        assert 'is_demo_mode' in stats
        assert 'memories' in stats
        assert 'entities' in stats
        assert 'keywords' in stats
        assert 'edges' in stats
        assert 'projections' in stats
        assert 'embeddings' in stats
        assert 'metadata' in stats

        # Verify counts
        assert stats['memories'] >= 140
        assert stats['entities'] > 0
        assert stats['keywords'] > 0

    def test_demo_health_check(self, db_session):
        """Test demo health check."""
        from backend.db.demo_mode import check_demo_health, initialize_demo_mode

        # Initialize first
        initialize_demo_mode(db_session)

        # Check health
        health = check_demo_health(db_session)

        # Verify structure
        assert 'healthy' in health
        assert 'issues' in health
        assert 'warnings' in health
        assert 'counts' in health

        # Should be healthy after initialization
        assert health['healthy'] is True
        assert len(health['issues']) == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
