import sqlite3
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import assert_never

import aiosqlite

from inventory.movement import Movement, MovementType
from inventory.sqlite_stock import CREATE_TABLE, UPDATE_OUTBOUND, UPSERT_INBOUND


class AiosqliteStockRepository:
    def __init__(self, connection: aiosqlite.Connection):
        self._connection = connection

    async def stock_of(self, sku: str, warehouse: str) -> int:
        cursor = await self._connection.execute(
            "SELECT quantity FROM stock WHERE sku = ? AND warehouse = ?",
            (sku, warehouse),
        )
        row = await cursor.fetchone()
        return 0 if not row else row[0]

    async def apply(self, movement: Movement) -> bool:
        args = {
            "sku": movement.sku,
            "warehouse": movement.warehouse,
            "delta": movement.delta,
        }
        match movement.kind:
            case MovementType.IN:
                sql_sentence = UPSERT_INBOUND
            case MovementType.OUT:
                sql_sentence = UPDATE_OUTBOUND
            case _:
                assert_never(movement.kind)

        cursor = await self._connection.execute(sql_sentence, args)
        await self._connection.commit()

        return cursor.rowcount == 1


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
