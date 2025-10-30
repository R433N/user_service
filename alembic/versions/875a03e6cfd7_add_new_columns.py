"""Add new columns

Revision ID: 875a03e6cfd7
Revises: 3e588a47adb0
Create Date: 2025-10-13 16:05:31.809659

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "875a03e6cfd7"
down_revision: Union[str, Sequence[str], None] = "3e588a47adb0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "users",
        sa.Column("id", sa.UUID(), nullable=False, primary_key=True, unique=True),
    ),
    op.alter_column(
        "users", sa.Column("name", nullable=False, primary_key=False, unique=True)
    ),
    op.add_column("users", sa.Column("email", sa.String(), nullable=False)),
    op.add_column("users", sa.Column("password", sa.String(), nullable=False)),
    sa.UniqueConstraint("id", "name", name="unique_users"),
    pass


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("users", "id"),
    op.drop_column("users", "email"),
    op.drop_column("users", "password"),
    pass
