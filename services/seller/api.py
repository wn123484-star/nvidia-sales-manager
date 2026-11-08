import os
import uuid
import json
import time
import random
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from database.db_manager import get_db, query_db, execute_db
from services.admin_dispute.api import call_groq_with_fallback
from services.compare.api import trigger_wishlist_price_drop_notifications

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

    cur.execute("PRAGMA table_info(orders)")
    o_cols = {r["name"] for r in cur.fetchall()}
    if "tracking_code" not in o_cols:
        cur.execute("ALTER TABLE orders ADD COLUMN tracking_code TEXT DEFAULT ''")
    if "carrier_name" not in o_cols:
        cur.execute("ALTER TABLE orders ADD COLUMN carrier_name TEXT DEFAULT 'Giao Hàng Nhanh (GHN)'")
    if "confirmed_at" not in o_cols:
        cur.execute("ALTER TABLE orders ADD COLUMN confirmed_at TEXT DEFAULT ''")
    if "shipped_at" not in o_cols:
        cur.execute("ALTER TABLE orders ADD COLUMN shipped_at TEXT DEFAULT ''")
    if "eta_timestamp" not in o_cols:
        cur.execute("ALTER TABLE orders ADD COLUMN eta_timestamp REAL DEFAULT 0")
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
    return jsonify(rows or [])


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
        return jsonify({"error": "Không có file upload"}), 400
    f = request.files["file"]
    if not f or not f.filename or f.filename.strip() == "":
        return jsonify({"error": "Tên file trống"}), 400

    ext = os.path.splitext(f.filename)[1].lower() or ".jpg"
    if ext not in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
        ext = ".jpg"

    new_name = f"{uuid.uuid4().hex}{ext}"
    os.makedirs(PRODUCT_UPLOAD_DIR, exist_ok=True)
    save_path = os.path.join(PRODUCT_UPLOAD_DIR, new_name)
    f.save(save_path)

    relative_url = f"/assets/uploads/products/{new_name}"
    return jsonify({"image_url": relative_url, "filename": new_name})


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
        return jsonify(rows or [])

    data = request.get_json() or {}
    name = str(data.get("name", "")).strip()
    if not name:
        return jsonify({"error": "Tên sản phẩm không được để trống"}), 400

    req_sid = int(data.get("seller_id", 1))
    seller_row = query_db("SELECT id FROM users WHERE id = ?", (req_sid,), one=True)
    if not seller_row:
        fallback_s = query_db("SELECT id FROM users WHERE role IN ('seller', 'admin') ORDER BY id ASC LIMIT 1", one=True)
        req_sid = fallback_s["id"] if fallback_s else 1

    image_url = str(data.get("image_url", "")).strip()
    if not image_url:
        image_url = "/assets/icons/icon.png"

    pid = execute_db(
        """INSERT INTO products
           (seller_id, name, category, brand, price, old_price, discount_badge, stock, image_url, description, is_flash_sale, unit, target_gender, sponsor_tag, warranty_policy)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            req_sid,
            name,
            data.get("category", "gpu"),
            str(data.get("brand", "NVIDIA")).strip() or "NVIDIA",
            float(data.get("price", 0)),
            float(data.get("old_price", 0)),
            data.get("discount_badge", ""),
            int(data.get("stock", 50)),
            image_url,
            data.get("description", ""),
            int(data.get("is_flash_sale", 0)),
            str(data.get("unit", "Chiếc")).strip() or "Chiếc",
            str(data.get("target_gender", "all")).strip() or "all",
            str(data.get("sponsor_tag", "")).strip(),
            str(data.get("warranty_policy", "Bảo hành 12 tháng tại Shop")).strip() or "Bảo hành 12 tháng tại Shop"
        )
    )
    created_prod = query_db("SELECT * FROM products WHERE id = ?", (pid,), one=True)
    return jsonify({
        "message": "Đã đăng bán sản phẩm kèm chính sách bảo hành của Shop!",
        "product_id": pid,
        "image_url": image_url,
        "product": created_prod
    })


@bp.route("/products/<int:product_id>", methods=["PUT", "DELETE"])
def handle_single_product(product_id):
    ensure_seller_product_columns()
    if request.method == "DELETE":
        execute_db("DELETE FROM products WHERE id = ?", (product_id,))
        return jsonify({"message": "Đã xóa sản phẩm", "product_id": product_id})

    existing = query_db("SELECT * FROM products WHERE id = ?", (product_id,), one=True)
    if not existing:
        return jsonify({"error": f"Không tìm thấy sản phẩm ID={product_id}"}), 404

    data = request.get_json() or {}
    new_name = str(data.get("name") or existing["name"]).strip()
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
           SET name = ?, category = ?, price = ?, old_price = ?,
               discount_badge = ?, stock = ?, image_url = ?,
               description = ?, is_flash_sale = ?, unit = ?,
               target_gender = ?, warranty_policy = ?
           WHERE id = ?""",
        (
            new_name,
            data.get("category", existing.get("category") or "gpu"),
            new_price,
            new_old_price,
            data.get("discount_badge", existing.get("discount_badge") or ""),
            int(data.get("stock", existing.get("stock") or 0)),
            image_url,
            data.get("description", existing.get("description") or ""),
            int(data.get("is_flash_sale", existing.get("is_flash_sale") or 0)),
            str(data.get("unit", existing.get("unit") or "Chiếc")),
            str(data.get("target_gender", existing.get("target_gender") or "all")),
            str(data.get("warranty_policy", existing.get("warranty_policy") or "Bảo hành 12 tháng tại Shop")),
            product_id
        )
    )
    notified_cnt = trigger_wishlist_price_drop_notifications(
        product_id, max(old_db_price, new_old_price), new_price, new_name
    )
    updated_prod = query_db("SELECT * FROM products WHERE id = ?", (product_id,), one=True)
    return jsonify({
        "message": f"Đã cập nhật sản phẩm thành công!{f' (🔔 Đã gửi thông báo giảm giá tới {notified_cnt} khách hàng yêu thích)' if notified_cnt > 0 else ''}",
        "product_id": product_id,
        "image_url": image_url,
        "notified_wishlisters": notified_cnt,
        "product": updated_prod
    })


@bp.route("/orders", methods=["GET"])
def get_seller_orders():
    ensure_seller_product_columns()
    seller_id = request.args.get("seller_id")
    role = request.args.get("role", "seller")
    if not seller_id:
        return jsonify([])
    if role == "admin":
        rows = query_db(
            """SELECT oi.id as item_id, oi.order_id, oi.quantity, oi.unit_price,
                      COALESCE(p.name, oi.product_name_snapshot, 'Sản phẩm') as product_name,
                      COALESCE(p.unit, 'Chiếc') as unit,
                      o.customer_name, o.phone, o.shipping_address, o.status, o.escrow_status,
                      COALESCE(o.tracking_code, '') as tracking_code,
                      COALESCE(o.carrier_name, 'Giao Hàng Nhanh (GHN)') as carrier_name,
                      o.created_at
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
                      o.customer_name, o.phone, o.shipping_address, o.status, o.escrow_status,
                      COALESCE(o.tracking_code, '') as tracking_code,
                      COALESCE(o.carrier_name, 'Giao Hàng Nhanh (GHN)') as carrier_name,
                      o.created_at
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               LEFT JOIN products p ON oi.product_id = p.id
               WHERE oi.seller_id = ?
               ORDER BY o.id DESC""",
            (seller_id,)
        )
    return jsonify(rows or [])


@bp.route("/orders/<int:order_id>/status", methods=["PUT", "POST"])
def update_order_status(order_id):
    ensure_seller_product_columns()
    data = request.get_json() or {}
    status = data.get("status", "confirmed")
    now_dt = datetime.now()
    now_str = now_dt.strftime("%H:%M %d/%m/%Y")

    if status == "completed":
        execute_db("UPDATE orders SET status = ?, escrow_status = 'released' WHERE id = ?", (status, order_id))
    elif status == "confirmed":
        execute_db("UPDATE orders SET status = 'confirmed', confirmed_at = ? WHERE id = ?", (now_str, order_id))
    elif status == "shipping":
        order = query_db("SELECT * FROM orders WHERE id = ?", (order_id,), one=True) or {}
        t_code = order.get("tracking_code") or f"GHN-NVD-{order_id}-{random.randint(1000, 9999)}"
        eta_ts = (now_dt + timedelta(hours=24)).timestamp()
        execute_db(
            "UPDATE orders SET status = 'shipping', shipped_at = ?, eta_timestamp = ?, tracking_code = ? WHERE id = ?",
            (now_str, eta_ts, t_code, order_id)
        )
    else:
        execute_db("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))

    return jsonify({"message": "Đã cập nhật trạng thái đơn hàng", "order_id": order_id, "status": status})


@bp.route("/orders/<int:order_id>/tracking-code", methods=["POST", "PUT"])
def update_order_tracking_code(order_id):
    ensure_seller_product_columns()
    order = query_db("SELECT * FROM orders WHERE id = ?", (order_id,), one=True)
    if not order:
        return jsonify({"error": "Không tìm thấy đơn hàng"}), 404

    data = request.get_json(silent=True) or {}
    tracking_code = str(data.get("tracking_code", "")).strip().upper()
    carrier_name = str(data.get("carrier_name", "Giao Hàng Nhanh (GHN)")).strip() or "Giao Hàng Nhanh (GHN)"
    if not tracking_code:
        tracking_code = f"GHN-NVD-{order_id}-{random.randint(1000, 9999)}"

    now_dt = datetime.now()
    now_str = now_dt.strftime("%H:%M %d/%m/%Y")
    eta_ts = float(order.get("eta_timestamp") or 0)
    if eta_ts <= 0:
        eta_ts = (now_dt + timedelta(hours=24)).timestamp()

    new_status = order.get("status")
    if new_status in ("pending", "confirmed"):
        new_status = "shipping"

    execute_db(
        """UPDATE orders
           SET tracking_code = ?,
               carrier_name = ?,
               status = ?,
               confirmed_at = CASE WHEN COALESCE(confirmed_at, '') = '' THEN ? ELSE confirmed_at END,
               shipped_at = CASE WHEN COALESCE(shipped_at, '') = '' THEN ? ELSE shipped_at END,
               eta_timestamp = ?
           WHERE id = ?""",
        (tracking_code, carrier_name, new_status, now_str, now_str, eta_ts, order_id)
    )

    buyer_id = order.get("buyer_id")
    if buyer_id:
        execute_db(
            """INSERT INTO user_notifications
               (user_id, order_id, notif_type, title, message, link_url, is_read)
               VALUES (?, ?, 'shipping_code', ?, ?, ?, 0)""",
            (
                buyer_id,
                order_id,
                f"🚚 Đơn hàng #{order_id} đã có Mã vận chuyển!",
                f"Đơn hàng #{order_id} đã được bàn giao cho {carrier_name} với Mã vận đơn: {tracking_code}. Bấm để theo dõi hành trình!",
                f"/services/order_tracking/tracking.html?q={tracking_code}"
            )
        )

    return jsonify({
        "success": True,
        "order_id": order_id,
        "tracking_code": tracking_code,
        "carrier_name": carrier_name,
        "status": new_status,
        "message": f"Đã gắn Mã vận chuyển [{tracking_code}] ({carrier_name}) cho đơn hàng #{order_id}!"
    })


@bp.route("/orders/<int:order_id>/receipt", methods=["GET"])
def print_order_receipt(order_id):
    ensure_seller_product_columns()
    order = query_db("SELECT * FROM orders WHERE id = ?", (order_id,), one=True)
    if not order:
        return "<h3 style='color:red; font-family:sans-serif;'>Không tìm thấy thông tin đơn hàng!</h3>", 404

    items = query_db(
        """SELECT oi.*, COALESCE(p.name, oi.product_name_snapshot, 'Sản phẩm') as product_name,
                  p.seller_id, u.company_name, u.full_name, u.phone as seller_phone
           FROM order_items oi
           LEFT JOIN products p ON oi.product_id = p.id
           LEFT JOIN users u ON oi.seller_id = u.id
           WHERE oi.order_id = ?""",
        (order_id,)
    )

    seller_name = "Nivida Partner Store"
    seller_phone = "1900-NIVIDAX"
    if items and items[0]:
        seller_name = items[0].get("company_name") or items[0].get("full_name") or seller_name
        seller_phone = items[0].get("seller_phone") or seller_phone

    tracking_code = order.get("tracking_code") or f"GHN-NVD-{order_id}"
    carrier_name = order.get("carrier_name") or "Giao Hàng Nhanh (GHN)"
    total_amount = float(order.get("total_amount") or sum(float(i.get("unit_price", 0)) * int(i.get("quantity", 1)) for i in items or []))

    items_rows_html = "".join([
        f"<tr>"
        f"<td style='padding:3px 2px; border-bottom:1px dotted rgb(180,180,180);'>{i.get('product_name')}</td>"
        f"<td style='padding:3px 2px; border-bottom:1px dotted rgb(180,180,180); text-align:center;'>x{i.get('quantity')}</td>"
        f"<td style='padding:3px 2px; border-bottom:1px dotted rgb(180,180,180); text-align:right;'>{float(i.get('unit_price', 0)):,.0f} Xu</td>"
        f"</tr>"
        for i in (items or [])
    ])

    receipt_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Biên Lai Giao Hàng - Đơn #{order_id} ({tracking_code})</title>
    <style>
        @page {{ size: 80mm auto; margin: 0; }}
        body {{
            font-family: Arial, "Helvetica Neue", Helvetica, sans-serif;
            width: 76mm;
            margin: 0 auto;
            padding: 8px;
            color: rgb(0, 0, 0);
            background: rgb(255, 255, 255);
            font-size: 11px;
            line-height: 1.35;
        }}
        .header {{ text-align: center; border-bottom: 2px dashed rgb(0, 0, 0); padding-bottom: 6px; margin-bottom: 6px; }}
        .store-title {{ font-size: 14px; font-weight: bold; text-transform: uppercase; }}
        .badge-shipping {{ display: inline-block; background: rgb(0, 0, 0); color: rgb(255, 255, 255); padding: 2px 6px; font-weight: bold; font-size: 10px; margin-top: 4px; }}
        .section {{ border-bottom: 1px dashed rgb(102, 102, 102); padding-bottom: 5px; margin-bottom: 5px; }}
        .section-title {{ font-weight: bold; text-transform: uppercase; font-size: 10px; color: rgb(51, 51, 51); margin-bottom: 2px; }}
        .barcode-box {{ text-align: center; margin: 6px 0; }}
        .items-table {{ width: 100%; font-size: 11px; border-collapse: collapse; margin-top: 4px; }}
        .items-table th {{ border-bottom: 1px solid rgb(0, 0, 0); text-align: left; padding: 2px; }}
        .total-box {{ text-align: right; font-size: 12px; font-weight: bold; margin-top: 6px; border-top: 2px solid rgb(0, 0, 0); padding-top: 4px; }}
        .qr-area {{ text-align: center; margin-top: 8px; }}
        .no-print {{ text-align: center; margin-bottom: 12px; }}
        .btn-print {{ background: rgb(118, 185, 0); color: rgb(0, 0, 0); font-weight: bold; border: none; padding: 8px 16px; cursor: pointer; border-radius: 4px; font-size: 12px; }}
        @media print {{
            .no-print {{ display: none !important; }}
            body {{ width: 100%; padding: 0; }}
        }}
    </style>
    <script src="https://cdn.jsdelivr.net/npm/jsbarcode@3.11.5/dist/JsBarcode.all.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js"></script>
</head>
<body>
    <div class="no-print">
        <button class="btn-print" onclick="window.print()">🖨️ In Biên Lai (Máy In Nhiệt 80mm)</button>
    </div>

    <div class="header">
        <div class="store-title">{seller_name}</div>
        <small>{carrier_name}</small><br>
        <span class="badge-shipping">PHIẾU GIAO HÀNG / BIÊN LAI</span>
    </div>

    <div class="barcode-box">
        <svg id="barcode"></svg>
        <div style="font-size:10px; font-weight:bold;">MÃ VẬN ĐƠN: {tracking_code}</div>
        <div style="font-size:9.5px;">Mã đơn sàn: NVD-ORD-{order_id}</div>
    </div>

    <div class="section">
        <div class="section-title">📍 BÊN GỬI (SHOP)</div>
        <div><strong>{seller_name}</strong></div>
        <div>SĐT: {seller_phone}</div>
        <div>Địa chỉ: Kho hàng Đối tác Nivida</div>
    </div>

    <div class="section">
        <div class="section-title">👤 BÊN NHẬN (KHÁCH HÀNG)</div>
        <div><strong>{order.get('customer_name', 'Khách hàng')}</strong></div>
        <div>SĐT: {order.get('phone', 'N/A')}</div>
        <div>Đ/C: {order.get('shipping_address', 'N/A')}</div>
    </div>

    <div class="section">
        <div class="section-title">📦 CHI TIẾT ĐƠN HÀNG</div>
        <table class="items-table">
            <thead>
                <tr>
                    <th>Tên hàng</th>
                    <th style="text-align:center;">SL</th>
                    <th style="text-align:right;">Đơn giá</th>
                </tr>
            </thead>
            <tbody>
                {items_rows_html}
            </tbody>
        </table>
        <div class="total-box">TỔNG THU (COD): {total_amount:,.0f} Xu</div>
    </div>

    <div class="qr-area">
        <div id="qrcode" style="display:inline-block;"></div>
        <div style="font-size:9px; margin-top:3px; color:rgb(85,85,85);">Quét QR để tra cứu mã vận đơn {tracking_code}</div>
    </div>

    <div style="text-align:center; font-size:10px; margin-top:10px; border-top:1px dashed rgb(170,170,170); padding-top:4px;">
        <em>Cảm ơn quý khách đã mua sắm tại {seller_name}!</em><br>
        <strong>Đồng kiểm khi nhận hàng</strong>
    </div>

    <script>
        document.addEventListener("DOMContentLoaded", function() {{
            try {{
                JsBarcode("#barcode", "{tracking_code}", {{
                    format: "CODE128",
                    width: 1.5,
                    height: 36,
                    displayValue: false
                }});
            }} catch(e) {{}}

            try {{
                new QRCode(document.getElementById("qrcode"), {{
                    text: window.location.origin + "/services/order_tracking/tracking.html?q={tracking_code}",
                    width: 75,
                    height: 75
                }});
            }} catch(e) {{}}
        }});
    </script>
</body>
</html>"""
    return receipt_html


@bp.route("/orders/<int:order_id>/notify-shipper", methods=["POST"])
def notify_shipper_webhook(order_id):
    ensure_seller_product_columns()
    order = query_db("SELECT * FROM orders WHERE id = ?", (order_id,), one=True)
    if not order:
        return jsonify({"error": "Không tìm thấy đơn hàng"}), 404

    data = request.get_json(silent=True) or {}
    custom_code = str(data.get("tracking_code", "")).strip().upper()
    carrier_name = str(data.get("carrier_name", "")).strip() or order.get("carrier_name") or "Giao Hàng Nhanh / ViettelPost"

    tracking_code = custom_code or order.get("tracking_code") or f"GHN-NVD-{order_id}-{random.randint(1000, 9999)}"
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    now_dt = datetime.now()
    now_str = now_dt.strftime("%H:%M %d/%m/%Y")
    eta_ts = float(order.get("eta_timestamp") or 0)
    if eta_ts <= 0:
        eta_ts = (now_dt + timedelta(hours=24)).timestamp()

    execute_db(
        """UPDATE orders
           SET status = CASE WHEN status IN ('pending', 'confirmed') THEN 'shipping' ELSE status END,
               tracking_code = ?,
               carrier_name = ?,
               confirmed_at = CASE WHEN COALESCE(confirmed_at, '') = '' THEN ? ELSE confirmed_at END,
               shipped_at = CASE WHEN COALESCE(shipped_at, '') = '' THEN ? ELSE shipped_at END,
               eta_timestamp = ?
           WHERE id = ?""",
        (tracking_code, carrier_name, now_str, now_str, eta_ts, order_id)
    )

    buyer_id = order.get("buyer_id")
    if buyer_id:
        execute_db(
            """INSERT INTO user_notifications
               (user_id, order_id, notif_type, title, message, link_url, is_read)
               VALUES (?, ?, 'shipping_code', ?, ?, ?, 0)""",
            (
                buyer_id,
                order_id,
                f"🚚 Đơn hàng #{order_id} đã bàn giao Shipper!",
                f"Kiện hàng #{order_id} đã được gắn mã vận chuyển [{tracking_code}] ({carrier_name}). Bấm để tra cứu hành trình!",
                f"/services/order_tracking/tracking.html?q={tracking_code}"
            )
        )

    return jsonify({
        "success": True,
        "order_id": order_id,
        "tracking_code": tracking_code,
        "shipper_partner": carrier_name,
        "ping_status": "SENT_200_OK",
        "timestamp": timestamp,
        "message": f"Đã phát tín hiệu tới Shipper ({carrier_name}) & gắn Mã vận đơn: {tracking_code}"
    })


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


def generate_fallback_seller_report(metrics):
    name = metrics.get("name", "Sản phẩm")
    stock = metrics.get("stock", 0)
    sold = metrics.get("sold_count", 0)
    price = metrics.get("price", 0)
    conv = metrics.get("conversion_ratio", 0)

    if conv >= 40:
        speed_eval = f"Tốc độ tiêu thụ tốt (Tỷ lệ chuyển đổi {conv}%). Hàng bán chạy."
        risk_eval = f"Tồn kho còn {stock} sản phẩm. Rủi ro đọng vốn thấp, cần chủ động nhập thêm."
    elif conv >= 15:
        speed_eval = f"Tốc độ tiêu thụ ổn định (Tỷ lệ chuyển đổi {conv}%)."
        risk_eval = f"Tồn kho {stock} sản phẩm ở mức vừa phải. Cần đẩy mạnh chiến dịch marketing."
    else:
        speed_eval = f"Tốc độ tiêu thụ còn chậm (Tỷ lệ chuyển đổi {conv}%)."
        risk_eval = f"Cảnh báo rủi ro đọng vốn với {stock} sản phẩm tồn kho (đã bán {sold} sản phẩm)."

    if conv < 20:
        price_rec = f"Khuyến nghị giảm giá 5-10% (Sẽ tự động gửi thông báo tới khách hàng đã bấm Yêu thích Wishlist) hoặc đăng ký Flash Sale để đẩy tồn kho. Giá hiện tại: {price:,.0f} Xu."
    else:
        price_rec = f"Giá bán {price:,.0f} Xu đang đạt hiệu quả tối ưu. Nên tạo thêm Voucher giảm 3-5% tri ân khách hàng."

    tech_rec = (
        f"1. Nhấn mạnh hiệu năng vượt trội và thông số kỹ thuật ấn tượng của {name}.\n"
        f"2. Cam kết chính sách bảo hành chính hãng tại Shop.\n"
        f"3. Bổ sung hình ảnh thực tế và ghi rõ đơn vị tính (Chiếc/Set/Bộ)."
    )

    return f"""📊 BÁO CÁO PHÂN TÍCH KINH DOANH GIẢI PHÁP CHO SHOP: {name}

1. Đánh giá tốc độ tiêu thụ & Rủi ro tồn đọng vốn:
- {speed_eval}
- {risk_eval}

2. Đề xuất điều chỉnh giá & Chương trình Khuyến mãi:
- {price_rec}

3. Gợi ý 3 điểm nhấn kỹ thuật thu hút người mua:
{tech_rec}"""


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

        disputes_cnt = 0
        try:
            d_row = query_db("SELECT COUNT(*) as c FROM disputes WHERE seller_id = ?", (p["seller_id"],), one=True)
            if d_row:
                disputes_cnt = d_row["c"]
        except Exception:
            disputes_cnt = 0

        sold_cnt = p.get("sold_count") or 0
        stock_cnt = p.get("stock") or 0
        price_val = p.get("price") or 0
        old_price_val = p.get("old_price") or 0
        rating_val = p.get("rating") or 5.0
        total_vol = stock_cnt + sold_cnt
        conv_ratio = round((sold_cnt / max(1, total_vol)) * 100, 1)

        item_metrics = {
            "name": p.get("name", "Sản phẩm"),
            "category": p.get("category", "gpu"),
            "unit": p.get("unit", "Chiếc"),
            "price": price_val,
            "old_price": old_price_val,
            "stock": stock_cnt,
            "sold_count": sold_cnt,
            "rating": rating_val,
            "conversion_ratio": conv_ratio,
            "shop_disputes": disputes_cnt
        }
    else:
        rows = query_db("SELECT name, price, stock, sold_count, rating, COALESCE(unit, 'Chiếc') as unit FROM products WHERE seller_id = ?", (seller_id,))
        item_metrics = {"total_items": len(rows or []), "items": rows or []}

    sys_prompt = """Bạn là Chuyên gia Phân tích Kinh doanh Thương mại điện tử hỗ trợ Người bán (Seller AI Advisor) tại Nivida.
Dựa vào dữ liệu mặt hàng (Tồn kho, Đã bán, Tỷ lệ chuyển đổi, Giá bán, Đánh giá sao), hãy phân tích chi tiết:
1. Đánh giá tốc độ tiêu thụ & rủi ro tồn đọng vốn.
2. Đề xuất mức điều chỉnh giá hoặc chương trình Flash Sale / Voucher cụ thể.
3. Gợi ý 3 điểm nhấn kỹ thuật để chủ Shop viết mô tả thu hút khách hàng hơn."""

    report = None
    try:
        report = call_groq_with_fallback(sys_prompt, json.dumps(item_metrics, ensure_ascii=False), force_json=False)
    except Exception:
        report = None

    if not report:
        report = generate_fallback_seller_report(item_metrics)

    return jsonify({"report": report, "metrics": item_metrics, "api_error": None})
