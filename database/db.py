"""SQLite connection management and safe transaction handling."""

import sqlite3
import hashlib
import shutil
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator

from config import DATABASE_PATH


class DatabaseError(Exception):
    """Raised for PenguEats database failures with a user-facing message."""


def backup_production_database(database_path: str | Path = DATABASE_PATH) -> Path:
    """Create and verify an exact, integrity-checked backup before production writes."""
    source = Path(database_path).resolve()
    if not source.is_file():
        raise DatabaseError(f"Database file not found: {source}")

    backup_dir = source.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup_path = backup_dir / f"pengueats-{timestamp}.db"
    shutil.copy2(source, backup_path)

    verification = sqlite3.connect(f"file:{backup_path}?mode=ro", uri=True)
    try:
        result = verification.execute("PRAGMA integrity_check").fetchone()
        if result is None or result[0] != "ok":
            raise DatabaseError("Database backup failed integrity verification")
    finally:
        verification.close()

    def file_hash(file_path: Path) -> str:
        digest = hashlib.sha256()
        with file_path.open("rb") as file_handle:
            for block in iter(lambda: file_handle.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()

    if file_hash(source) != file_hash(backup_path):
        raise DatabaseError("Database backup does not match the source database.")

    return backup_path


def get_read_only_connection(database_path: str | Path = DATABASE_PATH) -> sqlite3.Connection:
    """Open an existing SQLite database without allowing writes."""
    path = Path(database_path).resolve()
    if not path.is_file():
        raise DatabaseError(f"Database file not found: {path}")

    try:
        connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA query_only = ON")
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 30000")
        return connection
    except sqlite3.Error as exc:
        raise DatabaseError(f"Could not open the database read-only: {exc}") from exc


def get_connection(database_path: str | Path = DATABASE_PATH) -> sqlite3.Connection:
    """Open an SQLite connection with foreign-key enforcement enabled."""
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        connection = sqlite3.connect(path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 30000")
        return connection
    except sqlite3.Error as exc:
        raise DatabaseError(f"Could not open the database: {exc}") from exc


@contextmanager
def transaction(database_path: str | Path = DATABASE_PATH) -> Iterator[sqlite3.Connection]:
    """Run database work in a transaction and roll back after an error."""
    connection = get_connection(database_path)
    try:
        connection.execute("BEGIN")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
