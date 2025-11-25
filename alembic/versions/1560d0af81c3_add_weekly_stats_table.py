"""Add weekly_stats table

Revision ID: 1560d0af81c3
Revises: f09cb6d5c700
Create Date: 2025-11-25 03:35:10.408318

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '1560d0af81c3'
down_revision: Union[str, Sequence[str], None] = 'f09cb6d5c700'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('weekly_stats',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('week_start', sa.DateTime(), nullable=False),
    sa.Column('week_end', sa.DateTime(), nullable=False),
    sa.Column('total_minutes', sa.Integer(), nullable=False),
    sa.Column('completed_sessions', sa.Integer(), nullable=False),
    sa.Column('total_sessions', sa.Integer(), nullable=False),
    sa.Column('rank', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_user_week', 'weekly_stats', ['user_id', 'week_start'], unique=False)
    op.create_index(op.f('ix_weekly_stats_user_id'), 'weekly_stats', ['user_id'], unique=False)
    

def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_weekly_stats_user_id'), table_name='weekly_stats')
    op.drop_index('idx_user_week', table_name='weekly_stats')
    op.drop_table('weekly_stats')
