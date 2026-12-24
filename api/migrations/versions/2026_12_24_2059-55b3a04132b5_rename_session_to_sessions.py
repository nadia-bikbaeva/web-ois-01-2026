"""rename session to sessions

Revision ID: 55b3a04132b5
Revises: 7222c5e25ea9
Create Date: 2026-12-24 20:59:38.035529

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '55b3a04132b5'
down_revision: Union[str, Sequence[str], None] = '7222c5e25ea9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # модель AuthSession в уроке 6 называется "sessions", а миграция add_session создала "session"
    op.rename_table("session", "sessions")
    op.execute("ALTER INDEX session_user_id_idx RENAME TO sessions_user_id_idx")
    op.execute("ALTER TABLE sessions RENAME CONSTRAINT session_pkey TO sessions_pkey")
    op.execute("ALTER TABLE sessions RENAME CONSTRAINT session_token_hash_key TO sessions_token_hash_key")
    op.execute("ALTER TABLE sessions RENAME CONSTRAINT session_user_id_fkey TO sessions_user_id_fkey")


def downgrade() -> None:
    op.execute("ALTER TABLE sessions RENAME CONSTRAINT sessions_user_id_fkey TO session_user_id_fkey")
    op.execute("ALTER TABLE sessions RENAME CONSTRAINT sessions_token_hash_key TO session_token_hash_key")
    op.execute("ALTER TABLE sessions RENAME CONSTRAINT sessions_pkey TO session_pkey")
    op.execute("ALTER INDEX sessions_user_id_idx RENAME TO session_user_id_idx")
    op.rename_table("sessions", "session")
