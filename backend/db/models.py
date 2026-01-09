"""
SQLAlchemy ORM models for Memory Jar database schema.

This module defines the data models for:
- Memory: Core memory nodes with text, metadata, and interaction history
- Entity: Named entities extracted from memories (people, places, orgs, concepts)
- Keyword: Keywords extracted from memories with relevance scores
- Edge: Explicit relationships between memories (entity, temporal, interaction, semantic)
- Projection: 3D projection coordinates for visualization
"""

from datetime import datetime
from typing import List, Optional
import uuid

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    DateTime,
    ForeignKey,
    Index,
    CheckConstraint,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class Memory(Base):
    """
    Core memory node representing a user's note with semantic enrichment.

    Attributes:
        id: Unique identifier (UUID)
        raw_text: Original text content as submitted by user
        created_at: Timestamp when memory was created
        interaction_count: Number of times user has interacted with this memory
        last_interacted: Timestamp of most recent interaction
        sentiment: Sentiment score from -1 (negative) to 1 (positive)
        word_count: Number of words in the raw text
        metadata: Extensible JSONB field for additional properties (topics, tags, etc.)
    """

    __tablename__ = "memories"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )

    raw_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    interaction_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    last_interacted: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True,
    )

    sentiment: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )

    word_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    memory_metadata: Mapped[dict] = mapped_column(
        "metadata",  # Database column name stays 'metadata'
        JSONB,
        nullable=False,
        default=dict,
    )

    # Relationships
    entities: Mapped[List["Entity"]] = relationship(
        "Entity",
        back_populates="memory",
        cascade="all, delete-orphan",
    )

    keywords: Mapped[List["Keyword"]] = relationship(
        "Keyword",
        back_populates="memory",
        cascade="all, delete-orphan",
    )

    outgoing_edges: Mapped[List["Edge"]] = relationship(
        "Edge",
        foreign_keys="Edge.from_memory_id",
        back_populates="from_memory",
        cascade="all, delete-orphan",
    )

    incoming_edges: Mapped[List["Edge"]] = relationship(
        "Edge",
        foreign_keys="Edge.to_memory_id",
        back_populates="to_memory",
        cascade="all, delete-orphan",
    )

    projection: Mapped[Optional["Projection"]] = relationship(
        "Projection",
        back_populates="memory",
        uselist=False,
        cascade="all, delete-orphan",
    )

    # Indexes
    __table_args__ = (
        Index("ix_memories_created_at", "created_at"),
        Index("ix_memories_last_interacted", "last_interacted"),
        Index("ix_memories_metadata", "metadata", postgresql_using="gin"),
        CheckConstraint(
            "sentiment >= -1.0 AND sentiment <= 1.0",
            name="check_sentiment_range",
        ),
        CheckConstraint(
            "word_count >= 0",
            name="check_word_count_positive",
        ),
        CheckConstraint(
            "interaction_count >= 0",
            name="check_interaction_count_positive",
        ),
    )

    def __repr__(self) -> str:
        return f"<Memory(id={self.id}, created_at={self.created_at}, word_count={self.word_count})>"


class Entity(Base):
    """
    Named entity extracted from a memory using NLP.

    Attributes:
        id: Auto-incrementing primary key
        memory_id: Foreign key to parent memory
        text: The entity text (e.g., "New York", "Apple Inc.")
        type: Entity type (PERSON, ORG, GPE, PRODUCT, etc. from spaCy)
        start_pos: Character position where entity starts in raw_text
        end_pos: Character position where entity ends in raw_text
    """

    __tablename__ = "entities"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    memory_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("memories.id", ondelete="CASCADE"),
        nullable=False,
    )

    text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    start_pos: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    end_pos: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # Relationships
    memory: Mapped["Memory"] = relationship(
        "Memory",
        back_populates="entities",
    )

    # Indexes
    __table_args__ = (
        Index("ix_entities_memory_id", "memory_id"),
        Index("ix_entities_text", "text"),
        Index("ix_entities_type", "type"),
        CheckConstraint(
            "start_pos >= 0 AND end_pos > start_pos",
            name="check_entity_positions",
        ),
    )

    def __repr__(self) -> str:
        return f"<Entity(id={self.id}, text='{self.text}', type={self.type})>"


class Keyword(Base):
    """
    Keyword extracted from a memory using TF-IDF or RAKE.

    Attributes:
        id: Auto-incrementing primary key
        memory_id: Foreign key to parent memory
        keyword: The keyword/phrase text
        score: Relevance score (higher = more important)
    """

    __tablename__ = "keywords"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    memory_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("memories.id", ondelete="CASCADE"),
        nullable=False,
    )

    keyword: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    # Relationships
    memory: Mapped["Memory"] = relationship(
        "Memory",
        back_populates="keywords",
    )

    # Indexes
    __table_args__ = (
        Index("ix_keywords_memory_id", "memory_id"),
        Index("ix_keywords_keyword", "keyword"),
        Index("ix_keywords_score", "score"),
        CheckConstraint(
            "score >= 0.0",
            name="check_score_positive",
        ),
    )

    def __repr__(self) -> str:
        return f"<Keyword(id={self.id}, keyword='{self.keyword}', score={self.score})>"


class Edge(Base):
    """
    Explicit relationship between two memories.

    Edge types:
        - entity: Memories share a named entity
        - temporal: Memories created close in time (within 24 hours)
        - interaction: User interacted with both memories in same session
        - semantic: Manually created or algorithmically detected semantic link

    Attributes:
        id: Auto-incrementing primary key
        from_memory_id: Source memory UUID
        to_memory_id: Target memory UUID
        edge_type: Type of relationship (entity, temporal, interaction, semantic)
        weight: Edge strength (0.0 to 1.0+, higher = stronger connection)
        created_at: Timestamp when edge was created
    """

    __tablename__ = "edges"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    from_memory_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("memories.id", ondelete="CASCADE"),
        nullable=False,
    )

    to_memory_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("memories.id", ondelete="CASCADE"),
        nullable=False,
    )

    edge_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    weight: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=1.0,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    # Relationships
    from_memory: Mapped["Memory"] = relationship(
        "Memory",
        foreign_keys=[from_memory_id],
        back_populates="outgoing_edges",
    )

    to_memory: Mapped["Memory"] = relationship(
        "Memory",
        foreign_keys=[to_memory_id],
        back_populates="incoming_edges",
    )

    # Indexes and constraints
    __table_args__ = (
        Index("ix_edges_from_memory_id", "from_memory_id"),
        Index("ix_edges_to_memory_id", "to_memory_id"),
        Index("ix_edges_edge_type", "edge_type"),
        Index("ix_edges_created_at", "created_at"),
        # Composite index for common query pattern
        Index("ix_edges_from_type", "from_memory_id", "edge_type"),
        CheckConstraint(
            "weight > 0.0",
            name="check_weight_positive",
        ),
        CheckConstraint(
            "from_memory_id != to_memory_id",
            name="check_no_self_edges",
        ),
        CheckConstraint(
            "edge_type IN ('entity', 'temporal', 'interaction', 'semantic')",
            name="check_valid_edge_type",
        ),
    )

    def __repr__(self) -> str:
        return f"<Edge(id={self.id}, type={self.edge_type}, weight={self.weight})>"


class Projection(Base):
    """
    3D projection coordinates for visualizing a memory in reduced dimensional space.

    Uses UMAP to project 768-dimensional embeddings to 3D for visualization.

    Attributes:
        memory_id: Foreign key to memory (also primary key)
        x: X coordinate in 3D space
        y: Y coordinate in 3D space
        z: Z coordinate in 3D space
        updated_at: Timestamp when projection was last computed
    """

    __tablename__ = "projections"

    memory_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("memories.id", ondelete="CASCADE"),
        primary_key=True,
    )

    x: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    y: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    z: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    # Relationships
    memory: Mapped["Memory"] = relationship(
        "Memory",
        back_populates="projection",
    )

    # Indexes
    __table_args__ = (
        Index("ix_projections_updated_at", "updated_at"),
    )

    def __repr__(self) -> str:
        return f"<Projection(memory_id={self.memory_id}, x={self.x}, y={self.y}, z={self.z})>"
