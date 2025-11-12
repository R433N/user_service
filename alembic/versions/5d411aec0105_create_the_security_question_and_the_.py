"""create the security question and the answer column

Revision ID: 5d411aec0105
Revises: 80e4644aea4f
Create Date: 2025-11-11 16:39:31.771586

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "5d411aec0105"
down_revision: Union[str, Sequence[str], None] = "80e4644aea4f"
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
