"""add a new column id

Revision ID: 9fca1cc36136
Revises: 35db3d8470af
Create Date: 2025-10-09 16:08:52.818295

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "9fca1cc36136"
down_revision: Union[str, Sequence[str], None] = "35db3d8470af"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("users", sa.Column("user_id", sa.String(), nullable=True)),
    pass


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("users", "user_id")
    pass
