from typing import Protocol

from inventory.movement import Movement


class StockRepository(Protocol):
    async def stock_of(self, sku: str, warehouse: str) -> int:
        """Return an integer representing the current stock of a given SKU in a given warehouse.
        Returns 0 if the SKU is not found in the warehouse."""
        ...

    async def apply(self, movement: Movement) -> bool:
        """Apply a stock movement (inbound or outbound). Returns True if the movement was successful,
        False if the movement will cause a negative stock level and no changes are in the stock."""
        ...
