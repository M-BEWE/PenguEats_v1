"""Safely add the inventory threshold and fish-name index to an existing database."""

import argparse
import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import DATABASE_PATH
from database.db import DatabaseError, backup_production_database, get_connection


def migrate_inventory_schema(database_path: str | Path = DATABASE_PATH) -> Path:
    """Apply the additive inventory migration after verifying a backup."""
    path = Path(database_path).resolve()
    if not path.is_file():
        raise DatabaseError(f"Database file not found: {path}")

    backup_path = backup_production_database(path)
    connection = get_connection(path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        columns = {row[1] for row in connection.execute("PRAGMA table_info(fish)")}
        if "low_stock_threshold" not in columns:
            connection.execute(
                "ALTER TABLE fish ADD COLUMN low_stock_threshold INTEGER NOT NULL "
                "DEFAULT 0 CHECK (low_stock_threshold >= 0)"
            )

        duplicate = connection.execute(
            "SELECT lower(trim(name)), COUNT(*) FROM fish "
            "GROUP BY lower(trim(name)) HAVING COUNT(*) > 1 LIMIT 1"
        ).fetchone()
        if duplicate:
            raise DatabaseError(
                "Cannot enforce case-insensitive fish names: existing duplicate names need review."
            )

        connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_fish_name_nocase "
            "ON fish(lower(trim(name)))"
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    verification = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        integrity = verification.execute("PRAGMA integrity_check").fetchone()
        if integrity is None or integrity[0] != "ok":
            raise DatabaseError("Inventory migration completed, but integrity verification failed.")
        if not any(row[1] == "low_stock_threshold" for row in verification.execute("PRAGMA table_info(fish)")):
            raise DatabaseError("Inventory migration did not add low_stock_threshold.")
    finally:
        verification.close()

    return backup_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Safely migrate the PenguEats inventory schema")
    parser.add_argument("database", nargs="?", default=str(DATABASE_PATH))
    arguments = parser.parse_args()
    try:
        backup_path = migrate_inventory_schema(arguments.database)
        print(f"Inventory schema updated. Verified backup: {backup_path}")
    except (DatabaseError, sqlite3.Error) as exc:
        parser.exit(status=1, message=f"Migration failed: {exc}\n")


if __name__ == "__main__":
    main()
