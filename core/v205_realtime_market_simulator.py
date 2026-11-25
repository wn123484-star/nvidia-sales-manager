# -*- coding: utf-8 -*-
"""
core/v205_realtime_market_simulator.py
===============================================================================
NEXORA MALL V20.5 — 24/7 REAL-TIME SUPPLY-DEMAND MARKETPLACE SIMULATOR ENGINE
===============================================================================
Đặc tính cốt lõi:
1. Chạy REAL-TIME liên tục theo dòng sự kiện ngẫu nhiên Poisson (KHÔNG chạy kiểu
   chờ chu kỳ cố định cứng nhắc), tự động co giãn mật độ khách theo 24 khung giờ
   thực tế trong ngày (UTC+7: Đêm khuya ít khách -> Trưa & Tối 20h-23h đông khách).
2. DỪNG BẤT CỨ LÚC NÀO & CHẠY LẠI BẤT CỨ LÚC NÀO (< 100ms) bằng tín hiệu
   `threading.Event` tức thời (`/start`, `/stop`, `/config`).
3. Phân tích & Điều tiết theo QUY LUẬT CUNG – CẦU Vi Mô (Supply-Demand Law):
   - Cầu > Cung (Khan hàng / Hot trend): Tăng nhẹ giá cân bằng (+1.5%..+3.8%),
     kích thích mở thêm Shop mới, tạo sản phẩm mới đúng ngành đang thiếu và nhập
     thêm tồn kho (Restock).
   - Cung > Cầu (Tồn kho cao / Chậm luân chuyển): Giảm giá kích cầu (-2.5%..-6.5%),
     ghi lịch sử nến `market_price_history`, bắn thông báo Hạ giá vào Watchlist
     và phát hành Voucher kích cầu.
4. Thực hiện ĐỦ 12 CHU TRÌNH NGHIỆP VỤ CỦA TOÀN SÀN trên cả 08 CSDL SQLite WAL:
   (1) Mở Shop & Đội xe Shop -> (2) Tạo sản phẩm mới đa ngành -> (3) Cân bằng giá
   Cung-Cầu & Nhập kho -> (4) Đăng ký User mua, Nạp Ví & Điểm danh -> (5) Xem SP,
   Yêu thích & Theo dõi giá -> (6) Nông trại & Săn Voucher -> (7) Thêm Giỏ hàng ->
   (8) Đặt đơn chuẩn Shipper 4 cấp & Khóa tiền Escrow -> (9) Shipper giao hàng
   qua 6 chặng & Giải ngân Ví Shop -> (10) Cấp Hộ chiếu Bảo hành SHA-256 & Thu cũ
   -> (11) Đánh giá sản phẩm 4-5 sao -> (12) Đấu giá Quỹ Robin Hood & Chat AI Shop.
===============================================================================
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
import random
import re
import secrets
import threading
import time
from flask import jsonify, request, session
import core.v195_shipper_bot_otp as _v195_mod
from microservices.event_bus import publish_domain_event

# Disable legacy 45-second periodic loop in v195 so ONLY the real-time stream runs
_v195_mod._V205_REALTIME_ENGINE_ACTIVE = True

_SIM_LOCK = threading.Lock()
_SIM_ACTION_LOCK = threading.Lock()
_RUN_EVENT = threading.Event()
_STOP_SIGNAL = threading.Event()
_WORKER_STARTED = False
_LAST_EVENT_TS = 0.0
_LIVE_EVENTS_PER_MIN = 0.0
_RECENT_EVENT_TIMESTAMPS = []

VN_TZ = timezone(timedelta(hours=7))

# Đường cong lưu lượng khách thực tế 24/7 theo từng giờ Việt Nam (00h -> 23h)
HOURLY_TRAFFIC_CURVE_24H = {
    0: (0.22, "Đêm khuya — Vắng khách (Cân bằng kho đêm)"),
    1: (0.15, "Rạng sáng — Rất ít khách online"),
    2: (0.12, "Rạng sáng — Thấp điểm nhất trong ngày"),
    3: (0.12, "Rạng sáng — Hệ thống tự tối ưu tồn kho"),
    4: (0.16, "Sắp sáng — Lác đác khách đặt sớm"),
    5: (0.28, "Bình minh — Khách dậy sớm xem tin công nghệ"),
    6: (0.45, "Buổi sáng — Điểm danh nhận Xu & chăm Nông trại"),
    7: (0.65, "Sáng đi làm — Lướt xem giá & săn mã giảm giá"),
    8: (0.88, "Đầu giờ hành chính — Shop đăng SP & mở kho"),
    9: (1.05, "Giờ hành chính sáng — Mua sắm & giao vận ổn định"),
    10: (1.15, "Giữa sáng — Tương tác hỏi đáp Shop & thêm giỏ"),
    11: (1.42, "Trưa cao điểm — Đông khách săn Flash Sale trưa"),
    12: (1.58, "Nghỉ trưa — Cao điểm chốt đơn & quét VietQR"),
    13: (1.25, "Đầu giờ chiều — Kho đóng gói & bàn giao Shipper"),
    14: (1.02, "Buổi chiều — Shipper giao hàng 6 chặng sôi động"),
    15: (0.98, "Buổi chiều — Kích hoạt bảo hành & đánh giá SP"),
    16: (1.08, "Cuối chiều — Nhập hàng bổ sung các mã bán chạy"),
    17: (1.18, "Tan tầm — Lượng truy cập tăng mạnh trở lại"),
    18: (1.35, "Chập tối — Khách xem sản phẩm & so sánh cấu hình"),
    19: (1.62, "Buổi tối — Sôi động mua sắm gia đình & Build PC"),
    20: (1.92, "Giờ Vàng Tối — ĐÔNG KHÁCH ĐỈNH ĐIỂM TOÀN SÀN"),
    21: (1.98, "Giờ Vàng Tối — Bùng nổ chốt đơn & Đấu giá Robin Hood"),
    22: (1.55, "Đêm sôi động — Chốt deal muộn & săn linh kiện hiếm"),
    23: (0.58, "Đêm muộn — Lưu lượng khách hạ nhiệt dần"),
}

CATEGORY_CATALOG_TEMPLATES = {
    "gpu": {
        "label": "Card Đồ Họa (GPU) & Màn Hình",
        "icon": "/assets/icons/default/cat_gpu.png",
        "items": [
            ("Card Đồ Họa GeForce RTX 4070 Ti SUPER 16GB Triple-Fan", "NVIDIA", 23890000, "high_value_gpu", 2.9, 0),
            ("Card Đồ Họa Radeon RX 7800 XT Nitro+ 16GB GDDR6", "AMD", 14290000, "fragile_tech", 2.4, 0),
            ("Màn Hình Gaming OLED 27 inch QHD 240Hz HDR TrueBlack", "LG", 17490000, "fragile_tech", 6.5, 0),
            ("Card Đồ Họa AI Workstation RTX 4500 Ada 24GB ECC", "NVIDIA", 42900000, "high_value_gpu", 3.2, 0),
        ],
    },
    "cpu": {
        "label": "Vi Xử Lý (CPU) & Laptop",
        "icon": "/assets/icons/default/cat_cpu.png",
        "items": [
            ("Vi Xử Lý Intel Core Ultra 7 265K 20 Nhân NPU AI", "Intel", 11290000, "standard", 0.5, 0),
            ("Vi Xử Lý AMD Ryzen 7 9800X3D 3D V-Cache Gaming", "AMD", 13290000, "standard", 0.5, 0),
            ("Laptop AI mỏng nhẹ OLED 14 inch 32GB RAM 1TB SSD", "ASUS ROG", 31990000, "high_value_gpu", 3.1, 0),
            ("Máy Chủ AI Rackmount Dual-Socket 4U Enterprise", "Dell", 88900000, "oversized_heavy", 46.0, 1),
        ],
    },
    "mainboard": {
        "label": "Mainboard, Nguồn & Tản Nhiệt",
        "icon": "/assets/icons/default/cat_mainboard.png",
        "items": [
            ("Bo Mạch Chủ Z890 WiFi 7 PCIe 5.0 DDR5 Chính Hãng", "MSI", 7690000, "fragile_tech", 2.1, 0),
            ("Bo Mạch Chủ B650M AORUS Elite AX Socket AM5", "GIGABYTE", 4590000, "fragile_tech", 1.8, 0),
            ("Nguồn Máy Tính 1000W 80 Plus Gold Chuẩn ATX 3.1", "Corsair", 4490000, "standard", 2.6, 0),
            ("Tản Nhiệt Nước AIO 360mm Màn Hình IPS Hiển Thị Nhiệt Độ", "ASUS ROG", 5890000, "fragile_tech", 2.8, 0),
        ],
    },
    "ram": {
        "label": "RAM DDR5 & Lưu Trữ SSD",
        "icon": "/assets/icons/default/cat_ram.png",
        "items": [
            ("Kit RAM DDR5 32GB (2x16GB) 6000MHz CL30 RGB", "Kingston", 3150000, "standard", 0.3, 0),
            ("Ổ Cứng SSD NVMe PCIe Gen4 2TB Đọc 7450MB/s", "Samsung", 4390000, "standard", 0.2, 0),
            ("Ổ Cứng Di Động Chống Sốc USB-C 2TB Tốc Độ 2000MB/s", "WD_BLACK", 3990000, "standard", 0.35, 0),
        ],
    },
    "keyboard": {
        "label": "Bàn Phím Cơ & Chuột Gaming",
        "icon": "/assets/icons/default/cat_keyboard.png",
        "items": [
            ("Bàn Phím Cơ Nhôm CNC Không Dây Gasket Hotswap RGB", "Keychron", 2490000, "standard", 1.4, 0),
            ("Chuột Gaming Siêu Nhẹ 54g Cảm Biến Quang Học 8KHz", "Logitech G", 3190000, "standard", 0.4, 0),
            ("Bàn Phím Rapid Trigger Magnetic Switch Chuyên Esport", "Razer", 4290000, "standard", 1.2, 0),
        ],
    },
    "headphones": {
        "label": "Tai Nghe ANC, Loa & Micro",
        "icon": "/assets/icons/default/cat_headphones.png",
        "items": [
            ("Tai Nghe Chống Ồn Chủ Động Wireless Hi-Res Pin 40h", "Sony", 6790000, "fragile_tech", 0.9, 0),
            ("Loa Bluetooth Phòng Làm Việc Âm Trầm Sâu 60W", "Marshall", 7290000, "fragile_tech", 4.6, 0),
        ],
    },
    "home_living": {
        "label": "Điện Máy, Đèn Setup & Gia Dụng",
        "icon": "/assets/icons/default/cat_home_living.png",
        "items": [
            ("Tủ Lạnh Inverter Side-by-Side 615L Khử Khuẩn Ion", "Samsung", 22900000, "oversized_heavy", 86.0, 1),
            ("Máy Lọc Không Khí HEPA H13 Phòng Làm Việc 50m2", "Xiaomi", 3690000, "fragile_tech", 6.8, 0),
            ("Đèn Treo Màn Hình Chống Chói Bảo Vệ Mắt Cảm Ứng", "Xiaomi", 990000, "standard", 0.8, 0),
            ("Tủ Chăm Sóc Quần Áo Hơi Nước Thông Minh Đặt Phòng Ngủ", "LG", 26500000, "oversized_heavy", 68.0, 1),
        ],
    },
    "health_care": {
        "label": "Đồng Hồ Thể Thao & Sức Khỏe",
        "icon": "/assets/icons/default/cat_health_care.png",
        "items": [
            ("Đồng Hồ Thể Thao GPS Đa Băng Tần Pin 18 Ngày", "Garmin", 8990000, "standard", 0.4, 0),
            ("Ghế Công Thái Học Lưới Thoáng Khí Đỡ Lưng Đa Điểm", "Garmin", 6490000, "oversized_heavy", 26.5, 1),
        ],
    },
    "fashion": {
        "label": "Balo Chống Sốc & Trạm Sạc GaN",
        "icon": "/assets/icons/default/cat_fashion.png",
        "items": [
            ("Balo Chống Sốc Laptop 16 inch Kháng Nước Đệm Góc 360", "Tomtoc", 1690000, "standard", 0.95, 0),
            ("Trạm Sạc Nhanh GaN 140W 4 Cổng USB-C Màn Hình Số", "Tomtoc", 1590000, "standard", 0.55, 0),
        ],
    },
}

REALISTIC_SHOP_NAMES = [
    "Quang Vũ Tech Official", "Minh Khôi PC & Workstation", "Đông Á Digital Flagship",
    "Thành Đạt Smart Living", "Bách Khoa Gear & Audio", "Hoàng Gia Server & Điện Máy",
    "Nam Phương Hardware Mall", "Tân Việt AI & Linh Kiện Số", "Phúc An Tech Distribution",
]

REALISTIC_BUYER_PROFILES = [
    ("Trần Minh Hoàng", "Quận Cầu Giấy, TP. Hà Nội", "0913456812"),
    ("Lê Ngọc Bảo Trâm", "Quận 7, TP. Hồ Chí Minh", "0908234915"),
    ("Phạm Quốc Khánh", "Quận Hải Châu, TP. Đà Nẵng", "0987612340"),
    ("Nguyễn Thu Hà", "TP. Thủ Đức, TP. Hồ Chí Minh", "0934518290"),
    ("Vũ Đức Mạnh", "Quận Đống Đa, TP. Hà Nội", "0972349811"),
    ("Đặng Phương Thảo", "Quận Ninh Kiều, TP. Cần Thơ", "0945112678"),
    ("Hoàng Gia Bảo", "Quận Bình Thạnh, TP. Hồ Chí Minh", "0968771239"),
    ("Bùi Thanh Tùng", "Quận Ngô Quyền, TP. Hải Phòng", "0919823451"),
]

REALISTIC_REVIEWS = [
    "Hàng chính hãng nguyên seal, đóng gói chống sốc rất kỹ, quét mã kiểm tra bảo hành điện tử lên ngay!",
    "Giao nhanh đúng hẹn, Shipper hỗ trợ đồng kiểm nhiệt tình, hiệu năng thực tế vượt mong đợi.",
    "Giá trên sàn tốt hơn mặt bằng chung nhờ áp được mã giảm giá, sẽ tiếp tục ủng hộ gian hàng.",
    "Sản phẩm hoạt động êm, nhiệt độ mát, đầy đủ phụ kiện và phiếu bảo hành số minh bạch.",
    "Đặt buổi tối mà xử lý đơn cực nhanh, thanh toán bảo lãnh Escrow rất yên tâm.",
]

REALISTIC_CHAT_QUESTIONS = [
    "Shop ơi mẫu này hiện còn sẵn hàng giao nhanh trong ngày không ạ?",
    "Sản phẩm này được kích hoạt bảo hành điện tử chính hãng bao nhiêu tháng vậy Shop?",
    "Mình muốn lấy kèm bộ nguồn và nhờ tư vấn tương thích cấu hình được không?",
    "Đơn hàng có hỗ trợ đồng kiểm khi nhận hàng không ạ?",
]


def _sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def ensure_v205_simulator_schema_and_clean_legacy(get_conn):
    conn = get_conn()
    try:
        cur = conn.cursor()
        _v195_mod.ensure_v195_schema(conn)
        cur.execute("PRAGMA table_info(ecosystem_bot_config)")
        cols = {r[1] for r in cur.fetchall()}
        for col_name, col_def in [
            ("traffic_mode", "TEXT DEFAULT 'auto_24_7'"),
            ("speed_multiplier", "REAL DEFAULT 1.0"),
            ("auto_supply_demand_pricing", "INTEGER DEFAULT 1"),
            ("auto_full_lifecycle", "INTEGER DEFAULT 1"),
        ]:
            if col_name not in cols:
                try:
                    cur.execute(f"ALTER TABLE ecosystem_bot_config ADD COLUMN {col_name} {col_def}")
                except Exception:
                    pass

        # One-time cleanup of legacy '(Đơn Chốt Báo Giá Đấu Thầu Ngược RFQ)' in orders.shipping_address
        try:
            bad_orders = cur.execute(
                "SELECT id, shipping_address FROM orders WHERE shipping_address LIKE '%Đấu Thầu%' OR shipping_address LIKE '%RFQ%'"
            ).fetchall()
            for r in bad_orders:
                cleaned = re.sub(r"\s*\([^)]*(?:Đấu Thầu Ngược|RFQ)[^)]*\)", "", str(r["shipping_address"] or ""), flags=re.I).strip()
                if not cleaned:
                    cleaned = "Quận 1, TP. Hồ Chí Minh (Giao giờ hành chính)"
                cur.execute("UPDATE orders SET shipping_address = ? WHERE id = ?", (cleaned, int(r["id"])))
        except Exception:
            pass

        conn.commit()
    finally:
        conn.close()


def _compute_circadian_traffic_state(traffic_mode: str = "auto_24_7", speed_multiplier: float = 1.0) -> dict:
    now_vn = datetime.now(VN_TZ)
    hour_vn = now_vn.hour
    base_factor, slot_desc = HOURLY_TRAFFIC_CURVE_24H.get(hour_vn, (1.0, "Khung giờ tiêu chuẩn"))

    mode = str(traffic_mode or "auto_24_7").strip().lower()
    if mode == "peak_rush":
        eff_factor = 1.95
        regime_label = "🔥 Giả Lập Cao Điểm Đông Khách (Peak Rush)"
    elif mode == "late_night":
        eff_factor = 0.20
        regime_label = "🌙 Giả Lập Đêm Khuya Ít Khách (Low Traffic)"
    elif mode == "normal_day":
        eff_factor = 1.00
        regime_label = "☀️ Lưu Lượng Giờ Hành Chính Ổn Định"
    else:
        eff_factor = base_factor
        if base_factor >= 1.40:
            regime_label = f"🔥 Cao Điểm Đông Khách ({hour_vn:02d}:00 VN)"
        elif base_factor <= 0.35:
            regime_label = f"🌙 Khung Giờ Ít Khách ({hour_vn:02d}:00 VN)"
        else:
            regime_label = f"🌤️ Lưu Lượng Tự Nhiên ({hour_vn:02d}:00 VN)"

    spd = max(0.25, min(6.0, float(speed_multiplier or 1.0)))
    # Base rate at 1.0x load & 1.0x speed is ~16 micro-events/minute (~1 event every 3.75s)
    target_events_per_min = round(16.0 * eff_factor * spd, 1)
    online_visitors = max(8, int(round(195 * eff_factor * (0.92 + (int(time.time()) % 17) * 0.01))))

    curve_24h = []
    for h in range(24):
        f_h, desc_h = HOURLY_TRAFFIC_CURVE_24H[h]
        curve_24h.append({
            "hour": f"{h:02d}:00",
            "load_factor": f_h,
            "is_current_hour": (h == hour_vn),
            "estimated_visitors": int(round(195 * f_h)),
            "label": desc_h,
        })

    return {
        "vn_time": now_vn.strftime("%H:%M:%S"),
        "vn_hour": hour_vn,
        "traffic_mode": mode,
        "speed_multiplier": spd,
        "load_factor": round(eff_factor, 2),
        "regime_label": regime_label,
        "slot_description": slot_desc,
        "online_visitors_est": online_visitors,
        "target_events_per_min": target_events_per_min,
        "hourly_curve_24h": curve_24h,
    }


def analyze_market_supply_demand(cur, load_factor: float = 1.0) -> list:
    """
    Tính toán chỉ số Cung (Tồn kho, Số SP, Số Shop) và Cầu (Đơn bán, Giỏ hàng,
    Yêu thích, Watchlist, Hành vi xem) theo từng ngành hàng để điều tiết giá & nguồn hàng.
    """
    fav_by_cat = {}
    watch_by_cat = {}
    cart_by_cat = {}
    recent_orders_by_cat = {}

    try:
        for r in cur.execute(
            "SELECT LOWER(COALESCE(p.category, 'gpu')) AS c, COUNT(*) AS n "
            "FROM user_favorites f JOIN products p ON f.product_id = p.id GROUP BY LOWER(COALESCE(p.category, 'gpu'))"
        ).fetchall():
            fav_by_cat[r["c"]] = int(r["n"] or 0)
    except Exception:
        pass

    try:
        for r in cur.execute(
            "SELECT LOWER(COALESCE(p.category, 'gpu')) AS c, COUNT(*) AS n "
            "FROM user_price_watchlist w JOIN products p ON w.product_id = p.id GROUP BY LOWER(COALESCE(p.category, 'gpu'))"
        ).fetchall():
            watch_by_cat[r["c"]] = int(r["n"] or 0)
    except Exception:
        pass

    try:
        for r in cur.execute(
            "SELECT LOWER(COALESCE(p.category, 'gpu')) AS c, SUM(COALESCE(ci.quantity, 1)) AS n "
            "FROM user_cart_items ci JOIN products p ON ci.product_id = p.id GROUP BY LOWER(COALESCE(p.category, 'gpu'))"
        ).fetchall():
            cart_by_cat[r["c"]] = int(r["n"] or 0)
    except Exception:
        pass

    try:
        for r in cur.execute(
            "SELECT LOWER(COALESCE(p.category, 'gpu')) AS c, SUM(COALESCE(oi.quantity, 1)) AS n "
            "FROM order_items oi JOIN products p ON oi.product_id = p.id GROUP BY LOWER(COALESCE(p.category, 'gpu'))"
        ).fetchall():
            recent_orders_by_cat[r["c"]] = int(r["n"] or 0)
    except Exception:
        pass

    cat_rows = cur.execute(
        """
        SELECT LOWER(COALESCE(category, 'gpu')) AS cat,
               COUNT(*) AS product_count,
               SUM(COALESCE(stock, 0)) AS total_stock,
               AVG(COALESCE(stock, 0)) AS avg_stock,
               SUM(CASE WHEN COALESCE(stock, 0) <= 8 THEN 1 ELSE 0 END) AS low_stock_count,
               AVG(COALESCE(price, 0)) AS avg_price,
               COUNT(DISTINCT seller_id) AS seller_count
        FROM products
        GROUP BY LOWER(COALESCE(category, 'gpu'))
        ORDER BY product_count DESC
        """
    ).fetchall()

    matrix = []
    for r in cat_rows:
        cat = str(r["cat"] or "gpu")
        meta = CATEGORY_CATALOG_TEMPLATES.get(cat, {"label": cat.upper()})
        p_cnt = int(r["product_count"] or 0)
        tot_stock = max(0, int(r["total_stock"] or 0))
        avg_stk = float(r["avg_stock"] or 0.0)
        low_stk = int(r["low_stock_count"] or 0)
        avg_price = float(r["avg_price"] or 0.0)
        sellers_n = int(r["seller_count"] or 1)

        # Normalize Supply Score (baseline ~100 when avg stock is ~45 per product)
        supply_index = max(5.0, round((tot_stock / max(1, p_cnt)) * 2.2, 1))

        # Real Demand Score from orders + carts + wishlists + price-watches + circadian traffic
        ord_sig = recent_orders_by_cat.get(cat, 0) * 8.5
        cart_sig = cart_by_cat.get(cat, 0) * 6.0
        fav_sig = fav_by_cat.get(cat, 0) * 4.0
        watch_sig = watch_by_cat.get(cat, 0) * 5.0
        scarcity_boost = low_stk * 7.5
        demand_index = round((38.0 + ord_sig + cart_sig + fav_sig + watch_sig + scarcity_boost) * max(0.45, min(1.65, load_factor)), 1)

        ds_ratio = round(demand_index / max(supply_index, 1.0), 2)
        if ds_ratio >= 1.22 or avg_stk < 14:
            state_code = "SCARCITY_SURGE"
            state_label = "🔥 Cầu > Cung (Khan hàng)"
            action_hint = "Tăng nhẹ giá +1.5%..+3.5% • Ưu tiên mở SP mới & nhập thêm kho"
            suggested_price_delta_pct = round(min(3.8, 1.2 + (ds_ratio - 1.0) * 1.4), 2)
        elif ds_ratio <= 0.62 and avg_stk > 32:
            state_code = "OVERSUPPLY_DISCOUNT"
            state_label = "💧 Cung > Cầu (Dư tồn kho)"
            action_hint = "Giảm giá kích cầu -2.5%..-6.0% • Bắn báo động Watchlist & tung Voucher"
            suggested_price_delta_pct = -round(min(6.2, 2.2 + (0.7 - ds_ratio) * 4.5), 2)
        else:
            state_code = "BALANCED"
            state_label = "⚖️ Cung – Cầu Cân Bằng"
            action_hint = "Giữ biên độ ổn định ±0.8% • Luân chuyển đơn & giao vận đều"
            suggested_price_delta_pct = 0.0

        matrix.append({
            "category": cat,
            "category_label": meta["label"],
            "product_count": p_cnt,
            "seller_count": sellers_n,
            "total_stock": tot_stock,
            "avg_stock": round(avg_stk, 1),
            "low_stock_count": low_stk,
            "avg_price": round(avg_price, 0),
            "supply_index": supply_index,
            "demand_index": demand_index,
            "ds_ratio": ds_ratio,
            "state_code": state_code,
            "state_label": state_label,
            "action_hint": action_hint,
            "suggested_price_delta_pct": suggested_price_delta_pct,
        })

    matrix.sort(key=lambda x: x["ds_ratio"], reverse=True)
    return matrix


def _execute_realtime_micro_step(get_conn, actor: str = "realtime_stream", full_sweep: bool = False) -> dict:
    """
    Thực thi 1 nhịp vi mô Real-Time (khi chạy nền tự động) HOẶC 1 vòng đầy đủ chu trình
    (khi Admin/QA bấm nút `run-tick`).
    """
    if not _SIM_ACTION_LOCK.acquire(blocking=False):
        return {"ok": False, "skipped": True, "message": "Đang xử lý sự kiện liền kề."}

    actions_done = []
    conn = None
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM ecosystem_bot_config WHERE id = 1")
        cfg = dict(cur.fetchone())

        tick_no = int(cfg.get("total_ticks") or 0) + 1
        now_dt = datetime.now(VN_TZ)
        now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
        suffix = f"{int(time.time()) % 100000}_{secrets.randbelow(899) + 100}"

        traffic = _compute_circadian_traffic_state(
            cfg.get("traffic_mode") or "auto_24_7",
            float(cfg.get("speed_multiplier") or 1.0),
        )
        sd_matrix = analyze_market_supply_demand(cur, traffic["load_factor"])

        def _log(btype: str, act: str, detail: str):
            cur.execute(
                "INSERT INTO ecosystem_bot_logs (tick_no, bot_type, action, detail, created_at) VALUES (?, ?, ?, ?, ?)",
                (tick_no, btype, act, detail[:420], now_str),
            )
            actions_done.append({"bot_type": btype, "action": act, "detail": detail, "created_at": now_str})

        # Helper: ensure at least 1 bot seller & 1 bot buyer exist for realistic lifecycle
        cur.execute("SELECT COUNT(*) AS c FROM users WHERE is_bot_account = 1 AND role = 'seller'")
        bot_seller_cnt = int(cur.fetchone()["c"] or 0)
        cur.execute("SELECT COUNT(*) AS c FROM users WHERE is_bot_account = 1 AND role IN ('buyer', 'user')")
        bot_buyer_cnt = int(cur.fetchone()["c"] or 0)
        max_sellers = max(1, int(cfg.get("max_bot_sellers") or 12))
        max_buyers = max(1, int(cfg.get("max_bot_buyers") or 25))

        def _step_seller_and_new_product():
            if int(cfg.get("auto_register_seller") or 0) != 1:
                return
            seller_id = None
            store_title = ""
            if bot_seller_cnt < max_sellers and (full_sweep or bot_seller_cnt == 0 or random.random() < 0.35):
                s_uname = f"shop_dt_{suffix}"
                s_email = f"{s_uname}@partner.nexora.local"
                base_shop = random.choice(REALISTIC_SHOP_NAMES)
                store_title = f"{base_shop} CN{(bot_seller_cnt + 1)}"
                pw_h = _sha256_hex("BotPass@2026")
                cur.execute(
                    """INSERT INTO users (
                        username, full_name, email, password, password_hash, role,
                        store_name, company_name, phone, wallet_balance, coins,
                        shop_self_ship_enabled, shop_fleet_note, is_bot_account
                    ) VALUES (?, ?, ?, 'BotPass@2026', ?, 'seller', ?, ?, '0982686868', 15000000, 60000, 1,
                              'Đội xe tải & kỹ thuật viên lắp đặt tận nơi của Gian hàng', 1)""",
                    (s_uname, store_title, s_email, pw_h, store_title, store_title),
                )
                seller_id = int(cur.lastrowid)
                _log("seller_supply", "OPEN_NEW_STORE", f"🏪 Mở gian hàng đối tác mới [{store_title}] (kích hoạt sẵn Đội xe giao lắp nội bộ).")
            else:
                r_s = cur.execute("SELECT id, COALESCE(store_name, company_name, full_name) AS sn FROM users WHERE is_bot_account = 1 AND role = 'seller' ORDER BY RANDOM() LIMIT 1").fetchone()
                if r_s:
                    seller_id = int(r_s["id"])
                    store_title = str(r_s["sn"])

            if not seller_id:
                return

            # Pick category with highest Demand/Supply pressure to launch a new product!
            scarcest_cat = sd_matrix[0]["category"] if sd_matrix else "gpu"
            if scarcest_cat not in CATEGORY_CATALOG_TEMPLATES:
                scarcest_cat = random.choice(list(CATEGORY_CATALOG_TEMPLATES.keys()))
            cat_tpl = CATEGORY_CATALOG_TEMPLATES[scarcest_cat]
            pname_base, pbrand, pprice_base, pcc, pwkg, pinst = random.choice(cat_tpl["items"])
            model_code = f"2026-S{secrets.randbelow(89) + 10}"
            pname = f"{pname_base} (Mã {model_code})"
            # Price reflects current scarcity
            ds_r = sd_matrix[0]["ds_ratio"] if sd_matrix else 1.0
            launch_price = round((pprice_base * (1.02 if ds_r > 1.2 else 0.98)) / 10000) * 10000
            init_stock = random.randint(14, 28)

            cur.execute(
                """INSERT INTO products (
                    seller_id, name, brand, category, price, old_price, discount_badge, stock,
                    unit, warranty, warranty_months, image_url, description, is_flash_sale,
                    cargo_class, weight_kg, requires_installation, is_bot_product
                ) VALUES (?, ?, ?, ?, ?, ?, '-9%', ?, 'Chiếc', '36 tháng Chính hãng', 36, ?, ?, 0, ?, ?, ?, 1)""",
                (
                    seller_id, pname, pbrand, scarcest_cat, launch_price, round(launch_price * 1.10),
                    init_stock, cat_tpl["icon"],
                    f"Phân phối chính hãng bởi {store_title}, bảo vệ thanh toán Escrow 100% và cấp Hộ chiếu bảo hành điện tử.",
                    pcc, pwkg, pinst,
                ),
            )
            new_pid = int(cur.lastrowid)
            _log(
                "catalog_supply",
                "LAUNCH_NEW_PRODUCT",
                f"🆕 [{store_title}] tung sản phẩm mới #{new_pid} [{pname}] vào ngành khát hàng [{cat_tpl['label']}] (Cầu/Cung={ds_r}x • Kho={init_stock} • Giá={int(launch_price):,}₫).",
            )

        def _step_supply_demand_price_and_restock():
            if not sd_matrix:
                return
            # 1) Restock critically low-stock items (Supply responds to scarcity)
            low_prod = cur.execute(
                "SELECT id, name, category, stock, price FROM products WHERE COALESCE(stock, 0) <= 8 ORDER BY stock ASC, RANDOM() LIMIT 1"
            ).fetchone()
            if low_prod:
                added = random.randint(15, 32)
                new_stk = int(low_prod["stock"] or 0) + added
                cur.execute("UPDATE products SET stock = ? WHERE id = ?", (new_stk, int(low_prod["id"])))
                _log(
                    "supply_restock",
                    "AUTO_RESTOCK",
                    f"📦 Nhập kho khẩn cấp +{added} chiếc cho [{low_prod['name'][:46]}] (tồn kho mới: {new_stk}) do nhu cầu tăng cao.",
                )

            # 2) Dynamic Supply-Demand Price Rebalance on a category with imbalance
            imbalanced = [m for m in sd_matrix if m["state_code"] != "BALANCED"]
            target_cat_info = random.choice(imbalanced) if imbalanced else random.choice(sd_matrix)
            p_row = cur.execute(
                "SELECT id, name, price, old_price, stock FROM products WHERE LOWER(COALESCE(category, '')) = ? ORDER BY RANDOM() LIMIT 1",
                (target_cat_info["category"],),
            ).fetchone()
            if not p_row:
                return
            pid = int(p_row["id"])
            old_p = float(p_row["price"] or 1000000)
            if target_cat_info["state_code"] == "SCARCITY_SURGE":
                pct = random.uniform(0.012, 0.032)
                new_p = round((old_p * (1.0 + pct)) / 10000) * 10000
                # Cap max surge at old_price * 1.05 so prices stay realistic
                ref_cap = max(old_p * 1.04, float(p_row["old_price"] or old_p * 1.12))
                new_p = min(new_p, round(ref_cap / 10000) * 10000)
                if new_p > old_p:
                    cur.execute("UPDATE products SET price = ? WHERE id = ?", (new_p, pid))
                    _record_ohlc_candle(cur, pid, old_p, new_p)
                    _log(
                        "price_equilibrium",
                        "PRICE_UP_SCARCITY",
                        f"📈 Quy luật Cung–Cầu (Cầu/Cung={target_cat_info['ds_ratio']}x): [{p_row['name'][:44]}] nhích nhẹ +{pct*100:.1f}% ({int(old_p):,}₫ → {int(new_p):,}₫).",
                    )
            elif target_cat_info["state_code"] == "OVERSUPPLY_DISCOUNT":
                pct = random.uniform(0.022, 0.055)
                new_p = max(150000, round((old_p * (1.0 - pct)) / 10000) * 10000)
                if new_p < old_p:
                    cur.execute("UPDATE products SET price = ?, is_flash_sale = 1 WHERE id = ?", (new_p, pid))
                    _record_ohlc_candle(cur, pid, old_p, new_p)
                    # Trigger watchlist alerts if any user tracks this product!
                    try:
                        watchers = cur.execute(
                            "SELECT id, user_key, target_price FROM user_price_watchlist WHERE product_id = ?",
                            (pid,),
                        ).fetchall()
                        for w in watchers:
                            if new_p <= float(w["target_price"] or new_p):
                                cur.execute("UPDATE user_price_watchlist SET alert_triggered = 1 WHERE id = ?", (w["id"],))
                    except Exception:
                        pass
                    _log(
                        "price_equilibrium",
                        "PRICE_DOWN_STIMULUS",
                        f"📉 Quy luật Cung–Cầu (Dư cung, Tồn={p_row['stock']}): Hạ giá kích cầu -{pct*100:.1f}% cho [{p_row['name'][:44]}] ({int(old_p):,}₫ → {int(new_p):,}₫).",
                    )

        def _step_buyer_and_demand_signals():
            buyer_id = None
            buyer_name = "Khách mua"
            buyer_addr = "Quận 1, TP. Hồ Chí Minh"
            buyer_phone = "0912345678"

            if int(cfg.get("auto_register_buyer") or 0) == 1 and bot_buyer_cnt < max_buyers and (full_sweep or bot_buyer_cnt == 0 or random.random() < 0.32):
                b_uname = f"khach_{suffix}"
                b_email = f"{b_uname}@member.nexora.local"
                p_name, p_addr, p_phone = random.choice(REALISTIC_BUYER_PROFILES)
                buyer_name = p_name
                buyer_addr = p_addr
                buyer_phone = p_phone
                pw_h = _sha256_hex("BotPass@2026")
                init_wallet = random.choice([35000000, 55000000, 85000000, 120000000])
                cur.execute(
                    """INSERT INTO users (
                        username, full_name, email, password, password_hash, role,
                        phone, address, shipping_address, wallet_balance, coins, is_bot_account
                    ) VALUES (?, ?, ?, 'BotPass@2026', ?, 'buyer', ?, ?, ?, ?, 30000, 1)""",
                    (b_uname, buyer_name, b_email, pw_h, buyer_phone, buyer_addr, buyer_addr, init_wallet),
                )
                buyer_id = int(cur.lastrowid)
                try:
                    cur.execute(
                        """INSERT INTO bank_transactions (user_id, tx_type, amount, recipient_name, recipient_acc, note, status, created_at)
                           VALUES (?, 'TOPUP', ?, ?, 'NEXORA-PAY', 'Nạp tiền Ví Nexora Pay sẵn sàng mua sắm', 'SUCCESS', ?)""",
                        (buyer_id, init_wallet, buyer_name, now_str),
                    )
                except Exception:
                    pass
                _log("buyer_demand", "REGISTER_AND_TOPUP", f"👤 Khách hàng mới [{buyer_name}] ({buyer_addr}) đăng ký & nạp {int(init_wallet):,}₫ vào Ví Nexora Pay.")
            else:
                rb = cur.execute(
                    "SELECT id, full_name, COALESCE(shipping_address, address, 'TP. Hồ Chí Minh') AS addr, COALESCE(phone, '0912345678') AS ph, wallet_balance "
                    "FROM users WHERE is_bot_account = 1 AND role IN ('buyer', 'user') ORDER BY RANDOM() LIMIT 1"
                ).fetchone()
                if rb:
                    buyer_id = int(rb["id"])
                    buyer_name = str(rb["full_name"])
                    buyer_addr = str(rb["addr"])
                    buyer_phone = str(rb["ph"])
                    if float(rb["wallet_balance"] or 0) < 25000000:
                        cur.execute("UPDATE users SET wallet_balance = wallet_balance + 50000000 WHERE id = ?", (buyer_id,))

            if not buyer_id:
                return None

            # Browse + Wishlist + Price Watchlist + Cart + Daily Checkin / Farm
            prod = cur.execute("SELECT id, name, category, price, seller_id FROM products WHERE stock > 0 ORDER BY RANDOM() LIMIT 1").fetchone()
            if prod and int(cfg.get("auto_social_engagement") or 0) == 1:
                pid = int(prod["id"])
                try:
                    cur.execute(
                        "INSERT INTO user_behavior_logs (user_id, product_id, action_type, search_keyword, created_at) VALUES (?, ?, 'view', ?, ?)",
                        (buyer_id, pid, str(prod["category"] or "gpu"), now_str),
                    )
                except Exception:
                    pass
                roll = random.random()
                if roll < 0.34:
                    try:
                        cur.execute("INSERT OR IGNORE INTO user_favorites (user_id, product_id) VALUES (?, ?)", (buyer_id, pid))
                        cur.execute(
                            "INSERT OR IGNORE INTO user_price_watchlist (user_key, product_id, target_price, initial_price) VALUES (?, ?, ?, ?)",
                            (str(buyer_id), pid, round(float(prod["price"] or 0) * 0.94), float(prod["price"] or 0)),
                        )
                    except Exception:
                        pass
                    _log("buyer_demand", "WISHLIST_AND_WATCH", f"❤️ [{buyer_name}] lưu Yêu thích & đặt báo động giảm giá cho [{prod['name'][:44]}].")
                elif roll < 0.66:
                    try:
                        cur.execute(
                            "INSERT INTO user_cart_items (user_id, product_id, quantity) VALUES (?, ?, 1)",
                            (buyer_id, pid),
                        )
                    except Exception:
                        pass
                    try:
                        vr = cur.execute("SELECT code FROM vouchers WHERE COALESCE(is_active, 1) = 1 ORDER BY RANDOM() LIMIT 1").fetchone()
                        if vr:
                            cur.execute("INSERT OR IGNORE INTO user_vouchers (user_id, voucher_code) VALUES (?, ?)", (buyer_id, vr["code"]))
                    except Exception:
                        pass
                    _log("buyer_demand", "CART_AND_VOUCHER", f"🛒 [{buyer_name}] thêm [{prod['name'][:42]}] vào Giỏ hàng & săn mã ưu đãi.")
                else:
                    # Store Chat AI pre-sale question
                    try:
                        s_id = int(prod["seller_id"] or 2)
                        cur.execute(
                            "INSERT INTO store_chat_sessions (buyer_id, seller_id, buyer_name, store_name, chat_mode, updated_at) VALUES (?, ?, ?, ?, 'ai', ?)",
                            (buyer_id, s_id, buyer_name, f"Gian hàng #{s_id}", now_str),
                        )
                        chat_sid = int(cur.lastrowid)
                        q_txt = random.choice(REALISTIC_CHAT_QUESTIONS)
                        a_txt = f"Chào {buyer_name}, mẫu [{prod['name'][:38]}] hiện đang sẵn hàng chính hãng (giá {int(float(prod['price'] or 0)):,}₫), hỗ trợ bảo hành điện tử 36 tháng và bảo lãnh Escrow 100% ạ!"
                        cur.execute(
                            "INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message, created_at) VALUES (?, 'buyer', ?, ?, ?)",
                            (chat_sid, buyer_name, q_txt, now_str),
                        )
                        cur.execute(
                            "INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message, created_at) VALUES (?, 'seller_ai', 'Trợ Lý AI Gian Hàng', ?, ?)",
                            (chat_sid, a_txt, now_str),
                        )
                        _log("chat_ai", "STORE_CHAT_CONSULT", f"💬 [{buyer_name}] hỏi tư vấn [{prod['name'][:36]}] → Trợ lý AI Gian hàng phản hồi tức thì.")
                    except Exception:
                        pass

            return (buyer_id, buyer_name, buyer_addr, buyer_phone)

        def _step_checkout_order(buyer_tuple):
            if int(cfg.get("auto_place_orders") or 0) != 1 or not buyer_tuple:
                return
            buyer_id, buyer_name, buyer_addr, buyer_phone = buyer_tuple
            prod = cur.execute(
                "SELECT id, seller_id, name, brand, category, price, stock, COALESCE(cargo_class, 'standard') AS cargo_class, "
                "COALESCE(weight_kg, 1.5) AS weight_kg, COALESCE(requires_installation, 0) AS requires_installation "
                "FROM products WHERE stock > 0 ORDER BY RANDOM() LIMIT 1"
            ).fetchone()
            if not prod:
                return
            cc = str(prod["cargo_class"] or "standard")
            if cc not in _v195_mod.CARGO_CLASSES:
                cc, _, _ = _v195_mod._infer_cargo_class_for_product(prod["name"], prod["category"], float(prod["price"] or 0))
            meta = _v195_mod.CARGO_CLASSES[cc]
            if cc == "oversized_heavy":
                s_mode, s_tier, s_title, s_fee = "shop_fleet", "SHOP_FLEET", "Đội Giao Lắp Kỹ Thuật Riêng Của Shop", 0.0
            elif cc == "high_value_gpu":
                s_mode, s_tier, s_title, s_fee = "partner_fleet", "T3_ELITE_HIGHVAL", "NX Express Elite Két Sắt Chống Sốc", 65000.0
            elif cc == "fragile_tech":
                s_mode, s_tier, s_title, s_fee = "partner_fleet", "T2_PRO_FRAGILE", "NX Express Pro Hàng Dễ Vỡ", 42000.0
            else:
                s_mode, s_tier, s_title, s_fee = "partner_fleet", "T1_STANDARD", "NX Express Tiêu Chuẩn 2H", 28000.0

            sh_row = cur.execute("SELECT id, full_name FROM shippers WHERE tier_code = ? AND is_active = 1 LIMIT 1", (s_tier,)).fetchone()
            sh_id = int(sh_row["id"]) if sh_row else 0
            if sh_row and sh_row["full_name"]:
                s_title = str(sh_row["full_name"])

            subtotal = float(prod["price"] or 1000000)
            total = subtotal + s_fee
            cur.execute(
                """INSERT INTO orders (
                    buyer_id, customer_name, phone, shipping_address, payment_method,
                    subtotal_amount, total_amount, transfer_confirmed, status, escrow_status,
                    cargo_class, cargo_rule_mode, shipper_mode, shipper_id, shipper_tier,
                    shipper_name, carrier_name, shipping_fee, is_bot_order, logistics_stage, created_at
                ) VALUES (?, ?, ?, ?, 'nexora_pay_escrow',
                          ?, ?, 1, 'confirmed', 'holding', ?, ?, ?, ?, ?, ?, ?, ?, 1, 'ESCROW_LOCKED', ?)""",
                (
                    buyer_id, buyer_name, buyer_phone, buyer_addr, subtotal, total,
                    cc, meta["enforcement_mode"], s_mode, sh_id, s_tier, s_title, s_title, s_fee, now_str,
                ),
            )
            oid = int(cur.lastrowid)
            cur.execute("UPDATE orders SET tracking_code = ? WHERE id = ?", (f"NXVN{now_dt.strftime('%Y%m%d')}{oid:04d}B", oid))
            cur.execute(
                """INSERT INTO order_items (order_id, product_id, seller_id, quantity, unit_price, product_name_snapshot)
                   VALUES (?, ?, ?, 1, ?, ?)""",
                (oid, int(prod["id"]), int(prod["seller_id"] or 2), subtotal, prod["name"]),
            )
            cur.execute("UPDATE products SET stock = MAX(0, COALESCE(stock, 1) - 1) WHERE id = ?", (int(prod["id"]),))
            cur.execute("DELETE FROM user_cart_items WHERE user_id = ? AND product_id = ?", (buyer_id, int(prod["id"])))
            try:
                cur.execute(
                    """INSERT INTO bank_transactions (user_id, tx_type, amount, recipient_name, recipient_acc, note, status, created_at)
                       VALUES (?, 'ESCROW_HOLD', ?, 'Quỹ Bảo Lãnh Nexora Escrow', ?, ?, 'SUCCESS', ?)""",
                    (buyer_id, -total, f"#NVD-{oid}", f"Thanh toán bảo lãnh đơn hàng #NVD-{oid}", now_str),
                )
            except Exception:
                pass
            _log(
                "order_escrow",
                "PLACE_ESCROW_ORDER",
                f"🧾 [{buyer_name}] chốt đơn #NVD-{oid} [{prod['name'][:40]}] • Hàng [{cc}] → Shipper [{s_tier}] ({int(total):,}₫ đã khóa Escrow).",
            )

        def _step_logistics_warranty_and_review():
            # Advance active bot orders through the 6-stage delivery pipeline -> Warranty Passport -> 5-Star Review!
            ord_row = cur.execute(
                "SELECT id, buyer_id, customer_name, total_amount, status, logistics_stage, shipper_name "
                "FROM orders WHERE is_bot_order = 1 AND status IN ('pending', 'confirmed', 'shipping', 'delivered') "
                "ORDER BY RANDOM() LIMIT 1"
            ).fetchone()
            if not ord_row:
                return
            oid = int(ord_row["id"])
            st = str(ord_row["status"] or "confirmed").lower()
            if st in ("pending", "confirmed"):
                cur.execute(
                    "UPDATE orders SET status = 'shipping', logistics_stage = 'OUT_FOR_DELIVERY' WHERE id = ?",
                    (oid,),
                )
                _log("shipper_logistics", "ADVANCE_SHIPPING", f"🚚 Vận đơn #NVD-{oid} đang được [{ord_row['shipper_name'] or 'NX Express'}] giao trên tuyến đến [{ord_row['customer_name']}].")
            elif st in ("shipping", "delivered"):
                cur.execute(
                    "UPDATE orders SET status = 'completed', escrow_status = 'released', logistics_stage = 'ESCROW_RELEASED' WHERE id = ?",
                    (oid,),
                )
                oi = cur.execute(
                    "SELECT oi.product_id, oi.seller_id, oi.product_name_snapshot, p.brand, p.category "
                    "FROM order_items oi LEFT JOIN products p ON oi.product_id = p.id WHERE oi.order_id = ? LIMIT 1",
                    (oid,),
                ).fetchone()
                if oi:
                    seller_uid = int(oi["seller_id"] or 2)
                    net_payout = round(float(ord_row["total_amount"] or 0) * 0.955)
                    cur.execute("UPDATE users SET wallet_balance = COALESCE(wallet_balance, 0) + ? WHERE id = ?", (net_payout, seller_uid))
                    # Mint Electronic Warranty Passport SHA-256!
                    sn_code = f"NX-SN-2026-{oid:04d}{secrets.randbelow(899)+100}"
                    p_title = str(oi["product_name_snapshot"] or "Thiết bị chính hãng")
                    p_brand = str(oi["brand"] or "Nexora Official")
                    p_cat = str(oi["category"] or "gpu")
                    h_root = _sha256_hex(f"{sn_code}:{oid}:{ord_row['buyer_id']}:{now_str}")
                    try:
                        cur.execute(
                            """INSERT INTO user_hardware_garage (
                                user_id, order_id, product_id, product_name, brand, category,
                                serial_no, purchase_date, warranty_months, status, merkle_root
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 36, 'active', ?)""",
                            (int(ord_row["buyer_id"] or 1), oid, int(oi["product_id"] or 1), p_title, p_brand, p_cat, sn_code, now_str[:10], h_root),
                        )
                    except Exception:
                        pass
                    # Leave realistic 5-star buyer review!
                    try:
                        rev_txt = random.choice(REALISTIC_REVIEWS)
                        stars = random.choice([5, 5, 5, 4])
                        cur.execute(
                            """INSERT INTO product_reviews (product_id, user_id, user_name, rating, comment, created_at)
                               VALUES (?, ?, ?, ?, ?, ?)""",
                            (int(oi["product_id"] or 1), int(ord_row["buyer_id"] or 1), str(ord_row["customer_name"]), stars, rev_txt, now_str),
                        )
                    except Exception:
                        pass
                    _log(
                        "aftersales_warranty",
                        "DELIVERED_WARRANTY_REVIEW",
                        f"✅ Giao thành công #NVD-{oid}: Giải ngân {int(net_payout):,}₫ về Shop • Cấp Hộ chiếu Bảo hành [{sn_code}] & Đánh giá 5★.",
                    )

        def _step_auction_robin_hood(buyer_tuple):
            if int(cfg.get("auto_auction_bids") or 0) != 1 or not buyer_tuple:
                return
            buyer_id, buyer_name, _, _ = buyer_tuple
            au = cur.execute("SELECT id, item_name, current_price, bid_step FROM auctions WHERE status = 'active' ORDER BY RANDOM() LIMIT 1").fetchone()
            if not au:
                return
            step_amt = max(50000.0, float(au["bid_step"] or 100000))
            next_bid = float(au["current_price"] or 2000000) + step_amt
            cur.execute(
                "UPDATE auctions SET current_price = ?, highest_bidder_id = ?, highest_bidder_name = ? WHERE id = ?",
                (next_bid, buyer_id, buyer_name, int(au["id"])),
            )
            try:
                cur.execute(
                    "INSERT INTO auction_bids (auction_id, bidder_id, bidder_name, bid_amount) VALUES (?, ?, ?, ?)",
                    (int(au["id"]), buyer_id, buyer_name, next_bid),
                )
            except Exception:
                pass
            # Credit auction fee increment into Robin Hood Fund ledger
            fee_inc = round(step_amt * 0.08)
            try:
                cur.execute(
                    """INSERT INTO platform_fund_ledger (tx_type, source_module, amount, subsidy_allocated, voucher_allocated, reserve_allocated, actor, note, created_at)
                       VALUES ('AUCTION_FEE_INFLOW', 'realtime_auction', ?, ?, ?, ?, ?, ?, ?)""",
                    (fee_inc, round(fee_inc * 0.45), round(fee_inc * 0.40), round(fee_inc * 0.15), buyer_name, f"Phí bước giá đấu giá #{au['id']}", now_str),
                )
            except Exception:
                pass
            _log(
                "robin_hood_auction",
                "AUCTION_BID_FUND",
                f"🔨 [{buyer_name}] trả giá {int(next_bid):,}₫ cho phiên đấu giá #{au['id']} [{str(au['item_name'])[:36]}] → trích phí vào Quỹ Robin Hood.",
            )

        if full_sweep:
            _step_seller_and_new_product()
            bt = _step_buyer_and_demand_signals()
            _step_supply_demand_price_and_restock()
            _step_checkout_order(bt)
            _step_logistics_warranty_and_review()
            _step_auction_robin_hood(bt)
        else:
            # Real-time stochastic event selection weighted by market state & time-of-day
            bt = _step_buyer_and_demand_signals()
            r_pick = random.random()
            if r_pick < 0.22:
                _step_seller_and_new_product()
            elif r_pick < 0.46:
                _step_supply_demand_price_and_restock()
            elif r_pick < 0.74:
                _step_checkout_order(bt)
            elif r_pick < 0.90:
                _step_logistics_warranty_and_review()
            else:
                _step_auction_robin_hood(bt)

        # Keep log table bounded (max 400 rows) for safe 24/7 VPS uptime!
        cur.execute(
            "DELETE FROM ecosystem_bot_logs WHERE id NOT IN (SELECT id FROM ecosystem_bot_logs ORDER BY id DESC LIMIT 400)"
        )
        cur.execute(
            "UPDATE ecosystem_bot_config SET total_ticks = ?, last_tick_at = ?, updated_at = ? WHERE id = 1",
            (tick_no, now_str, now_str),
        )
        conn.commit()

        now_mono = time.time()
        global _LAST_EVENT_TS, _LIVE_EVENTS_PER_MIN
        _LAST_EVENT_TS = now_mono
        _RECENT_EVENT_TIMESTAMPS.append(now_mono)
        cutoff = now_mono - 60.0
        while _RECENT_EVENT_TIMESTAMPS and _RECENT_EVENT_TIMESTAMPS[0] < cutoff:
            _RECENT_EVENT_TIMESTAMPS.pop(0)
        _LIVE_EVENTS_PER_MIN = round(float(len(_RECENT_EVENT_TIMESTAMPS)), 1)

        if actions_done:
            publish_domain_event(
                "REALTIME_MARKET_ACTIVITY",
                source_service="svc_admin_ops",
                payload={"event_no": tick_no, "action": actions_done[0]["action"], "actor": actor},
                target_service="*",
            )

        return {"ok": True, "tick_no": tick_no, "actor": actor, "actions": actions_done, "timestamp": now_str}
    except Exception as ex:
        return {"ok": False, "error": str(ex)}
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
        _SIM_ACTION_LOCK.release()


def _record_ohlc_candle(cur, product_id: int, open_p: float, close_p: float):
    try:
        high_p = round(max(open_p, close_p) * 1.008)
        low_p = round(min(open_p, close_p) * 0.992)
        vn_avg = round(close_p * 1.06)
        day_lbl = datetime.now(VN_TZ).strftime("%m-%d %H:%M")
        cur.execute(
            """INSERT INTO market_price_history (product_id, day_label, open_price, high_price, low_price, close_price, vn_market_avg_price, volume)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (product_id, day_lbl, open_p, high_p, low_p, close_p, vn_avg, random.randint(12, 95)),
        )
    except Exception:
        pass


def _build_v205_full_status(cur) -> dict:
    cur.execute("SELECT * FROM ecosystem_bot_config WHERE id = 1")
    cfg = dict(cur.fetchone())
    enabled = bool(int(cfg.get("enabled") or 0))
    t_mode = str(cfg.get("traffic_mode") or "auto_24_7")
    spd = float(cfg.get("speed_multiplier") or 1.0)

    traffic = _compute_circadian_traffic_state(t_mode, spd)
    sd_matrix = analyze_market_supply_demand(cur, traffic["load_factor"])

    bot_sellers = int(cur.execute("SELECT COUNT(*) FROM users WHERE is_bot_account = 1 AND role = 'seller'").fetchone()[0] or 0)
    bot_buyers = int(cur.execute("SELECT COUNT(*) FROM users WHERE is_bot_account = 1 AND role IN ('buyer', 'user')").fetchone()[0] or 0)
    bot_products = int(cur.execute("SELECT COUNT(*) FROM products WHERE is_bot_product = 1").fetchone()[0] or 0)
    bot_orders = int(cur.execute("SELECT COUNT(*) FROM orders WHERE is_bot_order = 1").fetchone()[0] or 0)
    completed_orders = int(cur.execute("SELECT COUNT(*) FROM orders WHERE is_bot_order = 1 AND status = 'completed'").fetchone()[0] or 0)
    in_transit_orders = int(cur.execute("SELECT COUNT(*) FROM orders WHERE is_bot_order = 1 AND status IN ('confirmed', 'shipping')").fetchone()[0] or 0)

    warranties_cnt = 0
    reviews_cnt = 0
    try:
        warranties_cnt = int(cur.execute("SELECT COUNT(*) FROM user_hardware_garage WHERE serial_no LIKE 'NX-SN-2026-%'").fetchone()[0] or 0)
    except Exception:
        pass
    try:
        reviews_cnt = int(cur.execute("SELECT COUNT(*) FROM product_reviews").fetchone()[0] or 0)
    except Exception:
        pass

    logs = [dict(r) for r in cur.execute("SELECT * FROM ecosystem_bot_logs ORDER BY id DESC LIMIT 30").fetchall()]

    return {
        "ok": True,
        "engine": "NEXORA-REALTIME-24-7-SUPPLY-DEMAND-V20.5",
        "is_running_realtime": bool(enabled and _RUN_EVENT.is_set()),
        "config": {
            "enabled": enabled,
            "traffic_mode": t_mode,
            "speed_multiplier": spd,
            "interval_sec": int(cfg.get("interval_sec") or 45),
            "auto_register_seller": bool(int(cfg.get("auto_register_seller") or 0)),
            "auto_register_buyer": bool(int(cfg.get("auto_register_buyer") or 0)),
            "auto_place_orders": bool(int(cfg.get("auto_place_orders") or 0)),
            "auto_auction_bids": bool(int(cfg.get("auto_auction_bids") or 0)),
            "auto_social_engagement": bool(int(cfg.get("auto_social_engagement") or 0)),
            "max_bot_sellers": int(cfg.get("max_bot_sellers") or 12),
            "max_bot_buyers": int(cfg.get("max_bot_buyers") or 25),
            "total_ticks": int(cfg.get("total_ticks") or 0),
            "last_tick_at": cfg.get("last_tick_at") or "",
            "updated_by": cfg.get("updated_by") or "admin",
        },
        "stats": {
            "bot_sellers": bot_sellers,
            "bot_buyers": bot_buyers,
            "bot_products": bot_products,
            "bot_orders": bot_orders,
            "completed_orders": completed_orders,
            "in_transit_orders": in_transit_orders,
            "warranties_minted": warranties_cnt,
            "total_reviews": reviews_cnt,
            "live_events_last_60s": _LIVE_EVENTS_PER_MIN if enabled else 0.0,
            "log_count": len(logs),
        },
        "traffic_24_7": traffic,
        "supply_demand_matrix": sd_matrix,
        "logs": logs,
    }


def _start_realtime_worker_once(get_conn):
    global _WORKER_STARTED
    with _SIM_LOCK:
        if _WORKER_STARTED:
            return
        _WORKER_STARTED = True

        # Sync initial enabled state from DB (supports 24/7 auto-resume on server reboot!)
        try:
            c0 = get_conn()
            r0 = c0.execute("SELECT enabled FROM ecosystem_bot_config WHERE id = 1").fetchone()
            c0.close()
            if r0 and int(r0["enabled"] or 0) == 1:
                _STOP_SIGNAL.clear()
                _RUN_EVENT.set()
        except Exception:
            pass

        def _realtime_stream_loop():
            while True:
                # Sleep with zero CPU when stopped; wakes up in < 20ms as soon as Start is clicked!
                _RUN_EVENT.wait()
                if _STOP_SIGNAL.is_set():
                    _RUN_EVENT.clear()
                    continue

                # Verify DB flag & compute stochastic Poisson inter-arrival delay
                wait_sec = 3.0
                try:
                    c_chk = get_conn()
                    row_cfg = c_chk.execute(
                        "SELECT enabled, COALESCE(traffic_mode, 'auto_24_7') AS tm, COALESCE(speed_multiplier, 1.0) AS sp "
                        "FROM ecosystem_bot_config WHERE id = 1"
                    ).fetchone()
                    c_chk.close()
                    if not row_cfg or int(row_cfg["enabled"] or 0) != 1:
                        _RUN_EVENT.clear()
                        continue
                    tr = _compute_circadian_traffic_state(row_cfg["tm"], float(row_cfg["sp"] or 1.0))
                    rate_per_sec = max(0.08, tr["target_events_per_min"] / 60.0)
                    # Exponential inter-arrival time (true continuous-time Poisson process!)
                    wait_sec = max(0.85, min(12.0, random.expovariate(rate_per_sec)))
                except Exception:
                    wait_sec = 3.0

                if not _STOP_SIGNAL.is_set() and _RUN_EVENT.is_set():
                    _execute_realtime_micro_step(get_conn, actor="realtime_24_7", full_sweep=False)

                # Cooperative interruptible wait: responds to Stop button in < 100ms!
                if _STOP_SIGNAL.wait(timeout=wait_sec):
                    _RUN_EVENT.clear()

        th = threading.Thread(target=_realtime_stream_loop, name="NexoraRealtime24x7Simulator", daemon=True)
        th.start()


def register_v205_realtime_market_simulator(app, get_conn):
    ensure_v205_simulator_schema_and_clean_legacy(get_conn)
    _start_realtime_worker_once(get_conn)

    def _require_admin(cur):
        uid = session.get("user_id")
        if not uid:
            return None, (jsonify({"ok": False, "require_login": True, "error": "Cần đăng nhập Quản trị viên (Admin)!"}), 401)
        r = cur.execute("SELECT * FROM users WHERE id = ? LIMIT 1", (int(uid),)).fetchone()
        if not r or str(r["role"] or "").strip().lower() != "admin":
            return None, (jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Admin mới có quyền điều khiển Mô phỏng Sàn Real-Time 24/7!"}), 403)
        return dict(r), None

    @app.route("/api/admin-dispute/ecosystem-bot/status", methods=["GET"])
    def v205_ecosystem_bot_status():
        conn = get_conn()
        cur = conn.cursor()
        u, err = _require_admin(cur)
        if err:
            conn.close()
            return err
        payload = _build_v205_full_status(cur)
        conn.close()
        return jsonify(payload), 200

    @app.route("/api/admin-dispute/ecosystem-bot/supply-demand", methods=["GET"])
    def v205_ecosystem_bot_supply_demand():
        conn = get_conn()
        cur = conn.cursor()
        u, err = _require_admin(cur)
        if err:
            conn.close()
            return err
        cfg = dict(cur.execute("SELECT * FROM ecosystem_bot_config WHERE id = 1").fetchone())
        tr = _compute_circadian_traffic_state(cfg.get("traffic_mode") or "auto_24_7", float(cfg.get("speed_multiplier") or 1.0))
        sd = analyze_market_supply_demand(cur, tr["load_factor"])
        conn.close()
        return jsonify({"ok": True, "traffic_24_7": tr, "supply_demand_matrix": sd}), 200

    @app.route("/api/admin-dispute/ecosystem-bot/start", methods=["POST"])
    def v205_ecosystem_bot_start():
        conn = get_conn()
        cur = conn.cursor()
        u, err = _require_admin(cur)
        if err:
            conn.close()
            return err
        data = request.get_json(silent=True) or {}
        curr = dict(cur.execute("SELECT * FROM ecosystem_bot_config WHERE id = 1").fetchone())
        t_mode = str(data.get("traffic_mode") or curr.get("traffic_mode") or "auto_24_7").strip().lower()
        if t_mode not in ("auto_24_7", "peak_rush", "normal_day", "late_night"):
            t_mode = "auto_24_7"
        spd = max(0.5, min(5.0, float(data.get("speed_multiplier") or curr.get("speed_multiplier") or 1.0)))
        now_str = datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")

        cur.execute(
            """UPDATE ecosystem_bot_config
               SET enabled = 1, traffic_mode = ?, speed_multiplier = ?, updated_by = ?, updated_at = ?
               WHERE id = 1""",
            (t_mode, spd, u.get("username") or "admin", now_str),
        )
        cur.execute(
            "INSERT INTO ecosystem_bot_logs (tick_no, bot_type, action, detail, created_at) VALUES (?, 'admin_ctl', 'REALTIME_START', ?, ?)",
            (int(curr.get("total_ticks") or 0), f"▶ Admin [{u.get('username')}] BẬT dòng mô phỏng Real-Time 24/7 (Chế độ: {t_mode}, Tốc độ: {spd}x).", now_str),
        )
        conn.commit()
        conn.close()

        # Immediately arm real-time stream AND trigger 1 immediate micro-event so Admin sees instant live feedback!
        _STOP_SIGNAL.clear()
        _RUN_EVENT.set()
        _execute_realtime_micro_step(get_conn, actor=f"start:{u.get('username')}", full_sweep=False)

        c2 = get_conn()
        payload = _build_v205_full_status(c2.cursor())
        c2.close()
        payload["message"] = f"🟢 Đã BẬT chạy Real-Time 24/7 (Chế độ: {payload['traffic_24_7']['regime_label']} • Tốc độ {spd}x)! Bạn có thể bấm Dừng bất cứ lúc nào."
        return jsonify(payload), 200

    @app.route("/api/admin-dispute/ecosystem-bot/stop", methods=["POST"])
    def v205_ecosystem_bot_stop():
        conn = get_conn()
        cur = conn.cursor()
        u, err = _require_admin(cur)
        if err:
            conn.close()
            return err

        # Halt real-time worker instantaneously (< 100ms)
        _STOP_SIGNAL.set()
        _RUN_EVENT.clear()

        curr = dict(cur.execute("SELECT * FROM ecosystem_bot_config WHERE id = 1").fetchone())
        now_str = datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            "UPDATE ecosystem_bot_config SET enabled = 0, updated_by = ?, updated_at = ? WHERE id = 1",
            (u.get("username") or "admin", now_str),
        )
        cur.execute(
            "INSERT INTO ecosystem_bot_logs (tick_no, bot_type, action, detail, created_at) VALUES (?, 'admin_ctl', 'REALTIME_STOP', ?, ?)",
            (int(curr.get("total_ticks") or 0), f"⏹ Admin [{u.get('username')}] đã DỪNG NGAY dòng mô phỏng Real-Time (có thể bấm Chạy lại bất cứ lúc nào).", now_str),
        )
        conn.commit()
        payload = _build_v205_full_status(cur)
        conn.close()
        payload["message"] = "⏹ Đã DỪNG NGAY LẬP TỨC dòng mô phỏng Real-Time! Toàn bộ trạng thái thị trường được giữ nguyên để bạn Chạy lại bất cứ lúc nào."
        return jsonify(payload), 200

    @app.route("/api/admin-dispute/ecosystem-bot/config", methods=["POST"])
    def v205_ecosystem_bot_config():
        conn = get_conn()
        cur = conn.cursor()
        u, err = _require_admin(cur)
        if err:
            conn.close()
            return err
        data = request.get_json(silent=True) or {}
        curr = dict(cur.execute("SELECT * FROM ecosystem_bot_config WHERE id = 1").fetchone())

        enabled = 1 if data.get("enabled", bool(curr.get("enabled"))) else 0
        t_mode = str(data.get("traffic_mode") or curr.get("traffic_mode") or "auto_24_7").strip().lower()
        if t_mode not in ("auto_24_7", "peak_rush", "normal_day", "late_night"):
            t_mode = "auto_24_7"
        spd = max(0.5, min(5.0, float(data.get("speed_multiplier") if data.get("speed_multiplier") is not None else (curr.get("speed_multiplier") or 1.0))))
        interval_sec = max(5, min(300, int(data.get("interval_sec", curr.get("interval_sec") or 45))))
        auto_seller = 1 if data.get("auto_register_seller", bool(curr.get("auto_register_seller", 1))) else 0
        auto_buyer = 1 if data.get("auto_register_buyer", bool(curr.get("auto_register_buyer", 1))) else 0
        auto_orders = 1 if data.get("auto_place_orders", bool(curr.get("auto_place_orders", 1))) else 0
        auto_bids = 1 if data.get("auto_auction_bids", bool(curr.get("auto_auction_bids", 1))) else 0
        auto_social = 1 if data.get("auto_social_engagement", bool(curr.get("auto_social_engagement", 1))) else 0
        max_s = max(1, min(80, int(data.get("max_bot_sellers", curr.get("max_bot_sellers") or 12))))
        max_b = max(1, min(200, int(data.get("max_bot_buyers", curr.get("max_bot_buyers") or 25))))
        now_str = datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")

        cur.execute(
            """UPDATE ecosystem_bot_config
               SET enabled = ?, traffic_mode = ?, speed_multiplier = ?, interval_sec = ?,
                   auto_register_seller = ?, auto_register_buyer = ?, auto_place_orders = ?,
                   auto_auction_bids = ?, auto_social_engagement = ?,
                   max_bot_sellers = ?, max_bot_buyers = ?, updated_by = ?, updated_at = ?
               WHERE id = 1""",
            (enabled, t_mode, spd, interval_sec, auto_seller, auto_buyer, auto_orders, auto_bids, auto_social, max_s, max_b, u.get("username") or "admin", now_str),
        )
        conn.commit()
        if enabled:
            _STOP_SIGNAL.clear()
            _RUN_EVENT.set()
        else:
            _STOP_SIGNAL.set()
            _RUN_EVENT.clear()

        payload = _build_v205_full_status(cur)
        conn.close()
        payload["message"] = f"✅ Đã cập nhật cấu hình Real-Time 24/7 ({'ĐANG CHẠY' if enabled else 'ĐANG DỪNG'} • Chế độ {t_mode} • Tốc độ {spd}x)!"
        return jsonify(payload), 200

    @app.route("/api/admin-dispute/ecosystem-bot/run-tick", methods=["POST"])
    def v205_ecosystem_bot_run_full_sweep():
        conn = get_conn()
        cur = conn.cursor()
        u, err = _require_admin(cur)
        if err:
            conn.close()
            return err
        conn.close()

        tick_res = _execute_realtime_micro_step(get_conn, actor=f"admin_burst:{u.get('username')}", full_sweep=True)
        c2 = get_conn()
        payload = _build_v205_full_status(c2.cursor())
        c2.close()
        payload["tick_result"] = tick_res
        payload["message"] = (
            f"⚡ Đã kích hoạt tức thì 1 đợt giao dịch toàn sàn (#{tick_res.get('tick_no')}) — hoàn thành {len(tick_res.get('actions') or [])} nghiệp vụ Cung–Cầu!"
            if tick_res.get("ok") else (tick_res.get("error") or tick_res.get("message") or "Đang bận xử lý")
        )
        return jsonify(payload), 200

    @app.route("/api/admin-dispute/ecosystem-bot/purge", methods=["POST"])
    def v205_ecosystem_bot_purge():
        conn = get_conn()
        cur = conn.cursor()
        u, err = _require_admin(cur)
        if err:
            conn.close()
            return err

        # Always stop real-time stream immediately before purging
        _STOP_SIGNAL.set()
        _RUN_EVENT.clear()

        bot_uids = [int(r["id"]) for r in cur.execute("SELECT id FROM users WHERE is_bot_account = 1").fetchall()]
        bot_oids = [int(r["id"]) for r in cur.execute("SELECT id FROM orders WHERE is_bot_order = 1").fetchall()]
        bot_pids = [int(r["id"]) for r in cur.execute("SELECT id FROM products WHERE is_bot_product = 1").fetchall()]

        if bot_oids:
            ph_o = ",".join("?" for _ in bot_oids)
            cur.execute(f"DELETE FROM order_items WHERE order_id IN ({ph_o})", tuple(bot_oids))
            try:
                cur.execute(f"DELETE FROM user_hardware_garage WHERE order_id IN ({ph_o})", tuple(bot_oids))
            except Exception:
                pass
            cur.execute(f"DELETE FROM orders WHERE id IN ({ph_o})", tuple(bot_oids))

        if bot_pids:
            ph_p = ",".join("?" for _ in bot_pids)
            for tbl_p in ("market_price_history", "product_reviews", "user_favorites", "user_price_watchlist", "user_cart_items"):
                try:
                    cur.execute(f"DELETE FROM {tbl_p} WHERE product_id IN ({ph_p})", tuple(bot_pids))
                except Exception:
                    pass
            cur.execute("DELETE FROM products WHERE is_bot_product = 1")

        if bot_uids:
            ph_u = ",".join("?" for _ in bot_uids)
            for tbl_u, col_u in [
                ("user_vouchers", "user_id"),
                ("auction_bids", "bidder_id"),
                ("user_favorites", "user_id"),
                ("user_cart_items", "user_id"),
                ("user_behavior_logs", "user_id"),
                ("product_reviews", "user_id"),
                ("bank_transactions", "user_id"),
                ("store_chat_sessions", "buyer_id"),
            ]:
                try:
                    cur.execute(f"DELETE FROM {tbl_u} WHERE {col_u} IN ({ph_u})", tuple(bot_uids))
                except Exception:
                    pass
            cur.execute(f"DELETE FROM users WHERE id IN ({ph_u}) AND is_bot_account = 1", tuple(bot_uids))

        cur.execute("DELETE FROM ecosystem_bot_logs")
        cur.execute("UPDATE ecosystem_bot_config SET enabled = 0, total_ticks = 0, last_tick_at = '' WHERE id = 1")
        conn.commit()
        payload = _build_v205_full_status(cur)
        conn.close()
        payload["purged"] = {"bot_users": len(bot_uids), "bot_products": len(bot_pids), "bot_orders": len(bot_oids)}
        payload["message"] = f"🧹 Đã dừng & dọn sạch {len(bot_uids)} tài khoản Bot, {len(bot_pids)} SP mới & {len(bot_oids)} đơn hàng Bot (giữ nguyên 100% dữ liệu gốc)!"
        return jsonify(payload), 200
