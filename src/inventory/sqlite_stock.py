import sqlite3
from typing import assert_never

from inventory.movement import Movement, MovementType

UPSERT_INBOUND = """INSERT INTO stock(sku, warehouse, quantity) VALUES (:sku, :warehouse, :delta)
                              ON CONFLICT(sku, warehouse) DO 
                              UPDATE SET quantity = quantity + excluded.quantity 
                           """
UPDATE_OUTBOUND = """UPDATE stock SET quantity = quantity + :delta 
                           WHERE sku = :sku AND warehouse = :warehouse AND (quantity + :delta) >= 0
                           """

CREATE_TABLE = """CREATE TABLE IF NOT EXISTS stock (
                             sku       TEXT,
                             warehouse TEXT,
                             quantity INTEGER NOT NULL CHECK (quantity >= 0),
                             PRIMARY KEY(sku, warehouse)
                             );
                          """


class SqliteStockRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def apply(self, movement: Movement) -> int:
        return 0


def create_schema(connection: sqlite3.Connection) -> None:
    connection.execute(CREATE_TABLE)
    connection.commit()


def stock_of(connection: sqlite3.Connection, sku: str, warehouse: str) -> int:
    cursor = connection.execute(
        "SELECT quantity FROM stock WHERE sku = ? and warehouse = ?", (sku, warehouse)
    )
    row = cursor.fetchone()

    return row[0] if row else 0


def apply_movement(connection: sqlite3.Connection, movement: Movement) -> bool:
    args = {
        "sku": movement.sku,
        "warehouse": movement.warehouse,
        "delta": movement.delta,
    }
    match movement.kind:
        case MovementType.IN:
            sql_sentence = UPSERT_INBOUND
        case MovementType.OUT:
            sql_sentence = UPDATE_OUTBOUND
        case _:
            assert_never(movement.kind)

    cursor = connection.execute(sql_sentence, args)
    connection.commit()

    return cursor.rowcount == 1
