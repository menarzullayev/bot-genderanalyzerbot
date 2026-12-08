"""Initial schema: the members table the sqlite3 code created (0008.45).

Frozen on purpose: this revision does not import the application models. The table is created only
if missing, so a database made by the old sqlite3 code (no alembic_version table yet) is adopted in
place and its rows are kept. On SQLite the types match the old DDL except analyzed_at, which is TEXT
(the old TIMESTAMP stored the same text); PostgreSQL and MySQL get BIGINT ids.

Revision ID: 0001
Revises:
Create Date: 2026-12-08
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ID = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
# MySQL cannot give a TEXT column a DEFAULT; gender values are short.
_GENDER = sa.String(32).with_variant(sa.Text(), "sqlite").with_variant(sa.Text(), "postgresql")


def upgrade() -> None:
    if sa.inspect(op.get_bind()).has_table("members"):
        return
    op.create_table(
        "members",
        sa.Column("user_id", _ID, primary_key=True, autoincrement=False),
        sa.Column("chat_id", _ID, primary_key=True, autoincrement=False),
        sa.Column("first_name", sa.Text),
        sa.Column("last_name", sa.Text),
        sa.Column("username", sa.Text),
        sa.Column("gender", _GENDER, server_default=sa.text("'Unknown'")),
        sa.Column("is_deleted", sa.Integer, server_default=sa.text("0")),
        sa.Column("analyzed_at", sa.Text),
    )


def downgrade() -> None:
    # Drops the data too: a rollback to an empty schema, as for any first revision.
    op.drop_table("members")
