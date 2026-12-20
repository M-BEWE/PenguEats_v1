from flask import Blueprint, current_app, render_template, request

from services.customer_service import list_customers
from services.preference_service import get_customer_preferences


preferences_bp = Blueprint("preferences", __name__, url_prefix="/preferences")


@preferences_bp.route("", methods=["GET"])
def preferences():
    database_path = current_app.config["DATABASE_PATH"]
    customers = list_customers(database_path)
    customer_id_value = request.args.get("customer_id", "")
    try:
        customer_id = int(customer_id_value) if customer_id_value else None
    except ValueError:
        customer_id = None

    selected_preferences = (
        get_customer_preferences(customer_id, database_path) if customer_id else None
    )
    return render_template(
        "pages/preferences.html",
        active_page="Preferences",
        customers=customers,
        selected_customer_id=customer_id,
        preferences=selected_preferences,
    )
