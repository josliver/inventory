import sqlite3
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, closing
from pathlib import Path

import aiosqlite

CREATE_TABLE = """CREATE TABLE IF NOT EXISTS stock (
                             sku       TEXT,
                             warehouse TEXT,
                             quantity INTEGER NOT NULL CHECK (quantity >= 0),
                             PRIMARY KEY(sku, warehouse)
                             );
                          """


@asynccontextmanager
async def open_connection(path: Path) -> AsyncGenerator[aiosqlite.Connection]:
    async with aiosqlite.connect(
        path, autocommit=sqlite3.LEGACY_TRANSACTION_CONTROL
    ) as connection:
        await connection.execute("PRAGMA synchronous=NORMAL")
        await connection.commit()

        yield connection


async def create_schema(path: Path) -> None:
    with closing(sqlite3.connect(path, autocommit=True)) as connection:
        cursor = connection.execute("PRAGMA journal_mode=WAL")
        (journal,) = cursor.fetchone()

        if journal != "wal":
            raise sqlite3.DatabaseError(f"PRAGMA could not set WAL mode, got {journal}")

        connection.execute(CREATE_TABLE)
