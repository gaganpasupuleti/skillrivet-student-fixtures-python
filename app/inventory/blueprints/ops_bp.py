from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user

from inventory.auth import login_required
from inventory.db import db_conn
from inventory import services

bp = Blueprint("ops", __name__)


@bp.route("/warehouses", methods=["GET", "POST"])
@login_required
def warehouses():
    if request.method == "POST":
        with db_conn(current_app.config["DATABASE_PATH"]) as conn:
            ok, msg = services.create_location(conn, request.form.get("warehouse_name"))
        flash(msg or "Warehouse created.", "success" if ok else "danger")
        return redirect(url_for("ops.warehouses"))
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        rows = services.list_locations(conn)
    return render_template("ops/warehouses.html", title="Warehouses", warehouses=rows)


@bp.route("/movements", methods=["GET", "POST"])
@login_required
def movements():
    if request.method == "POST":
        with db_conn(current_app.config["DATABASE_PATH"]) as conn:
            ok, msg = services.apply_movement(
                conn,
                request.form.get("prod_name"),
                request.form.get("from_loc", ""),
                request.form.get("to_loc", ""),
                request.form.get("quantity"),
            )
        flash(msg or "Movement recorded.", "success" if ok else "danger")
        return redirect(url_for("ops.movements"))
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        logistics_data = conn.execute("SELECT * FROM logistics").fetchall()
        products = conn.execute(
            "SELECT prod_id, prod_name, unallocated_quantity FROM products"
        ).fetchall()
        locations = conn.execute("SELECT loc_id, loc_name FROM location").fetchall()
        warehouse_summary = services.get_warehouse_data(conn, products, locations)
        item_map = services.warehouse_map_json(warehouse_summary)
    return render_template(
        "ops/movements.html",
        title="Movements",
        products=products,
        locations=locations,
        allocated=item_map,
        logistics=logistics_data,
        summary=warehouse_summary,
    )


@bp.route("/transactions", methods=["GET", "POST"])
@login_required
def transactions():
    if request.method == "POST":
        user_id = int(current_user.id) if current_user.is_authenticated else None
        with db_conn(current_app.config["DATABASE_PATH"]) as conn:
            ok, msg = services.stock_adjust(
                conn,
                int(request.form.get("prod_id")),
                request.form.get("adj_type"),
                int(request.form.get("quantity")),
                request.form.get("notes", ""),
                user_id,
            )
        flash(msg or "Transaction saved.", "success" if ok else "danger")
        return redirect(url_for("ops.transactions"))
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        products = conn.execute(
            "SELECT prod_id, prod_name, prod_quantity FROM products ORDER BY prod_name"
        ).fetchall()
        history = conn.execute(
            """
            SELECT sa.adj_id, p.prod_name, sa.adj_type, sa.quantity, sa.notes, sa.created_at
            FROM stock_adjustments sa
            JOIN products p ON p.prod_id = sa.prod_id
            ORDER BY sa.created_at DESC LIMIT 50
            """
        ).fetchall()
    return render_template(
        "ops/transactions.html",
        title="Stock transactions",
        products=products,
        history=history,
    )


@bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        if not current_user.can_manage():
            flash("Administrator access required.", "danger")
            return redirect(url_for("ops.settings"))
        with db_conn(current_app.config["DATABASE_PATH"]) as conn:
            services.set_setting(conn, "low_stock_default", request.form.get("low_stock_default", "10"))
        flash("Settings updated.", "success")
        return redirect(url_for("ops.settings"))
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        low_stock = services.get_setting(conn, "low_stock_default", "10")
    return render_template("ops/settings.html", title="Settings", low_stock_default=low_stock)