"""Per-dialect upsert statements (0008.45), compiled and not executed, so every dialect branch is
covered on every leg; plus the unreachable-database path of ping()."""

from pathlib import Path
from typing import Any

import pytest
from gender_analyzer.infrastructure import database as database_module
from gender_analyzer.infrastructure.schema import members
from sqlalchemy.dialects import mysql, postgresql, sqlite
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import create_async_engine

_KEYS = ("user_id", "chat_id")
_COLS = ("first_name", "last_name", "username", "is_deleted")
_VALUES = {"user_id": 1, "chat_id": 2, "first_name": "A", "last_name": None, "username": None,
           "is_deleted": 0}  # fmt: skip


def _compile(name: str, stmt: Any) -> str:
    dialect = {"mysql": mysql, "postgresql": postgresql, "sqlite": sqlite}[name].dialect()
    return str(stmt.compile(dialect=dialect))


@pytest.mark.parametrize(
    ("dialect", "marker"),
    [
        ("sqlite", "ON CONFLICT (user_id, chat_id) DO UPDATE SET first_name = excluded"),
        ("postgresql", "ON CONFLICT (user_id, chat_id) DO UPDATE SET first_name = excluded"),
        ("mysql", "ON DUPLICATE KEY UPDATE first_name = VALUES(first_name)"),
        ("mariadb", "ON DUPLICATE KEY UPDATE first_name = VALUES(first_name)"),
    ],
)
def test_member_upsert_updates_only_the_identity_columns(dialect: str, marker: str) -> None:
    stmt = database_module._upsert(dialect, members, _VALUES, _KEYS, _COLS)
    compiled = _compile("mysql" if dialect == "mariadb" else dialect, stmt)
    assert marker in compiled
    assert "gender" not in compiled.split("DO UPDATE SET")[-1]  # gender is not touched by upserts


def test_unknown_dialect_is_refused() -> None:
    with pytest.raises(RuntimeError, match="unsupported database dialect"):
        database_module._upsert("oracle", members, _VALUES, _KEYS, _COLS)


def test_ping_raises_when_the_database_is_unreachable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path / 'ok.db'}")
    store = database_module.Database()
    try:
        store.ping()  # the healthy path answers
        # Point the engine at a file in a directory that does not exist: connecting must fail.
        store._engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'missing' / 'x.db'}")
        with pytest.raises(OperationalError):
            store.ping()
    finally:
        store.close()
