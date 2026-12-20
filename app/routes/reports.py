from flask import Blueprint, render_template


reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


@reports_bp.route("", methods=["GET"])
def reports():
    return render_template("pages/placeholder.html", active_page="Reports", page_title="Reports")
