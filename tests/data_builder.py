from inventory.movement import Movement, MovementType


def a_movement(
    *,
    sku: str = "ABC-1",
    warehouse: str = "MAIN",
    kind: MovementType = MovementType.IN,
    quantity: int = 5,
) -> Movement:
    """
    Patrón Test Data Builder
    """
    return Movement(sku=sku, warehouse=warehouse, kind=kind, quantity=quantity)
