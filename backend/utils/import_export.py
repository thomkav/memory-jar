"""
Import/Export utilities for Memory Jar data.

Handles:
- Full data export (memories, edges, FAISS index)
- Data validation
- Import with merge strategies
- FAISS index backup and restoration
"""

import json
import logging
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional
import uuid
import base64
import pickle

import numpy as np
from sqlalchemy.orm import Session

from backend.db.models import Memory, Entity, Keyword, Edge, Projection
from backend.graph.faiss_index import get_faiss_index, FAISSIndex
from backend.graph.edge_manager import EdgeManager

logger = logging.getLogger(__name__)


class DataExporter:
    """Handles exporting Memory Jar data."""

    @staticmethod
    def export_full_data(db: Session) -> Dict[str, Any]:
        """
        Export all data including memories, edges, and FAISS index.

        Args:
            db: Database session

        Returns:
            Dictionary with complete export data
        """
        logger.info("Starting full data export")

        # Get all memories with relationships
        memories = db.query(Memory).all()
        logger.info(f"Exporting {len(memories)} memories")

        # Build memory export data
        memory_data = []
        embedding_map = {}  # Track embeddings for FAISS export

        for memory in memories:
            # Get embedding if exists
            faiss_index = get_faiss_index()
            embedding = faiss_index.get_embedding_by_id(memory.id)

            # Store embedding for FAISS backup
            if embedding is not None:
                # Convert numpy array to base64 string for JSON serialization
                embedding_bytes = embedding.tobytes()
                embedding_b64 = base64.b64encode(embedding_bytes).decode('ascii')
                embedding_map[str(memory.id)] = {
                    'embedding': embedding_b64,
                    'shape': embedding.shape,
                    'dtype': str(embedding.dtype)
                }

            # Build entities
            entities = [
                {
                    'text': e.text,
                    'type': e.type,
                    'start_pos': e.start_pos,
                    'end_pos': e.end_pos
                }
                for e in memory.entities
            ]

            # Build keywords
            keywords = [
                {'keyword': k.keyword, 'score': k.score}
                for k in memory.keywords
            ]

            # Build edges
            edge_manager = EdgeManager(db)
            edge_tuples = edge_manager.get_edges_for_memory(memory.id)
            edges = [
                {
                    'connected_memory_id': str(conn_id),
                    'edge_type': edge_type,
                    'weight': weight
                }
                for conn_id, edge_type, weight in edge_tuples
            ]

            # Get projection
            projection = None
            if memory.projection:
                projection = {
                    'x': memory.projection.x,
                    'y': memory.projection.y,
                    'z': memory.projection.z
                }

            memory_data.append({
                'id': str(memory.id),
                'raw_text': memory.raw_text,
                'created_at': memory.created_at.isoformat(),
                'interaction_count': memory.interaction_count,
                'last_interacted': memory.last_interacted.isoformat() if memory.last_interacted else None,
                'sentiment': memory.sentiment,
                'word_count': memory.word_count,
                'metadata': memory.memory_metadata,
                'entities': entities,
                'keywords': keywords,
                'edges': edges,
                'projection': projection
            })

        # Get FAISS index stats
        faiss_stats = faiss_index.get_stats()

        export_data = {
            'version': '1.0',
            'exported_at': datetime.utcnow().isoformat(),
            'memory_count': len(memories),
            'memories': memory_data,
            'embeddings': embedding_map,
            'faiss_index_stats': faiss_stats
        }

        logger.info(f"Export complete: {len(memories)} memories, {len(embedding_map)} embeddings")
        return export_data

    @staticmethod
    def save_to_file(export_data: Dict[str, Any], filepath: Path) -> bool:
        """
        Save export data to JSON file.

        Args:
            export_data: Export data dictionary
            filepath: Path to save file

        Returns:
            True if successful
        """
        try:
            with open(filepath, 'w') as f:
                json.dump(export_data, f, indent=2)
            logger.info(f"Saved export data to {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to save export data: {e}")
            return False


class DataImporter:
    """Handles importing Memory Jar data with validation."""

    def __init__(self, db: Session):
        """Initialize importer with database session."""
        self.db = db
        self.errors: List[str] = []
        self.imported_count = 0
        self.skipped_count = 0

    def validate_export_data(self, export_data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validate export data structure and contents.

        Args:
            export_data: Data to validate

        Returns:
            (is_valid, errors) tuple
        """
        errors = []

        # Check required fields
        required_fields = ['version', 'exported_at', 'memory_count', 'memories']
        for field in required_fields:
            if field not in export_data:
                errors.append(f"Missing required field: {field}")

        if errors:
            return False, errors

        # Validate version
        if export_data['version'] != '1.0':
            errors.append(f"Unsupported version: {export_data['version']}")

        # Validate memory count
        if len(export_data['memories']) != export_data['memory_count']:
            errors.append(
                f"Memory count mismatch: declared {export_data['memory_count']}, "
                f"found {len(export_data['memories'])}"
            )

        # Validate each memory structure
        for i, memory in enumerate(export_data['memories']):
            memory_errors = self._validate_memory(memory, i)
            errors.extend(memory_errors)

        return len(errors) == 0, errors

    def _validate_memory(self, memory: Dict[str, Any], index: int) -> List[str]:
        """Validate a single memory structure."""
        errors = []
        prefix = f"Memory {index}"

        # Required fields
        required = ['id', 'raw_text', 'created_at', 'word_count']
        for field in required:
            if field not in memory:
                errors.append(f"{prefix}: Missing field '{field}'")

        # Validate UUID
        try:
            uuid.UUID(memory['id'])
        except (ValueError, KeyError):
            errors.append(f"{prefix}: Invalid UUID format")

        # Validate word count
        if 'word_count' in memory and memory['word_count'] < 0:
            errors.append(f"{prefix}: Invalid word_count (must be >= 0)")

        # Validate sentiment
        if 'sentiment' in memory and memory['sentiment'] is not None:
            if not (-1.0 <= memory['sentiment'] <= 1.0):
                errors.append(f"{prefix}: Invalid sentiment (must be between -1 and 1)")

        return errors

    def import_data(
        self,
        export_data: Dict[str, Any],
        merge_strategy: str = "skip_existing",
        rebuild_faiss: bool = True
    ) -> Tuple[int, int, List[str]]:
        """
        Import data with specified merge strategy.

        Args:
            export_data: Export data to import
            merge_strategy: How to handle duplicates (skip_existing, overwrite, fail_on_duplicate)
            rebuild_faiss: Whether to rebuild FAISS index

        Returns:
            (imported_count, skipped_count, errors) tuple
        """
        self.errors = []
        self.imported_count = 0
        self.skipped_count = 0

        # Validate data first
        is_valid, validation_errors = self.validate_export_data(export_data)
        if not is_valid:
            self.errors.extend(validation_errors)
            return 0, 0, self.errors

        logger.info(f"Starting import with strategy: {merge_strategy}")

        # Track embeddings for FAISS rebuild
        embeddings_to_add: List[Tuple[uuid.UUID, np.ndarray]] = []

        # Import memories
        for memory_data in export_data['memories']:
            try:
                success = self._import_memory(
                    memory_data,
                    merge_strategy,
                    export_data.get('embeddings', {})
                )

                if success:
                    self.imported_count += 1

                    # Collect embedding for FAISS rebuild
                    if rebuild_faiss:
                        memory_id = uuid.UUID(memory_data['id'])
                        embedding_data = export_data.get('embeddings', {}).get(memory_data['id'])

                        if embedding_data:
                            # Decode embedding from base64
                            embedding_bytes = base64.b64decode(embedding_data['embedding'])
                            embedding = np.frombuffer(embedding_bytes, dtype=np.float32)
                            embeddings_to_add.append((memory_id, embedding))
                else:
                    self.skipped_count += 1

            except Exception as e:
                error_msg = f"Failed to import memory {memory_data.get('id', 'unknown')}: {e}"
                logger.error(error_msg)
                self.errors.append(error_msg)
                self.skipped_count += 1

        # Rebuild FAISS index if requested
        if rebuild_faiss and embeddings_to_add:
            try:
                logger.info(f"Rebuilding FAISS index with {len(embeddings_to_add)} embeddings")
                faiss_index = get_faiss_index()
                faiss_index.rebuild_from_embeddings(embeddings_to_add)
                logger.info("FAISS index rebuilt successfully")
            except Exception as e:
                error_msg = f"Failed to rebuild FAISS index: {e}"
                logger.error(error_msg)
                self.errors.append(error_msg)

        logger.info(
            f"Import complete: {self.imported_count} imported, "
            f"{self.skipped_count} skipped, {len(self.errors)} errors"
        )

        return self.imported_count, self.skipped_count, self.errors

    def _import_memory(
        self,
        memory_data: Dict[str, Any],
        merge_strategy: str,
        embeddings: Dict[str, Any]
    ) -> bool:
        """
        Import a single memory.

        Returns:
            True if imported, False if skipped
        """
        memory_id = uuid.UUID(memory_data['id'])

        # Check if memory exists
        existing = self.db.query(Memory).filter(Memory.id == memory_id).first()

        if existing:
            if merge_strategy == "skip_existing":
                return False
            elif merge_strategy == "fail_on_duplicate":
                raise ValueError(f"Memory {memory_id} already exists")
            elif merge_strategy == "overwrite":
                # Delete existing memory (cascade deletes entities, keywords, edges)
                self.db.delete(existing)
                self.db.commit()
            else:
                raise ValueError(f"Unknown merge strategy: {merge_strategy}")

        # Create memory
        memory = Memory(
            id=memory_id,
            raw_text=memory_data['raw_text'],
            created_at=datetime.fromisoformat(memory_data['created_at']),
            interaction_count=memory_data.get('interaction_count', 0),
            last_interacted=(
                datetime.fromisoformat(memory_data['last_interacted'])
                if memory_data.get('last_interacted') else None
            ),
            sentiment=memory_data.get('sentiment'),
            word_count=memory_data['word_count'],
            metadata=memory_data.get('metadata', {})
        )

        self.db.add(memory)
        self.db.flush()  # Get memory ID assigned

        # Import entities
        for entity_data in memory_data.get('entities', []):
            entity = Entity(
                memory_id=memory.id,
                text=entity_data['text'],
                type=entity_data['type'],
                start_pos=entity_data['start_pos'],
                end_pos=entity_data['end_pos']
            )
            self.db.add(entity)

        # Import keywords
        for keyword_data in memory_data.get('keywords', []):
            keyword = Keyword(
                memory_id=memory.id,
                keyword=keyword_data['keyword'],
                score=keyword_data['score']
            )
            self.db.add(keyword)

        # Import projection
        projection_data = memory_data.get('projection')
        if projection_data:
            projection = Projection(
                memory_id=memory.id,
                x=projection_data['x'],
                y=projection_data['y'],
                z=projection_data['z'],
                updated_at=datetime.utcnow()
            )
            self.db.add(projection)

        # Note: Edges will be imported in a second pass to ensure all memories exist
        self.db.commit()

        return True

    def import_edges(self, export_data: Dict[str, Any]) -> int:
        """
        Import edges in a second pass after all memories are imported.

        Args:
            export_data: Export data with edge information

        Returns:
            Number of edges imported
        """
        edge_count = 0
        edge_manager = EdgeManager(self.db)

        for memory_data in export_data['memories']:
            memory_id = uuid.UUID(memory_data['id'])

            # Check if memory was imported
            memory = self.db.query(Memory).filter(Memory.id == memory_id).first()
            if not memory:
                continue

            # Import edges
            for edge_data in memory_data.get('edges', []):
                try:
                    connected_id = uuid.UUID(edge_data['connected_memory_id'])

                    # Check if connected memory exists
                    connected = self.db.query(Memory).filter(Memory.id == connected_id).first()
                    if not connected:
                        continue

                    # Create edge based on type
                    edge_type = edge_data['edge_type']
                    weight = edge_data['weight']

                    if edge_type == 'entity':
                        edge_manager.create_entity_edge(memory_id, connected_id, weight)
                    elif edge_type == 'temporal':
                        edge_manager.create_temporal_edge(memory_id, connected_id, weight)
                    elif edge_type == 'interaction':
                        edge_manager.create_interaction_edge(memory_id, connected_id, weight)
                    elif edge_type == 'semantic':
                        edge_manager.create_semantic_edge(memory_id, connected_id, weight)

                    edge_count += 1

                except Exception as e:
                    logger.warning(f"Failed to import edge: {e}")

        self.db.commit()
        logger.info(f"Imported {edge_count} edges")
        return edge_count


def backup_faiss_index(backup_dir: Path) -> bool:
    """
    Create a backup of the FAISS index files.

    Args:
        backup_dir: Directory to store backup

    Returns:
        True if successful
    """
    try:
        backup_dir.mkdir(parents=True, exist_ok=True)

        faiss_index = get_faiss_index()
        index_dir = Path(faiss_index.index_dir)

        # Copy index files
        if index_dir.exists():
            for file in index_dir.glob("*"):
                shutil.copy2(file, backup_dir / file.name)

            logger.info(f"Backed up FAISS index to {backup_dir}")
            return True
        else:
            logger.warning(f"FAISS index directory not found: {index_dir}")
            return False

    except Exception as e:
        logger.error(f"Failed to backup FAISS index: {e}")
        return False


def restore_faiss_index(backup_dir: Path) -> bool:
    """
    Restore FAISS index from backup.

    Args:
        backup_dir: Directory containing backup

    Returns:
        True if successful
    """
    try:
        faiss_index = get_faiss_index()
        index_dir = Path(faiss_index.index_dir)

        # Ensure target directory exists
        index_dir.mkdir(parents=True, exist_ok=True)

        # Copy files from backup
        if backup_dir.exists():
            for file in backup_dir.glob("*"):
                shutil.copy2(file, index_dir / file.name)

            logger.info(f"Restored FAISS index from {backup_dir}")

            # Reload index
            faiss_index._load_from_disk()
            return True
        else:
            logger.error(f"Backup directory not found: {backup_dir}")
            return False

    except Exception as e:
        logger.error(f"Failed to restore FAISS index: {e}")
        return False
