from flask import Blueprint, request, jsonify
from database.db_manager import get_db, query_db

bp = Blueprint("vouchers_service", __name__)

@bp.route("/list", methods=["GET"])
def list_vouchers():
    user_id = request.args.get("user_id", "").strip()
    wallet_view = request.args.get("view") == "wallet"

    if wallet_view:
        if not user_id.isdigit():
            return jsonify({"error": "Vui lòng đăng nhập để xem Ví Voucher", "vouchers": []}), 401
        account = query_db("SELECT id FROM users WHERE id = ?", (int(user_id),), one=True)
        if not account:
            return jsonify({"error": "Tài khoản không tồn tại", "vouchers": []}), 401
        vouchers = query_db(
            """SELECT v.*, 'active' AS status
               FROM vouchers v
               JOIN user_vouchers uv ON uv.voucher_code = v.code
               WHERE uv.user_id = ? AND date(v.expires_at) >= date('now')
               ORDER BY uv.saved_at DESC""",
            (int(user_id),)
        )
        saved_codes = [voucher["code"] for voucher in vouchers]
    else:
        vouchers = query_db(
            """SELECT *,
                      CASE
                          WHEN date(expires_at) IS NULL OR date(expires_at) < date('now') THEN 'expired'
                          WHEN used_count >= total_limit THEN 'sold_out'
                          ELSE 'active'
                      END AS status
               FROM vouchers ORDER BY id ASC"""
        )
        saved_codes = []
        if user_id and user_id.isdigit():
            rows = query_db(
                """SELECT uv.voucher_code FROM user_vouchers uv
                   JOIN users u ON u.id = uv.user_id
                   WHERE uv.user_id = ?""",
                (int(user_id),)
            )
            saved_codes = [row["voucher_code"] for row in rows]
    return jsonify({"vouchers": vouchers, "saved_codes": saved_codes})

@bp.route("/claim", methods=["POST"])
def claim_voucher():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Dữ liệu yêu cầu không hợp lệ"}), 400

    user_id = data.get("user_id")
    code = data.get("voucher_code")
    if not str(user_id or "").isdigit() or not isinstance(code, str) or not code.strip():
        return jsonify({"error": "Thiếu thông tin người dùng hoặc mã voucher"}), 400

    user_id = int(user_id)
    code = code.strip()
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        user = conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
        if not user:
            return jsonify({"error": "Tài khoản không tồn tại"}), 404

        existing = conn.execute(
            "SELECT id FROM user_vouchers WHERE user_id = ? AND voucher_code = ?",
            (user_id, code)
        ).fetchone()
        if existing:
            return jsonify({"message": f"Mã {code} đã có sẵn trong Ví Voucher của bạn!"})

        result = conn.execute(
            """UPDATE vouchers SET used_count = used_count + 1
               WHERE code = ? AND date(expires_at) >= date('now')
                 AND used_count < total_limit""",
            (code,)
        )
        if result.rowcount == 0:
            voucher = conn.execute(
                "SELECT id FROM vouchers WHERE code = ?",
                (code,)
            ).fetchone()
            if not voucher:
                return jsonify({"error": "Không tìm thấy mã voucher"}), 404
            return jsonify({"error": "Voucher đã hết hạn hoặc hết lượt sử dụng"}), 409

        conn.execute(
            "INSERT INTO user_vouchers (user_id, voucher_code) VALUES (?, ?)",
            (user_id, code)
        )
    return jsonify({"message": f"Đã lưu mã {code} vào Ví Voucher thành công!"})