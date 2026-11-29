from typing import Protocol

from inventory.movement import Movement


class StockRepository(Protocol):
    def stock_of(self, sku: str, warehouse: str) -> int:
        """Returns a int, representing the quantity of the sku stored"""
        ...

    def apply(self, movement: Movement) -> bool:
        """Returns a bool, True if apply could insert or update the movement"""
        ...
