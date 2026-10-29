from flask import Blueprint, request, jsonify
from database.db_manager import get_db, query_db, execute_db

bp = Blueprint("vouchers_service", __name__)

MAX_INITIAL_VOUCHER_CLAIMS = 3
DISPLAY_VOUCHER_POOL_SIZE = 5


def ensure_voucher_tracking_schema():
    conn = get_db()
    cur = conn.cursor()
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
    conn.commit()
    conn.close()


def infer_voucher_category(code):
    c = (code or "").upper()
    if "TECH" in c or "GPU" in c:
        return "gpu"
    if "GEAR" in c:
        return "keyboard"
    if "LADY" in c or "2010" in c or "WATCH" in c:
        return "watch"
    if "15K" in c or "TRIAN" in c or "BAG" in c:
        return "bag"
    if "1111" in c:
        return "speaker"
    return "all"


def get_direct_claimed_count(uid):
    row = query_db(
        "SELECT COUNT(DISTINCT item_ref) as c FROM user_behavior_logs WHERE user_id = ? AND action_type = 'claim_voucher'",
        (uid,),
        one=True
    )
    return int(row["c"] or 0) if row else 0


@bp.route("/list", methods=["GET"])
def list_vouchers():
    ensure_voucher_tracking_schema()
    user_id = request.args.get("user_id", "").strip()
    vouchers = query_db("SELECT * FROM vouchers WHERE code != 'WELCOME100K' ORDER BY id ASC LIMIT ?", (DISPLAY_VOUCHER_POOL_SIZE,))
    saved_codes = []
    direct_claimed_cnt = 0

    if user_id and user_id.isdigit():
        uid = int(user_id)
        rows = query_db("SELECT voucher_code FROM user_vouchers WHERE user_id = ?", (uid,))
        saved_codes = [r["voucher_code"] for r in rows]
        direct_claimed_cnt = get_direct_claimed_count(uid)

    return jsonify({
        "vouchers": vouchers,
        "saved_codes": saved_codes,
        "user_claimed_count": direct_claimed_cnt,
        "max_user_claims": MAX_INITIAL_VOUCHER_CLAIMS,
        "pool_size": len(vouchers)
    })


@bp.route("/claim", methods=["POST"])
def claim_voucher():
    ensure_voucher_tracking_schema()
    data = request.get_json() or {}
    user_id = data.get("user_id")
    code = str(data.get("voucher_code", "")).strip().upper()
    if not user_id or not str(user_id).isdigit() or not code:
        return jsonify({"error": "Vui lòng đăng nhập tài khoản để lưu mã Voucher!"}), 400

    uid = int(user_id)
    v_row = query_db("SELECT * FROM vouchers WHERE UPPER(code) = ?", (code,), one=True)
    if not v_row:
        return jsonify({"error": "Mã Voucher không tồn tại trên hệ thống!"}), 404

    existing = query_db(
        "SELECT id FROM user_vouchers WHERE user_id = ? AND UPPER(voucher_code) = ?",
        (uid, code),
        one=True
    )
    if existing:
        return jsonify({"error": f"Mã {code} đã có trong Ví Voucher của bạn rồi!"}), 400

    if int(v_row.get("used_count") or 0) >= int(v_row.get("total_limit") or 1000):
        return jsonify({"error": f"Rất tiếc, mã {code} vừa hết lượt phát hành trên trang chủ! Bạn hãy vào Vòng Quay May Mắn hoặc Nông Trại Cây Voucher để săn thêm mã khác nhé."}), 400

    direct_claimed_cnt = get_direct_claimed_count(uid)
    if direct_claimed_cnt >= MAX_INITIAL_VOUCHER_CLAIMS:
        return jsonify({
            "error": f"Bạn đã nhận đủ {MAX_INITIAL_VOUCHER_CLAIMS} mã khởi đầu miễn phí trên trang chủ! Để lấy thêm nhiều Voucher nữa, bạn hãy tham gia Vòng Quay May Mắn, Trồng Cây Voucher hoặc ghé thăm các Gian hàng nhé!",
            "redirect_game": True
        }), 400

    execute_db(
        "INSERT INTO user_vouchers (user_id, voucher_code) VALUES (?, ?)",
        (uid, v_row["code"])
    )
    execute_db(
        "UPDATE vouchers SET used_count = MIN(total_limit, COALESCE(used_count, 0) + 1) WHERE id = ?",
        (v_row["id"],)
    )
    cat_tag = infer_voucher_category(v_row["code"])
    execute_db(
        "INSERT INTO user_behavior_logs (user_id, action_type, category_tag, item_ref) VALUES (?, 'claim_voucher', ?, ?)",
        (uid, cat_tag, v_row["code"])
    )

    updated_rows = query_db("SELECT voucher_code FROM user_vouchers WHERE user_id = ?", (uid,))
    updated_saved = [r["voucher_code"] for r in updated_rows]
    new_claimed_cnt = get_direct_claimed_count(uid)

    return jsonify({
        "message": f"Đã lưu mã {v_row['code']} vào Ví Voucher! (Bạn còn {max(0, MAX_INITIAL_VOUCHER_CLAIMS - new_claimed_cnt)} lượt lấy mã khởi đầu trên trang chủ; có thể săn thêm không giới hạn tại Trồng Cây, Vòng Quay & Gian hàng)",
        "saved_codes": updated_saved,
        "user_claimed_count": new_claimed_cnt,
        "max_user_claims": MAX_INITIAL_VOUCHER_CLAIMS
    })


@bp.route("/claim-shop", methods=["POST"])
def claim_shop_voucher():
    ensure_voucher_tracking_schema()
    data = request.get_json() or {}
    user_id = data.get("user_id")
    seller_id = int(data.get("seller_id", 1))
    discount_val = float(data.get("discount_value", 30000))
    min_order_val = float(data.get("min_order_value", 100000))
    shop_name = str(data.get("shop_name", "Gian hàng")).strip()

    if not user_id or not str(user_id).isdigit():
        return jsonify({"error": "Vui lòng đăng nhập tài khoản để lưu mã Voucher của Shop!"}), 400

    uid = int(user_id)
    code = f"SHOP{seller_id}V{int(discount_val // 1000)}K"
    title = f"Voucher {shop_name} Giảm {int(discount_val):,} Xu"

    v_row = query_db("SELECT * FROM vouchers WHERE UPPER(code) = ?", (code,), one=True)
    if not v_row:
        execute_db(
            """INSERT INTO vouchers (code, title, discount_value, min_order_value, total_limit, used_count, expires_at)
               VALUES (?, ?, ?, ?, 2000, 0, '31/12/2026')""",
            (code, title, discount_val, min_order_val)
        )
        v_row = query_db("SELECT * FROM vouchers WHERE UPPER(code) = ?", (code,), one=True)

    existing = query_db(
        "SELECT id FROM user_vouchers WHERE user_id = ? AND UPPER(voucher_code) = ?",
        (uid, code),
        one=True
    )
    if existing:
        return jsonify({"error": f"Bạn đã lưu mã {code} của {shop_name} trong Ví rồi!"}), 400

    execute_db("INSERT INTO user_vouchers (user_id, voucher_code) VALUES (?, ?)", (uid, code))
    execute_db("UPDATE vouchers SET used_count = MIN(total_limit, COALESCE(used_count, 0) + 1) WHERE id = ?", (v_row["id"],))
    execute_db(
        "INSERT INTO user_behavior_logs (user_id, action_type, category_tag, item_ref) VALUES (?, 'claim_shop_voucher', 'all', ?)",
        (uid, code)
    )
    return jsonify({
        "message": f"Đã lưu mã {code} (Giảm {int(discount_val):,} Xu của {shop_name}) vào Ví Voucher của bạn!",
        "voucher_code": code
    })
