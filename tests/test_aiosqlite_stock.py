import sqlite3
from collections.abc import AsyncGenerator
from pathlib import Path

import aiosqlite
import pytest
from data_builder import a_movement

from inventory.aiosqlite_stock import (
    AiosqliteStockRepository,
    create_schema,
    open_connection,
)
from inventory.movement import MovementType

INSERT_STOCK = "INSERT INTO stock (sku, warehouse, quantity) VALUES (?, ?, ?)"


@pytest.fixture
async def connection(tmp_path: Path) -> AsyncGenerator[aiosqlite.Connection]:
    path = tmp_path / "stock.db"
    await create_schema(path)

    async with open_connection(path) as connection:
        yield connection


@pytest.fixture
def repository(connection: aiosqlite.Connection) -> AiosqliteStockRepository:
    return AiosqliteStockRepository(connection)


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


async def test_inbound_creates_stock(repository: AiosqliteStockRepository) -> None:
    applied = await repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5)
    )

    assert applied is True
    assert await repository.stock_of("KB-01", "SCL") == 5


async def test_outbound_over_stock_is_rejected_without_changes(
    repository: AiosqliteStockRepository,
) -> None:
    await repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5)
    )

    applied = await repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.OUT, quantity=999)
    )

    assert applied is False
    assert await repository.stock_of("KB-01", "SCL") == 5


async def test_applied_movement_is_visible_to_another_connection(
    repository: AiosqliteStockRepository, tmp_path: Path
) -> None:
    await repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5)
    )

    async with open_connection(tmp_path / "stock.db") as other:
        cursor = await other.execute(
            "SELECT quantity FROM stock WHERE sku = ? AND warehouse = ?",
            ("KB-01", "SCL"),
        )
        assert await cursor.fetchone() == (5,)
