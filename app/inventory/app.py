"""StockFlow application factory and legacy module attributes for tests."""
import os
from pathlib import Path

from flask import Flask

from inventory.blueprints import ALL_BLUEPRINTS
from inventory.blueprints.legacy_bp import VIEWS
from inventory.config import Config, TestConfig
from inventory.db import db_conn, init_database
from inventory.extensions import csrf, login_manager
from inventory import services

_DATABASE_PATH = Path(os.environ.get("DATABASE_NAME") or Config.DATABASE_PATH)
DATABASE_NAME = _DATABASE_PATH


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config.from_object(config_class)
    db_path = Path(os.environ.get("DATABASE_NAME") or config_class.DATABASE_PATH)
    app.config["DATABASE_PATH"] = db_path

    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    csrf.init_app(app)

    for blueprint in ALL_BLUEPRINTS:
        app.register_blueprint(blueprint)

    @app.context_processor
    def inject_nav():
        from flask_login import current_user

        def user_can_manage() -> bool:
            if app.config.get("LOGIN_DISABLED"):
                return True
            return bool(current_user.is_authenticated and current_user.can_manage())

        return {
            "user_can_manage": user_can_manage,
            "nav_items": [
                ("Dashboard", "dashboard.index"),
                ("Products", "catalog.products"),
                ("Categories", "catalog.categories"),
                ("Suppliers", "catalog.suppliers"),
                ("Warehouses", "ops.warehouses"),
                ("Movements", "ops.movements"),
                ("Transactions", "ops.transactions"),
                ("Reports", "reports.reports_index"),
                ("Settings", "ops.settings"),
            ],
            "app_name": "StockFlow",
        }

    def init_db():
        global DATABASE_NAME
        path = Path(app.config["DATABASE_PATH"])
        DATABASE_NAME = path
        init_database(path)
        with db_conn(path) as conn:
            services.ensure_bootstrap_admin(
                conn,
                app.config.get("BOOTSTRAP_ADMIN", Config.BOOTSTRAP_ADMIN),
                app.config.get("BOOTSTRAP_PASSWORD", Config.BOOTSTRAP_PASSWORD),
            )

    app.init_db = init_db

    with app.app_context():
        app.init_db()

    return app


app = create_app(Config)

__all__ = ["app", "create_app", "VIEWS", "DATABASE_NAME", "TestConfig"]