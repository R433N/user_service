"""Add a friendship table

Revision ID: a0e3f1005cd8
Revises: e5313c737436
Create Date: 2025-11-02 23:34:25.049433

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a0e3f1005cd8"
down_revision: Union[str, Sequence[str], None] = "e5313c737436"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "friendships",
        sa.Column(
            "id",
            sa.UUID(as_uuid=True),
            primary_key=True,
            default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("requester_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("addressee_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="pending"),
        sa.Column(
            "sent_timestamp",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    pass


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("friendships")
    pass
