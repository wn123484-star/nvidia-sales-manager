from flask import Blueprint, request, jsonify
from database.db_manager import get_db

bp = Blueprint("order_service", __name__)

def get_cart_totals(conn, items):
    if not isinstance(items, list) or not items:
        return None, None, "Giỏ hàng trống"

    quantities = {}
    for item in items:
        if not isinstance(item, dict):
            return None, None, "Thông tin sản phẩm không hợp lệ"
        try:
            product_id = int(item.get("product_id"))
            quantity = int(item.get("quantity"))
        except (TypeError, ValueError):
            return None, None, "Số lượng hoặc mã sản phẩm không hợp lệ"
        if product_id <= 0 or quantity <= 0:
            return None, None, "Số lượng hoặc mã sản phẩm không hợp lệ"
        quantities[product_id] = quantities.get(product_id, 0) + quantity

    products = []
    category_totals = {}
    subtotal = 0
    for product_id, quantity in quantities.items():
        product = conn.execute(
            "SELECT id, seller_id, price, stock, category FROM products WHERE id = ?",
            (product_id,)
        ).fetchone()
        if not product:
            return None, None, f"Sản phẩm #{product_id} không tồn tại"
        if product["stock"] < quantity:
            return None, None, f"Sản phẩm #{product_id} không đủ số lượng trong kho"

        item_total = float(product["price"]) * quantity
        subtotal += item_total
        category = (product["category"] or "").casefold()
        category_totals[category] = category_totals.get(category, 0) + item_total
        products.append((product, quantity))

    return subtotal, (products, category_totals), None

def get_voucher_discount(conn, buyer_id, code, subtotal, category_totals):
    saved_voucher = conn.execute(
        """SELECT v.* FROM user_vouchers uv
           JOIN vouchers v ON v.code = uv.voucher_code
           WHERE uv.user_id = ? AND v.code = ?""",
        (buyer_id, code)
    ).fetchone()
    if not saved_voucher:
        return None, "Voucher chưa được lưu trong Ví Voucher của bạn"
    is_unexpired = conn.execute(
        "SELECT date(?) >= date('now')",
        (saved_voucher["expires_at"],)
    ).fetchone()[0]
    if not is_unexpired:
        return None, "Voucher đã hết hạn"
    if subtotal < float(saved_voucher["min_order_value"] or 0):
        return None, "Đơn hàng chưa đạt giá trị tối thiểu của voucher"

    eligible_amount = subtotal
    category = (saved_voucher["category"] or "all").casefold()
    if category != "all":
        eligible_amount = category_totals.get(category, 0)
    if eligible_amount <= 0:
        return None, "Voucher không áp dụng cho sản phẩm trong giỏ hàng"

    return min(float(saved_voucher["discount_value"]), eligible_amount), None

def parse_checkout_data(data):
    if not isinstance(data, dict):
        return None
    buyer_id = data.get("buyer_id")
    try:
        buyer_id = int(buyer_id)
    except (TypeError, ValueError):
        return None
    if buyer_id <= 0:
        return None
    return buyer_id

@bp.route("/voucher-preview", methods=["POST"])
def voucher_preview():
    data = request.get_json(silent=True)
    buyer_id = parse_checkout_data(data)
    code = data.get("voucher_code") if isinstance(data, dict) else None
    if not buyer_id or not isinstance(code, str) or not code.strip():
        return jsonify({"error": "Vui lòng cung cấp mã voucher hợp lệ"}), 400

    with get_db() as conn:
        cart_subtotal, cart_details, error = get_cart_totals(conn, data.get("items"))
        if error:
            return jsonify({"error": error}), 400
        discount, error = get_voucher_discount(
            conn, buyer_id, code.strip(), cart_subtotal, cart_details[1]
        )
        if error:
            return jsonify({"error": error}), 400

    return jsonify({
        "voucher_code": code.strip(),
        "subtotal": cart_subtotal,
        "discount_amount": discount,
        "total_amount": cart_subtotal - discount
    })

@bp.route("/checkout", methods=["POST"])
def checkout():
    data = request.get_json(silent=True)
    buyer_id = parse_checkout_data(data)
    if not buyer_id:
        return jsonify({"error": "Giỏ hàng trống hoặc chưa đăng nhập"}), 400

    customer_name = data.get("customer_name", "")
    phone = data.get("phone", "")
    shipping_address = data.get("shipping_address", "")
    payment_method = data.get("payment_method", "cod")
    voucher_code = data.get("voucher_code", "")
    if not all(isinstance(value, str) for value in (customer_name, phone, shipping_address, payment_method, voucher_code)):
        return jsonify({"error": "Thông tin thanh toán không hợp lệ"}), 400
    customer_name = customer_name.strip()
    phone = phone.strip()
    shipping_address = shipping_address.strip()
    voucher_code = voucher_code.strip()

    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        buyer = conn.execute("SELECT * FROM users WHERE id = ?", (buyer_id,)).fetchone()
        if not buyer:
            return jsonify({"error": "Tài khoản không tồn tại"}), 404

        subtotal, cart_details, error = get_cart_totals(conn, data.get("items"))
        if error:
            return jsonify({"error": error}), 400
        products, category_totals = cart_details

        discount_amount = 0
        if voucher_code:
            discount_amount, error = get_voucher_discount(
                conn, buyer_id, voucher_code, subtotal, category_totals
            )
            if error:
                return jsonify({"error": error}), 400
        total_amount = subtotal - discount_amount

        if payment_method == "wallet":
            result = conn.execute(
                """UPDATE users SET wallet_balance = wallet_balance - ?
                   WHERE id = ? AND wallet_balance >= ?""",
                (total_amount, buyer_id, total_amount)
            )
            if result.rowcount == 0:
                return jsonify({"error": "Số dư Ví Nvidia không đủ, vui lòng nạp thêm trong Cài đặt hồ sơ!"}), 400

        cursor = conn.execute(
            """INSERT INTO orders
               (buyer_id, customer_name, phone, shipping_address, payment_method,
                voucher_code, discount_amount, total_amount, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'confirmed')""",
            (buyer_id, customer_name, phone, shipping_address, payment_method,
             voucher_code, discount_amount, total_amount)
        )
        order_id = cursor.lastrowid

        for product, quantity in products:
            conn.execute(
                """UPDATE products SET stock = stock - ?, sold_count = sold_count + ?
                   WHERE id = ?""",
                (quantity, quantity, product["id"])
            )
            conn.execute(
                """INSERT INTO order_items (order_id, product_id, seller_id, quantity, unit_price)
                   VALUES (?, ?, ?, ?, ?)""",
                (order_id, product["id"], product["seller_id"], quantity, product["price"])
            )

        if voucher_code:
            conn.execute(
                "DELETE FROM user_vouchers WHERE user_id = ? AND voucher_code = ?",
                (buyer_id, voucher_code)
            )

        updated_user = conn.execute(
            """SELECT id, username, full_name, email, role, company_name, phone,
                      address, wallet_balance, avatar_url
               FROM users WHERE id = ?""",
            (buyer_id,)
        ).fetchone()
    return jsonify({
        "message": "Đặt hàng thành công",
        "order_id": order_id,
        "total_amount": total_amount,
        "discount_amount": discount_amount,
        "user": dict(updated_user)
    })