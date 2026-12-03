import sqlite3
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, closing
from pathlib import Path

import aiosqlite
from inventory.sqlite_stock import CREATE_TABLE


@asynccontextmanager
async def open_connection(path: Path) -> AsyncGenerator[aiosqlite.Connection]:
    async with aiosqlite.connect(
        path, autocommit=sqlite3.LEGACY_TRANSACTION_CONTROL
    ) as connection:
        await connection.execute("PRAGMA synchronous=NORMAL")

        yield connection


async def create_schema(path: Path) -> None:
    async with aiosqlite.connect(path, autocommit=True) as connection:
        cursor = await connection.execute("PRAGMA journal_mode=WAL")
        await cursor.fetchone()

        if journal != "wal":
            raise sqlite3.DatabaseError(f"PRAGMA could not set WAL mode, got {journal}")

        await connection.execute(CREATE_TABLE)
