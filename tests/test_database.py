"""Focused tests for the PenguEats database foundation."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from database.db import get_connection, transaction
from database.init_db import initialise_database


class DatabaseFoundationTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.database_path = Path(temporary_directory.name) / "pengueats-test.db"

    def test_database_initialises_expected_tables(self) -> None:
        initialise_database(self.database_path)

        connection = get_connection(self.database_path)
        try:
            rows = connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
            table_names = {row["name"] for row in rows}
        finally:
            connection.close()

        expected = {
            "fish",
            "inventory_batches",
            "stock_movements",
            "customers",
            "recipes",
            "recipe_ingredients",
            "orders",
            "order_items",
            "order_item_consumption",
            "expenses",
        }
        self.assertEqual(table_names, expected)

    def test_foreign_keys_are_enforced(self) -> None:
        initialise_database(self.database_path)
        connection = get_connection(self.database_path)
        try:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "INSERT INTO inventory_batches "
                    "(fish_id, quantity_received, quantity_remaining, unit, unit_cost_minor, received_at) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (999, 10, 10, "kg", 100, "2026-12-17T00:00:00"),
                )
        finally:
            connection.close()

    def test_transaction_rolls_back_all_changes(self) -> None:
        initialise_database(self.database_path)

        with self.assertRaises(RuntimeError):
            with transaction(self.database_path) as connection:
                connection.execute(
                    "INSERT INTO fish (name, description, default_unit) VALUES (?, ?, ?)",
                    ("Test Fish", "Temporary test row", "kg"),
                )
                raise RuntimeError("force rollback")

        connection = get_connection(self.database_path)
        try:
            count = connection.execute(
                "SELECT COUNT(*) AS count FROM fish"
            ).fetchone()["count"]
        finally:
            connection.close()

        self.assertEqual(count, 0)

    def test_money_uses_integer_ngwee(self) -> None:
        initialise_database(self.database_path)

        with transaction(self.database_path) as connection:
            connection.execute(
                "INSERT INTO recipes (name, selling_price_minor) VALUES (?, ?)",
                ("Test Recipe", 1250),
            )

        connection = get_connection(self.database_path)
        try:
            price = connection.execute(
                "SELECT selling_price_minor FROM recipes WHERE name = ?",
                ("Test Recipe",),
            ).fetchone()["selling_price_minor"]
        finally:
            connection.close()

        self.assertIsInstance(price, int)
        self.assertEqual(price, 1250)


if __name__ == "__main__":
    unittest.main()
