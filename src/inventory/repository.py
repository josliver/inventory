from typing import Protocol

from inventory.movement import Movement


class StockRepository(Protocol):
    async def stock_of(self, sku: str, warehouse: str) -> int:
        """Returns an int, representing the quantity of the sku stored, returns 0 is not record found"""
        ...

    async def apply(self, movement: Movement) -> bool:
        """Returns a bool, True if apply could insert or update the movement False if movement causes negative stock"""
        ...
