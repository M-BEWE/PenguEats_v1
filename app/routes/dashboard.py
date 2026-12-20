from flask import Blueprint, current_app, render_template

from services.dashboard_service import get_dashboard_summary


dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/")


@dashboard_bp.route("", methods=["GET"])
@dashboard_bp.route("dashboard", methods=["GET"])
def dashboard():
    summary = get_dashboard_summary(current_app.config["DATABASE_PATH"])
    return render_template("pages/dashboard.html", active_page="Dashboard", summary=summary)
