import sqlite3
import os
import json
import time
from contextlib import closing
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "store.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")
DB_BUSY_TIMEOUT_SECONDS = 1.0
DB_WRITE_ATTEMPTS = 4


class DatabaseBusyError(RuntimeError):
    """SQLite stayed busy after the bounded wait/retry window."""


def is_database_busy(error):
    code = getattr(error, "sqlite_errorcode", 0)
    return code & 0xFF in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=DB_BUSY_TIMEOUT_SECONDS)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def run_db_transaction(operation):
    """Run/retry a whole DB-only operation; never commit an individual step.

    BEGIN IMMEDIATE serializes writers before they read balances or stock.
    The callback may be retried, so it must not send mail or call external APIs.
    Every attempt owns and closes its connection, including failed attempts.
    """
    for attempt in range(DB_WRITE_ATTEMPTS):
        try:
            with closing(get_db()) as conn:
                with conn:
                    conn.execute("BEGIN IMMEDIATE")
                    result = operation(conn)
                return result
        except sqlite3.OperationalError as error:
            if not is_database_busy(error):
                raise
            if attempt == DB_WRITE_ATTEMPTS - 1:
                raise DatabaseBusyError("Cơ sở dữ liệu đang bận, vui lòng thử lại.") from error
            time.sleep(0.05 * (2 ** attempt))


def ensure_columns(conn):
    migrations = [
        ("users", "is_locked", "INTEGER DEFAULT 0"),
        ("users", "is_mall", "INTEGER DEFAULT 0"),
        ("users", "terms_version_accepted", "TEXT DEFAULT '1.0'"),
        ("products", "brand", "TEXT DEFAULT 'NVIDIA'"),
        ("products", "secondary_image_url", "TEXT DEFAULT ''"),
        ("products", "specs_json", "TEXT DEFAULT '{}'"),
        ("orders", "voucher_code", "TEXT DEFAULT ''"),
        ("orders", "discount_amount", "REAL DEFAULT 0"),
        ("orders", "escrow_status", "TEXT DEFAULT 'holding'"),
        ("orders", "tracking_code", "TEXT DEFAULT ''"),
        # Legacy orders have no proof of a reserved balance: never infer it
        # from total_amount, or old/unpaid orders could create new money.
        ("orders", "escrow_amount", "REAL NOT NULL DEFAULT 0 CHECK (escrow_amount >= 0)"),
        ("orders", "escrow_released_at", "TIMESTAMP"),
        ("order_items", "product_name", "TEXT DEFAULT ''"),
        ("order_items", "product_brand", "TEXT DEFAULT ''"),
        ("order_items", "serial_number", "TEXT DEFAULT ''"),
        ("order_items", "warranty_months", "INTEGER DEFAULT 36"),
        ("ai_settings", "cart_reset_version", "INTEGER DEFAULT 1")
    ]
    for table, col, col_def in migrations:
        columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
        if col not in columns:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_def}")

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
    with closing(get_db()) as conn:
        # WAL lets readers continue while one checkout owns the write lock.
        conn.execute("PRAGMA journal_mode = WAL")
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            conn.executescript(f.read())
    def migrate_and_seed(conn):
        ensure_columns(conn)
        seed_initial_data(conn)
    run_db_transaction(migrate_and_seed)

def query_db(query, args=(), one=False):
    for attempt in range(DB_WRITE_ATTEMPTS):
        try:
            with closing(get_db()) as conn:
                cur = conn.execute(query, args)
                rv = [dict(row) for row in cur.fetchall()]
                return (rv[0] if rv else None) if one else rv
        except sqlite3.OperationalError as error:
            if not is_database_busy(error):
                raise
            if attempt == DB_WRITE_ATTEMPTS - 1:
                raise DatabaseBusyError("Cơ sở dữ liệu đang bận, vui lòng thử lại.") from error
            time.sleep(0.05 * (2 ** attempt))

def execute_db(query, args=()):
    return run_db_transaction(lambda conn: conn.execute(query, args).lastrowid)


def get_order_history(user_id, *, seller=False, limit=20, offset=0):
    """JOIN orders, purchase lines, products and both user roles in one snapshot.

    Page orders before joining their items: LIMIT on joined rows would split an
    order across pages. A seller sees only their own lines and subtotal.
    """
    owner_filter = ("EXISTS (SELECT 1 FROM order_items mine "
                    "WHERE mine.order_id = o.id AND mine.seller_id = ?)") if seller else "o.buyer_id = ?"
    item_filter = " AND oi.seller_id = ?" if seller else ""
    with closing(get_db()) as conn:
        with conn:
            conn.execute("BEGIN")
            total = conn.execute(f"SELECT COUNT(*) FROM orders o WHERE {owner_filter}", (user_id,)).fetchone()[0]
            rows = conn.execute(
                f"""WITH history_orders AS (
                    SELECT o.* FROM orders o WHERE {owner_filter}
                    ORDER BY o.id DESC LIMIT ? OFFSET ?
                )
                SELECT o.*, buyer.full_name AS buyer_name,
                       oi.id AS item_id, oi.product_id, oi.seller_id, oi.quantity,
                       oi.unit_price, oi.serial_number, oi.warranty_months,
                       COALESCE(NULLIF(oi.product_name, ''), p.name, '[Sản phẩm đã xóa]') AS item_product_name,
                       COALESCE(NULLIF(oi.product_brand, ''), p.brand, '') AS item_product_brand,
                       shop.full_name AS seller_name,
                       COALESCE(NULLIF(shop.company_name, ''), shop.full_name, '[Shop đã xóa]') AS seller_store
                FROM history_orders o
                LEFT JOIN users buyer ON buyer.id = o.buyer_id
                LEFT JOIN order_items oi ON oi.order_id = o.id {item_filter}
                LEFT JOIN products p ON p.id = oi.product_id
                LEFT JOIN users shop ON shop.id = oi.seller_id
                ORDER BY o.id DESC, oi.id ASC""",
                (user_id, limit, offset, user_id) if seller else (user_id, limit, offset)
            ).fetchall()

    item_columns = ("product_id", "seller_id", "quantity", "unit_price", "serial_number",
                    "warranty_months", "seller_name", "seller_store")
    joined_columns = set(item_columns) | {"item_id", "item_product_name", "item_product_brand"}
    orders = {}
    for row in rows:
        order_id = row["id"]
        if order_id not in orders:
            orders[order_id] = {key: row[key] for key in row.keys() if key not in joined_columns}
            orders[order_id].update(items=[], item_count=0, total_quantity=0)
            if seller:
                orders[order_id]["seller_subtotal"] = 0
        order = orders[order_id]
        if row["item_id"] is not None:
            item = {key: row[key] for key in item_columns}
            item.update(id=row["item_id"], product_name=row["item_product_name"], brand=row["item_product_brand"])
            item["line_total"] = round(item["quantity"] * item["unit_price"], 2)
            order["items"].append(item)
            order["item_count"] += 1
            order["total_quantity"] += item["quantity"]
            if seller:
                order["seller_subtotal"] = round(order["seller_subtotal"] + item["line_total"], 2)
    return {"orders": list(orders.values()), "total_orders": total, "limit": limit, "offset": offset}
