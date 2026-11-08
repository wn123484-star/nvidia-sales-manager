import os
import time
import json
from datetime import datetime
from flask import Blueprint, request, jsonify, session, g
from werkzeug.security import generate_password_hash
from database.db_manager import get_db, query_db, execute_db
from services.settings import api as _self_ref

bp = Blueprint("settings_service", __name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_JSON_DIR = os.path.join(BASE_DIR, "data_json")
LOGS_DIR = os.path.join(BASE_DIR, "logs")
SERVER_LOG_FILE = os.path.join(LOGS_DIR, "web_server.log")

SERVER_LOG_BUFFER = []
SERVER_LOG_COUNTER = 0


@bp.before_app_request
def capture_server_request_start():
    g._req_start_time = time.perf_counter()
    g._tc_id = request.headers.get("X-Test-Case-Id", "").strip()


@bp.after_app_request
def capture_server_request_log(response):
    global SERVER_LOG_COUNTER
    try:
        if request.path.endswith((".js", ".css", ".html")):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"

        if request.path.startswith("/api/settings/server-logs"):
            return response
        t0 = getattr(g, "_req_start_time", None)
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1) if t0 else 0.0
        tc_id = getattr(g, "_tc_id", "") or request.args.get("_tc_id", "")
        ts_str = datetime.now().strftime("%d/%b/%Y %H:%M:%S")
        full_path = request.full_path.rstrip("?")
        status_code = response.status_code
        remote_ip = request.remote_addr or "127.0.0.1"

        log_line = f'{remote_ip} - - [{ts_str}] "{request.method} {full_path} HTTP/1.1" {status_code} ({elapsed_ms} ms)'
        if tc_id:
            log_line = f"[{tc_id}] " + log_line

        SERVER_LOG_COUNTER += 1
        entry = {
            "log_id": SERVER_LOG_COUNTER,
            "tc_id": tc_id,
            "timestamp": ts_str,
            "method": request.method,
            "path": full_path,
            "status_code": status_code,
            "elapsed_ms": elapsed_ms,
            "log_line": log_line
        }
        SERVER_LOG_BUFFER.append(entry)
        if len(SERVER_LOG_BUFFER) > 2500:
            del SERVER_LOG_BUFFER[:500]

        os.makedirs(LOGS_DIR, exist_ok=True)
        with open(SERVER_LOG_FILE, "a", encoding="utf-8") as lf:
            lf.write(log_line + "\n")
    except Exception:
        pass
    return response


@bp.route("/server-logs", methods=["GET"])
def get_captured_server_logs():
    tc_id = request.args.get("tc_id", "").strip()
    since_id = int(request.args.get("since_id", "0") or 0)
    limit = min(500, int(request.args.get("limit", "200") or 200))

    filtered = [
        item for item in SERVER_LOG_BUFFER
        if item["log_id"] > since_id and (not tc_id or item["tc_id"] == tc_id)
    ]
    return jsonify({
        "logs": filtered[-limit:],
        "last_log_id": SERVER_LOG_COUNTER,
        "log_file": "logs/web_server.log"
    })


@bp.route("/server-logs/clear", methods=["POST"])
def clear_captured_server_logs():
    global SERVER_LOG_COUNTER
    SERVER_LOG_BUFFER.clear()
    SERVER_LOG_COUNTER = 0
    os.makedirs(LOGS_DIR, exist_ok=True)
    with open(SERVER_LOG_FILE, "w", encoding="utf-8") as lf:
        lf.write("")
    return jsonify({"message": "Đã làm mới bộ đệm nhật ký máy chủ", "last_log_id": 0})


@bp.route("/cat-assistant/init", methods=["GET"])
def init_cat_assistant_state():
    try:
        from cat_assistant_engine import (
            CAT_BREEDS_PRESETS, TRAIT_TYPES, EYE_COLOR_TYPES,
            TAIL_STYLE_TYPES, SIT_FAMILY, LOAF_FAMILY, SPLOOT_FAMILY,
            SLEEP_FAMILY, DANCE_FAMILY, RUN_FAMILY, JUMP_FAMILY,
            EAT_FAMILY, DRINK_FAMILY, MONEY_FAMILY, SPECIAL_BEHAVIOR_FAMILY,
            recycle_desktop_cat_files
        )
        copied = recycle_desktop_cat_files()
        ai_row = query_db("SELECT model_name, kill_switch FROM ai_settings WHERE id = 1", one=True) or {}
        return jsonify({
            "recycled_files": copied,
            "breeds": CAT_BREEDS_PRESETS,
            "traits": TRAIT_TYPES,
            "eye_colors": EYE_COLOR_TYPES,
            "tail_styles": TAIL_STYLE_TYPES,
            "state_families": {
                "sit": SIT_FAMILY[:20],
                "loaf": LOAF_FAMILY[:16],
                "sploot": SPLOOT_FAMILY[:16],
                "sleep": SLEEP_FAMILY[:16],
                "dance": DANCE_FAMILY[:12],
                "run": RUN_FAMILY[:12],
                "jump": JUMP_FAMILY[:14],
                "eat": EAT_FAMILY[:12],
                "drink": DRINK_FAMILY[:12],
                "money": MONEY_FAMILY[:8],
                "special": SPECIAL_BEHAVIOR_FAMILY[:12]
            },
            "ai_managed_by": "admin_center",
            "model_name": ai_row.get("model_name") or "llama-3.3-70b-versatile"
        })
    except Exception as e:
        return jsonify({"breeds": {}, "ai_managed_by": "admin_center", "error": str(e)}), 200


@bp.route("/cat-assistant/command", methods=["POST"])
def execute_cat_assistant_command():
    try:
        from cat_assistant_engine import process_cat_assistant_command
        data = request.get_json(silent=True) or {}
        res = process_cat_assistant_command(data)
        return jsonify(res)
    except Exception as e:
        return jsonify({
            "action_type": "ERROR_RECOVERY",
            "cat_state": "sit_polite_paws",
            "cat_expr": "uwu",
            "bubble_text": f"Meow~ Đã bắt ngoại lệ API an toàn: {str(e)[:60]}",
            "groq_used": False
        }), 200


def save_cat_assistant_groq_key():
    return jsonify({
        "message": "Cấu hình khóa Groq API đã được chuyển về quản lý tập trung duy nhất tại Trung tâm Quản trị Admin (/services/admin_dispute/admin-center.html)."
    }), 403


DEFAULT_20_SHOPS = [
    {
        "company_name": "Nivida & ASUS Flagship Mall",
        "full_name": "Đại Diện Nivida & ASUS",
        "email": "mall_tech@nivida.vn",
        "shop_tier": "mall",
        "shop_theme_color": "rgb(118, 185, 0)",
        "shop_slogan": "Phân phối chính hãng GPU, CPU, Mainboard & Gaming Gear - Bảo hành 36 tháng",
        "verified_tick": True
    },
    {
        "company_name": "MSI Dragon Official Mall",
        "full_name": "Đại Diện MSI Việt Nam",
        "email": "msi_mall@nivida.vn",
        "shop_tier": "mall",
        "shop_theme_color": "rgb(220, 38, 38)",
        "shop_slogan": "Chuyên Card đồ họa MSI Gaming X Trio, Bo mạch chủ & Linh kiện PC cao cấp",
        "verified_tick": True
    },
    {
        "company_name": "Gigabyte AORUS Flagship Store",
        "full_name": "Đại Diện Gigabyte AORUS",
        "email": "aorus_mall@nivida.vn",
        "shop_tier": "mall",
        "shop_theme_color": "rgb(249, 115, 22)",
        "shop_slogan": "VGA AORUS Master, Mainboard Z790/B650 & RAM DDR5 tốc độ cao chính hãng",
        "verified_tick": True
    },
    {
        "company_name": "Corsair & Logitech Pro Mall",
        "full_name": "Đại Diện Gear Mall",
        "email": "gearmall@nivida.vn",
        "shop_tier": "mall",
        "shop_theme_color": "rgb(14, 165, 233)",
        "shop_slogan": "Bàn phím cơ, Chuột Wireless 8K, RAM Dominator & Tai nghe Esports chính hãng",
        "verified_tick": True
    },
    {
        "company_name": "Razer & SteelSeries Pro Shop",
        "full_name": "Chủ Shop Esports Gear",
        "email": "razer_pro@nivida.vn",
        "shop_tier": "favorite",
        "shop_theme_color": "rgb(16, 185, 129)",
        "shop_slogan": "Chuột siêu nhẹ Esports, Bàn phím Optical Switch & Tai nghe 7.1 chuyên nghiệp",
        "verified_tick": True
    },
    {
        "company_name": "Keychron & Akko Custom Studio",
        "full_name": "Chủ Shop Phím Cơ Custom",
        "email": "keychron_studio@nivida.vn",
        "shop_tier": "favorite",
        "shop_theme_color": "rgb(99, 102, 241)",
        "shop_slogan": "Bàn phím cơ không dây Gasket Mount, Chuột công thái học & Phụ kiện bàn làm việc",
        "verified_tick": True
    },
    {
        "company_name": "Sony & Marshall Audio Mall",
        "full_name": "Đại Diện Sony Audio",
        "email": "sony_audio@nivida.vn",
        "shop_tier": "mall",
        "shop_theme_color": "rgb(139, 92, 246)",
        "shop_slogan": "Tai nghe chống ồn ANC đỉnh cao, Loa Bluetooth Decor & Thiết bị âm thanh phòng thu",
        "verified_tick": True
    },
    {
        "company_name": "SmartWatch & Audio Center",
        "full_name": "Chủ Shop SmartWatch",
        "email": "smartwatch@nivida.vn",
        "shop_tier": "favorite",
        "shop_theme_color": "rgb(168, 85, 247)",
        "shop_slogan": "Đồng hồ thông minh AMOLED, Vòng đeo tay sức khỏe & Tai nghe thể thao",
        "verified_tick": True
    },
    {
        "company_name": "Garmin & Amazfit Sport Mall",
        "full_name": "Đại Diện Đồng Hồ Thể Thao",
        "email": "garmin_sport@nivida.vn",
        "shop_tier": "mall",
        "shop_theme_color": "rgb(2, 132, 199)",
        "shop_slogan": "Đồng hồ GPS đa băng tần, Chống nước 5ATM chuyên dụng cho chạy bộ & bơi lội",
        "verified_tick": True
    },
    {
        "company_name": "GlowLife Quà Tặng & Đồng Hồ Nữ",
        "full_name": "Chủ Shop GlowLife",
        "email": "glowlife@nivida.vn",
        "shop_tier": "favorite",
        "shop_theme_color": "rgb(236, 72, 153)",
        "shop_slogan": "Set Quà tặng Đồng hồ Rose Gold, Máy rửa mặt & Phụ kiện thời trang cao cấp",
        "verified_tick": True
    },
    {
        "company_name": "HomeSmart Gia Dụng & Sức Khỏe",
        "full_name": "Chủ Shop HomeSmart",
        "email": "homesmart@nivida.vn",
        "shop_tier": "mall",
        "shop_theme_color": "rgb(20, 184, 166)",
        "shop_slogan": "Thiết bị chăm sóc sức khỏe gia đình, Máy massage cổ vai gáy & Lọc không khí",
        "verified_tick": True
    },
    {
        "company_name": "Philips & Xiaomi Smart Living",
        "full_name": "Đại Diện Smart Living",
        "email": "philips_living@nivida.vn",
        "shop_tier": "mall",
        "shop_theme_color": "rgb(59, 130, 246)",
        "shop_slogan": "Đèn bàn học chống cận, Máy lọc không khí Ion âm & Thiết bị nhà thông minh",
        "verified_tick": True
    },
    {
        "company_name": "MedCare Chăm Sóc Sức Khỏe Gia Đình",
        "full_name": "Chủ Shop MedCare",
        "email": "medcare@nivida.vn",
        "shop_tier": "favorite",
        "shop_theme_color": "rgb(5, 150, 105)",
        "shop_slogan": "Máy massage xung điện hồng ngoại, Gối massage & Thiết bị theo dõi sức khỏe ông bà",
        "verified_tick": True
    },
    {
        "company_name": "Lumina Decor & Đèn Bàn Thông Minh",
        "full_name": "Chủ Shop Lumina Decor",
        "email": "lumina_decor@nivida.vn",
        "shop_tier": "normal",
        "shop_theme_color": "rgb(245, 158, 11)",
        "shop_slogan": "Đèn ngủ cảm ứng tích hợp sạc không dây, Loa Bluetooth Decor góc học tập",
        "verified_tick": True
    },
    {
        "company_name": "Urban Balo & Phụ Kiện Laptop",
        "full_name": "Chủ Shop Urban Studio",
        "email": "urbanbag@nivida.vn",
        "shop_tier": "favorite",
        "shop_theme_color": "rgb(234, 88, 12)",
        "shop_slogan": "Balo chống sốc laptop 15.6 - 17.3 inch, Túi đeo chéo chống nước đa năng",
        "verified_tick": True
    },
    {
        "company_name": "Minimalist Bag & Travel Gear",
        "full_name": "Chủ Shop Minimalist",
        "email": "minimal_bag@nivida.vn",
        "shop_tier": "normal",
        "shop_theme_color": "rgb(217, 119, 6)",
        "shop_slogan": "Balo thời trang Pastel, Túi Canvas đi học & Phụ kiện du lịch gọn nhẹ",
        "verified_tick": False
    },
    {
        "company_name": "GreenLife Phụ Kiện Đời Sống",
        "full_name": "Chủ Shop GreenLife",
        "email": "greenlife@nivida.vn",
        "shop_tier": "normal",
        "shop_theme_color": "rgb(132, 204, 22)",
        "shop_slogan": "Bình giữ nhiệt hiển thị nhiệt độ LED, Quạt tích điện & Phụ kiện bàn làm việc",
        "verified_tick": True
    },
    {
        "company_name": "Intel & AMD Processor Center",
        "full_name": "Đại Diện Vi Xử Lý PC",
        "email": "cpu_center@nivida.vn",
        "shop_tier": "mall",
        "shop_theme_color": "rgb(37, 99, 235)",
        "shop_slogan": "Phân phối Vi xử lý Intel Core Ultra, Core i7/i9 & AMD Ryzen 7/9 chính hãng Box",
        "verified_tick": True
    },
    {
        "company_name": "Kingston & G.Skill Memory Pro",
        "full_name": "Chủ Shop Memory Pro",
        "email": "memory_pro@nivida.vn",
        "shop_tier": "favorite",
        "shop_theme_color": "rgb(225, 29, 72)",
        "shop_slogan": "Chuyên RAM Desktop/Laptop DDR5 RGB & Ổ cứng SSD NVMe Gen4/Gen5 tốc độ cao",
        "verified_tick": True
    },
    {
        "company_name": "DeskSetup & Ergonomic Studio",
        "full_name": "Chủ Shop DeskSetup",
        "email": "desk_ergo@nivida.vn",
        "shop_tier": "normal",
        "shop_theme_color": "rgb(71, 85, 105)",
        "shop_slogan": "Giá đỡ màn hình, Đèn treo màn hình bảo vệ mắt & Phụ kiện công thái học văn phòng",
        "verified_tick": False
    }
]

DEFAULT_40_PRODUCTS = [
    {
        "shop_email": "mall_tech@nivida.vn",
        "name": "Card Đồ Họa NVIDIA GeForce RTX 5090 Founders Edition 32GB GDDR7",
        "category": "gpu",
        "brand": "NVIDIA",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 36 tháng chính hãng 1 đổi 1 tại Nivida Mall",
        "target_gender": "all",
        "price": 64990000,
        "old_price": 69990000,
        "discount_badge": "-7%",
        "stock": 15,
        "sold_count": 64,
        "rating": 5.0,
        "is_flash_sale": 1,
        "description": "Card đồ họa flagship kiến trúc Blackwell 32GB GDDR7 phục vụ AI và đồ họa đỉnh cao."
    },
    {
        "shop_email": "msi_mall@nivida.vn",
        "name": "Card Đồ Họa MSI GeForce RTX 5090 Gaming Trio OC 32GB GDDR7",
        "category": "gpu",
        "brand": "NVIDIA",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 36 tháng tại MSI Dragon Official Mall",
        "target_gender": "all",
        "price": 66500000,
        "old_price": 71900000,
        "discount_badge": "-8%",
        "stock": 12,
        "sold_count": 48,
        "rating": 4.9,
        "is_flash_sale": 0,
        "description": "Phiên bản tản nhiệt 3 quạt Tri Frozr 4 cực mát, xung nhịp ép xung sẵn cho RTX 5090."
    },
    {
        "shop_email": "mall_tech@nivida.vn",
        "name": "Card Đồ Họa ASUS ROG Strix GeForce RTX 4070 Super 12GB",
        "category": "gpu",
        "brand": "ASUS",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 36 tháng tại Nivida & ASUS Flagship Mall",
        "target_gender": "all",
        "price": 16890000,
        "old_price": 18990000,
        "discount_badge": "-11%",
        "stock": 35,
        "sold_count": 185,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Hiệu năng chiến mượt mọi tựa game AAA 2K Max Settings và dựng phim."
    },
    {
        "shop_email": "msi_mall@nivida.vn",
        "name": "Card Đồ Họa MSI GeForce RTX 4070 Super Gaming X Slim 12GB",
        "category": "gpu",
        "brand": "NVIDIA",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 36 tháng chính hãng MSI Việt Nam",
        "target_gender": "all",
        "price": 16290000,
        "old_price": 18490000,
        "discount_badge": "-12%",
        "stock": 40,
        "sold_count": 162,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Thiết kế mỏng gọn tối ưu luồng gió, hiệu năng RTX 4070 Super mạnh mẽ cho game và đồ họa."
    },
    {
        "shop_email": "aorus_mall@nivida.vn",
        "name": "Card Đồ Họa Gigabyte AORUS GeForce RTX 4070 Super Master 12GB",
        "category": "gpu",
        "brand": "NVIDIA",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 48 tháng (Đăng ký AORUS Care)",
        "target_gender": "all",
        "price": 17190000,
        "old_price": 19500000,
        "discount_badge": "-12%",
        "stock": 28,
        "sold_count": 134,
        "rating": 5.0,
        "is_flash_sale": 0,
        "description": "Tích hợp màn hình phụ LCD Edge View trên cạnh card, tản nhiệt WindForce Bionic siêu mát."
    },
    {
        "shop_email": "cpu_center@nivida.vn",
        "name": "Vi Xử Lý Intel Core i7-14700K (20 Nhân 28 Luồng, Up to 5.6GHz)",
        "category": "cpu",
        "brand": "ASUS",
        "unit": "Hộp",
        "warranty_policy": "Bảo hành 36 tháng chính hãng 1 đổi 1 tại CPU Center",
        "target_gender": "all",
        "price": 9890000,
        "old_price": 11290000,
        "discount_badge": "-12%",
        "stock": 45,
        "sold_count": 150,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Vi xử lý đa nhiệm mạnh mẽ cho cả Gaming lẫn Render video 4K và lập trình AI."
    },
    {
        "shop_email": "mall_tech@nivida.vn",
        "name": "Vi Xử Lý Intel Core i7-14700K Box Chính Hãng (Kèm Keo Tản Nhiệt)",
        "category": "cpu",
        "brand": "ASUS",
        "unit": "Bộ",
        "warranty_policy": "Bảo hành 36 tháng tại Nivida & ASUS Mall",
        "target_gender": "all",
        "price": 10050000,
        "old_price": 11500000,
        "discount_badge": "-13%",
        "stock": 30,
        "sold_count": 118,
        "rating": 5.0,
        "is_flash_sale": 0,
        "description": "Bản phân phối chính hãng kèm tuýp keo tản nhiệt hiệu suất cao."
    },
    {
        "shop_email": "cpu_center@nivida.vn",
        "name": "Vi Xử Lý AMD Ryzen 7 7800X3D (8 Nhân 16 Luồng, 96MB 3D V-Cache)",
        "category": "cpu",
        "brand": "ASUS",
        "unit": "Hộp",
        "warranty_policy": "Bảo hành 36 tháng chính hãng AMD Việt Nam",
        "target_gender": "all",
        "price": 9650000,
        "old_price": 10990000,
        "discount_badge": "-12%",
        "stock": 38,
        "sold_count": 210,
        "rating": 5.0,
        "is_flash_sale": 1,
        "description": "CPU Gaming hàng đầu với công nghệ bộ nhớ đệm 3D V-Cache tăng vượt trội FPS."
    },
    {
        "shop_email": "aorus_mall@nivida.vn",
        "name": "Vi Xử Lý AMD Ryzen 7 7800X3D Box Chính Hãng Phân Phối AORUS",
        "category": "cpu",
        "brand": "ASUS",
        "unit": "Hộp",
        "warranty_policy": "Bảo hành 36 tháng 1 đổi 1 tại Gigabyte AORUS Mall",
        "target_gender": "all",
        "price": 9790000,
        "old_price": 11200000,
        "discount_badge": "-13%",
        "stock": 25,
        "sold_count": 140,
        "rating": 4.9,
        "is_flash_sale": 0,
        "description": "Tương thích hoàn hảo với các dòng Mainboard B650/X670 chuẩn Socket AM5."
    },
    {
        "shop_email": "mall_tech@nivida.vn",
        "name": "Bo Mạch Chủ ASUS TUF Gaming B650M-Plus WiFi DDR5",
        "category": "mainboard",
        "brand": "ASUS",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 36 tháng chính hãng tại ASUS Mall",
        "target_gender": "all",
        "price": 4690000,
        "old_price": 5490000,
        "discount_badge": "-15%",
        "stock": 50,
        "sold_count": 142,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Bo mạch chủ chuẩn linh kiện quân đội TUF, hỗ trợ RAM DDR5, PCIe 5.0 M.2 và WiFi 6."
    },
    {
        "shop_email": "msi_mall@nivida.vn",
        "name": "Bo Mạch Chủ MSI MAG B650M Mortar WiFi DDR5",
        "category": "mainboard",
        "brand": "NVIDIA",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 36 tháng tại MSI Dragon Official Mall",
        "target_gender": "all",
        "price": 4790000,
        "old_price": 5590000,
        "discount_badge": "-14%",
        "stock": 42,
        "sold_count": 136,
        "rating": 4.9,
        "is_flash_sale": 0,
        "description": "Dàn VRM 12+2+1 Duet Rail Power cực khỏe, tản nhiệt giáp kim loại dày dặn."
    },
    {
        "shop_email": "aorus_mall@nivida.vn",
        "name": "Bo Mạch Chủ Gigabyte B650M AORUS Elite AX WiFi DDR5",
        "category": "mainboard",
        "brand": "ASUS",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 36 tháng chính hãng Gigabyte AORUS",
        "target_gender": "all",
        "price": 4850000,
        "old_price": 5690000,
        "discount_badge": "-15%",
        "stock": 35,
        "sold_count": 124,
        "rating": 5.0,
        "is_flash_sale": 1,
        "description": "Thiết kế EZ-Latch tháo lắp nhanh VGA & SSD không cần ốc vít, hỗ trợ ép xung RAM DDR5."
    },
    {
        "shop_email": "gearmall@nivida.vn",
        "name": "Bộ Nhớ RAM Corsair Vengeance RGB 32GB (2x16GB) DDR5 6000MHz",
        "category": "ram",
        "brand": "CORSAIR",
        "unit": "Bộ",
        "warranty_policy": "Bảo hành 36 tháng 1 đổi 1 tại Corsair Mall",
        "target_gender": "all",
        "price": 2950000,
        "old_price": 3490000,
        "discount_badge": "-15%",
        "stock": 75,
        "sold_count": 230,
        "rating": 5.0,
        "is_flash_sale": 1,
        "description": "Kit 2 thanh 16GB DDR5 bus 6000MHz CL36 đồng bộ LED RGB iCUE rực rỡ."
    },
    {
        "shop_email": "memory_pro@nivida.vn",
        "name": "Bộ Nhớ RAM Kingston Fury Beast RGB 32GB (2x16GB) DDR5 6000MHz",
        "category": "ram",
        "brand": "CORSAIR",
        "unit": "Bộ",
        "warranty_policy": "Bảo hành 36 tháng lỗi 1 đổi 1 tại Memory Pro",
        "target_gender": "all",
        "price": 2790000,
        "old_price": 3290000,
        "discount_badge": "-15%",
        "stock": 85,
        "sold_count": 265,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Hỗ trợ cả Intel XMP 3.0 và AMD EXPO, tản nhiệt nhôm đúc bền bỉ."
    },
    {
        "shop_email": "aorus_mall@nivida.vn",
        "name": "Bộ Nhớ RAM AORUS RGB 32GB (2x16GB) DDR5 6000MHz",
        "category": "ram",
        "brand": "CORSAIR",
        "unit": "Bộ",
        "warranty_policy": "Bảo hành 36 tháng chính hãng AORUS",
        "target_gender": "all",
        "price": 2890000,
        "old_price": 3390000,
        "discount_badge": "-15%",
        "stock": 50,
        "sold_count": 148,
        "rating": 4.9,
        "is_flash_sale": 0,
        "description": "Tối ưu độ trễ thấp trên các bo mạch chủ thế hệ mới."
    },
    {
        "shop_email": "memory_pro@nivida.vn",
        "name": "Bộ Nhớ RAM G.Skill Trident Z5 RGB 32GB (2x16GB) DDR5 6400MHz",
        "category": "ram",
        "brand": "CORSAIR",
        "unit": "Bộ",
        "warranty_policy": "Bảo hành 36 tháng chính hãng tại Memory Pro",
        "target_gender": "all",
        "price": 3150000,
        "old_price": 3690000,
        "discount_badge": "-15%",
        "stock": 40,
        "sold_count": 175,
        "rating": 5.0,
        "is_flash_sale": 1,
        "description": "Dải LED RGB mượt mà cùng tốc độ bus 6400MHz cực cao cho hệ thống PC hi-end."
    },
    {
        "shop_email": "gearmall@nivida.vn",
        "name": "Set Bàn Phím Cơ Không Dây Custom Gasket RGB & Chuột Công Thái Học",
        "category": "keyboard",
        "brand": "LOGITECH",
        "unit": "Set",
        "warranty_policy": "Bảo hành 24 tháng 1 đổi 1 trong 30 ngày tại Gear Mall",
        "target_gender": "all",
        "price": 1290000,
        "old_price": 1690000,
        "discount_badge": "-24%",
        "stock": 80,
        "sold_count": 340,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Combo bàn phím cơ 3 mode kết nối hotswap kèm chuột không dây êm ái."
    },
    {
        "shop_email": "keychron_studio@nivida.vn",
        "name": "Bàn Phím Cơ Không Dây Keychron Custom Gasket Mount Nhôm CNC",
        "category": "keyboard",
        "brand": "LOGITECH",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 12 tháng mạch & hỗ trợ mod phím miễn phí tại Shop",
        "target_gender": "all",
        "price": 1490000,
        "old_price": 1890000,
        "discount_badge": "-21%",
        "stock": 65,
        "sold_count": 290,
        "rating": 5.0,
        "is_flash_sale": 1,
        "description": "Khung nhôm đầm chắc, lót sẵn 3 lớp foam tiêu âm gõ cực êm cho dân lập trình và văn phòng."
    },
    {
        "shop_email": "razer_pro@nivida.vn",
        "name": "Bàn Phím Cơ Gaming Optical Switch Tốc Độ Phản Hồi 0.2ms RGB",
        "category": "keyboard",
        "brand": "CORSAIR",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 24 tháng chính hãng tại Razer Pro Shop",
        "target_gender": "all",
        "price": 1350000,
        "old_price": 1750000,
        "discount_badge": "-23%",
        "stock": 55,
        "sold_count": 215,
        "rating": 4.8,
        "is_flash_sale": 0,
        "description": "Switch quang học siêu nhạy chống double-click tuyệt đối, kèm kê tay da mềm."
    },
    {
        "shop_email": "desk_ergo@nivida.vn",
        "name": "Set Bàn Phím Cơ Silent Không Dây & Kê Tay Gỗ Óc Chó Văn Phòng",
        "category": "keyboard",
        "brand": "LOGITECH",
        "unit": "Set",
        "warranty_policy": "Bảo hành 12 tháng tại DeskSetup Studio",
        "target_gender": "all",
        "price": 1190000,
        "old_price": 1550000,
        "discount_badge": "-23%",
        "stock": 70,
        "sold_count": 198,
        "rating": 4.8,
        "is_flash_sale": 1,
        "description": "Switch Silent hoàn toàn không gây tiếng ồn khi làm việc ban đêm hoặc tại văn phòng."
    },
    {
        "shop_email": "gearmall@nivida.vn",
        "name": "Chuột Gaming Siêu Nhẹ Wireless 8K Polling Rate PixArt 3395",
        "category": "mouse",
        "brand": "CORSAIR",
        "unit": "Cái",
        "warranty_policy": "Bảo hành 24 tháng tại Corsair & Logitech Pro Mall",
        "target_gender": "all",
        "price": 890000,
        "old_price": 1190000,
        "discount_badge": "-25%",
        "stock": 60,
        "sold_count": 310,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Trọng lượng siêu nhẹ 49g, mắt đọc PixArt 3395 chính xác tuyệt đối."
    },
    {
        "shop_email": "razer_pro@nivida.vn",
        "name": "Chuột Không Dây Esports Viper SuperLight 49g Kèm Dock Sạc Từ Tính",
        "category": "mouse",
        "brand": "CORSAIR",
        "unit": "Bộ",
        "warranty_policy": "Bảo hành 24 tháng đổi mới nút bấm tại Razer Pro Shop",
        "target_gender": "all",
        "price": 950000,
        "old_price": 1290000,
        "discount_badge": "-26%",
        "stock": 70,
        "sold_count": 280,
        "rating": 5.0,
        "is_flash_sale": 1,
        "description": "Tặng kèm đế sạc RGB từ tính tiện lợi, thời lượng pin 80 giờ liên tục."
    },
    {
        "shop_email": "keychron_studio@nivida.vn",
        "name": "Chuột Công Thái Học Không Dây Silent Chống Mỏi Cổ Tay Văn Phòng",
        "category": "mouse",
        "brand": "LOGITECH",
        "unit": "Cái",
        "warranty_policy": "Bảo hành 12 tháng 1 đổi 1 tại Keychron Studio",
        "target_gender": "all",
        "price": 590000,
        "old_price": 790000,
        "discount_badge": "-25%",
        "stock": 110,
        "sold_count": 420,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Thiết kế ôm sát lòng bàn tay, nút bấm hoàn toàn không phát tiếng động, kết nối 2 thiết bị."
    },
    {
        "shop_email": "desk_ergo@nivida.vn",
        "name": "Chuột Đứng Công Thái Học Vertical Wireless Giảm Đau Cổ Tay",
        "category": "mouse",
        "brand": "LOGITECH",
        "unit": "Cái",
        "warranty_policy": "Bảo hành 12 tháng tại DeskSetup Studio",
        "target_gender": "all",
        "price": 520000,
        "old_price": 690000,
        "discount_badge": "-25%",
        "stock": 85,
        "sold_count": 240,
        "rating": 4.8,
        "is_flash_sale": 0,
        "description": "Góc nghiêng 57 độ tự nhiên giúp giảm áp lực lên ống cổ tay khi làm việc cả ngày."
    },
    {
        "shop_email": "sony_audio@nivida.vn",
        "name": "Tai Nghe Chụp Tai Không Dây Sony WH-ANC Chống Ồn Chủ Động Pin 50 Giờ",
        "category": "headphones",
        "brand": "SONY",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 12 tháng chính hãng tại Sony Audio Mall",
        "target_gender": "all",
        "price": 1450000,
        "old_price": 1890000,
        "discount_badge": "-23%",
        "stock": 50,
        "sold_count": 295,
        "rating": 5.0,
        "is_flash_sale": 1,
        "description": "Công nghệ khử ồn AI thông minh, âm bass sâu ấm, đệm tai da Protein êm ái cả ngày."
    },
    {
        "shop_email": "smartwatch@nivida.vn",
        "name": "Tai Nghe Bluetooth Chụp Tai Pastel Chống Ồn ANC Kèm Túi Đựng",
        "category": "headphones",
        "brand": "SONY",
        "unit": "Bộ",
        "warranty_policy": "Bảo hành 12 tháng tại SmartWatch & Audio Center",
        "target_gender": "all",
        "price": 1250000,
        "old_price": 1650000,
        "discount_badge": "-24%",
        "stock": 75,
        "sold_count": 360,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Gấp gọn tiện lợi mang đi học và du lịch, hỗ trợ cả kết nối Bluetooth 5.3 và dây 3.5mm."
    },
    {
        "shop_email": "razer_pro@nivida.vn",
        "name": "Tai Nghe Gaming Không Dây Âm Thanh Vòm 7.1 Micro Khử Ồn Rời",
        "category": "headphones",
        "brand": "CORSAIR",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 24 tháng tại Razer & SteelSeries Pro Shop",
        "target_gender": "all",
        "price": 1390000,
        "old_price": 1790000,
        "discount_badge": "-22%",
        "stock": 60,
        "sold_count": 225,
        "rating": 4.8,
        "is_flash_sale": 0,
        "description": "Độ trễ siêu thấp 2.4GHz Wireless giúp định vị tiếng bước chân chuẩn xác."
    },
    {
        "shop_email": "gearmall@nivida.vn",
        "name": "Tai Nghe Chụp Tai Wireless Dual-Mode (Bluetooth 5.3 + USB 2.4GHz)",
        "category": "headphones",
        "brand": "LOGITECH",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 24 tháng 1 đổi 1 tại Gear Mall",
        "target_gender": "all",
        "price": 1320000,
        "old_price": 1720000,
        "discount_badge": "-23%",
        "stock": 65,
        "sold_count": 260,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Trọng lượng siêu nhẹ 190g, chuyển đổi tức thì giữa máy tính và điện thoại."
    },
    {
        "shop_email": "smartwatch@nivida.vn",
        "name": "Set Đồng Hồ Thông Minh AMOLED Theo Dõi Sức Khỏe & Dây Đeo Thay Thế",
        "category": "watch",
        "brand": "SONY",
        "unit": "Set",
        "warranty_policy": "Bảo hành 12 tháng phần cứng & Thay pin miễn phí tại Shop",
        "target_gender": "all",
        "price": 1850000,
        "old_price": 2390000,
        "discount_badge": "-23%",
        "stock": 55,
        "sold_count": 380,
        "rating": 5.0,
        "is_flash_sale": 1,
        "description": "Màn hình AMOLED 60Hz, đo nhịp tim, SpO2, giấc ngủ, chống nước 5ATM."
    },
    {
        "shop_email": "glowlife@nivida.vn",
        "name": "Set Quà Đồng Hồ Thông Minh Rose Gold AMOLED & Vòng Tay Ngọc Trai",
        "category": "watch",
        "brand": "SONY",
        "unit": "Set",
        "warranty_policy": "Bảo hành 18 tháng 1 đổi 1 trong 15 ngày tại GlowLife",
        "target_gender": "all",
        "price": 1790000,
        "old_price": 2350000,
        "discount_badge": "-24%",
        "stock": 70,
        "sold_count": 490,
        "rating": 5.0,
        "is_flash_sale": 1,
        "description": "Thiết kế viền vàng hồng sang trọng, nghe gọi Bluetooth trực tiếp trên đồng hồ, kèm hộp quà."
    },
    {
        "shop_email": "garmin_sport@nivida.vn",
        "name": "Đồng Hồ Thể Thao Thông Minh Titanium GPS Đa Băng Tần Chống Nước 5ATM",
        "category": "watch",
        "brand": "ASUS",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 24 tháng chính hãng tại Garmin Sport Mall",
        "target_gender": "all",
        "price": 2250000,
        "old_price": 2790000,
        "discount_badge": "-19%",
        "stock": 45,
        "sold_count": 310,
        "rating": 4.9,
        "is_flash_sale": 0,
        "description": "Khung viền hợp kim Titanium siêu bền, định vị GPS độc lập và pin lên tới 14 ngày."
    },
    {
        "shop_email": "homesmart@nivida.vn",
        "name": "Máy Massage Cổ Vai Gáy Xung Điện Hồng Ngoại Chăm Sóc Sức Khỏe",
        "category": "watch",
        "brand": "PHILIPS",
        "unit": "Hộp",
        "warranty_policy": "Bảo hành 18 tháng & Đổi mới 15 ngày tại HomeSmart Mall",
        "target_gender": "all",
        "price": 680000,
        "old_price": 950000,
        "discount_badge": "-28%",
        "stock": 90,
        "sold_count": 520,
        "rating": 5.0,
        "is_flash_sale": 1,
        "description": "Giảm đau mỏi cổ vai gáy bằng chườm ấm hồng ngoại cho người lớn tuổi, cha mẹ và dân văn phòng."
    },
    {
        "shop_email": "medcare@nivida.vn",
        "name": "Máy Massage Cổ Vai Gáy 6 Đầu Rung Vật Lý & Nhiệt Hồng Ngoại Đa Năng",
        "category": "watch",
        "brand": "PHILIPS",
        "unit": "Hộp",
        "warranty_policy": "Bảo hành 24 tháng chính hãng tại MedCare",
        "target_gender": "all",
        "price": 640000,
        "old_price": 890000,
        "discount_badge": "-28%",
        "stock": 105,
        "sold_count": 465,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Mô phỏng thao tác xoa bóp bấm huyệt tự nhiên, có giọng nói tiếng Việt dễ dùng cho ông bà."
    },
    {
        "shop_email": "greenlife@nivida.vn",
        "name": "Combo Bình Giữ Nhiệt Báo Nhiệt Độ Cảm Ứng LED & Quạt Bàn Tích Điện",
        "category": "watch",
        "brand": "PHILIPS",
        "unit": "Combo",
        "warranty_policy": "Đổi trả miễn phí trong 7 ngày tại Shop GreenLife",
        "target_gender": "all",
        "price": 350000,
        "old_price": 490000,
        "discount_badge": "-28%",
        "stock": 140,
        "sold_count": 590,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Inox 316 giữ nhiệt 24h hiển thị nhiệt độ trên nắp kèm quạt bàn êm ái."
    },
    {
        "shop_email": "homesmart@nivida.vn",
        "name": "Bộ Đèn Bàn Cảm Ứng Tích Hợp Sạc Nhanh Không Dây & Loa Bluetooth",
        "category": "speaker",
        "brand": "SONY",
        "unit": "Bộ",
        "warranty_policy": "Bảo hành 12 tháng tại Shop HomeSmart Gia Dụng",
        "target_gender": "all",
        "price": 760000,
        "old_price": 990000,
        "discount_badge": "-23%",
        "stock": 75,
        "sold_count": 385,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Thiết bị bàn làm việc và phòng ngủ thông minh tích hợp sạc không dây 15W và loa Acoustic."
    },
    {
        "shop_email": "lumina_decor@nivida.vn",
        "name": "Bộ Đèn Ngủ Decor Vân Gỗ Sạc Không Dây Qi 15W & Loa Bluetooth 5.3",
        "category": "speaker",
        "brand": "SONY",
        "unit": "Bộ",
        "warranty_policy": "Bảo hành 12 tháng lỗi 1 đổi 1 tại Lumina Decor",
        "target_gender": "all",
        "price": 720000,
        "old_price": 950000,
        "discount_badge": "-24%",
        "stock": 85,
        "sold_count": 340,
        "rating": 4.8,
        "is_flash_sale": 1,
        "description": "Ánh sáng vàng ấm 3 cấp độ chạm cảm ứng, trang trí phòng ngủ và góc học tập."
    },
    {
        "shop_email": "philips_living@nivida.vn",
        "name": "Máy Lọc Không Khí Để Bàn Khử Khuẩn Ion Âm Lọc Bụi Mịn PM2.5",
        "category": "speaker",
        "brand": "PHILIPS",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành 24 tháng chính hãng tại Philips Smart Living",
        "target_gender": "all",
        "price": 890000,
        "old_price": 1250000,
        "discount_badge": "-29%",
        "stock": 65,
        "sold_count": 290,
        "rating": 5.0,
        "is_flash_sale": 1,
        "description": "Lọc sạch 99.9% bụi mịn PM2.5 và mùi hôi với màng lọc HEPA 3 lớp cho phòng ngủ gia đình."
    },
    {
        "shop_email": "urbanbag@nivida.vn",
        "name": "Balo Laptop Chống Sốc Chống Nước 15.6 - 17.3 Inch Tích Hợp Cổng USB",
        "category": "bag",
        "brand": "LOGITECH",
        "unit": "Chiếc",
        "warranty_policy": "Bảo hành đường chỉ & khóa kéo 12 tháng tại Urban Studio",
        "target_gender": "all",
        "price": 490000,
        "old_price": 690000,
        "discount_badge": "-29%",
        "stock": 120,
        "sold_count": 540,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Thiết kế công thái học chống gù lưng, vải Oxford chống thấm nước cho sinh viên và văn phòng."
    },
    {
        "shop_email": "minimal_bag@nivida.vn",
        "name": "Balo Thời Trang Minimalist Kem Pastel Chống Nước Đựng Laptop 15.6 Inch",
        "category": "bag",
        "brand": "LOGITECH",
        "unit": "Chiếc",
        "warranty_policy": "Đổi mới trong 15 ngày & Bảo hành khóa kéo 6 tháng",
        "target_gender": "all",
        "price": 520000,
        "old_price": 750000,
        "discount_badge": "-31%",
        "stock": 110,
        "sold_count": 485,
        "rating": 4.9,
        "is_flash_sale": 1,
        "description": "Phối màu Pastel trẻ trung, ngăn chống sốc dày dặn kèm ngăn đựng bình giữ nhiệt hai bên."
    },
    {
        "shop_email": "urbanbag@nivida.vn",
        "name": "Set Túi Đeo Chéo Canvas Chống Thấm & Túi Đựng Phụ Kiện Cáp Sạc",
        "category": "bag",
        "brand": "SONY",
        "unit": "Set",
        "warranty_policy": "Bảo hành 12 tháng tại Urban Balo Studio",
        "target_gender": "all",
        "price": 380000,
        "old_price": 520000,
        "discount_badge": "-27%",
        "stock": 95,
        "sold_count": 325,
        "rating": 4.8,
        "is_flash_sale": 0,
        "description": "Gọn nhẹ tiện lợi khi đi học, đi làm và du lịch."
    }
]


def save_json_file_to_disk(filename, payload_obj):
    os.makedirs(DATA_JSON_DIR, exist_ok=True)
    fpath = os.path.join(DATA_JSON_DIR, filename)
    with open(fpath, "w", encoding="utf-8") as f:
        json.dump(payload_obj, f, ensure_ascii=False, indent=2)


def ensure_default_json_files_on_disk():
    os.makedirs(DATA_JSON_DIR, exist_ok=True)
    shops_path = os.path.join(DATA_JSON_DIR, "1_danh_sach_gian_hang.json")
    if not os.path.isfile(shops_path):
        save_json_file_to_disk("1_danh_sach_gian_hang.json", {"shops": DEFAULT_20_SHOPS})

    prods_path = os.path.join(DATA_JSON_DIR, "2_danh_sach_san_pham.json")
    if not os.path.isfile(prods_path):
        save_json_file_to_disk("2_danh_sach_san_pham.json", {"products": DEFAULT_40_PRODUCTS})

    events_path = os.path.join(DATA_JSON_DIR, "3_danh_sach_su_kien.json")
    if not os.path.isfile(events_path):
        all_events = query_db("SELECT * FROM platform_events ORDER BY id ASC")
        save_json_file_to_disk("3_danh_sach_su_kien.json", {"events": all_events})


def ensure_settings_columns():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(products)")
    cols = {r["name"] for r in cur.fetchall()}
    if "unit" not in cols:
        cur.execute("ALTER TABLE products ADD COLUMN unit TEXT DEFAULT 'Chiếc'")
    if "target_gender" not in cols:
        cur.execute("ALTER TABLE products ADD COLUMN target_gender TEXT DEFAULT 'all'")
    if "sponsor_tag" not in cols:
        cur.execute("ALTER TABLE products ADD COLUMN sponsor_tag TEXT DEFAULT ''")
    if "warranty_policy" not in cols:
        cur.execute("ALTER TABLE products ADD COLUMN warranty_policy TEXT DEFAULT 'Bảo hành 12 tháng tại Shop'")

    cur.execute("PRAGMA table_info(users)")
    u_cols = {r["name"] for r in cur.fetchall()}
    if "shop_tier" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN shop_tier TEXT DEFAULT 'normal'")
    if "shop_theme_color" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN shop_theme_color TEXT DEFAULT 'rgb(118, 185, 0)'")
    if "shop_slogan" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN shop_slogan TEXT DEFAULT ''")
    if "verified_tick" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN verified_tick INTEGER DEFAULT 0")
    if "is_verified" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN is_verified INTEGER DEFAULT 0")
    if "identity_code" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN identity_code TEXT DEFAULT ''")

    cur.execute(
        """CREATE TABLE IF NOT EXISTS platform_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_code TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            date_label TEXT DEFAULT '',
            start_date TEXT DEFAULT '',
            end_date TEXT DEFAULT '',
            budget_xu INTEGER DEFAULT 10000000000,
            distributed_xu INTEGER DEFAULT 0,
            vouchers_issued INTEGER DEFAULT 0,
            bonus_multiplier REAL DEFAULT 1.0,
            voucher_code TEXT DEFAULT '',
            voucher_discount REAL DEFAULT 30000,
            min_order_value REAL DEFAULT 100000,
            theme_color TEXT DEFAULT 'rgb(118, 185, 0)',
            banner_slogan TEXT DEFAULT '',
            is_active INTEGER DEFAULT 0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    conn.commit()
    conn.close()
    ensure_default_json_files_on_disk()


def verify_admin_user(req_user_id=None):
    uid = req_user_id or session.get("user_id")
    if uid:
        u = query_db("SELECT id, role FROM users WHERE id = ?", (uid,), one=True)
        if u and u["role"] == "admin":
            return u
    admin_fallback = query_db("SELECT id, role FROM users WHERE role = 'admin' ORDER BY id ASC LIMIT 1", one=True)
    return admin_fallback


@bp.route("/json-file/<string:file_key>", methods=["GET"])
def read_json_file_from_disk(file_key):
    ensure_settings_columns()
    force_reset = request.args.get("reset", "0") == "1"

    mapping = {
        "shops": ("1_danh_sach_gian_hang.json", {"shops": DEFAULT_20_SHOPS}),
        "products": ("2_danh_sach_san_pham.json", {"products": DEFAULT_40_PRODUCTS}),
        "events": ("3_danh_sach_su_kien.json", {"events": query_db("SELECT * FROM platform_events ORDER BY id ASC")}),
        "sops": ("4_danh_sach_quy_trinh_sop.json", {"workflows": query_db("SELECT * FROM dispute_workflows ORDER BY id ASC")})
    }
    entry = mapping.get(file_key)
    if not entry:
        return jsonify({"error": "Không tìm thấy loại tệp JSON"}), 404

    fname, default_payload = entry
    fpath = os.path.join(DATA_JSON_DIR, fname)

    if force_reset or not os.path.isfile(fpath):
        save_json_file_to_disk(fname, default_payload)

    try:
        with open(fpath, "r", encoding="utf-8") as f:
            content = json.load(f)
    except Exception:
        content = default_payload
        save_json_file_to_disk(fname, default_payload)

    return jsonify({"filename": f"data_json/{fname}", "data": content})


@bp.route("/events", methods=["GET"])
def list_platform_events():
    ensure_settings_columns()
    events = query_db("SELECT * FROM platform_events ORDER BY id ASC")
    active_events = [e for e in events if int(e.get("is_active") or 0) == 1]
    return jsonify({
        "events": events,
        "active_events": active_events
    })


@bp.route("/admin/events/toggle", methods=["POST"])
def admin_toggle_event():
    ensure_settings_columns()
    data = request.get_json() or {}
    event_code = str(data.get("event_code", "")).strip()
    is_active = 1 if data.get("is_active") else 0

    row = query_db("SELECT * FROM platform_events WHERE event_code = ?", (event_code,), one=True)
    if not row:
        return jsonify({"error": "Không tìm thấy mã sự kiện"}), 404

    execute_db(
        "UPDATE platform_events SET is_active = ?, updated_at = CURRENT_TIMESTAMP WHERE event_code = ?",
        (is_active, event_code)
    )
    all_events = query_db("SELECT * FROM platform_events ORDER BY id ASC")
    save_json_file_to_disk("3_danh_sach_su_kien.json", {"events": all_events})
    state_txt = "ĐÃ BẬT" if is_active else "ĐÃ TẮT"
    return jsonify({
        "message": f"Sự kiện [{row['title']}] ({row['date_label']}): {state_txt} thành công!",
        "events": all_events
    })


@bp.route("/admin/events/save", methods=["POST"])
def admin_save_single_event():
    ensure_settings_columns()
    data = request.get_json() or {}
    event_code = str(data.get("event_code", "")).strip().upper()
    title = str(data.get("title", "")).strip()
    if not event_code or not title:
        return jsonify({"error": "Vui lòng nhập Mã sự kiện và Tên sự kiện"}), 400

    date_label = str(data.get("date_label", "Sự kiện")).strip()
    start_date = str(data.get("start_date", "")).strip()
    end_date = str(data.get("end_date", "")).strip()
    budget_xu = int(float(data.get("budget_xu", 10000000000)))
    bonus_multiplier = float(data.get("bonus_multiplier", 1.5))
    voucher_code = str(data.get("voucher_code", "")).strip().upper()
    voucher_discount = float(data.get("voucher_discount", 40000))
    min_order_value = float(data.get("min_order_value", 100000))
    theme_color = str(data.get("theme_color", "rgb(118, 185, 0)")).strip()
    banner_slogan = str(data.get("banner_slogan", "")).strip()
    is_active = 1 if data.get("is_active") else 0

    existing = query_db("SELECT id FROM platform_events WHERE event_code = ?", (event_code,), one=True)
    if existing:
        execute_db(
            """UPDATE platform_events
               SET title = ?, date_label = ?, start_date = ?, end_date = ?, budget_xu = ?,
                   bonus_multiplier = ?, voucher_code = ?, voucher_discount = ?, min_order_value = ?,
                   theme_color = ?, banner_slogan = ?, is_active = ?, updated_at = CURRENT_TIMESTAMP
               WHERE event_code = ?""",
            (
                title, date_label, start_date, end_date, budget_xu,
                bonus_multiplier, voucher_code, voucher_discount, min_order_value,
                theme_color, banner_slogan, is_active, event_code
            )
        )
    else:
        execute_db(
            """INSERT INTO platform_events
               (event_code, title, date_label, start_date, end_date, budget_xu, distributed_xu, vouchers_issued,
                bonus_multiplier, voucher_code, voucher_discount, min_order_value, theme_color, banner_slogan, is_active)
               VALUES (?, ?, ?, ?, ?, ?, 0, 0, ?, ?, ?, ?, ?, ?, ?)""",
            (
                event_code, title, date_label, start_date, end_date, budget_xu,
                bonus_multiplier, voucher_code, voucher_discount, min_order_value,
                theme_color, banner_slogan, is_active
            )
        )

    if voucher_code:
        v_exist = query_db("SELECT id FROM vouchers WHERE code = ?", (voucher_code,), one=True)
        v_title = f"Voucher {date_label} - {title[:40]}"
        if v_exist:
            execute_db(
                "UPDATE vouchers SET title = ?, discount_value = ?, min_order_value = ? WHERE code = ?",
                (v_title, voucher_discount, min_order_value, voucher_code)
            )
        else:
            execute_db(
                """INSERT INTO vouchers (code, title, discount_value, min_order_value, total_limit, used_count, expires_at)
                   VALUES (?, ?, ?, ?, 9999, 0, ?)""",
                (voucher_code, v_title, voucher_discount, min_order_value, end_date or "31/12/2026")
            )

    all_events = query_db("SELECT * FROM platform_events ORDER BY id ASC")
    save_json_file_to_disk("3_danh_sach_su_kien.json", {"events": all_events})
    return jsonify({
        "message": f"Đã lưu cấu hình Sự kiện [{title}] và đồng bộ vào tệp data_json/3_danh_sach_su_kien.json!",
        "events": all_events
    })


@bp.route("/admin/seed-events-json", methods=["POST"])
def admin_seed_events_json():
    ensure_settings_columns()
    data = request.get_json() or {}
    events = data.get("events", [])
    if not isinstance(events, list) or not events:
        return jsonify({"error": "Dữ liệu JSON phải chứa mảng danh sách 'events'"}), 400

    count = 0
    for ev in events:
        if not isinstance(ev, dict) or not ev.get("event_code"):
            continue
        code = str(ev.get("event_code")).strip().upper()
        title = str(ev.get("title", code)).strip()
        date_label = str(ev.get("date_label", "Sự kiện")).strip()
        start_date = str(ev.get("start_date", "")).strip()
        end_date = str(ev.get("end_date", "")).strip()
        budget_xu = int(float(ev.get("budget_xu", 10000000000)))
        bonus_multiplier = float(ev.get("bonus_multiplier", 1.5))
        voucher_code = str(ev.get("voucher_code", "")).strip().upper()
        voucher_discount = float(ev.get("voucher_discount", 40000))
        min_order_value = float(ev.get("min_order_value", 100000))
        theme_color = str(ev.get("theme_color", "rgb(118, 185, 0)")).strip()
        banner_slogan = str(ev.get("banner_slogan", "")).strip()
        is_active = 1 if ev.get("is_active") else 0

        existing = query_db("SELECT id FROM platform_events WHERE event_code = ?", (code,), one=True)
        if existing:
            execute_db(
                """UPDATE platform_events
                   SET title = ?, date_label = ?, start_date = ?, end_date = ?, budget_xu = ?,
                       bonus_multiplier = ?, voucher_code = ?, voucher_discount = ?, min_order_value = ?,
                       theme_color = ?, banner_slogan = ?, is_active = ?, updated_at = CURRENT_TIMESTAMP
                   WHERE event_code = ?""",
                (
                    title, date_label, start_date, end_date, budget_xu,
                    bonus_multiplier, voucher_code, voucher_discount, min_order_value,
                    theme_color, banner_slogan, is_active, code
                )
            )
        else:
            execute_db(
                """INSERT INTO platform_events
                   (event_code, title, date_label, start_date, end_date, budget_xu, distributed_xu, vouchers_issued,
                    bonus_multiplier, voucher_code, voucher_discount, min_order_value, theme_color, banner_slogan, is_active)
                   VALUES (?, ?, ?, ?, ?, ?, 0, 0, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    code, title, date_label, start_date, end_date, budget_xu,
                    bonus_multiplier, voucher_code, voucher_discount, min_order_value,
                    theme_color, banner_slogan, is_active
                )
            )

        if voucher_code:
            v_exist = query_db("SELECT id FROM vouchers WHERE code = ?", (voucher_code,), one=True)
            v_title = f"Voucher {date_label} - {title[:40]}"
            if not v_exist:
                execute_db(
                    """INSERT INTO vouchers (code, title, discount_value, min_order_value, total_limit, used_count, expires_at)
                       VALUES (?, ?, ?, ?, 9999, 0, ?)""",
                    (voucher_code, v_title, voucher_discount, min_order_value, end_date or "31/12/2026")
                )
        count += 1

    all_events = query_db("SELECT * FROM platform_events ORDER BY id ASC")
    save_json_file_to_disk("3_danh_sach_su_kien.json", {"events": all_events})
    return jsonify({
        "message": f"Đã nạp thành công {count} Sự kiện từ JSON và lưu vào data_json/3_danh_sach_su_kien.json!",
        "events": all_events
    })


@bp.route("/cart-version", methods=["GET"])
def get_cart_reset_version():
    row = query_db("SELECT cart_reset_version FROM ai_settings WHERE id = 1", one=True)
    return jsonify({"cart_reset_version": row["cart_reset_version"] if row else 1})


@bp.route("/admin/clear-all-carts", methods=["POST"])
def admin_clear_all_carts():
    data = request.get_json() or {}
    admin_u = verify_admin_user(data.get("user_id"))
    if not admin_u:
        return jsonify({"error": "Chỉ Admin mới có quyền xóa giỏ hàng toàn hệ thống"}), 403

    execute_db("UPDATE ai_settings SET cart_reset_version = COALESCE(cart_reset_version, 1) + 1 WHERE id = 1")
    row = query_db("SELECT cart_reset_version FROM ai_settings WHERE id = 1", one=True)
    return jsonify({
        "message": "Đã phát lệnh làm sạch giỏ hàng toàn hệ thống!",
        "cart_reset_version": row["cart_reset_version"]
    })


@bp.route("/profile/<int:user_id>", methods=["GET", "PUT"])
def handle_profile(user_id):
    ensure_settings_columns()
    if request.method == "GET":
        user = query_db(
            """SELECT id, username, full_name, email, role, company_name, phone, address, wallet_balance, gender,
                      COALESCE(shop_tier, 'normal') as shop_tier,
                      COALESCE(shop_theme_color, 'rgb(118, 185, 0)') as shop_theme_color,
                      COALESCE(shop_slogan, '') as shop_slogan,
                      COALESCE(verified_tick, 0) as verified_tick,
                      COALESCE(is_verified, 0) as is_verified,
                      COALESCE(identity_code, '') as identity_code
               FROM users WHERE id = ?""",
            (user_id,),
            one=True
        )
        if not user:
            return jsonify({"error": "Không tìm thấy người dùng"}), 404
        orders = query_db("SELECT * FROM orders WHERE buyer_id = ? ORDER BY id DESC", (user_id,))
        return jsonify({"user": user, "orders": orders})

    data = request.get_json() or {}
    execute_db(
        "UPDATE users SET full_name = ?, phone = ?, address = ?, company_name = ? WHERE id = ?",
        (data.get("full_name"), data.get("phone"), data.get("address"), data.get("company_name", ""), user_id)
    )
    user = query_db(
        """SELECT id, username, full_name, email, role, company_name, phone, address, wallet_balance, gender,
                  COALESCE(shop_tier, 'normal') as shop_tier,
                  COALESCE(shop_theme_color, 'rgb(118, 185, 0)') as shop_theme_color,
                  COALESCE(shop_slogan, '') as shop_slogan,
                  COALESCE(verified_tick, 0) as verified_tick,
                  COALESCE(is_verified, 0) as is_verified,
                  COALESCE(identity_code, '') as identity_code
           FROM users WHERE id = ?""",
        (user_id,),
        one=True
    )
    return jsonify({"message": "Đã cập nhật hồ sơ", "user": user})


@bp.route("/wallet/topup", methods=["POST"])
def topup_wallet():
    data = request.get_json() or {}
    user_id = data.get("user_id")
    amount = float(data.get("amount", 0))
    if amount <= 0:
        return jsonify({"error": "Số Xu nạp phải lớn hơn 0"}), 400
    execute_db("UPDATE users SET wallet_balance = wallet_balance + ? WHERE id = ?", (amount, user_id))
    user = query_db(
        "SELECT id, username, full_name, email, role, company_name, phone, address, wallet_balance FROM users WHERE id = ?",
        (user_id,),
        one=True
    )
    return jsonify({"message": f"Đã nạp thêm +{int(amount):,} Xu thành công!", "user": user})


@bp.route("/upgrade-seller", methods=["POST"])
def upgrade_seller():
    ensure_settings_columns()
    data = request.get_json() or {}
    user_id = data.get("user_id")
    company_name = data.get("company_name", "Nivida Partner Store").strip()
    shop_tier = data.get("shop_tier", "favorite").strip()
    execute_db(
        "UPDATE users SET role = 'seller', company_name = ?, shop_tier = ?, verified_tick = 1, address = 'MANUAL_JSON' WHERE id = ?",
        (company_name, shop_tier, user_id)
    )
    user = query_db(
        "SELECT id, username, full_name, email, role, company_name, phone, address, wallet_balance, shop_tier, verified_tick FROM users WHERE id = ?",
        (user_id,),
        one=True
    )
    return jsonify({"message": "Đã nâng cấp tài khoản Seller thành công", "user": user})


@bp.route("/admin/seed-shops-json", methods=["POST"])
def admin_seed_shops_json():
    ensure_settings_columns()
    data = request.get_json(silent=True) or {}
    admin_user = verify_admin_user(data.get("user_id"))
    if not admin_user:
        return jsonify({"error": "Chỉ tài khoản Admin mới có quyền nạp JSON Danh sách Shop!"}), 403

    shops = data.get("shops")
    if not isinstance(shops, list) or len(shops) == 0:
        shops = DEFAULT_20_SHOPS

    inserted_or_updated = 0
    for s in shops:
        if not isinstance(s, dict) or not s.get("company_name"):
            continue
        email = str(s.get("email") or f"shop_{inserted_or_updated + 10}@nivida.vn").strip().lower()
        username = email.split("@")[0]
        full_name = str(s.get("full_name") or s.get("company_name")).strip()
        company_name = str(s.get("company_name")).strip()
        shop_tier = str(s.get("shop_tier", "normal")).strip().lower()
        if shop_tier not in ("mall", "favorite", "normal"):
            shop_tier = "normal"
        theme_color = str(s.get("shop_theme_color", "rgb(118, 185, 0)")).strip()
        slogan = str(s.get("shop_slogan", "Gian hàng đối tác uy tín trên sàn Nivida")).strip()
        verified_tick = 1 if s.get("verified_tick", True) else 0
        is_mall = 1 if shop_tier == "mall" else 0

        existing = query_db("SELECT id FROM users WHERE LOWER(email) = ? OR LOWER(company_name) = ?", (email, company_name.lower()), one=True)
        if existing:
            execute_db(
                """UPDATE users
                   SET company_name = ?, full_name = ?, role = 'seller', address = 'MANUAL_JSON',
                       shop_tier = ?, shop_theme_color = ?, shop_slogan = ?, verified_tick = ?, is_mall = ?
                   WHERE id = ?""",
                (company_name, full_name, shop_tier, theme_color, slogan, verified_tick, is_mall, existing["id"])
            )
        else:
            execute_db(
                """INSERT INTO users
                   (username, full_name, email, password_hash, role, company_name, address, wallet_balance, is_mall, shop_tier, shop_theme_color, shop_slogan, verified_tick)
                   VALUES (?, ?, ?, ?, 'seller', ?, 'MANUAL_JSON', 500000, ?, ?, ?, ?, ?)""",
                (username, full_name, email, generate_password_hash("seller123"), company_name, is_mall, shop_tier, theme_color, slogan, verified_tick)
            )
        inserted_or_updated += 1

    save_json_file_to_disk("1_danh_sach_gian_hang.json", {"shops": shops})
    return jsonify({"message": f"Đã nạp thành công {inserted_or_updated} Gian hàng (Shop Mall, Shop Yêu Thích, Shop Thường) vào SQLite!"})


@bp.route("/admin/seed-json", methods=["POST"])
def admin_seed_json():
    ensure_settings_columns()
    data = request.get_json(silent=True) or {}
    admin_user = verify_admin_user(data.get("user_id"))
    if not admin_user:
        return jsonify({"error": "Chỉ tài khoản Admin mới có quyền nạp dữ liệu JSON!"}), 403

    clear_existing = data.get("clear_existing", False)
    items = data.get("products")
    if not isinstance(items, list) or len(items) == 0:
        items = DEFAULT_40_PRODUCTS

    existing_sellers_cnt = query_db("SELECT COUNT(*) as c FROM users WHERE role = 'seller'", one=True)
    if not existing_sellers_cnt or int(existing_sellers_cnt["c"] or 0) < 5:
        for s in DEFAULT_20_SHOPS:
            email = s["email"].lower()
            ex = query_db("SELECT id FROM users WHERE LOWER(email) = ?", (email,), one=True)
            if not ex:
                execute_db(
                    """INSERT INTO users
                       (username, full_name, email, password_hash, role, company_name, address, wallet_balance, is_mall, shop_tier, shop_theme_color, shop_slogan, verified_tick)
                       VALUES (?, ?, ?, ?, 'seller', ?, 'MANUAL_JSON', 500000, ?, ?, ?, ?, ?)""",
                    (
                        email.split("@")[0],
                        s["full_name"],
                        email,
                        generate_password_hash("seller123"),
                        s["company_name"],
                        1 if s["shop_tier"] == "mall" else 0,
                        s["shop_tier"],
                        s["shop_theme_color"],
                        s["shop_slogan"],
                        1 if s["verified_tick"] else 0
                    )
                )

    if clear_existing:
        execute_db("DELETE FROM products")

    all_sellers = query_db("SELECT id, email, company_name FROM users WHERE role IN ('seller', 'admin')")
    seller_by_email = {str(r["email"]).lower(): r["id"] for r in all_sellers if r.get("email")}
    seller_by_name = {str(r["company_name"]).lower(): r["id"] for r in all_sellers if r.get("company_name")}

    inserted = 0
    for item in items:
        if not isinstance(item, dict) or not item.get("name"):
            continue
        target_seller_id = admin_user["id"]
        shop_email = str(item.get("shop_email", "")).strip().lower()
        shop_name = str(item.get("shop_name", "")).strip().lower()
        if shop_email and shop_email in seller_by_email:
            target_seller_id = seller_by_email[shop_email]
        elif shop_name and shop_name in seller_by_name:
            target_seller_id = seller_by_name[shop_name]
        elif item.get("seller_id"):
            target_seller_id = int(item.get("seller_id"))

        execute_db(
            """INSERT INTO products
               (seller_id, name, category, brand, price, old_price, discount_badge, stock, sold_count, rating, image_url, description, is_flash_sale, unit, target_gender, sponsor_tag, warranty_policy)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                target_seller_id,
                str(item.get("name")).strip(),
                str(item.get("category", "gpu")).strip(),
                str(item.get("brand", "NVIDIA")).strip(),
                float(item.get("price", 0)),
                float(item.get("old_price", 0)),
                str(item.get("discount_badge", "-20%")).strip(),
                int(item.get("stock", 100)),
                int(item.get("sold_count", 0)),
                float(item.get("rating", 4.9)),
                str(item.get("image_url", "")).strip(),
                str(item.get("description", "Sản phẩm chính hãng phân phối trên sàn Nivida.")).strip(),
                1 if item.get("is_flash_sale") else 0,
                str(item.get("unit", "Chiếc")).strip(),
                str(item.get("target_gender", "all")).strip(),
                str(item.get("sponsor_tag", "")).strip(),
                str(item.get("warranty_policy", "Bảo hành 12 tháng tại Shop")).strip()
            )
        )
        inserted += 1

    save_json_file_to_disk("2_danh_sach_san_pham.json", {"products": items})
    return jsonify({"message": f"Đã nạp thành công {inserted} mặt hàng đa dạng (Gắn vào 20 Gian hàng kèm chính sách bảo hành riêng) vào SQLite!"})
