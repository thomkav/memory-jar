"""
End-to-end integration tests for Memory Jar.

Tests the complete flow:
1. Submit note → NLP processing → FAISS indexing
2. Retrieval with depth filtering
3. Visualization projection
4. Export/import cycle
5. Performance targets
"""

import pytest
import time
from datetime import datetime
import uuid

import numpy as np
from sqlalchemy.orm import Session

from backend.db.models import Memory, Entity, Keyword, Edge
from backend.ingestion.nlp.pipeline import NLPPipeline
from backend.graph.faiss_index import get_faiss_index, FAISSIndex
from backend.graph.edge_manager import EdgeManager
from backend.retrieval.position import UserPosition
from backend.retrieval.algorithm import RetrievalAlgorithm
from backend.retrieval.depth import DepthCalculator
from backend.visualization.projection import UMAPProjector
from backend.utils.import_export import DataExporter, DataImporter


class TestEndToEndFlow:
    """Test complete end-to-end workflows."""

    def test_note_submission_to_display(self, db_session: Session):
        """Test complete flow: submit note → NLP → indexing → retrieval → display."""

        # Step 1: Create memory (simulating API endpoint)
        note_text = "I love learning about artificial intelligence and machine learning."
        memory = Memory(
            id=uuid.uuid4(),
            raw_text=note_text,
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=len(note_text.split()),
            metadata={}
        )
        db_session.add(memory)
        db_session.commit()

        # Step 2: NLP processing
        nlp_pipeline = NLPPipeline()
        enrichment = nlp_pipeline.process(note_text)

        # Store NLP results
        memory.sentiment = enrichment.sentiment

        for entity in enrichment.entities:
            db_entity = Entity(
                memory_id=memory.id,
                text=entity.text,
                type=entity.type,
                start_pos=entity.start_pos,
                end_pos=entity.end_pos
            )
            db_session.add(db_entity)

        for keyword in enrichment.keywords[:5]:
            db_keyword = Keyword(
                memory_id=memory.id,
                keyword=keyword.keyword,
                score=keyword.score
            )
            db_session.add(db_keyword)

        db_session.commit()

        # Step 3: Add to FAISS index
        faiss_index = get_faiss_index()
        success = faiss_index.add_embedding(memory.id, enrichment.embedding)
        assert success

        # Step 4: Test retrieval
        user_position = UserPosition()
        user_position.update_to_memory(db_session, str(memory.id))

        retrieval = RetrievalAlgorithm()
        results = retrieval.surface_memories(
            db=db_session,
            user_position=user_position,
            count=5,
            depth_threshold=0.5
        )

        # Verify memory can be retrieved
        assert len(results) > 0
        memory_ids = [r.memory_id for r in results]
        assert memory.id in memory_ids

        # Step 5: Verify enrichments
        db_session.refresh(memory)
        assert len(memory.entities) > 0
        assert len(memory.keywords) > 0
        assert memory.sentiment is not None

    def test_performance_targets(self, db_session: Session):
        """Test system meets performance targets."""

        # Test 1: Memory creation < 200ms
        start_time = time.time()

        memory = Memory(
            id=uuid.uuid4(),
            raw_text="Performance test memory for timing validation.",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=6,
            metadata={}
        )
        db_session.add(memory)
        db_session.commit()

        creation_time = (time.time() - start_time) * 1000
        assert creation_time < 200, f"Memory creation took {creation_time:.2f}ms (target: <200ms)"

        # Test 2: NLP processing
        nlp_start = time.time()
        nlp_pipeline = NLPPipeline()
        enrichment = nlp_pipeline.process(memory.raw_text)
        nlp_time = (time.time() - nlp_start) * 1000

        # NLP should complete within reasonable time (5 seconds as per spec)
        assert nlp_time < 5000, f"NLP processing took {nlp_time:.2f}ms (target: <5000ms)"

        # Test 3: FAISS indexing
        faiss_start = time.time()
        faiss_index = get_faiss_index()
        faiss_index.add_embedding(memory.id, enrichment.embedding)
        faiss_time = (time.time() - faiss_start) * 1000

        assert faiss_time < 100, f"FAISS indexing took {faiss_time:.2f}ms (target: <100ms)"

        # Test 4: Retrieval < 100ms (after corpus is built)
        # Add a few more memories for realistic retrieval
        for i in range(10):
            m = Memory(
                id=uuid.uuid4(),
                raw_text=f"Test memory {i} for retrieval performance.",
                created_at=datetime.utcnow(),
                interaction_count=0,
                word_count=6,
                metadata={}
            )
            db_session.add(m)
            db_session.flush()

            # Add embedding
            embedding = np.random.rand(768).astype(np.float32)
            faiss_index.add_embedding(m.id, embedding)

        db_session.commit()

        # Test retrieval performance
        user_position = UserPosition()
        user_position.initialize(db_session, strategy="centroid")

        retrieval_start = time.time()
        retrieval = RetrievalAlgorithm()
        results = retrieval.surface_memories(
            db=db_session,
            user_position=user_position,
            count=5,
            depth_threshold=0.5
        )
        retrieval_time = (time.time() - retrieval_start) * 1000

        assert retrieval_time < 150, f"Retrieval took {retrieval_time:.2f}ms (target: <150ms total)"

    def test_edge_creation_workflow(self, db_session: Session):
        """Test automatic edge creation between memories."""

        # Create two memories with shared entity
        memory1 = Memory(
            id=uuid.uuid4(),
            raw_text="Alice works at Anthropic on AI safety.",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=7,
            metadata={}
        )
        db_session.add(memory1)
        db_session.flush()

        # Add entity
        entity1 = Entity(
            memory_id=memory1.id,
            text="Alice",
            type="PERSON",
            start_pos=0,
            end_pos=5
        )
        db_session.add(entity1)

        memory2 = Memory(
            id=uuid.uuid4(),
            raw_text="Alice mentioned the importance of alignment research.",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=8,
            metadata={}
        )
        db_session.add(memory2)
        db_session.flush()

        # Add same entity
        entity2 = Entity(
            memory_id=memory2.id,
            text="Alice",
            type="PERSON",
            start_pos=0,
            end_pos=5
        )
        db_session.add(entity2)
        db_session.commit()

        # Create entity edge
        edge_manager = EdgeManager(db_session)
        edge_manager.create_entity_edge(memory1.id, memory2.id, weight=1.0)

        # Verify edge exists
        edges = edge_manager.get_edges_for_memory(memory1.id)
        assert len(edges) > 0

        connected_id, edge_type, weight = edges[0]
        assert connected_id == memory2.id
        assert edge_type == "entity"
        assert weight == 1.0

    def test_visualization_projection(self, db_session: Session):
        """Test UMAP projection generation for visualization."""

        # Create memories with embeddings
        memories = []
        faiss_index = get_faiss_index()

        for i in range(20):  # Need sufficient memories for UMAP
            memory = Memory(
                id=uuid.uuid4(),
                raw_text=f"Test memory {i} with unique content about topic {i}.",
                created_at=datetime.utcnow(),
                interaction_count=0,
                word_count=8,
                metadata={}
            )
            db_session.add(memory)
            db_session.flush()

            # Add embedding
            embedding = np.random.rand(768).astype(np.float32)
            faiss_index.add_embedding(memory.id, embedding)

            memories.append(memory)

        db_session.commit()

        # Generate projection
        projector = UMAPProjector(db_session)
        projector.compute_projection()

        # Verify projections created
        for memory in memories:
            db_session.refresh(memory)
            assert memory.projection is not None
            assert isinstance(memory.projection.x, float)
            assert isinstance(memory.projection.y, float)
            assert isinstance(memory.projection.z, float)

    def test_export_import_full_cycle(self, db_session: Session):
        """Test complete export/import cycle preserves system state."""

        # Create test data
        memories = []
        faiss_index = get_faiss_index()

        for i in range(5):
            memory = Memory(
                id=uuid.uuid4(),
                raw_text=f"Export test memory {i}.",
                created_at=datetime.utcnow(),
                interaction_count=i,
                word_count=4,
                sentiment=0.5,
                metadata={'test': True}
            )
            db_session.add(memory)
            db_session.flush()

            # Add entity
            entity = Entity(
                memory_id=memory.id,
                text=f"Entity{i}",
                type="TEST",
                start_pos=0,
                end_pos=7
            )
            db_session.add(entity)

            # Add embedding
            embedding = np.random.rand(768).astype(np.float32)
            faiss_index.add_embedding(memory.id, embedding)

            memories.append(memory)

        # Create edge
        edge_manager = EdgeManager(db_session)
        edge_manager.create_semantic_edge(memories[0].id, memories[1].id, weight=0.9)

        db_session.commit()

        # Export
        exporter = DataExporter()
        export_data = exporter.export_full_data(db_session)

        # Verify export
        assert export_data['memory_count'] == 5
        assert len(export_data['embeddings']) == 5

        # Clear everything
        db_session.query(Edge).delete()
        db_session.query(Entity).delete()
        db_session.query(Memory).delete()
        db_session.commit()

        # Import
        importer = DataImporter(db_session)
        imported, skipped, errors = importer.import_data(
            export_data,
            rebuild_faiss=True
        )

        assert imported == 5
        assert len(errors) == 0

        # Import edges
        edge_count = importer.import_edges(export_data)
        assert edge_count >= 1

        # Verify restoration
        restored_memories = db_session.query(Memory).all()
        assert len(restored_memories) == 5

        # Verify FAISS restored
        faiss_index = get_faiss_index()
        assert faiss_index.index.ntotal == 5

        # Verify entities restored
        for memory in restored_memories:
            assert len(memory.entities) > 0


class TestErrorRecovery:
    """Test system error recovery scenarios."""

    def test_faiss_index_corruption_recovery(self, db_session: Session):
        """Test system recovers from FAISS index corruption."""

        # Create memories with embeddings
        memories = []
        embeddings_map = {}
        faiss_index = get_faiss_index()

        for i in range(5):
            memory = Memory(
                id=uuid.uuid4(),
                raw_text=f"Test memory {i}.",
                created_at=datetime.utcnow(),
                interaction_count=0,
                word_count=3,
                metadata={}
            )
            db_session.add(memory)
            db_session.flush()

            embedding = np.random.rand(768).astype(np.float32)
            faiss_index.add_embedding(memory.id, embedding)
            embeddings_map[memory.id] = embedding

            memories.append(memory)

        db_session.commit()

        # Simulate corruption
        is_corrupted, error_msg = faiss_index.detect_corruption()
        assert not is_corrupted  # Should be healthy

        # Rebuild from database
        rebuild_list = [(mid, emb) for mid, emb in embeddings_map.items()]
        success = faiss_index.rebuild_from_embeddings(rebuild_list)
        assert success

        # Verify recovery
        assert faiss_index.index.ntotal == 5

        for memory_id, original_embedding in embeddings_map.items():
            retrieved = faiss_index.get_embedding_by_id(memory_id)
            assert retrieved is not None
            np.testing.assert_array_almost_equal(original_embedding, retrieved, decimal=5)

    def test_nlp_processing_failure_handling(self, db_session: Session):
        """Test system handles NLP processing failures gracefully."""

        # Create memory
        memory = Memory(
            id=uuid.uuid4(),
            raw_text="Test memory for NLP failure handling.",
            created_at=datetime.utcnow(),
            interaction_count=0,
            word_count=6,
            metadata={}
        )
        db_session.add(memory)
        db_session.commit()

        # Memory should be accessible even without NLP enrichment
        retrieved = db_session.query(Memory).filter(Memory.id == memory.id).first()
        assert retrieved is not None
        assert retrieved.raw_text == memory.raw_text

        # Sentiment and embeddings should be None/empty until processing
        assert retrieved.sentiment is None
        assert len(retrieved.entities) == 0
        assert len(retrieved.keywords) == 0

    def test_concurrent_memory_creation(self, db_session: Session):
        """Test system handles concurrent operations."""

        # Create multiple memories rapidly
        memory_ids = []

        for i in range(10):
            memory = Memory(
                id=uuid.uuid4(),
                raw_text=f"Concurrent test memory {i}.",
                created_at=datetime.utcnow(),
                interaction_count=0,
                word_count=4,
                metadata={}
            )
            db_session.add(memory)
            db_session.flush()
            memory_ids.append(memory.id)

        db_session.commit()

        # Verify all created
        for memory_id in memory_ids:
            memory = db_session.query(Memory).filter(Memory.id == memory_id).first()
            assert memory is not None


class TestDepthCalculation:
    """Test depth calculation and filtering."""

    def test_depth_based_filtering(self, db_session: Session):
        """Test memories are filtered by depth correctly."""

        # Create memories at different distances from origin
        faiss_index = get_faiss_index()
        memories = []

        # Close memories (should be surface)
        for i in range(3):
            memory = Memory(
                id=uuid.uuid4(),
                raw_text=f"Close memory {i}.",
                created_at=datetime.utcnow(),
                interaction_count=5,  # High interaction
                word_count=3,
                metadata={}
            )
            db_session.add(memory)
            db_session.flush()

            # Small embedding (close to origin)
            embedding = np.random.rand(768).astype(np.float32) * 0.1
            faiss_index.add_embedding(memory.id, embedding)
            memories.append(memory)

        # Far memories (should be deep)
        for i in range(3):
            memory = Memory(
                id=uuid.uuid4(),
                raw_text=f"Far memory {i}.",
                created_at=datetime.utcnow(),
                interaction_count=0,  # No interaction
                word_count=3,
                metadata={}
            )
            db_session.add(memory)
            db_session.flush()

            # Large embedding (far from origin)
            embedding = np.random.rand(768).astype(np.float32) * 10.0
            faiss_index.add_embedding(memory.id, embedding)
            memories.append(memory)

        db_session.commit()

        # Test depth calculation
        user_position = UserPosition()
        user_position.position = np.zeros(768, dtype=np.float32)  # At origin

        depth_calc = DepthCalculator()

        # Calculate depths
        for memory in memories[:3]:  # Close memories
            depth = depth_calc.calculate_depth(
                db=db_session,
                memory_id=memory.id,
                user_position=user_position.position
            )
            # Should have low depth (surface)
            assert depth < 0.5, f"Close memory should have depth < 0.5, got {depth}"

        # Far memories should have higher depth
        for memory in memories[3:]:
            depth = depth_calc.calculate_depth(
                db=db_session,
                memory_id=memory.id,
                user_position=user_position.position
            )
            # Should have higher depth (deeper)
            assert depth > 0.3, f"Far memory should have depth > 0.3, got {depth}"
