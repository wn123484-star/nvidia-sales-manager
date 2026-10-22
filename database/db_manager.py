import sqlite3
import os
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "store.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with get_db() as conn:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            conn.executescript(f.read())

        cur = conn.execute("SELECT id FROM users WHERE email = ?", ("admin@nvidia.com",))
        if not cur.fetchone():
            conn.execute(
                """INSERT INTO users (username, full_name, email, password_hash, role, company_name, phone, address, wallet_balance)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    "admin",
                    "William Admin",
                    "admin@nvidia.com",
                    generate_password_hash("Admin@123"),
                    "admin",
                    "NVIDIA Official Store",
                    "0999999999",
                    "Hà Nội, Việt Nam",
                    999999999
                )
            )

        cur_ai = conn.execute("SELECT id FROM ai_settings WHERE id = 1")
        if not cur_ai.fetchone():
            conn.execute("INSERT INTO ai_settings (id, kill_switch) VALUES (1, 0)")

        conn.commit()

def query_db(query, args=(), one=False):
    with get_db() as conn:
        cur = conn.execute(query, args)
        rv = [dict(row) for row in cur.fetchall()]
        return (rv[0] if rv else None) if one else rv

def execute_db(query, args=()):
    with get_db() as conn:
        cur = conn.execute(query, args)
        conn.commit()
        return cur.lastrowid