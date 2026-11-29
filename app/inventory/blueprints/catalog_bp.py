from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from inventory.auth import admin_required, login_required
from inventory.db import db_conn
from inventory import services

bp = Blueprint("catalog", __name__)


@bp.route("/products")
@login_required
def products():
    search = request.args.get("q", "")
    category_id = request.args.get("category_id")
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        items = services.list_products(conn, search, category_id)
        categories = services.list_categories(conn)
        suppliers = services.list_suppliers(conn)
    return render_template(
        "catalog/products.html",
        title="Products",
        products=items,
        categories=categories,
        suppliers=suppliers,
        search=search,
        category_id=category_id,
    )


@bp.route("/products/new", methods=["POST"])
@admin_required
def products_create():
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        ok, msg = services.create_product(
            conn,
            request.form.get("prod_name"),
            request.form.get("prod_quantity"),
            request.form.get("sku"),
            request.form.get("category_id"),
            request.form.get("supplier_id"),
            request.form.get("unit_price", 0),
            request.form.get("reorder_level", 10),
            request.form.get("description", ""),
        )
    if not ok:
        flash(msg, "danger")
    else:
        flash("Product added.", "success")
    return redirect(url_for("catalog.products", **request.args))


@bp.route("/categories", methods=["GET", "POST"])
@login_required
def categories():
    if request.method == "POST":
        with db_conn(current_app.config["DATABASE_PATH"]) as conn:
            ok, msg = services.create_category(
                conn, request.form.get("name"), request.form.get("description", "")
            )
        flash(msg or "Category created.", "success" if ok else "danger")
        return redirect(url_for("catalog.categories"))
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        rows = services.list_categories(conn)
    return render_template("catalog/categories.html", title="Categories", categories=rows)


@bp.route("/suppliers", methods=["GET", "POST"])
@login_required
def suppliers():
    if request.method == "POST":
        with db_conn(current_app.config["DATABASE_PATH"]) as conn:
            ok, msg = services.create_supplier(
                conn,
                request.form.get("name"),
                request.form.get("contact_email", ""),
                request.form.get("phone", ""),
                request.form.get("address", ""),
            )
        flash(msg or "Supplier added.", "success" if ok else "danger")
        return redirect(url_for("catalog.suppliers"))
    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        rows = services.list_suppliers(conn)
    return render_template("catalog/suppliers.html", title="Suppliers", suppliers=rows)