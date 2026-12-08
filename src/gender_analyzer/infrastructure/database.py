"""Member database (0008.45): SQLAlchemy 2 async on SQLite, PostgreSQL or MySQL.

The public API is synchronous, as before: the callers (analysis, reporting, scraping and the Flask
dashboard, which is synchronous) keep their calls. Each Database owns one event loop on a
background thread; every statement runs there, so the async engine is never used from two loops.
"""

import asyncio
import os
import threading
from collections.abc import Callable, Coroutine
from datetime import datetime
from typing import Any, TypeVar

from sqlalchemy import Table, delete, distinct, func, select, text, update
from sqlalchemy.dialects import mysql, postgresql, sqlite
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from gender_analyzer.infrastructure.schema import DB_PATH, database_url, members, metadata

T = TypeVar("T")

_MEMBER_KEYS = ("user_id", "chat_id")
_UPDATE_ON_CONFLICT = ("first_name", "last_name", "username", "is_deleted")


def _upsert(
    dialect: str,
    table: Table,
    values: dict[str, Any],
    keys: tuple[str, ...],
    update_cols: tuple[str, ...],
) -> Any:
    """INSERT ... ON CONFLICT DO UPDATE on the dialect's own syntax (ON DUPLICATE KEY on MySQL)."""
    if dialect in ("mysql", "mariadb"):
        stmt = mysql.insert(table).values(values)
        return stmt.on_duplicate_key_update({c: stmt.inserted[c] for c in update_cols})
    if dialect == "sqlite":
        lite = sqlite.insert(table).values(values)
        return lite.on_conflict_do_update(
            index_elements=list(keys), set_={c: lite.excluded[c] for c in update_cols}
        )
    if dialect == "postgresql":
        pg = postgresql.insert(table).values(values)
        return pg.on_conflict_do_update(
            index_elements=list(keys), set_={c: pg.excluded[c] for c in update_cols}
        )
    raise RuntimeError(f"unsupported database dialect: {dialect}")


class _LoopThread:
    """One event loop on a daemon thread; blocking calls wait for their result."""

    def __init__(self) -> None:
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, name="db-loop", daemon=True)
        self.thread.start()

    def call(self, coro: Coroutine[Any, Any, T]) -> T:
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result()

    def stop(self) -> None:
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join()
        self.loop.close()


class Database:
    def __init__(self) -> None:
        # Papka mavjudligini tekshirish
        db_dir = os.path.dirname(DB_PATH)
        if not os.path.exists(db_dir):
            os.makedirs(db_dir)

        self._loop = _LoopThread()
        self._engine: AsyncEngine = create_async_engine(database_url(DB_PATH))
        self.create_tables()

    # ---------- plumbing ----------
    def _call(self, coro: Coroutine[Any, Any, T]) -> T:
        return self._loop.call(coro)

    async def _write(self, build: Callable[[str], Any]) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(build(conn.dialect.name))

    async def _rows(self, stmt: Any) -> list[tuple[Any, ...]]:
        async with self._engine.connect() as conn:
            return [tuple(r) for r in (await conn.execute(stmt)).all()]

    async def _scalar(self, stmt: Any) -> Any:
        rows = await self._rows(stmt)
        return rows[0][0] if rows else None

    # ---------- schema ----------
    async def _create(self) -> None:
        async with self._engine.begin() as conn:
            await conn.run_sync(metadata.create_all)

    def create_tables(self) -> None:
        """A'zolar jadvalini yaratish (create-if-missing; mavjud ma'lumot saqlanadi)."""
        self._call(self._create())

    # ---------- writes ----------
    def add_or_update_member(
        self,
        user_id: int,
        chat_id: int,
        first_name: str | None,
        last_name: str | None,
        username: str | None,
        is_deleted: int | bool = 0,
    ) -> None:
        """A'zoni bazaga qo'shish yoki ma'lumotlarini yangilash"""
        values = {
            "user_id": user_id,
            "chat_id": chat_id,
            "first_name": first_name,
            "last_name": last_name,
            "username": username,
            "is_deleted": 1 if is_deleted else 0,
        }
        self._call(
            self._write(lambda d: _upsert(d, members, values, _MEMBER_KEYS, _UPDATE_ON_CONFLICT))
        )

    def update_gender(self, user_id: int, chat_id: int, gender: str) -> None:
        """AI tahlilidan keyin jinsini yangilash"""
        # Same text the sqlite3 default adapter wrote: datetime.isoformat(" ").
        analyzed = datetime.now().isoformat(" ")  # noqa: DTZ005  # local time, as stored before
        stmt = (
            update(members)
            .where(members.c.user_id == user_id, members.c.chat_id == chat_id)
            .values(gender=gender, analyzed_at=analyzed)
        )
        self._call(self._write(lambda _d: stmt))

    def delete_all_members(self) -> None:
        """Test helper: empties the table of the configured database."""
        self._call(self._write(lambda _d: delete(members)))

    # ---------- reads ----------
    def get_unanalyzed_members(self, chat_id: int) -> list[Any]:
        """Hali tahlil qilinmagan a'zolarni olish"""
        rows = self._call(
            self._rows(
                select(
                    members.c.user_id,
                    members.c.first_name,
                    members.c.last_name,
                    members.c.username,
                ).where(
                    members.c.chat_id == chat_id,
                    members.c.gender == "Unknown",
                    members.c.is_deleted == 0,
                )
            )
        )
        return rows

    def get_gender(self, user_id: int, chat_id: int) -> str | None:
        """Bitta a'zoning jinsi (test va diagnostika uchun)."""
        gender = self._call(
            self._scalar(
                select(members.c.gender).where(
                    members.c.user_id == user_id, members.c.chat_id == chat_id
                )
            )
        )
        return str(gender) if gender is not None else None

    def get_stats(self, chat_id: int) -> dict[str, int]:
        """Statistikani olish (Erkak, Ayol, Unknown, Deleted)"""
        deleted_count = self._call(
            self._scalar(
                select(func.count())
                .select_from(members)
                .where(members.c.chat_id == chat_id, members.c.is_deleted == 1)
            )
        )
        by_gender = self._call(
            self._rows(
                select(members.c.gender, func.count())
                .where(members.c.chat_id == chat_id, members.c.is_deleted == 0)
                .group_by(members.c.gender)
            )
        )
        stats = {g: int(n) for g, n in by_gender}
        if deleted_count and deleted_count > 0:
            stats["Deleted"] = int(deleted_count)
        return stats

    def get_all_chats(self) -> list[dict[str, Any]]:
        """Bazadagi barcha chatlar ro'yxatini olish"""
        chat_ids = self._call(self._rows(select(distinct(members.c.chat_id))))
        # Chat nomlarini olishga harakat qilamiz (agar bor bo'lsa)
        return [{"id": row[0], "name": f"Chat {row[0]}"} for row in chat_ids]

    def _filtered(self, chat_id: int, search: str, gender: str) -> Any:
        conditions = [members.c.chat_id == chat_id]
        if search:
            # Case-insensitive on every engine (SQLite LIKE is ASCII-only case-insensitive).
            pattern = f"%{search.lower()}%"
            conditions.append(
                func.lower(members.c.first_name).like(pattern)
                | func.lower(members.c.last_name).like(pattern)
                | func.lower(members.c.username).like(pattern)
            )
        if gender != "All":
            if gender == "Deleted":
                conditions.append(members.c.is_deleted == 1)
            else:
                conditions.append(members.c.gender == gender)
                conditions.append(members.c.is_deleted == 0)
        return conditions

    def get_members_paginated(
        self, chat_id: int, search: str = "", gender: str = "All", offset: int = 0, limit: int = 50
    ) -> list[dict[str, Any]]:
        """A'zolarni filtr va pagination bilan olish"""
        stmt = (
            select(members)
            .where(*self._filtered(chat_id, search, gender))
            # Unanalyzed (NULL) last, as SQLite and MySQL sort them; portable across engines.
            .order_by(members.c.analyzed_at.is_(None), members.c.analyzed_at.desc())
            .limit(limit)
            .offset(offset)
        )
        columns = [c.name for c in members.c]
        return [dict(zip(columns, row, strict=False)) for row in self._call(self._rows(stmt))]

    def get_total_count(self, chat_id: int, search: str = "", gender: str = "All") -> int:
        """Filtrga mos jami a'zolar soni"""
        stmt = (
            select(func.count())
            .select_from(members)
            .where(*self._filtered(chat_id, search, gender))
        )
        return int(self._call(self._scalar(stmt)))

    def ping(self) -> None:
        """Raises if the database does not answer (used by /health and /ready)."""
        self._call(self._rows(text("SELECT 1")))

    def close(self) -> None:
        self._call(self._engine.dispose())
        self._loop.stop()


# Singleton ob'ekt yaratish
db = Database()
