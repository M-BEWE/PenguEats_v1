"""Financial recognition tests using temporary SQLite databases."""

import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from app import create_app
from config import TIMEZONE
from database.db import transaction
from database.init_db import initialise_database
from services.customer_service import create_customer
from services.finance_service import get_finance_summary
from services.inventory_service import create_fish, record_delivery
from services.order_service import complete_order, create_menu_dish, create_order, mark_order_paid


class FinanceSummaryTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.database_path = Path(temporary_directory.name) / "finance-test.db"
        initialise_database(self.database_path)
        today = datetime.now(ZoneInfo(TIMEZONE)).date()
        fish_id = create_fish("Bream", "", "kg", self.database_path)
        record_delivery(
            fish_id, 200, 25, today.isoformat(), (today + timedelta(days=30)).isoformat(),
            database_path=self.database_path,
        )
        customer_id = create_customer("Nala the Seal", database_path=self.database_path)
        dish_id = create_menu_dish("Grilled Bream", "", 5000, [(fish_id, 2)], self.database_path)

        self.paid_order_id = create_order(customer_id, [(dish_id, 1)], self.database_path)
        complete_order(self.paid_order_id, self.database_path)
        mark_order_paid(self.paid_order_id, self.database_path)

        self.unpaid_order_id = create_order(customer_id, [(dish_id, 2)], self.database_path)
        complete_order(self.unpaid_order_id, self.database_path)

        self.cancelled_order_id = create_order(customer_id, [(dish_id, 1)], self.database_path)
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute(
                "UPDATE orders SET status = 'cancelled', is_paid = 1, paid_at = ? WHERE id = ?",
                (datetime.now(ZoneInfo(TIMEZONE)).isoformat(timespec="seconds"), self.cancelled_order_id),
            )
            connection.commit()
        finally:
            connection.close()

        with transaction(self.database_path) as connection:
            connection.execute(
                "INSERT INTO expenses (category, description, amount_minor, expense_date) "
                "VALUES (?, ?, ?, ?)",
                ("rent", "Ice-block rent", 100, today.isoformat()),
            )

    def test_only_completed_paid_orders_are_recognized(self) -> None:
        summary = get_finance_summary("all", self.database_path)

        self.assertEqual(summary["revenue_minor"], 5000)
        self.assertEqual(summary["cogs_minor"], 50)
        self.assertEqual(summary["expenses_minor"], 100)
        self.assertEqual(summary["gross_profit_minor"], 4950)
        self.assertEqual(summary["net_profit_minor"], 4850)
        self.assertEqual(summary["paid_order_count"], 1)
        for field in ("revenue_minor", "cogs_minor", "expenses_minor", "net_profit_minor"):
            self.assertIsInstance(summary[field], int)

    def test_period_filter_and_finance_route(self) -> None:
        summary = get_finance_summary("today", self.database_path)
        self.assertEqual(summary["revenue_minor"], 5000)

        app = create_app({"TESTING": True, "DATABASE_PATH": str(self.database_path)})
        response = app.test_client().get("/finance?period=all")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Recognized revenue", response.data)
        self.assertIn(b"ZMW 50.00", response.data)
        self.assertIn(b"ZMW 0.50", response.data)

    def test_cancelled_and_unpaid_orders_do_not_change_revenue(self) -> None:
        summary = get_finance_summary("all", self.database_path)
        self.assertEqual(summary["revenue_minor"], 5000)
        self.assertNotEqual(summary["revenue_minor"], 5000 + 10000)
        self.assertNotEqual(summary["revenue_minor"], 5000 + 5000)
