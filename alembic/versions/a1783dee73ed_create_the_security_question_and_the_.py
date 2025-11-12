"""create the security question and the answer column

Revision ID: a1783dee73ed
Revises: 80e4644aea4f
Create Date: 2025-11-12 00:33:38.581434

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a1783dee73ed"
down_revision: Union[str, Sequence[str], None] = "80e4644aea4f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "users",
        sa.Column("security_question", sa.Integer(), nullable=True),
    ),
    op.add_column(
        "users",
        sa.Column("security_answer", sa.String(), nullable=True),
    ),
    pass


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("users", "security_question"),
    op.drop_column("users", "security_answer"),
    pass
