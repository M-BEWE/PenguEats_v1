"""Read-only financial summaries using integer ngwee and paid completed orders."""

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from config import DATABASE_PATH, TIMEZONE
from database.db import get_read_only_connection


VALID_PERIODS = {"today", "month", "all"}


def _date_range(period: str) -> tuple[str | None, str | None]:
    if period not in VALID_PERIODS:
        period = "month"
    today = datetime.now(ZoneInfo(TIMEZONE)).date()
    if period == "today":
        return today.isoformat(), today.isoformat()
    if period == "month":
        first_day = today.replace(day=1)
        return first_day.isoformat(), today.isoformat()
    return None, None


def _sum_for_period(connection, query: str, period_start: str | None, period_end: str | None) -> int:
    if period_start is None:
        row = connection.execute(query, ()).fetchone()
    else:
        row = connection.execute(query, (period_start, period_end)).fetchone()
    return int(row[0] or 0)


def get_finance_summary(
    period: str = "month",
    database_path: str | Path = DATABASE_PATH,
) -> dict:
    """Return revenue, COGS, expenses and profit for the selected period.

    Sales are recognized only for orders which are both completed and paid.
    The paid date determines the reporting period; COGS follows the same orders.
    """
    if period not in VALID_PERIODS:
        period = "month"
    period_start, period_end = _date_range(period)
    date_filter = " AND substr(paid_at, 1, 10) BETWEEN ? AND ?" if period_start else ""

    revenue_query = (
        "SELECT coalesce(sum(total_minor), 0) FROM orders "
        "WHERE status = 'completed' AND is_paid = 1" + date_filter
    )
    cogs_query = (
        "SELECT coalesce(sum(consumption.cost_minor), 0) "
        "FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id "
        "JOIN order_item_consumption AS consumption ON consumption.order_item_id = oi.id "
        "WHERE o.status = 'completed' AND o.is_paid = 1" + date_filter.replace("paid_at", "o.paid_at")
    )
    expense_filter = " WHERE expense_date BETWEEN ? AND ?" if period_start else ""
    expense_query = "SELECT coalesce(sum(amount_minor), 0) FROM expenses" + expense_filter
    count_query = "SELECT count(*) FROM orders WHERE status = 'completed' AND is_paid = 1" + date_filter

    connection = get_read_only_connection(database_path)
    try:
        revenue = _sum_for_period(connection, revenue_query, period_start, period_end)
        cogs = _sum_for_period(connection, cogs_query, period_start, period_end)
        expenses = _sum_for_period(connection, expense_query, period_start, period_end)
        paid_order_count = _sum_for_period(connection, count_query, period_start, period_end)
        gross_profit = revenue - cogs
        return {
            "period": period,
            "period_start": period_start,
            "period_end": period_end,
            "revenue_minor": revenue,
            "cogs_minor": cogs,
            "expenses_minor": expenses,
            "gross_profit_minor": gross_profit,
            "net_profit_minor": gross_profit - expenses,
            "paid_order_count": paid_order_count,
        }
    finally:
        connection.close()
