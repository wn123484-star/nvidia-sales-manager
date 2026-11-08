from flask import Blueprint, request, jsonify
from database.db_manager import get_db, query_db, execute_db
from services.compare.api import trigger_wishlist_price_drop_notifications

bp = Blueprint("product_service", __name__)


def ensure_product_detail_schema():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(products)")
    p_cols = {r["name"] for r in cur.fetchall()}
    if "unit" not in p_cols:
        cur.execute("ALTER TABLE products ADD COLUMN unit TEXT DEFAULT 'Chiếc'")
    if "target_gender" not in p_cols:
        cur.execute("ALTER TABLE products ADD COLUMN target_gender TEXT DEFAULT 'all'")
    if "sponsor_tag" not in p_cols:
        cur.execute("ALTER TABLE products ADD COLUMN sponsor_tag TEXT DEFAULT ''")
    if "warranty_policy" not in p_cols:
        cur.execute("ALTER TABLE products ADD COLUMN warranty_policy TEXT DEFAULT 'Bảo hành 12 tháng tại Shop'")

    cur.execute("PRAGMA table_info(users)")
    u_cols = {r["name"] for r in cur.fetchall()}
    if "shop_tier" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN shop_tier TEXT DEFAULT 'normal'")
    if "shop_theme_color" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN shop_theme_color TEXT DEFAULT 'rgb(118, 185, 0)'")
    if "shop_slogan" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN shop_slogan TEXT DEFAULT ''")
    if "verified_tick" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN verified_tick INTEGER DEFAULT 0")

    cur.execute(
        """CREATE TABLE IF NOT EXISTS user_behavior_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action_type TEXT,
            category_tag TEXT,
            item_ref TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    conn.commit()
    conn.close()


@bp.route("/<int:product_id>", methods=["GET"])
def get_product_detail(product_id):
    ensure_product_detail_schema()
    product = query_db(
        """SELECT p.*,
                  COALESCE(u.full_name, 'Đối tác Nivida') as seller_name,
                  COALESCE(u.company_name, u.full_name, 'Nivida Official Store') as company_name,
                  COALESCE(u.is_mall, 0) as is_mall,
                  COALESCE(u.shop_tier, 'normal') as shop_tier,
                  COALESCE(u.shop_theme_color, 'rgb(118, 185, 0)') as shop_theme_color,
                  COALESCE(u.shop_slogan, 'Gian hàng chính hãng bảo hành uy tín tại Shop') as shop_slogan,
                  COALESCE(u.verified_tick, 0) as verified_tick
           FROM products p
           LEFT JOIN users u ON p.seller_id = u.id
           WHERE p.id = ?""",
        (product_id,),
        one=True
    )
    if not product:
        return jsonify({"error": f"Không tìm thấy sản phẩm ID={product_id} trong cơ sở dữ liệu"}), 404

    user_id = request.args.get("user_id", "").strip()
    if user_id and user_id.isdigit():
        execute_db(
            "INSERT INTO user_behavior_logs (user_id, action_type, category_tag, item_ref) VALUES (?, 'view_product', ?, ?)",
            (int(user_id), product.get("category", "gpu"), str(product_id))
        )

    reviews = query_db(
        "SELECT * FROM product_reviews WHERE product_id = ? ORDER BY id DESC",
        (product_id,)
    )
    related_shop_products = query_db(
        """SELECT id, name, price, old_price, category, brand, rating, sold_count, stock, image_url,
                  COALESCE(unit, 'Chiếc') as unit, discount_badge,
                  COALESCE(warranty_policy, 'Bảo hành 12 tháng tại Shop') as warranty_policy
           FROM products
           WHERE seller_id = ? AND id != ?
           ORDER BY sold_count DESC LIMIT 4""",
        (product.get("seller_id") or 1, product_id)
    )
    product["reviews"] = reviews
    product["related_shop_products"] = related_shop_products
    return jsonify(product)


@bp.route("/<int:product_id>", methods=["PUT"])
def update_product(product_id):
    ensure_product_detail_schema()
    existing = query_db("SELECT * FROM products WHERE id = ?", (product_id,), one=True)
    if not existing:
        return jsonify({"error": f"Không tìm thấy sản phẩm ID={product_id} để cập nhật"}), 404

    data = request.get_json() or {}
    new_name = str(data.get("name") or existing["name"]).strip()
    if not new_name:
        return jsonify({"error": "Tên sản phẩm không được để trống"}), 400

    old_db_price = float(existing.get("price") or 0)
    new_price = float(data.get("price", old_db_price))
    new_old_price = float(data.get("old_price", existing.get("old_price") or 0))
    if new_price < old_db_price and new_old_price <= new_price:
        new_old_price = old_db_price

    image_url = str(data.get("image_url", "")).strip()
    if not image_url:
        image_url = existing.get("image_url") or "/assets/icons/icon.png"

    execute_db(
        """UPDATE products
           SET name = ?, price = ?, old_price = ?, discount_badge = ?, stock = ?,
               category = ?, unit = ?, target_gender = ?, warranty_policy = ?, is_flash_sale = ?, description = ?, image_url = ?
           WHERE id = ?""",
        (
            new_name,
            new_price,
            new_old_price,
            str(data.get("discount_badge", existing.get("discount_badge") or "")),
            int(data.get("stock", existing.get("stock") or 0)),
            str(data.get("category", existing.get("category") or "gpu")),
            str(data.get("unit", existing.get("unit") or "Chiếc")),
            str(data.get("target_gender", existing.get("target_gender") or "all")),
            str(data.get("warranty_policy", existing.get("warranty_policy") or "Bảo hành 12 tháng tại Shop")),
            int(data.get("is_flash_sale", existing.get("is_flash_sale") or 0)),
            str(data.get("description", existing.get("description") or "")),
            image_url,
            product_id
        )
    )
    notified_cnt = trigger_wishlist_price_drop_notifications(
        product_id, max(old_db_price, new_old_price), new_price, new_name
    )
    updated_prod = query_db("SELECT * FROM products WHERE id = ?", (product_id,), one=True)
    return jsonify({
        "message": f"Cập nhật sản phẩm thành công!{f' (Đã gửi {notified_cnt} thông báo giảm giá Wishlist)' if notified_cnt > 0 else ''}",
        "notified_wishlisters": notified_cnt,
        "product": updated_prod
    })


@bp.route("/<int:product_id>/reviews", methods=["POST"])
def add_product_review(product_id):
    ensure_product_detail_schema()
    existing = query_db("SELECT id FROM products WHERE id = ?", (product_id,), one=True)
    if not existing:
        return jsonify({"error": f"Không tìm thấy sản phẩm ID={product_id} để đánh giá"}), 404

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
    avg_row = query_db("SELECT AVG(rating) as avg_r, COUNT(*) as cnt FROM product_reviews WHERE product_id = ?", (product_id,), one=True)
    new_rating = round(avg_row["avg_r"], 1) if (avg_row and avg_row["avg_r"]) else float(rating)
    execute_db("UPDATE products SET rating = ? WHERE id = ?", (new_rating, product_id))
    return jsonify({
        "message": "Đã gửi đánh giá sản phẩm!",
        "new_rating": new_rating,
        "total_reviews": avg_row["cnt"] if avg_row else 1
    })
