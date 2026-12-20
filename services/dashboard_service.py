"""Read-only dashboard summaries assembled from existing domain services."""

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from config import DATABASE_PATH, TIMEZONE
from database.db import get_read_only_connection
from services.finance_service import get_finance_summary
from services.inventory_service import get_inventory_summary


def get_dashboard_summary(database_path: str | Path = DATABASE_PATH) -> dict:
    """Return today's paid sales, completed orders, inventory alerts and recent orders."""
    today = datetime.now(ZoneInfo(TIMEZONE)).date().isoformat()
    connection = get_read_only_connection(database_path)
    try:
        completed_order_count = connection.execute(
            "SELECT count(*) FROM orders WHERE status = 'completed' "
            "AND substr(completed_at, 1, 10) = ?",
            (today,),
        ).fetchone()[0]
        recent_orders = [
            dict(row)
            for row in connection.execute(
                "SELECT o.id, c.name AS customer_name, o.total_minor, o.status, o.is_paid, o.created_at "
                "FROM orders AS o JOIN customers AS c ON c.id = o.customer_id "
                "ORDER BY o.created_at DESC, o.id DESC LIMIT 5"
            ).fetchall()
        ]
    finally:
        connection.close()

    return {
        "finance": get_finance_summary("today", database_path),
        "inventory": get_inventory_summary(database_path),
        "completed_order_count": completed_order_count,
        "recent_orders": recent_orders,
    }
