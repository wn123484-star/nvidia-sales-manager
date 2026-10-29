import os
import uuid
import json
from flask import Blueprint, request, jsonify
from database.db_manager import query_db, execute_db
from services.admin_dispute.api import call_groq_with_fallback

bp = Blueprint("seller_service", __name__)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PRODUCT_UPLOAD_DIR = os.path.join(BASE_DIR, "assets", "uploads", "products")

@bp.route("/list-stores", methods=["GET"])
def list_seller_stores():
    rows = query_db("SELECT id, full_name, company_name, role FROM users WHERE role IN ('seller', 'admin') ORDER BY id ASC")
    return jsonify(rows)

@bp.route("/upload-image", methods=["POST"])
def upload_product_image():
    if "file" not in request.files:
        return jsonify({"error": "Không có file"}), 400
    f = request.files["file"]
    if not f.filename:
        return jsonify({"error": "Tên file trống"}), 400

    ext = os.path.splitext(f.filename)[1].lower() or ".jpg"
    new_name = f"{uuid.uuid4().hex}{ext}"
    os.makedirs(PRODUCT_UPLOAD_DIR, exist_ok=True)
    save_path = os.path.join(PRODUCT_UPLOAD_DIR, new_name)
    f.save(save_path)

    return jsonify({"image_url": f"/assets/uploads/products/{new_name}"})

@bp.route("/products", methods=["GET", "POST"])
def handle_seller_products():
    if request.method == "GET":
        seller_id = request.args.get("seller_id")
        role = request.args.get("role", "seller")
        if not seller_id:
            return jsonify([])
        if role == "admin":
            rows = query_db("SELECT * FROM products ORDER BY id DESC")
        else:
            rows = query_db("SELECT * FROM products WHERE seller_id = ? ORDER BY id DESC", (seller_id,))
        return jsonify(rows)

    data = request.get_json() or {}
    pid = execute_db(
        """INSERT INTO products (seller_id, name, category, price, old_price, discount_badge, stock, image_url, description, is_flash_sale)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            int(data.get("seller_id")),
            data.get("name"),
            data.get("category", "gpu"),
            float(data.get("price", 0)),
            float(data.get("old_price", 0)),
            data.get("discount_badge", ""),
            int(data.get("stock", 50)),
            data.get("image_url", ""),
            data.get("description", ""),
            int(data.get("is_flash_sale", 0))
        )
    )
    return jsonify({"message": "Đã đăng sản phẩm", "product_id": pid})

@bp.route("/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):
    execute_db("DELETE FROM products WHERE id = ?", (product_id,))
    return jsonify({"message": "Đã xóa sản phẩm"})

@bp.route("/orders", methods=["GET"])
def get_seller_orders():
    seller_id = request.args.get("seller_id")
    role = request.args.get("role", "seller")
    if not seller_id:
        return jsonify([])

    if role == "admin":
        rows = query_db(
            """SELECT oi.id as item_id, oi.order_id, oi.quantity, oi.unit_price,
                      p.name as product_name, o.customer_name, o.phone, o.shipping_address, o.status, o.escrow_status, o.created_at
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               JOIN products p ON oi.product_id = p.id
               ORDER BY o.id DESC"""
        )
    else:
        rows = query_db(
            """SELECT oi.id as item_id, oi.order_id, oi.quantity, oi.unit_price,
                      p.name as product_name, o.customer_name, o.phone, o.shipping_address, o.status, o.escrow_status, o.created_at
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               JOIN products p ON oi.product_id = p.id
               WHERE oi.seller_id = ?
               ORDER BY o.id DESC""",
            (seller_id,)
        )
    return jsonify(rows)

@bp.route("/orders/<int:order_id>/status", methods=["PUT"])
def update_order_status(order_id):
    data = request.get_json() or {}
    status = data.get("status", "confirmed")
    execute_db("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    return jsonify({"message": "Đã cập nhật trạng thái đơn hàng"})

@bp.route("/ai-product-analytics", methods=["POST"])
def ai_analyze_seller_item():
    data = request.get_json() or {}
    product_id = data.get("product_id")
    seller_id = data.get("seller_id")

    if product_id:
        p = query_db("SELECT * FROM products WHERE id = ?", (product_id,), one=True)
        if not p:
            return jsonify({"error": "Không tìm thấy mặt hàng"}), 404
        disputes_cnt = query_db("SELECT COUNT(*) as c FROM disputes WHERE seller_id = ?", (p["seller_id"],), one=True)["c"]
        item_metrics = {
            "name": p["name"],
            "category": p["category"],
            "price": p["price"],
            "old_price": p["old_price"],
            "stock": p["stock"],
            "sold_count": p["sold_count"],
            "rating": p["rating"],
            "conversion_ratio": round(p["sold_count"] / max(1, p["stock"] + p["sold_count"]) * 100, 1),
            "shop_disputes": disputes_cnt
        }
    else:
        rows = query_db("SELECT name, price, stock, sold_count, rating FROM products WHERE seller_id = ?", (seller_id,))
        item_metrics = {"total_items": len(rows), "items": rows}

    sys_prompt = """Bạn là Chuyên gia Phân tích Kinh doanh Thương mại điện tử hỗ trợ Người bán (Seller AI Advisor) tại Nvidia Store.
Dựa vào dữ liệu mặt hàng (Tồn kho, Đã bán, Tỷ lệ chuyển đổi, Giá bán, Đánh giá sao), hãy phân tích chi tiết:
1. Đánh giá tốc độ tiêu thụ & rủi ro tồn đọng vốn.
2. Đề xuất mức điều chỉnh giá hoặc chương trình Flash Sale / Voucher cụ thể.
3. Gợi ý 3 điểm nhấn kỹ thuật để chủ Shop viết mô tả thu hút khách hàng hơn."""

    try:
        report = call_groq_with_fallback(sys_prompt, json.dumps(item_metrics, ensure_ascii=False), force_json=False)
        return jsonify({"report": report, "metrics": item_metrics, "api_error": None})
    except Exception as e:
        return jsonify({
            "report": "",
            "metrics": item_metrics,
            "api_error": str(e)
        }), 502