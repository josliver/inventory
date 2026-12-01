import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

import pytest
from data_builder import a_movement

from inventory.movement import MovementType
from inventory.sqlite_stock import SqliteStockRepository, create_schema, open_connection

INSERT_STOCK = "INSERT INTO stock (sku, warehouse, quantity) VALUES (?, ?, ?)"


@pytest.fixture
def connection(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    with closing(
        open_connection(tmp_path / "stock.db", autocommit=False)
    ) as connection:
        create_schema(connection)
        yield connection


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


def test_schema_enables_wal_mode(connection: sqlite3.Connection) -> None:
    assert connection.execute("PRAGMA journal_mode").fetchone() == ("wal",)


def test_schema_fails_when_wal_cannot_be_enabled() -> None:
    with (
        closing(sqlite3.connect(":memory:", autocommit=False)) as connection,
        pytest.raises(sqlite3.DatabaseError, match="PRAGMA could not set WAL mode"),
    ):
        create_schema(connection=connection)


def test_failed_wal_restores_autocommit() -> None:
    with closing(sqlite3.connect(":memory:", autocommit=False)) as connection:
        with pytest.raises(sqlite3.DatabaseError):
            create_schema(connection)

        assert connection.autocommit is False


def test_open_reader_does_not_block_writer(
    connection: sqlite3.Connection, tmp_path: Path
) -> None:
    writer = SqliteStockRepository(connection)
    writer.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5)
    )

    with closing(
        sqlite3.connect(tmp_path / "stock.db", autocommit=False, timeout=0)
    ) as reader_connection:
        reader = SqliteStockRepository(reader_connection)
        assert reader.stock_of("KB-01", "SCL") == 5

        applied = writer.apply(
            a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.OUT, quantity=2)
        )

        assert applied is True
        assert reader.stock_of("KB-01", "SCL") == 5
        reader_connection.rollback()
        assert reader.stock_of("KB-01", "SCL") == 3


def test_open_connection_configures_each_connection(tmp_path: Path) -> None:
    with closing(open_connection(tmp_path / "stock.db")) as connection:
        assert connection.execute("PRAGMA synchronous").fetchone() == (1,)
        assert connection.autocommit is False
