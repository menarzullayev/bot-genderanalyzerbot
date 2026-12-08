"""Alembic environment: the URL is DATABASE_URL (default: the member SQLite file, DB_PATH)."""

import asyncio

from gender_analyzer.infrastructure.schema import DB_PATH, database_url, metadata
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

config = context.config
config.set_main_option("sqlalchemy.url", database_url(DB_PATH).replace("%", "%%"))
target_metadata = metadata


def _render_batch(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        render_as_batch=connection.dialect.name == "sqlite",
    )
    with context.begin_transaction():
        context.run_migrations()


async def _run_async_migrations() -> None:
    engine = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with engine.connect() as connection:
        await connection.run_sync(_render_batch)
    await engine.dispose()


if context.is_offline_mode():
    context.configure(
        url=database_url(DB_PATH),
        target_metadata=target_metadata,
        literal_binds=True,
        render_as_batch=database_url(DB_PATH).startswith("sqlite"),
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    asyncio.run(_run_async_migrations())
