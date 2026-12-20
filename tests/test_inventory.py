"""Automated tests for fish catalogue management."""

import sqlite3
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from app import create_app
from database.init_db import initialise_database
from database.migrate_inventory import migrate_inventory_schema
from services.inventory_service import (
    DatabaseError,
    InventoryValidationError,
    classify_freshness,
    create_fish,
    deactivate_fish,
    get_fefo_batches,
    get_fish,
    get_inventory_summary,
    list_inventory_batches,
    record_delivery,
    search_fish,
    select_fefo_batches,
    update_fish,
)
from config import TIMEZONE


def local_today() -> date:
    return datetime.now(ZoneInfo(TIMEZONE)).date()


class FishCatalogueTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.database_path = Path(temporary_directory.name) / "inventory-test.db"
        initialise_database(self.database_path)

    def test_create_fish_persists_normalized_values(self) -> None:
        fish_id = create_fish("  Atlantic   Salmon  ", "  Premium fish  ", "  KG  ", self.database_path)

        fish = get_fish(fish_id, self.database_path)
        self.assertEqual(fish["name"], "Atlantic Salmon")
        self.assertEqual(fish["description"], "Premium fish")
        self.assertEqual(fish["default_unit"], "kg")
        self.assertEqual(fish["active"], 1)

    def test_duplicate_fish_name_is_rejected_case_insensitively(self) -> None:
        create_fish("Bream", "", "kg", self.database_path)

        with self.assertRaises(InventoryValidationError):
            create_fish("  bREAM  ", "Another entry", "kg", self.database_path)

    def test_empty_or_missing_fish_fields_are_rejected(self) -> None:
        with self.assertRaises(InventoryValidationError):
            create_fish("   ", "", "kg", self.database_path)
        with self.assertRaises(InventoryValidationError):
            create_fish("Tilapia", "", "  ", self.database_path)

    def test_description_over_limit_is_rejected(self) -> None:
        with self.assertRaises(InventoryValidationError):
            create_fish("Tilapia", "x" * 501, "kg", self.database_path)

    def test_update_fish_rejects_duplicate_name(self) -> None:
        first_id = create_fish("Bream", "", "kg", self.database_path)
        second_id = create_fish("Herring", "", "kg", self.database_path)

        with self.assertRaises(InventoryValidationError):
            update_fish(second_id, "BREAM", "", "kg", self.database_path)

        fish = get_fish(first_id, self.database_path)
        self.assertEqual(fish["name"], "Bream")

    def test_update_and_deactivate_fish(self) -> None:
        fish_id = create_fish("Bream", "Before", "kg", self.database_path)

        update_fish(fish_id, "Sea Bream", "Updated", "kg", self.database_path)
        fish = get_fish(fish_id, self.database_path)
        self.assertEqual(fish["name"], "Sea Bream")
        self.assertEqual(fish["description"], "Updated")

        deactivate_fish(fish_id, self.database_path)
        fish = get_fish(fish_id, self.database_path)
        self.assertEqual(fish["active"], 0)

    def test_search_fish_matches_name_and_description(self) -> None:
        create_fish("Bream", "White sea fish", "kg", self.database_path)
        create_fish("Herring", "Small oily fish", "kg", self.database_path)

        name_matches = search_fish("bream", self.database_path)
        description_matches = search_fish("oily", self.database_path)

        self.assertEqual([row["name"] for row in name_matches], ["Bream"])
        self.assertEqual([row["name"] for row in description_matches], ["Herring"])


class FishCatalogueRouteTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.database_path = Path(temporary_directory.name) / "inventory-route-test.db"
        initialise_database(self.database_path)
        self.app = create_app({"TESTING": True, "DATABASE_PATH": str(self.database_path)})
        self.client = self.app.test_client()

    def test_inventory_page_displays_empty_state(self) -> None:
        response = self.client.get("/inventory")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"No fish types found", response.data)

    def test_add_fish_route(self) -> None:
        response = self.client.post(
            "/inventory/fish",
            data={"name": "Bream", "description": "White fish", "default_unit": "kg"},
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Bream", response.data)

    def test_duplicate_route_returns_validation_message(self) -> None:
        self.client.post(
            "/inventory/fish",
            data={"name": "Bream", "description": "", "default_unit": "kg"},
        )

        response = self.client.post(
            "/inventory/fish",
            data={"name": "bream", "description": "", "default_unit": "kg"},
            follow_redirects=True,
        )

        self.assertIn(b"A fish with this name already exists", response.data)

    def test_edit_and_deactivate_routes(self) -> None:
        fish_id = create_fish("Bream", "", "kg", self.database_path)

        edit_response = self.client.post(
            f"/inventory/fish/{fish_id}/edit",
            data={"name": "Sea Bream", "description": "Updated", "default_unit": "kg"},
            follow_redirects=True,
        )
        self.assertEqual(edit_response.status_code, 200)
        self.assertIn(b"Sea Bream", edit_response.data)

        deactivate_response = self.client.post(
            f"/inventory/fish/{fish_id}/deactivate",
            follow_redirects=True,
        )
        self.assertEqual(deactivate_response.status_code, 200)

        fish = get_fish(fish_id, self.database_path)
        self.assertEqual(fish["active"], 0)


class InventoryBatchTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.database_path = Path(temporary_directory.name) / "inventory-batches.db"
        initialise_database(self.database_path)
        self.today = local_today()
        self.fish_id = create_fish(
            "Bream", "White fish", "kg", self.database_path, low_stock_threshold=5
        )

    def record(self, quantity: int, expiry: date | None, received: date | None = None, cost: int = 1250) -> int:
        received_date = received or self.today
        return record_delivery(
            fish_id=self.fish_id,
            quantity=quantity,
            unit_cost_minor=cost,
            received_at=received_date.isoformat(),
            expires_at=expiry.isoformat() if expiry else "",
            supplier_name="Ice Bay Supplier",
            database_path=self.database_path,
        )

    def test_delivery_creates_batch_and_receipt_movement_atomically(self) -> None:
        batch_id = self.record(12, self.today + timedelta(days=12), cost=2345)
        connection = sqlite3.connect(self.database_path)
        try:
            batch = connection.execute(
                "SELECT quantity_received, quantity_remaining, unit_cost_minor, received_at, expires_at, supplier_name "
                "FROM inventory_batches WHERE id = ?",
                (batch_id,),
            ).fetchone()
            movement = connection.execute(
                "SELECT movement_type, quantity_change, unit_cost_minor FROM stock_movements WHERE batch_id = ?",
                (batch_id,),
            ).fetchone()
        finally:
            connection.close()

        self.assertEqual(batch, (12, 12, 2345, self.today.isoformat(), (self.today + timedelta(days=12)).isoformat(), "Ice Bay Supplier"))
        self.assertEqual(movement, ("receipt", 12, 2345))

    def test_invalid_quantity_cost_and_dates_are_rejected(self) -> None:
        with self.assertRaises(InventoryValidationError):
            self.record(0, self.today + timedelta(days=1))
        with self.assertRaises(InventoryValidationError):
            self.record(-1, self.today + timedelta(days=1))
        with self.assertRaises(InventoryValidationError):
            self.record(9_223_372_036_854_775_808, self.today + timedelta(days=1))
        with self.assertRaises(InventoryValidationError):
            record_delivery(self.fish_id, 2, -1, self.today.isoformat(), database_path=self.database_path)
        with self.assertRaises(InventoryValidationError):
            record_delivery(self.fish_id, 2, 1, "not-a-date", database_path=self.database_path)
        with self.assertRaises(InventoryValidationError):
            record_delivery(
                self.fish_id,
                2,
                1,
                self.today.isoformat(),
                (self.today - timedelta(days=1)).isoformat(),
                database_path=self.database_path,
            )
        with self.assertRaises(InventoryValidationError):
            record_delivery(
                self.fish_id,
                2,
                100,
                self.today.isoformat(),
                (self.today + timedelta(days=2)).isoformat(),
                unit="g",
                database_path=self.database_path,
            )

    def test_failed_movement_insert_rolls_back_batch(self) -> None:
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute(
                "CREATE TRIGGER reject_receipt BEFORE INSERT ON stock_movements "
                "WHEN NEW.movement_type = 'receipt' BEGIN SELECT RAISE(ABORT, 'forced failure'); END"
            )
            connection.commit()
        finally:
            connection.close()

        with self.assertRaises(DatabaseError):
            self.record(4, self.today + timedelta(days=4))

        connection = sqlite3.connect(self.database_path)
        try:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM inventory_batches").fetchone()[0], 0)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM stock_movements").fetchone()[0], 0)
        finally:
            connection.close()

    def test_freshness_classification_boundaries(self) -> None:
        reference = date(2026, 12, 20)
        self.assertEqual(classify_freshness(None, reference), "no_expiry")
        self.assertEqual(classify_freshness("2026-12-19", reference), "expired")
        self.assertEqual(classify_freshness("2026-12-20", reference), "near_expiry")
        self.assertEqual(classify_freshness("2026-12-22", reference), "near_expiry")
        self.assertEqual(classify_freshness("2026-12-23", reference), "fresh")

    def test_fefo_excludes_expired_and_depleted_batches(self) -> None:
        earliest = self.record(3, self.today + timedelta(days=2), self.today - timedelta(days=1))
        later = self.record(5, self.today + timedelta(days=7), self.today - timedelta(days=1))
        no_expiry = self.record(7, None, self.today - timedelta(days=1))
        expired = self.record(11, self.today - timedelta(days=1), self.today - timedelta(days=5))
        depleted = self.record(13, self.today + timedelta(days=1), self.today - timedelta(days=1))
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute("UPDATE inventory_batches SET quantity_remaining = 0 WHERE id = ?", (depleted,))
            connection.commit()
        finally:
            connection.close()

        eligible = get_fefo_batches(self.fish_id, self.database_path)
        self.assertEqual([batch["id"] for batch in eligible], [earliest, later, no_expiry])
        self.assertNotIn(expired, [batch["id"] for batch in eligible])
        self.assertNotIn(depleted, [batch["id"] for batch in eligible])

        selected = select_fefo_batches(self.fish_id, 4, self.database_path)
        self.assertEqual([(batch["id"], batch["quantity_selected"]) for batch in selected], [(earliest, 3), (later, 1)])
        with self.assertRaises(InventoryValidationError):
            select_fefo_batches(self.fish_id, 100, self.database_path)

    def test_inventory_summary_uses_usable_quantity_and_threshold(self) -> None:
        self.record(3, self.today + timedelta(days=1))
        self.record(2, self.today - timedelta(days=1), self.today - timedelta(days=3))

        summary = get_inventory_summary(self.database_path, self.today)

        self.assertEqual(summary["fish_type_count"], 1)
        self.assertEqual(summary["available_stock"], 3)
        self.assertEqual(summary["low_stock_count"], 1)
        self.assertEqual(summary["near_expiry_quantity"], 3)
        self.assertEqual(summary["expired_quantity"], 2)
        self.assertEqual(summary["available_stock_display"], "3 kg")
        self.assertEqual(summary["near_expiry_display"], "3 kg")
        self.assertEqual(summary["expired_display"], "2 kg")

    def test_batch_search_and_status_filters(self) -> None:
        fresh_id = self.record(6, self.today + timedelta(days=8))
        near_id = self.record(4, self.today + timedelta(days=2))
        expired_id = self.record(2, self.today - timedelta(days=1), self.today - timedelta(days=2))

        near = list_inventory_batches(status="near_expiry", database_path=self.database_path, today=self.today)
        searched = list_inventory_batches(search_text="Bream", status="all", database_path=self.database_path, today=self.today)
        expired = list_inventory_batches(status="expired", database_path=self.database_path, today=self.today)

        self.assertEqual([batch["id"] for batch in near], [near_id])
        self.assertEqual({batch["id"] for batch in searched}, {fresh_id, near_id, expired_id})
        self.assertEqual([batch["id"] for batch in expired], [expired_id])


class InventoryMigrationTests(unittest.TestCase):
    def test_additive_migration_preserves_existing_fish_data(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        database_path = Path(temporary_directory.name) / "legacy.db"
        connection = sqlite3.connect(database_path)
        try:
            connection.execute(
                "CREATE TABLE fish (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, "
                "description TEXT, default_unit TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1)"
            )
            connection.execute("INSERT INTO fish (name, description, default_unit) VALUES (?, ?, ?)", ("Bream", "Saved fish", "kg"))
            connection.commit()
        finally:
            connection.close()

        original_database_bytes = database_path.read_bytes()
        backup_path = migrate_inventory_schema(database_path)

        connection = sqlite3.connect(f"file:{database_path}?mode=ro", uri=True)
        try:
            self.assertEqual(connection.execute("SELECT name, description, low_stock_threshold FROM fish").fetchone(), ("Bream", "Saved fish", 0))
            self.assertIsNotNone(connection.execute("SELECT name FROM sqlite_master WHERE type='index' AND name='uq_fish_name_nocase'").fetchone())
        finally:
            connection.close()
        self.assertTrue(backup_path.is_file())
        self.assertEqual(backup_path.read_bytes(), original_database_bytes)


class InventoryDashboardRouteTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.database_path = Path(temporary_directory.name) / "inventory-page.db"
        initialise_database(self.database_path)
        self.app = create_app({"TESTING": True, "DATABASE_PATH": str(self.database_path)})
        self.client = self.app.test_client()
        self.today = local_today()
        self.fish_id = create_fish("Bream", "", "kg", self.database_path, low_stock_threshold=5)

    def test_delivery_route_and_dashboard_batch_history(self) -> None:
        response = self.client.post(
            "/inventory/deliveries",
            data={
                "fish_id": str(self.fish_id),
                "quantity": "9",
                "unit_cost_minor": "875",
                "received_at": self.today.isoformat(),
                "expires_at": (self.today + timedelta(days=10)).isoformat(),
                "supplier_name": "Ice Bay",
                "unit": "kg",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Ice Bay", response.data)
        self.assertIn(b"Fresh", response.data)

    def test_dashboard_shows_low_stock_and_status_filter(self) -> None:
        record_delivery(
            self.fish_id, 2, 100, self.today.isoformat(),
            (self.today + timedelta(days=8)).isoformat(), database_path=self.database_path,
        )
        response = self.client.get("/inventory?status=fresh&fish_id=" + str(self.fish_id))
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Low stock", response.data)
        self.assertIn(b"2", response.data)

    def test_invalid_delivery_is_rejected_without_batch(self) -> None:
        response = self.client.post(
            "/inventory/deliveries",
            data={"fish_id": str(self.fish_id), "quantity": "0", "unit_cost_minor": "10", "received_at": self.today.isoformat()},
            follow_redirects=True,
        )
        self.assertIn(b"Received quantity must be greater than zero", response.data)
        missing_cost_response = self.client.post(
            "/inventory/deliveries",
            data={
                "fish_id": str(self.fish_id),
                "quantity": "3",
                "unit_cost_minor": "",
                "received_at": self.today.isoformat(),
            },
            follow_redirects=True,
        )
        self.assertIn(b"Unit cost must be a whole number", missing_cost_response.data)
        connection = sqlite3.connect(self.database_path)
        try:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM inventory_batches").fetchone()[0], 0)
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
