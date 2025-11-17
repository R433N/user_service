"""add study_sessions table

Revision ID: fed2386df2bf
Revises: a1783dee73ed
Create Date: 2025-11-16 05:57:25.934245

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fed2386df2bf'
down_revision: Union[str, Sequence[str], None] = 'a1783dee73ed'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'study_sessions',
        sa.Column('id', sa.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('duration', sa.Integer(), nullable=False),
        sa.Column('completed', sa.Boolean(), nullable=False, default=False),
        sa.Column('timestamp', sa.DateTime(), nullable=False)
    )



def downgrade() -> None:
    op.drop_table('study_sessions')