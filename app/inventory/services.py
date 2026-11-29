"""StockFlow business logic and queries."""
from __future__ import annotations

import csv
import io
import json
import sqlite3
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any

from werkzeug.security import check_password_hash, generate_password_hash

EMPTY_SYMBOLS = {"", " ", None}


def get_user_by_id(conn: sqlite3.Connection, user_id: int):
    row = conn.execute(
        "SELECT user_id, username, password_hash, role, is_active FROM users WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    return row


def get_user_by_username(conn: sqlite3.Connection, username: str):
    return conn.execute(
        "SELECT user_id, username, password_hash, role, is_active FROM users WHERE username = ?",
        (username,),
    ).fetchone()


def verify_password(row, password: str) -> bool:
    return row and check_password_hash(row["password_hash"], password)


def create_user(conn: sqlite3.Connection, username: str, password: str, role: str = "admin") -> None:
    conn.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        (username, generate_password_hash(password), role),
    )


def ensure_bootstrap_admin(conn: sqlite3.Connection, username: str, password: str) -> None:
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if count == 0:
        create_user(conn, username, password, "admin")


def list_categories(conn: sqlite3.Connection):
    return conn.execute(
        "SELECT category_id, name, description FROM categories ORDER BY name"
    ).fetchall()


def create_category(conn: sqlite3.Connection, name: str, description: str = "") -> tuple[bool, str]:
    name = (name or "").strip()
    if not name:
        return False, "Category name is required."
    try:
        conn.execute(
            "INSERT INTO categories (name, description) VALUES (?, ?)",
            (name, description.strip()),
        )
        return True, ""
    except sqlite3.IntegrityError:
        return False, "A category with that name already exists."


def list_suppliers(conn: sqlite3.Connection):
    return conn.execute(
        "SELECT supplier_id, name, contact_email, phone, address FROM suppliers ORDER BY name"
    ).fetchall()


def create_supplier(conn: sqlite3.Connection, name: str, email: str, phone: str, address: str):
    name = (name or "").strip()
    if not name:
        return False, "Supplier name is required."
    try:
        conn.execute(
            "INSERT INTO suppliers (name, contact_email, phone, address) VALUES (?, ?, ?, ?)",
            (name, email.strip(), phone.strip(), address.strip()),
        )
        return True, ""
    except sqlite3.IntegrityError:
        return False, "A supplier with that name already exists."


def list_products(conn: sqlite3.Connection, search: str = "", category_id: str | None = None):
    query = """
        SELECT p.prod_id, p.prod_name, p.prod_quantity, p.unallocated_quantity,
               p.sku, p.unit_price, p.reorder_level, c.name AS category_name,
               s.name AS supplier_name, p.category_id, p.supplier_id, p.description
        FROM products p
        LEFT JOIN categories c ON p.category_id = c.category_id
        LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
        WHERE 1=1
    """
    params: list[Any] = []
    if search:
        query += " AND (p.prod_name LIKE ? OR IFNULL(p.sku,'') LIKE ?)"
        like = f"%{search.strip()}%"
        params.extend([like, like])
    if category_id:
        query += " AND p.category_id = ?"
        params.append(category_id)
    query += " ORDER BY p.prod_name"
    return conn.execute(query, params).fetchall()


def create_product(
    conn: sqlite3.Connection,
    prod_name: str,
    quantity: int,
    sku: str = "",
    category_id=None,
    supplier_id=None,
    unit_price=0.0,
    reorder_level=10,
    description: str = "",
) -> tuple[bool, str]:
    prod_name = (prod_name or "").strip()
    sku = (sku or "").strip() or None
    if prod_name in EMPTY_SYMBOLS:
        return False, "Product name is required."
    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        return False, "Quantity must be a positive integer."
    if quantity <= 0:
        return False, "Quantity must be greater than zero."
    try:
        unit_price = float(unit_price or 0)
        reorder_level = int(reorder_level or 10)
    except (TypeError, ValueError):
        return False, "Invalid price or reorder level."
    try:
        conn.execute(
            """
            INSERT INTO products
            (prod_name, prod_quantity, sku, category_id, supplier_id, unit_price, reorder_level, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                prod_name,
                quantity,
                sku,
                category_id or None,
                supplier_id or None,
                unit_price,
                reorder_level,
                description.strip(),
            ),
        )
        return True, ""
    except sqlite3.IntegrityError as exc:
        msg = str(exc)
        if "sku" in msg.lower():
            return False, "SKU must be unique."
        return False, "Product name must be unique."


def update_product(
    conn: sqlite3.Connection,
    prod_id: int,
    prod_name: str | None,
    prod_quantity: int | None,
    sku=None,
    category_id=None,
    supplier_id=None,
    unit_price=None,
    reorder_level=None,
) -> tuple[bool, str]:
    if prod_name:
        conn.execute("UPDATE products SET prod_name = ? WHERE prod_id = ?", (prod_name.strip(), prod_id))
    if prod_quantity is not None:
        try:
            new_qty = int(prod_quantity)
        except (TypeError, ValueError):
            return False, "Invalid quantity."
        if new_qty <= 0:
            return False, "Quantity must be greater than zero."
        old = conn.execute(
            "SELECT prod_quantity FROM products WHERE prod_id = ?", (prod_id,)
        ).fetchone()[0]
        conn.execute(
            """
            UPDATE products SET prod_quantity = ?,
            unallocated_quantity = unallocated_quantity + ? - ?
            WHERE prod_id = ?
            """,
            (new_qty, new_qty, old, prod_id),
        )
    if sku is not None:
        conn.execute(
            "UPDATE products SET sku = ? WHERE prod_id = ?",
            (sku.strip() or None, prod_id),
        )
    if category_id is not None:
        conn.execute(
            "UPDATE products SET category_id = ? WHERE prod_id = ?",
            (category_id or None, prod_id),
        )
    if supplier_id is not None:
        conn.execute(
            "UPDATE products SET supplier_id = ? WHERE prod_id = ?",
            (supplier_id or None, prod_id),
        )
    if unit_price is not None:
        conn.execute(
            "UPDATE products SET unit_price = ? WHERE prod_id = ?",
            (float(unit_price), prod_id),
        )
    if reorder_level is not None:
        conn.execute(
            "UPDATE products SET reorder_level = ? WHERE prod_id = ?", (int(reorder_level), prod_id)
        )
    return True, ""


def delete_product(conn: sqlite3.Connection, prod_id: int) -> None:
    conn.execute("DELETE FROM logistics WHERE prod_id = ?", (prod_id,))
    conn.execute("DELETE FROM stock_adjustments WHERE prod_id = ?", (prod_id,))
    conn.execute("DELETE FROM products WHERE prod_id = ?", (prod_id,))


def list_locations(conn: sqlite3.Connection):
    return conn.execute("SELECT loc_id, loc_name FROM location ORDER BY loc_name").fetchall()


def create_location(conn: sqlite3.Connection, name: str) -> tuple[bool, str]:
    name = (name or "").strip()
    if name in EMPTY_SYMBOLS:
        return False, "Warehouse name is required."
    try:
        conn.execute("INSERT INTO location (loc_name) VALUES (?)", (name,))
        return True, ""
    except sqlite3.IntegrityError:
        return False, "Warehouse name must be unique."


def delete_location(conn: sqlite3.Connection, location_id: int) -> None:
    in_place = dict(
        conn.execute(
            "SELECT prod_id, SUM(prod_quantity) FROM logistics WHERE to_loc_id = ? GROUP BY prod_id",
            (location_id,),
        ).fetchall()
    )
    out_place = dict(
        conn.execute(
            "SELECT prod_id, SUM(prod_quantity) FROM logistics WHERE from_loc_id = ? GROUP BY prod_id",
            (location_id,),
        ).fetchall()
    )
    displaced_qty = in_place.copy()
    for pid in in_place:
        if pid in out_place:
            displaced_qty[pid] = displaced_qty[pid] - out_place[pid]
    for pid, qty in displaced_qty.items():
        conn.execute(
            "UPDATE products SET unallocated_quantity = unallocated_quantity + ? WHERE prod_id = ?",
            (qty, pid),
        )
    conn.execute("DELETE FROM location WHERE loc_id = ?", (location_id,))


def get_warehouse_data(conn: sqlite3.Connection, products, locations) -> list[tuple]:
    log_summary = []
    for p_id in [x[0] for x in products]:
        temp_prod_name = conn.execute(
            "SELECT prod_name FROM products WHERE prod_id = ?", (p_id,)
        ).fetchone()
        for l_id in [x[0] for x in locations]:
            temp_loc_name = conn.execute(
                "SELECT loc_name FROM location WHERE loc_id = ?", (l_id,)
            ).fetchone()
            sum_to_loc = conn.execute(
                "SELECT SUM(log.prod_quantity) FROM logistics log WHERE log.prod_id = ? AND log.to_loc_id = ?",
                (p_id, l_id),
            ).fetchone()
            sum_from_loc = conn.execute(
                "SELECT SUM(log.prod_quantity) FROM logistics log WHERE log.prod_id = ? AND log.from_loc_id = ?",
                (p_id, l_id),
            ).fetchone()
            qty = (sum_to_loc[0] or 0) - (sum_from_loc[0] or 0)
            log_summary.append((temp_prod_name[0], temp_loc_name[0], qty))
    return log_summary


def warehouse_map_json(log_summary: list) -> str:
    item_location_qty_map = defaultdict(dict)
    for row in log_summary:
        if row[1] in item_location_qty_map[row[0]]:
            item_location_qty_map[row[0]][row[1]] += row[2]
        else:
            item_location_qty_map[row[0]][row[1]] = row[2]
    return json.dumps(item_location_qty_map)


def apply_movement(
    conn: sqlite3.Connection,
    prod_name: str,
    from_loc: str,
    to_loc: str,
    quantity: str | int,
) -> tuple[bool, str]:
    prod_name = (prod_name or "").strip()
    try:
        qty = int(quantity)
    except (TypeError, ValueError):
        return False, "Quantity must be a positive integer."
    if qty <= 0:
        return False, "Quantity must be greater than zero."

    if from_loc in EMPTY_SYMBOLS:
        row = conn.execute(
            "SELECT unallocated_quantity FROM products WHERE prod_name = ?", (prod_name,)
        ).fetchone()
        if not row:
            return False, "Product not found."
        if row[0] < qty:
            return False, "Insufficient unallocated stock for this transfer."
        conn.execute(
            """
            INSERT INTO logistics (prod_id, to_loc_id, prod_quantity)
            SELECT products.prod_id, location.loc_id, ?
            FROM products, location
            WHERE products.prod_name = ? AND location.loc_name = ?
            """,
            (qty, prod_name, to_loc),
        )
        conn.execute(
            "UPDATE products SET unallocated_quantity = unallocated_quantity - ? WHERE prod_name = ?",
            (qty, prod_name),
        )
        return True, ""

    if to_loc in EMPTY_SYMBOLS:
        conn.execute(
            """
            INSERT INTO logistics (prod_id, from_loc_id, prod_quantity)
            SELECT products.prod_id, location.loc_id, ?
            FROM products, location
            WHERE products.prod_name = ? AND location.loc_name = ?
            """,
            (qty, prod_name, from_loc),
        )
        conn.execute(
            "UPDATE products SET unallocated_quantity = unallocated_quantity + ? WHERE prod_name = ?",
            (qty, prod_name),
        )
        return True, ""

    conn.execute(
        """
        INSERT INTO logistics (prod_id, from_loc_id, to_loc_id, prod_quantity)
        SELECT
        (SELECT prod_id FROM products WHERE prod_name = ?),
        (SELECT loc_id FROM location WHERE loc_name = ?),
        (SELECT loc_id FROM location WHERE loc_name = ?),
        ?
        """,
        (prod_name, from_loc, to_loc, qty),
    )
    return True, ""


def stock_adjust(
    conn: sqlite3.Connection,
    prod_id: int,
    adj_type: str,
    quantity: int,
    notes: str,
    user_id: int | None,
) -> tuple[bool, str]:
    if adj_type not in ("in", "out"):
        return False, "Invalid adjustment type."
    if quantity <= 0:
        return False, "Quantity must be positive."
    row = conn.execute(
        "SELECT prod_quantity, unallocated_quantity FROM products WHERE prod_id = ?", (prod_id,)
    ).fetchone()
    if not row:
        return False, "Product not found."
    if adj_type == "out" and row["prod_quantity"] < quantity:
        return False, "Cannot reduce stock below zero."
    delta = quantity if adj_type == "in" else -quantity
    conn.execute(
        "UPDATE products SET prod_quantity = prod_quantity + ?, unallocated_quantity = unallocated_quantity + ? WHERE prod_id = ?",
        (delta, delta, prod_id),
    )
    conn.execute(
        """
        INSERT INTO stock_adjustments (prod_id, adj_type, quantity, notes, user_id)
        VALUES (?, ?, ?, ?, ?)
        """,
        (prod_id, adj_type, quantity, notes.strip(), user_id),
    )
    return True, ""


def dashboard_metrics(conn: sqlite3.Connection) -> dict[str, Any]:
    total_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    totals = conn.execute(
        "SELECT COALESCE(SUM(prod_quantity), 0), COALESCE(SUM(prod_quantity * unit_price), 0) FROM products"
    ).fetchone()
    total_qty, inventory_value = totals[0], round(totals[1], 2)
    low_stock = conn.execute(
        """
        SELECT prod_id, prod_name, prod_quantity, reorder_level, unallocated_quantity
        FROM products
        WHERE prod_quantity <= reorder_level AND prod_quantity > 0
        ORDER BY prod_quantity ASC
        LIMIT 20
        """
    ).fetchall()
    out_of_stock = conn.execute(
        """
        SELECT prod_id, prod_name FROM products WHERE prod_quantity = 0
        ORDER BY prod_name LIMIT 20
        """
    ).fetchall()
    recent_logistics = conn.execute(
        """
        SELECT l.trans_id, p.prod_name,
               fl.loc_name AS from_name, tl.loc_name AS to_name,
               l.prod_quantity, l.trans_time
        FROM logistics l
        JOIN products p ON p.prod_id = l.prod_id
        LEFT JOIN location fl ON fl.loc_id = l.from_loc_id
        LEFT JOIN location tl ON tl.loc_id = l.to_loc_id
        ORDER BY l.trans_time DESC
        LIMIT 10
        """
    ).fetchall()
    recent_adjustments = conn.execute(
        """
        SELECT sa.adj_id, p.prod_name, sa.adj_type, sa.quantity, sa.created_at
        FROM stock_adjustments sa
        JOIN products p ON p.prod_id = sa.prod_id
        ORDER BY sa.created_at DESC
        LIMIT 10
        """
    ).fetchall()
    category_dist = conn.execute(
        """
        SELECT COALESCE(c.name, 'Uncategorized') AS category_name, COUNT(p.prod_id)
        FROM products p
        LEFT JOIN categories c ON c.category_id = p.category_id
        GROUP BY category_name
        ORDER BY COUNT(p.prod_id) DESC
        """
    ).fetchall()
    movement_trend = conn.execute(
        """
        SELECT date(trans_time), COUNT(*)
        FROM logistics
        WHERE trans_time >= datetime('now', '-14 days')
        GROUP BY date(trans_time)
        ORDER BY date(trans_time)
        """
    ).fetchall()
    summary = conn.execute(
        "SELECT prod_name, unallocated_quantity, prod_quantity FROM products ORDER BY prod_name"
    ).fetchall()
    return {
        "total_products": total_products,
        "total_qty": total_qty,
        "inventory_value": inventory_value,
        "low_stock": low_stock,
        "out_of_stock": out_of_stock,
        "recent_logistics": recent_logistics,
        "recent_adjustments": recent_adjustments,
        "category_dist": category_dist,
        "movement_trend": movement_trend,
        "summary": summary,
    }


def products_csv(conn: sqlite3.Connection) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "prod_id",
            "sku",
            "prod_name",
            "quantity",
            "unallocated",
            "unit_price",
            "reorder_level",
            "category",
            "supplier",
        ]
    )
    for row in list_products(conn):
        writer.writerow(
            [
                row[0],
                row[4] or "",
                row[1],
                row[2],
                row[3],
                row[5],
                row[6],
                row[7] or "",
                row[8] or "",
            ]
        )
    return output.getvalue()


def movement_report(conn: sqlite3.Connection, days: int = 30):
    since = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    return conn.execute(
        """
        SELECT l.trans_time, p.prod_name, l.prod_quantity,
               fl.loc_name, tl.loc_name
        FROM logistics l
        JOIN products p ON p.prod_id = l.prod_id
        LEFT JOIN location fl ON fl.loc_id = l.from_loc_id
        LEFT JOIN location tl ON tl.loc_id = l.to_loc_id
        WHERE l.trans_time >= ?
        ORDER BY l.trans_time DESC
        """,
        (since,),
    ).fetchall()


def get_setting(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    row = conn.execute(
        "SELECT setting_value FROM app_settings WHERE setting_key = ?", (key,)
    ).fetchone()
    return row[0] if row else default


def set_setting(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        """
        INSERT INTO app_settings (setting_key, setting_value) VALUES (?, ?)
        ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value
        """,
        (key, value),
    )