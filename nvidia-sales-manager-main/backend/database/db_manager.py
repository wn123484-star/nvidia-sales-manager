import os
import sqlite3
# 1. Định vị đường dẫn tuyệt đối tới tệp nvidia_sales.db
# os.path.abspath(__file__) lấy đường dẫn tệp db_manager.py hiện tại
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Chuyển hướng từ backend/database/ ra thư mục data/nvidia_sales.db
DB_PATH = os.path.abspath(os.path.join(BASE_DIR, "../../data/nvidia_sales.db"))
def get_db_connection():
    """Tạo kết nối tới SQLite với cấu hình an toàn."""
    # Tự động tạo thư mục data/ nếu chưa tồn tại
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    # Trả về kết quả truy vấn dưới dạng dict thay vì tuple
    conn.row_factory = sqlite3.Row
    # Kích hoạt ràng buộc khóa ngoại trong SQLite
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def execute_read(query, params=()):
    """Thực thi câu lệnh SELECT và tự động đóng kết nối."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        # Chuyển đổi các hàng dữ liệu sqlite3.Row thành danh sách dictionary chuẩn
        return [dict(row) for row in rows]
    except sqlite3.Error as e:
        print(f"[DB READ ERROR] {e}")
        return []
    finally:
        conn.close()

def execute_write(query, params=()):
    """Thực thi INSERT, UPDATE, DELETE với cơ chế Commit/Rollback an toàn."""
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
    """Tự động chạy schema.sql để khởi tạo các bảng nếu tệp CSDL chưa có."""
    schema_path = os.path.abspath(os.path.join(BASE_DIR, "schema.sql"))
    if os.path.exists(schema_path):
        conn = get_db_connection()
        try:
            with open(schema_path, "r", encoding="utf-8") as f:
                conn.executescript(f.read())
            conn.commit()
            print("[DB INFO] Khởi tạo bảng CSDL thành công!")
        except sqlite3.Error as e:
            print(f"[DB INIT ERROR] {e}")
        finally:
            conn.close()