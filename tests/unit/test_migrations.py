"""Alembic (0008.45): a database made by the old sqlite3 code keeps its rows, and the migration
round trip works on whatever DATABASE_URL names (db-matrix: SQLite, PostgreSQL, MySQL)."""

import os
import sqlite3
from pathlib import Path

import pytest
from alembic.config import Config
from gender_analyzer.infrastructure.database import Database
from gender_analyzer.infrastructure.schema import metadata

from alembic import command

ROOT = Path(__file__).resolve().parents[2]

# The members table the sqlite3 code created before 0008.45, verbatim.
LEGACY_DDL = """CREATE TABLE IF NOT EXISTS members (
    user_id INTEGER,
    chat_id INTEGER,
    first_name TEXT,
    last_name TEXT,
    username TEXT,
    gender TEXT DEFAULT 'Unknown',
    is_deleted INTEGER DEFAULT 0,
    analyzed_at TIMESTAMP,
    PRIMARY KEY (user_id, chat_id)
)"""


@pytest.fixture
def alembic_cfg() -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "alembic"))
    return cfg


def test_existing_sqlite3_database_keeps_its_members(
    tmp_path: Path, alembic_cfg: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    old = tmp_path / "members_data.db"
    con = sqlite3.connect(old)
    con.execute(LEGACY_DDL)
    con.execute(
        "INSERT INTO members VALUES "
        "(1, -100, 'Ali', 'Valiyev', 'ali_v', 'Male', 0, '2026-01-02 03:04:05')"
    )
    con.execute("INSERT INTO members (user_id, chat_id, is_deleted) VALUES (2, -100, 1)")
    con.commit()
    con.close()
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{old}")

    command.upgrade(alembic_cfg, "head")

    con = sqlite3.connect(old)
    rows = con.execute(
        "SELECT user_id, gender, is_deleted, analyzed_at FROM members ORDER BY user_id"
    ).fetchall()
    version = con.execute("SELECT version_num FROM alembic_version").fetchone()
    con.close()
    assert rows == [(1, "Male", 0, "2026-01-02 03:04:05"), (2, "Unknown", 1, None)]
    assert version == ("0001",)

    store = Database()  # the bot's own startup on the adopted database
    try:
        assert store.get_gender(1, -100) == "Male"
        assert store.get_stats(-100) == {"Male": 1, "Deleted": 1}
    finally:
        store.close()


def test_migration_round_trip_on_configured_engine(
    alembic_cfg: Config, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(
        "DATABASE_URL",
        os.environ.get("DATABASE_URL") or f"sqlite+aiosqlite:///{tmp_path / 'round.db'}",
    )
    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "base")
    command.upgrade(alembic_cfg, "head")

    store = Database()
    try:
        store.delete_all_members()
        store.add_or_update_member(5, -200, "A", None, None)
        assert store.get_total_count(-200) == 1
    finally:
        store.close()
    assert "members" in metadata.tables
