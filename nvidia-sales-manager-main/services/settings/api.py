from flask import Blueprint, request, jsonify
from database.db_manager import query_db, execute_db

bp = Blueprint("settings_service", __name__)

@bp.route("/cart-version", methods=["GET"])
def get_cart_reset_version():
    row = query_db("SELECT cart_reset_version FROM ai_settings WHERE id = 1", one=True)
    return jsonify({"cart_reset_version": row["cart_reset_version"] if row else 1})

@bp.route("/admin/clear-all-carts", methods=["POST"])
def admin_clear_all_carts():
    data = request.get_json() or {}
    user_id = data.get("user_id")
    u = query_db("SELECT role FROM users WHERE id = ?", (user_id,), one=True)
    if not u or u["role"] != "admin":
        return jsonify({"error": "Chỉ Admin mới có quyền xóa giỏ hàng toàn hệ thống"}), 403

    execute_db("UPDATE ai_settings SET cart_reset_version = COALESCE(cart_reset_version, 1) + 1 WHERE id = 1")
    row = query_db("SELECT cart_reset_version FROM ai_settings WHERE id = 1", one=True)
    return jsonify({
        "message": "Đã phát lệnh xóa toàn bộ giỏ hàng cũ trên hệ thống!",
        "cart_reset_version": row["cart_reset_version"]
    })

@bp.route("/profile/<int:user_id>", methods=["GET", "PUT"])
def handle_profile(user_id):
    if request.method == "GET":
        user = query_db(
            "SELECT id, username, full_name, email, role, company_name, phone, address, wallet_balance FROM users WHERE id = ?",
            (user_id,),
            one=True
        )
        orders = query_db("SELECT * FROM orders WHERE buyer_id = ? ORDER BY id DESC", (user_id,))
        return jsonify({"user": user, "orders": orders})

    data = request.get_json() or {}
    execute_db(
        "UPDATE users SET full_name = ?, phone = ?, address = ?, company_name = ? WHERE id = ?",
        (data.get("full_name"), data.get("phone"), data.get("address"), data.get("company_name", ""), user_id)
    )
    user = query_db(
        "SELECT id, username, full_name, email, role, company_name, phone, address, wallet_balance FROM users WHERE id = ?",
        (user_id,),
        one=True
    )
    return jsonify({"message": "Đã cập nhật hồ sơ", "user": user})

@bp.route("/wallet/topup", methods=["POST"])
def topup_wallet():
    data = request.get_json() or {}
    user_id = data.get("user_id")
    amount = float(data.get("amount", 0))
    execute_db("UPDATE users SET wallet_balance = wallet_balance + ? WHERE id = ?", (amount, user_id))
    user = query_db(
        "SELECT id, username, full_name, email, role, company_name, phone, address, wallet_balance FROM users WHERE id = ?",
        (user_id,),
        one=True
    )
    return jsonify({"message": "Nạp tiền thành công", "user": user})

@bp.route("/upgrade-seller", methods=["POST"])
def upgrade_seller():
    data = request.get_json() or {}
    user_id = data.get("user_id")
    company_name = data.get("company_name", "Nvidia Partner Store").strip()
    execute_db("UPDATE users SET role = 'seller', company_name = ? WHERE id = ?", (company_name, user_id))
    user = query_db(
        "SELECT id, username, full_name, email, role, company_name, phone, address, wallet_balance FROM users WHERE id = ?",
        (user_id,),
        one=True
    )
    return jsonify({"message": "Đã nâng cấp lên tài khoản Seller", "user": user})

@bp.route("/admin/seed-json", methods=["POST"])
def admin_seed_json():
    data = request.get_json() or {}
    user_id = data.get("user_id")
    clear_existing = data.get("clear_existing", False)
    items = data.get("products", [])

    admin_user = query_db("SELECT id, role FROM users WHERE id = ?", (user_id,), one=True)
    if not admin_user or admin_user["role"] != "admin":
        return jsonify({"error": "Chỉ tài khoản Admin mới có quyền nạp dữ liệu JSON!"}), 403

    if not isinstance(items, list) or len(items) == 0:
        return jsonify({"error": "Dữ liệu JSON phải là một mảng danh sách sản phẩm"}), 400

    if clear_existing:
        execute_db("DELETE FROM products WHERE seller_id = ?", (admin_user["id"],))

    inserted = 0
    for item in items:
        if not isinstance(item, dict) or not item.get("name"):
            continue
        execute_db(
            """INSERT INTO products
               (seller_id, name, category, price, old_price, discount_badge, stock, sold_count, rating, image_url, description, is_flash_sale)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                admin_user["id"],
                str(item.get("name")).strip(),
                str(item.get("category", "gpu")).strip(),
                float(item.get("price", 0)),
                float(item.get("old_price", 0)),
                str(item.get("discount_badge", "")).strip(),
                int(item.get("stock", 100)),
                int(item.get("sold_count", 0)),
                float(item.get("rating", 4.9)),
                str(item.get("image_url", "")).strip(),
                str(item.get("description", "Sản phẩm chính hãng phân phối bởi NVIDIA Official Store.")).strip(),
                1 if item.get("is_flash_sale") else 0
            )
        )
        inserted += 1

    return jsonify({"message": f"Đã nạp thành công {inserted} sản phẩm vào SQL và Kênh Người Bán của Admin!"})