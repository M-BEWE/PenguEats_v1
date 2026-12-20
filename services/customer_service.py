"""Customer catalogue and completed-order history services."""

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from config import DATABASE_PATH, TIMEZONE
from database.db import (
    DatabaseError,
    backup_production_database,
    get_read_only_connection,
    transaction,
)


class CustomerValidationError(Exception):
    """Raised when customer form values or requested records are invalid."""


def _clean_customer(name: str, contact: str) -> tuple[str, str | None]:
    clean_name = " ".join(name.split())
    clean_contact = " ".join(contact.split())
    if not clean_name:
        raise CustomerValidationError("Customer name is required.")
    if len(clean_name) > 100:
        raise CustomerValidationError("Customer name must be 100 characters or fewer.")
    if len(clean_contact) > 200:
        raise CustomerValidationError("Customer details must be 200 characters or fewer.")
    return clean_name, clean_contact or None


def _backup_before_production_write(database_path: str | Path) -> None:
    if Path(database_path).resolve() == Path(DATABASE_PATH).resolve():
        backup_production_database(database_path)


def search_customers(search_text: str = "", database_path: str | Path = DATABASE_PATH) -> list[dict]:
    """Search customers and include simple order-history totals."""
    pattern = f"%{search_text.strip()}%"
    connection = get_read_only_connection(database_path)
    try:
        rows = connection.execute(
            "SELECT c.id, c.name, c.contact, c.created_at, COUNT(o.id) AS order_count, "
            "MAX(CASE WHEN o.status = 'completed' THEN o.completed_at END) AS last_completed_at "
            "FROM customers AS c LEFT JOIN orders AS o ON o.customer_id = c.id "
            "WHERE (? = '' OR lower(c.name) LIKE lower(?) OR lower(coalesce(c.contact, '')) LIKE lower(?)) "
            "GROUP BY c.id ORDER BY lower(c.name), c.id",
            (search_text.strip(), pattern, pattern),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def list_customers(database_path: str | Path = DATABASE_PATH) -> list[dict]:
    """Return all customers for selectors and forms."""
    return search_customers(database_path=database_path)


def get_customer(customer_id: int, database_path: str | Path = DATABASE_PATH) -> dict | None:
    connection = get_read_only_connection(database_path)
    try:
        row = connection.execute(
            "SELECT id, name, contact, created_at FROM customers WHERE id = ?",
            (customer_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


def create_customer(
    name: str,
    contact: str = "",
    database_path: str | Path = DATABASE_PATH,
) -> int:
    clean_name, clean_contact = _clean_customer(name, contact)
    _backup_before_production_write(database_path)
    try:
        with transaction(database_path) as connection:
            duplicate = connection.execute(
                "SELECT id FROM customers WHERE lower(trim(name)) = lower(trim(?)) "
                "AND lower(trim(coalesce(contact, ''))) = lower(trim(coalesce(?, ''))) LIMIT 1",
                (clean_name, clean_contact),
            ).fetchone()
            if duplicate:
                raise CustomerValidationError("This customer name and details are already registered.")
            cursor = connection.execute(
                "INSERT INTO customers (name, contact, created_at) VALUES (?, ?, ?)",
                (
                    clean_name,
                    clean_contact,
                    datetime.now(ZoneInfo(TIMEZONE)).isoformat(timespec="seconds"),
                ),
            )
            return int(cursor.lastrowid)
    except Exception as exc:
        if isinstance(exc, CustomerValidationError):
            raise
        if isinstance(exc, DatabaseError):
            raise
        raise DatabaseError(f"Could not save customer: {exc}") from exc


def update_customer(
    customer_id: int,
    name: str,
    contact: str = "",
    database_path: str | Path = DATABASE_PATH,
) -> None:
    clean_name, clean_contact = _clean_customer(name, contact)
    _backup_before_production_write(database_path)
    try:
        with transaction(database_path) as connection:
            duplicate = connection.execute(
                "SELECT id FROM customers WHERE lower(trim(name)) = lower(trim(?)) "
                "AND lower(trim(coalesce(contact, ''))) = lower(trim(coalesce(?, ''))) "
                "AND id != ? LIMIT 1",
                (clean_name, clean_contact, customer_id),
            ).fetchone()
            if duplicate:
                raise CustomerValidationError("This customer name and details are already registered.")
            cursor = connection.execute(
                "UPDATE customers SET name = ?, contact = ? WHERE id = ?",
                (clean_name, clean_contact, customer_id),
            )
            if cursor.rowcount != 1:
                raise CustomerValidationError("Customer record was not found.")
    except CustomerValidationError:
        raise
    except DatabaseError:
        raise
    except Exception as exc:
        raise DatabaseError(f"Could not update customer: {exc}") from exc


def get_customer_order_history(
    customer_id: int,
    database_path: str | Path = DATABASE_PATH,
) -> list[dict]:
    connection = get_read_only_connection(database_path)
    try:
        rows = connection.execute(
            "SELECT id, created_at, status, is_paid, subtotal_minor, total_minor, completed_at "
            "FROM orders WHERE customer_id = ? ORDER BY created_at DESC, id DESC",
            (customer_id,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()
