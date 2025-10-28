"""create rate limit columne

Revision ID: 3b29e8525e79
Revises: e5313c737436
Create Date: 2025-10-28 12:29:00.028354

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "3b29e8525e79"
down_revision: Union[str, Sequence[str], None] = "e5313c737436"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "token", sa.Column("counter", sa.Integer(), nullable=False, default=0)
    )
    pass


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("token", "counter")
    pass
