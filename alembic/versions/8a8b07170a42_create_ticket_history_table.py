"""restore migration history without changing the database

Revision ID: 8a8b07170a42
Revises: 1580991b8a9d
"""

from typing import Union

revision: str = "8a8b07170a42"
down_revision: Union[str, None] = "1580991b8a9d"
branch_labels: Union[str, None] = None
depends_on: Union[str, None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
