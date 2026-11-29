import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

import pytest

from inventory.repository import StockRepository
from inventory.sqlite_stock import SqliteStockRepository, create_schema

INSERT_STOCK = "INSERT INTO stock (sku, warehouse, quantity) VALUES (?, ?, ?)"


@pytest.fixture
def connection(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    with closing(
        sqlite3.connect(tmp_path / "stock.db", autocommit=False)
    ) as connection:
        create_schema(connection)
        yield connection


@pytest.fixture
def repository(connection: sqlite3.Connection) -> StockRepository:
    return SqliteStockRepository(connection)


def test_database_rejects_negative_stock(connection: sqlite3.Connection) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(INSERT_STOCK, ("KB-01", "SCL", -1))


def test_same_sku_in_two_warehouses_is_allowed(connection: sqlite3.Connection) -> None:
    connection.execute(INSERT_STOCK, ("KB-01", "SCL", 5))
    connection.execute(INSERT_STOCK, ("KB-01", "LIM", 3))

    assert connection.execute("SELECT count(*) FROM stock").fetchone() == (2,)


def test_same_sku_and_warehouse_twice_is_rejected(
    connection: sqlite3.Connection,
) -> None:
    connection.execute(INSERT_STOCK, ("KB-01", "SCL", 5))

    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(INSERT_STOCK, ("KB-01", "SCL", 3))
