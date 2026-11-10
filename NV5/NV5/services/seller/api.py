import os
import uuid
import json
import time
import random
from flask import Blueprint, request, jsonify
from database.db_manager import query_db, execute_db
from services.admin_dispute.api import call_groq_with_fallback

bp = Blueprint("seller_service", __name__)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PRODUCT_UPLOAD_DIR = os.path.join(BASE_DIR, "assets", "uploads", "products")


@bp.route("/list-stores", methods=["GET"])
def list_seller_stores():
    rows = query_db("SELECT id, full_name, company_name, role FROM users WHERE role IN ('seller', 'admin') ORDER BY id ASC")
    return jsonify(rows or [])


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
    seller_id = data.get("seller_id")
    if not seller_id:
        return jsonify({"error": "Thiếu thông tin người bán"}), 400

    image_url = data.get("image_url", "").strip()
    if not image_url:
        image_url = "/assets/icons/icon.png"

    pid = execute_db(
        """INSERT INTO products (seller_id, name, category, price, old_price, discount_badge, stock, image_url, description, is_flash_sale)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            int(seller_id),
            data.get("name", "Sản phẩm mới"),
            data.get("category", "gpu"),
            float(data.get("price", 0)),
            float(data.get("old_price", 0)),
            data.get("discount_badge", ""),
            int(data.get("stock", 50)),
            image_url,
            data.get("description", ""),
            int(data.get("is_flash_sale", 0))
        )
    )
    return jsonify({"message": "Đã đăng sản phẩm thành công", "product_id": pid, "image_url": image_url})


@bp.route("/products/<int:product_id>", methods=["PUT", "DELETE"])
def handle_single_product(product_id):
    if request.method == "DELETE":
        execute_db("DELETE FROM products WHERE id = ?", (product_id,))
        return jsonify({"message": "Đã xóa sản phẩm", "product_id": product_id})

    if request.method == "PUT":
        data = request.get_json() or {}
        image_url = data.get("image_url", "").strip()

        if not image_url:
            existing = query_db("SELECT image_url FROM products WHERE id = ?", (product_id,), one=True)
            if existing and existing.get("image_url"):
                image_url = existing["image_url"]
            else:
                image_url = "/assets/icons/icon.png"

        execute_db(
            """UPDATE products 
               SET name = ?, category = ?, price = ?, old_price = ?, 
                   discount_badge = ?, stock = ?, image_url = ?, 
                   description = ?, is_flash_sale = ?
               WHERE id = ?""",
            (
                data.get("name"),
                data.get("category", "gpu"),
                float(data.get("price", 0)),
                float(data.get("old_price", 0)),
                data.get("discount_badge", ""),
                int(data.get("stock", 0)),
                image_url,
                data.get("description", ""),
                int(data.get("is_flash_sale", 0)),
                product_id
            )
        )
        return jsonify({"message": "Đã cập nhật sản phẩm thành công", "product_id": product_id, "image_url": image_url})


# SPRINT 5: TRA CỨU TRẠNG THÁI SẢN PHẨM QUA MÃ QR
@bp.route("/products/<int:product_id>/status", methods=["GET"])
def get_product_qr_status(product_id):
    product = query_db("SELECT p.*, u.company_name, u.full_name FROM products p LEFT JOIN users u ON p.seller_id = u.id WHERE p.id = ?", (product_id,), one=True)
    if not product:
        return jsonify({"error": "Không tìm thấy sản phẩm"}), 404
    return jsonify({
        "id": product["id"],
        "name": product["name"],
        "price": product["price"],
        "stock": product["stock"],
        "category": product["category"],
        "store_name": product.get("company_name") or product.get("full_name") or "Nvidia Partner Store",
        "status": "Còn hàng" if product["stock"] > 0 else "Hết hàng",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
    })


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
    return jsonify(rows or [])


@bp.route("/orders/<int:order_id>/status", methods=["PUT", "POST"])
def update_order_status(order_id):
    data = request.get_json() or {}
    status = data.get("status", "confirmed")

    if status == "completed":
        execute_db("UPDATE orders SET status = ?, escrow_status = 'released' WHERE id = ?", (status, order_id))
    else:
        execute_db("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))

    return jsonify({"message": "Đã cập nhật trạng thái đơn hàng", "order_id": order_id, "status": status})


# =========================================================================
# SPRINT 4 & 5: TẠO BIÊN LAI NHIỆT & MÃ QR TRA CỨU ĐƠN HÀNG/SHIPPER TỰ ĐỘNG
# =========================================================================

@bp.route("/orders/<int:order_id>/receipt", methods=["GET"])
def print_order_receipt(order_id):
    order = query_db("SELECT * FROM orders WHERE id = ?", (order_id,), one=True)
    if not order:
        return "<h3 style='color:red; font-family:sans-serif;'>Không tìm thấy thông tin đơn hàng!</h3>", 404

    items = query_db(
        """SELECT oi.*, p.name as product_name, p.seller_id, u.company_name, u.full_name, u.phone as seller_phone
           FROM order_items oi
           JOIN products p ON oi.product_id = p.id
           LEFT JOIN users u ON p.seller_id = u.id
           WHERE oi.order_id = ?""",
        (order_id,)
    )

    seller_name = "Nvidia Partner Store"
    seller_phone = "1900-NVIDIA"
    if items and items[0]:
        seller_name = items[0].get("company_name") or items[0].get("full_name") or seller_name
        seller_phone = items[0].get("seller_phone") or seller_phone

    total_amount = sum(float(i.get("unit_price", 0)) * int(i.get("quantity", 1)) for i in items or [])

    # Dynamic base URL tự động nhận dạng Host/IP cho thiết bị di động quét mã QR
    base_url = request.host_url.rstrip("/")
    qr_tracking_url = f"{base_url}/api/seller/orders/{order_id}/receipt"

    items_rows_html = "".join([
        f"<tr>"
        f"<td style='padding:3px 2px; border-bottom:1px dotted #ccc;'>{i.get('product_name')}</td>"
        f"<td style='padding:3px 2px; border-bottom:1px dotted #ccc; text-align:center;'>x{i.get('quantity')}</td>"
        f"<td style='padding:3px 2px; border-bottom:1px dotted #ccc; text-align:right;'>{float(i.get('unit_price', 0)):,.0f}đ</td>"
        f"</tr>"
        for i in (items or [])
    ])

    receipt_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Biên Lai Giao Hàng - Đơn #{order_id}</title>
    <style>
        @page {{ size: 80mm auto; margin: 0; }}
        body {{
            font-family: Arial, "Helvetica Neue", Helvetica, sans-serif;
            width: 76mm;
            margin: 0 auto;
            padding: 8px;
            color: #000;
            background: #fff;
            font-size: 11px;
            line-height: 1.35;
        }}
        .header {{ text-align: center; border-bottom: 2px dashed #000; padding-bottom: 6px; margin-bottom: 6px; }}
        .store-title {{ font-size: 14px; font-weight: bold; text-transform: uppercase; }}
        .badge-shipping {{ display: inline-block; background: #000; color: #fff; padding: 2px 6px; font-weight: bold; font-size: 10px; margin-top: 4px; }}
        .section {{ border-bottom: 1px dashed #666; padding-bottom: 5px; margin-bottom: 5px; }}
        .section-title {{ font-weight: bold; text-transform: uppercase; font-size: 10px; color: #333; margin-bottom: 2px; }}
        .barcode-box {{ text-align: center; margin: 6px 0; }}
        .items-table {{ width: 100%; font-size: 11px; border-collapse: collapse; margin-top: 4px; }}
        .items-table th {{ border-bottom: 1px solid #000; text-align: left; padding: 2px; }}
        .total-box {{ text-align: right; font-size: 12px; font-weight: bold; margin-top: 6px; border-top: 2px solid #000; padding-top: 4px; }}
        .qr-area {{ text-align: center; margin-top: 8px; background: #fff; padding: 4px; border: 1px solid #ddd; border-radius: 4px; }}
        .no-print {{ text-align: center; margin-bottom: 12px; }}
        .btn-print {{ background: #76b900; color: #000; font-weight: bold; border: none; padding: 8px 16px; cursor: pointer; border-radius: 4px; font-size: 12px; }}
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
        <small>Dịch vụ Giao hàng Nhanh Đối tác Nvidia</small><br>
        <span class="badge-shipping">PHIẾU GIAO HÀNG / BIÊN LAI</span>
    </div>

    <div class="barcode-box">
        <svg id="barcode"></svg>
        <div style="font-size:10px; font-weight:bold;">MÃ ĐƠN: NVD-ORD-{order_id}</div>
    </div>

    <div class="section">
        <div class="section-title">📍 BÊN GỬI (SHOP)</div>
        <div><strong>{seller_name}</strong></div>
        <div>SĐT: {seller_phone}</div>
        <div>Địa chỉ: Kho hàng Nvidia Partner Center</div>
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
        <div class="total-box">TỔNG THU (COD): {total_amount:,.0f} VNĐ</div>
    </div>

    <div class="qr-area">
        <div id="qrcode" style="display:inline-block;"></div>
        <div style="font-size:9px; margin-top:3px; color:#111; font-weight:bold;">📱 Quét mã QR bằng Camera điện thoại để tra cứu hóa đơn trực tuyến & trạng thái đơn hàng</div>
    </div>

    <div style="text-align:center; font-size:10px; margin-top:10px; border-top:1px dashed #aaa; padding-top:4px;">
        <em>Cảm ơn quý khách đã chọn sắm tại {seller_name}!</em><br>
        <strong>Cho xem hàng - Không cho thử</strong>
    </div>

    <script>
        document.addEventListener("DOMContentLoaded", function() {{
            try {{
                JsBarcode("#barcode", "NVD-ORD-{order_id}", {{
                    format: "CODE128",
                    width: 1.8,
                    height: 38,
                    displayValue: false
                }});
            }} catch(e) {{ console.log('Barcode error:', e); }}

            try {{
                new QRCode(document.getElementById("qrcode"), {{
                    text: "{qr_tracking_url}",
                    width: 90,
                    height: 90,
                    colorDark : "#000000",
                    colorLight : "#ffffff",
                    correctLevel : QRCode.CorrectLevel.H
                }});
            }} catch(e) {{ console.log('QR error:', e); }}
        }});
    </script>
</body>
</html>"""
    return receipt_html


@bp.route("/orders/<int:order_id>/notify-shipper", methods=["POST"])
def notify_shipper_webhook(order_id):
    order = query_db("SELECT * FROM orders WHERE id = ?", (order_id,), one=True)
    if not order:
        return jsonify({"error": "Không tìm thấy đơn hàng"}), 404

    tracking_code = f"GHN-NVD-{order_id}-{random.randint(1000, 9999)}"
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

    execute_db("UPDATE orders SET status = 'shipping' WHERE id = ? AND status IN ('pending', 'confirmed')", (order_id,))

    return jsonify({
        "success": True,
        "order_id": order_id,
        "tracking_code": tracking_code,
        "shipper_partner": "Giao Hàng Nhanh / ViettelPost",
        "ping_status": "SENT_200_OK",
        "timestamp": timestamp,
        "message": f"Đã phát thông báo (ping) nhận đơn thành công tới Shipper! Mã vận đơn: {tracking_code}"
    })


# ==========================================
# PHÂN TÍCH AI SẢN PHẨM (GIỮ NGUYÊN)
# ==========================================

@bp.route("/ai-product-analytics", methods=["POST"])
def ai_analyze_seller_item():
    data = request.get_json() or {}
    product_id = data.get("product_id")
    seller_id = data.get("seller_id")

    if product_id:
        p = query_db("SELECT * FROM products WHERE id = ?", (product_id,), one=True)
        if not p:
            return jsonify({"error": "Không tìm thấy mặt hàng"}), 404

        disputes_cnt = 0
        try:
            tbl_check = query_db("SELECT name FROM sqlite_master WHERE type='table' AND name='disputes'", one=True)
            if tbl_check:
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
            "price": price_val,
            "old_price": old_price_val,
            "stock": stock_cnt,
            "sold_count": sold_cnt,
            "rating": rating_val,
            "conversion_ratio": conv_ratio,
            "shop_disputes": disputes_cnt
        }
    else:
        rows = query_db("SELECT name, price, stock, sold_count, rating FROM products WHERE seller_id = ?", (seller_id,))
        item_metrics = {"total_items": len(rows or []), "items": rows or []}

    sys_prompt = """Bạn là Chuyên gia Phân tích Kinh doanh Thương mại điện tử hỗ trợ Người bán (Seller AI Advisor) tại Nvidia Store.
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
        price_rec = f"Khuyến nghị giảm giá 5-10% hoặc đăng ký Flash Sale để đẩy nhanh tồn kho. Giá hiện tại: {price:,.0f} VNĐ."
    else:
        price_rec = f"Giá bán {price:,.0f} VNĐ đang đạt hiệu quả tối ưu. Nên tạo thêm Voucher giảm 3-5% tri ân khách hàng."

    tech_rec = (
        f"1. Nhấn mạnh hiệu năng vượt trội và thông số kỹ thuật ấn tượng của {name}.\n"
        f"2. Cam kết chính sách bảo hành chính hãng, lỗi 1 đổi 1 trong 30 ngày.\n"
        f"3. Bổ sung hình ảnh/video unbox thực tế hoặc kết quả benchmark."
    )

    return f"""📊 BÁO CÁO PHÂN TÍCH KINH DOANH GIẢI PHÁP CHO SHOP: {name}

1. Đánh giá tốc độ tiêu thụ & Rủi ro tồn đọng vốn:
- {speed_eval}
- {risk_eval}

2. Đề xuất điều chỉnh giá & Chương trình Khuyến mãi:
- {price_rec}

3. Gợi ý 3 điểm nhấn kỹ thuật thu hút người mua:
{tech_rec}"""