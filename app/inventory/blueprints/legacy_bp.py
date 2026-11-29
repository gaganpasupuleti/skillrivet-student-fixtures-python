"""Legacy URLs from upstream app — preserved for tests and bookmarks."""
from flask import Blueprint, current_app, redirect, render_template, request, url_for

from inventory.auth import login_required
from inventory.db import db_conn
from inventory import services

bp = Blueprint("legacy", __name__)

VIEWS = {
    "Summary": "/",
    "Stock": "/product",
    "Warehouses": "/location",
    "Logistics": "/movement",
}


@bp.route("/product", methods=["GET", "POST"], endpoint="product")
@login_required
def product():
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        if request.method == "POST":
            ok, _ = services.create_product(
                conn, request.form.get("prod_name"), request.form.get("prod_quantity")
            )
            if ok:
                return redirect(VIEWS["Stock"])
        products = conn.execute("SELECT * FROM products").fetchall()
    return render_template("legacy/product.jinja", link=VIEWS, products=products, title="Stock")


@bp.route("/location", methods=["GET", "POST"], endpoint="location")
@login_required
def location():
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        if request.method == "POST":
            ok, _ = services.create_location(conn, request.form.get("warehouse_name"))
            if ok:
                return redirect(VIEWS["Warehouses"])
        warehouse_data = conn.execute("SELECT * FROM location").fetchall()
    return render_template(
        "legacy/location.jinja", link=VIEWS, warehouses=warehouse_data, title="Warehouses"
    )


@bp.route("/movement", methods=["GET", "POST"], endpoint="movement")
@login_required
def movement():
    if request.method == "POST":
        with db_conn(current_app.config["DATABASE_PATH"]) as conn:
            services.apply_movement(
                conn,
                request.form.get("prod_name"),
                request.form.get("from_loc", ""),
                request.form.get("to_loc", ""),
                request.form.get("quantity"),
            )
        return redirect(VIEWS["Logistics"])
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        logistics_data = conn.execute("SELECT * FROM logistics").fetchall()
        products = [
            tuple(r)
            for r in conn.execute(
                "SELECT prod_id, prod_name, unallocated_quantity FROM products"
            ).fetchall()
        ]
        locations = [tuple(r) for r in conn.execute("SELECT loc_id, loc_name FROM location").fetchall()]
        warehouse_summary = services.get_warehouse_data(conn, products, locations)
        item_location_qty_map = services.warehouse_map_json(warehouse_summary)
    return render_template(
        "legacy/movement.jinja",
        title="Logistics",
        link=VIEWS,
        products=products,
        locations=locations,
        allocated=item_location_qty_map,
        logistics=logistics_data,
        summary=warehouse_summary,
    )


@bp.route("/delete", endpoint="delete")
@login_required
def delete():
    delete_record_type = request.args.get("type")
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        match delete_record_type:
            case "product":
                product_id = request.args.get("prod_id")
                if product_id:
                    services.delete_product(conn, int(product_id))
                return redirect(VIEWS["Stock"])
            case "location":
                location_id = request.args.get("loc_id")
                if location_id:
                    services.delete_location(conn, int(location_id))
                return redirect(VIEWS["Warehouses"])
    return redirect(VIEWS["Summary"])


@bp.route("/edit", methods=["POST"], endpoint="edit")
@login_required
def edit():
    edit_record_type = request.args.get("type")
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        match edit_record_type:
            case "location":
                loc_id, loc_name = request.form.get("loc_id"), request.form.get("loc_name")
                if loc_name:
                    conn.execute(
                        "UPDATE location SET loc_name = ? WHERE loc_id = ?", (loc_name, loc_id)
                    )
                return redirect(VIEWS["Warehouses"])
            case "product":
                services.update_product(
                    conn,
                    int(request.form.get("prod_id")),
                    request.form.get("prod_name"),
                    request.form.get("prod_quantity"),
                )
                return redirect(VIEWS["Stock"])
    return redirect(VIEWS["Summary"])