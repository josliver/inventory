import sqlite3
from pathlib import Path
from typing import assert_never

from inventory.movement import Movement, MovementType

UPSERT_INBOUND = """INSERT INTO stock(sku, warehouse, quantity) VALUES (:sku, :warehouse, :delta)
                              ON CONFLICT(sku, warehouse) DO UPDATE SET quantity = quantity + excluded.quantity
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

    def apply(self, movement: Movement) -> bool:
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

        cursor = self._connection.execute(sql_sentence, args)
        self._connection.commit()

        return cursor.rowcount == 1

    def stock_of(self, sku: str, warehouse: str) -> int:
        cursor = self._connection.execute(
            "SELECT quantity FROM stock WHERE sku = ? AND warehouse = ?",
            (sku, warehouse),
        )
        row = cursor.fetchone()

        return row[0] if row else 0


def open_connection(path: Path, *, autocommit: bool = False) -> sqlite3.Connection:
    """Valor	Cuándo hace fsync	Qué pasa si se corta la luz
    FULL (2, el valor por defecto)	En cada commit	No se pierde nada confirmado
    NORMAL (1)	En WAL: solo en los checkpoints, no en cada commit	La base no se corrompe, pero puede perder los últimos commits
    OFF (0)	Nunca	Puede corromperse. No se usa"""

    connection = sqlite3.connect(path, autocommit=True)
    connection.execute("PRAGMA synchronous=NORMAL")
    connection.autocommit = autocommit

    return connection


def _enable_wal(connection: sqlite3.Connection) -> None:
    autocommit = connection.autocommit
    try:
        connection.autocommit = True
        cursor = connection.execute("PRAGMA journal_mode=wal")

        (journal,) = cursor.fetchone()

        if journal != "wal":
            raise sqlite3.DatabaseError(f"PRAGMA could not set WAL mode, got {journal}")

    finally:
        connection.autocommit = autocommit


def create_schema(connection: sqlite3.Connection) -> None:
    _enable_wal(connection)
    connection.execute(CREATE_TABLE)
    connection.commit()
