"""StockFlow business rule tests."""
import sys
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parent.parent / "app"
sys.path.insert(0, str(APP_DIR))

from inventory.app import create_app
from inventory.config import TestConfig
from inventory.db import db_conn
from inventory import services


@pytest.fixture
def app_ctx(tmp_path):
    db_path = tmp_path / "rules.db"
    app = create_app(type("TC", (TestConfig,), {"DATABASE_PATH": db_path}))
    with app.app_context():
        app.init_db()
        yield app, db_path


def test_negative_stock_out_blocked(app_ctx):
    app, db_path = app_ctx
    with db_conn(db_path) as conn:
        services.create_product(conn, "Widget", 5, "W-1")
        pid = conn.execute("SELECT prod_id FROM products WHERE prod_name = 'Widget'").fetchone()[0]
        ok, msg = services.stock_adjust(conn, pid, "out", 10, "", None)
        assert not ok
        assert "below zero" in msg.lower()


def test_stock_in_increases_quantity(app_ctx):
    app, db_path = app_ctx
    with db_conn(db_path) as conn:
        services.create_product(conn, "Gadget", 3, "G-1")
        pid = conn.execute("SELECT prod_id FROM products WHERE prod_name = 'Gadget'").fetchone()[0]
        ok, _ = services.stock_adjust(conn, pid, "in", 7, "restock", None)
        assert ok
        qty = conn.execute("SELECT prod_quantity FROM products WHERE prod_id = ?", (pid,)).fetchone()[0]
        assert qty == 10


def test_movement_insufficient_unallocated(app_ctx):
    app, db_path = app_ctx
    with db_conn(db_path) as conn:
        services.create_product(conn, "Bolt", 10, "B-1")
        services.create_location(conn, "WH-A")
        ok, msg = services.apply_movement(conn, "Bolt", "", "WH-A", 20)
        assert not ok
        assert "insufficient" in msg.lower()


def test_duplicate_product_name_rejected(app_ctx):
    app, db_path = app_ctx
    with db_conn(db_path) as conn:
        services.create_product(conn, "Duplicate", 1)
        ok, msg = services.create_product(conn, "Duplicate", 2)
        assert not ok