"""Transparent customer preferences derived from completed order history."""

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from config import DATABASE_PATH, TIMEZONE
from database.db import get_read_only_connection


def get_customer_preferences(
    customer_id: int,
    database_path: str | Path = DATABASE_PATH,
) -> dict | None:
    """Return favourite dishes/fish and an explainable repeat-purchase suggestion."""
    connection = get_read_only_connection(database_path)
    try:
        customer = connection.execute(
            "SELECT id, name FROM customers WHERE id = ?",
            (customer_id,),
        ).fetchone()
        if customer is None:
            return None

        favourite_dishes = [
            dict(row)
            for row in connection.execute(
                "SELECT r.id, r.name, sum(oi.quantity) AS quantity_ordered, "
                "count(DISTINCT o.id) AS completed_orders "
                "FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id "
                "JOIN recipes AS r ON r.id = oi.recipe_id "
                "WHERE o.customer_id = ? AND o.status = 'completed' AND r.active = 1 "
                "GROUP BY r.id ORDER BY quantity_ordered DESC, completed_orders DESC, lower(r.name) LIMIT 5",
                (customer_id,),
            ).fetchall()
        ]
        favourite_fish = [
            dict(row)
            for row in connection.execute(
                "SELECT f.id, f.name, b.unit, sum(c.quantity_consumed) AS quantity_consumed "
                "FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id "
                "JOIN order_item_consumption AS c ON c.order_item_id = oi.id "
                "JOIN inventory_batches AS b ON b.id = c.batch_id "
                "JOIN fish AS f ON f.id = b.fish_id "
                "WHERE o.customer_id = ? AND o.status = 'completed' "
                "GROUP BY f.id, b.unit ORDER BY quantity_consumed DESC, lower(f.name) LIMIT 5",
                (customer_id,),
            ).fetchall()
        ]

        frequent_combinations = [
            dict(row)
            for row in connection.execute(
                "SELECT first_recipe.name AS first_dish, second_recipe.name AS second_dish, "
                "count(DISTINCT o.id) AS orders_together "
                "FROM orders AS o JOIN order_items AS first_item ON first_item.order_id = o.id "
                "JOIN order_items AS second_item ON second_item.order_id = o.id "
                "JOIN recipes AS first_recipe ON first_recipe.id = first_item.recipe_id "
                "JOIN recipes AS second_recipe ON second_recipe.id = second_item.recipe_id "
                "WHERE o.customer_id = ? AND o.status = 'completed' "
                "AND first_item.recipe_id < second_item.recipe_id "
                "GROUP BY first_item.recipe_id, second_item.recipe_id "
                "ORDER BY orders_together DESC, lower(first_dish), lower(second_dish) LIMIT 5",
                (customer_id,),
            ).fetchall()
        ]
        recent_orders = [
            dict(row)
            for row in connection.execute(
                "SELECT o.id, o.completed_at, GROUP_CONCAT(r.name, ', ') AS dishes "
                "FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id "
                "JOIN recipes AS r ON r.id = oi.recipe_id "
                "WHERE o.customer_id = ? AND o.status = 'completed' "
                "GROUP BY o.id ORDER BY o.completed_at DESC, o.id DESC LIMIT 5",
                (customer_id,),
            ).fetchall()
        ]

        dish_history = {dish["id"]: dish for dish in favourite_dishes}
        today = datetime.now(ZoneInfo(TIMEZONE)).date().isoformat()
        available_dishes = []
        for recipe in connection.execute(
            "SELECT id, name FROM recipes WHERE active = 1 ORDER BY lower(name)"
        ).fetchall():
            ingredient_rows = connection.execute(
                "SELECT ri.fish_id, ri.quantity_required, ri.unit, f.name AS fish_name, "
                "f.default_unit, f.active FROM recipe_ingredients AS ri "
                "JOIN fish AS f ON f.id = ri.fish_id WHERE ri.recipe_id = ?",
                (recipe["id"],),
            ).fetchall()
            if not ingredient_rows:
                continue

            fish_ids = []
            all_ingredients_available = True
            for ingredient in ingredient_rows:
                if not ingredient["active"] or ingredient["unit"] != ingredient["default_unit"]:
                    all_ingredients_available = False
                    break
                available = connection.execute(
                    "SELECT coalesce(sum(quantity_remaining), 0) FROM inventory_batches "
                    "WHERE fish_id = ? AND unit = ? AND quantity_remaining > 0 "
                    "AND (expires_at IS NULL OR expires_at >= ?)",
                    (ingredient["fish_id"], ingredient["unit"], today),
                ).fetchone()[0]
                if available < ingredient["quantity_required"]:
                    all_ingredients_available = False
                    break
                fish_ids.append((ingredient["fish_id"], ingredient["fish_name"]))
            if all_ingredients_available:
                available_dishes.append({"id": recipe["id"], "name": recipe["name"], "fish": fish_ids})

        recommendation = None
        purchased_candidates = [dish for dish in available_dishes if dish["id"] in dish_history]
        purchased_candidates.sort(
            key=lambda dish: (
                -dish_history[dish["id"]]["quantity_ordered"],
                -dish_history[dish["id"]]["completed_orders"],
                dish["name"].lower(),
            )
        )
        if purchased_candidates:
            favourite = dish_history[purchased_candidates[0]["id"]]
            recommendation = {
                "dish_name": purchased_candidates[0]["name"],
                "reason": (
                    f"This is the customer's most frequently completed dish, "
                    f"ordered {favourite['quantity_ordered']} time(s) across "
                    f"{favourite['completed_orders']} completed order(s). "
                    "All required fish currently have usable, unexpired stock."
                ),
            }
        elif favourite_fish:
            favourite_fish_ids = {fish["id"] for fish in favourite_fish}
            alternatives = [
                dish for dish in available_dishes
                if any(fish_id in favourite_fish_ids for fish_id, _fish_name in dish["fish"])
            ]
            if alternatives:
                top_fish = favourite_fish[0]
                recommendation = {
                    "dish_name": alternatives[0]["name"],
                    "reason": (
                        f"This available dish contains {top_fish['name']}, the customer's most-used fish "
                        "in completed orders. Required stock is currently usable and unexpired."
                    ),
                }

        return {
            "customer": dict(customer),
            "favourite_dishes": favourite_dishes,
            "favourite_fish": favourite_fish,
            "frequent_combinations": frequent_combinations,
            "recent_orders": recent_orders,
            "recommendation": recommendation,
        }
    finally:
        connection.close()
