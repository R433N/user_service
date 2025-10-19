"""Add a new tier columns

Revision ID: becb42d7f2da
Revises: 3f9a405e096b
Create Date: 2025-10-19 11:02:16.172694

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "becb42d7f2da"
down_revision: Union[str, Sequence[str], None] = "3f9a405e096b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "users", sa.Column("tier", sa.Integer(), nullable=False, server_default="1")
    ),
    pass


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("users", "tier")
    pass
