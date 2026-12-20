"""PenguEats Flask application factory."""

from flask import Flask, render_template
from datetime import datetime
from zoneinfo import ZoneInfo

from config import FlaskConfig, TIMEZONE


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the local PenguEats web application."""
    app = Flask(__name__)
    app.config.from_object(FlaskConfig)

    def format_zmw(amount_minor: int) -> str:
        whole_units, ngwee = divmod(int(amount_minor), 100)
        return f"ZMW {whole_units:,}.{ngwee:02d}"

    def format_local_datetime(value: str | None) -> str:
        if not value:
            return "-"
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=ZoneInfo(TIMEZONE))
        else:
            parsed = parsed.astimezone(ZoneInfo(TIMEZONE))
        return parsed.strftime("%d %b %Y, %H:%M")

    app.jinja_env.filters["zmw"] = format_zmw
    app.jinja_env.filters["localdatetime"] = format_local_datetime

    if test_config:
        app.config.update(test_config)

    from app.routes.dashboard import dashboard_bp
    from app.routes.inventory import inventory_bp
    from app.routes.customers import customers_bp
    from app.routes.orders import orders_bp
    from app.routes.finance import finance_bp
    from app.routes.recipes import recipes_bp
    from app.routes.preferences import preferences_bp
    from app.routes.reports import reports_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(finance_bp)
    app.register_blueprint(recipes_bp)
    app.register_blueprint(preferences_bp)
    app.register_blueprint(reports_bp)

    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("404.html"), 404

    return app
