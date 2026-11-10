import random
import math
from datetime import datetime, date, timedelta, timezone
from flask import Blueprint, jsonify, request, session
from database.db_manager import get_db

bp = Blueprint('minigame', __name__)

WHEEL_ITEMS = [
    {"id": 1, "label": "50.000 Xu", "type": "coin", "value": 50000, "chance": 5, "category_tag": "gpu"},
    {"id": 2, "label": "Voucher 50K", "type": "voucher", "code": "GEAR50K", "title": "Voucher Thiết Bị & Gaming Giảm 50.000 Xu", "discount_value": 50000, "min_order_value": 150000, "value": 50000, "chance": 10, "category_tag": "keyboard"},
    {"id": 3, "label": "20.000 Xu", "type": "coin", "value": 20000, "chance": 12, "category_tag": "all"},
    {"id": 4, "label": "Voucher 35K", "type": "voucher", "code": "LADY2010", "title": "Voucher Đồng Hồ & Đời Sống Giảm 35.000 Xu", "discount_value": 35000, "min_order_value": 100000, "value": 35000, "chance": 15, "category_tag": "watch"},
    {"id": 5, "label": "10.000 Xu", "type": "coin", "value": 10000, "chance": 18, "category_tag": "all"},
    {"id": 6, "label": "Voucher 15K", "type": "voucher", "code": "VOUCHER15K", "title": "Voucher Khởi Nghiệp Giảm 15.000 Xu Đơn Từ 50K", "discount_value": 15000, "min_order_value": 50000, "value": 15000, "chance": 15, "category_tag": "bag"},
    {"id": 7, "label": "5.000 Xu", "type": "coin", "value": 5000, "chance": 15, "category_tag": "all"},
    {"id": 8, "label": "1.000 Xu", "type": "coin", "value": 1000, "chance": 10, "category_tag": "all"}
]

FARM_PLOT_COUNT = 9
WATERING_GROWTH_REDUCTION = 0.25

FARM_CROPS = {
    "free_starter_voucher": {
        "id": "free_starter_voucher",
        "name": "Cây Voucher Khởi Nghiệp (0 Xu)",
        "emoji": "🌱",
        "rarity": "Miễn phí 0 Xu",
        "seed_price": 0,
        "reward": 2000,
        "grow_seconds": 30,
        "voucher_code": "VOUCHER15K",
        "voucher_title": "Voucher Cây Khởi Nghiệp Giảm 15.000 Xu",
        "voucher_discount": 15000,
        "voucher_min_order": 50000,
        "category_tag": "bag",
        "sponsor_brand": "Nhóm Balo & Phụ Kiện Đời Sống"
    },
    "free_lady_2010": {
        "id": "free_lady_2010",
        "name": "Cây Voucher Đồng Hồ & Sức Khỏe (0 Xu)",
        "emoji": "🌸",
        "rarity": "Tài trợ 0 Xu",
        "seed_price": 0,
        "reward": 3500,
        "grow_seconds": 45,
        "voucher_code": "LADY2010",
        "voucher_title": "Voucher Đồng Hồ & Chăm Sóc Sức Khỏe Giảm 35.000 Xu",
        "voucher_discount": 35000,
        "voucher_min_order": 100000,
        "category_tag": "watch",
        "sponsor_brand": "Nhóm Đồng Hồ & Thiết Bị Sức Khỏe"
    },
    "gear_voucher_tree": {
        "id": "gear_voucher_tree",
        "name": "Cây Voucher Gaming Gear & Audio",
        "emoji": "🍀",
        "rarity": "Cây Có Phí",
        "seed_price": 5000,
        "reward": 9000,
        "grow_seconds": 90,
        "voucher_code": "GEAR50K",
        "voucher_title": "Voucher Gaming Gear & Tai Nghe Giảm 50.000 Xu",
        "voucher_discount": 50000,
        "voucher_min_order": 150000,
        "category_tag": "keyboard",
        "sponsor_brand": "Nhóm Phím, Chuột & Tai Nghe"
    },
    "tech_mega_tree": {
        "id": "tech_mega_tree",
        "name": "Cây Đại Thụ Voucher Công Nghệ & GPU",
        "emoji": "🌳",
        "rarity": "Cây Cao Cấp",
        "seed_price": 15000,
        "reward": 28000,
        "grow_seconds": 150,
        "voucher_code": "TECH100K",
        "voucher_title": "Siêu Voucher Công Nghệ & Linh Kiện PC Giảm 100.000 Xu",
        "voucher_discount": 100000,
        "voucher_min_order": 300000,
        "category_tag": "gpu",
        "sponsor_brand": "Nhóm Card Đồ Họa & Linh Kiện PC"
    }
}

MISSION_DEFINITIONS = [
    {
        "code": "browse_30s",
        "title": "Lướt web & Xem sản phẩm 30 giây",
        "description": "Dành 30 giây khám phá các mặt hàng trên sàn để nhận lượt quay & Xu thưởng.",
        "target_progress": 30,
        "reward_spins": 2,
        "reward_xu": 5000,
        "sponsor_brand": "Quỹ Sự Kiện Sàn Nivida"
    },
    {
        "code": "visit_sponsor",
        "title": "Khám phá Gian hàng Đối tác",
        "description": "Bấm xem chiến dịch quảng bá của Gian hàng tài trợ.",
        "target_progress": 1,
        "reward_spins": 1,
        "reward_xu": 4000,
        "sponsor_brand": "Hệ Sinh Thái Shop Mall"
    },
    {
        "code": "harvest_voucher_tree",
        "title": "Thu hoạch 1 Cây Voucher bất kỳ",
        "description": "Trồng và thu hoạch Cây Voucher (0 Xu hoặc có phí) để săn mã giảm giá.",
        "target_progress": 1,
        "reward_spins": 1,
        "reward_xu": 3000,
        "sponsor_brand": "Nông Trại Cây Voucher"
    }
]


def ensure_minigame_schema(conn):
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(users)")
    u_cols = {row["name"] for row in cur.fetchall()}
    if "spin_tickets" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN spin_tickets INTEGER DEFAULT 3")
    if "browse_seconds" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN browse_seconds INTEGER DEFAULT 0")

    cur.execute(
        """CREATE TABLE IF NOT EXISTS brand_campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            campaign_code TEXT UNIQUE,
            title TEXT,
            brand_names TEXT,
            total_budget_xu INTEGER DEFAULT 10000000000,
            distributed_xu INTEGER DEFAULT 0,
            vouchers_issued INTEGER DEFAULT 0,
            banner_slogan TEXT,
            start_date TEXT,
            status TEXT DEFAULT 'active'
        )"""
    )
    cur.execute(
        """CREATE TABLE IF NOT EXISTS user_missions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            mission_code TEXT,
            mission_date TEXT,
            progress INTEGER DEFAULT 0,
            claimed INTEGER DEFAULT 0,
            UNIQUE(user_id, mission_code, mission_date)
        )"""
    )
    cur.execute(
        """CREATE TABLE IF NOT EXISTS user_behavior_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action_type TEXT,
            category_tag TEXT,
            item_ref TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    cur.execute(
        "SELECT id FROM brand_campaigns WHERE campaign_code = 'CAMPAIGN_20_10'",
    )
    if not cur.fetchone():
        cur.execute(
            """INSERT INTO brand_campaigns
               (campaign_code, title, brand_names, total_budget_xu, distributed_xu, vouchers_issued, banner_slogan, start_date, status)
               VALUES (?, ?, ?, ?, 0, 0, ?, ?, 'active')""",
            (
                "CAMPAIGN_20_10",
                "Chiến Dịch Liên Minh Nhãn Hàng Tài Trợ 10 Tỷ Xu",
                "Nivida, ASUS, Logitech, Sony, Corsair",
                10000000000,
                "Tài trợ 10.000.000.000 Xu phát hành Cây Voucher 0 Xu & Vòng Quay Săn Xu trừ thẳng vào đơn hàng!",
                "20/10"
            )
        )
    conn.commit()


def ensure_voucher_in_db(cursor, code, title, discount_value, min_order_value):
    cursor.execute("SELECT id FROM vouchers WHERE code = ?", (code,))
    if not cursor.fetchone():
        cursor.execute(
            """INSERT INTO vouchers (code, title, discount_value, min_order_value, total_limit, used_count, expires_at)
               VALUES (?, ?, ?, ?, 5000, 0, '31/12/2026')""",
            (code, title, discount_value, min_order_value)
        )


def log_user_behavior(cursor, user_id, action_type, category_tag, item_ref=""):
    if not user_id:
        return
    cursor.execute(
        "INSERT INTO user_behavior_logs (user_id, action_type, category_tag, item_ref) VALUES (?, ?, ?, ?)",
        (user_id, action_type, category_tag or "all", str(item_ref))
    )


def authenticated_user_id():
    user_id = session.get('user_id')
    if user_id is not None:
        return int(user_id)
    header_uid = request.headers.get('X-User-Id') or request.args.get('user_id')
    if header_uid and str(header_uid).isdigit():
        return int(header_uid)
    data = request.get_json(silent=True)
    if isinstance(data, dict) and str(data.get('user_id', '')).isdigit():
        return int(data.get('user_id'))
    return None


def farm_user_or_error():
    user_id = authenticated_user_id()
    if user_id is None:
        return None, (jsonify({"error": "Vui lòng đăng nhập để tham gia Nông trại Cây Voucher & nhận 100.000 Xu!"}), 401)
    return user_id, None


def farm_plot_number(data):
    value = data.get("plot_number")
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        return None
    try:
        plot_number = int(value)
    except ValueError:
        return None
    return plot_number if 1 <= plot_number <= FARM_PLOT_COUNT else None


def farm_request_data():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def build_user_missions(cursor, user_id):
    today_str = date.today().isoformat()
    missions_out = []
    for m in MISSION_DEFINITIONS:
        cursor.execute(
            """INSERT OR IGNORE INTO user_missions (user_id, mission_code, mission_date, progress, claimed)
               VALUES (?, ?, ?, 0, 0)""",
            (user_id, m["code"], today_str)
        )
        cursor.execute(
            "SELECT progress, claimed FROM user_missions WHERE user_id = ? AND mission_code = ? AND mission_date = ?",
            (user_id, m["code"], today_str)
        )
        row = cursor.fetchone()
        prog = row["progress"] if row else 0
        claimed = bool(row["claimed"]) if row else False
        missions_out.append({
            "code": m["code"],
            "title": m["title"],
            "description": m["description"],
            "target_progress": m["target_progress"],
            "progress": min(m["target_progress"], prog),
            "completed": prog >= m["target_progress"],
            "claimed": claimed,
            "reward_spins": m["reward_spins"],
            "reward_xu": m["reward_xu"],
            "sponsor_brand": m["sponsor_brand"]
        })
    return missions_out


@bp.route('/campaign-2010', methods=['GET'])
def get_campaign_2010():
    conn = get_db()
    ensure_minigame_schema(conn)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM brand_campaigns WHERE campaign_code = 'CAMPAIGN_20_10'")
    camp = cursor.fetchone()
    conn.close()
    return jsonify(dict(camp) if camp else {})


@bp.route('/farm', methods=['GET'])
def get_farm():
    user_id, error = farm_user_or_error()
    if error:
        return error
    now = datetime.now(timezone.utc).timestamp()
    conn = get_db()
    ensure_minigame_schema(conn)
    cursor = conn.cursor()
    cursor.execute("SELECT wallet_balance, COALESCE(spin_tickets, 3) AS spin_tickets FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        conn.close()
        return jsonify({"error": "User không tồn tại"}), 404

    cursor.executemany(
        "INSERT OR IGNORE INTO farm_plots (user_id, plot_number) VALUES (?, ?)",
        [(user_id, number) for number in range(1, FARM_PLOT_COUNT + 1)]
    )
    for free_crop_id in ("free_starter_voucher", "free_lady_2010"):
        cursor.execute(
            """INSERT INTO farm_seed_inventory (user_id, crop_id, quantity) VALUES (?, ?, 2)
               ON CONFLICT(user_id, crop_id) DO NOTHING""",
            (user_id, free_crop_id)
        )

    cursor.execute(
        "SELECT crop_id, quantity FROM farm_seed_inventory WHERE user_id = ?",
        (user_id,)
    )
    inventory = {row["crop_id"]: row["quantity"] for row in cursor.fetchall()}
    cursor.execute(
        "SELECT plot_number, crop_id, planted_at, ready_at, watered_at FROM farm_plots "
        "WHERE user_id = ? ORDER BY plot_number",
        (user_id,)
    )
    plots = []
    for row in cursor.fetchall():
        crop = FARM_CROPS.get(row["crop_id"])
        if row["crop_id"] and not crop:
            crop = FARM_CROPS["free_starter_voucher"]
        plots.append({
            "plot_number": row["plot_number"],
            "crop": crop,
            "planted_at": row["planted_at"],
            "ready_at": row["ready_at"],
            "watered": row["watered_at"] is not None,
            "seconds_remaining": max(0, math.ceil(row["ready_at"] - now)) if row["ready_at"] else 0,
            "ready": bool(row["ready_at"] and row["ready_at"] <= now),
        })

    cursor.execute("SELECT * FROM brand_campaigns WHERE campaign_code = 'CAMPAIGN_20_10'")
    campaign = cursor.fetchone()
    missions = build_user_missions(cursor, user_id)

    cursor.execute("SELECT voucher_code FROM user_vouchers WHERE user_id = ?", (user_id,))
    my_vouchers = [r["voucher_code"] for r in cursor.fetchall()]

    conn.commit()
    conn.close()
    return jsonify({
        "wallet_balance": int(user["wallet_balance"] or 0),
        "spin_tickets": int(user["spin_tickets"] or 0),
        "crops": list(FARM_CROPS.values()),
        "inventory": inventory,
        "plots": plots,
        "watering_growth_reduction": WATERING_GROWTH_REDUCTION,
        "campaign": dict(campaign) if campaign else {},
        "missions": missions,
        "my_vouchers": my_vouchers
    })


@bp.route('/farm/buy', methods=['POST'])
def buy_farm_seed():
    user_id, error = farm_user_or_error()
    if error:
        return error
    data = farm_request_data()
    crop_id = data.get("crop_id")
    crop = FARM_CROPS.get(crop_id) if isinstance(crop_id, str) else None
    quantity_value = data.get("quantity", 1)
    if isinstance(quantity_value, bool) or not isinstance(quantity_value, (int, str)):
        quantity = 0
    else:
        try:
            quantity = int(quantity_value)
        except ValueError:
            quantity = 0
    if not crop or quantity < 1 or quantity > 99:
        return jsonify({"error": "Giống Cây Voucher hoặc số lượng không hợp lệ"}), 400

    total_cost = crop["seed_price"] * quantity
    conn = get_db()
    ensure_minigame_schema(conn)
    cursor = conn.cursor()
    cursor.execute("BEGIN IMMEDIATE")
    cursor.execute("SELECT wallet_balance FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        conn.rollback()
        conn.close()
        return jsonify({"error": "User không tồn tại"}), 404
    if (user["wallet_balance"] or 0) < total_cost:
        conn.rollback()
        conn.close()
        return jsonify({"error": "Số dư Xu không đủ để mua giống Cây Voucher này"}), 400

    if total_cost > 0:
        cursor.execute(
            "UPDATE users SET wallet_balance = wallet_balance - ? WHERE id = ?",
            (total_cost, user_id)
        )
    cursor.execute(
        """INSERT INTO farm_seed_inventory (user_id, crop_id, quantity) VALUES (?, ?, ?)
           ON CONFLICT(user_id, crop_id) DO UPDATE SET quantity = quantity + excluded.quantity""",
        (user_id, crop["id"], quantity)
    )
    log_user_behavior(cursor, user_id, "buy_voucher_seed", crop["category_tag"], crop["id"])

    cursor.execute("SELECT wallet_balance FROM users WHERE id = ?", (user_id,))
    balance = cursor.fetchone()["wallet_balance"]
    cursor.execute(
        "SELECT quantity FROM farm_seed_inventory WHERE user_id = ? AND crop_id = ?",
        (user_id, crop["id"])
    )
    seed_count = cursor.fetchone()["quantity"]
    conn.commit()
    conn.close()
    cost_label = "Miễn phí 0 Xu" if total_cost == 0 else f"{total_cost:,} Xu"
    return jsonify({
        "message": f"Đã nhận {quantity} hạt {crop['name']} ({cost_label})",
        "wallet_balance": int(balance or 0),
        "crop_id": crop["id"],
        "seed_count": seed_count,
    })


@bp.route('/farm/plant', methods=['POST'])
def plant_farm_seed():
    user_id, error = farm_user_or_error()
    if error:
        return error
    data = farm_request_data()
    crop_id = data.get("crop_id")
    crop = FARM_CROPS.get(crop_id) if isinstance(crop_id, str) else None
    plot_number = farm_plot_number(data)
    if not crop or plot_number is None:
        return jsonify({"error": "Hạt giống hoặc ô đất không hợp lệ"}), 400

    now = datetime.now(timezone.utc).timestamp()
    conn = get_db()
    ensure_minigame_schema(conn)
    cursor = conn.cursor()
    cursor.execute("BEGIN IMMEDIATE")
    cursor.execute(
        "INSERT OR IGNORE INTO farm_plots (user_id, plot_number) VALUES (?, ?)",
        (user_id, plot_number)
    )
    cursor.execute(
        "SELECT crop_id FROM farm_plots WHERE user_id = ? AND plot_number = ?",
        (user_id, plot_number)
    )
    plot = cursor.fetchone()
    if plot["crop_id"]:
        conn.rollback()
        conn.close()
        return jsonify({"error": "Ô đất này đang trồng Cây Voucher rồi"}), 400

    cursor.execute(
        "SELECT quantity FROM farm_seed_inventory WHERE user_id = ? AND crop_id = ?",
        (user_id, crop["id"])
    )
    seeds = cursor.fetchone()
    if not seeds or seeds["quantity"] < 1:
        conn.rollback()
        conn.close()
        return jsonify({"error": "Bạn chưa có hạt giống này trong kho, hãy lấy hạt ở Quầy Hạt Giống!"}), 400

    cursor.execute(
        "UPDATE farm_seed_inventory SET quantity = quantity - 1 WHERE user_id = ? AND crop_id = ?",
        (user_id, crop["id"])
    )
    cursor.execute(
        """UPDATE farm_plots SET crop_id = ?, planted_at = ?, ready_at = ?, watered_at = NULL
           WHERE user_id = ? AND plot_number = ?""",
        (crop["id"], now, now + crop["grow_seconds"], user_id, plot_number)
    )
    log_user_behavior(cursor, user_id, "plant_voucher_tree", crop["category_tag"], crop["id"])
    conn.commit()
    conn.close()
    return jsonify({
        "message": f"Đã gieo {crop['name']}! Thu hoạch sẽ nhận {crop['reward']:,} Xu + Mã {crop['voucher_code']}.",
        "ready_at": now + crop["grow_seconds"]
    })


@bp.route('/farm/water', methods=['POST'])
def water_farm_crop():
    user_id, error = farm_user_or_error()
    if error:
        return error
    plot_number = farm_plot_number(farm_request_data())
    if plot_number is None:
        return jsonify({"error": "Ô đất không hợp lệ"}), 400
    now = datetime.now(timezone.utc).timestamp()
    conn = get_db()
    ensure_minigame_schema(conn)
    cursor = conn.cursor()
    cursor.execute("BEGIN IMMEDIATE")
    cursor.execute(
        "SELECT crop_id, ready_at, watered_at FROM farm_plots WHERE user_id = ? AND plot_number = ?",
        (user_id, plot_number)
    )
    plot = cursor.fetchone()
    if not plot or not plot["crop_id"]:
        conn.rollback()
        conn.close()
        return jsonify({"error": "Ô đất này chưa trồng Cây Voucher"}), 400
    if plot["watered_at"] is not None:
        conn.rollback()
        conn.close()
        return jsonify({"error": "Cây Voucher này đã được tưới nước rồi"}), 400
    if plot["ready_at"] <= now:
        conn.rollback()
        conn.close()
        return jsonify({"error": "Cây đã sẵn sàng thu hoạch Voucher, không cần tưới thêm"}), 400

    crop = FARM_CROPS.get(plot["crop_id"], FARM_CROPS["free_starter_voucher"])
    reduction = int(crop["grow_seconds"] * WATERING_GROWTH_REDUCTION)
    new_ready_at = max(now, plot["ready_at"] - reduction)
    cursor.execute(
        """UPDATE farm_plots SET watered_at = ?, ready_at = ?
           WHERE user_id = ? AND plot_number = ?""",
        (now, new_ready_at, user_id, plot_number)
    )
    conn.commit()
    conn.close()
    return jsonify({
        "message": "Đã tưới nước chăm sóc! Thời gian nhận Voucher & Xu giảm 25%!",
        "ready_at": new_ready_at,
        "seconds_remaining": max(0, math.ceil(new_ready_at - now)),
    })


@bp.route('/farm/harvest', methods=['POST'])
def harvest_farm_crop():
    user_id, error = farm_user_or_error()
    if error:
        return error
    plot_number = farm_plot_number(farm_request_data())
    if plot_number is None:
        return jsonify({"error": "Ô đất không hợp lệ"}), 400
    now = datetime.now(timezone.utc).timestamp()
    conn = get_db()
    ensure_minigame_schema(conn)
    cursor = conn.cursor()
    cursor.execute("BEGIN IMMEDIATE")
    cursor.execute(
        "SELECT crop_id, ready_at FROM farm_plots WHERE user_id = ? AND plot_number = ?",
        (user_id, plot_number)
    )
    plot = cursor.fetchone()
    if not plot or not plot["crop_id"]:
        conn.rollback()
        conn.close()
        return jsonify({"error": "Ô đất này chưa trồng Cây Voucher"}), 400
    if plot["ready_at"] > now:
        conn.rollback()
        conn.close()
        return jsonify({"error": "Cây Voucher chưa chín, hãy chờ thêm giây lát!"}), 400

    crop = FARM_CROPS.get(plot["crop_id"], FARM_CROPS["free_starter_voucher"])
    cursor.execute(
        "UPDATE users SET wallet_balance = wallet_balance + ? WHERE id = ?",
        (crop["reward"], user_id)
    )
    ensure_voucher_in_db(
        cursor,
        crop["voucher_code"],
        crop["voucher_title"],
        crop["voucher_discount"],
        crop["voucher_min_order"]
    )
    cursor.execute("SELECT id FROM user_vouchers WHERE user_id = ? AND voucher_code = ?", (user_id, crop["voucher_code"]))
    already_has_voucher = cursor.fetchone() is not None
    if not already_has_voucher:
        cursor.execute(
            "INSERT INTO user_vouchers (user_id, voucher_code) VALUES (?, ?)",
            (user_id, crop["voucher_code"])
        )
        cursor.execute(
            "UPDATE vouchers SET used_count = MIN(total_limit, COALESCE(used_count, 0) + 1) WHERE code = ?",
            (crop["voucher_code"],)
        )

    cursor.execute(
        """UPDATE brand_campaigns
           SET distributed_xu = distributed_xu + ?, vouchers_issued = vouchers_issued + 1
           WHERE campaign_code = 'CAMPAIGN_20_10'""",
        (crop["reward"] + crop["voucher_discount"],)
    )
    today_str = date.today().isoformat()
    cursor.execute(
        """INSERT INTO user_missions (user_id, mission_code, mission_date, progress, claimed)
           VALUES (?, 'harvest_voucher_tree', ?, 1, 0)
           ON CONFLICT(user_id, mission_code, mission_date)
           DO UPDATE SET progress = progress + 1""",
        (user_id, today_str)
    )
    log_user_behavior(cursor, user_id, "harvest_voucher_tree", crop["category_tag"], crop["id"])

    cursor.execute(
        """UPDATE farm_plots
           SET crop_id = NULL, planted_at = NULL, ready_at = NULL, watered_at = NULL
           WHERE user_id = ? AND plot_number = ?""",
        (user_id, plot_number)
    )
    cursor.execute("SELECT wallet_balance FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.commit()
    conn.close()
    return jsonify({
        "message": f"Thu hoạch thành công {crop['name']}! Nhận +{crop['reward']:,} Xu và lưu mã {crop['voucher_code']} (Giảm {crop['voucher_discount']:,} Xu) vào Ví Voucher!",
        "crop": crop,
        "reward": crop["reward"],
        "voucher_code": crop["voucher_code"],
        "wallet_balance": int(user["wallet_balance"] or 0),
    })


@bp.route('/missions/progress', methods=['POST'])
def update_mission_progress():
    user_id = authenticated_user_id()
    if user_id is None:
        return jsonify({"error": "Chưa đăng nhập"}), 401
    data = farm_request_data()
    mission_code = data.get("mission_code", "browse_30s")
    add_val = max(1, min(60, int(data.get("add_progress", 5))))
    category_tag = data.get("category_tag", "all")

    conn = get_db()
    ensure_minigame_schema(conn)
    cursor = conn.cursor()
    today_str = date.today().isoformat()
    cursor.execute(
        """INSERT INTO user_missions (user_id, mission_code, mission_date, progress, claimed)
           VALUES (?, ?, ?, ?, 0)
           ON CONFLICT(user_id, mission_code, mission_date)
           DO UPDATE SET progress = progress + ?""",
        (user_id, mission_code, today_str, add_val, add_val)
    )
    if mission_code == "browse_30s":
        cursor.execute("UPDATE users SET browse_seconds = COALESCE(browse_seconds, 0) + ? WHERE id = ?", (add_val, user_id))
    if category_tag and category_tag != "all":
        log_user_behavior(cursor, user_id, "mission_engaged", category_tag, mission_code)
    missions = build_user_missions(cursor, user_id)
    conn.commit()
    conn.close()
    return jsonify({"missions": missions})


@bp.route('/missions/claim', methods=['POST'])
def claim_mission_reward():
    user_id, error = farm_user_or_error()
    if error:
        return error
    data = farm_request_data()
    mission_code = data.get("mission_code", "").strip()
    m_def = next((m for m in MISSION_DEFINITIONS if m["code"] == mission_code), None)
    if not m_def:
        return jsonify({"error": "Nhiệm vụ không tồn tại"}), 400

    conn = get_db()
    ensure_minigame_schema(conn)
    cursor = conn.cursor()
    today_str = date.today().isoformat()
    cursor.execute(
        "SELECT progress, claimed FROM user_missions WHERE user_id = ? AND mission_code = ? AND mission_date = ?",
        (user_id, mission_code, today_str)
    )
    row = cursor.fetchone()
    if not row or row["progress"] < m_def["target_progress"]:
        conn.close()
        return jsonify({"error": "Bạn chưa hoàn thành đủ tiến độ nhiệm vụ này!"}), 400

    if row["claimed"]:
        cursor.execute("SELECT wallet_balance, spin_tickets FROM users WHERE id = ?", (user_id,))
        u_cur = cursor.fetchone()
        missions = build_user_missions(cursor, user_id)
        conn.close()
        return jsonify({
            "already_claimed": True,
            "message": "Bạn đã nhận thưởng nhiệm vụ này hôm nay rồi!",
            "wallet_balance": int(u_cur["wallet_balance"] or 0) if u_cur else 0,
            "spin_tickets": int(u_cur["spin_tickets"] or 0) if u_cur else 0,
            "missions": missions
        })

    cursor.execute(
        "UPDATE user_missions SET claimed = 1 WHERE user_id = ? AND mission_code = ? AND mission_date = ?",
        (user_id, mission_code, today_str)
    )
    cursor.execute(
        """UPDATE users
           SET spin_tickets = COALESCE(spin_tickets, 0) + ?,
               wallet_balance = COALESCE(wallet_balance, 0) + ?
           WHERE id = ?""",
        (m_def["reward_spins"], m_def["reward_xu"], user_id)
    )
    cursor.execute(
        """UPDATE brand_campaigns
           SET distributed_xu = distributed_xu + ?
           WHERE campaign_code = 'CAMPAIGN_20_10'""",
        (m_def["reward_xu"],)
    )

    cursor.execute("SELECT wallet_balance, spin_tickets FROM users WHERE id = ?", (user_id,))
    u_after = cursor.fetchone()
    missions = build_user_missions(cursor, user_id)
    conn.commit()
    conn.close()
    return jsonify({
        "already_claimed": False,
        "message": f"Nhận thưởng nhiệm vụ thành công: +{m_def['reward_spins']} Lượt quay & +{m_def['reward_xu']:,} Xu!",
        "wallet_balance": int(u_after["wallet_balance"] or 0),
        "spin_tickets": int(u_after["spin_tickets"] or 0),
        "missions": missions
    })


@bp.route('/status', methods=['GET'])
def get_status():
    user_id = authenticated_user_id()
    if user_id is None:
        return jsonify({"error": "Vui lòng đăng nhập để dùng Mini Game"}), 401
    conn = get_db()
    ensure_minigame_schema(conn)
    cursor = conn.cursor()

    cursor.execute("SELECT streak_count, last_checkin, wallet_balance, COALESCE(spin_tickets, 3) AS spin_tickets FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        conn.close()
        return jsonify({"error": "User không tồn tại"}), 404

    streak_count = user['streak_count'] or 0
    last_checkin_str = user['last_checkin']
    wallet_balance = int(user['wallet_balance'] or 0)
    spin_tickets = int(user['spin_tickets'] or 0)

    today = date.today()
    can_checkin = True
    if last_checkin_str:
        last_checkin = datetime.strptime(last_checkin_str, '%Y-%m-%d').date()
        if last_checkin == today:
            can_checkin = False
        elif (today - last_checkin).days > 1:
            streak_count = 0
            cursor.execute("UPDATE users SET streak_count = 0 WHERE id = ?", (user_id,))
            conn.commit()
    missions = build_user_missions(cursor, user_id)
    conn.commit()
    conn.close()
    return jsonify({
        "streak_count": streak_count,
        "can_checkin": can_checkin,
        "wallet_balance": wallet_balance,
        "spin_tickets": spin_tickets,
        "missions": missions,
        "wheel_items": WHEEL_ITEMS
    })


@bp.route('/checkin', methods=['POST'])
def checkin():
    user_id = authenticated_user_id()
    if user_id is None:
        return jsonify({"error": "Vui lòng đăng nhập để điểm danh"}), 401

    conn = get_db()
    ensure_minigame_schema(conn)
    cursor = conn.cursor()
    cursor.execute("SELECT streak_count, last_checkin FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        conn.close()
        return jsonify({"error": "User không tồn tại"}), 404

    today_str = date.today().strftime('%Y-%m-%d')
    last_checkin_str = user['last_checkin']
    if last_checkin_str == today_str:
        conn.close()
        return jsonify({"error": "Hôm nay bạn đã điểm danh rồi!"}), 400

    previous_streak = user['streak_count'] or 0
    if last_checkin_str:
        last_checkin = datetime.strptime(last_checkin_str, '%Y-%m-%d').date()
        if (date.today() - last_checkin).days > 1:
            previous_streak = 0
    new_streak = previous_streak + 1
    bonus_xu = 2000 + min(5, new_streak) * 1000
    cursor.execute(
        """UPDATE users
           SET streak_count = ?, last_checkin = ?,
               wallet_balance = COALESCE(wallet_balance, 0) + ?,
               spin_tickets = COALESCE(spin_tickets, 0) + 1
           WHERE id = ?""",
        (new_streak, today_str, bonus_xu, user_id)
    )
    cursor.execute("SELECT wallet_balance, spin_tickets FROM users WHERE id = ?", (user_id,))
    u_after = cursor.fetchone()
    conn.commit()
    conn.close()

    return jsonify({
        "message": f"Điểm danh ngày {new_streak} thành công! Nhận +{bonus_xu:,} Xu và +1 Lượt quay!",
        "streak_count": new_streak,
        "can_checkin": False,
        "wallet_balance": int(u_after["wallet_balance"] or 0),
        "spin_tickets": int(u_after["spin_tickets"] or 0)
    })


@bp.route('/leaderboard', methods=['GET'])
def get_leaderboard():
    conn = get_db()
    ensure_minigame_schema(conn)
    cursor = conn.cursor()
    cursor.execute(
        """SELECT username, full_name, COALESCE(streak_count, 0) AS streak, COALESCE(wallet_balance, 0) AS wallet_balance
           FROM users
           ORDER BY streak DESC, wallet_balance DESC
           LIMIT 10"""
    )
    rows = cursor.fetchall()
    conn.close()

    leaderboard = [
        {
            "username": row['full_name'] or row['username'],
            "streak": max(1, row['streak'] or 1),
            "wallet_balance": int(row['wallet_balance'] or 0),
            "reward": (11 - rank) * 10000
        }
        for rank, row in enumerate(rows, start=1)
    ]
    return jsonify(leaderboard)


@bp.route('/spin', methods=['POST'])
def spin_wheel():
    user_id = authenticated_user_id()
    if user_id is None:
        return jsonify({"error": "Vui lòng đăng nhập để quay thưởng!"}), 401

    conn = get_db()
    ensure_minigame_schema(conn)
    cursor = conn.cursor()
    cursor.execute("SELECT wallet_balance, COALESCE(spin_tickets, 0) AS spin_tickets FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        conn.close()
        return jsonify({"error": "User không tồn tại"}), 404

    tickets = int(user["spin_tickets"] or 0)
    balance = float(user["wallet_balance"] or 0)
    used_xu_for_spin = False
    if tickets > 0:
        cursor.execute("UPDATE users SET spin_tickets = spin_tickets - 1 WHERE id = ?", (user_id,))
    else:
        if balance < 2000:
            conn.close()
            return jsonify({"error": "Bạn đã hết lượt quay miễn phí! Hãy làm Nhiệm vụ lướt web/trồng cây để nhận thêm lượt quay nhé."}), 400
        cursor.execute("UPDATE users SET wallet_balance = wallet_balance - 2000 WHERE id = ?", (user_id,))
        used_xu_for_spin = True

    weights = [item['chance'] for item in WHEEL_ITEMS]
    selected_item = random.choices(WHEEL_ITEMS, weights=weights, k=1)[0]

    if selected_item['type'] == 'coin' and selected_item['value'] > 0:
        cursor.execute("UPDATE users SET wallet_balance = wallet_balance + ? WHERE id = ?", (selected_item['value'], user_id))
        cursor.execute(
            "UPDATE brand_campaigns SET distributed_xu = distributed_xu + ? WHERE campaign_code = 'CAMPAIGN_20_10'",
            (selected_item['value'],)
        )
    elif selected_item['type'] == 'voucher':
        ensure_voucher_in_db(
            cursor,
            selected_item['code'],
            selected_item.get('title', f"Voucher {selected_item['code']}"),
            selected_item.get('discount_value', selected_item['value']),
            selected_item.get('min_order_value', 50000)
        )
        cursor.execute("SELECT id FROM user_vouchers WHERE user_id = ? AND voucher_code = ?", (user_id, selected_item['code']))
        if not cursor.fetchone():
            cursor.execute(
                "INSERT INTO user_vouchers (user_id, voucher_code) VALUES (?, ?)",
                (user_id, selected_item['code'])
            )
            cursor.execute(
                "UPDATE vouchers SET used_count = MIN(total_limit, COALESCE(used_count, 0) + 1) WHERE code = ?",
                (selected_item['code'],)
            )
        cursor.execute(
            """UPDATE brand_campaigns
               SET distributed_xu = distributed_xu + ?, vouchers_issued = vouchers_issued + 1
               WHERE campaign_code = 'CAMPAIGN_20_10'""",
            (selected_item['value'],)
        )

    log_user_behavior(cursor, user_id, "wheel_spin_win", selected_item.get("category_tag", "all"), selected_item["label"])
    conn.commit()
    cursor.execute("SELECT wallet_balance, COALESCE(spin_tickets, 0) AS spin_tickets FROM users WHERE id = ?", (user_id,))
    user_after = cursor.fetchone()
    new_balance = int(user_after['wallet_balance'] or 0)
    rem_tickets = int(user_after['spin_tickets'] or 0)
    conn.close()

    return jsonify({
        "prize": selected_item,
        "wallet_balance": new_balance,
        "spin_tickets": rem_tickets,
        "used_xu_for_spin": used_xu_for_spin,
        "prize_index": WHEEL_ITEMS.index(selected_item)
    })


def is_wheel_zero_spin_bug_enabled(cursor):
    try:
        cursor.execute("SELECT is_bug_active FROM qa_bug_matrix WHERE bug_code = 'BUG-01'")
        r = cursor.fetchone()
        return bool(r and int(r[0] or 0) == 1)
    except Exception:
        return False


@bp.route("/wheel/spin", methods=["POST"])
@bp.route("/spin", methods=["POST"])
def spin_lucky_wheel():
    ensure_minigame_tables()
    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id") or 1

    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("BEGIN IMMEDIATE")
        cursor.execute("SELECT id, coins, spins_left FROM users WHERE id = ?", (user_id,))
        u_row = cursor.fetchone()
        if not u_row:
            cursor.execute("SELECT id, coins, spins_left FROM users ORDER BY id ASC LIMIT 1")
            u_row = cursor.fetchone()
        if not u_row:
            conn.rollback()
            return jsonify({"ok": False, "error": "Vui lòng đăng nhập tài khoản hợp lệ để quay thưởng!"}), 200

        u_dict = dict(u_row)
        spins_left = int(u_dict.get("spins_left") if u_dict.get("spins_left") is not None else 0)
        bug_allow_zero = is_wheel_zero_spin_bug_enabled(cursor)

        if spins_left <= 0 and not bug_allow_zero:
            conn.rollback()
            return jsonify({
                "ok": False,
                "error": "Bạn đã hết lượt quay (0 lượt)! Hãy bấm nút [🔄 Đổi 1 Lượt] hoặc [+2 Lượt Ngay] ở thanh nhiệm vụ phía trên nhé!",
                "spins_left": 0,
                "coins": int(u_dict.get("coins") or 0)
            }), 200

        chosen = random.choice(WHEEL_PRIZES_8)
        new_spins = max(0, spins_left - 1)
        new_coins = int(u_dict.get("coins") or 0) + (chosen["value"] if chosen["type"] == "coins" else 0)

        cursor.execute("UPDATE users SET spins_left = ?, coins = ? WHERE id = ?", (new_spins, new_coins, u_dict["id"]))
        cursor.execute(
            "INSERT INTO wheel_spin_history (user_id, reward_label, reward_type, reward_value) VALUES (?, ?, ?, ?)",
            (u_dict["id"], chosen["label"], chosen["type"], chosen["value"])
        )

        if chosen["type"] == "voucher":
            v_code = chosen["code"]
            v_val = chosen["value"]
            try:
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO vouchers (code, title, discount_type, discount_value, min_order_value, usage_limit, used_count, expiry_date, is_active)
                    VALUES (?, ?, 'fixed', ?, 50000, 100, 1, '2027-12-31', 1)
                    """,
                    (v_code, f"Voucher Vòng Quay {v_code} (Giảm {v_val:,}đ)", v_val)
                )
                cursor.execute(
                    "INSERT OR IGNORE INTO user_vouchers (user_id, voucher_code, is_used) VALUES (?, ?, 0)",
                    (u_dict["id"], v_code)
                )
            except Exception:
                pass

        conn.commit()
        return jsonify({
            "ok": True,
            "prize": chosen,
            "prize_index": chosen["index"],
            "reward_label": chosen["label"],
            "spins_left": new_spins,
            "coins": new_coins,
            "message": f"🎉 Chúc mừng bạn quay trúng [{chosen['label']}] — {chosen['desc']}!"
        }), 200
    except Exception as ex:
        conn.rollback()
        return jsonify({"ok": False, "error": f"Lỗi khi quay thưởng: {ex}"}), 200
    finally:
        conn.close()


@bp.route("/checkin", methods=["POST"])
def daily_checkin():
    ensure_minigame_tables()
    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id") or 1
    today_str = datetime.date.today().strftime("%Y-%m-%d")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, coins, spins_left, streak_days, last_checkin_date FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    if not row:
        cursor.execute("SELECT id, coins, spins_left, streak_days, last_checkin_date FROM users ORDER BY id ASC LIMIT 1")
        row = cursor.fetchone()
    if not row:
        conn.close()
        return jsonify({"ok": False, "error": "Không tìm thấy tài khoản!"}), 200

    u = dict(row)
    if str(u.get("last_checkin_date") or "")[:10] == today_str:
        conn.close()
        return jsonify({
            "ok": True,
            "already_checked_in": True,
            "reward_coins": 0,
            "reward_spins": 0,
            "coins": int(u.get("coins") or 0),
            "spins_left": int(u.get("spins_left") or 0),
            "streak_days": int(u.get("streak_days") or 1),
            "message": "✅ Hôm nay bạn đã điểm danh nhận thưởng rồi! Hãy vào Vòng Quay hoặc Nông Trại Voucher nhé."
        }), 200

    new_coins = int(u.get("coins") or 0) + 5000
    new_spins = int(u.get("spins_left") or 0) + 1
    new_streak = int(u.get("streak_days") or 0) + 1
    cursor.execute(
        "UPDATE users SET coins = ?, spins_left = ?, streak_days = ?, last_checkin_date = ? WHERE id = ?",
        (new_coins, new_spins, new_streak, today_str, u["id"])
    )
    conn.commit()
    conn.close()
    return jsonify({
        "ok": True,
        "already_checked_in": False,
        "reward_coins": 5000,
        "reward_spins": 1,
        "coins": new_coins,
        "spins_left": new_spins,
        "streak_days": new_streak,
        "message": f"🎉 Điểm danh chuỗi {new_streak} ngày thành công! Nhận +5.000 Xu & +1 Lượt quay miễn phí!"
    }), 200

