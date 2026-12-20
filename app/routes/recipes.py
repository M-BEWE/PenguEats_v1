from flask import Blueprint, render_template


recipes_bp = Blueprint("recipes", __name__, url_prefix="/recipes")


@recipes_bp.route("", methods=["GET"])
def recipes():
    return render_template("pages/placeholder.html", active_page="Recipes", page_title="Recipes")
