from flask import Blueprint, request, jsonify
from database.db_manager import query_db, execute_db

bp = Blueprint("tracking_service", __name__)

@bp.route("/lookup", methods=["GET"])
def lookup_order_or_warranty():
    q = request.args.get("q", "").strip()
    if not q:
        orders = query_db("SELECT * FROM orders ORDER BY id DESC LIMIT 5")
    elif q.isdigit():
        orders = query_db("SELECT * FROM orders WHERE id = ? OR phone LIKE ?", (int(q), f"%{q}%"))
    else:
        orders = query_db("SELECT * FROM orders WHERE phone LIKE ? OR customer_name LIKE ?", (f"%{q}%", f"%{q}%"))

    for o in orders:
        o["items"] = query_db(
            """SELECT oi.*, p.name as product_name, p.brand
               FROM order_items oi
               LEFT JOIN products p ON oi.product_id = p.id
               WHERE oi.order_id = ?""",
            (o["id"],)
        )
    return jsonify({"orders": orders})

@bp.route("/confirm-escrow/<int:order_id>", methods=["POST"])
def confirm_order_escrow(order_id):
    order = query_db("SELECT * FROM orders WHERE id = ?", (order_id,), one=True)
    if not order:
        return jsonify({"error": "Không tìm thấy đơn hàng"}), 404

    execute_db("UPDATE orders SET status = 'completed', escrow_status = 'released' WHERE id = ?", (order_id,))
    return jsonify({"message": f"Đã xác nhận Nhận hàng thành công (Điều 13)! Hệ thống đã giải ngân dòng tiền Tạm giữ (Escrow) của Đơn #{order_id} cho Người bán."})