import sqlite3


def create_schema(connection: sqlite3.Connection) -> None:
    create_table_script = """CREATE TABLE IF NOT EXISTS stock (
                             sku       TEXT,
                             warehouse TEXT,
                             quantity INTEGER NOT NULL CHECK (quantity >= 0),
                             PRIMARY KEY(sku, warehouse)
                             );
                          """

    connection.execute(create_table_script)
    connection.commit()
