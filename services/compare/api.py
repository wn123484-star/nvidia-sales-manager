from flask import Blueprint, request, jsonify
from database.db_manager import get_db, query_db, execute_db

bp = Blueprint("compare_service", __name__)


def ensure_compare_sql_tables():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(products)")
    p_cols = {r["name"] for r in cur.fetchall()}
    if "unit" not in p_cols:
        cur.execute("ALTER TABLE products ADD COLUMN unit TEXT DEFAULT 'Chiếc'")
    if "warranty_policy" not in p_cols:
        cur.execute("ALTER TABLE products ADD COLUMN warranty_policy TEXT DEFAULT 'Bảo hành 12 tháng tại Shop'")

    cur.execute("PRAGMA table_info(users)")
    u_cols = {r["name"] for r in cur.fetchall()}
    if "shop_tier" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN shop_tier TEXT DEFAULT 'normal'")
    if "verified_tick" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN verified_tick INTEGER DEFAULT 0")

    cur.execute(
        """CREATE TABLE IF NOT EXISTS user_favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, product_id),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )"""
    )
    cur.execute(
        """CREATE TABLE IF NOT EXISTS user_cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER DEFAULT 1,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, product_id),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )"""
    )
    conn.commit()
    conn.close()


@bp.route("/favorites", methods=["GET"])
def get_user_favorites():
    ensure_compare_sql_tables()
    user_id = request.args.get("user_id", "").strip()
    if not user_id or not user_id.isdigit():
        return jsonify({"favorite_ids": []})
    rows = query_db("SELECT product_id FROM user_favorites WHERE user_id = ? ORDER BY id DESC", (int(user_id),))
    return jsonify({"favorite_ids": [r["product_id"] for r in rows]})


@bp.route("/favorites/clear", methods=["POST"])
def clear_user_favorites():
    ensure_compare_sql_tables()
    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id")
    if user_id and str(user_id).isdigit():
        execute_db("DELETE FROM user_favorites WHERE user_id = ?", (int(user_id),))
    return jsonify({"message": "Đã xóa toàn bộ danh sách Ưa thích", "favorite_ids": []})


@bp.route("/favorites/toggle", methods=["POST"])
def toggle_user_favorite():
    ensure_compare_sql_tables()
    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id")
    product_id = data.get("product_id")
    if not user_id or not product_id:
        return jsonify({"error": "Thiếu thông tin người dùng hoặc sản phẩm"}), 400

    uid = int(user_id)
    pid = int(product_id)
    existing = query_db(
        "SELECT id FROM user_favorites WHERE user_id = ? AND product_id = ?",
        (uid, pid),
        one=True
    )
    if existing:
        execute_db("DELETE FROM user_favorites WHERE id = ?", (existing["id"],))
        is_fav = False
        msg = "Đã bỏ sản phẩm khỏi danh sách Ưa thích"
    else:
        execute_db("INSERT OR IGNORE INTO user_favorites (user_id, product_id) VALUES (?, ?)", (uid, pid))
        prod = query_db("SELECT category FROM products WHERE id = ?", (pid,), one=True)
        execute_db(
            "INSERT INTO user_behavior_logs (user_id, action_type, category_tag, item_ref) VALUES (?, 'favorite_product', ?, ?)",
            (uid, prod["category"] if prod else "gpu", str(pid))
        )
        is_fav = True
        msg = "❤️ Đã lưu vào danh sách Ưa thích (Sẵn sàng đưa vào So sánh)!"

    rows = query_db("SELECT product_id FROM user_favorites WHERE user_id = ? ORDER BY id DESC", (uid,))
    return jsonify({
        "message": msg,
        "is_favorite": is_fav,
        "favorite_ids": [r["product_id"] for r in rows]
    })


@bp.route("/cart/sync", methods=["POST"])
def sync_user_cart_to_sql():
    ensure_compare_sql_tables()
    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id")
    items = data.get("items", [])
    if not user_id or not str(user_id).isdigit():
        return jsonify({"synced": False})

    uid = int(user_id)
    execute_db("DELETE FROM user_cart_items WHERE user_id = ?", (uid,))
    for it in items:
        if isinstance(it, dict) and it.get("id"):
            execute_db(
                """INSERT OR REPLACE INTO user_cart_items (user_id, product_id, quantity, updated_at)
                   VALUES (?, ?, ?, CURRENT_TIMESTAMP)""",
                (uid, int(it["id"]), max(1, int(it.get("quantity") or 1)))
            )
    return jsonify({"synced": True, "count": len(items)})


@bp.route("/list", methods=["GET"])
def get_comparable_products():
    ensure_compare_sql_tables()
    user_id = request.args.get("user_id", "").strip()
    fav_raw = request.args.get("fav_ids", "").strip()
    cart_raw = request.args.get("cart_ids", "").strip()

    all_rows = query_db(
        """SELECT p.*,
                  COALESCE(u.company_name, u.full_name, 'Nivida Official Store') as company_name,
                  COALESCE(u.shop_tier, 'normal') as shop_tier,
                  COALESCE(u.verified_tick, 0) as verified_tick,
                  COALESCE(p.unit, 'Chiếc') as unit,
                  COALESCE(p.warranty_policy, 'Bảo hành 12 tháng tại Shop') as warranty_policy
           FROM products p
           LEFT JOIN users u ON p.seller_id = u.id
           ORDER BY p.sold_count DESC, p.price DESC"""
    )
    prod_map = {r["id"]: r for r in all_rows}

    fav_ids = [int(x) for x in fav_raw.split(",") if x.strip().isdigit()] if fav_raw else []
    cart_ids = [int(x) for x in cart_raw.split(",") if x.strip().isdigit()] if cart_raw else []

    if user_id and user_id.isdigit():
        uid = int(user_id)
        sql_favs = query_db("SELECT product_id FROM user_favorites WHERE user_id = ? ORDER BY id DESC", (uid,))
        for r in sql_favs:
            if r["product_id"] not in fav_ids:
                fav_ids.append(r["product_id"])

        sql_carts = query_db("SELECT product_id FROM user_cart_items WHERE user_id = ? ORDER BY id DESC", (uid,))
        for r in sql_carts:
            if r["product_id"] not in cart_ids:
                cart_ids.append(r["product_id"])

    favorite_products = [prod_map[i] for i in fav_ids if i in prod_map]
    cart_products = [prod_map[i] for i in cart_ids if i in prod_map]

    return jsonify({
        "favorite_products": favorite_products,
        "cart_products": cart_products,
        "all_catalog": all_rows
    })
