"""
Edge management module for creating and querying memory relationships.

This module handles:
- Entity edge creation (co-occurrence detection)
- Temporal edge creation (24-hour window with decay)
- Interaction edge creation and strengthening
- Edge queries and weight updates
"""
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple
import uuid

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from backend.db.models import Memory, Entity, Edge

logger = logging.getLogger(__name__)


class EdgeManager:
    """
    Manages explicit edges between memories in the graph.

    Edge types:
    - entity: Memories share a named entity (weight = 1.0)
    - temporal: Memories created within 24 hours (weight decays with time)
    - interaction: User interacted with both in same session (weight increases with each interaction)
    - semantic: Manually created semantic links (custom weight)
    """

    # Edge type constants
    EDGE_TYPE_ENTITY = "entity"
    EDGE_TYPE_TEMPORAL = "temporal"
    EDGE_TYPE_INTERACTION = "interaction"
    EDGE_TYPE_SEMANTIC = "semantic"

    # Default weights
    ENTITY_WEIGHT = 1.0
    INTERACTION_BASE_WEIGHT = 1.0
    INTERACTION_INCREMENT = 0.5
    TEMPORAL_WINDOW_HOURS = 24

    def __init__(self, db_session: Session):
        """
        Initialize edge manager.

        Args:
            db_session: SQLAlchemy database session
        """
        self.db = db_session

    def create_entity_edges(self, memory_id: uuid.UUID) -> int:
        """
        Create entity edges between a memory and all memories sharing named entities.

        Finds all memories that share at least one entity with the given memory
        and creates entity edges with weight 1.0.

        Args:
            memory_id: UUID of the memory to create edges for

        Returns:
            Number of edges created
        """
        try:
            # Get memory with entities
            memory = self.db.query(Memory).filter(Memory.id == memory_id).first()
            if not memory:
                logger.warning(f"Memory {memory_id} not found")
                return 0

            if not memory.entities:
                logger.debug(f"Memory {memory_id} has no entities")
                return 0

            # Get entity texts from this memory
            entity_texts = [e.text.lower() for e in memory.entities]

            # Find all other memories that share any of these entities
            related_memories = (
                self.db.query(Memory)
                .join(Entity)
                .filter(
                    and_(
                        Memory.id != memory_id,
                        Entity.text.in_(entity_texts)
                    )
                )
                .distinct()
                .all()
            )

            edges_created = 0
            for related_memory in related_memories:
                # Check if edge already exists
                existing_edge = (
                    self.db.query(Edge)
                    .filter(
                        and_(
                            or_(
                                and_(
                                    Edge.from_memory_id == memory_id,
                                    Edge.to_memory_id == related_memory.id
                                ),
                                and_(
                                    Edge.from_memory_id == related_memory.id,
                                    Edge.to_memory_id == memory_id
                                )
                            ),
                            Edge.edge_type == self.EDGE_TYPE_ENTITY
                        )
                    )
                    .first()
                )

                if existing_edge:
                    logger.debug(
                        f"Entity edge already exists between {memory_id} and {related_memory.id}"
                    )
                    continue

                # Create new entity edge
                edge = Edge(
                    from_memory_id=memory_id,
                    to_memory_id=related_memory.id,
                    edge_type=self.EDGE_TYPE_ENTITY,
                    weight=self.ENTITY_WEIGHT,
                    created_at=datetime.utcnow()
                )
                self.db.add(edge)
                edges_created += 1

                logger.debug(f"Created entity edge: {memory_id} -> {related_memory.id}")

            if edges_created > 0:
                self.db.commit()
                logger.info(f"Created {edges_created} entity edges for memory {memory_id}")

            return edges_created

        except Exception as e:
            logger.error(f"Failed to create entity edges for {memory_id}: {e}")
            self.db.rollback()
            return 0

    def create_temporal_edges(self, memory_id: uuid.UUID) -> int:
        """
        Create temporal edges between a memory and memories created within 24 hours.

        Edge weight decays based on time distance:
        - 0 hours: weight = 1.0
        - 12 hours: weight = 0.5
        - 24 hours: weight = 0.1

        Args:
            memory_id: UUID of the memory to create edges for

        Returns:
            Number of edges created
        """
        try:
            # Get memory
            memory = self.db.query(Memory).filter(Memory.id == memory_id).first()
            if not memory:
                logger.warning(f"Memory {memory_id} not found")
                return 0

            # Find memories within 24-hour window
            time_window_start = memory.created_at - timedelta(hours=self.TEMPORAL_WINDOW_HOURS)
            time_window_end = memory.created_at + timedelta(hours=self.TEMPORAL_WINDOW_HOURS)

            nearby_memories = (
                self.db.query(Memory)
                .filter(
                    and_(
                        Memory.id != memory_id,
                        Memory.created_at >= time_window_start,
                        Memory.created_at <= time_window_end
                    )
                )
                .all()
            )

            edges_created = 0
            for nearby_memory in nearby_memories:
                # Calculate time distance in hours
                time_diff = abs((nearby_memory.created_at - memory.created_at).total_seconds() / 3600)

                # Calculate weight with exponential decay
                weight = self._calculate_temporal_weight(time_diff)

                # Check if edge already exists
                existing_edge = (
                    self.db.query(Edge)
                    .filter(
                        and_(
                            or_(
                                and_(
                                    Edge.from_memory_id == memory_id,
                                    Edge.to_memory_id == nearby_memory.id
                                ),
                                and_(
                                    Edge.from_memory_id == nearby_memory.id,
                                    Edge.to_memory_id == memory_id
                                )
                            ),
                            Edge.edge_type == self.EDGE_TYPE_TEMPORAL
                        )
                    )
                    .first()
                )

                if existing_edge:
                    logger.debug(
                        f"Temporal edge already exists between {memory_id} and {nearby_memory.id}"
                    )
                    continue

                # Create new temporal edge
                edge = Edge(
                    from_memory_id=memory_id,
                    to_memory_id=nearby_memory.id,
                    edge_type=self.EDGE_TYPE_TEMPORAL,
                    weight=weight,
                    created_at=datetime.utcnow()
                )
                self.db.add(edge)
                edges_created += 1

                logger.debug(
                    f"Created temporal edge: {memory_id} -> {nearby_memory.id} "
                    f"(time_diff={time_diff:.2f}h, weight={weight:.3f})"
                )

            if edges_created > 0:
                self.db.commit()
                logger.info(f"Created {edges_created} temporal edges for memory {memory_id}")

            return edges_created

        except Exception as e:
            logger.error(f"Failed to create temporal edges for {memory_id}: {e}")
            self.db.rollback()
            return 0

    def _calculate_temporal_weight(self, time_diff_hours: float) -> float:
        """
        Calculate temporal edge weight based on time distance.

        Uses exponential decay: weight = exp(-time_diff / 8)
        This gives:
        - 0 hours: weight = 1.0
        - 8 hours: weight = 0.368
        - 16 hours: weight = 0.135
        - 24 hours: weight = 0.05

        Args:
            time_diff_hours: Time difference in hours

        Returns:
            Edge weight between 0 and 1
        """
        import math

        # Exponential decay with 8-hour half-life
        decay_rate = 8.0
        weight = math.exp(-time_diff_hours / decay_rate)

        # Clamp to minimum of 0.01 for edges within window
        return max(0.01, min(1.0, weight))

    def create_interaction_edge(
        self,
        memory_id1: uuid.UUID,
        memory_id2: uuid.UUID
    ) -> bool:
        """
        Create or strengthen an interaction edge between two memories.

        If edge exists, increases weight by INTERACTION_INCREMENT.
        Otherwise, creates new edge with INTERACTION_BASE_WEIGHT.

        Args:
            memory_id1: First memory UUID
            memory_id2: Second memory UUID

        Returns:
            True if edge was created or updated, False otherwise
        """
        if memory_id1 == memory_id2:
            logger.warning("Cannot create interaction edge with same memory")
            return False

        try:
            # Check if edge already exists (either direction)
            existing_edge = (
                self.db.query(Edge)
                .filter(
                    and_(
                        or_(
                            and_(
                                Edge.from_memory_id == memory_id1,
                                Edge.to_memory_id == memory_id2
                            ),
                            and_(
                                Edge.from_memory_id == memory_id2,
                                Edge.to_memory_id == memory_id1
                            )
                        ),
                        Edge.edge_type == self.EDGE_TYPE_INTERACTION
                    )
                )
                .first()
            )

            if existing_edge:
                # Strengthen existing edge
                existing_edge.weight += self.INTERACTION_INCREMENT
                logger.debug(
                    f"Strengthened interaction edge: {existing_edge.from_memory_id} -> "
                    f"{existing_edge.to_memory_id} (new weight={existing_edge.weight:.2f})"
                )
            else:
                # Create new interaction edge
                edge = Edge(
                    from_memory_id=memory_id1,
                    to_memory_id=memory_id2,
                    edge_type=self.EDGE_TYPE_INTERACTION,
                    weight=self.INTERACTION_BASE_WEIGHT,
                    created_at=datetime.utcnow()
                )
                self.db.add(edge)
                logger.debug(f"Created interaction edge: {memory_id1} -> {memory_id2}")

            self.db.commit()
            return True

        except Exception as e:
            logger.error(f"Failed to create interaction edge: {e}")
            self.db.rollback()
            return False

    def create_semantic_edge(
        self,
        memory_id1: uuid.UUID,
        memory_id2: uuid.UUID,
        weight: float = 1.0
    ) -> bool:
        """
        Create a manual semantic edge between two memories.

        Args:
            memory_id1: First memory UUID
            memory_id2: Second memory UUID
            weight: Edge weight (default 1.0)

        Returns:
            True if edge was created, False otherwise
        """
        if memory_id1 == memory_id2:
            logger.warning("Cannot create semantic edge with same memory")
            return False

        if weight <= 0:
            logger.warning(f"Invalid weight {weight}, must be positive")
            return False

        try:
            # Check if edge already exists
            existing_edge = (
                self.db.query(Edge)
                .filter(
                    and_(
                        or_(
                            and_(
                                Edge.from_memory_id == memory_id1,
                                Edge.to_memory_id == memory_id2
                            ),
                            and_(
                                Edge.from_memory_id == memory_id2,
                                Edge.to_memory_id == memory_id1
                            )
                        ),
                        Edge.edge_type == self.EDGE_TYPE_SEMANTIC
                    )
                )
                .first()
            )

            if existing_edge:
                logger.warning(
                    f"Semantic edge already exists between {memory_id1} and {memory_id2}"
                )
                return False

            # Create new semantic edge
            edge = Edge(
                from_memory_id=memory_id1,
                to_memory_id=memory_id2,
                edge_type=self.EDGE_TYPE_SEMANTIC,
                weight=weight,
                created_at=datetime.utcnow()
            )
            self.db.add(edge)
            self.db.commit()

            logger.info(f"Created semantic edge: {memory_id1} -> {memory_id2} (weight={weight})")
            return True

        except Exception as e:
            logger.error(f"Failed to create semantic edge: {e}")
            self.db.rollback()
            return False

    def get_edges_for_memory(
        self,
        memory_id: uuid.UUID,
        edge_type: Optional[str] = None
    ) -> List[Tuple[uuid.UUID, str, float]]:
        """
        Get all edges connected to a memory.

        Args:
            memory_id: Memory UUID
            edge_type: Optional filter by edge type

        Returns:
            List of (connected_memory_id, edge_type, weight) tuples
        """
        try:
            query = self.db.query(Edge).filter(
                or_(
                    Edge.from_memory_id == memory_id,
                    Edge.to_memory_id == memory_id
                )
            )

            if edge_type:
                query = query.filter(Edge.edge_type == edge_type)

            edges = query.all()

            results = []
            for edge in edges:
                # Determine connected memory ID (the one that's not memory_id)
                connected_id = (
                    edge.to_memory_id
                    if edge.from_memory_id == memory_id
                    else edge.from_memory_id
                )

                results.append((connected_id, edge.edge_type, edge.weight))

            logger.debug(f"Found {len(results)} edges for memory {memory_id}")
            return results

        except Exception as e:
            logger.error(f"Failed to get edges for memory {memory_id}: {e}")
            return []

    def get_edges_by_type(
        self,
        memory_id: uuid.UUID,
        edge_type: str
    ) -> List[Tuple[uuid.UUID, float]]:
        """
        Get edges of a specific type connected to a memory.

        Args:
            memory_id: Memory UUID
            edge_type: Edge type to filter by

        Returns:
            List of (connected_memory_id, weight) tuples
        """
        edges = self.get_edges_for_memory(memory_id, edge_type=edge_type)
        return [(conn_id, weight) for conn_id, _, weight in edges]

    def update_edge_weight(
        self,
        memory_id1: uuid.UUID,
        memory_id2: uuid.UUID,
        edge_type: str,
        new_weight: float
    ) -> bool:
        """
        Update the weight of an existing edge.

        Args:
            memory_id1: First memory UUID
            memory_id2: Second memory UUID
            edge_type: Type of edge to update
            new_weight: New weight value

        Returns:
            True if updated, False otherwise
        """
        if new_weight <= 0:
            logger.warning(f"Invalid weight {new_weight}, must be positive")
            return False

        try:
            edge = (
                self.db.query(Edge)
                .filter(
                    and_(
                        or_(
                            and_(
                                Edge.from_memory_id == memory_id1,
                                Edge.to_memory_id == memory_id2
                            ),
                            and_(
                                Edge.from_memory_id == memory_id2,
                                Edge.to_memory_id == memory_id1
                            )
                        ),
                        Edge.edge_type == edge_type
                    )
                )
                .first()
            )

            if not edge:
                logger.warning(
                    f"Edge not found: {memory_id1} <-> {memory_id2} (type={edge_type})"
                )
                return False

            old_weight = edge.weight
            edge.weight = new_weight
            self.db.commit()

            logger.info(
                f"Updated edge weight: {memory_id1} <-> {memory_id2} "
                f"(type={edge_type}, {old_weight:.2f} -> {new_weight:.2f})"
            )
            return True

        except Exception as e:
            logger.error(f"Failed to update edge weight: {e}")
            self.db.rollback()
            return False

    def delete_edge(
        self,
        memory_id1: uuid.UUID,
        memory_id2: uuid.UUID,
        edge_type: str
    ) -> bool:
        """
        Delete an edge between two memories.

        Args:
            memory_id1: First memory UUID
            memory_id2: Second memory UUID
            edge_type: Type of edge to delete

        Returns:
            True if deleted, False otherwise
        """
        try:
            edge = (
                self.db.query(Edge)
                .filter(
                    and_(
                        or_(
                            and_(
                                Edge.from_memory_id == memory_id1,
                                Edge.to_memory_id == memory_id2
                            ),
                            and_(
                                Edge.from_memory_id == memory_id2,
                                Edge.to_memory_id == memory_id1
                            )
                        ),
                        Edge.edge_type == edge_type
                    )
                )
                .first()
            )

            if not edge:
                logger.warning(
                    f"Edge not found: {memory_id1} <-> {memory_id2} (type={edge_type})"
                )
                return False

            self.db.delete(edge)
            self.db.commit()

            logger.info(f"Deleted edge: {memory_id1} <-> {memory_id2} (type={edge_type})")
            return True

        except Exception as e:
            logger.error(f"Failed to delete edge: {e}")
            self.db.rollback()
            return False

    def get_edge_stats(self, memory_id: uuid.UUID) -> Dict[str, int]:
        """
        Get statistics about edges for a memory.

        Args:
            memory_id: Memory UUID

        Returns:
            Dictionary with edge counts by type
        """
        try:
            edges = self.get_edges_for_memory(memory_id)

            stats = {
                self.EDGE_TYPE_ENTITY: 0,
                self.EDGE_TYPE_TEMPORAL: 0,
                self.EDGE_TYPE_INTERACTION: 0,
                self.EDGE_TYPE_SEMANTIC: 0,
                'total': len(edges)
            }

            for _, edge_type, _ in edges:
                stats[edge_type] = stats.get(edge_type, 0) + 1

            return stats

        except Exception as e:
            logger.error(f"Failed to get edge stats for {memory_id}: {e}")
            return {}

    def create_all_edges_for_memory(self, memory_id: uuid.UUID) -> Dict[str, int]:
        """
        Create all applicable edges (entity and temporal) for a memory.

        This is typically called after a new memory is added.

        Args:
            memory_id: Memory UUID

        Returns:
            Dictionary with counts of edges created by type
        """
        entity_count = self.create_entity_edges(memory_id)
        temporal_count = self.create_temporal_edges(memory_id)

        result = {
            self.EDGE_TYPE_ENTITY: entity_count,
            self.EDGE_TYPE_TEMPORAL: temporal_count,
            'total': entity_count + temporal_count
        }

        logger.info(
            f"Created edges for memory {memory_id}: "
            f"{entity_count} entity, {temporal_count} temporal"
        )

        return result
