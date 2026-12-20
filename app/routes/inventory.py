from pathlib import Path

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from database.db import DatabaseError
from services.inventory_service import (
    InventoryValidationError,
    create_fish,
    deactivate_fish,
    get_fish,
    get_inventory_summary,
    list_inventory_batches,
    search_fish,
    record_delivery,
    update_fish,
)


inventory_bp = Blueprint("inventory", __name__, url_prefix="/inventory")


def get_database_path() -> Path:
    return Path(current_app.config["DATABASE_PATH"])


def _integer_form_value(
    field: str,
    label: str,
    allow_zero: bool = False,
    optional_zero: bool = False,
) -> int:
    raw_value = request.form.get(field, "").strip()
    if not raw_value and optional_zero:
        return 0
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise InventoryValidationError(f"{label} must be a whole number.") from exc
    minimum = 0 if allow_zero else 1
    if value < minimum:
        message = "cannot be negative" if allow_zero else "must be greater than zero"
        raise InventoryValidationError(f"{label} {message}.")
    return value


def _render_inventory(error: str | None = None):
    database_path = get_database_path()
    search_text = request.values.get("q", "").strip()
    status = request.values.get("status", "all")
    if status not in {"all", "fresh", "near_expiry", "expired", "no_expiry", "depleted"}:
        status = "all"
        error = error or "Choose a valid stock status filter."
    fish_id_value = request.values.get("fish_id", "").strip()
    try:
        fish_id = int(fish_id_value) if fish_id_value else None
    except ValueError:
        fish_id = None
        error = error or "Choose a valid fish filter."

    fish_rows = search_fish(search_text, database_path)
    batches = list_inventory_batches(search_text, status, database_path, fish_id=fish_id)
    alert_batches = list_inventory_batches(database_path=database_path)
    return render_template(
        "pages/inventory.html",
        active_page="Inventory",
        fish_rows=fish_rows,
        batches=batches,
        alert_batches=alert_batches,
        search_text=search_text,
        selected_status=status,
        selected_fish_id=fish_id,
        summary=get_inventory_summary(database_path),
        error=error or request.args.get("error"),
    )


@inventory_bp.route("", methods=["GET"])
def inventory():
    return _render_inventory()


@inventory_bp.route("/fish", methods=["POST"])
def add_fish():
    database_path = get_database_path()
    try:
        create_fish(
            request.form.get("name", ""),
            request.form.get("description", ""),
            request.form.get("default_unit", ""),
            database_path,
            low_stock_threshold=_integer_form_value(
                "low_stock_threshold", "Low-stock threshold", allow_zero=True, optional_zero=True
            ),
        )
    except InventoryValidationError as exc:
        return _render_inventory(str(exc))
    except DatabaseError as exc:
        return redirect(url_for("inventory.inventory", error=f"Could not save fish: {exc}"))
    return redirect(url_for("inventory.inventory"))


@inventory_bp.route("/fish/<int:fish_id>/edit", methods=["GET", "POST"])
def edit_fish(fish_id: int):
    database_path = get_database_path()
    fish_record = get_fish(fish_id, database_path)
    if not fish_record:
        return render_template("404.html", active_page="Inventory"), 404

    if request.method == "POST":
        try:
            update_fish(
                fish_id,
                request.form.get("name", ""),
                request.form.get("description", ""),
                request.form.get("default_unit", ""),
                database_path,
                low_stock_threshold=_integer_form_value(
                    "low_stock_threshold", "Low-stock threshold", allow_zero=True, optional_zero=True
                ),
            )
        except InventoryValidationError as exc:
            return render_template(
                "pages/inventory_edit.html",
                active_page="Inventory",
                fish_record=fish_record,
                error=str(exc),
            )
        except DatabaseError as exc:
            return render_template(
                "pages/inventory_edit.html",
                active_page="Inventory",
                fish_record=fish_record,
                error=f"Could not update fish: {exc}",
            )
        return redirect(url_for("inventory.inventory"))

    return render_template(
        "pages/inventory_edit.html",
        active_page="Inventory",
        fish_record=fish_record,
        error=None,
    )


@inventory_bp.route("/fish/<int:fish_id>/deactivate", methods=["POST"])
def deactivate_fish_route(fish_id: int):
    database_path = get_database_path()
    try:
        deactivate_fish(fish_id, database_path)
    except InventoryValidationError as exc:
        return redirect(url_for("inventory.inventory", error=str(exc)))
    except DatabaseError as exc:
        return redirect(url_for("inventory.inventory", error=f"Could not deactivate fish: {exc}"))
    return redirect(url_for("inventory.inventory"))


@inventory_bp.route("/deliveries", methods=["POST"])
def add_delivery():
    database_path = get_database_path()
    try:
        fish_id = _integer_form_value("fish_id", "Fish type")
        quantity = _integer_form_value("quantity", "Received quantity")
        unit_cost_minor = _integer_form_value("unit_cost_minor", "Unit cost", allow_zero=True)
        record_delivery(
            fish_id=fish_id,
            quantity=quantity,
            unit_cost_minor=unit_cost_minor,
            received_at=request.form.get("received_at", ""),
            expires_at=request.form.get("expires_at", ""),
            supplier_name=request.form.get("supplier_name", ""),
            unit=request.form.get("unit", ""),
            database_path=database_path,
        )
    except InventoryValidationError as exc:
        return _render_inventory(str(exc))
    except DatabaseError as exc:
        return _render_inventory(f"Could not record delivery: {exc}")
    return redirect(url_for("inventory.inventory"))
