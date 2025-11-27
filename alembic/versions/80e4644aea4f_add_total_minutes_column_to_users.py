"""add total_minutes column to users

Revision ID: 80e4644aea4f
Revises: a0e3f1005cd8
Create Date: 2025-11-09 13:26:00.361302

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "80e4644aea4f"
down_revision: Union[str, Sequence[str], None] = "a0e3f1005cd8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "users",
        sa.Column(
            "total_seconds", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("users", "total_seconds")
