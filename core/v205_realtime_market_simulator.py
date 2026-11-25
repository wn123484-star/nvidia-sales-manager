# -*- coding: utf-8 -*-
"""
core/v205_realtime_market_simulator.py
===============================================================================
NEXORA MALL V20.6 — 24/7 MULTI-PERSONA REAL-TIME SUPPLY-DEMAND MARKET SIMULATOR
===============================================================================
Nâng cấp toàn diện cho vận hành Server 24/7 thực tế:
1. Đường cong lưu lượng 24 giờ chi tiết (UTC+7 + hệ số cuối tuần T7/CN):
   - Mỗi khung giờ (00h -> 23h) có mật độ khách & trọng số hành vi riêng biệt:
     • Đêm khuya (00h–05h): Vắng khách (0.12x–0.22x), chủ yếu tự cân bằng kho/giá đêm.
     • Sáng sớm (06h–08h): Điểm danh nhận Xu, tưới cây Nông trại, săn mã, xem giá.
     • Hành chính sáng (09h–11h): Mở Shop mới, tung SP mới, khách công sở hỏi AI & đặt đơn.
     • Cao điểm trưa (11h30–13h30): Flash Sale trưa, quét VietQR chốt đơn nhanh (1.58x).
     • Buổi chiều (14h–17h): Shipper giao vận 6 chặng, cấp Bảo hành SHA-256, đánh giá 5★.
     • Chập tối & Giờ Vàng (18h–22h59): Đông khách đỉnh điểm (1.98x), Build PC, Đấu giá
       Robin Hood sôi động, Thu cũ Đổi mới & biến động Cung – Cầu mạnh nhất trong ngày!
   - Hỗ trợ chế độ `cycle_24h_fast` (tua nhanh trọn vòng 24 giờ: 1 phút thực = 1 giờ ảo)
     để quan sát toàn bộ chu kỳ Đêm vắng → Trưa sôi động → Giờ Vàng tối ngay lập tức.
2. Dừng bất cứ lúc nào & Chạy lại bất cứ lúc nào (< 100ms) bằng `threading.Event`.
3. 06 Nhóm Hành Vi Khách Hàng (Personas) & 21 Kịch Bản Nghiệp Vụ Thực Tế trên 08 CSDL:
   - Thợ Săn Deal & Nông Trại, Game Thủ Build PC, VIP Đấu Giá Robin Hood,
     Gia Đình & Điện Máy Lớn, Khách Lướt Xem / Bỏ Giỏ, Khách Nâng Cấp Thu Cũ.
   - Đầy đủ vòng đời: Mở Shop + Đội xe → Tạo SP mới → Nhập kho → Cân bằng giá Cung-Cầu
     (OHLC + Watchlist Alert) → Quỹ Robin Hood tự phát hành Voucher → Nạp Ví & Điểm danh
     → Nông trại & Vòng quay → Tìm kiếm/So sánh/PC Builder → Bỏ giỏ/Săn mã → Chat AI Shop
     → Thanh toán VietQR + Escrow + Shipper 4 cấp → Giao hàng 6 chặng & Giải ngân →
     Hộ chiếu Bảo hành SHA-256 + Lịch bảo trì RMA → Thu cũ Đổi mới AI → Đánh giá 4–5★ →
     Đấu giá ký quỹ → Tỷ lệ thấp (~2.5%) Đối chất Trọng tài AI SOP-01!
===============================================================================
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import random
import re
import secrets
import threading
import time
from flask import jsonify, request, session
import core.v195_shipper_bot_otp as _v195_mod
from microservices.event_bus import publish_domain_event

_v195_mod._V205_REALTIME_ENGINE_ACTIVE = True

_SIM_LOCK = threading.Lock()
_SIM_ACTION_LOCK = threading.Lock()
_RUN_EVENT = threading.Event()
_STOP_SIGNAL = threading.Event()
_WORKER_STARTED = False
_SIM_BOOT_MONO = time.time()
_LAST_EVENT_TS = 0.0
_LIVE_EVENTS_PER_MIN = 0.0
_RECENT_EVENT_TIMESTAMPS = []

VN_TZ = timezone(timedelta(hours=7))

# 24-hour detailed traffic & behavioral-profile table (hour -> load, tier, desc, behavior weights)
# Weight order: [supply_new_prod, price_restock_eq, gamify_farm_checkin, browse_cart_chat, checkout_qr, logistics_warranty_review, auction_tradein_dispute]
HOURLY_TRAFFIC_CURVE_24H = {
    0:  (0.24, "low",    "Đêm khuya — Vắng khách, cú đêm lướt săn deal & kiểm kho",           [10, 26, 10, 20, 14, 10, 10]),
    1:  (0.16, "low",    "Rạng sáng — Rất ít khách, hệ thống tự cân bằng giá Cung–Cầu",      [12, 34, 8,  16, 10, 10, 10]),
    2:  (0.12, "low",    "Rạng sáng — Thấp điểm nhất 24h, kiểm kê & nhập kho tự động",       [14, 38, 6,  14, 10, 10, 8]),
    3:  (0.12, "low",    "Rạng sáng — Tối ưu tồn kho & chốt sổ dữ liệu đêm",                 [14, 38, 8,  14, 8,  10, 8]),
    4:  (0.17, "low",    "Sắp sáng — Lác đác khách đặt sớm & kích hoạt chiến dịch ngày mới", [14, 28, 14, 16, 10, 10, 8]),
    5:  (0.30, "low",    "Bình minh — Khách dậy sớm điểm danh, tưới cây Nông trại",           [10, 18, 30, 18, 10, 8,  6]),
    6:  (0.48, "normal", "Buổi sáng — Săn mã giảm giá đầu ngày, điểm danh & quay thưởng",    [10, 14, 30, 20, 12, 8,  6]),
    7:  (0.68, "normal", "Sáng đi làm — Lướt xem giá, lưu Yêu thích & theo dõi Watchlist",   [12, 14, 22, 24, 14, 8,  6]),
    8:  (0.90, "normal", "Đầu giờ làm việc — Shop mở cửa, tung sản phẩm mới & kiểm kho",     [24, 16, 12, 18, 16, 10, 4]),
    9:  (1.08, "normal", "Giờ hành chính sáng — Khách công sở hỏi Chat AI & đặt thiết bị",   [20, 14, 10, 22, 20, 10, 4]),
    10: (1.18, "normal", "Giữa sáng — Tương tác cao, Shipper nhận đơn & giao tuyến nội thành",[16, 14, 10, 20, 20, 14, 6]),
    11: (1.46, "busy",   "Cận trưa — Đông khách săn Flash Sale & gom giỏ hàng chuẩn bị chốt", [12, 16, 14, 20, 24, 10, 4]),
    12: (1.62, "busy",   "Cao điểm nghỉ trưa — Bùng nổ chốt đơn & thanh toán VietQR Escrow", [10, 14, 14, 16, 30, 10, 6]),
    13: (1.28, "busy",   "Đầu giờ chiều — Kho đóng gói hàng loạt & bàn giao Shipper 4 cấp",   [12, 12, 10, 16, 18, 26, 6]),
    14: (1.04, "normal", "Buổi chiều — Shipper giao 6 chặng, kích hoạt Bảo hành & đánh giá",  [12, 12, 8,  16, 16, 28, 8]),
    15: (1.00, "normal", "Giữa chiều — Khách nhận hàng đánh giá 5★, đặt lịch bảo trì RMA",   [12, 14, 10, 16, 16, 24, 8]),
    16: (1.10, "normal", "Cuối chiều — Nhập bổ sung tồn kho & điều tiết giá trước giờ vàng", [16, 22, 10, 16, 16, 14, 6]),
    17: (1.24, "busy",   "Tan tầm — Lượng khách online tăng nhanh, hỏi tư vấn cấu hình PC",   [12, 14, 12, 24, 20, 12, 6]),
    18: (1.42, "busy",   "Chập tối — Mua sắm gia đình, điện máy lớn & so sánh sản phẩm",      [12, 14, 12, 22, 24, 10, 6]),
    19: (1.68, "peak",   "Buổi tối — Đông khách, chốt đơn mạnh & tranh giá Đấu giá sớm",     [10, 14, 12, 18, 26, 10, 10]),
    20: (1.94, "peak",   "Giờ Vàng Tối — ĐÔNG KHÁCH ĐỈNH ĐIỂM TOÀN SÀN (Chốt đơn & Đấu giá)",[10, 16, 10, 16, 28, 8,  12]),
    21: (2.00, "peak",   "Giờ Vàng Đỉnh 21h — Bùng nổ giao dịch, Đấu giá Robin Hood & Sale",  [8,  16, 10, 16, 28, 8,  14]),
    22: (1.58, "busy",   "Đêm sôi động — Săn deal giờ chót, Thu cũ đổi mới & Đấu giá đêm",   [10, 16, 12, 18, 22, 10, 12]),
    23: (0.58, "normal", "Đêm muộn — Hạ nhiệt dần, hoàn tất đơn trễ & cân bằng tồn kho",      [10, 24, 14, 18, 14, 12, 8]),
}

BUYER_PERSONAS = [
    {"code": "deal_hunter",    "label": "🎯 Thợ Săn Deal & Nông Trại", "wallet": 28000000,  "pref_cats": ["keyboard", "ram", "fashion", "headphones"]},
    {"code": "pc_enthusiast",  "label": "🖥️ Game Thủ & Build PC AI",   "wallet": 95000000,  "pref_cats": ["gpu", "cpu", "mainboard", "ram"]},
    {"code": "vip_collector",  "label": "👑 VIP Đấu Giá Robin Hood",    "wallet": 180000000, "pref_cats": ["gpu", "cpu", "home_living"]},
    {"code": "home_office",    "label": "🏠 Gia Đình & Điện Máy Lớn",  "wallet": 72000000,  "pref_cats": ["home_living", "health_care", "headphones"]},
    {"code": "window_shopper", "label": "🔎 Khách Lướt Xem & So Sánh", "wallet": 35000000,  "pref_cats": ["gpu", "keyboard", "fashion", "health_care"]},
    {"code": "upgrader",       "label": "♻️ Khách Thu Cũ Đổi Mới",     "wallet": 65000000,  "pref_cats": ["gpu", "cpu", "mainboard"]},
]

CATEGORY_CATALOG_TEMPLATES = {
    "gpu": {
        "label": "Card Đồ Họa (GPU) & Màn Hình",
        "icon": "/api/settings/slot-icon/cat_gpu",
        "items": [
            ("Card Đồ Họa GeForce RTX 4070 Ti SUPER 16GB Triple-Fan", "NVIDIA", 23890000, "high_value_gpu", 2.9, 0),
            ("Card Đồ Họa GeForce RTX 4080 SUPER OC 16GB White", "ASUS ROG", 30990000, "high_value_gpu", 3.3, 0),
            ("Card Đồ Họa Radeon RX 7800 XT Nitro+ 16GB GDDR6", "AMD", 14290000, "fragile_tech", 2.4, 0),
            ("Màn Hình Gaming OLED 27 inch QHD 240Hz HDR TrueBlack", "LG", 17490000, "fragile_tech", 6.5, 0),
            ("Màn Hình Cong Đồ Họa 34 inch UWQHD 165Hz USB-C 90W", "Dell", 15990000, "fragile_tech", 8.2, 0),
            ("Card Đồ Họa AI Workstation RTX 4500 Ada 24GB ECC", "NVIDIA", 42900000, "high_value_gpu", 3.2, 0),
        ],
    },
    "cpu": {
        "label": "Vi Xử Lý (CPU) & Laptop",
        "icon": "/api/settings/slot-icon/cat_cpu",
        "items": [
            ("Vi Xử Lý Intel Core Ultra 7 265K 20 Nhân NPU AI", "Intel", 11290000, "standard", 0.5, 0),
            ("Vi Xử Lý AMD Ryzen 7 9800X3D 3D V-Cache Gaming", "AMD", 13290000, "standard", 0.5, 0),
            ("Laptop AI mỏng nhẹ OLED 14 inch 32GB RAM 1TB SSD", "ASUS ROG", 31990000, "high_value_gpu", 3.1, 0),
            ("Laptop Gaming Legion Pro 16 inch RTX 4070 240Hz", "Lenovo", 41990000, "high_value_gpu", 3.8, 0),
            ("Máy Chủ AI Rackmount Dual-Socket 4U Enterprise", "Dell", 88900000, "oversized_heavy", 46.0, 1),
        ],
    },
    "mainboard": {
        "label": "Mainboard, Nguồn & Tản Nhiệt",
        "icon": "/api/settings/slot-icon/cat_mainboard",
        "items": [
            ("Bo Mạch Chủ Z890 WiFi 7 PCIe 5.0 DDR5 Chính Hãng", "MSI", 7690000, "fragile_tech", 2.1, 0),
            ("Bo Mạch Chủ B650M AORUS Elite AX Socket AM5", "GIGABYTE", 4590000, "fragile_tech", 1.8, 0),
            ("Nguồn Máy Tính 1000W 80 Plus Gold Chuẩn ATX 3.1", "Corsair", 4490000, "standard", 2.6, 0),
            ("Tản Nhiệt Nước AIO 360mm Màn Hình IPS Hiển Thị Nhiệt Độ", "ASUS ROG", 5890000, "fragile_tech", 2.8, 0),
            ("Vỏ Case Kính Cường Lực Dual-Chamber Airflow Pro", "Corsair", 3290000, "fragile_tech", 9.8, 0),
        ],
    },
    "ram": {
        "label": "RAM DDR5 & Lưu Trữ SSD",
        "icon": "/api/settings/slot-icon/cat_ram",
        "items": [
            ("Kit RAM DDR5 32GB (2x16GB) 6000MHz CL30 RGB", "Kingston", 3150000, "standard", 0.3, 0),
            ("Kit RAM DDR5 64GB (2x32GB) 6400MHz Workstation", "Corsair", 6990000, "standard", 0.4, 0),
            ("Ổ Cứng SSD NVMe PCIe Gen4 2TB Đọc 7450MB/s", "Samsung", 4390000, "standard", 0.2, 0),
            ("Ổ Cứng Di Động Chống Sốc USB-C 2TB Tốc Độ 2000MB/s", "WD_BLACK", 3990000, "standard", 0.35, 0),
        ],
    },
    "keyboard": {
        "label": "Bàn Phím Cơ & Chuột Gaming",
        "icon": "/api/settings/slot-icon/cat_keyboard",
        "items": [
            ("Bàn Phím Cơ Nhôm CNC Không Dây Gasket Hotswap RGB", "Keychron", 2490000, "standard", 1.4, 0),
            ("Chuột Gaming Siêu Nhẹ 54g Cảm Biến Quang Học 8KHz", "Logitech G", 3190000, "standard", 0.4, 0),
            ("Bàn Phím Rapid Trigger Magnetic Switch Chuyên Esport", "Razer", 4290000, "standard", 1.2, 0),
            ("Bàn Di Chuột Kính Cường Lực Tốc Độ Cao Esport XL", "SteelSeries", 1890000, "fragile_tech", 1.6, 0),
        ],
    },
    "headphones": {
        "label": "Tai Nghe ANC, Loa & Micro",
        "icon": "/api/settings/slot-icon/cat_headphones",
        "items": [
            ("Tai Nghe Chống Ồn Chủ Động Wireless Hi-Res Pin 40h", "Sony", 6790000, "fragile_tech", 0.9, 0),
            ("Loa Bluetooth Phòng Làm Việc Âm Trầm Sâu 60W", "Marshall", 7290000, "fragile_tech", 4.6, 0),
            ("Micro Thu Âm USB-C Cardioid Kèm Arm Chống Rung Podcast", "Corsair", 3490000, "standard", 1.3, 0),
        ],
    },
    "home_living": {
        "label": "Điện Máy, Đèn Setup & Gia Dụng",
        "icon": "/api/settings/slot-icon/cat_home_living",
        "items": [
            ("Tủ Lạnh Inverter Side-by-Side 615L Khử Khuẩn Ion", "Samsung", 22900000, "oversized_heavy", 86.0, 1),
            ("Máy Giặt Sấy AI Inverter 12kg Chống Nhăn Hơi Nước", "LG", 18900000, "oversized_heavy", 74.0, 1),
            ("Máy Lọc Không Khí HEPA H13 Phòng Làm Việc 50m2", "Xiaomi", 3690000, "fragile_tech", 6.8, 0),
            ("Đèn Treo Màn Hình Chống Chói Bảo Vệ Mắt Cảm Ứng", "Xiaomi", 990000, "standard", 0.8, 0),
            ("Tủ Chăm Sóc Quần Áo Hơi Nước Thông Minh Đặt Phòng Ngủ", "LG", 26500000, "oversized_heavy", 68.0, 1),
        ],
    },
    "health_care": {
        "label": "Đồng Hồ Thể Thao & Sức Khỏe",
        "icon": "/api/settings/slot-icon/cat_health_care",
        "items": [
            ("Đồng Hồ Thể Thao GPS Đa Băng Tần Pin 18 Ngày", "Garmin", 8990000, "standard", 0.4, 0),
            ("Ghế Công Thái Học Lưới Thoáng Khí Đỡ Lưng Đa Điểm", "Garmin", 6490000, "oversized_heavy", 26.5, 1),
            ("Bàn Nâng Hạ Thông Minh 2 Động Cơ Mặt Gỗ Chống Ẩm", "Xiaomi", 7990000, "oversized_heavy", 38.0, 1),
        ],
    },
    "fashion": {
        "label": "Balo Chống Sốc & Trạm Sạc GaN",
        "icon": "/api/settings/slot-icon/cat_fashion",
        "items": [
            ("Balo Chống Sốc Laptop 16 inch Kháng Nước Đệm Góc 360", "Tomtoc", 1690000, "standard", 0.95, 0),
            ("Trạm Sạc Nhanh GaN 140W 4 Cổng USB-C Màn Hình Số", "Tomtoc", 1590000, "standard", 0.55, 0),
            ("Hub Chuyển Đổi Thunderbolt 4 11-in-1 Hỗ Trợ 2 Màn 4K", "Tomtoc", 2890000, "standard", 0.45, 0),
        ],
    },
}

REALISTIC_SHOP_NAMES = [
    "Quang Vũ Tech Official", "Minh Khôi PC & Workstation", "Đông Á Digital Flagship",
    "Thành Đạt Smart Living", "Bách Khoa Gear & Audio", "Hoàng Gia Server & Điện Máy",
    "Nam Phương Hardware Mall", "Tân Việt AI & Linh Kiện Số", "Phúc An Tech Distribution",
    "An Khang Gaming Studio", "Sao Việt Smart Home", "Hải Đăng Component Hub",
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
    ("Đỗ Khánh An", "Quận Thanh Xuân, TP. Hà Nội", "0904882135"),
    ("Ngô Quang Minh", "Quận Tân Bình, TP. Hồ Chí Minh", "0938761120"),
    ("Lý Thảo Nguyên", "TP. Biên Hòa, Đồng Nai", "0977451298"),
    ("Mai Anh Tuấn", "TP. Nha Trang, Khánh Hòa", "0915678432"),
]

REALISTIC_SEARCH_KEYWORDS = [
    "RTX 4080 Super", "Ryzen 7 9800X3D", "Màn hình OLED 240Hz", "Tủ lạnh Inverter 600L",
    "Bàn phím cơ không dây", "RAM DDR5 32GB", "SSD NVMe 2TB", "Tai nghe chống ồn Sony",
    "Ghế công thái học", "Nguồn ATX 3.1 1000W", "Laptop AI 32GB", "Balo chống sốc 16 inch",
]

REALISTIC_REVIEWS = [
    "Hàng chính hãng nguyên seal, đóng gói chống sốc rất kỹ, quét mã kiểm tra bảo hành điện tử lên ngay!",
    "Giao nhanh đúng hẹn, Shipper hỗ trợ đồng kiểm nhiệt tình, hiệu năng thực tế vượt mong đợi.",
    "Giá trên sàn tốt hơn mặt bằng chung nhờ áp được mã giảm giá, sẽ tiếp tục ủng hộ gian hàng.",
    "Sản phẩm hoạt động êm, nhiệt độ mát, đầy đủ phụ kiện và phiếu bảo hành số minh bạch.",
    "Đặt buổi tối mà xử lý đơn cực nhanh, thanh toán bảo lãnh Escrow rất yên tâm.",
    "Đội xe kỹ thuật của Shop chở đến lắp đặt tận nơi rất chuyên nghiệp, đo kiểm kỹ lưỡng mới bàn giao!",
]

REALISTIC_CHAT_QUESTIONS = [
    "Shop ơi mẫu này hiện còn sẵn hàng giao nhanh trong ngày không ạ?",
    "Sản phẩm này được kích hoạt bảo hành điện tử chính hãng bao nhiêu tháng vậy Shop?",
    "Mình muốn lấy kèm bộ nguồn 850W và nhờ tư vấn tương thích cấu hình PC được không?",
    "Đơn hàng cồng kềnh có đội kỹ thuật của Shop hỗ trợ mang lên tận phòng và lắp đặt không ạ?",
    "Mình có mã giảm giá từ Nông trại có áp chung với khuyến mãi của Shop được không?",
]

LOGISTICS_PIPELINE = [
    ("confirmed", "ESCROW_LOCKED",       "confirmed", "PACKED_AT_WAREHOUSE", "📦 Kho đã đóng gói chống sốc & dán tem vận đơn QR SOP-01"),
    ("confirmed", "PACKED_AT_WAREHOUSE", "shipping",  "IN_TRANSIT_HUB",      "🚚 Shipper đã quét nhận kiện hàng & trung chuyển về kho phân loại"),
    ("shipping",  "IN_TRANSIT_HUB",      "shipping",  "OUT_FOR_DELIVERY",    "🛵 Shipper đang trên đường giao tận tay người nhận"),
    ("shipping",  "OUT_FOR_DELIVERY",    "completed", "ESCROW_RELEASED",     "✅ Giao hàng thành công (POD), đồng kiểm hoàn tất & giải ngân Escrow về Ví Shop"),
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

        try:
            u_cols = {r[1] for r in cur.execute("PRAGMA table_info(users)").fetchall()}
            if "shop_code" not in u_cols:
                cur.execute("ALTER TABLE users ADD COLUMN shop_code TEXT DEFAULT ''")
            cur.execute(
                "UPDATE users SET shop_code = 'NXS-' || printf('%04d', id) "
                "WHERE role IN ('seller', 'admin') AND (shop_code IS NULL OR TRIM(shop_code) = '')"
            )
        except Exception:
            pass

        try:
            cur.execute(
                """CREATE TABLE IF NOT EXISTS bot_user_journeys (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    buyer_id INTEGER NOT NULL,
                    buyer_name TEXT DEFAULT '',
                    persona_code TEXT DEFAULT '',
                    persona_label TEXT DEFAULT '',
                    chain_code TEXT NOT NULL,
                    chain_label TEXT NOT NULL,
                    current_step INTEGER DEFAULT 0,
                    total_steps INTEGER DEFAULT 4,
                    target_product_id INTEGER DEFAULT 0,
                    target_order_id INTEGER DEFAULT 0,
                    target_eval_id INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'active',
                    last_detail TEXT DEFAULT '',
                    created_at TEXT DEFAULT '',
                    updated_at TEXT DEFAULT ''
                )"""
            )
        except Exception:
            pass

        try:
            # Reconcile standard ACTIVE auctions with auction_bids ledger so cards NEVER desync!
            now_s_init = datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")
            now_ts_init = time.time()
            std_aucs = cur.execute(
                "SELECT id, title, current_price, highest_bidder_id, highest_bidder_name, total_bids, end_time "
                "FROM auctions WHERE COALESCE(auction_type, 'standard') = 'standard' AND UPPER(COALESCE(status, 'ACTIVE')) = 'ACTIVE'"
            ).fetchall()
            for a_row in std_aucs:
                aid = int(a_row["id"])
                b_cnt = int(cur.execute("SELECT COUNT(*) FROM auction_bids WHERE auction_id = ?", (aid,)).fetchone()[0] or 0)
                if b_cnt == 0 and float(a_row["current_price"] or 0) > 0 and str(a_row["highest_bidder_name"] or "").strip():
                    cur.execute(
                        """INSERT INTO auction_bids (auction_id, bidder_id, bidder_name, bid_amount, deposit_locked, is_refunded, anti_snipe_triggered, bid_time)
                           VALUES (?, ?, ?, ?, ?, 0, 0, ?)""",
                        (
                            aid,
                            int(a_row["highest_bidder_id"] or 1),
                            str(a_row["highest_bidder_name"]).strip(),
                            float(a_row["current_price"]),
                            round(float(a_row["current_price"]) * 0.1),
                            now_s_init,
                        ),
                    )
                    b_cnt = 1
                if b_cnt > 0:
                    top_b = cur.execute(
                        "SELECT id, bidder_id, bidder_name, bid_amount FROM auction_bids WHERE auction_id = ? ORDER BY bid_amount DESC, id DESC LIMIT 1",
                        (aid,),
                    ).fetchone()
                    if top_b:
                        cur.execute("UPDATE auction_bids SET is_refunded = 1 WHERE auction_id = ? AND id != ?", (aid, int(top_b["id"])))
                        cur.execute("UPDATE auction_bids SET is_refunded = 0 WHERE id = ?", (int(top_b["id"]),))
                        new_end = float(a_row["end_time"] or 0)
                        if new_end < now_ts_init + 900:
                            new_end = now_ts_init + 3600
                        cur.execute(
                            "UPDATE auctions SET current_price = ?, highest_bidder_id = ?, highest_bidder_name = ?, total_bids = ?, end_time = ? WHERE id = ?",
                            (float(top_b["bid_amount"]), int(top_b["bidder_id"] or 1), str(top_b["bidder_name"]), b_cnt, new_end, aid),
                        )
        except Exception:
            pass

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
    is_weekend = now_vn.weekday() >= 5
    weekend_mult = 1.22 if is_weekend else 1.00

    mode = str(traffic_mode or "auto_24_7").strip().lower()
    if mode == "cycle_24h_fast":
        # 1 real minute = 1 virtual hour (cycles cleanly through 00:00 -> 23:00!)
        virtual_hour = int((time.time() - _SIM_BOOT_MONO) // 60) % 24
        active_hour = virtual_hour
        base_factor, tier_code, slot_desc, weights = HOURLY_TRAFFIC_CURVE_24H[active_hour]
        eff_factor = round(base_factor * weekend_mult, 2)
        regime_label = f"⏩ Tua Nhanh 24h ({active_hour:02d}:00 ảo • {tier_code.upper()})"
    elif mode == "peak_rush":
        active_hour = 21
        base_factor, tier_code, slot_desc, weights = HOURLY_TRAFFIC_CURVE_24H[21]
        eff_factor = round(base_factor * 1.05, 2)
        regime_label = "🔥 Giả Lập Giờ Vàng Đông Khách (21:00)"
    elif mode == "late_night":
        active_hour = 2
        base_factor, tier_code, slot_desc, weights = HOURLY_TRAFFIC_CURVE_24H[2]
        eff_factor = base_factor
        regime_label = "🌙 Giả Lập Đêm Khuya Ít Khách (02:00)"
    elif mode == "normal_day":
        active_hour = 10
        base_factor, tier_code, slot_desc, weights = HOURLY_TRAFFIC_CURVE_24H[10]
        eff_factor = base_factor
        regime_label = "☀️ Lưu Lượng Giờ Hành Chính (10:00)"
    else:
        active_hour = now_vn.hour
        base_factor, tier_code, slot_desc, weights = HOURLY_TRAFFIC_CURVE_24H[active_hour]
        eff_factor = round(base_factor * weekend_mult, 2)
        wk_tag = " • Cuối tuần +22%" if is_weekend else ""
        if tier_code == "peak":
            regime_label = f"🔥 Giờ Vàng Đông Khách ({active_hour:02d}:00 VN{wk_tag})"
        elif tier_code == "busy":
            regime_label = f"⚡ Cao Điểm Sôi Động ({active_hour:02d}:00 VN{wk_tag})"
        elif tier_code == "low":
            regime_label = f"🌙 Khung Giờ Ít Khách ({active_hour:02d}:00 VN{wk_tag})"
        else:
            regime_label = f"🌤️ Lưu Lượng Tự Nhiên ({active_hour:02d}:00 VN{wk_tag})"

    spd = max(0.25, min(6.0, float(speed_multiplier or 1.0)))
    target_events_per_min = round(18.0 * eff_factor * spd, 1)
    jitter = 0.93 + ((int(time.time()) % 15) * 0.01)
    online_visitors = max(9, int(round(210 * eff_factor * jitter)))

    curve_24h = []
    for h in range(24):
        f_h, t_h, desc_h, _ = HOURLY_TRAFFIC_CURVE_24H[h]
        curve_24h.append({
            "hour": f"{h:02d}:00",
            "hour_num": h,
            "load_factor": f_h,
            "tier": t_h,
            "is_current_hour": (h == active_hour),
            "is_real_vn_hour": (h == now_vn.hour),
            "estimated_visitors": int(round(210 * f_h * weekend_mult)),
            "label": desc_h,
        })

    return {
        "vn_time": now_vn.strftime("%H:%M:%S"),
        "vn_date": now_vn.strftime("%d/%m/%Y"),
        "vn_hour": active_hour,
        "real_vn_hour": now_vn.hour,
        "is_manual_override": (mode not in ("auto_24_7", "cycle_24h_fast")),
        "is_weekend": is_weekend,
        "traffic_mode": mode,
        "speed_multiplier": spd,
        "load_factor": round(eff_factor, 2),
        "tier": tier_code,
        "regime_label": regime_label,
        "slot_description": slot_desc,
        "behavior_weights": weights,
        "online_visitors_est": online_visitors,
        "target_events_per_min": target_events_per_min,
        "hourly_curve_24h": curve_24h,
    }


def analyze_market_supply_demand(cur, load_factor: float = 1.0) -> list:
    fav_by_cat = {}
    watch_by_cat = {}
    cart_by_cat = {}
    recent_orders_by_cat = {}

    for sql_q, bucket in [
        ("SELECT LOWER(COALESCE(p.category, 'gpu')) AS c, COUNT(*) AS n FROM user_favorites f JOIN products p ON f.product_id = p.id GROUP BY LOWER(COALESCE(p.category, 'gpu'))", fav_by_cat),
        ("SELECT LOWER(COALESCE(p.category, 'gpu')) AS c, COUNT(*) AS n FROM user_price_watchlist w JOIN products p ON w.product_id = p.id GROUP BY LOWER(COALESCE(p.category, 'gpu'))", watch_by_cat),
        ("SELECT LOWER(COALESCE(p.category, 'gpu')) AS c, SUM(COALESCE(ci.quantity, 1)) AS n FROM user_cart_items ci JOIN products p ON ci.product_id = p.id GROUP BY LOWER(COALESCE(p.category, 'gpu'))", cart_by_cat),
        ("SELECT LOWER(COALESCE(p.category, 'gpu')) AS c, SUM(COALESCE(oi.quantity, 1)) AS n FROM order_items oi JOIN products p ON oi.product_id = p.id GROUP BY LOWER(COALESCE(p.category, 'gpu'))", recent_orders_by_cat),
    ]:
        try:
            for r in cur.execute(sql_q).fetchall():
                bucket[r["c"]] = int(r["n"] or 0)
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

        supply_index = max(5.0, round((tot_stock / max(1, p_cnt)) * 2.2, 1))
        ord_sig = recent_orders_by_cat.get(cat, 0) * 8.5
        cart_sig = cart_by_cat.get(cat, 0) * 6.0
        fav_sig = fav_by_cat.get(cat, 0) * 4.0
        watch_sig = watch_by_cat.get(cat, 0) * 5.0
        scarcity_boost = low_stk * 7.5
        demand_index = round((38.0 + ord_sig + cart_sig + fav_sig + watch_sig + scarcity_boost) * max(0.45, min(1.75, load_factor)), 1)

        ds_ratio = round(demand_index / max(supply_index, 1.0), 2)
        if ds_ratio >= 1.22 or avg_stk < 14:
            state_code = "SCARCITY_SURGE"
            state_label = "🔥 Cầu > Cung (Khan hàng)"
            action_hint = "Tăng nhẹ giá +1.2%..+3.5% • Mở SP mới & nhập kho gấp"
            suggested_price_delta_pct = round(min(3.8, 1.2 + (ds_ratio - 1.0) * 1.4), 2)
        elif ds_ratio <= 0.62 and avg_stk > 32:
            state_code = "OVERSUPPLY_DISCOUNT"
            state_label = "💧 Cung > Cầu (Dư tồn kho)"
            action_hint = "Hạ giá kích cầu -2.2%..-5.8% • Bắn báo động Watchlist & Voucher"
            suggested_price_delta_pct = -round(min(6.2, 2.2 + (0.7 - ds_ratio) * 4.5), 2)
        else:
            state_code = "BALANCED"
            state_label = "⚖️ Cung – Cầu Cân Bằng"
            action_hint = "Biên độ ổn định ±0.8% • Luân chuyển đơn & giao vận đều"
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


def _record_ohlc_candle(cur, product_id: int, open_p: float, close_p: float):
    """Upsert today's Vietnam ISO date (YYYY-MM-DD) candle so Price Tracker updates LIVE without corrupting sorting."""
    try:
        today_iso = datetime.now(VN_TZ).strftime("%Y-%m-%d")
        cur.execute(
            "DELETE FROM market_price_history WHERE product_id = ? AND (LENGTH(date_str) != 10 OR date_str NOT LIKE '____-__-__')",
            (product_id,),
        )
        existing = cur.execute(
            "SELECT id, open_price, high_price, low_price, volume FROM market_price_history WHERE product_id = ? AND date_str = ? LIMIT 1",
            (product_id, today_iso),
        ).fetchone()
        vn_avg = round((close_p * 1.078) / 10000.0) * 10000.0
        vol_add = random.randint(4, 18)
        if existing:
            cur_open = float(existing["open_price"] or open_p)
            high_p = max(float(existing["high_price"] or open_p), open_p, close_p)
            low_p = min(float(existing["low_price"] or open_p), open_p, close_p)
            new_vol = int(existing["volume"] or 30) + vol_add
            cur.execute(
                "UPDATE market_price_history SET open_price = ?, high_price = ?, low_price = ?, close_price = ?, vn_market_avg_price = ?, volume = ? WHERE id = ?",
                (cur_open, high_p, low_p, close_p, vn_avg, new_vol, int(existing["id"])),
            )
        else:
            high_p = round((max(open_p, close_p) * 1.008) / 10000.0) * 10000.0
            low_p = max(50000.0, round((min(open_p, close_p) * 0.992) / 10000.0) * 10000.0)
            cur.execute(
                """INSERT INTO market_price_history (product_id, date_str, open_price, high_price, low_price, close_price, vn_market_avg_price, volume)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (product_id, today_iso, open_p, high_p, low_p, close_p, vn_avg, random.randint(25, 110)),
            )
    except Exception:
        pass


def _execute_realtime_micro_step(get_conn, actor: str = "realtime_stream", full_sweep: bool = False) -> dict:
    acquired = _SIM_ACTION_LOCK.acquire(timeout=8.0) if full_sweep else _SIM_ACTION_LOCK.acquire(blocking=False)
    if not acquired:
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

        bot_seller_cnt = int(cur.execute("SELECT COUNT(*) FROM users WHERE is_bot_account = 1 AND role = 'seller'").fetchone()[0] or 0)
        bot_buyer_cnt = int(cur.execute("SELECT COUNT(*) FROM users WHERE is_bot_account = 1 AND role IN ('buyer', 'user')").fetchone()[0] or 0)
        max_sellers = max(1, min(150, int(cfg.get("max_bot_sellers") or 20)))
        max_buyers = max(1, min(500, int(cfg.get("max_bot_buyers") or 50)))

        def _pick_or_create_buyer(force_new: bool = False):
            persona = random.choice(BUYER_PERSONAS)
            if int(cfg.get("auto_register_buyer") or 0) == 1 and bot_buyer_cnt < max_buyers and (force_new or bot_buyer_cnt == 0 or random.random() < 0.28):
                b_uname = f"khach_{suffix}"
                b_email = f"{b_uname}@member.nexora.local"
                p_name, p_addr, p_phone = random.choice(REALISTIC_BUYER_PROFILES)
                pw_h = _sha256_hex("BotPass@2026")
                init_wallet = persona["wallet"]
                cur.execute(
                    """INSERT INTO users (
                        username, full_name, email, password, password_hash, role,
                        phone, address, shipping_address, wallet_balance, coins, is_bot_account
                    ) VALUES (?, ?, ?, 'BotPass@2026', ?, 'buyer', ?, ?, ?, ?, 32000, 1)""",
                    (b_uname, p_name, b_email, pw_h, p_phone, p_addr, p_addr, init_wallet),
                )
                bid = int(cur.lastrowid)
                try:
                    cur.execute(
                        """INSERT INTO bank_transactions (user_id, tx_code, tx_type, amount, balance_after, note, created_at)
                           VALUES (?, ?, 'TOPUP', ?, ?, 'Nạp Ví Nexora Pay mở tài khoản mới', ?)""",
                        (bid, f"TOPUP-{suffix}", init_wallet, init_wallet, now_str),
                    )
                except Exception:
                    pass
                _log("buyer_persona", "BUYER_REGISTER_TOPUP", f"👤 [{p_name}] ({persona['label']} • {p_addr}) đăng ký & nạp {int(init_wallet):,}₫ vào Ví Nexora Pay.")
                return (bid, p_name, p_addr, p_phone, persona)

            rb = cur.execute(
                "SELECT id, full_name, COALESCE(shipping_address, address, 'TP. Hồ Chí Minh') AS addr, COALESCE(phone, '0912345678') AS ph, wallet_balance "
                "FROM users WHERE is_bot_account = 1 AND role IN ('buyer', 'user') ORDER BY RANDOM() LIMIT 1"
            ).fetchone()
            if rb:
                bid = int(rb["id"])
                if float(rb["wallet_balance"] or 0) < 25000000:
                    cur.execute("UPDATE users SET wallet_balance = wallet_balance + 60000000 WHERE id = ?", (bid,))
                return (bid, str(rb["full_name"]), str(rb["addr"]), str(rb["ph"]), persona)
            return None

        # --- FAMILY 1: SUPPLY & NEW PRODUCT LAUNCHES ---
        def _act_supply_and_launch():
            if int(cfg.get("auto_register_seller") or 0) != 1:
                return
            seller_id = None
            store_title = ""
            if bot_seller_cnt < max_sellers and (full_sweep or bot_seller_cnt == 0 or random.random() < 0.35):
                s_uname = f"shop_dt_{suffix}"
                s_email = f"{s_uname}@partner.nexora.local"
                store_title = f"{random.choice(REALISTIC_SHOP_NAMES)} CN{bot_seller_cnt + 1}"
                s_code = f"NXS-S{bot_seller_cnt + 1:03d}{secrets.randbelow(89)+10}"
                pw_h = _sha256_hex("BotPass@2026")
                cur.execute(
                    """INSERT INTO users (
                        username, full_name, email, password, password_hash, role,
                        store_name, company_name, shop_code, phone, wallet_balance, coins,
                        shop_self_ship_enabled, shop_fleet_note, is_bot_account
                    ) VALUES (?, ?, ?, 'BotPass@2026', ?, 'seller', ?, ?, ?, '0982686868', 15000000, 60000, 1,
                              'Đội xe tải & kỹ thuật viên lắp đặt tận nơi của Gian hàng', 1)""",
                    (s_uname, store_title, s_email, pw_h, store_title, store_title, s_code),
                )
                seller_id = int(cur.lastrowid)
                _log("seller_supply", "OPEN_NEW_STORE", f"🏪 Mở Gian hàng mới [{store_title}] (Mã: {s_code}) & bật sẵn Đội xe giao lắp nội bộ cho hàng lớn.")
            else:
                rs = cur.execute("SELECT id, COALESCE(store_name, company_name, full_name) AS sn FROM users WHERE is_bot_account = 1 AND role = 'seller' ORDER BY RANDOM() LIMIT 1").fetchone()
                if rs:
                    seller_id = int(rs["id"])
                    store_title = str(rs["sn"])

            if not seller_id:
                return

            # Prioritize scarcest category (highest Demand/Supply ratio!)
            scarcest_cat = sd_matrix[0]["category"] if sd_matrix else "gpu"
            if scarcest_cat not in CATEGORY_CATALOG_TEMPLATES:
                scarcest_cat = random.choice(list(CATEGORY_CATALOG_TEMPLATES.keys()))
            cat_tpl = CATEGORY_CATALOG_TEMPLATES[scarcest_cat]
            pname_base, pbrand, pprice_base, pcc, pwkg, pinst = random.choice(cat_tpl["items"])
            pname = f"{pname_base} (Phiên bản 2026-{secrets.randbelow(89)+10})"
            ds_r = sd_matrix[0]["ds_ratio"] if sd_matrix else 1.0
            launch_price = round((pprice_base * (1.02 if ds_r > 1.2 else 0.97)) / 10000) * 10000
            init_stock = random.randint(12, 28)

            cur.execute(
                """INSERT INTO products (
                    seller_id, name, brand, category, price, old_price, discount_badge, stock,
                    unit, warranty, warranty_months, image_url, description, is_flash_sale,
                    cargo_class, weight_kg, requires_installation, is_bot_product
                ) VALUES (?, ?, ?, ?, ?, ?, '-10%', ?, 'Chiếc', '36 tháng Chính hãng', 36, ?, ?, 0, ?, ?, ?, 1)""",
                (
                    seller_id, pname, pbrand, scarcest_cat, launch_price, round(launch_price * 1.11),
                    init_stock, cat_tpl["icon"],
                    f"Phân phối chính hãng bởi {store_title}, bảo vệ thanh toán Escrow 100% và cấp Hộ chiếu bảo hành điện tử SHA-256.",
                    pcc, pwkg, pinst,
                ),
            )
            new_pid = int(cur.lastrowid)
            _record_ohlc_candle(cur, new_pid, round(launch_price * 1.02), launch_price)
            _log(
                "catalog_supply",
                "LAUNCH_NEW_PRODUCT",
                f"🆕 [{store_title}] tung SP mới #{new_pid} [{pname}] vào ngành [{cat_tpl['label']}] (Cầu/Cung={ds_r}x • Kho={init_stock} • {int(launch_price):,}₫).",
            )

        # --- FAMILY 2: SUPPLY-DEMAND PRICE EQUILIBRIUM, RESTOCK & REAL-TIME TRACKER SYNC ---
        def _act_price_equilibrium_and_restock():
            if not sd_matrix:
                return
            low_prod = cur.execute(
                "SELECT id, name, category, stock, price FROM products WHERE COALESCE(stock, 0) <= 10 ORDER BY stock ASC, RANDOM() LIMIT 1"
            ).fetchone()
            if low_prod:
                added = random.randint(14, 30)
                new_stk = int(low_prod["stock"] or 0) + added
                cur.execute("UPDATE products SET stock = ? WHERE id = ?", (new_stk, int(low_prod["id"])))
                _log("supply_restock", "AUTO_RESTOCK", f"📦 Bổ sung tồn kho +{added} chiếc cho [{low_prod['name'][:44]}] (kho mới: {new_stk}) do sức mua tăng.")

            imbalanced = [m for m in sd_matrix if m["state_code"] != "BALANCED"]
            target_m = random.choice(imbalanced) if imbalanced else random.choice(sd_matrix)
            # 60% update flagship tracked products (id <= 20) so Price Tracker chart moves LIVE in real time!
            if random.random() < 0.60:
                p_row = cur.execute(
                    "SELECT id, name, price, old_price, stock FROM products WHERE id <= 20 ORDER BY RANDOM() LIMIT 1"
                ).fetchone()
            else:
                p_row = cur.execute(
                    "SELECT id, name, price, old_price, stock FROM products WHERE LOWER(COALESCE(category, '')) = ? ORDER BY RANDOM() LIMIT 1",
                    (target_m["category"],),
                ).fetchone()
            if p_row:
                pid = int(p_row["id"])
                old_p = float(p_row["price"] or 1000000)
                anchor_p = float(p_row["old_price"] or old_p)
                if anchor_p < old_p * 0.85 or anchor_p > old_p * 1.45:
                    anchor_p = round((old_p * 1.08) / 10000.0) * 10000.0
                floor_p = max(180000.0, round((anchor_p * 0.82) / 10000.0) * 10000.0)
                ceil_p = round((anchor_p * 1.06) / 10000.0) * 10000.0

                # Natural bidirectional supply-demand movement with mean reversion inside corridor
                go_up = (target_m["state_code"] == "SCARCITY_SURGE" or old_p <= floor_p * 1.03) and (old_p < ceil_p * 0.98)
                if target_m["state_code"] == "BALANCED" and old_p > floor_p * 1.03 and old_p < ceil_p * 0.98:
                    go_up = random.random() < 0.48

                if go_up:
                    pct = random.uniform(0.008, 0.026)
                    new_p = min(ceil_p, round((old_p * (1.0 + pct)) / 10000.0) * 10000.0)
                    if new_p <= old_p:
                        new_p = old_p + 10000.0
                    cur.execute("UPDATE products SET price = ? WHERE id = ?", (new_p, pid))
                    _record_ohlc_candle(cur, pid, old_p, new_p)
                    _log("price_equilibrium", "PRICE_UP_SCARCITY", f"📈 Cung–Cầu (Cầu/Cung={target_m['ds_ratio']}x): [{p_row['name'][:42]}] tăng +{pct*100:.1f}% ({int(old_p):,}₫ → {int(new_p):,}₫).")
                else:
                    pct = random.uniform(0.010, 0.032)
                    new_p = max(floor_p, round((old_p * (1.0 - pct)) / 10000.0) * 10000.0)
                    if new_p >= old_p:
                        new_p = max(floor_p, old_p - 10000.0)
                    cur.execute("UPDATE products SET price = ?, is_flash_sale = 1 WHERE id = ?", (new_p, pid))
                    _record_ohlc_candle(cur, pid, old_p, new_p)
                    alert_cnt = 0
                    try:
                        for w in cur.execute("SELECT id, user_id, target_price FROM user_price_watchlist WHERE product_id = ?", (pid,)).fetchall():
                            if new_p <= float(w["target_price"] or new_p):
                                cur.execute("UPDATE user_price_watchlist SET is_triggered = 1, triggered_at = ? WHERE id = ?", (now_str, w["id"]))
                                alert_cnt += 1
                                if w["user_id"]:
                                    cur.execute(
                                        """INSERT INTO user_notifications (user_id, product_id, notif_type, title, message, discount_pct, link_url, is_read, created_at, alert_type)
                                           VALUES (?, ?, 'price_drop', ?, ?, ?, ?, 0, ?, 'PRICE_DROP')""",
                                        (str(w["user_id"]), pid, f"📉 Hạ giá chạm mốc: {p_row['name'][:36]}", f"Giá vừa giảm xuống {int(new_p):,}₫!", round(pct*100, 1), f"/services/product/product-detail.html?id={pid}", now_str),
                                    )
                    except Exception:
                        pass
                    _log("price_equilibrium", "PRICE_DOWN_FLASH_DROP", f"📉 Cung–Cầu kích cầu (-{pct*100:.1f}%): [{p_row['name'][:40]}] còn {int(new_p):,}₫ (bắn {alert_cnt} báo động giá).")

        # --- FAMILY 3: GAMIFICATION (CHECKIN STREAK, FARM TREE, LUCKY WHEEL, VOUCHER HUNT) ---
        def _act_gamification_farm(bt):
            if not bt or int(cfg.get("auto_social_engagement") or 0) != 1:
                return
            bid, bname, _, _, persona = bt
            roll = random.random()
            if roll < 0.34:
                try:
                    cur.execute("UPDATE users SET coins = COALESCE(coins, 0) + 2500 WHERE id = ?", (bid,))
                    cur.execute(
                        """INSERT INTO user_daily_checkins (user_id, current_streak, total_days, last_checkin_date, claimed_milestones_json, updated_at)
                           VALUES (?, 1, 1, ?, '[]', ?)
                           ON CONFLICT(user_id) DO UPDATE SET current_streak = current_streak + 1, total_days = total_days + 1, last_checkin_date = excluded.last_checkin_date, updated_at = excluded.updated_at""",
                        (bid, now_str[:10], now_str),
                    )
                except Exception:
                    pass
                _log("gamification", "DAILY_CHECKIN_STREAK", f"🔥 [{bname}] ({persona['label']}) điểm danh chuỗi ngày nhận +2.500 Xu.")
            elif roll < 0.68:
                try:
                    cur.execute(
                        "INSERT INTO wheel_spin_history (user_id, reward_label, reward_type, reward_value, created_at) VALUES (?, 'Mã Giảm 50K & +1.500 Xu', 'coins', 1500, ?)",
                        (bid, now_str),
                    )
                    cur.execute("UPDATE users SET coins = COALESCE(coins, 0) + 1500 WHERE id = ?", (bid,))
                except Exception:
                    pass
                _log("gamification", "FARM_AND_LUCKY_WHEEL", f"🌱 [{bname}] tưới cây Nông trại & quay Vòng quay May mắn trúng +1.500 Xu.")
            else:
                try:
                    vr = cur.execute("SELECT code FROM vouchers WHERE COALESCE(is_active, 1) = 1 ORDER BY RANDOM() LIMIT 1").fetchone()
                    if vr:
                        cur.execute("INSERT OR IGNORE INTO user_vouchers (user_id, voucher_code, claimed_at) VALUES (?, ?, ?)", (bid, vr["code"], now_str))
                        _log("gamification", "VOUCHER_CLAIM", f"🎟️ [{bname}] săn thành công mã ưu đãi [{vr['code']}] vào Ví Voucher cá nhân.")
                except Exception:
                    pass

        # --- FAMILY 4: BROWSE, SEARCH, COMPARE, PC BUILDER, CART ABANDON & STORE CHAT AI ---
        def _act_browse_cart_and_chat(bt):
            if not bt or int(cfg.get("auto_social_engagement") or 0) != 1:
                return
            bid, bname, _, _, persona = bt
            pref_cat = random.choice(persona["pref_cats"])
            prod = cur.execute(
                "SELECT id, name, category, price, seller_id FROM products WHERE stock > 0 ORDER BY CASE WHEN LOWER(category)=? THEN 0 ELSE 1 END, RANDOM() LIMIT 1",
                (pref_cat,),
            ).fetchone()
            if not prod:
                return
            pid = int(prod["id"])
            kw = random.choice(REALISTIC_SEARCH_KEYWORDS)
            try:
                cur.execute("UPDATE products SET views = COALESCE(views, 120) + 1 WHERE id = ?", (pid,))
            except Exception:
                pass
            try:
                cur.execute(
                    "INSERT INTO user_behavior_logs (user_id, action_type, category_tag, item_ref, created_at) VALUES (?, 'search_view', ?, ?, ?)",
                    (bid, str(prod["category"] or pref_cat), f"{pid}:{kw}", now_str),
                )
            except Exception:
                pass

            roll = random.random()
            if roll < 0.30:
                try:
                    cur.execute("INSERT OR IGNORE INTO user_favorites (user_id, product_id, initial_price, created_at) VALUES (?, ?, ?, ?)", (bid, pid, float(prod["price"] or 0), now_str))
                    cur.execute(
                        "INSERT OR IGNORE INTO user_price_watchlist (user_id, product_id, target_price, initial_price, is_triggered, created_at) VALUES (?, ?, ?, ?, 0, ?)",
                        (bid, pid, round(float(prod["price"] or 0) * 0.94), float(prod["price"] or 0), now_str),
                    )
                except Exception:
                    pass
                _log("buyer_demand", "SEARCH_WISHLIST_WATCH", f"🔎 [{bname}] tìm '{kw}', so sánh & đặt báo động giảm giá cho [{prod['name'][:40]}].")
            elif roll < 0.62:
                try:
                    cur.execute("INSERT INTO user_cart_items (user_id, product_id, quantity, updated_at) VALUES (?, ?, 1, ?)", (bid, pid, now_str))
                except Exception:
                    pass
                extra_txt = " (tạm cân nhắc chờ giảm giá — tăng tín hiệu Cầu)" if persona["code"] == "window_shopper" else " (chuẩn bị thanh toán)"
                _log("buyer_demand", "CART_ADD_OR_ABANDON", f"🛒 [{bname}] thêm [{prod['name'][:40]}] vào Giỏ hàng{extra_txt}.")
            else:
                try:
                    s_id = int(prod["seller_id"] or 2)
                    cur.execute(
                        "INSERT INTO store_chat_sessions (buyer_id, buyer_name, seller_id, seller_store_name, chat_mode, updated_at) VALUES (?, ?, ?, ?, 'ai', ?)",
                        (bid, bname, s_id, f"Gian hàng #{s_id}", now_str),
                    )
                    csid = int(cur.lastrowid)
                    q_txt = random.choice(REALISTIC_CHAT_QUESTIONS)
                    a_txt = f"Chào {bname}, mẫu [{prod['name'][:36]}] sẵn kho (giá {int(float(prod['price'] or 0)):,}₫), bảo hành điện tử 36 tháng & bảo vệ Escrow 100% ạ!"
                    cur.execute("INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message, created_at) VALUES (?, 'buyer', ?, ?, ?)", (csid, bname, q_txt, now_str))
                    cur.execute("INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message, created_at) VALUES (?, 'seller_ai', 'Trợ Lý AI Gian Hàng', ?, ?)", (csid, a_txt, now_str))
                    _log("chat_ai", "STORE_CHAT_AI_QA", f"💬 [{bname}] nhắn hỏi Shop về [{prod['name'][:34]}] → Trợ lý AI Gian hàng tư vấn tức thì.")
                except Exception:
                    pass

        # --- FAMILY 5: CHECKOUT + VIETQR SESSION + CARGO-COMPLIANT SHIPPER + ESCROW ---
        def _act_checkout_order(bt):
            if not bt or int(cfg.get("auto_place_orders") or 0) != 1:
                return
            bid, bname, baddr, bphone, persona = bt
            pref_cat = random.choice(persona["pref_cats"])
            prod = cur.execute(
                "SELECT id, seller_id, name, brand, category, price, stock, COALESCE(cargo_class, 'standard') AS cargo_class "
                "FROM products WHERE stock > 0 ORDER BY CASE WHEN LOWER(category)=? THEN 0 ELSE 1 END, RANDOM() LIMIT 1",
                (pref_cat,),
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

            qty = 2 if (persona["code"] == "pc_enthusiast" and float(prod["price"] or 0) < 5000000 and int(prod["stock"] or 0) >= 2) else 1
            subtotal = float(prod["price"] or 1000000) * qty
            total = subtotal + s_fee
            pay_tok = f"NVXQR-{int(time.time()) % 100000}-{secrets.randbelow(899)+100}"

            cur.execute(
                """INSERT INTO orders (
                    buyer_id, customer_name, phone, shipping_address, payment_method,
                    subtotal_amount, total_amount, transfer_confirmed, status, escrow_status,
                    cargo_class, cargo_rule_mode, shipper_mode, shipper_id, shipper_tier,
                    shipper_name, carrier_name, shipping_fee, pay_token, is_bot_order, logistics_stage, created_at
                ) VALUES (?, ?, ?, ?, 'vietqr_escrow',
                          ?, ?, 1, 'confirmed', 'holding', ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 'ESCROW_LOCKED', ?)""",
                (bid, bname, bphone, baddr, subtotal, total, cc, meta["enforcement_mode"], s_mode, sh_id, s_tier, s_title, s_title, s_fee, pay_tok, now_str),
            )
            oid = int(cur.lastrowid)
            cur.execute("UPDATE orders SET tracking_code = ? WHERE id = ?", (f"NXVN{now_dt.strftime('%Y%m%d')}{oid:04d}B", oid))
            cur.execute(
                "INSERT INTO order_items (order_id, product_id, seller_id, quantity, unit_price, product_name_snapshot) VALUES (?, ?, ?, ?, ?, ?)",
                (oid, int(prod["id"]), int(prod["seller_id"] or 2), qty, float(prod["price"] or 0), prod["name"]),
            )
            cur.execute(
                "UPDATE products SET stock = MAX(0, COALESCE(stock, 1) - ?), sold_count = COALESCE(sold_count, 0) + ? WHERE id = ?",
                (qty, qty, int(prod["id"])),
            )
            cur.execute("DELETE FROM user_cart_items WHERE user_id = ? AND product_id = ?", (bid, int(prod["id"])))
            try:
                cur.execute(
                    """INSERT INTO bank_transactions (user_id, tx_code, tx_type, amount, balance_after, note, created_at)
                       VALUES (?, ?, 'ESCROW_HOLD', ?, 0, ?, ?)""",
                    (bid, pay_tok, -total, f"Quét VietQR {pay_tok} bảo lãnh đơn #NVD-{oid}", now_str),
                )
            except Exception:
                pass
            _log(
                "order_escrow",
                "CHECKOUT_QR_ESCROW_ORDER",
                f"🧾 [{bname}] ({persona['label']}) quét VietQR chốt đơn #NVD-{oid} [{prod['name'][:36]} x{qty}] • [{cc} → {s_tier}] ({int(total):,}₫ Escrow).",
            )

        # --- FAMILY 6: 6-STAGE SHIPPER PIPELINE -> WARRANTY PASSPORT -> RMA -> VERIFIED 5-STAR REVIEW ---
        def _act_logistics_warranty_review(max_orders_step: int = 2, specific_oid: int = 0):
            if specific_oid > 0:
                ord_rows = cur.execute(
                    "SELECT id, buyer_id, customer_name, total_amount, status, COALESCE(logistics_stage, 'ESCROW_LOCKED') AS stg, shipper_name "
                    "FROM orders WHERE id = ? AND status != 'completed' LIMIT 1",
                    (specific_oid,),
                ).fetchall()
            else:
                ord_rows = cur.execute(
                    """SELECT id, buyer_id, customer_name, total_amount, status, COALESCE(logistics_stage, 'ESCROW_LOCKED') AS stg, shipper_name
                       FROM orders
                       WHERE is_bot_order = 1 AND status IN ('pending', 'confirmed', 'shipping', 'delivered')
                       ORDER BY CASE COALESCE(logistics_stage, 'ESCROW_LOCKED')
                           WHEN 'OUT_FOR_DELIVERY' THEN 1
                           WHEN 'IN_TRANSIT_HUB' THEN 2
                           WHEN 'PACKED_AT_WAREHOUSE' THEN 3
                           ELSE 4
                       END, id ASC
                       LIMIT ?""",
                    (max(1, int(max_orders_step)),),
                ).fetchall()
            if not ord_rows:
                return 0
            completed_now = 0
            for ord_row in ord_rows:
                oid = int(ord_row["id"])
                cur_stg = str(ord_row["stg"] or "ESCROW_LOCKED")
                nxt = None
                for _, src_stg, dst_status, dst_stg, desc_txt in LOGISTICS_PIPELINE:
                    if cur_stg == src_stg:
                        nxt = (dst_status, dst_stg, desc_txt)
                        break
                if not nxt:
                    nxt = ("completed", "ESCROW_RELEASED", "✅ Giao hàng thành công & giải ngân Escrow về Ví Shop")

                dst_status, dst_stg, desc_txt = nxt
                cur.execute(
                    "UPDATE orders SET status = ?, logistics_stage = ?, escrow_status = ? WHERE id = ?",
                    (dst_status, dst_stg, "released" if dst_status == "completed" else "holding", oid),
                )

                if dst_status != "completed":
                    _log("shipper_logistics", f"STAGE_{dst_stg}", f"🚚 Đơn #NVD-{oid} ({ord_row['shipper_name'] or 'NX Express'}): {desc_txt}.")
                    continue

                completed_now += 1
                oi = cur.execute(
                    "SELECT oi.product_id, oi.seller_id, oi.product_name_snapshot, p.brand, p.category "
                    "FROM order_items oi LEFT JOIN products p ON oi.product_id = p.id WHERE oi.order_id = ? LIMIT 1",
                    (oid,),
                ).fetchone()
                if oi:
                    seller_uid = int(oi["seller_id"] or 2)
                    net_payout = round(float(ord_row["total_amount"] or 0) * 0.955)
                    cur.execute("UPDATE users SET wallet_balance = COALESCE(wallet_balance, 0) + ? WHERE id = ?", (net_payout, seller_uid))
                    sn_code = f"NX-SN-2026-{oid:04d}{secrets.randbelow(899)+100}"
                    p_title = str(oi["product_name_snapshot"] or "Thiết bị chính hãng")
                    p_brand = str(oi["brand"] or "Nexora Official")
                    p_cat = str(oi["category"] or "gpu")
                    h1 = _sha256_hex(f"1|FACTORY_ORIGIN|{sn_code}|{p_brand}")
                    h2 = _sha256_hex(f"2|WAREHOUSE_QA|{sn_code}|{h1}")
                    h3 = _sha256_hex(f"3|ESCROW_SOP01|{sn_code}|{oid}|{h2}")
                    h4 = _sha256_hex(f"4|WARRANTY_36M|{sn_code}|{ord_row['buyer_id']}|{now_str}|{h3}")
                    chain_blocks = [
                        {"block_index": 1, "stage_code": "FACTORY_ORIGIN", "title": "Block #1: Xuất Xưởng & Cấp Serial Chính Ngạch", "summary": f"Nhà máy {p_brand} cấp mã S/N [{sn_code}] cho [{p_title[:56]}]", "previous_hash": "0" * 64, "block_hash": h1, "short_hash": f"0x{h1[:8]}...{h1[-6:]}"},
                        {"block_index": 2, "stage_code": "WAREHOUSE_QA", "title": "Block #2: Kiểm Định 12 Bước Kho Tổng Nexora", "summary": "Vượt qua kiểm tra nhiệt độ, xung nhịp & niêm phong tem QR SOP-01", "previous_hash": h1, "block_hash": h2, "short_hash": f"0x{h2[:8]}...{h2[-6:]}"},
                        {"block_index": 3, "stage_code": "ESCROW_SOP01", "title": "Block #3: Khóa Quỹ Bảo Lãnh Thanh Toán Escrow", "summary": f"Bảo chứng 100% giá trị giao dịch cho đơn #NVD-{oid}", "previous_hash": h2, "block_hash": h3, "short_hash": f"0x{h3[:8]}...{h3[-6:]}"},
                        {"block_index": 4, "stage_code": "WARRANTY_36M", "title": "Block #4: Kích Hoạt Bảo Hành Điện Tử 36 Tháng 1 Đổi 1", "summary": f"Bảo hành số toàn diện cho S/N [{sn_code}] trên chuỗi khối Nexora", "previous_hash": h3, "block_hash": h4, "short_hash": f"0x{h4[:8]}...{h4[-6:]}"},
                    ]
                    try:
                        cur.execute(
                            """INSERT INTO user_hardware_garage (
                                user_id, order_id, product_id, product_name, brand, category,
                                serial_no, purchase_date, warranty_months, total_days, activated_ts, merkle_root_hash, chain_json, status
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 36, 1080, ?, ?, ?, 'ACTIVE')""",
                            (int(ord_row["buyer_id"] or 1), oid, int(oi["product_id"] or 1), p_title, p_brand, p_cat, sn_code, now_str[:10], time.time(), h4, json.dumps(chain_blocks, ensure_ascii=False)),
                        )
                    except Exception:
                        pass
                    try:
                        stars = random.choice([5, 5, 5, 5, 4])
                        cur.execute(
                            """INSERT INTO product_reviews (product_id, user_name, rating, comment, created_at, quality_rating, warranty_rating, shipping_rating, service_rating)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                            (int(oi["product_id"] or 1), str(ord_row["customer_name"]), stars, random.choice(REALISTIC_REVIEWS), now_str, stars, 5, 5, 5),
                        )
                        avg_r = cur.execute("SELECT ROUND(AVG(rating), 1) FROM product_reviews WHERE product_id = ?", (int(oi["product_id"] or 1),)).fetchone()
                        if avg_r and avg_r[0]:
                            cur.execute("UPDATE products SET rating = ? WHERE id = ?", (float(avg_r[0]), int(oi["product_id"] or 1)))
                    except Exception:
                        pass
                    rma_note = ""
                    if random.random() < 0.28:
                        try:
                            bk_code = f"RMA-{oid}-{secrets.randbelow(899)+100}"
                            cur.execute(
                                """INSERT INTO warranty_service_bookings (booking_code, user_id, serial_no, service_type, schedule_time, address, note, status, created_at)
                                   VALUES (?, ?, ?, 'Vệ sinh & Kiểm tra kỹ thuật tận nơi 2H', ?, 'TP. Hồ Chí Minh', ?, 'scheduled', ?)""",
                                (bk_code, int(ord_row["buyer_id"] or 1), sn_code, (now_dt + timedelta(days=3)).strftime("%Y-%m-%d 09:30"), p_title, now_str),
                            )
                            rma_note = " + Đặt lịch bảo trì tận nơi"
                        except Exception:
                            pass
                    _log(
                        "aftersales_warranty",
                        "DELIVERED_WARRANTY_REVIEW",
                        f"✅ Hoàn tất #NVD-{oid}: Giải ngân {int(net_payout):,}₫ • Cấp Hộ chiếu BH [{sn_code}] & Đánh giá {stars}★{rma_note}.",
                    )
            return completed_now

        # --- FAMILY 6B: REALISTIC BUYER ORDER CANCELLATION (REFUND ESCROW + RESTOCK) ---
        CANCEL_REASONS = [
            "Đổi ý muốn nâng cấp lên phiên bản cấu hình cao hơn",
            "Chọn nhầm phiên bản màu sắc, hủy đơn để đặt lại",
            "Muốn áp thêm mã ưu đãi vừa săn được từ Nông Trại",
            "Thay đổi địa chỉ nhận hàng sang cơ quan vào cuối tuần",
        ]

        def _act_order_cancellation():
            cand = cur.execute(
                """SELECT id, buyer_id, customer_name, total_amount
                   FROM orders
                   WHERE is_bot_order = 1
                     AND status IN ('pending', 'confirmed', 'processing')
                     AND COALESCE(logistics_stage, 'ESCROW_LOCKED') IN ('AWAITING_PAYMENT', 'ESCROW_LOCKED', 'PACKED_AT_WAREHOUSE')
                   ORDER BY RANDOM() LIMIT 1"""
            ).fetchone()
            if not cand:
                return False
            oid_c = int(cand["id"])
            uid_c = int(cand["buyer_id"] or 0)
            tot_c = float(cand["total_amount"] or 0)
            reason_c = random.choice(CANCEL_REASONS)
            cur.execute(
                """UPDATE orders
                   SET status = 'cancelled', logistics_stage = 'CANCELLED', escrow_status = 'refunded',
                       return_reason = ?, refunded_amount = ?
                   WHERE id = ?""",
                (reason_c, tot_c, oid_c),
            )
            for oi_c in cur.execute("SELECT product_id, quantity FROM order_items WHERE order_id = ?", (oid_c,)).fetchall():
                cur.execute(
                    "UPDATE products SET stock = COALESCE(stock, 0) + ?, sold_count = MAX(0, COALESCE(sold_count, 0) - ?) WHERE id = ?",
                    (int(oi_c["quantity"] or 1), int(oi_c["quantity"] or 1), int(oi_c["product_id"])),
                )
            if uid_c > 0 and tot_c > 0:
                cur.execute("UPDATE users SET wallet_balance = COALESCE(wallet_balance, 0) + ? WHERE id = ?", (tot_c, uid_c))
                try:
                    cur.execute(
                        """INSERT INTO bank_transactions (user_id, tx_code, tx_type, amount, balance_after, note, created_at)
                           VALUES (?, ?, 'ESCROW_REFUND', ?, 0, ?, ?)""",
                        (uid_c, f"REFUND-{oid_c}-{secrets.randbelow(899)+100}", tot_c, f"Hoàn tiền 100% hủy đơn #NVD-{oid_c}: {reason_c}", now_str),
                    )
                except Exception:
                    pass
            _log("order_cancel", "ORDER_CANCELLED_BY_BUYER", f"↩️ [{cand['customer_name']}] hủy đơn #NVD-{oid_c} ({reason_c}) → hoàn {int(tot_c):,}₫ về Ví & cộng lại tồn kho.")
            return True

        # --- FAMILY 6C: MULTI-STAGE REALISTIC DISPUTES & 3-PARTY ARBITRATION ---
        DISPUTE_SCENARIOS = [
            ("Vỏ hộp bị móp góc nhẹ khi vận chuyển — yêu cầu kiểm định đồng kiểm", "SOP-01", 50000, "Tặng mã bồi hoàn 50.000₫ & giữ nguyên bảo hành chính hãng 36 tháng"),
            ("Thiếu dây cáp nguồn phụ kiện đi kèm trong hộp sản phẩm", "SOP-02", 150000, "Gian hàng gửi bù phụ kiện hỏa tốc miễn phí + hoàn 150.000₫ thiện chí"),
            ("Màn hình xuất hiện 2 điểm ảnh bất thường khi kiểm tra mở hộp", "SOP-03", 0, "Chấp thuận đổi mới 1-đổi-1 ngay trong 24h, phong tỏa Escrow đến khi giao máy mới"),
            ("Gian hàng giao nhầm phiên bản màu sắc so với phân loại đã đặt", "SOP-02", 200000, "Hỗ trợ thu hồi đổi đúng màu miễn phí vận chuyển + tặng mã ưu đãi 200.000₫"),
            ("Giao hàng trễ cam kết hỏa tốc 2H do thời tiết — yêu cầu đối chiếu SLA", "SOP-04", 50000, "Tự động kích hoạt cam kết giao trễ: bồi hoàn ngay 50.000₫ vào Ví khách hàng"),
            ("Thiết bị phát tiếng quạt tản nhiệt bất thường khi chạy tải nặng", "SOP-05", 0, "Cử kỹ thuật viên kiểm tra tận nơi 2H và kích hoạt đổi mới nếu lỗi phần cứng"),
        ]

        def _act_dispute_lifecycle(bt):
            # Progress existing open/investigating disputes first so Arbitration Court feels genuinely alive!
            existing_d = cur.execute(
                "SELECT id, case_code, order_id, buyer_id, buyer_name, seller_name, status, amount, refund_amount, reason "
                "FROM disputes WHERE LOWER(COALESCE(status, '')) IN ('open', 'pending', 'investigating') ORDER BY id ASC LIMIT 1"
            ).fetchone()
            if existing_d and random.random() < 0.65:
                did = int(existing_d["id"])
                d_st = str(existing_d["status"] or "open").lower()
                if d_st in ("open", "pending"):
                    s_resp = "Gian hàng đã trích xuất video đóng gói & biên bản kiểm tra Serial Number tại kho, sẵn sàng hỗ trợ đổi mới hoặc hoàn phí thiện chí theo SOP."
                    cur.execute(
                        "UPDATE disputes SET status = 'investigating', workflow_step = 2, seller_response = ?, seller_evidence = 'Video đóng gói SOP-01 + Phiếu cân nặng bưu cục' WHERE id = ?",
                        (s_resp, did),
                    )
                    _log("arbitration_ai", "DISPUTE_SELLER_REPLIED", f"🗣️ Gian hàng [{existing_d['seller_name'] or 'Đối tác Mall'}] đã gửi bằng chứng đối chất cho hồ sơ #{existing_d['case_code']} (Đơn #NVD-{existing_d['order_id']}).")
                else:
                    ref_v = float(existing_d["refund_amount"] or 50000)
                    res_act = f"Phán quyết Trọng tài: Hoàn {int(ref_v):,}₫ vào Ví khách & giải ngân phần còn lại cho Gian hàng." if ref_v > 0 else "Phán quyết Trọng tài: Gian hàng đổi mới 1-đổi-1 miễn phí vận chuyển 2 chiều."
                    cur.execute(
                        "UPDATE disputes SET status = 'resolved', workflow_step = 4, resolution_action = ?, admin_note = ? WHERE id = ?",
                        (res_act, f"Đã phân xử minh bạch lúc {now_str}", did),
                    )
                    if ref_v > 0 and int(existing_d["buyer_id"] or 0) > 0:
                        cur.execute("UPDATE users SET wallet_balance = COALESCE(wallet_balance, 0) + ? WHERE id = ?", (ref_v, int(existing_d["buyer_id"])))
                    cur.execute("UPDATE orders SET escrow_status = 'released' WHERE id = ?", (int(existing_d["order_id"] or 0),))
                    _log("arbitration_ai", "DISPUTE_ARBITRATION_RESOLVED", f"⚖️ Hội đồng Trọng tài chốt phán quyết hồ sơ #{existing_d['case_code']} (Đơn #NVD-{existing_d['order_id']}): {res_act}")
                return True

            if not bt:
                return False
            bid_d, bname_d, _, _, _ = bt
            ord_d = cur.execute(
                """SELECT o.id, o.total_amount, o.buyer_id, o.customer_name,
                          COALESCE(oi.seller_id, 2) AS sid,
                          COALESCE(u.store_name, u.company_name, 'Gian hàng Chính hãng') AS sname
                   FROM orders o
                   LEFT JOIN order_items oi ON oi.order_id = o.id
                   LEFT JOIN users u ON u.id = oi.seller_id
                   WHERE o.is_bot_order = 1
                     AND o.status IN ('shipping', 'delivered', 'completed')
                     AND o.id NOT IN (SELECT COALESCE(order_id, 0) FROM disputes WHERE LOWER(COALESCE(status, '')) NOT IN ('resolved', 'closed'))
                   ORDER BY RANDOM() LIMIT 1"""
            ).fetchone()
            if not ord_d:
                return False
            d_reason, d_sop, d_ref, d_sugg = random.choice(DISPUTE_SCENARIOS)
            c_code = f"ARB-{now_dt.strftime('%m%d')}-{ord_d['id']}-{secrets.randbelow(89)+10}"
            use_uid = int(ord_d["buyer_id"] or bid_d)
            use_uname = str(ord_d["customer_name"] or bname_d)
            cur.execute(
                """INSERT INTO disputes (
                    case_code, order_id, buyer_id, buyer_name, seller_id, seller_name,
                    reason, description, status, workflow_step, amount, refund_amount,
                    sop_code, buyer_evidence, ai_score, ai_level, ai_suggestion, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'open', 1, ?, ?, ?, 'Ảnh mở hộp đồng kiểm + mã vận đơn QR SOP-01', 86, 'MEDIUM', ?, ?)""",
                (
                    c_code, int(ord_d["id"]), use_uid, use_uname, int(ord_d["sid"] or 2), str(ord_d["sname"]),
                    d_reason, d_reason, float(ord_d["total_amount"] or 0), float(d_ref), d_sop, d_sugg, now_str,
                ),
            )
            cur.execute("UPDATE orders SET escrow_status = 'disputed' WHERE id = ?", (int(ord_d["id"]),))
            _log("arbitration_ai", "DISPUTE_OPENED_BY_BUYER", f"🚨 [{use_uname}] mở hồ sơ khiếu nại #{c_code} cho đơn #NVD-{ord_d['id']} ({d_reason}) → phong tỏa Escrow chờ đối chất.")
            return True

        # --- FAMILY 7: AUCTION ROBIN HOOD, AI TRADE-IN, ORDER CANCEL & ARBITRATION ---
        def _act_auction_tradein_and_arbitration(bt):
            if not bt:
                return
            bid, bname, _, _, persona = bt
            roll = random.random()
            if (full_sweep or roll < 0.45) and int(cfg.get("auto_auction_bids") or 0) == 1:
                au = cur.execute(
                    "SELECT id, title, current_price, min_step_price, highest_bidder_id, end_time, COALESCE(anti_snipe_extensions, 0) AS exts "
                    "FROM auctions WHERE UPPER(COALESCE(status, '')) = 'ACTIVE' AND COALESCE(auction_type, 'standard') = 'standard' "
                    "AND COALESCE(highest_bidder_id, 0) != ? ORDER BY RANDOM() LIMIT 1",
                    (bid,),
                ).fetchone()
                if not au:
                    au = cur.execute(
                        "SELECT id, title, current_price, min_step_price, highest_bidder_id, end_time, COALESCE(anti_snipe_extensions, 0) AS exts "
                        "FROM auctions WHERE UPPER(COALESCE(status, '')) = 'ACTIVE' AND COALESCE(auction_type, 'standard') = 'standard' ORDER BY RANDOM() LIMIT 1"
                    ).fetchone()
                if au and int(au["highest_bidder_id"] or 0) != bid:
                    aid = int(au["id"])
                    step_amt = max(100000.0, float(au["min_step_price"] or 200000))
                    next_bid = float(au["current_price"] or 5000000) + step_amt
                    dep_locked = round(next_bid * 0.1)
                    now_ts_b = time.time()
                    end_ts_b = float(au["end_time"] or (now_ts_b + 3600))
                    if end_ts_b < now_ts_b + 60:
                        end_ts_b = now_ts_b + 3600
                    snipe_trig = 1 if (end_ts_b - now_ts_b) <= 30 else 0
                    new_exts = int(au["exts"] or 0) + (1 if snipe_trig else 0)
                    if snipe_trig:
                        end_ts_b += 30.0
                    prev_bids = cur.execute(
                        "SELECT id, bidder_id, deposit_locked FROM auction_bids WHERE auction_id = ? AND COALESCE(is_refunded, 0) = 0",
                        (aid,),
                    ).fetchall()
                    for pb in prev_bids:
                        if int(pb["bidder_id"] or 0) > 0 and float(pb["deposit_locked"] or 0) > 0:
                            cur.execute(
                                "UPDATE users SET wallet_balance = COALESCE(wallet_balance, 0) + ?, bank_balance = COALESCE(bank_balance, 0) + ? WHERE id = ?",
                                (float(pb["deposit_locked"]), float(pb["deposit_locked"]), int(pb["bidder_id"])),
                            )
                        cur.execute("UPDATE auction_bids SET is_refunded = 1 WHERE id = ?", (int(pb["id"]),))
                    cur.execute(
                        """INSERT INTO auction_bids (auction_id, bidder_id, bidder_name, bid_amount, deposit_locked, is_refunded, anti_snipe_triggered, bid_time)
                           VALUES (?, ?, ?, ?, ?, 0, ?, ?)""",
                        (aid, bid, bname, next_bid, dep_locked, snipe_trig, now_str),
                    )
                    exact_bid_cnt = int(cur.execute("SELECT COUNT(*) FROM auction_bids WHERE auction_id = ?", (aid,)).fetchone()[0] or 1)
                    cur.execute(
                        "UPDATE auctions SET current_price = ?, highest_bidder_id = ?, highest_bidder_name = ?, total_bids = ?, end_time = ?, anti_snipe_extensions = ? WHERE id = ?",
                        (next_bid, bid, bname, exact_bid_cnt, end_ts_b, new_exts, aid),
                    )
                    fee_inc = round(step_amt * 0.08)
                    try:
                        cur.execute(
                            """INSERT INTO platform_fund_ledger (event_type, amount, detail, actor_username, created_at)
                               VALUES ('AUCTION_FEE_INFLOW', ?, ?, ?, ?)""",
                            (fee_inc, f"Phí đấu giá phiên #{aid} → Quỹ Robin Hood tài trợ Wishlist", bname, now_str),
                        )
                    except Exception:
                        pass
                    _log("robin_hood_auction", "ROBIN_HOOD_AUCTION_BID", f"🔨 [{bname}] trả giá {int(next_bid):,}₫ cho phiên #{aid} [{str(au['title'])[:34]}] (hoàn cọc người cũ & bơm Quỹ Robin Hood).")
            if (not full_sweep) and roll >= 0.45 and roll < 0.67:
                old_devices = [
                    ("RTX 3080 10GB Gaming OC", "NVIDIA", "gpu", 14500000, 8900000),
                    ("Intel Core i7-13700K Box Chính Hãng", "Intel", "cpu", 9200000, 5600000),
                    ("Màn Hình Gaming 27 inch 165Hz IPS", "LG", "monitor", 6500000, 3400000),
                    ("Laptop Gaming RTX 3060 16GB RAM", "ASUS", "laptop", 22000000, 12500000),
                ]
                dev_name, dev_brand, dev_cat, mkt_new, est_val = random.choice(old_devices)
                try:
                    cur.execute(
                        """INSERT INTO trade_in_evaluations (
                            user_id, username, device_hint, brand, model, category,
                            condition_grade, condition_label, market_new_price, suggested_trade_in_price,
                            escrow_bonus_subsidies, final_payout_price, status, admin_note, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, 'Grade A+', 'Hồ sơ S/N Minh Bạch +12%', ?, ?, 500000, ?, 'EVALUATED',
                                  'Định giá tự động ưu đãi +12% cho thiết bị có Hộ chiếu Bảo hành điện tử.', ?, ?)""",
                        (bid, bname, dev_name, dev_brand, dev_name, dev_cat, mkt_new, est_val, est_val + 500000, now_str, now_str),
                    )
                    _log("trade_in_ai", "AI_TRADE_IN_EVAL", f"♻️ [{bname}] gửi [{dev_name}] thẩm định Thu cũ Đổi mới AI → định giá thu mua {int(est_val + 500000):,}₫.")
                except Exception:
                    pass
            elif (not full_sweep) and roll >= 0.67 and roll < 0.84:
                if not _act_order_cancellation():
                    _act_dispute_lifecycle(bt)
            elif (not full_sweep) and roll >= 0.84:
                _act_dispute_lifecycle(bt)

        # --- FAMILY 8: STATEFUL MULTI-STEP USER BEHAVIOR CHAINS (8 KỊCH BẢN LIÊN HOÀN) ---
        CHAIN_SPECS = [
            ("CHAIN_PC_DEEP_BUY", "🖥️ Chuỗi Mua Sắm PC Chuyên Sâu", 6),
            ("CHAIN_TRADEIN_UPGRADE", "♻️ Chuỗi Thu Cũ Đổi Mới Lên Đời (+12%)", 4),
            ("CHAIN_ROBINHOOD_AUCTION", "🔨 Chuỗi Đấu Giá Bơm Quỹ Robin Hood", 4),
            ("CHAIN_FARM_VOUCHER_SNIPE", "🌱 Chuỗi Nông Trại → Săn Voucher → Chốt Deal", 4),
            ("CHAIN_AFTERSALES_RMA_SLA", "🛡️ Chuỗi Hậu Mãi S/N & Bảo Trì 2H", 4),
            ("CHAIN_WINDOW_CART_RECOVER", "🛒 Chuỗi Cân Nhắc Giỏ Hàng → Hạ Giá → Chốt Đơn", 4),
            ("CHAIN_ORDER_CANCEL_REORDER", "↩️ Chuỗi Đặt Đơn → Hủy Đổi Cấu Hình → Đặt Lại Dùng Mã", 4),
            ("CHAIN_DISPUTE_ARBITRATION", "⚖️ Chuỗi Nhận Hàng → Khiếu Nại Đối Chất → Trọng Tài Phân Xử", 4),
        ]

        def _advance_or_start_behavior_chain(bt):
            if not bt:
                return
            bid, bname, baddr, bphone, persona = bt
            j_row = cur.execute(
                "SELECT * FROM bot_user_journeys WHERE status = 'active' ORDER BY updated_at ASC LIMIT 1"
            ).fetchone()
            if j_row and random.random() < 0.72:
                j = dict(j_row)
                jid = int(j["id"])
                j_uid = int(j["buyer_id"])
                j_name = str(j["buyer_name"] or bname)
                c_code = str(j["chain_code"])
                c_label = str(j["chain_label"])
                nxt_step = int(j["current_step"] or 0) + 1
                tot_steps = int(j["total_steps"] or 4)
                j_u_row = cur.execute(
                    "SELECT id, full_name, COALESCE(shipping_address, address, 'TP. Hồ Chí Minh') AS addr, COALESCE(phone, '0912345678') AS ph FROM users WHERE id = ?",
                    (j_uid,),
                ).fetchone()
                j_bt = (j_uid, str(j_u_row["full_name"]), str(j_u_row["addr"]), str(j_u_row["ph"]), persona) if j_u_row else bt
            else:
                c_code, c_label, tot_steps = random.choice(CHAIN_SPECS)
                nxt_step = 1
                j_bt = bt
                j_uid, j_name = bid, bname
                cur.execute(
                    """INSERT INTO bot_user_journeys (
                        buyer_id, buyer_name, persona_code, persona_label, chain_code, chain_label,
                        current_step, total_steps, status, last_detail, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, 0, ?, 'active', 'Khởi động chuỗi hành vi', ?, ?)""",
                    (j_uid, j_name, persona["code"], persona["label"], c_code, c_label, tot_steps, now_str, now_str),
                )
                jid = int(cur.lastrowid)
                j = {"id": jid, "target_product_id": 0, "target_order_id": 0, "target_eval_id": 0}

            step_desc = ""
            if c_code == "CHAIN_PC_DEEP_BUY":
                if nxt_step == 1:
                    _act_browse_cart_and_chat(j_bt)
                    step_desc = "Tìm kiếm & đối chiếu linh kiện PC phù hợp cấu hình"
                elif nxt_step == 2:
                    _act_gamification_farm(j_bt)
                    step_desc = "Tích Xu điểm danh & lưu Voucher giảm giá vào Ví"
                elif nxt_step == 3:
                    _act_browse_cart_and_chat(j_bt)
                    step_desc = "Nhắn Chat AI Shop hỏi bảo hành & cho vào Giỏ hàng"
                elif nxt_step == 4:
                    _act_checkout_order(j_bt)
                    step_desc = "Quét VietQR khóa bảo lãnh Escrow & chọn Shipper chuẩn hạng"
                elif nxt_step == 5:
                    _act_logistics_warranty_review(max_orders_step=2)
                    step_desc = "Theo dõi Shipper 6 chặng giao hỏa tốc NVX"
                else:
                    _act_logistics_warranty_review(max_orders_step=2)
                    step_desc = "Nhận hàng thành công, kích hoạt Hộ chiếu S/N & đánh giá 5★"
            elif c_code == "CHAIN_TRADEIN_UPGRADE":
                if nxt_step == 1:
                    old_devs = [
                        ("RTX 3080 10GB Gaming OC (Có Hộ Chiếu S/N)", "NVIDIA", "gpu", 14500000, 9200000),
                        ("Intel Core i7-13700K Box Chính Hãng", "Intel", "cpu", 9200000, 5800000),
                        ("Laptop Gaming RTX 4060 16GB RAM", "ASUS", "laptop", 25500000, 15200000),
                        ("Màn Hình OLED 27 inch 240Hz", "LG", "monitor", 16800000, 9900000),
                    ]
                    dn, db, dc, m_new, est_v = random.choice(old_devs)
                    bonus12 = round((est_v * 0.12) / 50000) * 50000
                    cur.execute(
                        """INSERT INTO trade_in_evaluations (
                            user_id, username, device_hint, brand, model, category,
                            condition_grade, condition_label, market_new_price, suggested_trade_in_price,
                            escrow_bonus_subsidies, final_payout_price, status, admin_note, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, 'Grade S+ (S/N)', 'Hồ sơ S/N Minh Bạch +12%', ?, ?, ?, ?, 'EVALUATED',
                                  'Tự động định giá AI + thưởng 12% tài sản số.', ?, ?)""",
                        (j_uid, j_name, dn, db, dn, dc, m_new, est_v, bonus12, est_v + bonus12, now_str, now_str),
                    )
                    ev_id = int(cur.lastrowid)
                    cur.execute("UPDATE bot_user_journeys SET target_eval_id = ? WHERE id = ?", (ev_id, jid))
                    step_desc = f"Gửi [{dn}] thẩm định Thu Cũ AI → định giá {int(est_v + bonus12):,}₫ (+12% S/N)"
                    _log("trade_in_ai", "CHAIN_TRADEIN_VALUATION", f"♻️ [{j_name}] (Bước {nxt_step}/{tot_steps} {c_label}): {step_desc}.")
                elif nxt_step == 2:
                    ev_id = int(j.get("target_eval_id") or 0)
                    pk_code = f"NX-TRADEIN-{int(time.time()) % 100000}-{ev_id or jid}"
                    if ev_id > 0:
                        cur.execute(
                            "UPDATE trade_in_evaluations SET status = 'ACCEPTED_ESCROW', pickup_tracking_code = ?, updated_at = ? WHERE id = ?",
                            (pk_code, now_str, ev_id),
                        )
                    step_desc = f"Chốt giá Thu Cũ, khóa tiền vào Túi Escrow & cấp mã Shipper thu máy [{pk_code}]"
                    _log("trade_in_ai", "CHAIN_TRADEIN_ACCEPT", f"🔒 [{j_name}] (Bước {nxt_step}/{tot_steps} {c_label}): {step_desc}.")
                elif nxt_step == 3:
                    _act_checkout_order(j_bt)
                    step_desc = "Dùng tiền Thu Cũ bù chênh lệch chốt đơn lên đời linh kiện mới"
                else:
                    _act_logistics_warranty_review(max_orders_step=2)
                    step_desc = "Hoàn tất lên đời, giải ngân Escrow & kích hoạt S/N mới"
            elif c_code == "CHAIN_ROBINHOOD_AUCTION":
                if nxt_step == 1:
                    cur.execute("UPDATE users SET wallet_balance = COALESCE(wallet_balance, 0) + 30000000 WHERE id = ?", (j_uid,))
                    step_desc = "Nạp 30.000.000₫ vào Ví Nexora Pay chuẩn bị ký quỹ 10% đấu giá"
                    _log("robin_hood_auction", "CHAIN_AUCTION_TOPUP", f"💳 [{j_name}] (Bước {nxt_step}/{tot_steps} {c_label}): {step_desc}.")
                elif nxt_step in (2, 3):
                    _act_auction_tradein_and_arbitration(j_bt)
                    step_desc = "Đặt cọc & cạnh tranh trả giá (+30s Anti-Sniping) bơm Quỹ Robin Hood"
                else:
                    _act_gamification_farm(j_bt)
                    step_desc = "Quỹ Robin Hood tái phân phối Voucher cho khách Wishlist"
            elif c_code == "CHAIN_FARM_VOUCHER_SNIPE":
                if nxt_step in (1, 2):
                    _act_gamification_farm(j_bt)
                    step_desc = "Điểm danh chuỗi ngày, tưới Nông trại & quay Vòng quay nhận Xu/Voucher"
                elif nxt_step == 3:
                    _act_price_equilibrium_and_restock()
                    step_desc = "Theo dõi biểu đồ Cung–Cầu chờ nhịp hạ giá Flash Drop"
                else:
                    _act_checkout_order(j_bt)
                    step_desc = "Áp Voucher vừa săn chốt đơn tiết kiệm chi phí"
            elif c_code == "CHAIN_AFTERSALES_RMA_SLA":
                if nxt_step == 1:
                    _act_logistics_warranty_review(max_orders_step=2)
                    step_desc = "Kiểm tra Hộ chiếu Bảo hành điện tử 4 trạm SHA-256"
                elif nxt_step == 2:
                    sn_r = cur.execute("SELECT serial_no, product_name FROM user_hardware_garage ORDER BY RANDOM() LIMIT 1").fetchone()
                    sn_val = sn_r["serial_no"] if sn_r else f"NX-SN-2026-{jid:05d}"
                    bk_code = f"RMA-{jid}-{secrets.randbelow(899)+100}"
                    try:
                        cur.execute(
                            """INSERT INTO warranty_service_bookings (booking_code, user_id, serial_no, service_type, schedule_time, address, note, status, created_at)
                               VALUES (?, ?, ?, 'Vệ sinh tản nhiệt & kiểm tra kỹ thuật 2H tận nơi', ?, 'TP. Hồ Chí Minh', 'Đặt lịch từ chuỗi hậu mãi', 'CONFIRMED', ?)""",
                            (bk_code, j_uid, sn_val, (now_dt + timedelta(days=2)).strftime("%Y-%m-%d 10:00"), now_str),
                        )
                    except Exception:
                        pass
                    step_desc = f"Đặt lịch bảo trì tận nơi 2H [{bk_code}] cho thiết bị S/N {sn_val}"
                    _log("aftersales_warranty", "CHAIN_RMA_BOOKING", f"🔧 [{j_name}] (Bước {nxt_step}/{tot_steps} {c_label}): {step_desc}.")
                elif nxt_step == 3:
                    _act_browse_cart_and_chat(j_bt)
                    step_desc = "Trao đổi trực tiếp với AI Gian hàng về linh kiện nâng cấp thêm"
                else:
                    if random.random() < 0.35:
                        ord_d = cur.execute("SELECT id, total_amount FROM orders WHERE is_bot_order = 1 ORDER BY RANDOM() LIMIT 1").fetchone()
                        if ord_d:
                            try:
                                cur.execute(
                                    """INSERT INTO disputes (case_code, order_id, buyer_id, buyer_name, seller_id, reason, status, amount, refund_amount, sop_code, ai_suggestion, created_at)
                                       VALUES (?, ?, ?, ?, 2, 'Kiểm tra móp vỏ hộp ngoài khi nhận hàng (SOP-01)', 'resolved', ?, 50000, 'SOP-01',
                                               '⚖️ Trọng tài AI xác minh ảnh đồng kiểm SOP-01: Tự động cấp Voucher đền bù HOATOC50K.', ?)""",
                                    (f"ARB-{ord_d['id']}-{secrets.randbelow(899)+100}", int(ord_d["id"]), j_uid, j_name, float(ord_d["total_amount"] or 0), now_str),
                                )
                            except Exception:
                                pass
                            step_desc = f"Đối chất SLA SOP-01 đơn #NVD-{ord_d['id']} → Trọng tài AI cấp HOATOC50K"
                            _log("arbitration_ai", "CHAIN_SLA_ARBITRATION", f"⚖️ [{j_name}] (Bước {nxt_step}/{tot_steps} {c_label}): {step_desc}.")
                    else:
                        _act_logistics_warranty_review(max_orders_step=1)
                        step_desc = "Hoàn tất bảo trì & xác nhận hài lòng 5★"
            elif c_code == "CHAIN_ORDER_CANCEL_REORDER":
                if nxt_step == 1:
                    _act_checkout_order(j_bt)
                    step_desc = "Đặt đơn hàng mới và khóa bảo lãnh Escrow"
                elif nxt_step == 2:
                    _act_order_cancellation()
                    step_desc = "Hủy đơn trước khi giao để đổi cấu hình — nhận hoàn tiền 100% về Ví"
                elif nxt_step == 3:
                    _act_gamification_farm(j_bt)
                    step_desc = "Săn thêm mã ưu đãi giảm giá trước khi đặt lại"
                else:
                    _act_checkout_order(j_bt)
                    step_desc = "Đặt lại đơn cấu hình mới thành công với mã giảm giá"
            elif c_code == "CHAIN_DISPUTE_ARBITRATION":
                if nxt_step == 1:
                    _act_logistics_warranty_review(max_orders_step=3)
                    step_desc = "Nhận kiện hàng và tiến hành mở hộp đồng kiểm"
                elif nxt_step == 2:
                    _act_dispute_lifecycle(j_bt)
                    step_desc = "Gửi hồ sơ khiếu nại kèm ảnh đồng kiểm & phong tỏa Escrow"
                elif nxt_step == 3:
                    _act_dispute_lifecycle(j_bt)
                    step_desc = "Gian hàng cung cấp bằng chứng đóng gói đối chất 3 bên"
                else:
                    _act_dispute_lifecycle(j_bt)
                    step_desc = "Hội đồng Trọng tài phân xử minh bạch & hoàn tất giải ngân"
            else:
                # CHAIN_WINDOW_CART_RECOVER
                if nxt_step == 1:
                    _act_browse_cart_and_chat(j_bt)
                    step_desc = "Lướt xem nhiều mẫu & so sánh mức giá giữa các gian hàng"
                elif nxt_step == 2:
                    _act_browse_cart_and_chat(j_bt)
                    step_desc = "Thêm vào Giỏ hàng & bật theo dõi biến động giá"
                elif nxt_step == 3:
                    _act_price_equilibrium_and_restock()
                    step_desc = "Cung–Cầu điều chỉnh giảm giá & gửi chuông báo giá"
                else:
                    _act_checkout_order(j_bt)
                    step_desc = "Khách quay lại giỏ hàng chốt đơn sau khi nhận báo giảm giá"

            new_st = "completed" if nxt_step >= tot_steps else "active"
            cur.execute(
                "UPDATE bot_user_journeys SET current_step = ?, status = ?, last_detail = ?, updated_at = ? WHERE id = ?",
                (min(nxt_step, tot_steps), new_st, step_desc[:240], now_str, jid),
            )
            _log(
                "behavior_chain",
                f"{c_code}_S{nxt_step}",
                f"🔗 [{j_name}] • {c_label} (Bước {min(nxt_step, tot_steps)}/{tot_steps}{' — HOÀN TẤT' if new_st == 'completed' else ''}): {step_desc}.",
            )

        if full_sweep:
            _act_supply_and_launch()
            bt = _pick_or_create_buyer(force_new=True)
            _act_price_equilibrium_and_restock()
            _act_gamification_farm(bt)
            _act_browse_cart_and_chat(bt)
            _act_checkout_order(bt)
            # Advance existing orders multiple stages so full_sweep completes deliveries & posts real 5★ reviews!
            _act_logistics_warranty_review(max_orders_step=3)
            _act_logistics_warranty_review(max_orders_step=2)
            _act_order_cancellation()
            _act_dispute_lifecycle(bt)
            _act_auction_tradein_and_arbitration(bt)
            _advance_or_start_behavior_chain(bt)
        else:
            bt = _pick_or_create_buyer(force_new=False)
            if bt and random.random() < 0.42:
                _advance_or_start_behavior_chain(bt)
            else:
                weights = traffic["behavior_weights"]
                families = ["supply", "price", "gamify", "browse", "checkout", "logistics", "auction_tradein"]
                chosen = random.choices(families, weights=weights, k=1)[0]
                if chosen == "supply":
                    _act_supply_and_launch()
                elif chosen == "price":
                    _act_price_equilibrium_and_restock()
                elif chosen == "gamify":
                    _act_gamification_farm(bt)
                elif chosen == "browse":
                    _act_browse_cart_and_chat(bt)
                elif chosen == "checkout":
                    _act_checkout_order(bt)
                elif chosen == "logistics":
                    _act_logistics_warranty_review(max_orders_step=3)
                else:
                    _act_auction_tradein_and_arbitration(bt)

        cur.execute("DELETE FROM bot_user_journeys WHERE id NOT IN (SELECT id FROM bot_user_journeys ORDER BY id DESC LIMIT 200)")
        cur.execute("DELETE FROM ecosystem_bot_logs WHERE id NOT IN (SELECT id FROM ecosystem_bot_logs ORDER BY id DESC LIMIT 500)")
        cur.execute("UPDATE ecosystem_bot_config SET total_ticks = ?, last_tick_at = ?, updated_at = ? WHERE id = 1", (tick_no, now_str, now_str))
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
                payload={"event_no": tick_no, "action": actions_done[0]["action"], "actor": actor, "hour_vn": traffic["vn_hour"]},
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
    cancelled_orders = int(cur.execute("SELECT COUNT(*) FROM orders WHERE is_bot_order = 1 AND status = 'cancelled'").fetchone()[0] or 0)
    in_transit_orders = int(cur.execute("SELECT COUNT(*) FROM orders WHERE is_bot_order = 1 AND status IN ('confirmed', 'shipping')").fetchone()[0] or 0)
    open_disputes = 0
    resolved_disputes = 0
    try:
        open_disputes = int(cur.execute("SELECT COUNT(*) FROM disputes WHERE LOWER(COALESCE(status, '')) IN ('open', 'pending', 'investigating')").fetchone()[0] or 0)
        resolved_disputes = int(cur.execute("SELECT COUNT(*) FROM disputes WHERE LOWER(COALESCE(status, '')) = 'resolved'").fetchone()[0] or 0)
    except Exception:
        pass

    warranties_cnt = 0
    reviews_cnt = 0
    tradein_cnt = 0
    active_journeys = 0
    completed_journeys = 0
    recent_journeys = []
    try:
        warranties_cnt = int(cur.execute("SELECT COUNT(*) FROM user_hardware_garage WHERE serial_no LIKE 'NX-SN-2026-%'").fetchone()[0] or 0)
    except Exception:
        pass
    try:
        reviews_cnt = int(cur.execute("SELECT COUNT(*) FROM product_reviews").fetchone()[0] or 0)
    except Exception:
        pass
    try:
        tradein_cnt = int(cur.execute("SELECT COUNT(*) FROM trade_in_evaluations").fetchone()[0] or 0)
    except Exception:
        pass
    try:
        active_journeys = int(cur.execute("SELECT COUNT(*) FROM bot_user_journeys WHERE status = 'active'").fetchone()[0] or 0)
        completed_journeys = int(cur.execute("SELECT COUNT(*) FROM bot_user_journeys WHERE status = 'completed'").fetchone()[0] or 0)
        recent_journeys = [dict(r) for r in cur.execute("SELECT * FROM bot_user_journeys ORDER BY updated_at DESC, id DESC LIMIT 12").fetchall()]
    except Exception:
        pass

    # Aggregate diverse behavior counts from ecosystem_bot_logs
    behavior_breakdown = {}
    try:
        for r in cur.execute("SELECT bot_type, COUNT(*) AS c FROM ecosystem_bot_logs GROUP BY bot_type").fetchall():
            behavior_breakdown[str(r["bot_type"] or "other")] = int(r["c"] or 0)
    except Exception:
        pass

    logs = [dict(r) for r in cur.execute("SELECT * FROM ecosystem_bot_logs ORDER BY id DESC LIMIT 35").fetchall()]

    return {
        "ok": True,
        "engine": "NEXORA-REALTIME-24-7-FULLSITE-V20.9",
        "is_running_realtime": bool(enabled and _RUN_EVENT.is_set()),
        "max_limits": {"buyers": 500, "sellers": 150},
        "config": {
            "enabled": enabled,
            "traffic_mode": t_mode,
            "speed_multiplier": spd,
            "interval_sec": int(cfg.get("interval_sec") or 15),
            "auto_register_seller": bool(int(cfg.get("auto_register_seller") or 0)),
            "auto_register_buyer": bool(int(cfg.get("auto_register_buyer") or 0)),
            "auto_place_orders": bool(int(cfg.get("auto_place_orders") or 0)),
            "auto_auction_bids": bool(int(cfg.get("auto_auction_bids") or 0)),
            "auto_social_engagement": bool(int(cfg.get("auto_social_engagement") or 0)),
            "max_bot_sellers": int(cfg.get("max_bot_sellers") or 20),
            "max_bot_buyers": int(cfg.get("max_bot_buyers") or 50),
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
            "cancelled_orders": cancelled_orders,
            "in_transit_orders": in_transit_orders,
            "open_disputes": open_disputes,
            "resolved_disputes": resolved_disputes,
            "warranties_minted": warranties_cnt,
            "total_reviews": reviews_cnt,
            "trade_in_count": tradein_cnt,
            "active_journeys": active_journeys,
            "completed_journeys": completed_journeys,
            "live_events_last_60s": _LIVE_EVENTS_PER_MIN if enabled else 0.0,
            "log_count": len(logs),
        },
        "personas": BUYER_PERSONAS,
        "recent_journeys": recent_journeys,
        "behavior_breakdown": behavior_breakdown,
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
                _RUN_EVENT.wait()
                if _STOP_SIGNAL.is_set():
                    _RUN_EVENT.clear()
                    continue

                wait_sec = 2.8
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
                    rate_per_sec = max(0.06, tr["target_events_per_min"] / 60.0)
                    wait_sec = max(0.75, min(14.0, random.expovariate(rate_per_sec)))
                except Exception:
                    wait_sec = 2.8

                if not _STOP_SIGNAL.is_set() and _RUN_EVENT.is_set():
                    _execute_realtime_micro_step(get_conn, actor="realtime_24_7", full_sweep=False)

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
        return jsonify({"ok": True, "traffic_24_7": tr, "supply_demand_matrix": sd, "personas": BUYER_PERSONAS}), 200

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
        if t_mode not in ("auto_24_7", "cycle_24h_fast", "peak_rush", "normal_day", "late_night"):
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
            (int(curr.get("total_ticks") or 0), f"▶ Admin [{u.get('username')}] BẬT dòng mô phỏng Real-Time 24/7 (Chế độ: {t_mode}, Cường độ: {spd}x).", now_str),
        )
        conn.commit()
        conn.close()

        _STOP_SIGNAL.clear()
        _RUN_EVENT.set()
        _execute_realtime_micro_step(get_conn, actor=f"start:{u.get('username')}", full_sweep=False)

        c2 = get_conn()
        payload = _build_v205_full_status(c2.cursor())
        c2.close()
        payload["message"] = f"🟢 Đã BẬT chạy Real-Time 24/7 ({payload['traffic_24_7']['regime_label']} • {spd}x)! Bạn có thể bấm Dừng bất cứ lúc nào."
        return jsonify(payload), 200

    @app.route("/api/admin-dispute/ecosystem-bot/stop", methods=["POST"])
    def v205_ecosystem_bot_stop():
        conn = get_conn()
        cur = conn.cursor()
        u, err = _require_admin(cur)
        if err:
            conn.close()
            return err

        _STOP_SIGNAL.set()
        _RUN_EVENT.clear()

        curr = dict(cur.execute("SELECT * FROM ecosystem_bot_config WHERE id = 1").fetchone())
        now_str = datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("UPDATE ecosystem_bot_config SET enabled = 0, updated_by = ?, updated_at = ? WHERE id = 1", (u.get("username") or "admin", now_str))
        cur.execute(
            "INSERT INTO ecosystem_bot_logs (tick_no, bot_type, action, detail, created_at) VALUES (?, 'admin_ctl', 'REALTIME_STOP', ?, ?)",
            (int(curr.get("total_ticks") or 0), f"⏹ Admin [{u.get('username')}] đã DỪNG NGAY dòng mô phỏng Real-Time (sẵn sàng chạy tiếp bất cứ lúc nào).", now_str),
        )
        conn.commit()
        payload = _build_v205_full_status(cur)
        conn.close()
        payload["message"] = "⏹ Đã DỪNG NGAY LẬP TỨC dòng mô phỏng Real-Time! Bạn có thể bấm Chạy lại bất cứ lúc nào."
        return jsonify(payload), 200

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
        if t_mode not in ("auto_24_7", "cycle_24h_fast", "peak_rush", "normal_day", "late_night"):
            t_mode = "auto_24_7"
        spd = max(0.5, min(5.0, float(data.get("speed_multiplier") if data.get("speed_multiplier") is not None else (curr.get("speed_multiplier") or 1.0))))
        interval_sec = max(5, min(300, int(data.get("interval_sec", curr.get("interval_sec") or 15))))
        auto_seller = 1 if data.get("auto_register_seller", bool(curr.get("auto_register_seller", 1))) else 0
        auto_buyer = 1 if data.get("auto_register_buyer", bool(curr.get("auto_register_buyer", 1))) else 0
        auto_orders = 1 if data.get("auto_place_orders", bool(curr.get("auto_place_orders", 1))) else 0
        auto_bids = 1 if data.get("auto_auction_bids", bool(curr.get("auto_auction_bids", 1))) else 0
        auto_social = 1 if data.get("auto_social_engagement", bool(curr.get("auto_social_engagement", 1))) else 0
        max_s = max(1, min(150, int(data.get("max_bot_sellers", curr.get("max_bot_sellers") or 20))))
        max_b = max(1, min(500, int(data.get("max_bot_buyers", curr.get("max_bot_buyers") or 50))))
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
        payload["message"] = f"✅ Đã lưu cấu hình Real-Time 24/7 ({'ĐANG CHẠY' if enabled else 'ĐANG DỪNG'} • {t_mode} • {spd}x)!"
        return jsonify(payload), 200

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
            f"⚡ Đã kích hoạt trọn vẹn 1 đợt đa hành vi (#{tick_res.get('tick_no')}) — hoàn thành {len(tick_res.get('actions') or [])} nghiệp vụ thực tế!"
            if tick_res.get("ok") else (tick_res.get("error") or tick_res.get("message") or "Đang bận xử lý")
        )
        return jsonify(payload), 200

    def v205_ecosystem_bot_purge():
        conn = get_conn()
        cur = conn.cursor()
        u, err = _require_admin(cur)
        if err:
            conn.close()
            return err

        _STOP_SIGNAL.set()
        _RUN_EVENT.clear()

        bot_uids = [int(r["id"]) for r in cur.execute("SELECT id FROM users WHERE is_bot_account = 1").fetchall()]
        bot_oids = [int(r["id"]) for r in cur.execute("SELECT id FROM orders WHERE is_bot_order = 1").fetchall()]
        bot_pids = [int(r["id"]) for r in cur.execute("SELECT id FROM products WHERE is_bot_product = 1").fetchall()]

        if bot_oids:
            ph_o = ",".join("?" for _ in bot_oids)
            for tbl_o in ("order_items", "user_hardware_garage", "disputes"):
                try:
                    cur.execute(f"DELETE FROM {tbl_o} WHERE order_id IN ({ph_o})", tuple(bot_oids))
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
            try:
                cur.execute(f"DELETE FROM store_chat_messages WHERE session_id IN (SELECT id FROM store_chat_sessions WHERE buyer_id IN ({ph_u}))", tuple(bot_uids))
            except Exception:
                pass
            for tbl_u, col_u in [
                ("user_vouchers", "user_id"),
                ("auction_bids", "bidder_id"),
                ("user_favorites", "user_id"),
                ("user_price_watchlist", "user_id"),
                ("user_notifications", "user_id"),
                ("user_cart_items", "user_id"),
                ("user_behavior_logs", "user_id"),
                ("bank_transactions", "user_id"),
                ("store_chat_sessions", "buyer_id"),
                ("user_daily_checkins", "user_id"),
                ("wheel_spin_history", "user_id"),
                ("warranty_service_bookings", "user_id"),
                ("trade_in_evaluations", "user_id"),
                ("disputes", "buyer_id"),
            ]:
                try:
                    cur.execute(f"DELETE FROM {tbl_u} WHERE {col_u} IN ({ph_u})", tuple(bot_uids))
                except Exception:
                    pass
            cur.execute(f"DELETE FROM users WHERE id IN ({ph_u}) AND is_bot_account = 1", tuple(bot_uids))

        # Reconcile auction header state with remaining real auction_bids after bot purge
        try:
            for a_row in cur.execute("SELECT id, start_price FROM auctions WHERE COALESCE(auction_type, 'standard') = 'standard'").fetchall():
                aid = int(a_row["id"])
                cnt_r = int(cur.execute("SELECT COUNT(*) FROM auction_bids WHERE auction_id = ?", (aid,)).fetchone()[0] or 0)
                top_r = cur.execute(
                    "SELECT id, bidder_id, bidder_name, bid_amount FROM auction_bids WHERE auction_id = ? ORDER BY bid_amount DESC, id DESC LIMIT 1",
                    (aid,),
                ).fetchone()
                if top_r:
                    cur.execute("UPDATE auction_bids SET is_refunded = 1 WHERE auction_id = ? AND id != ?", (aid, int(top_r["id"])))
                    cur.execute("UPDATE auction_bids SET is_refunded = 0 WHERE id = ?", (int(top_r["id"]),))
                    cur.execute(
                        "UPDATE auctions SET current_price = ?, highest_bidder_id = ?, highest_bidder_name = ?, total_bids = ? WHERE id = ?",
                        (float(top_r["bid_amount"]), int(top_r["bidder_id"] or 1), str(top_r["bidder_name"]), cnt_r, aid),
                    )
                else:
                    cur.execute(
                        "UPDATE auctions SET current_price = COALESCE(start_price, current_price), highest_bidder_id = 0, highest_bidder_name = '', total_bids = 0 WHERE id = ?",
                        (aid,),
                    )
        except Exception:
            pass

        try:
            cur.execute("DELETE FROM bot_user_journeys")
        except Exception:
            pass
        cur.execute("DELETE FROM ecosystem_bot_logs")
        cur.execute(
            "UPDATE ecosystem_bot_config SET enabled = 0, traffic_mode = 'auto_24_7', speed_multiplier = 1.0, total_ticks = 0, last_tick_at = '' WHERE id = 1"
        )
        conn.commit()
        payload = _build_v205_full_status(cur)
        conn.close()
        payload["purged"] = {"bot_users": len(bot_uids), "bot_products": len(bot_pids), "bot_orders": len(bot_oids)}
        payload["message"] = f"🧹 Đã dừng & dọn sạch {len(bot_uids)} tài khoản Bot, {len(bot_pids)} SP mới & {len(bot_oids)} đơn hàng Bot (bảo toàn 100% dữ liệu gốc)!"
        return jsonify(payload), 200

    @app.route("/api/home/live-market-pulse", methods=["GET"])
    def v209_public_live_market_pulse():
        """
        Public privacy-safe real-time marketplace pulse powered by REAL DB tables across the 8 microservices.
        Zero PII exposed (names masked as 'Trần Minh H.', no emails/phones/addresses/balances).
        Makes real marketplace & 24/7 bot activity visibly alive across Home, Price Tracker, Auction & Storefront!
        """
        def _mask_name(raw_n: str) -> str:
            parts = [p for p in str(raw_n or "Khách hàng").strip().split() if p]
            if len(parts) <= 1:
                return parts[0] if parts else "Khách hàng"
            return " ".join(parts[:-1]) + " " + parts[-1][0] + "."

        conn = get_conn()
        cur = conn.cursor()
        try:
            cfg = dict(cur.execute("SELECT enabled, COALESCE(traffic_mode, 'auto_24_7') AS tm, COALESCE(speed_multiplier, 1.0) AS sp FROM ecosystem_bot_config WHERE id = 1").fetchone() or {})
            tr = _compute_circadian_traffic_state(cfg.get("tm") or "auto_24_7", float(cfg.get("sp") or 1.0))

            total_products = int(cur.execute("SELECT COUNT(*) FROM products").fetchone()[0] or 0)
            total_shops = int(cur.execute("SELECT COUNT(*) FROM users WHERE role IN ('seller', 'admin')").fetchone()[0] or 0)
            total_reviews = int(cur.execute("SELECT COUNT(*) FROM product_reviews").fetchone()[0] or 0)
            total_orders = int(cur.execute("SELECT COUNT(*) FROM orders").fetchone()[0] or 0)
            total_bids = int(cur.execute("SELECT COUNT(*) FROM auction_bids").fetchone()[0] or 0)

            events = []
            # 1. Recent real orders / deliveries / cancellations
            for r in cur.execute(
                """SELECT o.id, o.customer_name, o.status, o.total_amount, o.created_at,
                          oi.product_id, oi.product_name_snapshot
                   FROM orders o
                   LEFT JOIN order_items oi ON oi.order_id = o.id
                   ORDER BY o.id DESC LIMIT 5"""
            ).fetchall():
                st_l = str(r["status"] or "").lower()
                pname = str(r["product_name_snapshot"] or f"Đơn hàng #{r['id']}")[:44]
                pid_l = int(r["product_id"] or 1)
                if st_l == "cancelled":
                    icon, verb = "↩️", "vừa hủy & đổi cấu hình đơn"
                elif st_l == "completed":
                    icon, verb = "✅", "vừa nhận hàng & kích hoạt BH"
                else:
                    icon, verb = "🛍️", "vừa đặt mua"
                events.append({
                    "kind": "order",
                    "icon": icon,
                    "text": f"{_mask_name(r['customer_name'])} {verb} {pname}",
                    "link": f"/services/product/product-detail.html?id={pid_l}",
                    "time": str(r["created_at"] or "")[11:16] or tr["vn_time"][:5],
                })

            # 2. Recent real 4★-5★ reviews
            for r in cur.execute(
                """SELECT r.product_id, r.user_name, r.rating, r.created_at, p.name AS pname
                   FROM product_reviews r
                   LEFT JOIN products p ON p.id = r.product_id
                   ORDER BY r.id DESC LIMIT 3"""
            ).fetchall():
                events.append({
                    "kind": "review",
                    "icon": "⭐",
                    "text": f"{_mask_name(r['user_name'])} đánh giá {int(r['rating'] or 5)}★ cho {str(r['pname'] or 'sản phẩm')[:40]}",
                    "link": f"/services/product/product-detail.html?id={int(r['product_id'] or 1)}",
                    "time": str(r["created_at"] or "")[11:16] or tr["vn_time"][:5],
                })

            # 3. Recent auction bids
            for r in cur.execute(
                """SELECT b.auction_id, b.bidder_name, b.bid_amount, b.bid_time, a.title
                   FROM auction_bids b
                   LEFT JOIN auctions a ON a.id = b.auction_id
                   ORDER BY b.id DESC LIMIT 3"""
            ).fetchall():
                events.append({
                    "kind": "auction",
                    "icon": "🔨",
                    "text": f"{_mask_name(r['bidder_name'])} vừa trả {int(float(r['bid_amount'] or 0)):,}₫ phiên {str(r['title'] or '')[:34]}",
                    "link": "/services/auction/auction.html",
                    "time": str(r["bid_time"] or "")[11:16] or tr["vn_time"][:5],
                })

            # 4. Recent price adjustments & new product launches
            for r in cur.execute(
                """SELECT id, name, price, is_bot_product FROM products
                   WHERE is_bot_product = 1 ORDER BY id DESC LIMIT 2"""
            ).fetchall():
                events.append({
                    "kind": "new_product",
                    "icon": "🆕",
                    "text": f"Sản phẩm mới lên kệ: {str(r['name'])[:42]} ({int(float(r['price'] or 0)):,}₫)",
                    "link": f"/services/product/product-detail.html?id={int(r['id'])}",
                    "time": tr["vn_time"][:5],
                })

            return jsonify({
                "ok": True,
                "bot_running": bool(int(cfg.get("enabled") or 0) == 1),
                "vn_time": tr["vn_time"],
                "vn_date": tr["vn_date"],
                "online_visitors_est": tr["online_visitors_est"],
                "stats": {
                    "total_products": total_products,
                    "total_shops": total_shops,
                    "total_reviews": total_reviews,
                    "total_orders": total_orders,
                    "total_bids": total_bids,
                },
                "events": events[:10],
            }), 200
        finally:
            conn.close()

    # Replace legacy v195 view functions in-place so ALL ecosystem-bot URLs route 100% to V20.9!
    _override_map = {
        "/api/admin-dispute/ecosystem-bot/status": ("GET", v205_ecosystem_bot_status),
        "/api/admin-dispute/ecosystem-bot/config": ("POST", v205_ecosystem_bot_config),
        "/api/admin-dispute/ecosystem-bot/run-tick": ("POST", v205_ecosystem_bot_run_full_sweep),
        "/api/admin-dispute/ecosystem-bot/purge": ("POST", v205_ecosystem_bot_purge),
    }
    _bound_paths = set()
    for _rule in list(app.url_map.iter_rules()):
        if _rule.rule in _override_map:
            app.view_functions[_rule.endpoint] = _override_map[_rule.rule][1]
            _bound_paths.add(_rule.rule)
    for _path, (_meth, _fn) in _override_map.items():
        if _path not in _bound_paths:
            app.add_url_rule(_path, endpoint=_fn.__name__, view_func=_fn, methods=[_meth])
