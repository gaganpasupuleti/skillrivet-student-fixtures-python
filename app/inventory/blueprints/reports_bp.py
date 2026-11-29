from flask import Blueprint, Response, current_app, render_template, request

from inventory.auth import login_required
from inventory.db import db_conn
from inventory import services

bp = Blueprint("reports", __name__)


@bp.route("/reports")
@login_required
def reports_index():
    days = int(request.args.get("days", 30))
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        rows = services.movement_report(conn, days)
        metrics = services.dashboard_metrics(conn)
    return render_template(
        "reports/index.html",
        title="Reports",
        movements=rows,
        days=days,
        metrics=metrics,
    )


@bp.route("/export/products.csv")
@login_required
def export_products():
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        payload = services.products_csv(conn)
    return Response(
        payload,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=stockflow-products.csv"},
    )