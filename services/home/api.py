from flask import Blueprint, request, jsonify
from database.db_manager import query_db

bp = Blueprint("home_service", __name__)

@bp.route("/products", methods=["GET"])
def get_home_products():
    category = request.args.get("category", "").strip()
    q = request.args.get("q", "").strip()
    user_id = request.args.get("user_id", "").strip()
    viewed_raw = request.args.get("viewed_ids", "").strip()

    sql = """SELECT p.*, u.company_name, u.full_name as seller_name
             FROM products p
             LEFT JOIN users u ON p.seller_id = u.id
             WHERE 1=1"""
    params = []

    if category:
        sql += " AND p.category = ?"
        params.append(category)
    if q:
        sql += " AND (p.name LIKE ? OR p.description LIKE ? OR p.category LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])

    sql += " ORDER BY p.id DESC"
    all_products = query_db(sql, params)
    flash_sale = [p for p in all_products if int(p.get("is_flash_sale") or 0) == 1]
    bestsellers = sorted(all_products, key=lambda x: int(x.get("sold_count") or 0), reverse=True)[:8]

    bought_products = []
    if user_id and user_id.isdigit():
        bought_products = query_db(
            """SELECT DISTINCT p.*
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               JOIN products p ON oi.product_id = p.id
               WHERE o.buyer_id = ?
               ORDER BY o.id DESC LIMIT 8""",
            (int(user_id),)
        )

    viewed_products = []
    if viewed_raw:
        valid_ids = [int(x) for x in viewed_raw.split(",") if x.strip().isdigit()]
        if valid_ids:
            placeholders = ",".join(["?"] * len(valid_ids))
            rows = query_db(f"SELECT * FROM products WHERE id IN ({placeholders})", tuple(valid_ids))
            row_map = {r["id"]: r for r in rows}
            viewed_products = [row_map[i] for i in valid_ids if i in row_map]

    return jsonify({
        "products": all_products,
        "flash_sale": flash_sale,
        "bestsellers": bestsellers,
        "bought_products": bought_products,
        "viewed_products": viewed_products
    })