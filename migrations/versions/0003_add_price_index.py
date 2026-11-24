"""add price index

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-30 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '0003'
down_revision: Union[str, Sequence[str], None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        'ix_listings_price',
        'listings',
        ['price'],
    )


def downgrade() -> None:
    op.drop_index('ix_listings_price', table_name='listings')
