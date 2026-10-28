from flask import Blueprint, request, jsonify
from database.db_manager import query_db, execute_db

bp = Blueprint("order_service", __name__)

@bp.route("/checkout", methods=["POST"])
def checkout():
    data = request.get_json() or {}
    buyer_id = data.get("buyer_id")
    customer_name = data.get("customer_name", "").strip()
    phone = data.get("phone", "").strip()
    shipping_address = data.get("shipping_address", "").strip()
    payment_method = data.get("payment_method", "cod")
    items = data.get("items", [])

    if not buyer_id or not items:
        return jsonify({"error": "Giỏ hàng trống hoặc chưa đăng nhập"}), 400

    buyer = query_db("SELECT * FROM users WHERE id = ?", (buyer_id,), one=True)
    if not buyer:
        return jsonify({"error": "Tài khoản không tồn tại"}), 404

    total_amount = sum(float(i["price"]) * int(i["quantity"]) for i in items)

    if payment_method == "wallet":
        if float(buyer["wallet_balance"]) < total_amount:
            return jsonify({"error": "Số dư Ví Nvidia không đủ, vui lòng nạp thêm trong Cài đặt hồ sơ!"}), 400
        execute_db(
            "UPDATE users SET wallet_balance = wallet_balance - ? WHERE id = ?",
            (total_amount, buyer_id)
        )

    order_id = execute_db(
        """INSERT INTO orders (buyer_id, customer_name, phone, shipping_address, payment_method, total_amount, status)
           VALUES (?, ?, ?, ?, ?, ?, 'confirmed')""",
        (buyer_id, customer_name, phone, shipping_address, payment_method, total_amount)
    )

    for item in items:
        prod = query_db("SELECT seller_id FROM products WHERE id = ?", (item["product_id"],), one=True)
        seller_id = prod["seller_id"] if prod else 1
        qty = int(item["quantity"])
        execute_db(
            """INSERT INTO order_items (order_id, product_id, seller_id, quantity, unit_price)
               VALUES (?, ?, ?, ?, ?)""",
            (order_id, item["product_id"], seller_id, qty, float(item["price"]))
        )
        execute_db(
            "UPDATE products SET stock = MAX(0, stock - ?), sold_count = sold_count + ? WHERE id = ?",
            (qty, qty, item["product_id"])
        )

    updated_user = query_db(
        "SELECT id, username, full_name, email, role, company_name, phone, address, wallet_balance, avatar_url FROM users WHERE id = ?",
        (buyer_id,),
        one=True
    )
    return jsonify({"message": "Đặt hàng thành công", "order_id": order_id, "user": updated_user})