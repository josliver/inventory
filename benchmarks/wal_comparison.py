import tempfile
from contextlib import closing
from pathlib import Path
from sqlite3 import Connection, connect
from typing import Literal

from inventory.benchmark import Measurement, measure
from inventory.movement import Movement, MovementType
from inventory.sqlite_stock import SqliteStockRepository, create_schema, open_connection

TOP_MOVEMENTS: int = 10_000
DB_NAME: str = "data.db"
journal_modes = Literal["DELETE", "WAL"]
synchronous_modes = Literal["FULL", "NORMAL"]


def benchmark_open_connection(
    path: Path,
    *,
    journal: journal_modes = "DELETE",
    synchronous: synchronous_modes = "FULL",
    autocommit: bool = False,
) -> Connection:

    set_journal = (
        "PRAGMA journal_mode=delete"
        if journal == "DELETE"
        else "PRAGMA journal_mode=wal"
    )
    set_synchronous = (
        "PRAGMA synchronous=full"
        if synchronous == "FULL"
        else "PRAGMA synchronous=normal"
    )

    connection = (
        connect(path, autocommit=True)
        if synchronous == "FULL"
        else open_connection(path, autocommit=True)
    )

    create_schema(connection)

    connection.autocommit = True
    connection.execute(set_journal)
    connection.execute(set_synchronous)
    connection.autocommit = autocommit

    return connection


def run(
    *,
    journal: journal_modes = "DELETE",
    synchronous: synchronous_modes = "FULL",
) -> Measurement:

    with (
        tempfile.TemporaryDirectory() as tmp,
        closing(
            benchmark_open_connection(
                Path(tmp) / DB_NAME, journal=journal, synchronous=synchronous
            )
        ) as conn,
    ):
        movements: list[Movement] = [
            Movement(
                sku=f"SKU-{i % 10}",
                warehouse=f"WH-{i % 10}",
                kind=MovementType.IN,
                quantity=3,
            )
            for i in range(TOP_MOVEMENTS)
        ]

        apply = SqliteStockRepository(conn).apply

        return measure(movements=movements, record=apply)


def run_and_print(
    *,
    journal: journal_modes = "DELETE",
    synchronous: synchronous_modes = "FULL",
) -> None:

    run_result = run(journal=journal, synchronous=synchronous)
    print(
        f"With {journal} journal and {synchronous} synchronous: {run_result.count} movements and {run_result.seconds:.2f} sec and a rate of {run_result.rate:.1f} mov/s"
    )


if __name__ == "__main__":
    print("---------- [START] ----------")

    run_and_print(journal="DELETE", synchronous="FULL")
    run_and_print(journal="WAL", synchronous="FULL")
    run_and_print(journal="WAL", synchronous="NORMAL")

    print("---------- [END] ----------")
