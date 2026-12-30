"""add user account management fields

Revision ID: f361e8727d64
Revises: 5f5af521efdb
Create Date: 2026-12-30 10:08:36.823467

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f361e8727d64'
down_revision: Union[str, None] = '5f5af521efdb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )

    op.add_column(
        "users",
        sa.Column(
            "coordinates_queue",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )

def downgrade() -> None:
    op.drop_column("users", "coordinates_queue")
    op.drop_column("users", "is_active")