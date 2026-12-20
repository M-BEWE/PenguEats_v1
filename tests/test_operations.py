"""Customer, preference and order workflow tests using disposable databases."""

import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from app import create_app
from config import TIMEZONE
from database.db import DatabaseError
from database.init_db import initialise_database
from services.customer_service import (
    CustomerValidationError,
    create_customer,
    get_customer,
    get_customer_order_history,
    search_customers,
    update_customer,
)
from services.inventory_service import create_fish, record_delivery
from services.order_service import (
    OrderValidationError,
    cancel_order,
    complete_order,
    create_menu_dish,
    create_order,
    get_order_details,
    list_orders,
    mark_order_paid,
)
from services.preference_service import get_customer_preferences


def today_text() -> str:
    return datetime.now(ZoneInfo(TIMEZONE)).date().isoformat()


def expiry_text(days: int = 30) -> str:
    return (datetime.now(ZoneInfo(TIMEZONE)).date() + timedelta(days=days)).isoformat()


class OperationsDatabaseCase(unittest.TestCase):
    def setUp(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.database_path = Path(temporary_directory.name) / "operations.db"
        initialise_database(self.database_path)
        self.fish_id = create_fish("Bream", "White fish", "kg", self.database_path)
        record_delivery(
            self.fish_id,
            100,
            25,
            today_text(),
            expiry_text(),
            supplier_name="Local Fisher",
            database_path=self.database_path,
        )
        self.customer_id = create_customer("Nala the Seal", "Harbour 4", self.database_path)
        self.dish_id = create_menu_dish(
            "Grilled Bream",
            "Freshly grilled bream",
            5000,
            [(self.fish_id, 2)],
            self.database_path,
        )


class CustomerManagementTests(OperationsDatabaseCase):
    def test_customer_create_update_search_and_history(self) -> None:
        customer = get_customer(self.customer_id, self.database_path)
        self.assertEqual(customer["name"], "Nala the Seal")
        self.assertEqual(customer["contact"], "Harbour 4")

        update_customer(self.customer_id, "Nala the Seal", "North Harbour", self.database_path)
        self.assertEqual(get_customer(self.customer_id, self.database_path)["contact"], "North Harbour")
        self.assertEqual(search_customers("nala", self.database_path)[0]["id"], self.customer_id)
        self.assertEqual(get_customer_order_history(self.customer_id, self.database_path), [])

    def test_customer_name_is_required_and_length_is_checked(self) -> None:
        with self.assertRaises(CustomerValidationError):
            create_customer("   ", "", self.database_path)
        with self.assertRaises(CustomerValidationError):
            create_customer("x" * 101, "", self.database_path)

    def test_exact_duplicate_customer_name_and_details_are_rejected(self) -> None:
        with self.assertRaises(CustomerValidationError):
            create_customer("  nala the seal ", "harbour 4", self.database_path)


class OrderWorkflowTests(OperationsDatabaseCase):
    def test_order_totals_and_pending_state(self) -> None:
        order_id = create_order(
            self.customer_id,
            [(self.dish_id, 2), (self.dish_id, 1)],
            self.database_path,
        )
        order = get_order_details(order_id, self.database_path)

        self.assertEqual(order["status"], "draft")
        self.assertEqual(order["is_paid"], 0)
        self.assertEqual(order["subtotal_minor"], 15000)
        self.assertEqual(order["total_minor"], 15000)
        self.assertEqual(len(order["items"]), 1)
        self.assertEqual(order["items"][0]["quantity"], 3)

    def test_insufficient_usable_stock_rejects_order_without_saving(self) -> None:
        expensive_dish = create_menu_dish(
            "Bream Feast", "Needs too much fish", 8000, [(self.fish_id, 101)], self.database_path
        )
        with self.assertRaises(OrderValidationError):
            create_order(self.customer_id, [(expensive_dish, 1)], self.database_path)
        self.assertEqual(list_orders(database_path=self.database_path), [])

    def test_completion_consumes_earliest_expiring_stock(self) -> None:
        early_batch = record_delivery(
            self.fish_id, 3, 10, today_text(), expiry_text(3), database_path=self.database_path
        )
        late_batch = record_delivery(
            self.fish_id, 5, 20, today_text(), expiry_text(10), database_path=self.database_path
        )
        order_id = create_order(self.customer_id, [(self.dish_id, 2)], self.database_path)

        cogs = complete_order(order_id, self.database_path)

        connection = sqlite3.connect(self.database_path)
        try:
            early_remaining = connection.execute(
                "SELECT quantity_remaining FROM inventory_batches WHERE id = ?", (early_batch,)
            ).fetchone()[0]
            late_remaining = connection.execute(
                "SELECT quantity_remaining FROM inventory_batches WHERE id = ?", (late_batch,)
            ).fetchone()[0]
            allocations = connection.execute(
                "SELECT batch_id, quantity_consumed, cost_minor FROM order_item_consumption "
                "JOIN order_items ON order_items.id = order_item_consumption.order_item_id "
                "WHERE order_items.order_id = ? ORDER BY batch_id",
                (order_id,),
            ).fetchall()
            movements = connection.execute(
                "SELECT quantity_change FROM stock_movements WHERE reference_type = 'order' AND reference_id = ?",
                (order_id,),
            ).fetchall()
        finally:
            connection.close()

        self.assertEqual(cogs, 30 + 20)
        self.assertEqual(early_remaining, 0)
        self.assertEqual(late_remaining, 4)
        self.assertEqual(allocations, [(early_batch, 3, 30), (late_batch, 1, 20)])
        self.assertEqual(sorted(row[0] for row in movements), [-3, -1])
        self.assertEqual(get_order_details(order_id, self.database_path)["status"], "completed")

    def test_repeated_completion_does_not_deduct_stock_twice(self) -> None:
        order_id = create_order(self.customer_id, [(self.dish_id, 2)], self.database_path)
        complete_order(order_id, self.database_path)
        before = get_order_details(order_id, self.database_path)["total_cogs_minor"]

        with self.assertRaises(OrderValidationError):
            complete_order(order_id, self.database_path)

        after = get_order_details(order_id, self.database_path)["total_cogs_minor"]
        self.assertEqual(after, before)
        connection = sqlite3.connect(self.database_path)
        try:
            self.assertEqual(
                connection.execute(
                    "SELECT COUNT(*) FROM stock_movements WHERE reference_type = 'order' AND reference_id = ?",
                    (order_id,),
                ).fetchone()[0],
                1,
            )
        finally:
            connection.close()

    def test_failed_completion_rolls_back_order_stock_and_movements(self) -> None:
        order_id = create_order(self.customer_id, [(self.dish_id, 2)], self.database_path)
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute(
                "CREATE TRIGGER reject_order_consumption BEFORE INSERT ON stock_movements "
                "WHEN NEW.movement_type = 'consumption' BEGIN SELECT RAISE(ABORT, 'forced failure'); END"
            )
            connection.commit()
            original_quantity = connection.execute(
                "SELECT quantity_remaining FROM inventory_batches WHERE fish_id = ?", (self.fish_id,)
            ).fetchone()[0]
        finally:
            connection.close()

        with self.assertRaises(DatabaseError):
            complete_order(order_id, self.database_path)

        order = get_order_details(order_id, self.database_path)
        connection = sqlite3.connect(self.database_path)
        try:
            current_quantity = connection.execute(
                "SELECT quantity_remaining FROM inventory_batches WHERE fish_id = ?", (self.fish_id,)
            ).fetchone()[0]
            consumption_count = connection.execute(
                "SELECT COUNT(*) FROM order_item_consumption WHERE order_item_id IN "
                "(SELECT id FROM order_items WHERE order_id = ?)",
                (order_id,),
            ).fetchone()[0]
        finally:
            connection.close()

        self.assertEqual(order["status"], "draft")
        self.assertEqual(current_quantity, original_quantity)
        self.assertEqual(consumption_count, 0)

    def test_paid_state_requires_completed_order(self) -> None:
        order_id = create_order(self.customer_id, [(self.dish_id, 1)], self.database_path)
        with self.assertRaises(OrderValidationError):
            mark_order_paid(order_id, self.database_path)

        complete_order(order_id, self.database_path)
        mark_order_paid(order_id, self.database_path)
        order = get_order_details(order_id, self.database_path)
        self.assertEqual(order["is_paid"], 1)
        self.assertIsNotNone(order["paid_at"])
        self.assertEqual(list_orders(payment="paid", database_path=self.database_path)[0]["id"], order_id)

    def test_cancel_pending_order_does_not_deduct_stock(self) -> None:
        order_id = create_order(self.customer_id, [(self.dish_id, 1)], self.database_path)
        cancel_order(order_id, self.database_path)
        order = get_order_details(order_id, self.database_path)
        self.assertEqual(order["status"], "cancelled")
        self.assertEqual(order["total_cogs_minor"], 0)


class PreferenceTests(OperationsDatabaseCase):
    def test_preferences_use_completed_purchase_history_only(self) -> None:
        another_dish = create_menu_dish(
            "Bream Soup", "A warm fish soup", 4200, [(self.fish_id, 1)], self.database_path
        )
        draft_id = create_order(self.customer_id, [(another_dish, 10)], self.database_path)
        self.assertIsNone(get_customer_preferences(self.customer_id, self.database_path)["recommendation"])

        completed_id = create_order(self.customer_id, [(self.dish_id, 2)], self.database_path)
        complete_order(completed_id, self.database_path)
        preferences = get_customer_preferences(self.customer_id, self.database_path)

        self.assertEqual(preferences["favourite_dishes"][0]["name"], "Grilled Bream")
        self.assertEqual(preferences["favourite_fish"][0]["name"], "Bream")
        self.assertEqual(preferences["recommendation"]["dish_name"], "Grilled Bream")
        self.assertIn("completed dish", preferences["recommendation"]["reason"])
        self.assertEqual(get_order_details(draft_id, self.database_path)["status"], "draft")

    def test_combinations_and_recent_patterns_use_completed_orders(self) -> None:
        soup_id = create_menu_dish(
            "Bream Soup", "A warm fish soup", 4200, [(self.fish_id, 1)], self.database_path
        )
        order_id = create_order(
            self.customer_id,
            [(self.dish_id, 1), (soup_id, 1)],
            self.database_path,
        )
        complete_order(order_id, self.database_path)

        preferences = get_customer_preferences(self.customer_id, self.database_path)
        self.assertEqual(len(preferences["frequent_combinations"]), 1)
        self.assertEqual(preferences["frequent_combinations"][0]["orders_together"], 1)
        self.assertEqual(preferences["recent_orders"][0]["id"], order_id)
        self.assertIn("Grilled Bream", preferences["recent_orders"][0]["dishes"])
        self.assertIn("Bream Soup", preferences["recent_orders"][0]["dishes"])

        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute(
                "UPDATE inventory_batches SET expires_at = ? WHERE fish_id = ?",
                ((datetime.now(ZoneInfo(TIMEZONE)).date() - timedelta(days=1)).isoformat(), self.fish_id),
            )
            connection.commit()
        finally:
            connection.close()

        unavailable_preferences = get_customer_preferences(self.customer_id, self.database_path)
        self.assertIsNone(unavailable_preferences["recommendation"])


class OperationsRouteTests(OperationsDatabaseCase):
    def setUp(self) -> None:
        super().setUp()
        self.app = create_app({"TESTING": True, "DATABASE_PATH": str(self.database_path)})
        self.client = self.app.test_client()

    def test_customer_create_and_order_workflow_routes(self) -> None:
        customer_response = self.client.post(
            "/customers",
            data={"name": "Pip the Penguin", "contact": "Pier 2"},
            follow_redirects=True,
        )
        self.assertEqual(customer_response.status_code, 200)
        self.assertIn(b"Pip the Penguin", customer_response.data)

        customer_id = search_customers("Pip", self.database_path)[0]["id"]
        order_response = self.client.post(
            "/orders",
            data={"customer_id": str(customer_id), "recipe_id": [str(self.dish_id)], "quantity": ["2"]},
            follow_redirects=True,
        )
        self.assertEqual(order_response.status_code, 200)
        self.assertIn(b"Pip the Penguin", order_response.data)
        self.assertIn(b"ZMW 100.00", order_response.data)

    def test_menu_and_customer_preferences_pages_render(self) -> None:
        menu_response = self.client.get("/orders/dishes")
        preferences_response = self.client.get("/preferences?customer_id=" + str(self.customer_id))
        self.assertEqual(menu_response.status_code, 200)
        self.assertIn(b"Grilled Bream", menu_response.data)
        self.assertEqual(preferences_response.status_code, 200)
        self.assertIn(b"No completed orders yet", preferences_response.data)

    def test_customer_edit_and_profile_routes(self) -> None:
        profile = self.client.get(f"/customers/{self.customer_id}")
        self.assertEqual(profile.status_code, 200)
        self.assertIn(b"Order history", profile.data)

        updated = self.client.post(
            f"/customers/{self.customer_id}/edit",
            data={"name": "Nala the Seal", "contact": "South Harbour"},
            follow_redirects=True,
        )
        self.assertEqual(updated.status_code, 200)
        self.assertIn(b"South Harbour", updated.data)

    def test_menu_creation_and_order_payment_routes(self) -> None:
        menu_response = self.client.post(
            "/orders/dishes",
            data={
                "name": "Bream Stew",
                "description": "Slow cooked",
                "selling_price_minor": "3200",
                "fish_id": [str(self.fish_id)],
                "ingredient_quantity": ["2"],
            },
            follow_redirects=True,
        )
        self.assertEqual(menu_response.status_code, 200)
        self.assertIn(b"Bream Stew", menu_response.data)

        order_id = create_order(self.customer_id, [(self.dish_id, 1)], self.database_path)
        completed = self.client.post(f"/orders/{order_id}/complete", follow_redirects=True)
        self.assertEqual(completed.status_code, 200)
        paid = self.client.post(f"/orders/{order_id}/paid", follow_redirects=True)
        self.assertEqual(paid.status_code, 200)
        self.assertIn(b"Paid", paid.data)

    def test_cancel_order_route(self) -> None:
        order_id = create_order(self.customer_id, [(self.dish_id, 1)], self.database_path)
        response = self.client.post(f"/orders/{order_id}/cancel", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Cancelled", response.data)

    def test_order_detail_and_completion_actions_render(self) -> None:
        order_id = create_order(self.customer_id, [(self.dish_id, 1)], self.database_path)
        response = self.client.get(f"/orders/{order_id}")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Complete and deduct stock", response.data)
        completed = self.client.post(f"/orders/{order_id}/complete", follow_redirects=True)
        self.assertEqual(completed.status_code, 200)
        self.assertIn(b"Completed", completed.data)
