"""add outbox event_id

Revision ID: a3f8c21d9b4e
Revises: feb606f95fce
Create Date: 2026-12-28 12:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a3f8c21d9b4e'
down_revision: Union[str, Sequence[str], None] = 'feb606f95fce'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('outbox', sa.Column('event_id', sa.BigInteger(), nullable=True))
    op.create_foreign_key(
        'outbox_event_id_fkey', 'outbox', 'events', ['event_id'], ['id'], ondelete='CASCADE'
    )
    op.create_index('outbox_event_id_idx', 'outbox', ['event_id'])


def downgrade() -> None:
    op.drop_index('outbox_event_id_idx', table_name='outbox')
    op.drop_constraint('outbox_event_id_fkey', 'outbox', type_='foreignkey')
    op.drop_column('outbox', 'event_id')
