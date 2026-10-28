"""Checkout, order history and escrow for Huấn's three-file assignment.

Registered at /api/orders:
  POST /checkout: existing payload; prices come exclusively from SQL.
  GET /history?buyer_id=ID or ?seller_id=ID [&limit=20&offset=0].
  POST /confirm-escrow/<order_id> or /confirm-escrow with {"order_id": ID}.

Integration hooks keep changes inside the three permitted files: successful
existing login/register responses establish a signed Flask session, and the
existing tracking confirmation is dispatched here before its old handler.
Users already logged in through localStorage must log in again once.

Only wallet checkout reserves funds. COD is paid outside the wallet; QR remains
pending_payment until a verified payment integration exists. Legacy orders with
escrow_amount=0 require reconciliation, never payout inferred from their total.
Voucher settlement is not included.
"""
import sqlite3
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from flask import Blueprint, current_app, jsonify, request, session
from database.db_manager import DatabaseBusyError, get_order_history, query_db, run_db_transaction

bp = Blueprint("order_service", __name__)
MAX_SQLITE_ID = 2 ** 63 - 1
MAX_ITEM_QUANTITY = 2 ** 31 - 1
MAX_ORDER_AMOUNT = Decimal("999999999999.99")
MONEY_PRECISION = Decimal("0.01")
PUBLIC_USER_COLUMNS = (
    "id, username, full_name, email, role, company_name, phone, address, "
    "wallet_balance, avatar_url"
)


class OrderRequestError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


@bp.app_errorhandler(OrderRequestError)
def handle_order_request_error(error):
    return jsonify(error=str(error)), error.status


@bp.app_errorhandler(DatabaseBusyError)
def handle_database_busy(error):
    response = jsonify(error=str(error), code="database_busy")
    response.status_code = 503
    response.headers["Retry-After"] = "1"
    return response


@bp.app_errorhandler(sqlite3.DatabaseError)
def handle_order_database_error(error):
    current_app.logger.exception("Database operation failed")
    return jsonify(error="Không thể hoàn tất thao tác cơ sở dữ liệu. Vui lòng thử lại."), 500


@bp.after_app_request
def establish_order_login_session(response):
    """Trust only the response of the existing password/OTP-verified auth API."""
    if request.endpoint in ("auth_service.login", "auth_service.register") and response.status_code == 200:
        body = response.get_json(silent=True) or {}
        if isinstance(body.get("user"), dict) and body["user"].get("id"):
            session["order_user_id"] = body["user"]["id"]
    return response


@bp.before_app_request
def dispatch_existing_tracking_escrow():
    """Preserve the current UI within the three-file ownership boundary.

    The tracking module's owner can later replace this bridge with a direct
    call to confirm_order_escrow. Ownership comes from the signed session.
    """
    if request.endpoint == "tracking_service.confirm_order_escrow" and request.method == "POST":
        return confirm_order_escrow(request.view_args["order_id"])


def parse_integer(value, field, *, maximum=MAX_SQLITE_ID, minimum=1):
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise OrderRequestError(f"{field} phải là số nguyên từ {minimum} đến {maximum}.")
    if isinstance(value, str):
        value = value.strip()
        if not value.isascii() or not value.isdigit() or len(value) > 19:
            raise OrderRequestError(f"{field} không hợp lệ.")
        value = int(value)
    if not minimum <= value <= maximum:
        raise OrderRequestError(f"{field} phải nằm trong khoảng {minimum} đến {maximum}.")
    return value


def read_json_object():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise OrderRequestError("Nội dung yêu cầu phải là một đối tượng JSON hợp lệ.")
    return data


def current_order_user():
    user_id = session.get("order_user_id")
    if not user_id:
        raise OrderRequestError("Vui lòng đăng nhập lại để thực hiện thao tác với đơn hàng.", 401)
    user = query_db("SELECT id, role, is_locked FROM users WHERE id = ?", (user_id,), one=True)
    if not user:
        raise OrderRequestError("Tài khoản không còn tồn tại. Vui lòng đăng nhập lại.", 401)
    if user["is_locked"]:
        raise OrderRequestError("Tài khoản đang bị khóa.", 403)
    return user


def database_money(value):
    """Compute in Decimal; round only at the existing SQLite REAL boundary."""
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or not 0 <= amount <= MAX_ORDER_AMOUNT:
            raise OrderRequestError("Dữ liệu số tiền không hợp lệ, cần kiểm tra lại.", 409)
        return amount.quantize(MONEY_PRECISION, rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, ValueError) as error:
        if isinstance(error, OrderRequestError):
            raise
        raise OrderRequestError("Dữ liệu số tiền không hợp lệ, cần kiểm tra lại.", 409) from error


@bp.route("/checkout", methods=["POST"])
def checkout():
    data = read_json_object()
    buyer_id = parse_integer(data.get("buyer_id"), "buyer_id")
    fields = {}
    for field, max_length in (("customer_name", 120), ("phone", 30), ("shipping_address", 1000)):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > max_length:
            raise OrderRequestError(f"{field} phải là chuỗi không trống, tối đa {max_length} ký tự.")
        fields[field] = value.strip()
    payment_method = data.get("payment_method", "cod")
    if payment_method not in ("wallet", "cod", "qr"):
        raise OrderRequestError("Phương thức thanh toán không hợp lệ.")
    if data.get("voucher_code"):
        raise OrderRequestError("Checkout hiện chưa hỗ trợ áp dụng voucher.")
    items = data.get("items")
    if not isinstance(items, list) or not 1 <= len(items) <= 200:
        raise OrderRequestError("Giỏ hàng phải có từ 1 đến 200 dòng sản phẩm.")
    quantities = {}
    for item in items:
        if not isinstance(item, dict):
            raise OrderRequestError("Mỗi dòng giỏ hàng phải là một đối tượng JSON.")
        product_id = parse_integer(item.get("product_id"), "product_id")
        quantity = parse_integer(item.get("quantity"), "quantity", maximum=MAX_ITEM_QUANTITY)
        quantities[product_id] = parse_integer(
            quantities.get(product_id, 0) + quantity, "Tổng số lượng", maximum=MAX_ITEM_QUANTITY,
        )
    actor = current_order_user()
    if actor["id"] != buyer_id:
        raise OrderRequestError("Bạn chỉ được thanh toán bằng tài khoản của mình.", 403)

    def create_checkout_transaction(conn):
        # These reads MUST occur after BEGIN IMMEDIATE, including rechecking lock.
        buyer = conn.execute("SELECT * FROM users WHERE id = ?", (buyer_id,)).fetchone()
        if not buyer or buyer["is_locked"]:
            raise OrderRequestError("Tài khoản không tồn tại hoặc đang bị khóa.", 403)
        placeholders = ",".join("?" for _ in quantities)
        products = {row["id"]: row for row in conn.execute(
            f"SELECT * FROM products WHERE id IN ({placeholders})", tuple(quantities),
        )}
        total = Decimal("0.00")
        lines = []
        for product_id, quantity in quantities.items():
            product = products.get(product_id)
            if product is None:
                raise OrderRequestError(f"Sản phẩm #{product_id} không còn tồn tại.", 404)
            if product["stock"] is None or product["stock"] < quantity:
                raise OrderRequestError(f"Sản phẩm #{product_id} không đủ tồn kho.", 409)
            price = database_money(product["price"])
            if price <= 0:
                raise OrderRequestError(f"Giá sản phẩm #{product_id} chưa hợp lệ.", 409)
            total += price * quantity
            lines.append((product, quantity, price))
        total = database_money(total)
        if payment_method == "wallet":
            if database_money(buyer["wallet_balance"]) < total:
                raise OrderRequestError("Số dư Ví Nvidia không đủ, vui lòng nạp thêm trong Cài đặt hồ sơ!")
            updated = conn.execute(
                "UPDATE users SET wallet_balance = ROUND(wallet_balance - ?, 2) WHERE id = ? AND wallet_balance >= ?",
                (float(total), buyer_id, float(total)),
            )
            if updated.rowcount != 1:
                raise OrderRequestError("Số dư Ví Nvidia không đủ.")
        escrow_status = {"wallet": "holding", "cod": "not_applicable", "qr": "pending_payment"}[payment_method]
        escrow_amount = total if payment_method == "wallet" else Decimal("0.00")
        order_id = conn.execute(
            """INSERT INTO orders
               (buyer_id, customer_name, phone, shipping_address, payment_method,
                total_amount, escrow_status, escrow_amount, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'confirmed')""",
            (buyer_id, fields["customer_name"], fields["phone"], fields["shipping_address"],
             payment_method, float(total), escrow_status, float(escrow_amount)),
        ).lastrowid
        for product, quantity, price in lines:
            updated = conn.execute(
                """UPDATE products SET stock = stock - ?, sold_count = COALESCE(sold_count, 0) + ?
                   WHERE id = ? AND stock >= ?""",
                (quantity, quantity, product["id"], quantity),
            )
            if updated.rowcount != 1:
                raise OrderRequestError(f"Sản phẩm #{product['id']} không đủ tồn kho.", 409)
            conn.execute(
                """INSERT INTO order_items
                   (order_id, product_id, seller_id, quantity, unit_price, product_name, product_brand)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (order_id, product["id"], product["seller_id"], quantity, float(price),
                 product["name"], product["brand"] or ""),
            )
        user = dict(conn.execute(f"SELECT {PUBLIC_USER_COLUMNS} FROM users WHERE id = ?", (buyer_id,)).fetchone())
        return dict(message="Đặt hàng thành công", order_id=order_id, user=user,
                    total_amount=float(total), escrow_status=escrow_status)

    return jsonify(run_db_transaction(create_checkout_transaction))


@bp.route("/history", methods=["GET"])
def order_history():
    buyer_id = request.args.get("buyer_id")
    seller_id = request.args.get("seller_id")
    if (buyer_id is None) == (seller_id is None):
        raise OrderRequestError("Cung cấp đúng một trong buyer_id hoặc seller_id.")
    user_id = parse_integer(seller_id if seller_id is not None else buyer_id, "user_id")
    limit = parse_integer(request.args.get("limit", "20"), "limit", maximum=100)
    offset = parse_integer(request.args.get("offset", "0"), "offset", minimum=0)
    actor = current_order_user()
    if actor["id"] != user_id:
        raise OrderRequestError("Bạn chỉ được xem lịch sử đơn hàng của mình.", 403)
    if seller_id is not None and actor["role"] not in ("seller", "admin"):
        raise OrderRequestError("Tài khoản không có quyền Người bán.", 403)
    return jsonify(get_order_history(user_id, seller=seller_id is not None, limit=limit, offset=offset))


@bp.route("/confirm-escrow", methods=["POST"])
@bp.route("/confirm-escrow/<int:order_id>", methods=["POST"])
def confirm_order_escrow(order_id=None):
    if order_id is None:
        order_id = read_json_object().get("order_id")
    order_id = parse_integer(order_id, "order_id")
    actor = current_order_user()

    def release_escrow_transaction(conn):
        buyer = conn.execute("SELECT is_locked FROM users WHERE id = ?", (actor["id"],)).fetchone()
        if not buyer or buyer["is_locked"]:
            raise OrderRequestError("Tài khoản không tồn tại hoặc đang bị khóa.", 403)
        order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if not order:
            raise OrderRequestError("Không tìm thấy đơn hàng.", 404)
        if order["buyer_id"] != actor["id"]:
            raise OrderRequestError("Chỉ người mua của đơn hàng được xác nhận nhận hàng.", 403)
        if order["status"] in ("cancelled", "canceled", "refunded"):
            raise OrderRequestError("Không thể giải ngân đơn hàng đã hủy hoặc hoàn tiền.", 409)
        # A lost HTTP response/repeated click must never credit a seller twice.
        if order["escrow_status"] == "released":
            return dict(message="Đơn hàng đã được giải ngân trước đó.", order_id=order_id, already_released=True)
        dispute = conn.execute(
            "SELECT 1 FROM disputes WHERE order_id = ? AND COALESCE(status, '') != 'rejected' LIMIT 1",
            (order_id,),
        ).fetchone()
        if dispute:
            raise OrderRequestError("Đơn hàng có tranh chấp chưa được bác bỏ; chưa thể giải ngân.", 409)
        if order["payment_method"] == "cod" and order["escrow_status"] == "not_applicable":
            conn.execute("UPDATE orders SET status = 'completed' WHERE id = ?", (order_id,))
            return dict(message="Đã xác nhận nhận hàng COD; không phát sinh giải ngân Ví Nvidia.", order_id=order_id)
        if order["payment_method"] != "wallet" or order["escrow_status"] != "holding":
            raise OrderRequestError("Đơn hàng chưa có khoản tiền tạm giữ đã được xác thực.", 409)
        reserved = database_money(order["escrow_amount"])
        if reserved <= 0 or reserved != database_money(order["total_amount"]) or database_money(order["discount_amount"]) != 0:
            raise OrderRequestError("Khoản tạm giữ không khớp đơn hàng; cần đối soát trước khi giải ngân.", 409)
        # Group by the seller recorded at purchase, not the current product owner.
        lines = conn.execute(
            "SELECT seller_id, quantity, unit_price FROM order_items WHERE order_id = ? ORDER BY id",
            (order_id,),
        ).fetchall()
        payouts = {}
        for line in lines:
            quantity = parse_integer(line["quantity"], "Số lượng đã mua", maximum=MAX_ITEM_QUANTITY)
            amount = database_money(line["unit_price"]) * quantity
            payouts[line["seller_id"]] = payouts.get(line["seller_id"], Decimal("0.00")) + amount
        if not payouts or sum(payouts.values()) != reserved:
            raise OrderRequestError("Chi tiết đơn hàng không khớp tiền tạm giữ; cần đối soát.", 409)
        for seller_id, amount in payouts.items():
            seller = conn.execute("SELECT wallet_balance FROM users WHERE id = ?", (seller_id,)).fetchone()
            if not seller:
                raise OrderRequestError("Không tìm thấy ví người bán; chưa thể giải ngân.", 409)
            database_money(database_money(seller["wallet_balance"]) + amount)
            conn.execute(
                "UPDATE users SET wallet_balance = ROUND(wallet_balance + ?, 2) WHERE id = ?",
                (float(amount), seller_id),
            )
        updated = conn.execute(
            """UPDATE orders SET status = 'completed', escrow_status = 'released',
                      escrow_released_at = CURRENT_TIMESTAMP
               WHERE id = ? AND escrow_status = 'holding'""",
            (order_id,),
        )
        if updated.rowcount != 1:
            raise OrderRequestError("Trạng thái tạm giữ đã thay đổi; vui lòng kiểm tra lại.", 409)
        return dict(message=f"Đã xác nhận nhận hàng và giải ngân đơn #{order_id} cho người bán.",
                    order_id=order_id, released_amount=float(reserved), already_released=False)

    return jsonify(run_db_transaction(release_escrow_transaction))
