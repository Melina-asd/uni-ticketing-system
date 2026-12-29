"""add ticket tracking number

Revision ID: 5f5af521efdb
Revises: 8a8b07170a42
Create Date: 2026-12-29 14:49:56.315281
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "5f5af521efdb"
down_revision: Union[str, None] = "8a8b07170a42"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add the column temporarily as nullable.
    op.add_column(
        "tickets",
        sa.Column("tracking_number", sa.String(length=32), nullable=True),
    )

    # Generate tracking numbers for existing tickets.
    op.execute(
        """
        UPDATE tickets
        SET tracking_number = 'TKT-' || id::text
        WHERE tracking_number IS NULL
        """
    )

    # Make the column required and unique.
    op.alter_column(
        "tickets",
        "tracking_number",
        existing_type=sa.String(length=32),
        nullable=False,
    )

    op.create_index(
        "ix_tickets_tracking_number",
        "tickets",
        ["tracking_number"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_tickets_tracking_number", table_name="tickets")
    op.drop_column("tickets", "tracking_number")