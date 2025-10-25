"""Add a new JWT column

Revision ID: 0b4d31eb381c
Revises: becb42d7f2da
Create Date: 2025-10-24 18:20:26.279706

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0b4d31eb381c"
down_revision: Union[str, Sequence[str], None] = "becb42d7f2da"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("users", sa.Column("jwt", sa.String(), nullable=True)),
    pass


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("users", "jwt")
    pass
