import sqlite3
from collections.abc import AsyncGenerator
from pathlib import Path

import aiosqlite
import pytest

from inventory.aiosqlite_stock import create_schema, open_connection

INSERT_STOCK = "INSERT INTO stock (sku, warehouse, quantity) VALUES (?, ?, ?)"


@pytest.fixture
async def connection(tmp_path: Path) -> AsyncGenerator[aiosqlite.Connection]:
    path = tmp_path / "stock.db"
    await create_schema(path)

    async with open_connection(path) as connection:
        yield connection


async def test_database_rejects_negative_stock(
    connection: aiosqlite.Connection,
) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        await connection.execute(INSERT_STOCK, ("KB-01", "SCL", -1))


async def test_same_sku_in_two_warehouses_is_allowed(
    connection: aiosqlite.Connection,
) -> None:
    await connection.execute(INSERT_STOCK, ("KB-01", "SCL", 5))
    await connection.execute(INSERT_STOCK, ("KB-01", "LIM", 3))

    cursor = await connection.execute("SELECT count(*) FROM stock")
    assert await cursor.fetchone() == (2,)


async def test_same_sku_and_warehouse_twice_is_rejected(
    connection: aiosqlite.Connection,
) -> None:
    await connection.execute(INSERT_STOCK, ("KB-01", "SCL", 5))

    with pytest.raises(sqlite3.IntegrityError):
        await connection.execute(INSERT_STOCK, ("KB-01", "SCL", 3))


async def test_schema_enables_wal_mode(connection: aiosqlite.Connection) -> None:
    cursor = await connection.execute("PRAGMA journal_mode")
    assert await cursor.fetchone() == ("wal",)


async def test_connection_uses_normal_synchronous(
    connection: aiosqlite.Connection,
) -> None:
    cursor = await connection.execute("PRAGMA synchronous")
    assert await cursor.fetchone() == (1,)  # 1 = NORMAL


async def test_schema_fails_when_wal_cannot_be_enabled() -> None:
    # ":memory:" databases cannot use WAL: PRAGMA journal_mode answers "memory"
    with pytest.raises(sqlite3.DatabaseError, match="PRAGMA could not set WAL mode"):
        await create_schema(Path(":memory:"))
