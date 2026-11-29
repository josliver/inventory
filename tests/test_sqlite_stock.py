import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

import pytest
from data_builder import a_movement

from inventory.movement import MovementType
from inventory.sqlite_stock import (
    SqliteStockRepository,
    apply_movement,
    create_schema,
    stock_of,
)

INSERT_STOCK = "INSERT INTO stock (sku, warehouse, quantity) VALUES (?, ?, ?)"


@pytest.fixture
def connection(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    with closing(
        sqlite3.connect(tmp_path / "stock.db", autocommit=False)
    ) as connection:
        create_schema(connection)
        yield connection


@pytest.fixture
def repository(connection: sqlite3.Connection) -> SqliteStockRepository:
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


def test_inbound_to_new_product_creates_stock(connection: sqlite3.Connection) -> None:
    applied = apply_movement(
        connection,
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5),
    )

    assert applied is True
    assert stock_of(connection, "KB-01", "SCL") == 5


def test_inbound_movements_accumulate(connection: sqlite3.Connection) -> None:
    apply_movement(
        connection,
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5),
    )
    apply_movement(
        connection,
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=2),
    )

    assert stock_of(connection, "KB-01", "SCL") == 7


def test_outbound_equal_to_stock_leaves_zero(connection: sqlite3.Connection) -> None:
    apply_movement(
        connection,
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5),
    )

    applied = apply_movement(
        connection,
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.OUT, quantity=5),
    )

    assert applied is True
    assert stock_of(connection, "KB-01", "SCL") == 0


def test_outbound_over_stock_is_rejected_without_changes(
    connection: sqlite3.Connection,
) -> None:
    apply_movement(
        connection,
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5),
    )

    applied = apply_movement(
        connection,
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.OUT, quantity=999),
    )

    assert applied is False
    assert stock_of(connection, "KB-01", "SCL") == 5


def test_outbound_to_unknown_stock_is_rejected(connection: sqlite3.Connection) -> None:
    applied = apply_movement(
        connection,
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.OUT, quantity=1),
    )

    assert applied is False
    assert connection.execute("SELECT count(*) FROM stock").fetchone() == (0,)


def test_warehouses_have_independent_stock(connection: sqlite3.Connection) -> None:
    apply_movement(
        connection,
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5),
    )

    applied = apply_movement(
        connection,
        a_movement(sku="KB-01", warehouse="LIM", kind=MovementType.OUT, quantity=3),
    )

    assert applied is False
    assert stock_of(connection, "KB-01", "SCL") == 5


def test_stock_of_is_zero(connection: sqlite3.Connection) -> None:
    assert (
        stock_of(
            connection,
            "SKU-01",
            "SCL",
        )
        == 0
    )
