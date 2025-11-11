"""add security question and answer column

Revision ID: 2625c1f48f6f
Revises: a0e3f1005cd8
Create Date: 2025-11-10 19:24:15.684798

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "2625c1f48f6f"
down_revision: Union[str, Sequence[str], None] = "a0e3f1005cd8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "users",
        sa.Column("security_qeustion", sa.Integer(), nullable=False),
    ),
    op.add_column(
        "users",
        sa.Column("security_answer", sa.String(), nullable=False),
    ),
    pass


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("users", "security_question"),
    op.drop_column("users", "security_answer"),
    pass
