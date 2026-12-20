"""Tests for the PenguEats Flask migration foundation."""

import sqlite3
import unittest
from pathlib import Path

from app import create_app
from config import DATABASE_PATH, FlaskConfig
from database.db import DatabaseError, get_read_only_connection


class WebFoundationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app({"TESTING": True})
        self.client = self.app.test_client()

    def test_application_factory_creates_app(self) -> None:
        self.assertTrue(self.app.testing)
        self.assertEqual(self.app.config["DATABASE_PATH"], str(DATABASE_PATH))

    def test_database_path_is_absolute_and_existing(self) -> None:
        path = Path(FlaskConfig.DATABASE_PATH)
        self.assertTrue(path.is_absolute())
        self.assertEqual(path, Path(__file__).resolve().parent.parent / "data" / "pengueats.db")
        self.assertTrue(path.is_file())

    def test_read_only_connection_is_query_only(self) -> None:
        connection = get_read_only_connection()
        try:
            self.assertEqual(connection.execute("PRAGMA query_only").fetchone()[0], 1)
            with self.assertRaises(sqlite3.OperationalError):
                connection.execute("CREATE TABLE migration_test_write(id INTEGER)")
        finally:
            connection.close()

    def test_all_eight_routes_render(self) -> None:
        routes = (
            "/",
            "/dashboard",
            "/inventory",
            "/customers",
            "/orders",
            "/finance",
            "/recipes",
            "/preferences",
            "/reports",
        )
        for route in routes:
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"text/html", response.content_type.encode())

    def test_navigation_active_page_is_rendered(self) -> None:
        response = self.client.get("/inventory")
        self.assertIn(b'class="nav-link active"', response.data)
        self.assertIn(b'>Inventory</span>', response.data)

    def test_dashboard_template_renders(self) -> None:
        response = self.client.get("/")
        self.assertIn(b"Good morning, Pingu!", response.data)
        self.assertIn(b"No live sales", response.data)

    def test_placeholder_template_renders(self) -> None:
        response = self.client.get("/finance")
        self.assertIn(b"Finance workspace", response.data)

    def test_custom_404_page_is_rendered(self) -> None:
        response = self.client.get("/does-not-exist")
        self.assertEqual(response.status_code, 404)
        self.assertIn(b"Page not found", response.data)

    def test_missing_database_reports_error(self) -> None:
        missing = Path("/tmp/pengu-eats-missing.db")
        with self.assertRaises(DatabaseError):
            get_read_only_connection(missing)


if __name__ == "__main__":
    unittest.main()
