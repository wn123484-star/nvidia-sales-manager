import sqlite3
import os
import json
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "store.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def ensure_columns(conn):
    migrations = [
        ("users", "is_locked", "INTEGER DEFAULT 0"),
        ("users", "is_mall", "INTEGER DEFAULT 0"),
        ("users", "terms_version_accepted", "TEXT DEFAULT '1.0'"),
        ("users", "streak_count", "INTEGER DEFAULT 0"),
        ("users", "last_checkin", "TEXT"),
        ("products", "brand", "TEXT DEFAULT 'NVIDIA'"),
        ("products", "secondary_image_url", "TEXT DEFAULT ''"),
        ("products", "specs_json", "TEXT DEFAULT '{}'"),
        ("orders", "voucher_code", "TEXT DEFAULT ''"),
        ("orders", "discount_amount", "REAL DEFAULT 0"),
        ("orders", "escrow_status", "TEXT DEFAULT 'holding'"),
        ("orders", "tracking_code", "TEXT DEFAULT ''"),
        ("order_items", "serial_number", "TEXT DEFAULT ''"),
        ("order_items", "warranty_months", "INTEGER DEFAULT 36"),
        ("ai_settings", "cart_reset_version", "INTEGER DEFAULT 1")
    ]
    for table, col, col_def in migrations:
        try:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_def}")
        except sqlite3.OperationalError:
            pass

def seed_initial_data(conn):
    cur = conn.execute("SELECT id FROM users WHERE email = ?", ("admin@nvidia.com",))
    row = cur.fetchone()
    if not row:
        cur_ins = conn.execute(
            """INSERT INTO users (username, full_name, email, password_hash, role, company_name, phone, address, wallet_balance, is_mall)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)""",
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
        admin_id = cur_ins.lastrowid
    else:
        admin_id = row["id"]

    if not conn.execute("SELECT id FROM ai_settings WHERE id = 1").fetchone():
        conn.execute("INSERT INTO ai_settings (id, kill_switch, cart_reset_version) VALUES (1, 0, 1)")

    if not conn.execute("SELECT id FROM vouchers LIMIT 1").fetchone():
        default_vouchers = [
            ("FREESHIP2026", "Miễn phí vận chuyển toàn quốc", "all", 50000, 299000, 200, 45, "2026-12-31"),
            ("NVIDIAGPU500", "Giảm 500.000đ cho Card đồ họa RTX", "gpu", 500000, 10000000, 100, 62, "2026-12-31"),
            ("GEARVIP150", "Giảm 150.000đ cho Bàn phím, Chuột, Tai nghe", "gear", 150000, 1000000, 150, 88, "2026-12-31"),
            ("NEWMEMBER100", "Ưu đãi 100.000đ cho Đơn hàng đầu tiên", "all", 100000, 500000, 300, 120, "2026-12-31")
        ]
        conn.executemany(
            """INSERT INTO vouchers (code, title, category, discount_value, min_order_value, total_limit, used_count, expires_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            default_vouchers
        )

    if not conn.execute("SELECT id FROM products LIMIT 1").fetchone():
        sample_products = [
            (admin_id, "NVIDIA GeForce RTX 5090 Founders Edition 32GB", "NVIDIA", "gpu", 64990000, 69990000, "-7%", 15, 42, 5.0, "", json.dumps({"VRAM": "32GB GDDR7", "TDP": "575W", "PSU_Recommend": "1000W", "Architecture": "Blackwell", "FPS_Cyberpunk": 145, "FPS_Wukong": 130, "FPS_Valorant": 650}), "Card đồ họa flagship kiến trúc Blackwell thế hệ mới nhất, 32GB GDDR7.", 1),
            (admin_id, "ASUS ROG Strix GeForce RTX 4070 Super OC 12GB", "ASUS", "gpu", 16890000, 18990000, "-11%", 35, 128, 4.9, "", json.dumps({"VRAM": "12GB GDDR6X", "TDP": "220W", "PSU_Recommend": "700W", "Architecture": "Ada Lovelace", "FPS_Cyberpunk": 92, "FPS_Wukong": 85, "FPS_Valorant": 480}), "Chiến mượt mọi tựa game AAA ở độ phân giải 2K Max Settings.", 1),
            (admin_id, "MSI GeForce RTX 4060 Gaming X 8GB", "MSI", "gpu", 8490000, 9590000, "-12%", 50, 215, 4.8, "", json.dumps({"VRAM": "8GB GDDR6", "TDP": "115W", "PSU_Recommend": "550W", "Architecture": "Ada Lovelace", "FPS_Cyberpunk": 64, "FPS_Wukong": 58, "FPS_Valorant": 390}), "Card đồ họa quốc dân tối ưu điện năng cho game thủ Full HD.", 0),
            (admin_id, "CPU AMD Ryzen 7 7800X3D (8 Nhân 16 Luồng)", "AMD", "cpu", 10490000, 11990000, "-13%", 40, 180, 5.0, "", json.dumps({"Socket": "AM5", "Cores": "8C/16T", "TDP": "120W", "Cache": "96MB 3D V-Cache"}), "Vi xử lý chơi game mạnh mẽ nhất cho cấu hình GPU cao cấp.", 1),
            (admin_id, "Mainboard ASUS TUF Gaming B650M-Plus WiFi", "ASUS", "mainboard", 4690000, 5290000, "-11%", 60, 95, 4.9, "", json.dumps({"Socket": "AM5", "RAM_Support": "DDR5", "Form": "mATX"}), "Bo mạch chủ chuẩn quân đội hỗ trợ PCIe 5.0 và DDR5.", 0),
            (admin_id, "RAM Corsair Vengeance RGB 32GB DDR5 6000MHz", "CORSAIR", "ram", 3190000, 3690000, "-14%", 75, 210, 4.9, "", json.dumps({"Capacity": "32GB", "Bus": "6000MHz", "Type": "DDR5"}), "Tối ưu băng thông cho hệ thống AI & Gaming.", 1),
            (admin_id, "Nguồn Corsair RM850e 850W 80 Plus Gold ATX 3.0", "CORSAIR", "psu", 3290000, 3790000, "-13%", 55, 130, 4.9, "", json.dumps({"Wattage": "850W", "Standard": "80 Plus Gold", "PCIe5": "Có cáp 12VHPWR"}), "Cấp nguồn chuẩn ATX 3.0 an toàn cho dòng RTX 40/50 Series.", 0),
            (admin_id, "Bàn Phím Cơ Không Dây Custom Gasket RGB", "LOGITECH", "keyboard", 1290000, 1690000, "-24%", 80, 310, 4.8, "", json.dumps({"Switch": "Linear Hotswap", "Mode": "3 Mode Wireless", "FPS_Valorant": 200}), "Bàn phím cơ 3 mode kết nối, hotswap 5 pin, foam tiêu âm đầy đủ.", 1),
            (admin_id, "Chuột Gaming Siêu Nhẹ Wireless 8K Polling Rate", "LOGITECH", "mouse", 890000, 1190000, "-25%", 60, 275, 4.9, "", json.dumps({"Sensor": "PixArt 3395", "Weight": "49g", "PollingRate": "8000Hz"}), "Trọng lượng siêu nhẹ 49g, mắt đọc PixArt 3395 cực chuẩn Esports.", 1),
            (admin_id, "Tai Nghe Gaming Không Dây Âm Thanh Vòm 7.1", "SONY", "headphones", 1450000, 1850000, "-22%", 45, 190, 4.8, "", json.dumps({"Driver": "50mm Neodymium", "Battery": "50 giờ", "Mic": "AI Noise Canceling"}), "Micro khử ồn AI, thời lượng pin liên tục 50 giờ.", 0)
        ]
        conn.executemany(
            """INSERT INTO products (seller_id, name, brand, category, price, old_price, discount_badge, stock, sold_count, rating, image_url, specs_json, description, is_flash_sale)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            sample_products
        )

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with get_db() as conn:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            conn.executescript(f.read())
        ensure_columns(conn)
        seed_initial_data(conn)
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