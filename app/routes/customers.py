from pathlib import Path

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from database.db import DatabaseError
from services.customer_service import (
    CustomerValidationError,
    create_customer,
    get_customer,
    get_customer_order_history,
    search_customers,
    update_customer,
)


customers_bp = Blueprint("customers", __name__, url_prefix="/customers")


@customers_bp.route("", methods=["GET"])
def customers():
    search_text = request.args.get("q", "").strip()
    return render_template(
        "pages/customers.html",
        active_page="Customers",
        customers=search_customers(search_text, current_app.config["DATABASE_PATH"]),
        search_text=search_text,
        error=request.args.get("error"),
    )


@customers_bp.route("", methods=["POST"])
def add_customer():
    try:
        create_customer(
            request.form.get("name", ""),
            request.form.get("contact", ""),
            current_app.config["DATABASE_PATH"],
        )
    except CustomerValidationError as exc:
        return _render_customer_page(str(exc))
    except DatabaseError as exc:
        return _render_customer_page(f"Could not save customer: {exc}")
    return redirect(url_for("customers.customers"))


def _render_customer_page(error: str):
    search_text = request.values.get("q", "").strip()
    return render_template(
        "pages/customers.html",
        active_page="Customers",
        customers=search_customers(search_text, current_app.config["DATABASE_PATH"]),
        search_text=search_text,
        error=error,
    )


@customers_bp.route("/<int:customer_id>", methods=["GET"])
def customer_detail(customer_id: int):
    database_path = Path(current_app.config["DATABASE_PATH"])
    customer = get_customer(customer_id, database_path)
    if customer is None:
        return render_template("404.html", active_page="Customers"), 404
    return render_template(
        "pages/customer_detail.html",
        active_page="Customers",
        customer=customer,
        orders=get_customer_order_history(customer_id, database_path),
    )


@customers_bp.route("/<int:customer_id>/edit", methods=["GET", "POST"])
def edit_customer(customer_id: int):
    database_path = Path(current_app.config["DATABASE_PATH"])
    customer = get_customer(customer_id, database_path)
    if customer is None:
        return render_template("404.html", active_page="Customers"), 404

    error = None
    if request.method == "POST":
        try:
            update_customer(
                customer_id,
                request.form.get("name", ""),
                request.form.get("contact", ""),
                database_path,
            )
            return redirect(url_for("customers.customer_detail", customer_id=customer_id))
        except CustomerValidationError as exc:
            error = str(exc)
        except DatabaseError as exc:
            error = f"Could not update customer: {exc}"

    return render_template(
        "pages/customer_edit.html",
        active_page="Customers",
        customer=customer,
        error=error,
    )
