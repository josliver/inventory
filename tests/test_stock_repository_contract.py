import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

import pytest
from data_builder import a_movement

from inventory.in_memory_stock import InMemoryStockRepository
from inventory.movement import MovementType
from inventory.repository import StockRepository
from inventory.sqlite_stock import SqliteStockRepository, create_schema


@pytest.fixture(params=["sqlite", "in_memory"])
def repository(
    request: pytest.FixtureRequest, tmp_path: Path
) -> Iterator[StockRepository]:
    if request.param == "in_memory":
        yield InMemoryStockRepository()
        return

    with closing(
        sqlite3.connect(tmp_path / "stock.db", autocommit=False)
    ) as connection:
        create_schema(connection)
        yield SqliteStockRepository(connection)


def test_inbound_to_new_product_creates_stock(
    repository: StockRepository,
) -> None:
    applied = repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5)
    )

    assert applied is True
    assert repository.stock_of("KB-01", "SCL") == 5


def test_inbound_movements_accumulate(repository: SqliteStockRepository) -> None:
    repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5),
    )
    repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=2),
    )

    assert repository.stock_of("KB-01", "SCL") == 7


def test_outbound_equal_to_stock_leaves_zero(repository: SqliteStockRepository) -> None:
    repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5),
    )

    applied = repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.OUT, quantity=5),
    )

    assert applied is True
    assert repository.stock_of("KB-01", "SCL") == 0


def test_outbound_over_stock_is_rejected_without_changes(
    repository: SqliteStockRepository,
) -> None:
    repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5),
    )

    applied = repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.OUT, quantity=999),
    )

    assert applied is False
    assert repository.stock_of("KB-01", "SCL") == 5


def test_outbound_to_unknown_stock_is_rejected(
    repository: SqliteStockRepository,
) -> None:
    applied = repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.OUT, quantity=1),
    )

    assert applied is False
    # assert connection.execute("SELECT count(*) FROM stock").fetchone() == (0,)
    assert repository.stock_of("KB-01", "SCL") == 0


def test_warehouses_have_independent_stock(repository: SqliteStockRepository) -> None:
    repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5),
    )

    applied = repository.apply(
        a_movement(sku="KB-01", warehouse="LIM", kind=MovementType.OUT, quantity=3),
    )

    assert applied is False
    assert repository.stock_of("KB-01", "SCL") == 5


def test_stock_of_is_zero(repository: SqliteStockRepository) -> None:
    assert repository.stock_of("SKU-01", "SCL") == 0
