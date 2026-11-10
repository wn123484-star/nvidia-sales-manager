from flask import Blueprint, request, jsonify
from database.db_manager import query_db

bp = Blueprint("home_service", __name__)

@bp.route("/products", methods=["GET"])
def get_home_products():
    category = request.args.get("category", "").strip()
    brand = request.args.get("brand", "").strip()
    seller_id = request.args.get("seller_id", "").strip()
    q = request.args.get("q", "").strip()
    min_price = request.args.get("min_price", "").strip()
    max_price = request.args.get("max_price", "").strip()
    min_rating = request.args.get("min_rating", "").strip()
    sort_by = request.args.get("sort_by", "newest").strip()
    user_id = request.args.get("user_id", "").strip()
    viewed_raw = request.args.get("viewed_ids", "").strip()

    sql = """SELECT p.*, u.company_name, u.full_name as seller_name, u.is_mall
             FROM products p
             LEFT JOIN users u ON p.seller_id = u.id
             WHERE 1=1"""
    params = []

    if category:
        sql += " AND p.category = ?"
        params.append(category)
    if brand:
        sql += " AND UPPER(p.brand) = UPPER(?)"
        params.append(brand)
    if seller_id and seller_id.isdigit():
        sql += " AND p.seller_id = ?"
        params.append(int(seller_id))
    search_terms = [term.casefold() for term in q.split()]
    for term in search_terms:
        sql += """ AND (
            instr(UNICODE_CASEFOLD(COALESCE(p.name, '')), ?) > 0
            OR instr(UNICODE_CASEFOLD(COALESCE(p.description, '')), ?) > 0
            OR instr(UNICODE_CASEFOLD(COALESCE(p.category, '')), ?) > 0
            OR instr(UNICODE_CASEFOLD(COALESCE(p.brand, '')), ?) > 0
        )"""
        params.extend([term, term, term, term])
    if min_price and min_price.isdigit():
        sql += " AND p.price >= ?"
        params.append(float(min_price))
    if max_price and max_price.isdigit():
        sql += " AND p.price <= ?"
        params.append(float(max_price))
    if min_rating:
        try:
            sql += " AND p.rating >= ?"
            params.append(float(min_rating))
        except ValueError:
            pass

    if sort_by == "price_asc":
        sql += " ORDER BY p.price ASC"
    elif sort_by == "price_desc":
        sql += " ORDER BY p.price DESC"
    elif sort_by == "bestseller":
        sql += " ORDER BY p.sold_count DESC"
    else:
        sql += " ORDER BY p.id DESC"

    all_products = query_db(sql, params)
    flash_sale = [p for p in all_products if int(p.get("is_flash_sale") or 0) == 1]
    bestsellers = sorted(all_products, key=lambda x: int(x.get("sold_count") or 0), reverse=True)[:8]
    vouchers = query_db(
        """SELECT * FROM vouchers
           WHERE date(expires_at) >= date('now') AND used_count < total_limit
           ORDER BY id ASC LIMIT 4"""
    )
    saved_codes = []
    if user_id and user_id.isdigit():
        rows = query_db(
            "SELECT voucher_code FROM user_vouchers WHERE user_id = ?",
            (int(user_id),)
        )
        saved_codes = [row["voucher_code"] for row in rows]

    bought_products = []
    if user_id and user_id.isdigit():
        bought_products = query_db(
            """SELECT DISTINCT p.*
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               JOIN products p ON oi.product_id = p.id
               WHERE o.buyer_id = ?
               ORDER BY o.id DESC LIMIT 4""",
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
        "vouchers": vouchers,
        "saved_codes": saved_codes,
        "bought_products": bought_products,
        "viewed_products": viewed_products
    })