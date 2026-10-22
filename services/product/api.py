from flask import Blueprint, request, jsonify
from database.db_manager import query_db, execute_db

bp = Blueprint("product_service", __name__)

@bp.route("/<int:product_id>", methods=["GET"])
def get_product_detail(product_id):
    product = query_db(
        """SELECT p.*, u.full_name as seller_name, u.company_name
           FROM products p
           LEFT JOIN users u ON p.seller_id = u.id
           WHERE p.id = ?""",
        (product_id,),
        one=True
    )
    if not product:
        return jsonify({"error": "Không tìm thấy sản phẩm"}), 404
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