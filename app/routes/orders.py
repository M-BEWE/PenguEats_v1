from pathlib import Path

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from database.db import DatabaseError
from services.customer_service import list_customers
from services.inventory_service import InventoryValidationError, search_fish
from services.order_service import (
    OrderValidationError,
    cancel_order,
    complete_order,
    create_menu_dish,
    create_order,
    get_order_details,
    list_menu_dishes,
    list_orders,
    mark_order_paid,
)


orders_bp = Blueprint("orders", __name__, url_prefix="/orders")


@orders_bp.route("", methods=["GET"])
def orders():
    database_path = current_app.config["DATABASE_PATH"]
    status = request.args.get("status", "all")
    payment = request.args.get("payment", "all")
    search_text = request.args.get("q", "").strip()
    error = request.args.get("error")
    try:
        order_rows = list_orders(search_text, status, payment, database_path)
    except OrderValidationError as exc:
        status, payment = "all", "all"
        order_rows = list_orders(search_text, database_path=database_path)
        error = str(exc)
    return render_template(
        "pages/orders.html",
        active_page="Orders",
        customers=list_customers(database_path),
        dishes=list_menu_dishes(database_path),
        orders=order_rows,
        status=status,
        payment=payment,
        search_text=search_text,
        error=error,
    )


def _render_orders_error(message: str):
    return render_template(
        "pages/orders.html",
        active_page="Orders",
        customers=list_customers(current_app.config["DATABASE_PATH"]),
        dishes=list_menu_dishes(current_app.config["DATABASE_PATH"]),
        orders=list_orders(database_path=current_app.config["DATABASE_PATH"]),
        status="all",
        payment="all",
        search_text="",
        error=message,
    )


@orders_bp.route("", methods=["POST"])
def add_order():
    try:
        customer_id = int(request.form.get("customer_id", ""))
        recipe_ids = request.form.getlist("recipe_id")
        quantities = request.form.getlist("quantity")
        if len(recipe_ids) != len(quantities):
            raise OrderValidationError("Order item data is incomplete.")
        items = []
        for recipe_id, quantity in zip(recipe_ids, quantities):
            if not recipe_id and not quantity:
                continue
            items.append((int(recipe_id), int(quantity)))
        create_order(customer_id, items, current_app.config["DATABASE_PATH"])
    except (ValueError, OrderValidationError, InventoryValidationError) as exc:
        message = str(exc) if not isinstance(exc, ValueError) else "Select a customer, dishes and whole-number quantities."
        return _render_orders_error(message)
    except DatabaseError as exc:
        return _render_orders_error(f"Could not create order: {exc}")
    return redirect(url_for("orders.orders"))


@orders_bp.route("/dishes", methods=["GET", "POST"])
def dishes():
    database_path = Path(current_app.config["DATABASE_PATH"])
    error = None
    if request.method == "POST":
        try:
            fish_ids = request.form.getlist("fish_id")
            quantities = request.form.getlist("ingredient_quantity")
            if len(fish_ids) != len(quantities):
                raise OrderValidationError("Dish ingredient data is incomplete.")
            ingredients = []
            for fish_id, quantity in zip(fish_ids, quantities):
                if not fish_id and not quantity:
                    continue
                ingredients.append((int(fish_id), int(quantity)))
            create_menu_dish(
                request.form.get("name", ""),
                request.form.get("description", ""),
                int(request.form.get("selling_price_minor", "")),
                ingredients,
                database_path,
            )
            return redirect(url_for("orders.dishes"))
        except (ValueError, OrderValidationError) as exc:
            error = str(exc) if not isinstance(exc, ValueError) else "Enter a valid whole-number ngwee price and ingredient quantities."
        except DatabaseError as exc:
            error = f"Could not save dish: {exc}"

    return render_template(
        "pages/menu_dishes.html",
        active_page="Orders",
        fish_types=[fish for fish in search_fish(database_path=database_path) if fish["active"]],
        dishes=list_menu_dishes(database_path),
        error=error,
    )


@orders_bp.route("/<int:order_id>", methods=["GET"])
def order_detail(order_id: int):
    order = get_order_details(order_id, current_app.config["DATABASE_PATH"])
    if order is None:
        return render_template("404.html", active_page="Orders"), 404
    return render_template("pages/order_detail.html", active_page="Orders", order=order)


@orders_bp.route("/<int:order_id>/complete", methods=["POST"])
def complete_order_route(order_id: int):
    try:
        complete_order(order_id, current_app.config["DATABASE_PATH"])
    except (OrderValidationError, InventoryValidationError) as exc:
        return redirect(url_for("orders.order_detail", order_id=order_id, error=str(exc)))
    except DatabaseError as exc:
        return redirect(url_for("orders.order_detail", order_id=order_id, error=f"Could not complete order: {exc}"))
    return redirect(url_for("orders.order_detail", order_id=order_id))


@orders_bp.route("/<int:order_id>/cancel", methods=["POST"])
def cancel_order_route(order_id: int):
    try:
        cancel_order(order_id, current_app.config["DATABASE_PATH"])
    except (OrderValidationError, DatabaseError) as exc:
        return redirect(url_for("orders.order_detail", order_id=order_id, error=str(exc)))
    return redirect(url_for("orders.order_detail", order_id=order_id))


@orders_bp.route("/<int:order_id>/paid", methods=["POST"])
def mark_order_paid_route(order_id: int):
    try:
        mark_order_paid(order_id, current_app.config["DATABASE_PATH"])
    except (OrderValidationError, DatabaseError) as exc:
        return redirect(url_for("orders.order_detail", order_id=order_id, error=str(exc)))
    return redirect(url_for("orders.order_detail", order_id=order_id))
