import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.abspath(os.path.join(BASE_DIR, "../../data/nvidia_sales.db"))

def get_db_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def execute_read(query, params=()):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as e:
        print(f"[DB READ ERROR] {e}")
        return []
    finally:
        conn.close()

def execute_write(query, params=()):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()
        return cursor.lastrowid
    except sqlite3.Error as e:
        conn.rollback()
        print(f"[DB WRITE ERROR] {e}")
        raise e
    finally:
        conn.close()

def init_db():
    schema_path = os.path.abspath(os.path.join(BASE_DIR, "schema.sql"))
    if os.path.exists(schema_path):
        conn = get_db_connection()
        try:
            with open(schema_path, "r", encoding="utf-8") as f:
                conn.executescript(f.read())
            conn.commit()
        except sqlite3.Error as e:
            print(f"[DB INIT ERROR] {e}")
        finally:
            conn.close()