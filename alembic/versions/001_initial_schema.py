"""Initial schema with memories, entities, keywords, edges, and projections tables

Revision ID: 001
Revises:
Create Date: 2026-01-09 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Create all tables for the Memory Jar schema.
    """
    # Create memories table
    op.create_table(
        'memories',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('raw_text', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('interaction_count', sa.Integer(), nullable=False),
        sa.Column('last_interacted', sa.DateTime(), nullable=True),
        sa.Column('sentiment', sa.Float(), nullable=True),
        sa.Column('word_count', sa.Integer(), nullable=False),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.CheckConstraint('sentiment >= -1.0 AND sentiment <= 1.0', name='check_sentiment_range'),
        sa.CheckConstraint('word_count >= 0', name='check_word_count_positive'),
        sa.CheckConstraint('interaction_count >= 0', name='check_interaction_count_positive'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_memories_created_at', 'memories', ['created_at'], unique=False)
    op.create_index('ix_memories_last_interacted', 'memories', ['last_interacted'], unique=False)
    op.create_index('ix_memories_metadata', 'memories', ['metadata'], unique=False, postgresql_using='gin')

    # Create entities table
    op.create_table(
        'entities',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('memory_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('type', sa.String(length=50), nullable=False),
        sa.Column('start_pos', sa.Integer(), nullable=False),
        sa.Column('end_pos', sa.Integer(), nullable=False),
        sa.CheckConstraint('start_pos >= 0 AND end_pos > start_pos', name='check_entity_positions'),
        sa.ForeignKeyConstraint(['memory_id'], ['memories.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_entities_memory_id', 'entities', ['memory_id'], unique=False)
    op.create_index('ix_entities_text', 'entities', ['text'], unique=False)
    op.create_index('ix_entities_type', 'entities', ['type'], unique=False)

    # Create keywords table
    op.create_table(
        'keywords',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('memory_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('keyword', sa.Text(), nullable=False),
        sa.Column('score', sa.Float(), nullable=False),
        sa.CheckConstraint('score >= 0.0', name='check_score_positive'),
        sa.ForeignKeyConstraint(['memory_id'], ['memories.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_keywords_memory_id', 'keywords', ['memory_id'], unique=False)
    op.create_index('ix_keywords_keyword', 'keywords', ['keyword'], unique=False)
    op.create_index('ix_keywords_score', 'keywords', ['score'], unique=False)

    # Create edges table
    op.create_table(
        'edges',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('from_memory_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('to_memory_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('edge_type', sa.String(length=50), nullable=False),
        sa.Column('weight', sa.Float(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint('weight > 0.0', name='check_weight_positive'),
        sa.CheckConstraint('from_memory_id != to_memory_id', name='check_no_self_edges'),
        sa.CheckConstraint("edge_type IN ('entity', 'temporal', 'interaction', 'semantic')", name='check_valid_edge_type'),
        sa.ForeignKeyConstraint(['from_memory_id'], ['memories.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['to_memory_id'], ['memories.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_edges_from_memory_id', 'edges', ['from_memory_id'], unique=False)
    op.create_index('ix_edges_to_memory_id', 'edges', ['to_memory_id'], unique=False)
    op.create_index('ix_edges_edge_type', 'edges', ['edge_type'], unique=False)
    op.create_index('ix_edges_created_at', 'edges', ['created_at'], unique=False)
    op.create_index('ix_edges_from_type', 'edges', ['from_memory_id', 'edge_type'], unique=False)

    # Create projections table
    op.create_table(
        'projections',
        sa.Column('memory_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('x', sa.Float(), nullable=False),
        sa.Column('y', sa.Float(), nullable=False),
        sa.Column('z', sa.Float(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['memory_id'], ['memories.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('memory_id')
    )
    op.create_index('ix_projections_updated_at', 'projections', ['updated_at'], unique=False)


def downgrade() -> None:
    """
    Drop all tables in reverse order.
    """
    op.drop_index('ix_projections_updated_at', table_name='projections')
    op.drop_table('projections')

    op.drop_index('ix_edges_from_type', table_name='edges')
    op.drop_index('ix_edges_created_at', table_name='edges')
    op.drop_index('ix_edges_edge_type', table_name='edges')
    op.drop_index('ix_edges_to_memory_id', table_name='edges')
    op.drop_index('ix_edges_from_memory_id', table_name='edges')
    op.drop_table('edges')

    op.drop_index('ix_keywords_score', table_name='keywords')
    op.drop_index('ix_keywords_keyword', table_name='keywords')
    op.drop_index('ix_keywords_memory_id', table_name='keywords')
    op.drop_table('keywords')

    op.drop_index('ix_entities_type', table_name='entities')
    op.drop_index('ix_entities_text', table_name='entities')
    op.drop_index('ix_entities_memory_id', table_name='entities')
    op.drop_table('entities')

    op.drop_index('ix_memories_metadata', table_name='memories', postgresql_using='gin')
    op.drop_index('ix_memories_last_interacted', table_name='memories')
    op.drop_index('ix_memories_created_at', table_name='memories')
    op.drop_table('memories')
