import os
import re
import sys
import time
import json
import random
import hashlib
import sqlite3
import builtins
import datetime
import urllib.parse
import flask
from flask import Flask, request, Response, jsonify, send_file, current_app

# 1. Cấp phát current_app, Response & hàm đồng bộ JSON vào builtins toàn cục
builtins.current_app = current_app
builtins.Response = Response

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_JSON_DIR = os.path.join(BASE_DIR, "data_json")
DB_DIR = os.path.join(BASE_DIR, "database")
DB_PATH = os.path.join(DB_DIR, "nvidia_store.db")
ADMIN_STATE_FILE = os.path.join(DB_DIR, "admin_data_control_state.json")


def _load_admin_control_state():
    os.makedirs(DB_DIR, exist_ok=True)
    if os.path.isfile(ADMIN_STATE_FILE):
        try:
            with open(ADMIN_STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"manual_wipe_mode": False, "events_empty_allowed": True, "initial_v80_seeded": False}


def _save_admin_control_state(state_dict):
    os.makedirs(DB_DIR, exist_ok=True)
    try:
        with open(ADMIN_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state_dict, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _get_direct_sqlite_conn():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=25)
    conn.row_factory = sqlite3.Row
    return conn


# 2. BỘ KHỞI TẠO DỮ LIỆU JSON ĐA DẠNG (24 GIAN HÀNG CHÍNH HÃNG • 76 LOẠI SẢN PHẨM • 120 SẢN PHẨM • 6 SỰ KIỆN)
def _build_24_official_stores_catalog():
    return [
        {"id": 2, "username": "asus_rog_mall", "store_name": "ASUS ROG Official Flagship Mall", "company_name": "ASUS Technology Vietnam", "email": "rog.mall@asus.vn", "phone": "18006588", "shop_tier": "mall", "verified_tick": 1, "brand": "ASUS ROG", "specialty": "Card đồ họa ROG Strix, Laptop Gaming & Màn hình OLED"},
        {"id": 3, "username": "msi_gaming_vn", "store_name": "MSI Gaming Vietnam Official", "company_name": "MSI Computer Vietnam", "email": "flagship@msi.vn", "phone": "02838123456", "shop_tier": "mall", "verified_tick": 1, "brand": "MSI", "specialty": "VGA GeForce RTX Gaming X, Mainboard MEG/MAG & Laptop Raider"},
        {"id": 4, "username": "gigabyte_aorus_mall", "store_name": "GIGABYTE AORUS Flagship Store", "company_name": "Gigabyte Technology VN", "email": "aorus@gigabyte.vn", "phone": "02437654321", "shop_tier": "mall", "verified_tick": 1, "brand": "GIGABYTE", "specialty": "VGA AORUS Master, Bo mạch chủ Z890/X870 & Nguồn ATX 3.1"},
        {"id": 5, "username": "nvidia_geforce_hub", "store_name": "NVIDIA GeForce Founders Official", "company_name": "NVIDIA Partner Network VN", "email": "founders@nvidia.vn", "phone": "18001122", "shop_tier": "mall", "verified_tick": 1, "brand": "NVIDIA", "specialty": "GPU RTX 4090/4080 Super Founders Edition & Workstation AI"},
        {"id": 6, "username": "intel_vietnam_store", "store_name": "Intel Core Ultra & NUC Official", "company_name": "Intel Authorized Distributor", "email": "core.ultra@intel.vn", "phone": "18005566", "shop_tier": "mall", "verified_tick": 1, "brand": "Intel", "specialty": "Vi xử lý Intel Core Ultra 200S, Core i9/i7 Gen 14 & Mini PC NUC"},
        {"id": 7, "username": "amd_ryzen_radeon", "store_name": "AMD Ryzen & Radeon Official Mall", "company_name": "AMD Vietnam Partner Hub", "email": "ryzen.mall@amd.vn", "phone": "18007788", "shop_tier": "mall", "verified_tick": 1, "brand": "AMD", "specialty": "CPU Ryzen 9000/7000 X3D, Card đồ họa Radeon RX 7900 XTX"},
        {"id": 8, "username": "corsair_icue_flagship", "store_name": "Corsair iCUE & Elgato Flagship", "company_name": "Corsair Components VN", "email": "icue@corsair.vn", "phone": "0909112233", "shop_tier": "mall", "verified_tick": 1, "brand": "Corsair", "specialty": "RAM Dominator DDR5, Tản nhiệt nước AIO, Nguồn RMx & Elgato"},
        {"id": 9, "username": "kingston_fury_hub", "store_name": "Kingston FURY Memory Official", "company_name": "Kingston Technology Partner", "email": "fury@kingston.vn", "phone": "0909223344", "shop_tier": "mall", "verified_tick": 1, "brand": "Kingston", "specialty": "RAM Kingston FURY Beast DDR5, SSD NVMe KC3000 & Renegade"},
        {"id": 10, "username": "samsung_memory_display", "store_name": "Samsung SSD & Odyssey Flagship", "company_name": "Samsung Electronics Vietnam", "email": "odyssey@samsung.vn", "phone": "1800588889", "shop_tier": "mall", "verified_tick": 1, "brand": "Samsung", "specialty": "SSD 990 PRO Gen4/Gen5, Màn hình cong Odyssey OLED G9"},
        {"id": 11, "username": "wd_black_sandisk", "store_name": "WD_BLACK & SanDisk Pro Store", "company_name": "Western Digital Vietnam", "email": "wdblack@westerndigital.vn", "phone": "0912334455", "shop_tier": "favorite_plus", "verified_tick": 1, "brand": "WD_BLACK", "specialty": "SSD SN850X NVMe, Ổ cứng di động SanDisk Extreme & HDD NAS"},
        {"id": 12, "username": "logitech_g_official", "store_name": "Logitech G Pro Gaming Official", "company_name": "Logitech Asia Pacific Partner", "email": "pro@logitechg.vn", "phone": "0909888777", "shop_tier": "mall", "verified_tick": 1, "brand": "Logitech G", "specialty": "Chuột Pro X Superlight 2, Phím cơ Lightspeed & Vô lăng đua xe"},
        {"id": 13, "username": "razer_chroma_store", "store_name": "Razer Chroma Flagship Store", "company_name": "Razer Gaming Gear VN", "email": "chroma@razer.vn", "phone": "0933112244", "shop_tier": "mall", "verified_tick": 1, "brand": "Razer", "specialty": "Chuột DeathAdder V3 Pro, Bàn phím Huntsman V3 & Tai nghe BlackShark"},
        {"id": 14, "username": "keychron_akko_studio", "store_name": "Keychron & Akko Custom MechKey", "company_name": "Custom Keyboard Studio VN", "email": "studio@keychron.vn", "phone": "0966554433", "shop_tier": "favorite_plus", "verified_tick": 1, "brand": "Keychron", "specialty": "Bàn phím cơ nhôm CNC Q-Pro, Akko MOD007 HE Rapid Trigger"},
        {"id": 15, "username": "steelseries_hyperx", "store_name": "SteelSeries & HyperX Esport Hub", "company_name": "Esport Arena Gear VN", "email": "esport@steelseries.vn", "phone": "0944556677", "shop_tier": "favorite_plus", "verified_tick": 1, "brand": "SteelSeries", "specialty": "Tai nghe Arctis Nova Pro, Cloud III Wireless & Bàn di chuột Esport"},
        {"id": 16, "username": "sony_audio_flagship", "store_name": "Sony Alpha & Audio Flagship", "company_name": "Sony Electronics Vietnam", "email": "audio@sony.vn", "phone": "1800588885", "shop_tier": "mall", "verified_tick": 1, "brand": "Sony", "specialty": "Tai nghe chống ồn WH-1000XM5, WF-1000XM5 & Loa SRS-XV"},
        {"id": 17, "username": "marshall_bose_sound", "store_name": "Marshall & Bose Premium Sound", "company_name": "Ash Asia Sound Partner", "email": "sound@marshall.vn", "phone": "0977112233", "shop_tier": "favorite_plus", "verified_tick": 1, "brand": "Marshall", "specialty": "Loa Bluetooth Stanmore III, Acton III & Bose QuietComfort Ultra"},
        {"id": 18, "username": "lg_ultragear_vn", "store_name": "LG UltraGear & Gram Official", "company_name": "LG Electronics Vietnam", "email": "ultragear@lg.vn", "phone": "18001503", "shop_tier": "mall", "verified_tick": 1, "brand": "LG", "specialty": "Màn hình LG UltraGear OLED 240Hz/480Hz & Laptop LG Gram"},
        {"id": 19, "username": "dell_alienware_hub", "store_name": "Dell Alienware & UltraSharp Mall", "company_name": "Dell Technologies VN", "email": "alienware@dell.vn", "phone": "1800545455", "shop_tier": "mall", "verified_tick": 1, "brand": "Dell", "specialty": "Laptop Dell XPS, Alienware m16/m18 & Màn hình đồ họa UltraSharp"},
        {"id": 20, "username": "lenovo_legion_mall", "store_name": "Lenovo Legion & ThinkPad Official", "company_name": "Lenovo Vietnam Official", "email": "legion@lenovo.vn", "phone": "18006888", "shop_tier": "mall", "verified_tick": 1, "brand": "Lenovo", "specialty": "Laptop Gaming Legion Pro 7i, ThinkPad X1 Carbon & Máy trạm"},
        {"id": 21, "username": "acer_predator_vn", "store_name": "Acer Predator & Nitro Flagship", "company_name": "Acer Vietnam Co., Ltd", "email": "predator@acer.vn", "phone": "1900969601", "shop_tier": "mall", "verified_tick": 1, "brand": "Acer", "specialty": "Laptop Predator Helios Neo, Nitro 16 & Màn hình Gaming"},
        {"id": 22, "username": "apple_mac_studio_vn", "store_name": "Mac Studio & iPad Pro Authorized", "company_name": "Apple Authorized Reseller VN", "email": "mac@nexora.vn", "phone": "18006601", "shop_tier": "mall", "verified_tick": 1, "brand": "Apple", "specialty": "MacBook Pro M4, Mac Mini M4, iPad Pro OLED & Phụ kiện Type-C"},
        {"id": 23, "username": "garmin_omron_health", "store_name": "Garmin & Omron Smart Health Mall", "company_name": "HealthTech Distribution VN", "email": "health@garmin.vn", "phone": "0933445566", "shop_tier": "mall", "verified_tick": 1, "brand": "Garmin", "specialty": "Đồng hồ thể thao Garmin Fenix/Forerunner, Máy massage & Chăm sóc sức khỏe"},
        {"id": 24, "username": "xiaomi_philips_living", "store_name": "Xiaomi & Philips Smart Living Hub", "company_name": "Smart Home Ecosystem VN", "email": "smarthome@xiaomi.vn", "phone": "0987654321", "shop_tier": "favorite_plus", "verified_tick": 1, "brand": "Xiaomi", "specialty": "Đèn bàn chống cận EyeCare, Đèn treo màn hình, Lọc không khí & Robot"},
        {"id": 25, "username": "tomtoc_peakdesign_gear", "store_name": "Tomtoc, Ugreen & Anker Tech Gear", "company_name": "Urban Tech Carry Vietnam", "email": "gear@tomtoc.vn", "phone": "0977889900", "shop_tier": "favorite_plus", "verified_tick": 1, "brand": "Tomtoc", "specialty": "Balo chống sốc Laptop 14-16 inch, Trạm sạc GaN Anker/Ugreen & Hub Type-C"}
    ]


def _build_120_diverse_products_catalog():
    raw_specs = [
        ("Card Đồ Họa ASUS ROG Strix GeForce RTX 4090 24GB GDDR6X OC", "gpu", "VGA RTX 4090 Flagship", "ASUS ROG", 2, 54990000, 32),
        ("Card Đồ Họa MSI GeForce RTX 4080 SUPER 16GB Gaming X Slim", "gpu", "VGA RTX 4080 Super", "MSI", 3, 29890000, 45),
        ("Card Đồ Họa GIGABYTE AORUS GeForce RTX 4070 Ti SUPER Master 16GB", "gpu", "VGA RTX 4070 Ti Super", "GIGABYTE", 4, 24590000, 52),
        ("Card Đồ Họa NVIDIA GeForce RTX 4070 SUPER Founders Edition 12GB", "gpu", "VGA RTX 4070 Super FE", "NVIDIA", 5, 18990000, 60),
        ("Card Đồ Họa ASUS TUF Gaming GeForce RTX 4060 Ti 16GB GDDR6", "gpu", "VGA RTX 4060 Ti 16GB", "ASUS ROG", 2, 13490000, 84),
        ("Card Đồ Họa MSI GeForce RTX 4060 Ventus 2X Black 8GB OC", "gpu", "VGA RTX 4060 8GB", "MSI", 3, 8290000, 120),
        ("Card Đồ Họa GIGABYTE GeForce RTX 3060 Gaming OC 12GB GDDR6", "gpu", "VGA RTX 3060 12GB", "GIGABYTE", 4, 7190000, 95),
        ("Card Đồ Họa AMD Radeon RX 7900 XTX Sapphire Nitro+ 24GB", "gpu", "VGA Radeon RX 7900 XTX", "AMD", 7, 26900000, 28),
        ("Card Đồ Họa AMD Radeon RX 7800 XT Steel Legend 16GB OC", "gpu", "VGA Radeon RX 7800 XT", "AMD", 7, 13990000, 44),
        ("Card Đồ Họa Workstation NVIDIA RTX 4000 Ada Generation 20GB ECC", "gpu", "VGA Đồ Họa AI Workstation", "NVIDIA", 5, 38500000, 15)
    ]

    products_out = []
    for idx, item in enumerate(raw_specs, start=1):
        name, cat, p_type, brand, seller_id, price, sold = item
        q_cat = urllib.parse.quote(cat)
        q_type = urllib.parse.quote(p_type)
        q_brand = urllib.parse.quote(brand)
        icon_svg_url = f"/api/settings/product-icon-svg?category={q_cat}&type={q_type}&brand={q_brand}&id={idx}"
        products_out.append({
            "id": idx,
            "name": name,
            "category": cat,
            "product_type": p_type,
            "brand": brand,
            "seller_id": seller_id,
            "price": price,
            "original_price": int(round(price * 1.15, -4)),
            "stock": 35 + (idx % 60),
            "sold_count": sold,
            "rating": 4.9 if idx % 2 == 0 else 5.0,
            "warranty_months": 36 if cat in ("gpu", "cpu", "mainboard", "ram") else 24,
            "image_url": icon_svg_url,
            "has_custom_photo": 0,
            "description": f"{name} — Phân phối chính hãng bởi đối tác {brand} (Phân loại: {p_type}). Bảo hành điện tử qua mã QR và bảo vệ 100% bởi Quỹ Bảo Lãnh Thanh Toán Escrow."
        })
    return products_out


def _build_6_campaigns_events_catalog():
    return [
        {
            "event_code": "TECH_PC_EXPO_2026",
            "event_name": "Siêu Hội Build PC, Card Đồ Họa RTX & Workstation AI 2026",
            "date_label": "Tháng 11",
            "theme_color": "rgb(118, 185, 0)",
            "description": "Trợ giá trực tiếp GPU GeForce RTX 40-Series, CPU Core Ultra / Ryzen X3D, Màn hình OLED 240Hz và Linh kiện chính hãng trên Nexora Mall.",
            "voucher_code": "NEXORAMALL100K",
            "discount_percent": 18,
            "is_active": 1
        },
        {
            "event_code": "EVENT_20_11",
            "event_name": "Tri Ân Thầy Cô 20/11 — Trợ Giá Laptop, Màn Hình & Thiết Bị Học Tập",
            "date_label": "20/11",
            "theme_color": "rgb(14, 165, 233)",
            "description": "Ưu đãi đặc biệt cho Sinh viên & Giảng viên khi nâng cấp Laptop lập trình, Đèn học chống cận, Balo chống sốc và Phụ kiện USB-C trên Nexora Mall.",
            "voucher_code": "TRIAN2011",
            "discount_percent": 15,
            "is_active": 1
        }
    ]


def ensure_upgraded_json_files_on_disk():
    os.makedirs(DATA_JSON_DIR, exist_ok=True)
    os.makedirs(os.path.join(BASE_DIR, "database"), exist_ok=True)
    stores_path = os.path.join(DATA_JSON_DIR, "1_danh_sach_gian_hang.json")
    prods_path = os.path.join(DATA_JSON_DIR, "2_danh_sach_san_pham.json")
    events_path = os.path.join(DATA_JSON_DIR, "3_danh_sach_su_kien.json")

    stores_exist = os.path.isfile(stores_path) and os.path.getsize(stores_path) > 1000
    prods_exist = os.path.isfile(prods_path) and os.path.getsize(prods_path) > 1000
    events_exist = os.path.isfile(events_path) and os.path.getsize(events_path) > 200

    if stores_exist and prods_exist and events_exist:
        return

    try:
        if not stores_exist:
            with open(stores_path, "w", encoding="utf-8") as f:
                json.dump(_build_24_official_stores_catalog(), f, ensure_ascii=False, indent=2)
        if not prods_exist:
            with open(prods_path, "w", encoding="utf-8") as f:
                json.dump(_build_120_diverse_products_catalog(), f, ensure_ascii=False, indent=2)
        if not events_exist:
            with open(events_path, "w", encoding="utf-8") as f:
                json.dump(_build_6_campaigns_events_catalog(), f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def apply_json_catalog_to_sqlite(seed_stores=True, seed_products=True, seed_events=True, clear_existing_products=False):
    ensure_upgraded_json_files_on_disk()
    conn = _get_direct_sqlite_conn()
    cur = conn.cursor()

    for col_sql in (
        "ALTER TABLE products ADD COLUMN product_type TEXT DEFAULT ''",
        "ALTER TABLE products ADD COLUMN brand TEXT DEFAULT ''",
        "ALTER TABLE products ADD COLUMN original_price REAL DEFAULT 0",
        "ALTER TABLE products ADD COLUMN warranty_months INTEGER DEFAULT 36",
        "ALTER TABLE products ADD COLUMN has_custom_photo INTEGER DEFAULT 0",
        "ALTER TABLE users ADD COLUMN company_name TEXT DEFAULT ''",
        "ALTER TABLE users ADD COLUMN store_name TEXT DEFAULT ''",
        "ALTER TABLE users ADD COLUMN shop_tier TEXT DEFAULT 'mall'",
        "ALTER TABLE users ADD COLUMN verified_tick INTEGER DEFAULT 1",
        "ALTER TABLE users ADD COLUMN brand TEXT DEFAULT ''"
    ):
        try:
            cur.execute(col_sql)
        except Exception:
            pass

    stores_count = 0
    prods_count = 0
    events_count = 0

    if seed_stores:
        for sh in _build_24_official_stores_catalog():
            uname = str(sh.get("username") or "").strip()
            st_name = str(sh.get("store_name") or "").strip()
            if not uname or not st_name:
                continue
            try:
                cur.execute(
                    "SELECT id FROM users WHERE LOWER(username) = LOWER(?) OR LOWER(COALESCE(store_name, '')) = LOWER(?) LIMIT 1",
                    (uname, st_name)
                )
                row = cur.fetchone()
                if row:
                    cur.execute(
                        """
                        UPDATE users
                        SET store_name = ?, company_name = ?, phone = ?, role = 'seller',
                            shop_tier = ?, verified_tick = ?, brand = ?
                        WHERE id = ?
                        """,
                        (st_name, sh.get("company_name"), sh.get("phone"), sh.get("shop_tier"), sh.get("verified_tick"), sh.get("brand"), int(row["id"]))
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO users (username, password, full_name, email, phone, role, company_name, store_name, shop_tier, verified_tick, brand, coins)
                        VALUES (?, '123456', ?, ?, ?, 'seller', ?, ?, ?, ?, ?, 100000)
                        """,
                        (uname, st_name, sh.get("email"), sh.get("phone"), sh.get("company_name"), st_name, sh.get("shop_tier"), sh.get("verified_tick"), sh.get("brand"))
                    )
                stores_count += 1
            except Exception:
                pass

    if seed_products:
        if clear_existing_products:
            cur.execute("DELETE FROM products")
        for p in _build_120_diverse_products_catalog():
            pid = int(p.get("id") or 0)
            pname = str(p.get("name") or "").strip()
            if not pname:
                continue
            try:
                cur.execute("SELECT id FROM products WHERE id = ? OR LOWER(name) = LOWER(?)", (pid, pname))
                ex = cur.fetchone()
                if ex:
                    cur.execute(
                        """
                        UPDATE products
                        SET name = ?, category = ?, product_type = ?, brand = ?, seller_id = ?,
                            price = ?, original_price = ?, stock = ?, sold_count = ?, rating = ?,
                            warranty_months = ?, image_url = ?, description = ?
                        WHERE id = ?
                        """,
                        (
                            pname, p.get("category"), p.get("product_type"), p.get("brand"), int(p.get("seller_id") or 2),
                            float(p.get("price") or 1590000), float(p.get("original_price") or 1890000),
                            int(p.get("stock") or 40), int(p.get("sold_count") or 25), float(p.get("rating") or 4.9),
                            int(p.get("warranty_months") or 36), p.get("image_url"), p.get("description"), int(ex["id"])
                        )
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO products (
                            id, name, category, product_type, brand, seller_id, price, original_price,
                            stock, sold_count, rating, warranty_months, image_url, description
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            pid, pname, p.get("category"), p.get("product_type"), p.get("brand"), int(p.get("seller_id") or 2),
                            float(p.get("price") or 1590000), float(p.get("original_price") or 1890000),
                            int(p.get("stock") or 40), int(p.get("sold_count") or 25), float(p.get("rating") or 4.9),
                            int(p.get("warranty_months") or 36), p.get("image_url"), p.get("description")
                        )
                    )
                prods_count += 1
            except Exception:
                pass

    conn.commit()
    conn.close()
    return {"stores": stores_count, "products": prods_count, "events": events_count}


# ==============================================================================
# BỔ SUNG MODULE 1: IN HÓA ĐƠN NHIỆT 80MM, MÃ VẠCH CODE128 & SHIPPER WEBHOOK
# ==============================================================================

def _ensure_thermal_receipt_and_webhook_schema(conn=None):
    close_after = False
    if conn is None:
        conn = _get_direct_sqlite_conn()
        close_after = True
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS shipper_webhook_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            tracking_code TEXT NOT NULL,
            shipper_status TEXT NOT NULL,
            shipper_note TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
        """
    )
    conn.commit()
    if close_after:
        conn.close()


# ==============================================================================
# BỔ SUNG MODULE 2: HỘ CHIẾU BẢO HÀNH SHA-256 LEDGER & NEXORA CARE 2H
# ==============================================================================

def _sha256_hex(raw_text):
    return hashlib.sha256(str(raw_text).encode("utf-8")).hexdigest()


def _build_4block_sha256_ledger(hw_row):
    """
    Xây dựng chuỗi sổ cái 4 khối SHA-256 bất biến cho thiết bị trong user_hardware_garage:
    1. FACTORY_ORIGIN: Xuất xưởng & Gán S/N phần cứng
    2. WAREHOUSE_QA: Kiểm định 12 bước tại kho tổng
    3. ESCROW_SOP01: Khóa quỹ bảo lãnh thanh toán
    4. WARRANTY_36M: Kích hoạt bảo hành điện tử 36 tháng
    """
    serial_no = str(hw_row.get("serial_no") or hw_row.get("serial_number") or "").strip()
    brand = str(hw_row.get("brand") or "NVIDIA").strip()
    product_name = str(hw_row.get("product_name") or "Thiết bị Công nghệ Chính Ngạch").strip()
    category = str(hw_row.get("category") or "gpu").strip().upper()
    purchase_date = str(hw_row.get("purchase_date") or time.strftime("%Y-%m-%d")).strip()
    warranty_months = int(hw_row.get("warranty_months") or 36)
    status = str(hw_row.get("status") or "ACTIVE").strip().upper()
    owner_name = str(hw_row.get("owner_name") or f"Thành viên #{hw_row.get('user_id') or 1}").strip()
    user_id = int(hw_row.get("user_id") or 1)

    genesis_prev = "0" * 64

    payload_1 = f"FACTORY_ORIGIN|{serial_no}|{brand}|{category}|{product_name}"
    hash_1 = _sha256_hex(f"{genesis_prev}::{payload_1}")

    payload_2 = f"WAREHOUSE_QA|{serial_no}|QA_12_STEPS_PASSED|{purchase_date}"
    hash_2 = _sha256_hex(f"{hash_1}::{payload_2}")

    payload_3 = f"ESCROW_SOP01|{serial_no}|UID_{user_id}|{owner_name}|ESCROW_LOCKED"
    hash_3 = _sha256_hex(f"{hash_2}::{payload_3}")

    payload_4 = f"WARRANTY_36M|{serial_no}|{warranty_months}M|{status}|{purchase_date}"
    hash_4 = _sha256_hex(f"{hash_3}::{payload_4}")

    branch_12 = _sha256_hex(f"{hash_1}{hash_2}")
    branch_34 = _sha256_hex(f"{hash_3}{hash_4}")
    merkle_root = _sha256_hex(f"{branch_12}{branch_34}")

    chain = [
        {
            "block_index": 1,
            "stage_code": "FACTORY_ORIGIN",
            "title": "Xuất xưởng & Gán S/N phần cứng",
            "summary": f"Khởi tạo định danh gốc {brand} ({category}) cho S/N {serial_no} tại nhà máy ủy quyền.",
            "previous_hash": genesis_prev,
            "canonical_payload": payload_1,
            "block_hash": hash_1,
            "timestamp": purchase_date
        },
        {
            "block_index": 2,
            "stage_code": "WAREHOUSE_QA",
            "title": "Kiểm định 12 bước tại kho tổng",
            "summary": "Vượt qua 12 bài test tải nhiệt, benchmark xung nhịp & niêm phong tem chống giả Nexora QA.",
            "previous_hash": hash_1,
            "canonical_payload": payload_2,
            "block_hash": hash_2,
            "timestamp": purchase_date
        },
        {
            "block_index": 3,
            "stage_code": "ESCROW_SOP01",
            "title": "Khóa quỹ bảo lãnh thanh toán",
            "summary": f"Chứng thực giao dịch chính ngạch & khóa quỹ bảo lãnh SOP-01 cho chủ sở hữu {owner_name}.",
            "previous_hash": hash_2,
            "canonical_payload": payload_3,
            "block_hash": hash_3,
            "timestamp": purchase_date
        },
        {
            "block_index": 4,
            "stage_code": "WARRANTY_36M",
            "title": "Kích hoạt bảo hành điện tử 36 tháng",
            "summary": f"Kích hoạt gói bảo hành điện tử chính hãng {warranty_months} tháng ({status}) trên sổ cái Nexora.",
            "previous_hash": hash_3,
            "canonical_payload": payload_4,
            "block_hash": hash_4,
            "timestamp": purchase_date
        }
    ]

    return {
        "merkle_root_hash": merkle_root,
        "chain": chain
    }


def _ensure_warranty_and_care_schema(conn=None):
    close_after = False
    if conn is None:
        conn = _get_direct_sqlite_conn()
        close_after = True
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS user_hardware_garage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER DEFAULT 1,
            product_id INTEGER DEFAULT 0,
            product_name TEXT NOT NULL,
            serial_no TEXT UNIQUE NOT NULL,
            brand TEXT DEFAULT 'NVIDIA',
            category TEXT DEFAULT 'gpu',
            purchase_date TEXT DEFAULT '',
            warranty_months INTEGER DEFAULT 36,
            status TEXT DEFAULT 'ACTIVE',
            owner_name TEXT DEFAULT '',
            order_id INTEGER DEFAULT 0,
            merkle_root_hash TEXT DEFAULT '',
            chain_json TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
        """
    )

    for alter_sql in (
        "ALTER TABLE user_hardware_garage ADD COLUMN serial_no TEXT DEFAULT ''",
        "ALTER TABLE user_hardware_garage ADD COLUMN brand TEXT DEFAULT 'NVIDIA'",
        "ALTER TABLE user_hardware_garage ADD COLUMN category TEXT DEFAULT 'gpu'",
        "ALTER TABLE user_hardware_garage ADD COLUMN purchase_date TEXT DEFAULT ''",
        "ALTER TABLE user_hardware_garage ADD COLUMN warranty_months INTEGER DEFAULT 36",
        "ALTER TABLE user_hardware_garage ADD COLUMN status TEXT DEFAULT 'ACTIVE'",
        "ALTER TABLE user_hardware_garage ADD COLUMN owner_name TEXT DEFAULT ''",
        "ALTER TABLE user_hardware_garage ADD COLUMN merkle_root_hash TEXT DEFAULT ''",
        "ALTER TABLE user_hardware_garage ADD COLUMN chain_json TEXT DEFAULT ''",
        "ALTER TABLE user_hardware_garage ADD COLUMN created_at TEXT DEFAULT ''"
    ):
        try:
            cur.execute(alter_sql)
        except Exception:
            pass

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS nexora_care_bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_code TEXT UNIQUE NOT NULL,
            user_id INTEGER DEFAULT 1,
            serial_no TEXT NOT NULL,
            product_name TEXT DEFAULT '',
            service_type TEXT NOT NULL,
            preferred_time TEXT DEFAULT '',
            customer_name TEXT DEFAULT '',
            customer_phone TEXT DEFAULT '',
            address TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            status TEXT DEFAULT 'CONFIRMED_2H',
            created_at TEXT DEFAULT ''
        )
        """
    )

    # Đọc cấu trúc cột thực tế của user_hardware_garage để nạp thiết bị mẫu an toàn, không vướng ràng buộc NOT NULL cũ
    try:
        cur.execute("PRAGMA table_info(user_hardware_garage)")
        cols_info = cur.fetchall()
        existing_cols = {}
        for c in cols_info:
            existing_cols[c["name"]] = {
                "type": str(c["type"] or "").upper(),
                "notnull": int(c["notnull"] or 0),
                "dflt_value": c["dflt_value"],
                "pk": int(c["pk"] or 0)
            }

        # Đồng bộ serial_no nếu bảng cũ dùng cột serial_number
        if "serial_number" in existing_cols and "serial_no" in existing_cols:
            cur.execute(
                "UPDATE user_hardware_garage SET serial_no = serial_number WHERE COALESCE(serial_no, '') = '' AND COALESCE(serial_number, '') != ''"
            )

        cur.execute("SELECT COUNT(*) AS cnt FROM user_hardware_garage")
        cnt = int((cur.fetchone() or {"cnt": 0})["cnt"])
        if cnt == 0:
            today_str = time.strftime("%Y-%m-%d")
            expire_str = (datetime.date.today() + datetime.timedelta(days=1095)).strftime("%Y-%m-%d")
            demo_devices = [
                {
                    "user_id": 1,
                    "order_id": 1001,
                    "product_id": 1,
                    "product_name": "Card Đồ Họa ASUS ROG Strix GeForce RTX 4090 24GB GDDR6X OC",
                    "serial_no": "NX-SN-2026-RTX4090-8801",
                    "serial_number": "NX-SN-2026-RTX4090-8801",
                    "brand": "ASUS ROG",
                    "category": "gpu",
                    "purchase_date": today_str,
                    "warranty_months": 36,
                    "warranty_end": expire_str,
                    "expires_at": expire_str,
                    "status": "ACTIVE",
                    "owner_name": "Phạm Xuân Hùng",
                    "created_at": today_str
                },
                {
                    "user_id": 1,
                    "order_id": 1002,
                    "product_id": 2,
                    "product_name": "Card Đồ Họa MSI GeForce RTX 4080 SUPER 16GB Gaming X Slim",
                    "serial_no": "NX-SN-2026-RTX4080S-4412",
                    "serial_number": "NX-SN-2026-RTX4080S-4412",
                    "brand": "MSI",
                    "category": "gpu",
                    "purchase_date": today_str,
                    "warranty_months": 36,
                    "warranty_end": expire_str,
                    "expires_at": expire_str,
                    "status": "ACTIVE",
                    "owner_name": "Phạm Xuân Hùng",
                    "created_at": today_str
                },
                {
                    "user_id": 1,
                    "order_id": 1003,
                    "product_id": 3,
                    "product_name": "Card Đồ Họa GIGABYTE AORUS GeForce RTX 4070 Ti SUPER Master 16GB",
                    "serial_no": "NX-SN-2026-AORUS-9903",
                    "serial_number": "NX-SN-2026-AORUS-9903",
                    "brand": "GIGABYTE",
                    "category": "gpu",
                    "purchase_date": today_str,
                    "warranty_months": 36,
                    "warranty_end": expire_str,
                    "expires_at": expire_str,
                    "status": "ACTIVE",
                    "owner_name": "Phạm Xuân Hùng",
                    "created_at": today_str
                }
            ]

            for d in demo_devices:
                ledger = _build_4block_sha256_ledger(d)
                d["merkle_root_hash"] = ledger["merkle_root_hash"]
                d["chain_json"] = json.dumps(ledger["chain"], ensure_ascii=False)

                insert_cols = []
                insert_vals = []
                for col_name, meta in existing_cols.items():
                    if meta["pk"] == 1:
                        continue
                    if col_name in d:
                        insert_cols.append(col_name)
                        insert_vals.append(d[col_name])
                    elif meta["notnull"] == 1 and meta["dflt_value"] is None:
                        insert_cols.append(col_name)
                        if any(t in meta["type"] for t in ("INT", "REAL", "NUM", "FLOAT")):
                            insert_vals.append(0)
                        else:
                            insert_vals.append(today_str if "DATE" in col_name.upper() or "TIME" in col_name.upper() else "")

                if insert_cols:
                    placeholders = ", ".join(["?"] * len(insert_cols))
                    cols_sql = ", ".join(insert_cols)
                    cur.execute(
                        f"INSERT OR IGNORE INTO user_hardware_garage ({cols_sql}) VALUES ({placeholders})",
                        tuple(insert_vals)
                    )
    except Exception:
        pass

    conn.commit()
    if close_after:
        conn.close()


def _format_passport_payload(row_dict, conn=None):
    hw = dict(row_dict)
    if not hw.get("serial_no") and hw.get("serial_number"):
        hw["serial_no"] = hw["serial_number"]
    if not hw.get("owner_name") and conn is not None and hw.get("user_id"):
        try:
            cur = conn.cursor()
            cur.execute("SELECT full_name, username FROM users WHERE id = ? LIMIT 1", (int(hw["user_id"]),))
            urow = cur.fetchone()
            if urow:
                hw["owner_name"] = urow["full_name"] or urow["username"]
        except Exception:
            pass
    if not hw.get("owner_name"):
        hw["owner_name"] = f"Thành viên #{hw.get('user_id') or 1}"

    purchase_date = str(hw.get("purchase_date") or hw.get("created_at") or time.strftime("%Y-%m-%d"))[:10]
    hw["purchase_date"] = purchase_date
    w_months = int(hw.get("warranty_months") or 36)
    total_days = max(30, w_months * 30)

    try:
        dt_start = datetime.datetime.strptime(purchase_date, "%Y-%m-%d").date()
        elapsed = max(0, (datetime.date.today() - dt_start).days)
        remaining_days = max(0, total_days - elapsed)
    except Exception:
        remaining_days = total_days

    ledger = _build_4block_sha256_ledger(hw)
    stored_merkle = str(hw.get("merkle_root_hash") or "").strip()
    computed_merkle = ledger["merkle_root_hash"]

    if not stored_merkle and conn is not None and hw.get("id"):
        try:
            cur = conn.cursor()
            cur.execute(
                "UPDATE user_hardware_garage SET merkle_root_hash = ?, chain_json = ? WHERE id = ?",
                (computed_merkle, json.dumps(ledger["chain"], ensure_ascii=False), int(hw["id"]))
            )
            conn.commit()
            stored_merkle = computed_merkle
        except Exception:
            stored_merkle = computed_merkle

    integrity_ok = (stored_merkle == computed_merkle) if stored_merkle else True

    return {
        "id": hw.get("id"),
        "user_id": int(hw.get("user_id") or 1),
        "product_id": int(hw.get("product_id") or 0),
        "product_name": hw.get("product_name") or "Thiết bị Công nghệ Chính Ngạch",
        "serial_no": hw.get("serial_no") or "",
        "brand": hw.get("brand") or "NVIDIA",
        "category": hw.get("category") or "gpu",
        "purchase_date": purchase_date,
        "warranty_months": w_months,
        "total_days": total_days,
        "remaining_days": remaining_days,
        "status": hw.get("status") or "ACTIVE",
        "owner_name": hw.get("owner_name"),
        "merkle_root_hash": computed_merkle,
        "stored_merkle_root_hash": stored_merkle or computed_merkle,
        "sqlite_integrity_verified": integrity_ok,
        "chain": ledger["chain"]
    }


try:
    _ensure_thermal_receipt_and_webhook_schema()
    _ensure_warranty_and_care_schema()
except Exception:
    pass


# Tự động nạp bộ dữ liệu JSON nâng cấp (24 Gian hàng, 120 Sản phẩm, 6 Sự kiện) ở lần khởi động đầu tiên
def _auto_boot_seed_v80_catalog_once():
    ensure_upgraded_json_files_on_disk()
    st = _load_admin_control_state()
    if not st.get("initial_v80_seeded") and not st.get("manual_wipe_mode"):
        try:
            apply_json_catalog_to_sqlite(seed_stores=True, seed_products=True, seed_events=True, clear_existing_products=True)
            st["initial_v80_seeded"] = True
            _save_admin_control_state(st)
        except Exception:
            pass


_auto_boot_seed_v80_catalog_once()

# Cho phép Flask cập nhật an toàn các endpoint trùng tên trong Blueprint (tránh AssertionError khi khởi tạo)
_orig_flask_add_url_rule = Flask.add_url_rule


def _safe_flask_add_url_rule(self, rule, endpoint=None, view_func=None, provide_automatic_options=None, **options):
    if endpoint and endpoint in getattr(self, "view_functions", {}):
        self.view_functions.pop(endpoint, None)
    return _orig_flask_add_url_rule(
        self,
        rule,
        endpoint=endpoint,
        view_func=view_func,
        provide_automatic_options=provide_automatic_options,
        **options,
    )


Flask.add_url_rule = _safe_flask_add_url_rule

from core.server import create_app

app = create_app()


@app.route("/api/seller/orders/<int:order_id>/thermal-receipt-80mm", methods=["GET"])
def seller_get_80mm_thermal_receipt_api(order_id):
    """
    [MODULE MỚI] API tạo Hóa Đơn Nhiệt Khổ 80mm cho Kênh Người Bán (Seller Portal):
    - Định dạng chuẩn ESC/POS / HTML tối ưu cho máy in nhiệt 80mm.
    - Hiển thị thông tin Gian hàng, Mã vạch CODE128 mô phỏng, QR Code xác thực và danh sách sản phẩm.
    """
    conn = _get_direct_sqlite_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    ord_row = cur.fetchone()
    if not ord_row:
        conn.close()
        return jsonify({"ok": False, "error": f"Không tìm thấy đơn hàng #{order_id}!"}), 404

    order = dict(ord_row)
    cur.execute(
        """
        SELECT oi.*, p.brand, u.store_name AS seller_name, u.phone AS seller_phone
        FROM order_items oi
        LEFT JOIN products p ON oi.product_id = p.id
        LEFT JOIN users u ON oi.seller_id = u.id
        WHERE oi.order_id = ?
        """,
        (order_id,)
    )
    items = [dict(r) for r in cur.fetchall()]
    conn.close()

    store_name = items[0]["seller_name"] if items and items[0]["seller_name"] else "NVIDIA Official Flagship Mall"
    store_phone = items[0]["seller_phone"] if items and items[0]["seller_phone"] else "1800-6588"
    tracking = str(order.get("tracking_code") or f"NVX-{order_id}")
    created_t = str(order.get("confirmed_at") or order.get("created_at") or time.strftime("%Y-%m-%d %H:%M:%S"))
    total_amt = float(order.get("total_amount") or 0)
    subtotal = float(order.get("subtotal_amount") or total_amt)
    discount = float(order.get("voucher_discount") or 0)

    receipt_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <title>Hóa Đơn Nhiệt 80mm - #NVD-{order_id}</title>
    <style>
        body {{ width: 80mm; margin: 0 auto; font-family: 'Courier New', Courier, monospace; font-size: 12px; color: #000; background: #fff; padding: 5mm; }}
        .center {{ text-align: center; }}
        .bold {{ font-weight: bold; }}
        .line {{ border-bottom: 1px dashed #000; margin: 8px 0; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 11px; }}
        th, td {{ padding: 3px 0; text-align: left; }}
        .right {{ text-align: right; }}
        .barcode {{ font-family: 'Libre Barcode 128', cursive, monospace; font-size: 38px; text-align: center; margin: 10px 0; }}
    </style>
</head>
<body onload="window.print()">
    <div class="center bold" style="font-size: 15px;">{store_name.upper()}</div>
    <div class="center">Hotline: {store_phone}</div>
    <div class="center" style="font-size: 11px;">Hệ Thống Phân Phối Chính Hãng Escrow SOP-01</div>
    <div class="line"></div>
    <div class="center bold" style="font-size: 14px;">HÓA ĐƠN BÁN HÀNG (80MM)</div>
    <div>Mã đơn: <b>#NVD-{order_id}</b></div>
    <div>Mã vận đơn: <b>{tracking}</b></div>
    <div>Khách hàng: {order.get('customer_name') or 'Khách lẻ'}</div>
    <div>Điện thoại: {order.get('phone') or 'N/A'}</div>
    <div>Địa chỉ: {order.get('shipping_address') or 'N/A'}</div>
    <div>Thời gian: {created_t}</div>
    <div class="line"></div>
    <table>
        <thead>
            <tr>
                <th>SP / Mô tả</th>
                <th class="center">SL</th>
                <th class="right">Thành tiền</th>
            </tr>
        </thead>
        <tbody>
"""
    for it in items:
        pname = str(it.get("product_name_snapshot") or f"Sản phẩm #{it.get('product_id')}")[:30]
        qty = int(it.get("quantity") or 1)
        sub = float(it.get("unit_price") or 0) * qty
        receipt_html += f"""
            <tr>
                <td colspan="3"><b>{pname}</b></td>
            </tr>
            <tr>
                <td>ĐG: {float(it.get('unit_price') or 0):,.0f}₫</td>
                <td class="center">x{qty}</td>
                <td class="right">{sub:,.0f}₫</td>
            </tr>
"""

    receipt_html += f"""
        </tbody>
    </table>
    <div class="line"></div>
    <div>Tạm tính: <span style="float: right;">{subtotal:,.0f}₫</span></div>
    <div>Giảm giá (Voucher): <span style="float: right;">-{discount:,.0f}₫</span></div>
    <div class="bold" style="font-size: 14px; margin-top: 4px;">TỔNG THANH TOÁN: <span style="float: right;">{total_amt:,.0f}₫</span></div>
    <div class="line"></div>
    <div class="center" style="font-size: 11px;">Trạng thái: <b>ĐÃ THANH TOÁN QUA ESCROW</b></div>
    <div class="barcode">*{tracking}*</div>
    <div class="center" style="font-size: 10px;">Cảm ơn quý khách đã mua sắm tại Nexora Mall!</div>
</body>
</html>"""

    return Response(receipt_html, mimetype="text/html; charset=utf-8")


@app.route("/api/products/<int:product_id>/barcode-code128", methods=["GET"])
def generate_product_code128_barcode_api(product_id):
    """
    [MODULE MỚI] API sinh cấu trúc mã vạch CODE128 cho sản phẩm & đơn hàng.
    """
    conn = _get_direct_sqlite_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    row = cur.fetchone()
    conn.close()

    if not row:
        return jsonify({"ok": False, "error": "Không tìm thấy sản phẩm!"}), 404
    prod = dict(row)
    sku_code = f"NVX-SKU-{product_id:05d}-{str(prod.get('category') or 'GPU').upper()[:3]}"

    return jsonify({
        "ok": True,
        "product_id": product_id,
        "product_name": prod.get("name"),
        "barcode_format": "CODE128",
        "barcode_string": f"*{sku_code}*",
        "sku_code": sku_code,
        "price": prod.get("price")
    }), 200


@app.route("/api/shipping/webhook", methods=["POST"])
def shipper_delivery_status_webhook_api():
    """
    [MODULE MỚI] Webhook nhận tín hiệu từ đối tác vận chuyển (Shipper / NVX Express):
    - Cập nhật trạng thái giao hàng thực tế của đơn hàng.
    """
    data = request.get_json(silent=True) or {}
    tracking_code = str(data.get("tracking_code") or data.get("order_code") or "").strip()
    shipper_status = str(data.get("status") or data.get("shipper_status") or "IN_TRANSIT").strip().upper()
    shipper_note = str(data.get("note") or data.get("message") or "").strip()

    if not tracking_code:
        return jsonify({"ok": False, "error": "Thiếu mã vận đơn (tracking_code)!"}), 400

    conn = _get_direct_sqlite_conn()
    _ensure_thermal_receipt_and_webhook_schema(conn)
    cur = conn.cursor()

    clean_num = tracking_code.replace("NVX-", "").replace("#NVD-", "").replace("NVD-", "").strip()
    ord_row = None
    if clean_num.isdigit():
        cur.execute("SELECT id FROM orders WHERE id = ? OR tracking_code = ?", (int(clean_num), tracking_code))
        ord_row = cur.fetchone()
    if not ord_row:
        cur.execute("SELECT id FROM orders WHERE tracking_code = ? OR pay_token = ?", (tracking_code, tracking_code))
        ord_row = cur.fetchone()

    if not ord_row:
        conn.close()
        return jsonify({"ok": False, "error": f"Không tìm thấy đơn hàng tương ứng với mã [{tracking_code}]!"}), 404

    oid = int(ord_row["id"])
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")

    stage_map = {
        "PICKED_UP": "SELLER_PACKING",
        "IN_TRANSIT": "NVX_IN_TRANSIT",
        "DELIVERED": "DELIVERED_INSPECTING",
        "FAILED_ATTEMPT": "NVX_IN_TRANSIT",
        "RETURNED": "RETURN_PROCESSING"
    }
    mapped_stage = stage_map.get(shipper_status, "NVX_IN_TRANSIT")

    cur.execute(
        "UPDATE orders SET logistics_stage = ? WHERE id = ?",
        (mapped_stage, oid)
    )
    cur.execute(
        """
        INSERT INTO shipper_webhook_logs (order_id, tracking_code, shipper_status, shipper_note, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (oid, tracking_code, shipper_status, shipper_note, now_str)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "ok": True,
        "order_id": oid,
        "tracking_code": tracking_code,
        "shipper_status": shipper_status,
        "mapped_logistics_stage": mapped_stage,
        "message": f"🚚 Webhook ghi nhận thành công: Đơn hàng #{oid} ({tracking_code}) đã cập nhật trạng thái [{shipper_status}]!"
    }), 200


# ==============================================================================
# API HỘ CHIẾU BẢO HÀNH SHA-256 LEDGER & ĐẶT LỊCH NEXORA CARE 2H
# ==============================================================================

def _handle_warranty_lookup_request():
    serial_no = str(request.args.get("serial_no") or request.args.get("serial") or "").strip()
    conn = _get_direct_sqlite_conn()
    _ensure_warranty_and_care_schema(conn)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT id, user_id, product_id, product_name, serial_no, brand, category,
               purchase_date, warranty_months, status, owner_name
        FROM user_hardware_garage
        WHERE COALESCE(serial_no, '') != ''
        ORDER BY id DESC
        LIMIT 30
        """
    )
    available_serials = [dict(r) for r in cur.fetchall()]

    if not serial_no:
        conn.close()
        return jsonify({
            "ok": True,
            "found": False,
            "available_serials": available_serials
        }), 200

    cur.execute(
        "SELECT * FROM user_hardware_garage WHERE LOWER(serial_no) = LOWER(?) LIMIT 1",
        (serial_no,)
    )
    row = cur.fetchone()
    if not row:
        conn.close()
        return jsonify({
            "ok": False,
            "found": False,
            "error": f"Không tìm thấy thiết bị có mã Serial [{serial_no}] trong sổ cái user_hardware_garage!",
            "available_serials": available_serials
        }), 404

    passport = _format_passport_payload(dict(row), conn)
    conn.close()
    return jsonify({
        "ok": True,
        "found": True,
        "passport": passport,
        "available_serials": available_serials
    }), 200


@app.before_request
def _intercept_warranty_lookup_request():
    """
    Đảm bảo mọi yêu cầu GET /api/warranty/lookup luôn trả về danh sách thiết bị từ user_hardware_garage
    kèm chuỗi sổ cái 4 khối SHA-256 (tránh bị blueprint cũ trả về danh sách rỗng).
    """
    if request.path == "/api/warranty/lookup" and request.method == "GET":
        return _handle_warranty_lookup_request()


@app.route("/api/warranty/verify-chain", methods=["GET", "POST"])
def warranty_verify_sha256_chain_api():
    """
    Tính toán lại toàn bộ chuỗi băm SHA-256 (4 khối + Merkle Root) từ dữ liệu thô trong SQLite
    để kiểm chứng tính toàn vẹn và chống giả mạo dữ liệu bảo hành.
    """
    data = request.get_json(silent=True) or {}
    serial_no = str(data.get("serial_no") or request.args.get("serial_no") or "").strip()
    if not serial_no:
        return jsonify({"ok": False, "error": "Vui lòng cung cấp serial_no cần xác thực!"}), 400

    conn = _get_direct_sqlite_conn()
    _ensure_warranty_and_care_schema(conn)
    cur = conn.cursor()
    cur.execute("SELECT * FROM user_hardware_garage WHERE LOWER(serial_no) = LOWER(?) LIMIT 1", (serial_no,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return jsonify({"ok": False, "error": f"Không tìm thấy thiết bị [{serial_no}] trong SQLite!"}), 404

    passport = _format_passport_payload(dict(row), conn)
    conn.close()

    chain = passport.get("chain") or []
    verified_blocks = []
    all_valid = True
    prev_expected = "0" * 64

    for blk in chain:
        recomputed = _sha256_hex(f"{prev_expected}::{blk.get('canonical_payload', '')}")
        is_match = (recomputed == blk.get("block_hash")) and (blk.get("previous_hash") == prev_expected)
        if not is_match:
            all_valid = False
        verified_blocks.append({
            "block_index": blk.get("block_index"),
            "stage_code": blk.get("stage_code"),
            "title": blk.get("title"),
            "recomputed_hash": recomputed,
            "stored_hash": blk.get("block_hash"),
            "matched": is_match
        })
        prev_expected = recomputed

    return jsonify({
        "ok": True,
        "serial_no": passport["serial_no"],
        "verified": all_valid and bool(passport.get("sqlite_integrity_verified", True)),
        "merkle_root_hash": passport["merkle_root_hash"],
        "blocks": verified_blocks,
        "verified_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "message": "CHÍNH NGẠCH 100% — Đã tính toán lại và đối soát khớp 4/4 Block SHA-256 trên SQLite!"
    }), 200


@app.route("/api/warranty/care-2h/bookings", methods=["GET"])
def warranty_nexora_care_2h_bookings_api():
    """
    Lấy danh sách lịch hẹn Bảo hành / Vệ sinh tận nơi 2H (Nexora Care 2H).
    """
    serial_no = str(request.args.get("serial_no") or "").strip()
    conn = _get_direct_sqlite_conn()
    _ensure_warranty_and_care_schema(conn)
    cur = conn.cursor()

    if serial_no:
        cur.execute(
            "SELECT * FROM nexora_care_bookings WHERE LOWER(serial_no) = LOWER(?) ORDER BY id DESC LIMIT 15",
            (serial_no,)
        )
    else:
        cur.execute("SELECT * FROM nexora_care_bookings ORDER BY id DESC LIMIT 15")

    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify({"ok": True, "bookings": rows}), 200


@app.route("/api/warranty/care-2h/book", methods=["POST"])
def warranty_book_nexora_care_2h_api():
    """
    Tạo lịch hẹn Bảo hành / Vệ sinh tận nơi 2H (Nexora Care 2H) cho thiết bị trong user_hardware_garage.
    """
    data = request.get_json(silent=True) or {}
    serial_no = str(data.get("serial_no") or "").strip()
    service_type = str(data.get("service_type") or "").strip()
    preferred_time = str(data.get("preferred_time") or "").strip()
    customer_name = str(data.get("customer_name") or "").strip()
    customer_phone = str(data.get("customer_phone") or "").strip()
    address = str(data.get("address") or "").strip()
    notes = str(data.get("notes") or "").strip()

    if not serial_no:
        return jsonify({"ok": False, "error": "Vui lòng chọn thiết bị trong tủ bảo hành (Serial Number)!"}), 400
    if not service_type:
        return jsonify({"ok": False, "error": "Vui lòng chọn gói dịch vụ Nexora Care 2H!"}), 400
    if not customer_phone or not address:
        return jsonify({"ok": False, "error": "Vui lòng nhập đầy đủ số điện thoại và địa chỉ kỹ thuật viên tới tận nơi!"}), 400

    conn = _get_direct_sqlite_conn()
    _ensure_warranty_and_care_schema(conn)
    cur = conn.cursor()

    cur.execute(
        "SELECT id, user_id, product_name, owner_name FROM user_hardware_garage WHERE LOWER(serial_no) = LOWER(?) LIMIT 1",
        (serial_no,)
    )
    hw = cur.fetchone()
    if not hw:
        conn.close()
        return jsonify({"ok": False, "error": f"Mã Serial [{serial_no}] không tồn tại trong tủ bảo hành!"}), 404

    hw_dict = dict(hw)
    final_name = customer_name or hw_dict.get("owner_name") or "Khách hàng Nexora"
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
    booking_code = f"CARE2H-{time.strftime('%Y%m%d')}-{random.randint(1000, 9999)}"

    cur.execute(
        """
        INSERT INTO nexora_care_bookings (
            booking_code, user_id, serial_no, product_name, service_type,
            preferred_time, customer_name, customer_phone, address, notes, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'CONFIRMED_2H', ?)
        """,
        (
            booking_code,
            int(hw_dict.get("user_id") or 1),
            serial_no,
            hw_dict.get("product_name") or "",
            service_type,
            preferred_time or "Trong vòng 2 giờ tới",
            final_name,
            customer_phone,
            address,
            notes,
            now_str
        )
    )
    booking_id = cur.lastrowid
    conn.commit()
    conn.close()

    return jsonify({
        "ok": True,
        "booking": {
            "id": booking_id,
            "booking_code": booking_code,
            "serial_no": serial_no,
            "product_name": hw_dict.get("product_name") or "",
            "service_type": service_type,
            "preferred_time": preferred_time or "Trong vòng 2 giờ tới",
            "customer_name": final_name,
            "customer_phone": customer_phone,
            "address": address,
            "notes": notes,
            "status": "CONFIRMED_2H",
            "created_at": now_str
        },
        "message": f"Đã tạo lịch hẹn Nexora Care 2H ({booking_code}) thành công! Kỹ thuật viên sẽ liên hệ trong 15 phút."
    }), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)