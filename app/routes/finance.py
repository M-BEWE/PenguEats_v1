from flask import Blueprint, current_app, render_template, request

from services.finance_service import get_finance_summary


finance_bp = Blueprint("finance", __name__, url_prefix="/finance")


@finance_bp.route("", methods=["GET"])
def finance():
    period = request.args.get("period", "month")
    summary = get_finance_summary(period, current_app.config["DATABASE_PATH"])
    return render_template("pages/finance.html", active_page="Finance", summary=summary)
