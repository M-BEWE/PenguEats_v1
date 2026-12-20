"""Command-line database initialisation for PenguEats."""

import argparse
import sqlite3
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import DATABASE_PATH
from database.db import DatabaseError, get_connection


SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def initialise_database(database_path: str | Path = DATABASE_PATH) -> Path:
    """Create the database schema if it does not already exist."""
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        connection = get_connection(path)
        try:
            connection.executescript(schema)
            connection.commit()
        finally:
            connection.close()
    except (OSError, sqlite3.Error) as exc:
        raise DatabaseError(f"Could not initialise the database: {exc}") from exc

    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialise the PenguEats SQLite database")
    parser.add_argument("database", nargs="?", default=str(DATABASE_PATH))
    args = parser.parse_args()

    try:
        path = initialise_database(args.database)
        print(f"PenguEats database initialised at: {path}")
    except DatabaseError as exc:
        parser.exit(status=1, message=f"Error: {exc}\n")


if __name__ == "__main__":
    main()
