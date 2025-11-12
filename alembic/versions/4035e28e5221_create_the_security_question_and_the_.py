"""create the security question and the answer column

Revision ID: 4035e28e5221
Revises: 80e4644aea4f
Create Date: 2025-11-11 20:43:55.071672

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "4035e28e5221"
down_revision: Union[str, Sequence[str], None] = "80e4644aea4f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "users",
        sa.Column("security_question", sa.Integer(), nullable=False),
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
