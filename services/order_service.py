"""Order and fish-based menu workflows using the existing SQLite schema."""

import sqlite3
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
from services.inventory_service import InventoryValidationError, consume_stock_fefo


class OrderValidationError(Exception):
    """Raised when an order or menu item cannot be accepted."""


MAX_SQLITE_INTEGER = 9_223_372_036_854_775_807


def _backup_before_production_write(database_path: str | Path) -> None:
    if Path(database_path).resolve() == Path(DATABASE_PATH).resolve():
        backup_production_database(database_path)


def _positive_integer(value: int, label: str, allow_zero: bool = False) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise OrderValidationError(f"{label} must be a whole number.")
    minimum = 0 if allow_zero else 1
    if value < minimum or value > MAX_SQLITE_INTEGER:
        raise OrderValidationError(f"{label} is outside the supported range.")
    return value


def _normalize_items(items: list[tuple[int, int]]) -> dict[int, int]:
    normalized: dict[int, int] = {}
    if not items:
        raise OrderValidationError("Add at least one menu item to the order.")
    for recipe_id, quantity in items:
        recipe_id = _positive_integer(recipe_id, "Menu item")
        quantity = _positive_integer(quantity, "Item quantity")
        combined = normalized.get(recipe_id, 0) + quantity
        if combined > MAX_SQLITE_INTEGER:
            raise OrderValidationError("Combined item quantity is outside the supported range.")
        normalized[recipe_id] = combined
    return normalized


def create_menu_dish(
    name: str,
    description: str,
    selling_price_minor: int,
    ingredients: list[tuple[int, int]],
    database_path: str | Path = DATABASE_PATH,
) -> int:
    """Create a simple fish-based menu dish using recipes and recipe_ingredients."""
    clean_name = " ".join(name.split())
    clean_description = " ".join(description.split())
    if not clean_name or len(clean_name) > 100:
        raise OrderValidationError("Dish name is required and must be 100 characters or fewer.")
    if len(clean_description) > 500:
        raise OrderValidationError("Dish description must be 500 characters or fewer.")
    price = _positive_integer(selling_price_minor, "Selling price", allow_zero=True)
    if not ingredients:
        raise OrderValidationError("A dish must require at least one fish ingredient.")

    normalized_ingredients: dict[int, int] = {}
    for fish_id, quantity_required in ingredients:
        fish_id = _positive_integer(fish_id, "Fish type")
        quantity_required = _positive_integer(quantity_required, "Ingredient quantity")
        if fish_id in normalized_ingredients:
            raise OrderValidationError("List each fish type once per dish and combine its required quantity.")
        normalized_ingredients[fish_id] = quantity_required

    _backup_before_production_write(database_path)
    try:
        with transaction(database_path) as connection:
            duplicate = connection.execute(
                "SELECT id FROM recipes WHERE lower(trim(name)) = lower(trim(?))",
                (clean_name,),
            ).fetchone()
            if duplicate:
                raise OrderValidationError("A dish with this name already exists.")

            fish_units = {}
            for fish_id in normalized_ingredients:
                fish = connection.execute(
                    "SELECT default_unit, active FROM fish WHERE id = ?",
                    (fish_id,),
                ).fetchone()
                if fish is None or not fish["active"]:
                    raise OrderValidationError("Choose active fish types for every dish ingredient.")
                fish_units[fish_id] = fish["default_unit"]

            cursor = connection.execute(
                "INSERT INTO recipes (name, description, selling_price_minor, active) "
                "VALUES (?, ?, ?, 1)",
                (clean_name, clean_description, price),
            )
            recipe_id = int(cursor.lastrowid)
            connection.executemany(
                "INSERT INTO recipe_ingredients (recipe_id, fish_id, quantity_required, unit) "
                "VALUES (?, ?, ?, ?)",
                [
                    (recipe_id, fish_id, quantity, fish_units[fish_id])
                    for fish_id, quantity in normalized_ingredients.items()
                ],
            )
            return recipe_id
    except (OrderValidationError, DatabaseError):
        raise
    except sqlite3.Error as exc:
        raise DatabaseError(f"Could not save menu dish: {exc}") from exc


def list_menu_dishes(database_path: str | Path = DATABASE_PATH) -> list[dict]:
    connection = get_read_only_connection(database_path)
    try:
        rows = connection.execute(
            "SELECT r.id, r.name, r.description, r.selling_price_minor, "
            "GROUP_CONCAT(f.name || ' (' || ri.quantity_required || ' ' || ri.unit || ')', ', ') AS ingredients "
            "FROM recipes AS r LEFT JOIN recipe_ingredients AS ri ON ri.recipe_id = r.id "
            "LEFT JOIN fish AS f ON f.id = ri.fish_id WHERE r.active = 1 "
            "GROUP BY r.id ORDER BY lower(r.name)"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def _validate_order_stock(connection: sqlite3.Connection, items: dict[int, int]) -> dict[int, list[dict]]:
    required_by_fish: dict[int, int] = {}
    ingredients_by_recipe: dict[int, list[dict]] = {}

    for recipe_id, item_quantity in items.items():
        recipe = connection.execute(
            "SELECT id FROM recipes WHERE id = ? AND active = 1",
            (recipe_id,),
        ).fetchone()
        if recipe is None:
            raise OrderValidationError("One or more selected menu dishes are unavailable.")

        ingredient_rows = connection.execute(
            "SELECT ri.fish_id, ri.quantity_required, ri.unit, f.name AS fish_name, "
            "f.default_unit, f.active AS fish_active FROM recipe_ingredients AS ri "
            "JOIN fish AS f ON f.id = ri.fish_id WHERE ri.recipe_id = ?",
            (recipe_id,),
        ).fetchall()
        if not ingredient_rows:
            raise OrderValidationError("A selected dish has no fish ingredients configured.")

        ingredients_by_recipe[recipe_id] = [dict(row) for row in ingredient_rows]
        for ingredient in ingredient_rows:
            if not ingredient["fish_active"] or ingredient["unit"] != ingredient["default_unit"]:
                raise OrderValidationError("A dish contains an inactive fish type or mismatched unit.")
            needed = ingredient["quantity_required"] * item_quantity
            if needed > MAX_SQLITE_INTEGER:
                raise OrderValidationError("Required ingredient quantity is outside the supported range.")
            combined = required_by_fish.get(ingredient["fish_id"], 0) + needed
            if combined > MAX_SQLITE_INTEGER:
                raise OrderValidationError("Combined ingredient quantity is outside the supported range.")
            required_by_fish[ingredient["fish_id"]] = combined

    today = datetime.now(ZoneInfo(TIMEZONE)).date().isoformat()
    for fish_id, required_quantity in required_by_fish.items():
        available = connection.execute(
            "SELECT coalesce(sum(b.quantity_remaining), 0) FROM inventory_batches AS b "
            "JOIN fish AS f ON f.id = b.fish_id WHERE b.fish_id = ? AND f.active = 1 "
            "AND b.unit = f.default_unit "
            "AND b.quantity_remaining > 0 AND (b.expires_at IS NULL OR b.expires_at >= ?)",
            (fish_id, today),
        ).fetchone()[0]
        if available < required_quantity:
            fish_name = next(
                ingredient["fish_name"]
                for ingredients in ingredients_by_recipe.values()
                for ingredient in ingredients
                if ingredient["fish_id"] == fish_id
            )
            raise OrderValidationError(
                f"Insufficient usable stock for {fish_name}: need {required_quantity}, have {available}."
            )

    return ingredients_by_recipe


def create_order(
    customer_id: int,
    items: list[tuple[int, int]],
    database_path: str | Path = DATABASE_PATH,
) -> int:
    """Create a pending draft order and validate all required usable stock."""
    customer_id = _positive_integer(customer_id, "Customer")
    normalized_items = _normalize_items(items)
    _backup_before_production_write(database_path)

    try:
        with transaction(database_path) as connection:
            customer = connection.execute("SELECT id FROM customers WHERE id = ?", (customer_id,)).fetchone()
            if customer is None:
                raise OrderValidationError("Choose a registered customer.")

            ingredients = _validate_order_stock(connection, normalized_items)
            order_lines = []
            subtotal = 0
            for recipe_id, quantity in normalized_items.items():
                recipe = connection.execute(
                    "SELECT selling_price_minor FROM recipes WHERE id = ?",
                    (recipe_id,),
                ).fetchone()
                unit_price = recipe["selling_price_minor"]
                line_total = unit_price * quantity
                if line_total > MAX_SQLITE_INTEGER or subtotal + line_total > MAX_SQLITE_INTEGER:
                    raise OrderValidationError("Order total is outside the supported ngwee range.")
                subtotal += line_total
                order_lines.append((recipe_id, quantity, unit_price, line_total))

            created_at = datetime.now(ZoneInfo(TIMEZONE)).isoformat(timespec="seconds")
            cursor = connection.execute(
                "INSERT INTO orders (customer_id, created_at, status, subtotal_minor, total_minor) "
                "VALUES (?, ?, 'draft', ?, ?)",
                (customer_id, created_at, subtotal, subtotal),
            )
            order_id = int(cursor.lastrowid)
            connection.executemany(
                "INSERT INTO order_items (order_id, recipe_id, quantity, unit_price_minor, line_total_minor) "
                "VALUES (?, ?, ?, ?, ?)",
                [(order_id, recipe_id, quantity, price, line_total) for recipe_id, quantity, price, line_total in order_lines],
            )
            return order_id
    except (OrderValidationError, DatabaseError):
        raise
    except sqlite3.Error as exc:
        raise DatabaseError(f"Could not create order: {exc}") from exc


def list_orders(
    search_text: str = "",
    status: str = "all",
    payment: str = "all",
    database_path: str | Path = DATABASE_PATH,
) -> list[dict]:
    """List orders with safe status/payment filters."""
    if status not in {"all", "pending", "completed", "cancelled"}:
        raise OrderValidationError("Choose a valid order status filter.")
    if payment not in {"all", "paid", "unpaid"}:
        raise OrderValidationError("Choose a valid payment filter.")

    conditions = []
    parameters: list[object] = []
    if status == "pending":
        conditions.append("o.status = 'draft'")
    elif status != "all":
        conditions.append("o.status = ?")
        parameters.append(status)
    if payment == "paid":
        conditions.append("o.is_paid = 1")
    elif payment == "unpaid":
        conditions.append("o.is_paid = 0")
    if search_text.strip():
        conditions.append("(lower(c.name) LIKE lower(?) OR cast(o.id AS TEXT) LIKE ?)")
        pattern = f"%{search_text.strip()}%"
        parameters.extend((pattern, pattern))

    query = (
        "SELECT o.id, o.customer_id, c.name AS customer_name, o.created_at, o.status, "
        "o.is_paid, o.subtotal_minor, o.total_minor, o.completed_at "
        "FROM orders AS o JOIN customers AS c ON c.id = o.customer_id"
    )
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY o.created_at DESC, o.id DESC"

    connection = get_read_only_connection(database_path)
    try:
        return [dict(row) for row in connection.execute(query, parameters).fetchall()]
    finally:
        connection.close()


def get_order_details(order_id: int, database_path: str | Path = DATABASE_PATH) -> dict | None:
    connection = get_read_only_connection(database_path)
    try:
        row = connection.execute(
            "SELECT o.*, c.name AS customer_name, c.contact AS customer_contact "
            "FROM orders AS o JOIN customers AS c ON c.id = o.customer_id WHERE o.id = ?",
            (order_id,),
        ).fetchone()
        if row is None:
            return None
        order = dict(row)
        order["items"] = [
            dict(item)
            for item in connection.execute(
                "SELECT oi.id, oi.recipe_id, r.name AS dish_name, oi.quantity, "
                "oi.unit_price_minor, oi.line_total_minor, "
                "coalesce(sum(oic.cost_minor), 0) AS cogs_minor "
                "FROM order_items AS oi JOIN recipes AS r ON r.id = oi.recipe_id "
                "LEFT JOIN order_item_consumption AS oic ON oic.order_item_id = oi.id "
                "WHERE oi.order_id = ? GROUP BY oi.id ORDER BY oi.id",
                (order_id,),
            ).fetchall()
        ]
        order["total_cogs_minor"] = sum(item["cogs_minor"] for item in order["items"])
        return order
    finally:
        connection.close()


def complete_order(order_id: int, database_path: str | Path = DATABASE_PATH) -> int:
    """Complete an order and deduct its ingredients exactly once, atomically."""
    order_id = _positive_integer(order_id, "Order")
    _backup_before_production_write(database_path)
    try:
        with transaction(database_path) as connection:
            order = connection.execute(
                "SELECT id, status FROM orders WHERE id = ?",
                (order_id,),
            ).fetchone()
            if order is None:
                raise OrderValidationError("Order was not found.")
            if order["status"] != "draft":
                raise OrderValidationError("Only pending orders can be completed.")

            existing_consumption = connection.execute(
                "SELECT 1 FROM order_item_consumption AS c JOIN order_items AS oi "
                "ON oi.id = c.order_item_id WHERE oi.order_id = ? LIMIT 1",
                (order_id,),
            ).fetchone()
            if existing_consumption:
                raise OrderValidationError("This order already has recorded stock consumption.")

            items = connection.execute(
                "SELECT id, recipe_id, quantity FROM order_items WHERE order_id = ? ORDER BY id",
                (order_id,),
            ).fetchall()
            if not items:
                raise OrderValidationError("Cannot complete an order without items.")

            total_cogs = 0
            for item in items:
                ingredient_rows = connection.execute(
                    "SELECT fish_id, quantity_required FROM recipe_ingredients WHERE recipe_id = ?",
                    (item["recipe_id"],),
                ).fetchall()
                if not ingredient_rows:
                    raise OrderValidationError("A dish no longer has its fish ingredients configured.")
                for ingredient in ingredient_rows:
                    needed = ingredient["quantity_required"] * item["quantity"]
                    cost = consume_stock_fefo(
                        connection,
                        ingredient["fish_id"],
                        needed,
                        item["id"],
                        order_id,
                    )
                    total_cogs += cost
                    if total_cogs > MAX_SQLITE_INTEGER:
                        raise OrderValidationError("Order ingredient cost exceeds the supported ngwee range.")

            completed_at = datetime.now(ZoneInfo(TIMEZONE)).isoformat(timespec="seconds")
            cursor = connection.execute(
                "UPDATE orders SET status = 'completed', completed_at = ? "
                "WHERE id = ? AND status = 'draft'",
                (completed_at, order_id),
            )
            if cursor.rowcount != 1:
                raise OrderValidationError("Order status changed while completing. Please try again.")
            return total_cogs
    except (OrderValidationError, InventoryValidationError, DatabaseError):
        raise
    except sqlite3.Error as exc:
        raise DatabaseError(f"Could not complete order: {exc}") from exc


def cancel_order(order_id: int, database_path: str | Path = DATABASE_PATH) -> None:
    order_id = _positive_integer(order_id, "Order")
    _backup_before_production_write(database_path)
    try:
        with transaction(database_path) as connection:
            cursor = connection.execute(
                "UPDATE orders SET status = 'cancelled' WHERE id = ? AND status = 'draft'",
                (order_id,),
            )
            if cursor.rowcount != 1:
                raise OrderValidationError("Only pending orders can be cancelled.")
    except (OrderValidationError, DatabaseError):
        raise
    except sqlite3.Error as exc:
        raise DatabaseError(f"Could not cancel order: {exc}") from exc


def mark_order_paid(order_id: int, database_path: str | Path = DATABASE_PATH) -> None:
    order_id = _positive_integer(order_id, "Order")
    _backup_before_production_write(database_path)
    paid_at = datetime.now(ZoneInfo(TIMEZONE)).isoformat(timespec="seconds")
    try:
        with transaction(database_path) as connection:
            cursor = connection.execute(
                "UPDATE orders SET is_paid = 1, paid_at = ? "
                "WHERE id = ? AND status = 'completed' AND is_paid = 0",
                (paid_at, order_id),
            )
            if cursor.rowcount != 1:
                raise OrderValidationError("Only completed unpaid orders can be marked paid.")
    except (OrderValidationError, DatabaseError):
        raise
    except sqlite3.Error as exc:
        raise DatabaseError(f"Could not mark order as paid: {exc}") from exc
