"""Inventory business rules for fish catalogue and stock management."""

import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from config import DATABASE_PATH, NEAR_EXPIRY_DAYS, TIMEZONE
from database.db import DatabaseError, backup_production_database, get_read_only_connection, transaction


class InventoryValidationError(Exception):
    """Raised when inventory input is invalid."""


MAX_SQLITE_INTEGER = 9_223_372_036_854_775_807


def normalize_fish_name(name: str) -> str:
    """Return a clean fish name for validation and display."""
    return " ".join(name.split())


def _backup_before_production_write(database_path: str | Path) -> None:
    if Path(database_path).resolve() == Path(DATABASE_PATH).resolve():
        backup_production_database(database_path)


def _local_today() -> date:
    return datetime.now(ZoneInfo(TIMEZONE)).date()


def _parse_iso_date(value: str, field_name: str, required: bool = True) -> date | None:
    clean_value = value.strip()
    if not clean_value and not required:
        return None
    try:
        parsed = date.fromisoformat(clean_value)
    except ValueError as exc:
        raise InventoryValidationError(f"{field_name} must be a valid YYYY-MM-DD date.") from exc
    if parsed.isoformat() != clean_value:
        raise InventoryValidationError(f"{field_name} must use YYYY-MM-DD format.")
    return parsed


def classify_freshness(expires_at: str | None, today: date | None = None) -> str:
    """Classify a batch as expired, near expiry, fresh or without an expiry."""
    if expires_at is None or not expires_at.strip():
        return "no_expiry"
    expiry_date = _parse_iso_date(expires_at, "Expiry date")
    current_date = today or _local_today()
    if expiry_date < current_date:
        return "expired"
    if expiry_date <= current_date + timedelta(days=NEAR_EXPIRY_DAYS):
        return "near_expiry"
    return "fresh"


def _format_unit_quantities(quantities: dict[str, int]) -> str:
    non_zero = [(unit, quantity) for unit, quantity in sorted(quantities.items()) if quantity]
    if not non_zero:
        return "0"
    return " · ".join(f"{quantity} {unit}" for unit, quantity in non_zero)


def search_fish(search_text: str = "", database_path: str | Path = DATABASE_PATH) -> list[dict]:
    """Return matching active or inactive fish records."""
    query = "SELECT id, name, description, default_unit, active, low_stock_threshold FROM fish"
    parameters: list[str] = []
    if search_text.strip():
        query += " WHERE lower(name) LIKE lower(?) OR lower(description) LIKE lower(?)"
        pattern = f"%{search_text.strip()}%"
        parameters = [pattern, pattern]
    query += " ORDER BY lower(name), id"

    connection = get_read_only_connection(database_path)
    try:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(query, parameters).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def get_fish(fish_id: int, database_path: str | Path = DATABASE_PATH) -> dict | None:
    """Return one fish by id."""
    connection = get_read_only_connection(database_path)
    try:
        row = connection.execute(
            "SELECT id, name, description, default_unit, active, low_stock_threshold FROM fish WHERE id = ?",
            (fish_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


def validate_fish(
    name: str,
    description: str,
    default_unit: str,
    low_stock_threshold: int = 0,
) -> tuple[str, str, str, int]:
    """Validate and normalize fish catalogue fields."""
    clean_name = normalize_fish_name(name)
    clean_description = " ".join(description.split())
    clean_unit = " ".join(default_unit.split()).lower()

    if not clean_name:
        raise InventoryValidationError("Fish name is required.")
    if len(clean_name) > 100:
        raise InventoryValidationError("Fish name must be 100 characters or fewer.")
    if len(clean_description) > 500:
        raise InventoryValidationError("Fish description must be 500 characters or fewer.")
    if not clean_unit:
        raise InventoryValidationError("Unit of measurement is required.")
    if len(clean_unit) > 30:
        raise InventoryValidationError("Unit of measurement must be 30 characters or fewer.")
    if isinstance(low_stock_threshold, bool) or not isinstance(low_stock_threshold, int):
        raise InventoryValidationError("Low-stock threshold must be a whole number.")
    if low_stock_threshold < 0 or low_stock_threshold > MAX_SQLITE_INTEGER:
        raise InventoryValidationError("Low-stock threshold is outside the supported integer range.")

    return clean_name, clean_description, clean_unit, low_stock_threshold


def create_fish(
    name: str,
    description: str,
    default_unit: str,
    database_path: str | Path = DATABASE_PATH,
    low_stock_threshold: int = 0,
) -> int:
    """Create an active fish catalogue record."""
    clean_name, clean_description, clean_unit, clean_threshold = validate_fish(
        name, description, default_unit, low_stock_threshold
    )
    _backup_before_production_write(database_path)

    with transaction(database_path) as connection:
        duplicate = connection.execute(
            "SELECT id FROM fish WHERE lower(trim(name)) = lower(trim(?))",
            (clean_name,),
        ).fetchone()
        if duplicate:
            raise InventoryValidationError("A fish with this name already exists.")

        cursor = connection.execute(
            "INSERT INTO fish (name, description, default_unit, active, low_stock_threshold) "
            "VALUES (?, ?, ?, 1, ?)",
            (clean_name, clean_description, clean_unit, clean_threshold),
        )
        return int(cursor.lastrowid)


def update_fish(
    fish_id: int,
    name: str,
    description: str,
    default_unit: str,
    database_path: str | Path = DATABASE_PATH,
    low_stock_threshold: int = 0,
) -> None:
    """Update a fish catalogue record."""
    clean_name, clean_description, clean_unit, clean_threshold = validate_fish(
        name, description, default_unit, low_stock_threshold
    )
    _backup_before_production_write(database_path)

    with transaction(database_path) as connection:
        existing = connection.execute("SELECT id FROM fish WHERE id = ?", (fish_id,)).fetchone()
        if not existing:
            raise InventoryValidationError("Fish record was not found.")

        duplicate = connection.execute(
            "SELECT id FROM fish WHERE lower(trim(name)) = lower(trim(?)) AND id != ?",
            (clean_name, fish_id),
        ).fetchone()
        if duplicate:
            raise InventoryValidationError("A fish with this name already exists.")

        connection.execute(
            "UPDATE fish SET name = ?, description = ?, default_unit = ?, low_stock_threshold = ? "
            "WHERE id = ?",
            (clean_name, clean_description, clean_unit, clean_threshold, fish_id),
        )


def deactivate_fish(fish_id: int, database_path: str | Path = DATABASE_PATH) -> None:
    """Deactivate a fish without deleting its history or batches."""
    _backup_before_production_write(database_path)
    with transaction(database_path) as connection:
        existing = connection.execute("SELECT id FROM fish WHERE id = ?", (fish_id,)).fetchone()
        if not existing:
            raise InventoryValidationError("Fish record was not found.")
        connection.execute("UPDATE fish SET active = 0 WHERE id = ?", (fish_id,))


def record_delivery(
    fish_id: int,
    quantity: int,
    unit_cost_minor: int,
    received_at: str,
    expires_at: str = "",
    supplier_name: str = "",
    unit: str = "",
    database_path: str | Path = DATABASE_PATH,
) -> int:
    """Record one stock batch and its receipt movement atomically."""
    if isinstance(fish_id, bool) or not isinstance(fish_id, int) or fish_id <= 0:
        raise InventoryValidationError("Select a valid fish type.")
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0 or quantity > MAX_SQLITE_INTEGER:
        raise InventoryValidationError("Received quantity must be a positive whole number.")
    if (
        isinstance(unit_cost_minor, bool)
        or not isinstance(unit_cost_minor, int)
        or unit_cost_minor < 0
        or unit_cost_minor > MAX_SQLITE_INTEGER
    ):
        raise InventoryValidationError("Unit purchase cost must be a non-negative whole number of ngwee.")

    received_date = _parse_iso_date(received_at, "Received date")
    expiry_date = _parse_iso_date(expires_at, "Expiry date", required=False)
    if received_date > _local_today():
        raise InventoryValidationError("Received date cannot be in the future.")
    if expiry_date is not None and expiry_date < received_date:
        raise InventoryValidationError("Expiry date cannot be earlier than the received date.")

    supplier = " ".join(supplier_name.split())
    if len(supplier) > 120:
        raise InventoryValidationError("Supplier name must be 120 characters or fewer.")

    _backup_before_production_write(database_path)
    try:
        with transaction(database_path) as connection:
            fish = connection.execute(
                "SELECT default_unit, active FROM fish WHERE id = ?",
                (fish_id,),
            ).fetchone()
            if fish is None:
                raise InventoryValidationError("Fish type was not found.")
            if not fish["active"]:
                raise InventoryValidationError("Cannot record stock for an inactive fish type.")

            batch_unit = " ".join((unit or fish["default_unit"]).split()).lower()
            if not batch_unit or len(batch_unit) > 30:
                raise InventoryValidationError("Batch unit must be between 1 and 30 characters.")
            if batch_unit != fish["default_unit"].lower():
                raise InventoryValidationError("Batch unit must match the fish catalogue unit.")

            cursor = connection.execute(
                "INSERT INTO inventory_batches "
                "(fish_id, quantity_received, quantity_remaining, unit, unit_cost_minor, "
                "received_at, expires_at, supplier_name) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    fish_id,
                    quantity,
                    quantity,
                    batch_unit,
                    unit_cost_minor,
                    received_date.isoformat(),
                    expiry_date.isoformat() if expiry_date else None,
                    supplier or None,
                ),
            )
            batch_id = int(cursor.lastrowid)
            connection.execute(
                "INSERT INTO stock_movements "
                "(batch_id, movement_type, quantity_change, unit_cost_minor, reference_type, "
                "reference_id, created_at, notes) VALUES (?, 'receipt', ?, ?, 'delivery', ?, ?, ?)",
                (
                    batch_id,
                    quantity,
                    unit_cost_minor,
                    batch_id,
                    datetime.now(ZoneInfo(TIMEZONE)).isoformat(timespec="seconds"),
                    "Stock delivery received",
                ),
            )
            return batch_id
    except sqlite3.Error as exc:
        raise DatabaseError(f"Could not record stock delivery: {exc}") from exc


def get_fefo_batches(
    fish_id: int,
    database_path: str | Path = DATABASE_PATH,
) -> list[dict]:
    """Return usable, non-depleted batches in FEFO order."""
    today_text = _local_today().isoformat()
    connection = get_read_only_connection(database_path)
    try:
        rows = connection.execute(
            "SELECT b.id, b.fish_id, f.name AS fish_name, b.quantity_remaining, b.unit, "
            "b.unit_cost_minor, b.received_at, b.expires_at, b.supplier_name "
            "FROM inventory_batches AS b JOIN fish AS f ON f.id = b.fish_id "
            "WHERE b.fish_id = ? AND f.active = 1 AND b.quantity_remaining > 0 "
            "AND (b.expires_at IS NULL OR b.expires_at >= ?) "
            "ORDER BY CASE WHEN b.expires_at IS NULL THEN 1 ELSE 0 END, "
            "b.expires_at ASC, b.received_at ASC, b.id ASC",
            (fish_id, today_text),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def consume_stock_fefo(
    connection: sqlite3.Connection,
    fish_id: int,
    quantity: int,
    order_item_id: int,
    order_id: int,
) -> int:
    """Deduct usable stock in FEFO order using the caller's active transaction.

    Returns the consumed batch cost in ngwee. The caller must commit or roll back
    the same connection together with its order updates.
    """
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        raise InventoryValidationError("Required quantity must be a positive whole number.")

    rows = connection.execute(
        "SELECT b.id, b.quantity_remaining, b.unit_cost_minor "
        "FROM inventory_batches AS b JOIN fish AS f ON f.id = b.fish_id "
        "WHERE b.fish_id = ? AND f.active = 1 AND b.unit = f.default_unit "
        "AND b.quantity_remaining > 0 "
        "AND (b.expires_at IS NULL OR b.expires_at >= ?) "
        "ORDER BY CASE WHEN b.expires_at IS NULL THEN 1 ELSE 0 END, "
        "b.expires_at ASC, b.received_at ASC, b.id ASC",
        (fish_id, _local_today().isoformat()),
    ).fetchall()

    available_quantity = sum(row["quantity_remaining"] for row in rows)
    if available_quantity < quantity:
        raise InventoryValidationError("Insufficient usable stock for this fish type.")

    remaining = quantity
    total_cost = 0
    for batch in rows:
        consumed = min(batch["quantity_remaining"], remaining)
        batch_cost = consumed * batch["unit_cost_minor"]
        if batch_cost > MAX_SQLITE_INTEGER or total_cost + batch_cost > MAX_SQLITE_INTEGER:
            raise InventoryValidationError("The calculated ingredient cost exceeds the supported ngwee range.")

        update = connection.execute(
            "UPDATE inventory_batches SET quantity_remaining = quantity_remaining - ? "
            "WHERE id = ? AND quantity_remaining >= ?",
            (consumed, batch["id"], consumed),
        )
        if update.rowcount != 1:
            raise InventoryValidationError("Stock changed while completing the order. Please try again.")

        connection.execute(
            "INSERT INTO stock_movements "
            "(batch_id, movement_type, quantity_change, unit_cost_minor, reference_type, "
            "reference_id, created_at, notes) VALUES (?, 'consumption', ?, ?, 'order', ?, ?, ?)",
            (
                batch["id"],
                -consumed,
                batch["unit_cost_minor"],
                order_id,
                datetime.now(ZoneInfo(TIMEZONE)).isoformat(timespec="seconds"),
                f"Consumed for order {order_id}",
            ),
        )
        connection.execute(
            "INSERT INTO order_item_consumption "
            "(order_item_id, batch_id, quantity_consumed, cost_minor) VALUES (?, ?, ?, ?)",
            (order_item_id, batch["id"], consumed, batch_cost),
        )
        total_cost += batch_cost
        remaining -= consumed
        if remaining == 0:
            break

    return total_cost


def select_fefo_batches(
    fish_id: int,
    quantity: int,
    database_path: str | Path = DATABASE_PATH,
) -> list[dict]:
    """Select enough eligible stock in FEFO order without changing quantities."""
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        raise InventoryValidationError("Required quantity must be a positive whole number.")
    selected: list[dict] = []
    outstanding = quantity
    for batch in get_fefo_batches(fish_id, database_path):
        take = min(batch["quantity_remaining"], outstanding)
        selected.append({**batch, "quantity_selected": take})
        outstanding -= take
        if outstanding == 0:
            return selected
    raise InventoryValidationError("Insufficient usable stock for this fish type.")


def list_inventory_batches(
    search_text: str = "",
    status: str = "all",
    database_path: str | Path = DATABASE_PATH,
    today: date | None = None,
    fish_id: int | None = None,
) -> list[dict]:
    """List batches with freshness labels and optional search/status filtering."""
    valid_statuses = {"all", "fresh", "near_expiry", "expired", "no_expiry", "depleted"}
    if status not in valid_statuses:
        raise InventoryValidationError("Choose a valid stock status filter.")

    connection = get_read_only_connection(database_path)
    try:
        rows = connection.execute(
            "SELECT b.id, b.fish_id, f.name AS fish_name, f.active AS fish_active, "
            "b.quantity_received, b.quantity_remaining, b.unit, b.unit_cost_minor, "
            "b.received_at, b.expires_at, b.supplier_name "
            "FROM inventory_batches AS b JOIN fish AS f ON f.id = b.fish_id "
            "WHERE (? = '' OR lower(f.name) LIKE lower(?) OR lower(coalesce(b.supplier_name, '')) LIKE lower(?)) "
            "AND (? IS NULL OR f.id = ?) "
            "ORDER BY CASE WHEN b.expires_at IS NULL THEN 1 ELSE 0 END, "
            "b.expires_at ASC, b.received_at ASC, b.id ASC",
            (search_text.strip(), f"%{search_text.strip()}%", f"%{search_text.strip()}%", fish_id, fish_id),
        ).fetchall()
        batches = []
        for row in rows:
            batch = dict(row)
            batch["freshness"] = (
                "depleted" if batch["quantity_remaining"] <= 0
                else classify_freshness(batch["expires_at"], today)
            )
            if status == "all" or batch["freshness"] == status:
                batches.append(batch)
        return batches
    finally:
        connection.close()


def get_inventory_summary(
    database_path: str | Path = DATABASE_PATH,
    today: date | None = None,
) -> dict:
    """Calculate inventory totals and alerts from active fish batches."""
    current_date = today or _local_today()
    connection = get_read_only_connection(database_path)
    try:
        fish_count = connection.execute("SELECT COUNT(*) FROM fish WHERE active = 1").fetchone()[0]
        fish_rows = connection.execute(
            "SELECT f.id, f.name, f.default_unit, f.low_stock_threshold, "
            "coalesce(sum(CASE WHEN b.quantity_remaining > 0 "
            "AND (b.expires_at IS NULL OR b.expires_at >= ?) "
            "THEN b.quantity_remaining ELSE 0 END), 0) AS available_quantity "
            "FROM fish AS f LEFT JOIN inventory_batches AS b ON b.fish_id = f.id "
            "WHERE f.active = 1 GROUP BY f.id ORDER BY lower(f.name)",
            (current_date.isoformat(),),
        ).fetchall()
        batches = connection.execute(
            "SELECT b.quantity_remaining, b.expires_at, b.unit FROM inventory_batches AS b "
            "JOIN fish AS f ON f.id = b.fish_id WHERE f.active = 1"
        ).fetchall()

        available_total = sum(row["available_quantity"] for row in fish_rows)
        available_by_unit: dict[str, int] = {}
        for row in fish_rows:
            unit = row["default_unit"]
            available_by_unit[unit] = available_by_unit.get(unit, 0) + row["available_quantity"]
        low_stock = [
            {"id": row["id"], "name": row["name"], "quantity": row["available_quantity"],
             "unit": row["default_unit"], "threshold": row["low_stock_threshold"]}
            for row in fish_rows
            if row["low_stock_threshold"] > 0 and row["available_quantity"] <= row["low_stock_threshold"]
        ]
        near_expiry_quantity = 0
        expired_quantity = 0
        near_expiry_by_unit: dict[str, int] = {}
        expired_by_unit: dict[str, int] = {}
        for batch in batches:
            if batch["quantity_remaining"] <= 0:
                continue
            freshness = classify_freshness(batch["expires_at"], current_date)
            if freshness == "near_expiry":
                near_expiry_quantity += batch["quantity_remaining"]
                near_expiry_by_unit[batch["unit"]] = (
                    near_expiry_by_unit.get(batch["unit"], 0) + batch["quantity_remaining"]
                )
            elif freshness == "expired":
                expired_quantity += batch["quantity_remaining"]
                expired_by_unit[batch["unit"]] = (
                    expired_by_unit.get(batch["unit"], 0) + batch["quantity_remaining"]
                )

        return {
            "fish_type_count": fish_count,
            "available_stock": available_total,
            "available_stock_display": _format_unit_quantities(available_by_unit),
            "low_stock_count": len(low_stock),
            "low_stock_alerts": low_stock,
            "near_expiry_quantity": near_expiry_quantity,
            "near_expiry_display": _format_unit_quantities(near_expiry_by_unit),
            "expired_quantity": expired_quantity,
            "expired_display": _format_unit_quantities(expired_by_unit),
        }
    finally:
        connection.close()
