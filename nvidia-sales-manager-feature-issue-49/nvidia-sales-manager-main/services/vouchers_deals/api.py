from flask import Blueprint, request, jsonify
from database.db_manager import query_db, execute_db

bp = Blueprint("vouchers_service", __name__)

@bp.route("/list", methods=["GET"])
def list_vouchers():
    user_id = request.args.get("user_id", "").strip()
    vouchers = query_db("SELECT * FROM vouchers ORDER BY id ASC")
    saved_codes = []
    if user_id and user_id.isdigit():
        rows = query_db("SELECT voucher_code FROM user_vouchers WHERE user_id = ?", (int(user_id),))
        saved_codes = [r["voucher_code"] for r in rows]
    return jsonify({"vouchers": vouchers, "saved_codes": saved_codes})

@bp.route("/claim", methods=["POST"])
def claim_voucher():
    data = request.get_json() or {}
    user_id = data.get("user_id")
    code = data.get("voucher_code", "").strip()
    if not user_id or not code:
        return jsonify({"error": "Thiếu thông tin người dùng hoặc mã voucher"}), 400

    existing = query_db("SELECT id FROM user_vouchers WHERE user_id = ? AND voucher_code = ?", (user_id, code), one=True)
    if existing:
        return jsonify({"message": f"Mã {code} đã có sẵn trong Ví Voucher của bạn!"})

    execute_db("INSERT INTO user_vouchers (user_id, voucher_code) VALUES (?, ?)", (user_id, code))
    execute_db("UPDATE vouchers SET used_count = MIN(total_limit, used_count + 1) WHERE code = ?", (code,))
    return jsonify({"message": f"Đã lưu mã {code} vào Ví Voucher thành công!"})