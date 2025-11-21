"""Create the study_sessions table

Revision ID: aefdcccb67cf
Revises: a1783dee73ed
Create Date: 2025-11-16 21:05:01.225982

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "aefdcccb67cf"
down_revision: Union[str, Sequence[str], None] = "a1783dee73ed"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "study_sessions",
        sa.Column("id", sa.UUID(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("start_time", sa.DateTime(), nullable=False),
        sa.Column("end_time", sa.DateTime(), nullable=False),
        sa.Column("created_time", sa.DateTime(), nullable=False),
        sa.Column("project_name", sa.String(), nullable=False),
        sa.Column("session_code", sa.String(), nullable=False),
        sa.Column("master", sa.Integer(), nullable=False),
    )
    pass


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("study_sessions")
    pass
