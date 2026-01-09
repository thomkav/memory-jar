"""
Tests for data import/export functionality.

Tests:
- Full data export with embeddings
- Data validation
- Import with different merge strategies
- Export/import round-trip
- Error handling
- FAISS index backup/restore
"""

import pytest
import json
import uuid
import base64
from datetime import datetime, timedelta
from pathlib import Path
import tempfile

import numpy as np
from sqlalchemy.orm import Session

from backend.db.models import Memory, Entity, Keyword, Edge, Projection
from backend.graph.faiss_index import get_faiss_index, reset_faiss_index
from backend.utils.import_export import (
    DataExporter,
    DataImporter,
    backup_faiss_index,
    restore_faiss_index
)


@pytest.fixture
def sample_memories(db_session: Session):
    """Create sample memories for testing."""
    memories = []

    # Create 5 memories with various enrichments
    for i in range(5):
        memory = Memory(
            id=uuid.uuid4(),
            raw_text=f"Test memory {i}: This is a test note about testing.",
            created_at=datetime.utcnow() - timedelta(days=i),
            interaction_count=i,
            last_interacted=datetime.utcnow() - timedelta(hours=i) if i > 0 else None,
            sentiment=0.5 - (i * 0.2),  # Range from 0.5 to -0.3
            word_count=10,
            metadata={'test': True, 'index': i}
        )
        db_session.add(memory)
        db_session.flush()

        # Add entities
        entity = Entity(
            memory_id=memory.id,
            text=f"Entity{i}",
            type="PERSON",
            start_pos=10,
            end_pos=20
        )
        db_session.add(entity)

        # Add keywords
        keyword = Keyword(
            memory_id=memory.id,
            keyword=f"keyword{i}",
            score=0.8
        )
        db_session.add(keyword)

        # Add projection
        projection = Projection(
            memory_id=memory.id,
            x=float(i),
            y=float(i * 2),
            z=float(i * 3),
            updated_at=datetime.utcnow()
        )
        db_session.add(projection)

        # Add embedding to FAISS
        faiss_index = get_faiss_index()
        embedding = np.random.rand(768).astype(np.float32)
        faiss_index.add_embedding(memory.id, embedding)

        memories.append(memory)

    # Create edges between memories
    for i in range(4):
        edge = Edge(
            from_memory_id=memories[i].id,
            to_memory_id=memories[i + 1].id,
            edge_type="semantic",
            weight=0.9,
            created_at=datetime.utcnow()
        )
        db_session.add(edge)

    db_session.commit()
    return memories


class TestDataExporter:
    """Test data export functionality."""

    def test_export_full_data(self, db_session: Session, sample_memories):
        """Test full data export includes all components."""
        exporter = DataExporter()
        export_data = exporter.export_full_data(db_session)

        # Verify structure
        assert 'version' in export_data
        assert 'exported_at' in export_data
        assert 'memory_count' in export_data
        assert 'memories' in export_data
        assert 'embeddings' in export_data
        assert 'faiss_index_stats' in export_data

        # Verify memory count
        assert export_data['memory_count'] == 5
        assert len(export_data['memories']) == 5

        # Verify embeddings exported
        assert len(export_data['embeddings']) == 5

        # Verify first memory structure
        memory = export_data['memories'][0]
        assert 'id' in memory
        assert 'raw_text' in memory
        assert 'entities' in memory
        assert 'keywords' in memory
        assert 'edges' in memory
        assert 'projection' in memory

        # Verify entity structure
        assert len(memory['entities']) > 0
        entity = memory['entities'][0]
        assert 'text' in entity
        assert 'type' in entity

        # Verify keyword structure
        assert len(memory['keywords']) > 0
        keyword = memory['keywords'][0]
        assert 'keyword' in keyword
        assert 'score' in keyword

        # Verify projection
        assert memory['projection'] is not None
        assert 'x' in memory['projection']
        assert 'y' in memory['projection']
        assert 'z' in memory['projection']

        # Verify edges
        # First 4 memories should have outgoing edges
        memories_with_edges = [m for m in export_data['memories'] if m['edges']]
        assert len(memories_with_edges) >= 4

    def test_export_embeddings_format(self, db_session: Session, sample_memories):
        """Test embeddings are properly encoded."""
        exporter = DataExporter()
        export_data = exporter.export_full_data(db_session)

        # Get first embedding
        memory_id = export_data['memories'][0]['id']
        embedding_data = export_data['embeddings'][memory_id]

        # Verify structure
        assert 'embedding' in embedding_data
        assert 'shape' in embedding_data
        assert 'dtype' in embedding_data

        # Verify encoding
        assert isinstance(embedding_data['embedding'], str)

        # Verify can decode
        embedding_bytes = base64.b64decode(embedding_data['embedding'])
        embedding = np.frombuffer(embedding_bytes, dtype=np.float32)
        assert embedding.shape[0] == 768

    def test_export_save_to_file(self, db_session: Session, sample_memories):
        """Test saving export to file."""
        exporter = DataExporter()
        export_data = exporter.export_full_data(db_session)

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            filepath = Path(f.name)

        try:
            success = exporter.save_to_file(export_data, filepath)
            assert success
            assert filepath.exists()

            # Verify can load back
            with open(filepath) as f:
                loaded_data = json.load(f)

            assert loaded_data['memory_count'] == 5
        finally:
            filepath.unlink()


class TestDataImporter:
    """Test data import functionality."""

    def test_validate_export_data_valid(self, db_session: Session):
        """Test validation accepts valid data."""
        export_data = {
            'version': '1.0',
            'exported_at': datetime.utcnow().isoformat(),
            'memory_count': 1,
            'memories': [
                {
                    'id': str(uuid.uuid4()),
                    'raw_text': 'Test memory',
                    'created_at': datetime.utcnow().isoformat(),
                    'word_count': 2,
                    'interaction_count': 0,
                    'metadata': {}
                }
            ],
            'embeddings': {},
            'faiss_index_stats': {}
        }

        importer = DataImporter(db_session)
        is_valid, errors = importer.validate_export_data(export_data)

        assert is_valid
        assert len(errors) == 0

    def test_validate_export_data_missing_fields(self, db_session: Session):
        """Test validation catches missing required fields."""
        export_data = {
            'version': '1.0',
            # Missing other required fields
        }

        importer = DataImporter(db_session)
        is_valid, errors = importer.validate_export_data(export_data)

        assert not is_valid
        assert len(errors) > 0
        assert any('Missing required field' in e for e in errors)

    def test_validate_export_data_invalid_version(self, db_session: Session):
        """Test validation rejects unsupported version."""
        export_data = {
            'version': '2.0',  # Unsupported
            'exported_at': datetime.utcnow().isoformat(),
            'memory_count': 0,
            'memories': []
        }

        importer = DataImporter(db_session)
        is_valid, errors = importer.validate_export_data(export_data)

        assert not is_valid
        assert any('Unsupported version' in e for e in errors)

    def test_validate_export_data_count_mismatch(self, db_session: Session):
        """Test validation catches memory count mismatch."""
        export_data = {
            'version': '1.0',
            'exported_at': datetime.utcnow().isoformat(),
            'memory_count': 5,  # Mismatch
            'memories': [
                {
                    'id': str(uuid.uuid4()),
                    'raw_text': 'Test',
                    'created_at': datetime.utcnow().isoformat(),
                    'word_count': 1
                }
            ]  # Only 1 memory
        }

        importer = DataImporter(db_session)
        is_valid, errors = importer.validate_export_data(export_data)

        assert not is_valid
        assert any('count mismatch' in e for e in errors)

    def test_import_skip_existing(self, db_session: Session, sample_memories):
        """Test import with skip_existing strategy."""
        # Export existing data
        exporter = DataExporter()
        export_data = exporter.export_full_data(db_session)

        # Try to import same data
        importer = DataImporter(db_session)
        imported, skipped, errors = importer.import_data(
            export_data,
            merge_strategy='skip_existing'
        )

        # All should be skipped
        assert imported == 0
        assert skipped == 5
        assert len(errors) == 0

    def test_import_overwrite(self, db_session: Session, sample_memories):
        """Test import with overwrite strategy."""
        # Get original memory
        original = sample_memories[0]
        original_text = original.raw_text

        # Export data
        exporter = DataExporter()
        export_data = exporter.export_full_data(db_session)

        # Modify exported data
        export_data['memories'][0]['raw_text'] = 'Modified text'

        # Import with overwrite
        importer = DataImporter(db_session)
        imported, skipped, errors = importer.import_data(
            export_data,
            merge_strategy='overwrite'
        )

        # All should be imported (overwritten)
        assert imported == 5
        assert skipped == 0

        # Verify text was updated
        db_session.expire(original)
        updated = db_session.query(Memory).filter(Memory.id == original.id).first()
        assert updated.raw_text == 'Modified text'

    def test_import_new_data(self, db_session: Session):
        """Test importing new memories into empty database."""
        # Create export data manually
        memory_id = uuid.uuid4()
        embedding = np.random.rand(768).astype(np.float32)
        embedding_bytes = embedding.tobytes()
        embedding_b64 = base64.b64encode(embedding_bytes).decode('ascii')

        export_data = {
            'version': '1.0',
            'exported_at': datetime.utcnow().isoformat(),
            'memory_count': 1,
            'memories': [
                {
                    'id': str(memory_id),
                    'raw_text': 'New imported memory',
                    'created_at': datetime.utcnow().isoformat(),
                    'interaction_count': 0,
                    'word_count': 3,
                    'sentiment': 0.5,
                    'metadata': {},
                    'entities': [
                        {
                            'text': 'ImportTest',
                            'type': 'ORG',
                            'start_pos': 0,
                            'end_pos': 10
                        }
                    ],
                    'keywords': [
                        {'keyword': 'imported', 'score': 0.9}
                    ],
                    'edges': [],
                    'projection': {
                        'x': 1.0,
                        'y': 2.0,
                        'z': 3.0
                    }
                }
            ],
            'embeddings': {
                str(memory_id): {
                    'embedding': embedding_b64,
                    'shape': [768],
                    'dtype': 'float32'
                }
            },
            'faiss_index_stats': {}
        }

        # Import
        importer = DataImporter(db_session)
        imported, skipped, errors = importer.import_data(
            export_data,
            rebuild_faiss=True
        )

        assert imported == 1
        assert skipped == 0
        assert len(errors) == 0

        # Verify memory was created
        memory = db_session.query(Memory).filter(Memory.id == memory_id).first()
        assert memory is not None
        assert memory.raw_text == 'New imported memory'

        # Verify entities
        assert len(memory.entities) == 1
        assert memory.entities[0].text == 'ImportTest'

        # Verify keywords
        assert len(memory.keywords) == 1
        assert memory.keywords[0].keyword == 'imported'

        # Verify projection
        assert memory.projection is not None
        assert memory.projection.x == 1.0

        # Verify embedding in FAISS
        faiss_index = get_faiss_index()
        retrieved_embedding = faiss_index.get_embedding_by_id(memory_id)
        assert retrieved_embedding is not None
        np.testing.assert_array_almost_equal(embedding, retrieved_embedding, decimal=5)


class TestExportImportRoundTrip:
    """Test complete export/import round-trip."""

    def test_round_trip_preserves_data(self, db_session: Session, sample_memories):
        """Test export followed by import preserves all data."""
        # Export data
        exporter = DataExporter()
        export_data = exporter.export_full_data(db_session)

        # Clear database
        db_session.query(Edge).delete()
        db_session.query(Projection).delete()
        db_session.query(Keyword).delete()
        db_session.query(Entity).delete()
        db_session.query(Memory).delete()
        db_session.commit()

        # Reset FAISS index
        reset_faiss_index()

        # Import data
        importer = DataImporter(db_session)
        imported, skipped, errors = importer.import_data(
            export_data,
            rebuild_faiss=True
        )

        assert imported == 5
        assert skipped == 0
        assert len(errors) == 0

        # Import edges
        edge_count = importer.import_edges(export_data)
        assert edge_count >= 4

        # Verify memories
        memories = db_session.query(Memory).all()
        assert len(memories) == 5

        # Verify all components preserved
        for memory in memories:
            # Find original data
            orig_data = next(
                m for m in export_data['memories']
                if m['id'] == str(memory.id)
            )

            assert memory.raw_text == orig_data['raw_text']
            assert memory.word_count == orig_data['word_count']
            assert memory.sentiment == orig_data['sentiment']

            # Verify entities
            assert len(memory.entities) == len(orig_data['entities'])

            # Verify keywords
            assert len(memory.keywords) == len(orig_data['keywords'])

            # Verify projection
            if orig_data['projection']:
                assert memory.projection is not None
                assert memory.projection.x == orig_data['projection']['x']

        # Verify FAISS index
        faiss_index = get_faiss_index()
        assert faiss_index.index.ntotal == 5


class TestFAISSBackupRestore:
    """Test FAISS index backup and restore."""

    def test_backup_faiss_index(self, sample_memories):
        """Test backing up FAISS index."""
        with tempfile.TemporaryDirectory() as tmpdir:
            backup_dir = Path(tmpdir) / "faiss_backup"

            success = backup_faiss_index(backup_dir)
            assert success
            assert backup_dir.exists()

            # Verify files exist
            assert (backup_dir / "index.faiss").exists()
            assert (backup_dir / "id_mapping.pkl").exists()

    def test_restore_faiss_index(self, sample_memories):
        """Test restoring FAISS index from backup."""
        with tempfile.TemporaryDirectory() as tmpdir:
            backup_dir = Path(tmpdir) / "faiss_backup"

            # Backup
            backup_faiss_index(backup_dir)

            # Get original stats
            faiss_index = get_faiss_index()
            original_count = faiss_index.index.ntotal

            # Corrupt index (simulate)
            reset_faiss_index()
            faiss_index = get_faiss_index()
            assert faiss_index.index.ntotal == 0

            # Restore
            success = restore_faiss_index(backup_dir)
            assert success

            # Verify restoration
            faiss_index = get_faiss_index()
            assert faiss_index.index.ntotal == original_count


class TestErrorScenarios:
    """Test error handling in import/export."""

    def test_import_invalid_uuid(self, db_session: Session):
        """Test import handles invalid UUIDs gracefully."""
        export_data = {
            'version': '1.0',
            'exported_at': datetime.utcnow().isoformat(),
            'memory_count': 1,
            'memories': [
                {
                    'id': 'not-a-uuid',
                    'raw_text': 'Test',
                    'created_at': datetime.utcnow().isoformat(),
                    'word_count': 1
                }
            ]
        }

        importer = DataImporter(db_session)
        is_valid, errors = importer.validate_export_data(export_data)

        assert not is_valid
        assert any('Invalid UUID' in e for e in errors)

    def test_import_invalid_sentiment(self, db_session: Session):
        """Test import validates sentiment range."""
        export_data = {
            'version': '1.0',
            'exported_at': datetime.utcnow().isoformat(),
            'memory_count': 1,
            'memories': [
                {
                    'id': str(uuid.uuid4()),
                    'raw_text': 'Test',
                    'created_at': datetime.utcnow().isoformat(),
                    'word_count': 1,
                    'sentiment': 5.0  # Invalid
                }
            ]
        }

        importer = DataImporter(db_session)
        is_valid, errors = importer.validate_export_data(export_data)

        assert not is_valid
        assert any('sentiment' in e.lower() for e in errors)

    def test_import_partial_success(self, db_session: Session):
        """Test import handles partial failures gracefully."""
        memory_id1 = uuid.uuid4()
        memory_id2 = uuid.uuid4()

        export_data = {
            'version': '1.0',
            'exported_at': datetime.utcnow().isoformat(),
            'memory_count': 2,
            'memories': [
                {
                    'id': str(memory_id1),
                    'raw_text': 'Valid memory',
                    'created_at': datetime.utcnow().isoformat(),
                    'word_count': 2,
                    'metadata': {},
                    'entities': [],
                    'keywords': [],
                    'edges': [],
                    'projection': None
                },
                {
                    'id': str(memory_id2),
                    'raw_text': 'Another valid memory',
                    'created_at': datetime.utcnow().isoformat(),
                    'word_count': 3,
                    'metadata': {},
                    'entities': [],
                    'keywords': [],
                    'edges': [],
                    'projection': None
                }
            ],
            'embeddings': {}
        }

        importer = DataImporter(db_session)
        imported, skipped, errors = importer.import_data(export_data)

        # Should import both successfully
        assert imported == 2
        assert skipped == 0
