"""SQLite schema, migrations, and connection helpers for StockFlow."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


def connect(db_path: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_conn(db_path: Path | str) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _column_names(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}


def _add_column_if_missing(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    if column not in _column_names(conn, table):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_database(db_path: Path | str) -> None:
  with db_conn(db_path) as conn:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'viewer',
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS suppliers (
            supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            contact_email TEXT,
            phone TEXT,
            address TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS products (
            prod_id INTEGER PRIMARY KEY AUTOINCREMENT,
            prod_name TEXT UNIQUE NOT NULL,
            prod_quantity INTEGER NOT NULL,
            unallocated_quantity INTEGER,
            sku TEXT UNIQUE,
            category_id INTEGER REFERENCES categories(category_id),
            unit_price REAL NOT NULL DEFAULT 0,
            reorder_level INTEGER NOT NULL DEFAULT 10,
            supplier_id INTEGER REFERENCES suppliers(supplier_id),
            description TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS location (
            loc_id INTEGER PRIMARY KEY AUTOINCREMENT,
            loc_name TEXT UNIQUE NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS logistics (
            trans_id INTEGER PRIMARY KEY AUTOINCREMENT,
            prod_id INTEGER NOT NULL,
            from_loc_id INTEGER NULL,
            to_loc_id INTEGER NULL,
            prod_quantity INTEGER NOT NULL,
            trans_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(prod_id) REFERENCES products(prod_id),
            FOREIGN KEY(from_loc_id) REFERENCES location(loc_id),
            FOREIGN KEY(to_loc_id) REFERENCES location(loc_id)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_adjustments (
            adj_id INTEGER PRIMARY KEY AUTOINCREMENT,
            prod_id INTEGER NOT NULL,
            adj_type TEXT NOT NULL CHECK (adj_type IN ('in', 'out')),
            quantity INTEGER NOT NULL,
            notes TEXT,
            user_id INTEGER REFERENCES users(user_id),
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(prod_id) REFERENCES products(prod_id)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS app_settings (
            setting_key TEXT PRIMARY KEY,
            setting_value TEXT NOT NULL
        )
        """
    )

    conn.execute(
        """
        CREATE TRIGGER IF NOT EXISTS default_prod_qty_to_unalloc_qty
        AFTER INSERT ON products FOR EACH ROW
        WHEN NEW.unallocated_quantity IS NULL
        BEGIN
            UPDATE products SET unallocated_quantity = NEW.prod_quantity WHERE rowid = NEW.rowid;
        END
        """
    )

    # Migrate legacy DBs created before refurbishment columns existed.
    if "products" in {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()}:
        _add_column_if_missing(conn, "products", "sku", "TEXT")
        _add_column_if_missing(conn, "products", "category_id", "INTEGER")
        _add_column_if_missing(conn, "products", "unit_price", "REAL NOT NULL DEFAULT 0")
        _add_column_if_missing(conn, "products", "reorder_level", "INTEGER NOT NULL DEFAULT 10")
        _add_column_if_missing(conn, "products", "supplier_id", "INTEGER")
        _add_column_if_missing(conn, "products", "description", "TEXT")

    conn.execute(
        """
        INSERT OR IGNORE INTO app_settings (setting_key, setting_value)
        VALUES ('low_stock_default', '10')
        """
    )