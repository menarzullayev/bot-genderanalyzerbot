"""Member table (0008.45), shared by the bot and by Alembic.

No bot settings are imported here, so `alembic upgrade` runs without the Telegram or Gemini keys.
"""

import os

from dotenv import load_dotenv
from sqlalchemy import BigInteger, Column, Integer, MetaData, String, Table, Text, text

load_dotenv()

DB_PATH = os.getenv("DB_PATH", "database/members_data.db")

# SQLite keeps the old INTEGER type; PostgreSQL and MySQL get 64-bit Telegram ids.
_ID = BigInteger().with_variant(Integer(), "sqlite")
# MySQL cannot give a TEXT column a DEFAULT; gender values are short.
_GENDER = String(32).with_variant(Text(), "sqlite").with_variant(Text(), "postgresql")

metadata = MetaData()

members = Table(
    "members",
    metadata,
    Column("user_id", _ID, primary_key=True, autoincrement=False),
    Column("chat_id", _ID, primary_key=True, autoincrement=False),
    Column("first_name", Text),
    Column("last_name", Text),
    Column("username", Text),
    Column("gender", _GENDER, server_default=text("'Unknown'")),
    Column("is_deleted", Integer, server_default=text("0")),
    # Stored as text in the sqlite3 format ("YYYY-MM-DD HH:MM:SS[.ffffff]"), as before.
    Column("analyzed_at", Text),
)


def database_url(db_path: str) -> str:
    """DATABASE_URL when set (db-matrix), else the SQLite file the bot always used."""
    return os.environ.get("DATABASE_URL") or f"sqlite+aiosqlite:///{db_path}"
