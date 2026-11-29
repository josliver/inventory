from inventory.movement import Movement


class InMemoryStockRepository:
    def __init__(self) -> None:
        self._data: dict[tuple[str, str], int] = {}

    def stock_of(self, sku: str, warehouse: str) -> int:
        return self._data.get((sku, warehouse), 0)

    def apply(self, movement: Movement) -> bool:
        current = self.stock_of(movement.sku, movement.warehouse)
        new_stock = current + movement.delta

        if new_stock < 0:
            return False
        else:
            self._data[(movement.sku, movement.warehouse)] = current + movement.delta
            return True
