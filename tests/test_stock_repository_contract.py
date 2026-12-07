from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
from data_builder import a_movement

from inventory.aiosqlite_stock import (
    AiosqliteStockRepository,
    create_schema,
    open_connection,
)
from inventory.in_memory_stock import InMemoryStockRepository
from inventory.movement import MovementType
from inventory.repository import StockRepository


@pytest.fixture(params=["aiosqlite", "in_memory"])
async def repository(
    request: pytest.FixtureRequest, tmp_path: Path
) -> AsyncGenerator[StockRepository]:
    if request.param == "in_memory":
        yield InMemoryStockRepository()
        return

    path = tmp_path / "stock.db"
    await create_schema(path)

    async with open_connection(path) as connection:
        yield AiosqliteStockRepository(connection)


async def test_inbound_to_new_product_creates_stock(
    repository: StockRepository,
) -> None:
    applied = await repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5)
    )

    assert applied is True
    assert await repository.stock_of("KB-01", "SCL") == 5


async def test_inbound_movements_accumulate(repository: StockRepository) -> None:
    await repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5),
    )
    await repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=2),
    )

    assert await repository.stock_of("KB-01", "SCL") == 7


async def test_outbound_equal_to_stock_leaves_zero(repository: StockRepository) -> None:
    await repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5),
    )

    applied = await repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.OUT, quantity=5),
    )

    assert applied is True
    assert await repository.stock_of("KB-01", "SCL") == 0


async def test_outbound_over_stock_is_rejected_without_changes(
    repository: StockRepository,
) -> None:
    await repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5),
    )

    applied = await repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.OUT, quantity=999),
    )

    assert applied is False
    assert await repository.stock_of("KB-01", "SCL") == 5


async def test_outbound_to_unknown_stock_is_rejected(
    repository: StockRepository,
) -> None:
    applied = await repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.OUT, quantity=1),
    )

    assert applied is False
    assert await repository.stock_of("KB-01", "SCL") == 0


async def test_warehouses_have_independent_stock(repository: StockRepository) -> None:
    await repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5),
    )

    applied = await repository.apply(
        a_movement(sku="KB-01", warehouse="LIM", kind=MovementType.OUT, quantity=3),
    )

    assert applied is False
    assert await repository.stock_of("KB-01", "SCL") == 5


async def test_stock_of_is_zero(repository: StockRepository) -> None:
    assert await repository.stock_of("SKU-01", "SCL") == 0
