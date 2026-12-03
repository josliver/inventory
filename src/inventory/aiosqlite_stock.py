import sqlite3
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

import aiosqlite

from inventory.sqlite_stock import CREATE_TABLE


@asynccontextmanager
async def open_connection(path: Path) -> AsyncGenerator[aiosqlite.Connection]:
    async with (
        aiosqlite.connect(
            path,
            autocommit=sqlite3.LEGACY_TRANSACTION_CONTROL,  # LEGACY_TRANSACTION_CONTROL explains why we can use autocommit=True in create_schema() and still have a transaction in the tests
        ) as connection
    ):
        await connection.execute("PRAGMA synchronous=NORMAL")

        yield connection


async def create_schema(path: Path) -> None:
    async with aiosqlite.connect(path, autocommit=True) as connection:
        cursor = await connection.execute("PRAGMA journal_mode=WAL")
        row = await cursor.fetchone()

        journal = "" if row is None else row[0]

        if journal != "wal":
            raise sqlite3.DatabaseError(f"PRAGMA could not set WAL mode, got {journal}")

        await connection.execute(CREATE_TABLE)
