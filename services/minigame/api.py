import random
import math
from datetime import datetime, date, timedelta, timezone
from flask import Blueprint, jsonify, request, session
from database.db_manager import get_db

bp = Blueprint('minigame', __name__)


def authenticated_user_id():
    user_id = session.get('user_id')
    if user_id is None:
        return None
    return user_id


# Danh sách phần thưởng theo thứ tự từ cao nhất đến thấp nhất.
WHEEL_ITEMS = [
    {"id": 1, "label": "50.000 Xu", "type": "coin", "value": 50000, "chance": 5},
    {"id": 2, "label": "20.000 Xu", "type": "coin", "value": 20000, "chance": 10},
    {"id": 3, "label": "10.000 Xu", "type": "coin", "value": 10000, "chance": 20},
    {"id": 4, "label": "5.000 Xu", "type": "coin", "value": 5000, "chance": 25},
    {"id": 5, "label": "1.000 Xu", "type": "coin", "value": 1000, "chance": 30},
    {"id": 6, "label": "Voucher Free Ship", "type": "voucher", "code": "FREESHIP2026", "value": 50000, "chance": 10}
]

FARM_PLOT_COUNT = 9
WATERING_GROWTH_REDUCTION = 0.25
FARM_CROPS = {
    "carrot": {
        "id": "carrot",
        "name": "Cà rốt",
        "emoji": "🥕",
        "rarity": "Phổ thông",
        "seed_price": 1000,
        "reward": 1500,
        "grow_seconds": 60,
    },
    "strawberry": {
        "id": "strawberry",
        "name": "Dâu tây",
        "emoji": "🍓",
        "rarity": "Hiếm",
        "seed_price": 5000,
        "reward": 8500,
        "grow_seconds": 300,
    },
    "sunflower": {
        "id": "sunflower",
        "name": "Hoa hướng dương",
        "emoji": "🌻",
        "rarity": "Sử thi",
        "seed_price": 15000,
        "reward": 30000,
        "grow_seconds": 900,
    },
    "dragon_fruit": {
        "id": "dragon_fruit",
        "name": "Thanh long rồng",
        "emoji": "🐉",
        "rarity": "Huyền thoại",
        "seed_price": 40000,
        "reward": 100000,
        "grow_seconds": 1800,
    },
}


def farm_user_or_error():
    user_id = authenticated_user_id()
    if user_id is None:
        return None, (jsonify({"error": "Vui lòng đăng nhập để chơi nông trại"}), 401)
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


@bp.route('/farm', methods=['GET'])
def get_farm():
    user_id, error = farm_user_or_error()
    if error:
        return error

    now = datetime.now(timezone.utc).timestamp()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT wallet_balance FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        conn.close()
        return jsonify({"error": "User không tồn tại"}), 404

    cursor.executemany(
        "INSERT OR IGNORE INTO farm_plots (user_id, plot_number) VALUES (?, ?)",
        [(user_id, number) for number in range(1, FARM_PLOT_COUNT + 1)]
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
        plots.append({
            "plot_number": row["plot_number"],
            "crop": crop,
            "planted_at": row["planted_at"],
            "ready_at": row["ready_at"],
            "watered": row["watered_at"] is not None,
            "seconds_remaining": max(0, math.ceil(row["ready_at"] - now)) if row["ready_at"] else 0,
            "ready": bool(row["ready_at"] and row["ready_at"] <= now),
        })
    conn.commit()
    conn.close()

    return jsonify({
        "wallet_balance": user["wallet_balance"] or 0,
        "crops": list(FARM_CROPS.values()),
        "inventory": inventory,
        "plots": plots,
        "watering_growth_reduction": WATERING_GROWTH_REDUCTION,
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
        return jsonify({"error": "Loại hạt giống hoặc số lượng không hợp lệ"}), 400

    total_cost = crop["seed_price"] * quantity
    conn = get_db()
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
        return jsonify({"error": "Số dư Xu không đủ để mua hạt giống"}), 400

    cursor.execute(
        "UPDATE users SET wallet_balance = wallet_balance - ? WHERE id = ?",
        (total_cost, user_id)
    )
    cursor.execute(
        """INSERT INTO farm_seed_inventory (user_id, crop_id, quantity) VALUES (?, ?, ?)
           ON CONFLICT(user_id, crop_id) DO UPDATE SET quantity = quantity + excluded.quantity""",
        (user_id, crop["id"], quantity)
    )
    cursor.execute("SELECT wallet_balance FROM users WHERE id = ?", (user_id,))
    balance = cursor.fetchone()["wallet_balance"]
    cursor.execute(
        "SELECT quantity FROM farm_seed_inventory WHERE user_id = ? AND crop_id = ?",
        (user_id, crop["id"])
    )
    seed_count = cursor.fetchone()["quantity"]
    conn.commit()
    conn.close()

    return jsonify({
        "message": f"Đã mua {quantity} hạt {crop['name']}",
        "wallet_balance": balance,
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
        return jsonify({"error": "Ô đất này đang có cây"}), 400

    cursor.execute(
        "SELECT quantity FROM farm_seed_inventory WHERE user_id = ? AND crop_id = ?",
        (user_id, crop["id"])
    )
    seeds = cursor.fetchone()
    if not seeds or seeds["quantity"] < 1:
        conn.rollback()
        conn.close()
        return jsonify({"error": "Bạn không còn hạt giống này"}), 400

    cursor.execute(
        "UPDATE farm_seed_inventory SET quantity = quantity - 1 WHERE user_id = ? AND crop_id = ?",
        (user_id, crop["id"])
    )
    cursor.execute(
        """UPDATE farm_plots SET crop_id = ?, planted_at = ?, ready_at = ?, watered_at = NULL
           WHERE user_id = ? AND plot_number = ?""",
        (crop["id"], now, now + crop["grow_seconds"], user_id, plot_number)
    )
    conn.commit()
    conn.close()
    return jsonify({"message": f"Đã trồng {crop['name']}", "ready_at": now + crop["grow_seconds"]})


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
        return jsonify({"error": "Ô đất này chưa được trồng cây"}), 400
    if plot["watered_at"] is not None:
        conn.rollback()
        conn.close()
        return jsonify({"error": "Cây này đã được tưới rồi"}), 400
    if plot["ready_at"] <= now:
        conn.rollback()
        conn.close()
        return jsonify({"error": "Cây đã sẵn sàng thu hoạch, không cần tưới nữa"}), 400

    reduction = int(FARM_CROPS[plot["crop_id"]]["grow_seconds"] * WATERING_GROWTH_REDUCTION)
    new_ready_at = max(now, plot["ready_at"] - reduction)
    cursor.execute(
        """UPDATE farm_plots SET watered_at = ?, ready_at = ?
           WHERE user_id = ? AND plot_number = ?""",
        (now, new_ready_at, user_id, plot_number)
    )
    conn.commit()
    conn.close()
    return jsonify({
        "message": "Đã tưới cây, thời gian lớn lên được rút ngắn!",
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
        return jsonify({"error": "Ô đất này chưa được trồng cây"}), 400
    if plot["ready_at"] > now:
        conn.rollback()
        conn.close()
        return jsonify({"error": "Cây chưa lớn, hãy quay lại sau"}), 400

    crop = FARM_CROPS[plot["crop_id"]]
    cursor.execute(
        "UPDATE users SET wallet_balance = wallet_balance + ? WHERE id = ?",
        (crop["reward"], user_id)
    )
    cursor.execute(
        """UPDATE farm_plots
           SET crop_id = NULL, planted_at = NULL, ready_at = NULL, watered_at = NULL
           WHERE user_id = ? AND plot_number = ?""",
        (user_id, plot_number)
    )
    cursor.execute("SELECT wallet_balance FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        conn.rollback()
        conn.close()
        return jsonify({"error": "User không tồn tại"}), 404

    conn.commit()
    conn.close()
    return jsonify({
        "message": f"Đã thu hoạch {crop['name']} và nhận {crop['reward']:,} Xu",
        "crop": crop,
        "reward": crop["reward"],
        "wallet_balance": user["wallet_balance"],
    })


@bp.route('/status', methods=['GET'])
def get_status():
    user_id = authenticated_user_id()
    if user_id is None:
        return jsonify({"error": "Vui lòng đăng nhập để sử dụng mini game"}), 401

    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT streak_count, last_checkin, wallet_balance FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    
    if not user:
        conn.close()
        return jsonify({"error": "User không tồn tại"}), 404
        
    streak_count = user['streak_count'] or 0
    last_checkin_str = user['last_checkin']
    wallet_balance = user['wallet_balance'] or 0
    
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

    conn.close()
    return jsonify({
        "streak_count": streak_count,
        "can_checkin": can_checkin,
        "wallet_balance": wallet_balance
    })

@bp.route('/checkin', methods=['POST'])
def checkin():
    user_id = authenticated_user_id()
    if user_id is None:
        return jsonify({"error": "Vui lòng đăng nhập để sử dụng mini game"}), 401
    
    conn = get_db()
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
    cursor.execute("""
        UPDATE users 
        SET streak_count = ?, last_checkin = ? 
        WHERE id = ?
    """, (new_streak, today_str, user_id))
    
    conn.commit()
    conn.close()
    
    return jsonify({
        "message": "Điểm danh thành công!",
        "streak_count": new_streak,
        "can_checkin": False
    })

@bp.route('/leaderboard', methods=['GET'])
def get_leaderboard():
    conn = get_db()
    cursor = conn.cursor()

    active_since = (date.today() - timedelta(days=1)).isoformat()
    cursor.execute("""
        SELECT username, COALESCE(streak_count, 0) AS streak
        FROM users
        WHERE COALESCE(streak_count, 0) > 0
          AND last_checkin >= ?
        ORDER BY streak DESC, username ASC
        LIMIT 10
    """, (active_since,))
    rows = cursor.fetchall()
    conn.close()
    
    leaderboard = [
        {
            "username": row['username'],
            "streak": row['streak'],
            "reward": (11 - rank) * 10000
        }
        for rank, row in enumerate(rows, start=1)
    ]
    return jsonify(leaderboard)

@bp.route('/spin', methods=['POST'])
def spin_wheel():
    user_id = authenticated_user_id()
    if user_id is None:
        return jsonify({"error": "Vui lòng đăng nhập để sử dụng mini game"}), 401
    
    weights = [item['chance'] for item in WHEEL_ITEMS]
    selected_item = random.choices(WHEEL_ITEMS, weights=weights, k=1)[0]
    
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT wallet_balance FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        conn.close()
        return jsonify({"error": "User không tồn tại"}), 404

    if selected_item['type'] == 'coin' and selected_item['value'] > 0:
        cursor.execute("UPDATE users SET wallet_balance = wallet_balance + ? WHERE id = ?", (selected_item['value'], user_id))
    elif selected_item['type'] == 'voucher':
        cursor.execute(
            "INSERT OR IGNORE INTO user_vouchers (user_id, voucher_code) VALUES (?, ?)",
            (user_id, selected_item['code'])
        )

    conn.commit()
    cursor.execute("SELECT wallet_balance FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    new_balance = user['wallet_balance'] or 0

    conn.close()
    
    return jsonify({
        "prize": selected_item,
        "wallet_balance": new_balance,
        "prize_index": WHEEL_ITEMS.index(selected_item)
    })