from flask import Blueprint, request, jsonify
from database.db_manager import query_db, execute_db

bp = Blueprint("product_service", __name__)

@bp.route("/<int:product_id>", methods=["GET"])
def get_product_detail(product_id):
    product = query_db(
        """SELECT p.*, u.full_name as seller_name, u.company_name, u.is_mall
           FROM products p
           LEFT JOIN users u ON p.seller_id = u.id
           WHERE p.id = ?""",
        (product_id,),
        one=True
    )
    if not product:
        return jsonify({"error": "Không tìm thấy sản phẩm"}), 404

    reviews = query_db("SELECT * FROM product_reviews WHERE product_id = ? ORDER BY id DESC", (product_id,))
    product["reviews"] = reviews
    return jsonify(product)

@bp.route("/<int:product_id>", methods=["PUT"])
def update_product(product_id):
    data = request.get_json() or {}
    execute_db(
        """UPDATE products
           SET name = ?, price = ?, old_price = ?, discount_badge = ?, stock = ?,
               category = ?, is_flash_sale = ?, description = ?, image_url = ?
           WHERE id = ?""",
        (
            data.get("name"),
            float(data.get("price", 0)),
            float(data.get("old_price", 0)),
            data.get("discount_badge", ""),
            int(data.get("stock", 0)),
            data.get("category", "gpu"),
            int(data.get("is_flash_sale", 0)),
            data.get("description", ""),
            data.get("image_url", ""),
            product_id
        )
    )
    return jsonify({"message": "Cập nhật sản phẩm thành công"})

@bp.route("/<int:product_id>/reviews", methods=["POST"])
def add_product_review(product_id):
    data = request.get_json() or {}
    user_name = data.get("user_name", "Khách hàng").strip()
    rating = max(1, min(5, int(data.get("rating", 5))))
    comment = data.get("comment", "").strip()
    if not comment:
        return jsonify({"error": "Vui lòng nhập nội dung đánh giá"}), 400

    execute_db(
        "INSERT INTO product_reviews (product_id, user_name, rating, comment) VALUES (?, ?, ?, ?)",
        (product_id, user_name, rating, comment)
    )
    avg_row = query_db("SELECT AVG(rating) as avg_r FROM product_reviews WHERE product_id = ?", (product_id,), one=True)
    if avg_row and avg_row["avg_r"]:
        execute_db("UPDATE products SET rating = ? WHERE id = ?", (round(avg_row["avg_r"], 1), product_id))

    return jsonify({"message": "Đã gửi đánh giá sản phẩm!"})