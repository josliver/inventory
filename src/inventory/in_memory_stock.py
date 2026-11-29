from inventory.movement import Movement


class InMemoryStockRepository:
    def __init__(self) -> None:
        self._stock: dict[tuple[str, str], int] = {}

    def stock_of(self, sku: str, warehouse: str) -> int:
        return self._stock.get((sku, warehouse), 0)

    def apply(self, movement: Movement) -> bool:
        current = self.stock_of(movement.sku, movement.warehouse)
        new_stock = current + movement.delta

        if new_stock < 0:
            return False

        self._stock[(movement.sku, movement.warehouse)] = new_stock
        return True
