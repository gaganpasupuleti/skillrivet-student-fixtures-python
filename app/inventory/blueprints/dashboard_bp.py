import json

from flask import Blueprint, current_app, render_template

from inventory.auth import login_required
from inventory.db import db_conn
from inventory.services import dashboard_metrics

bp = Blueprint("dashboard", __name__)


@bp.route("/")
@login_required
def index():
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        metrics = dashboard_metrics(conn)
        warehouses = conn.execute("SELECT * FROM location").fetchall()
        products = conn.execute(
            "SELECT prod_id, prod_name, prod_quantity FROM products"
        ).fetchall()
    movement_labels = [row[0] for row in metrics["movement_trend"]]
    movement_counts = [row[1] for row in metrics["movement_trend"]]
    category_labels = [row[0] for row in metrics["category_dist"]]
    category_counts = [row[1] for row in metrics["category_dist"]]
    return render_template(
        "dashboard/index.html",
        title="Dashboard",
        metrics=metrics,
        warehouses=warehouses,
        products=products,
        movement_chart=json.dumps({"labels": movement_labels, "values": movement_counts}),
        category_chart=json.dumps({"labels": category_labels, "values": category_counts}),
    )