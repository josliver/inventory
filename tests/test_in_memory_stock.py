from data_builder import a_movement

from inventory.in_memory_stock import InMemoryStockRepository
from inventory.movement import MovementType
from inventory.repository import StockRepository


def test_inbound_creates_stock() -> None:
    repository: StockRepository = InMemoryStockRepository()

    applied = repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5)
    )

    assert applied is True
    assert repository.stock_of("KB-01", "SCL") == 5


def test_outbound_over_stock_is_rejected() -> None:
    repository: StockRepository = InMemoryStockRepository()
    repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.IN, quantity=5)
    )

    applied = repository.apply(
        a_movement(sku="KB-01", warehouse="SCL", kind=MovementType.OUT, quantity=999)
    )

    assert applied is False
    assert repository.stock_of("KB-01", "SCL") == 5
