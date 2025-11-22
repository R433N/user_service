"""create Room table

Revision ID: f09cb6d5c700
Revises: aefdcccb67cf
Create Date: 2025-11-21 15:20:43.064247

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f09cb6d5c700"
down_revision: Union[str, Sequence[str], None] = "aefdcccb67cf"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "study_sessions",
        sa.Column("id", sa.UUID(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("room_id", sa.UUID(), nullable=False),
        sa.Column("start_time", sa.DateTime(), nullable=True),
        sa.Column("end_time", sa.DateTime(), nullable=True),
        sa.Column("status", sa.Integer(), nullable=False),
        sa.Column("created_time", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_participants_id"),
        sa.ForeignKeyConstraint(["room_id"], ["room.id"], name="fk_room_id"),
    )
    pass


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("study_sessions")
    pass
