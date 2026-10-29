import os
import uuid
import json
from flask import Blueprint, request, jsonify
from database.db_manager import get_db, query_db, execute_db
from services.admin_dispute.api import call_groq_with_fallback

bp = Blueprint("seller_service", __name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PRODUCT_UPLOAD_DIR = os.path.join(BASE_DIR, "assets", "uploads", "products")


def ensure_seller_product_columns():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(products)")
    cols = {r["name"] for r in cur.fetchall()}
    if "unit" not in cols:
        cur.execute("ALTER TABLE products ADD COLUMN unit TEXT DEFAULT 'Chiếc'")
    if "target_gender" not in cols:
        cur.execute("ALTER TABLE products ADD COLUMN target_gender TEXT DEFAULT 'all'")
    if "sponsor_tag" not in cols:
        cur.execute("ALTER TABLE products ADD COLUMN sponsor_tag TEXT DEFAULT ''")
    if "warranty_policy" not in cols:
        cur.execute("ALTER TABLE products ADD COLUMN warranty_policy TEXT DEFAULT 'Bảo hành 12 tháng tại Shop'")

    cur.execute("PRAGMA table_info(users)")
    u_cols = {r["name"] for r in cur.fetchall()}
    if "shop_tier" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN shop_tier TEXT DEFAULT 'normal'")
    if "shop_theme_color" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN shop_theme_color TEXT DEFAULT 'rgb(118, 185, 0)'")
    if "shop_slogan" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN shop_slogan TEXT DEFAULT 'Gian hàng chính hãng bảo hành uy tín tại Shop'")
    if "verified_tick" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN verified_tick INTEGER DEFAULT 0")
    conn.commit()
    conn.close()


@bp.route("/list-stores", methods=["GET"])
def list_seller_stores():
    ensure_seller_product_columns()
    rows = query_db(
        """SELECT id, full_name, company_name, email, role, is_mall,
                  COALESCE(shop_tier, 'normal') as shop_tier,
                  COALESCE(shop_theme_color, 'rgb(118, 185, 0)') as shop_theme_color,
                  COALESCE(shop_slogan, '') as shop_slogan,
                  COALESCE(verified_tick, 0) as verified_tick
           FROM users
           WHERE role IN ('seller', 'admin')
           ORDER BY id ASC"""
    )
    return jsonify(rows)


@bp.route("/storefront/<int:seller_id>", methods=["GET"])
def get_public_storefront(seller_id):
    ensure_seller_product_columns()
    shop = query_db(
        """SELECT id, username, full_name, company_name, role, is_mall,
                  COALESCE(shop_tier, 'normal') as shop_tier,
                  COALESCE(shop_theme_color, 'rgb(118, 185, 0)') as shop_theme_color,
                  COALESCE(shop_slogan, 'Gian hàng phân phối chính hãng bảo hành uy tín tại Shop') as shop_slogan,
                  COALESCE(verified_tick, 0) as verified_tick,
                  created_at
           FROM users WHERE id = ?""",
        (seller_id,),
        one=True
    )
    if not shop:
        return jsonify({"error": f"Không tìm thấy Gian hàng ID={seller_id}"}), 404

    category = request.args.get("category", "").strip()
    q = request.args.get("q", "").strip()
    sort_by = request.args.get("sort_by", "bestseller").strip()

    sql = """SELECT p.*,
                    COALESCE(u.company_name, u.full_name, 'Nivida Store') as company_name,
                    COALESCE(u.shop_tier, 'normal') as shop_tier,
                    COALESCE(u.shop_theme_color, 'rgb(118, 185, 0)') as shop_theme_color,
                    COALESCE(u.verified_tick, 0) as verified_tick
             FROM products p
             LEFT JOIN users u ON p.seller_id = u.id
             WHERE p.seller_id = ?"""
    params = [seller_id]

    if category:
        sql += " AND p.category = ?"
        params.append(category)
    if q:
        sql += " AND (p.name LIKE ? OR p.description LIKE ? OR p.brand LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])

    if sort_by == "price_asc":
        sql += " ORDER BY p.price ASC"
    elif sort_by == "price_desc":
        sql += " ORDER BY p.price DESC"
    elif sort_by == "newest":
        sql += " ORDER BY p.id DESC"
    else:
        sql += " ORDER BY p.sold_count DESC, p.id DESC"

    products = query_db(sql, params)
    all_shop_products = query_db("SELECT category, sold_count, stock, rating FROM products WHERE seller_id = ?", (seller_id,))
    total_products = len(all_shop_products)
    total_sold = sum(int(p.get("sold_count") or 0) for p in all_shop_products)
    total_stock = sum(int(p.get("stock") or 0) for p in all_shop_products)
    avg_rating = round(
        sum(float(p.get("rating") or 5.0) for p in all_shop_products) / total_products, 2
    ) if total_products > 0 else 5.0
    categories = sorted(list({p["category"] for p in all_shop_products if p.get("category")}))

    other_stores = query_db(
        """SELECT id, company_name, full_name,
                  COALESCE(shop_tier, 'normal') as shop_tier,
                  COALESCE(shop_theme_color, 'rgb(118, 185, 0)') as shop_theme_color,
                  COALESCE(verified_tick, 0) as verified_tick
           FROM users
           WHERE role IN ('seller', 'admin') AND id != ?
           ORDER BY id ASC LIMIT 6""",
        (seller_id,)
    )

    return jsonify({
        "shop": shop,
        "stats": {
            "total_products": total_products,
            "total_sold": total_sold,
            "total_stock": total_stock,
            "avg_rating": avg_rating,
            "categories": categories
        },
        "products": products,
        "other_stores": other_stores
    })


@bp.route("/store-customization", methods=["GET", "PUT"])
def handle_store_customization():
    ensure_seller_product_columns()
    if request.method == "GET":
        seller_id = request.args.get("seller_id", "").strip()
        if seller_id and seller_id.isdigit():
            row = query_db(
                """SELECT id, full_name, company_name, role, is_mall,
                          COALESCE(shop_tier, 'normal') as shop_tier,
                          COALESCE(shop_theme_color, 'rgb(118, 185, 0)') as shop_theme_color,
                          COALESCE(shop_slogan, 'Gian hàng uy tín bảo hành tại Shop') as shop_slogan,
                          COALESCE(verified_tick, 0) as verified_tick
                   FROM users WHERE id = ?""",
                (int(seller_id),),
                one=True
            )
            if row:
                return jsonify(row)
        fallback = query_db(
            """SELECT id, full_name, company_name, role, is_mall,
                      COALESCE(shop_tier, 'normal') as shop_tier,
                      COALESCE(shop_theme_color, 'rgb(118, 185, 0)') as shop_theme_color,
                      COALESCE(shop_slogan, 'Gian hàng uy tín bảo hành tại Shop') as shop_slogan,
                      COALESCE(verified_tick, 0) as verified_tick
               FROM users WHERE role IN ('seller', 'admin') ORDER BY id ASC LIMIT 1""",
            one=True
        )
        if not fallback:
            return jsonify({"error": "Không tìm thấy Gian hàng nào"}), 404
        return jsonify(fallback)

    data = request.get_json() or {}
    seller_id = data.get("seller_id")
    if not seller_id or not str(seller_id).isdigit():
        return jsonify({"error": "Thiếu seller_id hợp lệ"}), 400

    target_user = query_db("SELECT id FROM users WHERE id = ?", (int(seller_id),), one=True)
    if not target_user:
        return jsonify({"error": f"Không tìm thấy Gian hàng có ID={seller_id} trong cơ sở dữ liệu"}), 404

    actual_sid = target_user["id"]
    company_name = data.get("company_name", "").strip()
    shop_tier = data.get("shop_tier", "normal").strip().lower()
    if shop_tier not in ("normal", "favorite", "mall"):
        shop_tier = "normal"
    shop_theme_color = data.get("shop_theme_color", "rgb(118, 185, 0)").strip() or "rgb(118, 185, 0)"
    shop_slogan = data.get("shop_slogan", "").strip()
    verified_tick = 1 if data.get("verified_tick") else 0
    is_mall = 1 if shop_tier == "mall" else 0

    execute_db(
        """UPDATE users
           SET company_name = COALESCE(NULLIF(?, ''), company_name),
               shop_tier = ?,
               shop_theme_color = ?,
               shop_slogan = ?,
               verified_tick = ?,
               is_mall = ?
           WHERE id = ?""",
        (company_name, shop_tier, shop_theme_color, shop_slogan, verified_tick, is_mall, actual_sid)
    )
    updated = query_db(
        """SELECT id, username, full_name, email, role, company_name, phone, address, wallet_balance,
                  shop_tier, shop_theme_color, shop_slogan, verified_tick, is_mall
           FROM users WHERE id = ?""",
        (actual_sid,),
        one=True
    )
    return jsonify({
        "message": "Đã lưu cấu hình cá nhân hóa Gian hàng & Phân hạng Shop thành công!",
        "user": updated
    })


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
    ensure_seller_product_columns()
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
    name = str(data.get("name", "")).strip()
    if not name:
        return jsonify({"error": "Tên sản phẩm không được để trống"}), 400

    req_sid = int(data.get("seller_id", 1))
    seller_row = query_db("SELECT id FROM users WHERE id = ?", (req_sid,), one=True)
    if not seller_row:
        fallback_s = query_db("SELECT id FROM users WHERE role IN ('seller', 'admin') ORDER BY id ASC LIMIT 1", one=True)
        req_sid = fallback_s["id"] if fallback_s else 1

    pid = execute_db(
        """INSERT INTO products
           (seller_id, name, category, brand, price, old_price, discount_badge, stock, image_url, description, is_flash_sale, unit, target_gender, sponsor_tag, warranty_policy)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            req_sid,
            name,
            data.get("category", "gpu"),
            data.get("brand", "NVIDIA").strip(),
            float(data.get("price", 0)),
            float(data.get("old_price", 0)),
            data.get("discount_badge", ""),
            int(data.get("stock", 50)),
            data.get("image_url", ""),
            data.get("description", ""),
            int(data.get("is_flash_sale", 0)),
            data.get("unit", "Chiếc").strip() or "Chiếc",
            data.get("target_gender", "all").strip() or "all",
            data.get("sponsor_tag", "").strip(),
            data.get("warranty_policy", "Bảo hành 12 tháng tại Shop").strip() or "Bảo hành 12 tháng tại Shop"
        )
    )
    created_prod = query_db("SELECT * FROM products WHERE id = ?", (pid,), one=True)
    return jsonify({
        "message": "Đã đăng bán sản phẩm kèm chính sách bảo hành của Shop!",
        "product_id": pid,
        "product": created_prod
    })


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
                      COALESCE(p.name, oi.product_name_snapshot, 'Sản phẩm') as product_name,
                      COALESCE(p.unit, 'Chiếc') as unit,
                      o.customer_name, o.phone, o.shipping_address, o.status, o.escrow_status, o.created_at
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               LEFT JOIN products p ON oi.product_id = p.id
               ORDER BY o.id DESC"""
        )
    else:
        rows = query_db(
            """SELECT oi.id as item_id, oi.order_id, oi.quantity, oi.unit_price,
                      COALESCE(p.name, oi.product_name_snapshot, 'Sản phẩm') as product_name,
                      COALESCE(p.unit, 'Chiếc') as unit,
                      o.customer_name, o.phone, o.shipping_address, o.status, o.escrow_status, o.created_at
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               LEFT JOIN products p ON oi.product_id = p.id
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


@bp.route("/market-trends", methods=["GET"])
def get_seller_market_trends():
    ensure_seller_product_columns()
    behavior_stats = query_db(
        """SELECT category_tag, COUNT(*) as interactions
           FROM user_behavior_logs
           WHERE category_tag IS NOT NULL AND category_tag != 'all'
           GROUP BY category_tag
           ORDER BY interactions DESC"""
    )
    voucher_stats = query_db(
        """SELECT v.code, v.title, v.discount_value, v.used_count, COUNT(uv.id) as claimed_users
           FROM vouchers v
           LEFT JOIN user_vouchers uv ON v.code = uv.voucher_code
           GROUP BY v.code
           ORDER BY claimed_users DESC, v.used_count DESC
           LIMIT 6"""
    )
    unit_breakdown = query_db(
        """SELECT COALESCE(unit, 'Chiếc') as unit, COUNT(*) as product_count, COALESCE(SUM(sold_count), 0) as total_sold, COALESCE(SUM(stock), 0) as total_stock
           FROM products
           GROUP BY COALESCE(unit, 'Chiếc')
           ORDER BY total_sold DESC"""
    )

    cat_labels = {
        "gpu": "Card đồ họa & Linh kiện PC",
        "cpu": "Vi xử lý & Bo mạch",
        "keyboard": "Bàn phím & Thiết bị gõ",
        "mouse": "Chuột máy tính",
        "headphones": "Tai nghe & Âm thanh",
        "watch": "Đồng hồ thông minh & Thiết bị sức khỏe",
        "speaker": "Loa & Thiết bị gia dụng thông minh",
        "bag": "Balo & Phụ kiện"
    }

    hot_trends = []
    for b in behavior_stats:
        c_key = b["category_tag"]
        cnt = int(b["interactions"] or 0)
        hot_trends.append({
            "category": c_key,
            "label": cat_labels.get(c_key, c_key.upper()),
            "interactions": cnt,
            "recommendation_for_shop": f"Dữ liệu SQL thực tế ghi nhận {cnt} lượt tương tác/thu hoạch Voucher ở nhóm '{cat_labels.get(c_key, c_key)}'."
        })

    return jsonify({
        "hot_trends": hot_trends,
        "voucher_demand": voucher_stats,
        "unit_breakdown": unit_breakdown
    })


@bp.route("/ai-product-analytics", methods=["POST"])
def ai_analyze_seller_item():
    ensure_seller_product_columns()
    data = request.get_json() or {}
    product_id = data.get("product_id")
    seller_id = data.get("seller_id")
    if product_id:
        p = query_db("SELECT * FROM products WHERE id = ?", (product_id,), one=True)
        if not p:
            return jsonify({"error": f"Không tìm thấy mặt hàng ID={product_id}"}), 404
        disputes_cnt = query_db("SELECT COUNT(*) as c FROM disputes WHERE seller_id = ?", (p["seller_id"],), one=True)["c"]
        item_metrics = {
            "name": p["name"],
            "category": p["category"],
            "unit": p.get("unit", "Chiếc"),
            "price": p["price"],
            "old_price": p["old_price"],
            "stock": p["stock"],
            "sold_count": p["sold_count"],
            "rating": p["rating"],
            "conversion_ratio": round(p["sold_count"] / max(1, p["stock"] + p["sold_count"]) * 100, 1),
            "shop_disputes": disputes_cnt
        }
    else:
        rows = query_db("SELECT name, price, stock, sold_count, rating, COALESCE(unit, 'Chiếc') as unit FROM products WHERE seller_id = ?", (seller_id,))
        item_metrics = {"total_items": len(rows), "items": rows}

    sys_prompt = """Bạn là Chuyên gia Phân tích Kinh doanh Thương mại điện tử tại Nivida. Dựa trên số liệu mặt hàng thực tế (Đơn vị tính Chiếc/Cái/Set/Bộ, Tồn kho, Đã bán, Tỷ lệ chuyển đổi), hãy tư vấn chiến lược tồn kho và định giá bằng Xu."""
    try:
        report = call_groq_with_fallback(sys_prompt, json.dumps(item_metrics, ensure_ascii=False), force_json=False)
        return jsonify({"report": report, "metrics": item_metrics, "api_error": None})
    except Exception:
        fallback_report = (
            f"📊 Phân tích Dữ liệu Thực tế: Mặt hàng '{item_metrics.get('name', 'Của Shop')}' (Đơn vị: {item_metrics.get('unit', 'Chiếc')}) "
            f"có tồn kho {item_metrics.get('stock', 0)}, đã bán {item_metrics.get('sold_count', 0)} (Tỷ lệ chuyển đổi {item_metrics.get('conversion_ratio', 0)}%)."
        )
        return jsonify({
            "report": fallback_report,
            "metrics": item_metrics,
            "api_error": None
        })
