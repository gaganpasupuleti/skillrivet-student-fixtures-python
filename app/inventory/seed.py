"""Deterministic demo dataset for StockFlow. Requires explicit --yes to reset."""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

from inventory.db import db_conn, init_database
from inventory import services


DEMO_CATEGORIES = [
    ("Electronics", "Devices and components"),
    ("Office Supplies", "Consumables and stationery"),
    ("Warehouse Equipment", "Tools and handling gear"),
]

DEMO_SUPPLIERS = [
    ("Northline Wholesale", "orders@northline.example", "555-0100", "12 Harbor Rd"),
    ("Summit Components", "hello@summit.example", "555-0102", "88 Industrial Park"),
]

DEMO_PRODUCTS = [
    ("SKU-E100", "ErgoTrack Mouse", 120, 24.99, 8, 0, 1),
    ("SKU-K200", "Mechanical Keyboard", 75, 89.0, 5, 0, 1),
    ("SKU-P300", "Thermal Label Printer", 18, 210.0, 3, 0, 1),
    ("SKU-C400", "Corrugated Cartons (bundle)", 200, 12.5, 25, 1, 1),
    ("SKU-L500", "LED Warehouse Light", 6, 45.0, 10, 2, 1),
]


def _purge(conn) -> None:
    for table in (
        "stock_adjustments",
        "logistics",
        "products",
        "location",
        "suppliers",
        "categories",
        "app_settings",
    ):
        conn.execute(f"DELETE FROM {table}")


def load_demo(db_path: Path, reset: bool = False) -> None:
    init_database(db_path)
    with db_conn(db_path) as conn:
        if reset:
            _purge(conn)
        services.ensure_bootstrap_admin(conn, "admin", "stockflow-dev")
        if not services.get_user_by_username(conn, "viewer"):
            services.create_user(conn, "viewer", "viewer-dev", "viewer")

        cat_ids = {}
        for name, desc in DEMO_CATEGORIES:
            services.create_category(conn, name, desc)
            cat_ids[name] = conn.execute(
                "SELECT category_id FROM categories WHERE name = ?", (name,)
            ).fetchone()[0]

        sup_ids = {}
        for name, email, phone, addr in DEMO_SUPPLIERS:
            services.create_supplier(conn, name, email, phone, addr)
            sup_ids[name] = conn.execute(
                "SELECT supplier_id FROM suppliers WHERE name = ?", (name,)
            ).fetchone()[0]

        product_names = []
        for sku, name, qty, price, reorder, cat_idx, sup_idx in DEMO_PRODUCTS:
            cat_name = DEMO_CATEGORIES[cat_idx][0]
            sup_name = DEMO_SUPPLIERS[sup_idx][0]
            services.create_product(
                conn,
                name,
                qty,
                sku,
                cat_ids[cat_name],
                sup_ids[sup_name],
                price,
                reorder,
                "Demo seed item",
            )
            product_names.append(name)

        warehouses = ["East Fulfillment", "West Staging"]
        for wh in warehouses:
            services.create_location(conn, wh)

        services.apply_movement(conn, product_names[0], "", warehouses[0], 40)
        services.apply_movement(conn, product_names[1], "", warehouses[1], 30)
        services.apply_movement(
            conn, product_names[0], warehouses[0], warehouses[1], 10
        )

        pid = conn.execute(
            "SELECT prod_id FROM products WHERE prod_name = ?", (product_names[4],)
        ).fetchone()[0]
        services.stock_adjust(conn, pid, "out", 2, "Demo stock-out", 1)

        # Backdate a few logistics rows for chart data
        for days_ago in (10, 7, 5, 3, 1):
            ts = (datetime.utcnow() - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")
            conn.execute(
                "UPDATE logistics SET trans_time = ? WHERE trans_id = (SELECT MIN(trans_id) FROM logistics)",
                (ts,),
            )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Load StockFlow demo data")
    parser.add_argument(
        "--database",
        default=os.environ.get("DATABASE_NAME", ""),
        help="SQLite path (defaults to app/inventory.sqlite)",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear catalog tables before loading (requires --yes)",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Confirm destructive reset",
    )
    args = parser.parse_args(argv)
    if args.reset and not args.yes:
        print("Refusing to reset without --yes", file=sys.stderr)
        return 2
    db_path = Path(args.database) if args.database else Path(__file__).resolve().parent.parent / "inventory.sqlite"
    load_demo(db_path, reset=args.reset)
    print(f"Demo data loaded into {db_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())