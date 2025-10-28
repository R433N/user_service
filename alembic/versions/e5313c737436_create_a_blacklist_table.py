"""create a token table

Revision ID: e5313c737436
Revises: becb42d7f2da
Create Date: 2025-10-27 10:12:32.920340

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "e5313c737436"
down_revision: Union[str, Sequence[str], None] = "becb42d7f2da"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "token",
        sa.Column("id", sa.UUID(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("jwt", sa.String(), nullable=True),
        sa.Column("active", sa.Integer(), default=1, nullable=False),
        sa.Column("created_date", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_token_user"),
    )
    pass


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("token")
    pass
