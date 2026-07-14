"""
SQLite database layer.
Tables: users, products, coupons, orders
"""
import sqlite3
from contextlib import closing
from datetime import datetime
from config import DB_PATH


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            joined_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game TEXT NOT NULL,          -- 'BGMI' or 'FREEFIRE'
            name TEXT NOT NULL,
            price REAL NOT NULL,
            description TEXT DEFAULT '',
            active INTEGER DEFAULT 1
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS coupons (
            code TEXT PRIMARY KEY,
            discount_percent REAL NOT NULL,
            max_uses INTEGER DEFAULT 0,   -- 0 = unlimited
            used_count INTEGER DEFAULT 0,
            min_order REAL DEFAULT 0,
            active INTEGER DEFAULT 1
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            product_id INTEGER,
            product_name TEXT,
            game TEXT,
            game_uid TEXT,
            base_amount REAL,
            coupon_code TEXT,
            final_amount REAL,
            status TEXT DEFAULT 'pending_uid',
            screenshot_file_id TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        conn.commit()

        # Seed kuch demo products agar table khaali hai, taaki bot turant test ho sake
        cur.execute("SELECT COUNT(*) c FROM products")
        if cur.fetchone()["c"] == 0:
            demo = [
                ("BGMI", "60 UC", 75, "Battlegrounds Mobile India - 60 UC"),
                ("BGMI", "325 UC", 380, "Battlegrounds Mobile India - 325 UC"),
                ("BGMI", "660 UC", 750, "Battlegrounds Mobile India - 660 UC"),
                ("BGMI", "1800 UC", 1950, "Battlegrounds Mobile India - 1800 UC"),
                ("FREEFIRE", "100 Diamonds", 75, "Free Fire - 100 Diamonds"),
                ("FREEFIRE", "310 Diamonds", 220, "Free Fire - 310 Diamonds"),
                ("FREEFIRE", "520 Diamonds", 360, "Free Fire - 520 Diamonds"),
                ("FREEFIRE", "1060 Diamonds", 700, "Free Fire - 1060 Diamonds"),
            ]
            cur.executemany(
                "INSERT INTO products (game, name, price, description) VALUES (?,?,?,?)",
                demo,
            )
            conn.commit()


# ---------- USERS ----------
def add_user(user_id: int, username: str):
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT OR IGNORE INTO users (user_id, username, joined_at) VALUES (?,?,?)",
            (user_id, username or "", datetime.utcnow().isoformat()),
        )
        conn.commit()


def total_users() -> int:
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) c FROM users")
        return cur.fetchone()["c"]


def all_user_ids():
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute("SELECT user_id FROM users")
        return [r["user_id"] for r in cur.fetchall()]


# ---------- PRODUCTS ----------
def get_products(game: str):
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM products WHERE game=? AND active=1 ORDER BY price ASC",
            (game,),
        )
        return cur.fetchall()


def get_product(product_id: int):
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM products WHERE id=?", (product_id,))
        return cur.fetchone()


def add_product(game: str, name: str, price: float, description: str = ""):
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO products (game, name, price, description) VALUES (?,?,?,?)",
            (game, name, price, description),
        )
        conn.commit()
        return cur.lastrowid


def remove_product(product_id: int):
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute("UPDATE products SET active=0 WHERE id=?", (product_id,))
        conn.commit()


def list_all_products():
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM products WHERE active=1 ORDER BY game, price")
        return cur.fetchall()


# ---------- COUPONS ----------
def add_coupon(code: str, discount_percent: float, max_uses: int = 0, min_order: float = 0):
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO coupons (code, discount_percent, max_uses, min_order)
               VALUES (?,?,?,?)
               ON CONFLICT(code) DO UPDATE SET
                 discount_percent=excluded.discount_percent,
                 max_uses=excluded.max_uses,
                 min_order=excluded.min_order,
                 active=1""",
            (code.upper(), discount_percent, max_uses, min_order),
        )
        conn.commit()


def get_coupon(code: str):
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM coupons WHERE code=? AND active=1", (code.upper(),))
        return cur.fetchone()


def increment_coupon_usage(code: str):
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute(
            "UPDATE coupons SET used_count = used_count + 1 WHERE code=?", (code.upper(),)
        )
        conn.commit()


def remove_coupon(code: str):
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute("UPDATE coupons SET active=0 WHERE code=?", (code.upper(),))
        conn.commit()


def list_coupons():
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM coupons WHERE active=1")
        return cur.fetchall()


# ---------- ORDERS ----------
def create_order(user_id, username, product_id, product_name, game, base_amount):
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO orders (user_id, username, product_id, product_name, game,
                base_amount, final_amount, status, created_at)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (
                user_id, username or "", product_id, product_name, game,
                base_amount, base_amount, "pending_uid", datetime.utcnow().isoformat(),
            ),
        )
        conn.commit()
        return cur.lastrowid


def update_order(order_id, **fields):
    if not fields:
        return
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cols = ", ".join(f"{k}=?" for k in fields)
        values = list(fields.values()) + [order_id]
        cur.execute(f"UPDATE orders SET {cols} WHERE id=?", values)
        conn.commit()


def get_order(order_id):
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM orders WHERE id=?", (order_id,))
        return cur.fetchone()


def get_user_orders(user_id, limit=10):
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        )
        return cur.fetchall()


def get_pending_orders():
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM orders WHERE status='pending_approval' ORDER BY id ASC"
        )
        return cur.fetchall()


def stats():
    with closing(get_conn()) as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) c FROM orders")
        total_orders = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) c FROM orders WHERE status='completed'")
        completed = cur.fetchone()["c"]
        cur.execute("SELECT COALESCE(SUM(final_amount),0) s FROM orders WHERE status='completed'")
        revenue = cur.fetchone()["s"]
        cur.execute("SELECT COUNT(*) c FROM orders WHERE status='pending_approval'")
        pending = cur.fetchone()["c"]
        return {
            "total_orders": total_orders,
            "completed": completed,
            "revenue": revenue,
            "pending": pending,
        }
