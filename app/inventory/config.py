import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB = BASE_DIR / "inventory.sqlite"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-in-production")
    DATABASE_PATH = Path(os.environ.get("DATABASE_NAME") or DEFAULT_DB)
    TEMPLATES_AUTO_RELOAD = os.environ.get("FLASK_DEBUG") == "1"
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = 86400
    BOOTSTRAP_ADMIN = os.environ.get("STOCKFLOW_BOOTSTRAP_ADMIN", "admin")
    BOOTSTRAP_PASSWORD = os.environ.get("STOCKFLOW_BOOTSTRAP_PASSWORD", "stockflow-dev")
    LOGIN_DISABLED = False
    LOW_STOCK_DEFAULT = 10

    @staticmethod
    def init_app(app):
        if Config.TEMPLATES_AUTO_RELOAD:
            app.config["TEMPLATES_AUTO_RELOAD"] = True


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    LOGIN_DISABLED = True