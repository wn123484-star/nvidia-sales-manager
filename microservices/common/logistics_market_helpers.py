# -*- coding: utf-8 -*-
import builtins
import hashlib
import io
import json
import math
import os
import random
import re
import secrets
import shutil
import sqlite3
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
import flask
from flask import Flask, Response, current_app, jsonify, redirect, request, send_file, send_from_directory, session
from database.multi_db_manager import (
    SERVICE_DB_SPECS,
    get_federated_db,
    get_isolated_service_db,
    get_multi_db_topology_snapshot,
    get_service_db_path,
)
from microservices.event_bus import publish_domain_event

from microservices.common.core_state import (
    BASE_DIR, DB_DIR, _get_direct_sqlite_conn, _REALTIME_PAYMENT_TRACKER,
)


NVX_LOGISTICS_STAGES_SCHEMA = [
    {
        "stage_key": "AWAITING_PAYMENT",
        "step_index": 1,
        "title": "Bước 1: Chờ Xác Nhận Thanh Toán QR",
        "short_label": "1. Chờ Quét QR",
        "badge_color": "warning",
        "desc": "Đơn hàng đã khởi tạo hóa đơn điện tử. Đang chờ Người mua hoặc Người chuyển hộ bấm xác nhận trên NVIDIA Pay."
    },
    {
        "stage_key": "ESCROW_LOCKED",
        "step_index": 2,
        "title": "Bước 2: Đã Khóa Quỹ Bảo Lãnh Escrow 100%",
        "short_label": "2. Khóa Quỹ Escrow",
        "badge_color": "info",
        "desc": "Số tiền thanh toán đã được khóa an toàn 100% trong Quỹ Bảo Lãnh Escrow của sàn (Gian hàng chỉ nhận được tiền khi khách xác nhận hài lòng)."
    },
    {
        "stage_key": "SELLER_PACKING",
        "step_index": 3,
        "title": "Bước 3: Gian Hàng Đóng Gói & Dán QR Bảo Hành SOP-01",
        "short_label": "3. Đóng Gói SOP-01",
        "badge_color": "primary",
        "desc": "Gian hàng chính hãng đã kiểm định QC ngoại quan, quét mã Serial Number chống tráo đổi và niêm phong kiện hàng."
    },
    {
        "stage_key": "NVX_IN_TRANSIT",
        "step_index": 4,
        "title": "Bước 4: Điều Phối Giao Hỏa Tốc NVX Express 2H",
        "short_label": "4. Đang Giao NVX 2H",
        "badge_color": "nvidia",
        "desc": "Đội xe chuyên dụng NVX Express đang vận chuyển kiện hàng theo lộ trình định vị Radar thời gian thực."
    },
    {
        "stage_key": "DELIVERED_INSPECTING",
        "step_index": 5,
        "title": "Bước 5: Đã Giao Hàng & Mở Quyền Đồng Kiểm 24h",
        "short_label": "5. Đồng Kiểm 24h",
        "badge_color": "success",
        "desc": "Kiện hàng đã giao tới tay người nhận. Bạn có 24h kiểm tra thực tế để bấm [Xác Nhận Nhận Hàng & Giải Ngân] hoặc [Yêu Cầu Hoàn Đơn & Hoàn Tiền 100%]."
    },
    {
        "stage_key": "COMPLETED",
        "step_index": 6,
        "title": "Bước 6: Hoàn Tất Đồng Kiểm & Giải Ngân Cho Shop",
        "short_label": "6. Hoàn Tất / Giải Ngân",
        "badge_color": "success",
        "desc": "Người mua đã xác nhận nhận hàng hài lòng. Quỹ Escrow đã giải ngân 100% cho Gian hàng và kích hoạt Bảo hành điện tử 36 tháng."
    }
]


def _ensure_stage2_qr_and_logistics_schema(conn=None):
    close_after = False
    if conn is None:
        conn = _get_direct_sqlite_conn()
        close_after = True
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS qr_payment_sessions (
            qr_token TEXT PRIMARY KEY,
            pay_token TEXT,
            user_id INTEGER DEFAULT 13,
            buyer_id INTEGER DEFAULT 13,
            buyer_name TEXT DEFAULT 'Khách mua hàng',
            customer_phone TEXT DEFAULT '',
            shipping_address TEXT DEFAULT '',
            order_id TEXT DEFAULT '',
            amount REAL DEFAULT 0,
            recipient_name TEXT DEFAULT 'QUỸ BẢO LÃNH ESCROW NEXORA MALL',
            recipient_acc TEXT DEFAULT '998877668888',
            description TEXT DEFAULT '',
            items_summary_json TEXT DEFAULT '[]',
            status TEXT DEFAULT 'AWAITING_PAYMENT',
            payer_id INTEGER DEFAULT 0,
            payer_name TEXT DEFAULT '',
            payer_message TEXT DEFAULT '',
            is_paid_on_behalf INTEGER DEFAULT 0,
            tx_code TEXT DEFAULT '',
            paid_at TEXT DEFAULT '',
            confirmed_at TEXT DEFAULT '',
            created_at REAL DEFAULT 0
        )
        """
    )

    for col_sql in (
        "ALTER TABLE qr_payment_sessions ADD COLUMN pay_token TEXT DEFAULT ''",
        "ALTER TABLE qr_payment_sessions ADD COLUMN buyer_id INTEGER DEFAULT 13",
        "ALTER TABLE qr_payment_sessions ADD COLUMN buyer_name TEXT DEFAULT 'Khách mua hàng'",
        "ALTER TABLE qr_payment_sessions ADD COLUMN customer_phone TEXT DEFAULT ''",
        "ALTER TABLE qr_payment_sessions ADD COLUMN shipping_address TEXT DEFAULT ''",
        "ALTER TABLE qr_payment_sessions ADD COLUMN items_summary_json TEXT DEFAULT '[]'",
        "ALTER TABLE qr_payment_sessions ADD COLUMN payer_id INTEGER DEFAULT 0",
        "ALTER TABLE qr_payment_sessions ADD COLUMN payer_name TEXT DEFAULT ''",
        "ALTER TABLE qr_payment_sessions ADD COLUMN payer_message TEXT DEFAULT ''",
        "ALTER TABLE qr_payment_sessions ADD COLUMN is_paid_on_behalf INTEGER DEFAULT 0",
        "ALTER TABLE qr_payment_sessions ADD COLUMN confirmed_at TEXT DEFAULT ''"
    ):
        try:
            cur.execute(col_sql)
        except Exception:
            pass

    for ord_col_sql in (
        "ALTER TABLE orders ADD COLUMN logistics_stage TEXT DEFAULT 'ESCROW_LOCKED'",
        "ALTER TABLE orders ADD COLUMN payer_name TEXT DEFAULT ''",
        "ALTER TABLE orders ADD COLUMN payer_message TEXT DEFAULT ''",
        "ALTER TABLE orders ADD COLUMN is_paid_on_behalf INTEGER DEFAULT 0",
        "ALTER TABLE orders ADD COLUMN return_reason TEXT DEFAULT ''",
        "ALTER TABLE orders ADD COLUMN return_tracking_code TEXT DEFAULT ''",
        "ALTER TABLE orders ADD COLUMN refunded_amount REAL DEFAULT 0",
        "ALTER TABLE orders ADD COLUMN pay_token TEXT DEFAULT ''",
        "ALTER TABLE orders ADD COLUMN tracking_code TEXT DEFAULT ''",
        "ALTER TABLE orders ADD COLUMN subtotal_amount REAL DEFAULT 0",
        "ALTER TABLE orders ADD COLUMN voucher_code TEXT DEFAULT ''",
        "ALTER TABLE orders ADD COLUMN voucher_discount REAL DEFAULT 0",
        "ALTER TABLE orders ADD COLUMN xu_used REAL DEFAULT 0",
        "ALTER TABLE orders ADD COLUMN transfer_confirmed INTEGER DEFAULT 0",
        "ALTER TABLE orders ADD COLUMN confirmed_at TEXT DEFAULT ''",
        "ALTER TABLE orders ADD COLUMN shipped_at TEXT DEFAULT ''"
    ):
        try:
            cur.execute(ord_col_sql)
        except Exception:
            pass

    for u_col_sql in (
        "ALTER TABLE users ADD COLUMN bank_balance REAL DEFAULT 50000000",
        "ALTER TABLE users ADD COLUMN coins INTEGER DEFAULT 500000",
        "ALTER TABLE users ADD COLUMN wallet_balance REAL DEFAULT 500000"
    ):
        try:
            cur.execute(u_col_sql)
        except Exception:
            pass

    conn.commit()
    if close_after:
        conn.close()


try:
    _ensure_stage2_qr_and_logistics_schema()
except Exception:
    pass


def _parse_clean_token(raw_str):
    val = str(raw_str or "").strip()
    if not val:
        return ""
    if "pay_token=" in val:
        val = val.split("pay_token=", 1)[1].split("&", 1)[0]
    elif "qr_token=" in val:
        val = val.split("qr_token=", 1)[1].split("&", 1)[0]
    elif "TOKEN:" in val.upper():
        for part in val.replace("|", ";").split(";"):
            if ":" in part:
                k, v = part.split(":", 1)
                if k.strip().upper() in ("TOKEN", "PAY_TOKEN", "QR_TOKEN"):
                    val = v.strip()
                    break
    return val.strip().upper()


def _resolve_qr_session_details(raw_token_or_payload, fallback_order_id=""):
    conn = _get_direct_sqlite_conn()
    _ensure_stage2_qr_and_logistics_schema(conn)
    cur = conn.cursor()

    clean_token = _parse_clean_token(raw_token_or_payload)
    row = None
    if clean_token:
        cur.execute(
            "SELECT * FROM qr_payment_sessions WHERE UPPER(pay_token) = ? OR UPPER(qr_token) = ? ORDER BY created_at DESC LIMIT 1",
            (clean_token, clean_token)
        )
        row = cur.fetchone()

    if not row and fallback_order_id:
        clean_oid = str(fallback_order_id).replace("#NVD-", "").replace("NVD-", "").strip()
        cur.execute(
            "SELECT * FROM qr_payment_sessions WHERE order_id = ? OR order_id = ? ORDER BY created_at DESC LIMIT 1",
            (clean_oid, f"#NVD-{clean_oid}")
        )
        row = cur.fetchone()

    # Nếu chưa có phiên trong qr_payment_sessions nhưng có đơn hàng hoặc quét mã QR bất kỳ -> Tự động tổng hợp hóa đơn
    if not row:
        ord_row = None
        if fallback_order_id:
            clean_oid = str(fallback_order_id).replace("#NVD-", "").replace("NVD-", "").strip()
            if clean_oid.isdigit():
                cur.execute("SELECT * FROM orders WHERE id = ?", (int(clean_oid),))
                ord_row = cur.fetchone()
        if not ord_row and clean_token:
            m_oid = re.search(r"(?:NVXPAY-|NVD-|ORDER[_-]?ID[:=]?)(\d+)", clean_token, flags=re.IGNORECASE)
            if m_oid:
                cur.execute("SELECT * FROM orders WHERE id = ?", (int(m_oid.group(1)),))
                ord_row = cur.fetchone()
        if not ord_row:
            cur.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 1")
            ord_row = cur.fetchone()

        if ord_row:
            oid = int(ord_row["id"])
            cur.execute("SELECT product_id, quantity, unit_price, product_name_snapshot FROM order_items WHERE order_id = ?", (oid,))
            oi_rows = cur.fetchall()
            items_list = []
            for oi in oi_rows:
                q = int(oi["quantity"] or 1)
                up = float(oi["unit_price"] or 0)
                items_list.append({
                    "product_id": int(oi["product_id"] or 1),
                    "name": str(oi["product_name_snapshot"] or f"Sản phẩm #{oi['product_id']}"),
                    "quantity": q,
                    "price": up,
                    "subtotal": round(q * up, 0)
                })
            if not items_list:
                amt_val = float(ord_row["total_amount"] or 1890000)
                items_list = [{"product_id": 1, "name": f"Đơn hàng công nghệ #NVD-{oid}", "quantity": 1, "price": amt_val, "subtotal": amt_val}]

            gen_token = clean_token or str(ord_row["pay_token"] or "") or f"NVXPAY-{oid}"
            is_already_paid = (int(ord_row["transfer_confirmed"] or 0) == 1) or (str(ord_row["logistics_stage"] or "") not in ("", "AWAITING_PAYMENT"))
            sess_status = "APPROVED" if is_already_paid else "AWAITING_PAYMENT"
            cur.execute(
                """
                INSERT OR REPLACE INTO qr_payment_sessions (
                    qr_token, pay_token, user_id, buyer_id, buyer_name, customer_phone, shipping_address,
                    order_id, amount, recipient_name, recipient_acc, description, items_summary_json,
                    status, payer_id, payer_name, payer_message, is_paid_on_behalf, tx_code, paid_at, confirmed_at, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'QUỸ BẢO LÃNH ESCROW NEXORA MALL', '998877668888', ?, ?, ?, 0, ?, ?, ?, '', '', ?, ?)
                """,
                (
                    gen_token,
                    gen_token,
                    int(ord_row["buyer_id"] or 13),
                    int(ord_row["buyer_id"] or 13),
                    str(ord_row["customer_name"] or "Khách mua hàng"),
                    str(ord_row["phone"] or "0988123456"),
                    str(ord_row["shipping_address"] or "TP. Hồ Chí Minh"),
                    f"#NVD-{oid}",
                    float(ord_row["total_amount"] or 1890000),
                    f"Thanh toán Hóa đơn #NVD-{oid} - Bảo lãnh Escrow SOP-01",
                    json.dumps(items_list, ensure_ascii=False),
                    sess_status,
                    str(ord_row["payer_name"] or ""),
                    str(ord_row["payer_message"] or ""),
                    int(ord_row["is_paid_on_behalf"] or 0),
                    str(ord_row["confirmed_at"] or ""),
                    time.time()
                )
            )
            conn.commit()
            cur.execute("SELECT * FROM qr_payment_sessions WHERE qr_token = ?", (gen_token,))
            row = cur.fetchone()

    if not row:
        conn.close()
        return None

    sess = dict(row)
    raw_oid = str(sess.get("order_id") or "").replace("#NVD-", "").replace("NVD-", "").strip()
    numeric_order_id = int(raw_oid) if raw_oid.isdigit() else 0

    items_parsed = []
    try:
        items_parsed = json.loads(sess.get("items_summary_json") or "[]")
    except Exception:
        items_parsed = []

    if (not items_parsed) and numeric_order_id > 0:
        cur.execute("SELECT product_id, quantity, unit_price, product_name_snapshot FROM order_items WHERE order_id = ?", (numeric_order_id,))
        for oi in cur.fetchall():
            q = int(oi["quantity"] or 1)
            up = float(oi["unit_price"] or 0)
            items_parsed.append({
                "product_id": int(oi["product_id"] or 1),
                "name": str(oi["product_name_snapshot"] or f"Sản phẩm #{oi['product_id']}"),
                "quantity": q,
                "price": up,
                "subtotal": round(q * up, 0)
            })

    if not items_parsed:
        amt = float(sess.get("amount") or 1890000)
        items_parsed = [{
            "product_id": 1,
            "name": str(sess.get("description") or "Đơn hàng công nghệ chính hãng Nvidia Store"),
            "quantity": 1,
            "price": amt,
            "subtotal": amt
        }]

    order_meta = {}
    if numeric_order_id > 0:
        cur.execute("SELECT * FROM orders WHERE id = ?", (numeric_order_id,))
        o_db = cur.fetchone()
        if o_db:
            order_meta = dict(o_db)

    conn.close()

    status_norm = str(sess.get("status") or "AWAITING_PAYMENT").upper()
    if status_norm in ("PAID", "APPROVED", "COMPLETED", "ESCROW_LOCKED"):
        status_norm = "APPROVED"
    elif status_norm == "PENDING":
        status_norm = "AWAITING_PAYMENT"

    ptoken = str(sess.get("pay_token") or sess.get("qr_token") or clean_token)
    return {
        "ok": True,
        "pay_token": ptoken,
        "qr_token": ptoken,
        "order_id": numeric_order_id or str(sess.get("order_id") or "101"),
        "order_code": f"#NVD-{numeric_order_id}" if numeric_order_id > 0 else str(sess.get("order_id") or "#NVD-101"),
        "tracking_code": str(order_meta.get("tracking_code") or (f"NVX-{numeric_order_id}" if numeric_order_id > 0 else "NVX-101")),
        "buyer_id": int(sess.get("buyer_id") or sess.get("user_id") or 13),
        "buyer_name": str(sess.get("buyer_name") or order_meta.get("customer_name") or "Khách mua hàng"),
        "customer_phone": str(sess.get("customer_phone") or order_meta.get("phone") or "0988123456"),
        "shipping_address": str(sess.get("shipping_address") or order_meta.get("shipping_address") or "TP. Hồ Chí Minh"),
        "amount": float(sess.get("amount") or order_meta.get("total_amount") or 0),
        "subtotal_amount": float(order_meta.get("subtotal_amount") or sess.get("amount") or 0),
        "voucher_code": str(order_meta.get("voucher_code") or ""),
        "voucher_discount": float(order_meta.get("voucher_discount") or 0),
        "recipient_name": str(sess.get("recipient_name") or "QUỸ BẢO LÃNH ESCROW NEXORA MALL"),
        "recipient_acc": str(sess.get("recipient_acc") or "998877668888"),
        "description": str(sess.get("description") or f"Thanh toán Hóa đơn #NVD-{numeric_order_id}"),
        "items": items_parsed,
        "status": status_norm,
        "is_paid": (status_norm == "APPROVED"),
        "logistics_stage": str(order_meta.get("logistics_stage") or ("ESCROW_LOCKED" if status_norm == "APPROVED" else "AWAITING_PAYMENT")),
        "is_paid_on_behalf": bool(int(sess.get("is_paid_on_behalf") or 0)),
        "payer_id": int(sess.get("payer_id") or 0),
        "payer_name": str(sess.get("payer_name") or ""),
        "payer_message": str(sess.get("payer_message") or ""),
        "tx_code": str(sess.get("tx_code") or ""),
        "confirmed_at": str(sess.get("confirmed_at") or sess.get("paid_at") or ""),
        "next_step_url": f"/services/order_tracking/tracking.html?id={numeric_order_id}&code=NVX-{numeric_order_id}" if numeric_order_id > 0 else "/services/order_tracking/tracking.html"
    }


def _build_nvx_order_lifecycle_payload(order_id_or_code=""):
    conn = _get_direct_sqlite_conn()
    _ensure_stage2_qr_and_logistics_schema(conn)
    cur = conn.cursor()

    raw_q = str(order_id_or_code or "").strip()
    clean_num = raw_q.upper().replace("#NVD-", "").replace("NVD-", "").replace("NVX-RET-", "").replace("NVX-", "").strip()

    ord_row = None
    if clean_num.isdigit():
        cur.execute("SELECT * FROM orders WHERE id = ?", (int(clean_num),))
        ord_row = cur.fetchone()
    if not ord_row and raw_q:
        cur.execute("SELECT * FROM orders WHERE UPPER(tracking_code) = ? OR UPPER(return_tracking_code) = ? OR UPPER(pay_token) = ? ORDER BY id DESC LIMIT 1", (raw_q.upper(), raw_q.upper(), raw_q.upper()))
        ord_row = cur.fetchone()
    if not ord_row:
        cur.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 1")
        ord_row = cur.fetchone()

    # Nếu DB chưa có đơn hàng nào -> Tạo ngay 1 đơn hàng mẫu chuẩn NVX Express để trang Tracking luôn hoạt động
    if not ord_row:
        now_s = time.strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            """
            INSERT INTO orders (
                buyer_id, customer_name, phone, shipping_address, payment_method,
                subtotal_amount, voucher_code, voucher_discount, xu_used, total_amount,
                transfer_confirmed, status, escrow_status, logistics_stage, tracking_code, confirmed_at
            )
            VALUES (13, 'Nguyễn Minh Quân (Khách VIP)', '0988123456', 'Tòa nhà Bitexco, Quận 1, TP. Hồ Chí Minh', 'bank_transfer',
                    48900000, ' WELCOME100K', 100000, 0, 48800000, 1, 'shipping', 'holding', 'DELIVERED_INSPECTING', 'NVX-101', ?)
            """,
            (now_s,)
        )
        new_oid = int(cur.lastrowid)
        cur.execute("UPDATE orders SET tracking_code = ? WHERE id = ?", (f"NVX-{new_oid}", new_oid))
        cur.execute(
            """
            INSERT INTO order_items (order_id, product_id, seller_id, quantity, unit_price, product_name_snapshot, warranty_snapshot)
            VALUES (?, 1, 2, 1, 48900000, 'Card đồ họa ASUS ROG Strix GeForce RTX 4090 24GB GDDR6X OC', 'Bảo hành 36 tháng chính hãng SOP-01')
            """,
            (new_oid,)
        )
        conn.commit()
        cur.execute("SELECT * FROM orders WHERE id = ?", (new_oid,))
        ord_row = cur.fetchone()

    order = dict(ord_row)
    oid = int(order["id"])
    tracking_code = str(order.get("tracking_code") or f"NVX-{oid}")

    cur.execute(
        """
        SELECT oi.*, p.image_url, p.brand, p.category, p.stock AS current_stock,
               u.company_name AS seller_store_name
        FROM order_items oi
        LEFT JOIN products p ON oi.product_id = p.id
        LEFT JOIN users u ON oi.seller_id = u.id
        WHERE oi.order_id = ?
        """,
        (oid,)
    )
    items_rows = cur.fetchall()
    items = []
    for r in items_rows:
        rd = dict(r)
        pid = int(rd.get("product_id") or 1)
        cat = str(rd.get("category") or "gpu")
        brand = str(rd.get("brand") or "NVIDIA")
        img = str(rd.get("image_url") or f"/api/settings/product-icon-svg?category={cat}&brand={brand}&id={pid}")
        items.append({
            "product_id": pid,
            "name": str(rd.get("product_name_snapshot") or f"Sản phẩm #{pid}"),
            "quantity": int(rd.get("quantity") or 1),
            "unit_price": float(rd.get("unit_price") or 0),
            "subtotal": round(float(rd.get("unit_price") or 0) * int(rd.get("quantity") or 1), 0),
            "warranty_policy": str(rd.get("warranty_snapshot") or "Bảo hành 36 tháng chính hãng SOP-01"),
            "seller_store_name": str(rd.get("seller_store_name") or "ASUS ROG Official Flagship Mall"),
            "current_stock": int(rd.get("current_stock") or 20),
            "image_url": img
        })

    if not items:
        amt = float(order.get("total_amount") or 1890000)
        items = [{
            "product_id": 1,
            "name": f"Kiện hàng công nghệ chính hãng #NVD-{oid}",
            "quantity": 1,
            "unit_price": amt,
            "subtotal": amt,
            "warranty_policy": "Bảo hành 36 tháng chính hãng SOP-01",
            "seller_store_name": "NVIDIA Flagship Mall",
            "current_stock": 20,
            "image_url": "/api/settings/product-icon-svg?category=gpu&brand=NVIDIA"
        }]

    # Chuẩn hóa logistics_stage
    raw_stage = str(order.get("logistics_stage") or "").strip().upper()
    raw_status = str(order.get("status") or "").strip().lower()
    if not raw_stage:
        if raw_status == "awaiting_payment":
            raw_stage = "AWAITING_PAYMENT"
        elif raw_status in ("pending", "processing"):
            raw_stage = "ESCROW_LOCKED"
        elif raw_status == "packing":
            raw_stage = "SELLER_PACKING"
        elif raw_status == "shipping":
            raw_stage = "NVX_IN_TRANSIT"
        elif raw_status == "delivered":
            raw_stage = "DELIVERED_INSPECTING"
        elif raw_status == "completed":
            raw_stage = "COMPLETED"
        elif raw_status == "refunded":
            raw_stage = "REFUNDED"
        else:
            raw_stage = "ESCROW_LOCKED"

    stage_progress_map = {
        "AWAITING_PAYMENT": (1, 8, "Chờ xác nhận quét mã QR thanh toán"),
        "ESCROW_LOCKED": (2, 25, "Đã khóa tiền bảo vệ tại Quỹ Bảo Lãnh Escrow"),
        "SELLER_PACKING": (3, 45, "Kho Flagship Mall đang đóng gói & dán tem QR SOP-01"),
        "NVX_IN_TRANSIT": (4, 72, "Xe tải NVX Express 2H đang di chuyển trên tuyến"),
        "DELIVERED_INSPECTING": (5, 92, "Đã giao tới điểm nhận — Đang trong 24h Đồng kiểm"),
        "COMPLETED": (6, 100, "Đã hoàn tất đồng kiểm & giải ngân cho Gian hàng"),
        "RETURN_PROCESSING": (6, 95, "Đang thu hồi kiện hàng hoàn trả về kho NVX"),
        "REFUNDED": (6, 100, "Đã hoàn đơn & cộng hoàn trả 100% tiền về Ví NVIDIA Pay")
    }
    active_step_idx, progress_pct, current_pos_label = stage_progress_map.get(
        raw_stage, (2, 25, "Đã khóa tiền bảo vệ tại Quỹ Bảo Lãnh Escrow")
    )

    buyer_id = int(order.get("buyer_id") or 13)
    cur.execute("SELECT bank_balance, coins, wallet_balance FROM users WHERE id = ?", (buyer_id,))
    u_bal_row = cur.fetchone()
    buyer_wallet_balance = float((u_bal_row["bank_balance"] if u_bal_row else 0) or 0)

    conn.close()

    # Xây dựng danh sách 6 bước kèm trạng thái từng bước
    steps_detail = []
    for st in NVX_LOGISTICS_STAGES_SCHEMA:
        idx = st["step_index"]
        s_key = st["stage_key"]
        title = st["title"]
        desc = st["desc"]
        if idx == 6 and raw_stage in ("RETURN_PROCESSING", "REFUNDED"):
            if raw_stage == "RETURN_PROCESSING":
                title = f"Bước 6: Đang Thu Hồi Hoàn Đơn ({order.get('return_tracking_code') or 'NVX-RET'})"
                desc = f"Lý do hoàn trả: {order.get('return_reason') or 'Không đúng mô tả / Lỗi kỹ thuật'}. Bưu tá NVX đang thu hồi kiện hàng về kho để hoàn tiền 100%."
            else:
                title = "Bước 6: Đã Hoàn Đơn & Hoàn Tiền 100% Về Ví NVIDIA Pay"
                desc = f"Đã thu hồi kiện hàng ({order.get('return_tracking_code') or 'NVX-RET'}), cộng hoàn trả 100% ({int(float(order.get('refunded_amount') or order.get('total_amount') or 0)):,} ₫) về Ví NVIDIA Pay của khách và cộng lại tồn kho."
        steps_detail.append({
            "step_index": idx,
            "stage_key": s_key if idx < 6 else raw_stage if raw_stage in ("COMPLETED", "RETURN_PROCESSING", "REFUNDED") else "COMPLETED",
            "title": title,
            "short_label": st["short_label"],
            "description": desc,
            "is_done": idx < active_step_idx or (idx == 6 and raw_stage in ("COMPLETED", "REFUNDED")),
            "is_current": idx == active_step_idx
        })

    return {
        "ok": True,
        "order_id": oid,
        "order_code": f"#NVD-{oid}",
        "tracking_code": tracking_code,
        "buyer_id": buyer_id,
        "customer_name": str(order.get("customer_name") or "Khách mua hàng"),
        "phone": str(order.get("phone") or "0988123456"),
        "shipping_address": str(order.get("shipping_address") or "TP. Hồ Chí Minh"),
        "payment_method": str(order.get("payment_method") or "bank_transfer"),
        "subtotal_amount": float(order.get("subtotal_amount") or order.get("total_amount") or 0),
        "voucher_code": str(order.get("voucher_code") or ""),
        "voucher_discount": float(order.get("voucher_discount") or 0),
        "total_amount": float(order.get("total_amount") or 0),
        "status": str(order.get("status") or "processing"),
        "escrow_status": str(order.get("escrow_status") or "holding"),
        "logistics_stage": raw_stage,
        "active_step_index": active_step_idx,
        "progress_pct": progress_pct,
        "current_position_label": current_pos_label,
        "can_confirm_or_return": (raw_stage in ("DELIVERED_INSPECTING", "RETURN_PROCESSING")),
        "is_paid_on_behalf": bool(int(order.get("is_paid_on_behalf") or 0)),
        "payer_name": str(order.get("payer_name") or ""),
        "payer_message": str(order.get("payer_message") or ""),
        "return_reason": str(order.get("return_reason") or ""),
        "return_tracking_code": str(order.get("return_tracking_code") or ""),
        "refunded_amount": float(order.get("refunded_amount") or 0),
        "buyer_wallet_balance": buyer_wallet_balance,
        "radar_telemetry": {
            "hub_origin": "Trung Tâm Kiểm Định QC & Kho Tổng NVX (Khu Công Nghệ Cao Q.9)",
            "hub_transit": "Trạm Điều Phối Hỏa Tốc NVX Express Trung Tâm",
            "destination": str(order.get("shipping_address") or "Địa chỉ người nhận"),
            "courier_name": "Trần Hoàng Nam (Chuyên viên Vận chuyển Thiết bị Giá trị cao)",
            "courier_phone": "0909.888.799",
            "vehicle_code": "NVX-VAN-29A-886.88",
            "sla_badge": "Cam kết Giao Hỏa Tốc 2H • Bảo hiểm Hàng Công Nghệ 100%",
            "progress_pct": progress_pct
        },
        "steps": steps_detail,
        "items": items
    }


WATCHLIST_MAX_QUOTA = 6


def _ensure_stage3_market_tracker_schema(conn):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS market_price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            date_str TEXT NOT NULL,
            open_price REAL NOT NULL,
            high_price REAL NOT NULL,
            low_price REAL NOT NULL,
            close_price REAL NOT NULL,
            vn_market_avg_price REAL NOT NULL,
            volume INTEGER DEFAULT 25,
            UNIQUE(product_id, date_str)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS product_price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            session_date TEXT NOT NULL,
            open_price REAL NOT NULL,
            high_price REAL NOT NULL,
            low_price REAL NOT NULL,
            close_price REAL NOT NULL,
            vn_market_avg_price REAL NOT NULL,
            volume INTEGER DEFAULT 25,
            event_tag TEXT DEFAULT 'NORMAL',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS user_price_watchlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            product_id INTEGER NOT NULL,
            target_price REAL NOT NULL,
            initial_price REAL NOT NULL,
            is_triggered INTEGER DEFAULT 0,
            triggered_at TEXT DEFAULT '',
            created_at TEXT DEFAULT '',
            UNIQUE(user_id, product_id)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS user_notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            alert_type TEXT DEFAULT 'PRICE_ALERT',
            product_id INTEGER DEFAULT 0,
            link_url TEXT DEFAULT '',
            is_read INTEGER DEFAULT 0,
            created_at TEXT DEFAULT ''
        )
        """
    )
    for col_sql in (
        "ALTER TABLE user_notifications ADD COLUMN alert_type TEXT DEFAULT 'PRICE_ALERT'",
        "ALTER TABLE user_notifications ADD COLUMN product_id INTEGER DEFAULT 0",
        "ALTER TABLE user_notifications ADD COLUMN link_url TEXT DEFAULT ''",
        "ALTER TABLE user_notifications ADD COLUMN is_read INTEGER DEFAULT 0",
        "ALTER TABLE user_notifications ADD COLUMN created_at TEXT DEFAULT ''",
        "ALTER TABLE user_price_watchlist ADD COLUMN triggered_at TEXT DEFAULT ''",
        "ALTER TABLE user_price_watchlist ADD COLUMN created_at TEXT DEFAULT ''",
        "ALTER TABLE products ADD COLUMN old_price REAL DEFAULT 0"
    ):
        try:
            cur.execute(col_sql)
        except Exception:
            pass
    conn.commit()


def _resolve_normalized_watch_user_key(raw_user):
    s = str(raw_user or "").strip()
    if not s:
        return "khach_hang_vip"
    conn = _get_direct_sqlite_conn()
    cur = conn.cursor()
    try:
        if s.isdigit():
            cur.execute("SELECT username FROM users WHERE id = ?", (int(s),))
            r = cur.fetchone()
            if r and r["username"]:
                conn.close()
                return str(r["username"]).strip().lower()
        else:
            cur.execute("SELECT username FROM users WHERE LOWER(username) = LOWER(?)", (s,))
            r = cur.fetchone()
            if r and r["username"]:
                conn.close()
                return str(r["username"]).strip().lower()
    except Exception:
        pass
    conn.close()
    return s.lower()


def _ensure_30day_price_history_for_product(conn, product_row):
    from datetime import datetime as _dt, date as _date, timedelta as _td, timezone as _tz
    vn_tz = _tz(_td(hours=7))
    today = _dt.now(vn_tz).date()
    today_str = today.strftime("%Y-%m-%d")

    cur = conn.cursor()
    pid = int(product_row["id"])
    cur_price = float(product_row.get("price") or 12500000)
    if cur_price <= 0:
        cur_price = 12500000.0

    # Clean up any legacy non-ISO date_str rows (e.g. '11-25 23:09') that break chronological sorting
    try:
        cur.execute(
            "DELETE FROM market_price_history WHERE product_id = ? AND (LENGTH(date_str) != 10 OR date_str NOT LIKE '____-__-__')",
            (pid,)
        )
    except Exception:
        pass

    cur.execute(
        "SELECT * FROM market_price_history WHERE product_id = ? ORDER BY date_str DESC LIMIT 30",
        (pid,)
    )
    existing_desc = [dict(r) for r in cur.fetchall()]
    existing = list(reversed(existing_desc))

    # Validate scale consistency & freshness; regenerate if empty, <15 sessions, or severely out-of-scale
    needs_regen = len(existing) < 15
    if not needs_regen:
        last_r = existing[-1]
        last_close = float(last_r.get("close_price") or 0)
        last_vn = float(last_r.get("vn_market_avg_price") or 0)
        if last_close <= 0 or abs(last_close - cur_price) / max(cur_price, 1.0) > 0.42:
            needs_regen = True
        elif last_vn > cur_price * 1.48 or last_vn < cur_price * 0.78:
            needs_regen = True

    rng = random.Random(pid * 9973 + int(today.strftime("%Y%m")))

    if needs_regen:
        cur.execute("DELETE FROM market_price_history WHERE product_id = ?", (pid,))
        start_multiplier = 1.03 + (pid % 7) * 0.012
        running_close = round((cur_price * start_multiplier) / 10000.0) * 10000.0
        rows_to_insert = []
        for day_offset in range(29, -1, -1):
            d_obj = today - _td(days=day_offset)
            d_str = d_obj.strftime("%Y-%m-%d")
            if day_offset == 0:
                open_p = running_close
                close_p = cur_price
            else:
                open_p = running_close
                drift_target = cur_price + (running_close - cur_price) * (day_offset / 30.0)
                pct_swing = rng.uniform(-0.024, 0.022)
                raw_close = drift_target * (1.0 + pct_swing)
                close_p = max(100000.0, round(raw_close / 10000.0) * 10000.0)

            wiggle_up = max(open_p, close_p) * (1.0 + rng.uniform(0.005, 0.018))
            wiggle_dn = min(open_p, close_p) * (1.0 - rng.uniform(0.004, 0.016))
            high_p = round(wiggle_up / 10000.0) * 10000.0
            low_p = max(50000.0, round(wiggle_dn / 10000.0) * 10000.0)
            vn_avg_p = round((close_p * (1.055 + rng.uniform(0.012, 0.052))) / 10000.0) * 10000.0
            vol = int(rng.randint(22, 165))
            running_close = close_p
            rows_to_insert.append((pid, d_str, open_p, high_p, low_p, close_p, vn_avg_p, vol))

        cur.executemany(
            """
            INSERT OR REPLACE INTO market_price_history (
                product_id, date_str, open_price, high_price, low_price, close_price, vn_market_avg_price, volume
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows_to_insert
        )
        conn.commit()
    else:
        # Roll forward smoothly if the latest candle is older than today (VN UTC+7)
        last_r = existing[-1]
        try:
            last_date = _date.fromisoformat(str(last_r["date_str"]))
        except Exception:
            last_date = today - _td(days=1)

        if last_date < today:
            gap_days = min(30, (today - last_date).days)
            running_close = float(last_r.get("close_price") or cur_price)
            add_rows = []
            for step_i in range(1, gap_days + 1):
                d_obj = last_date + _td(days=step_i)
                if d_obj > today:
                    break
                d_str = d_obj.strftime("%Y-%m-%d")
                open_p = running_close
                if d_obj == today:
                    close_p = cur_price
                else:
                    ratio = step_i / max(1, gap_days)
                    raw_c = (running_close + (cur_price - running_close) * ratio) * (1.0 + rng.uniform(-0.016, 0.015))
                    close_p = max(100000.0, round(raw_c / 10000.0) * 10000.0)
                high_p = round(max(open_p, close_p) * (1.0 + rng.uniform(0.004, 0.014)) / 10000.0) * 10000.0
                low_p = max(50000.0, round(min(open_p, close_p) * (1.0 - rng.uniform(0.004, 0.012)) / 10000.0) * 10000.0)
                vn_avg_p = round((close_p * (1.06 + rng.uniform(0.01, 0.045))) / 10000.0) * 10000.0
                vol = int(rng.randint(25, 140))
                running_close = close_p
                add_rows.append((pid, d_str, open_p, high_p, low_p, close_p, vn_avg_p, vol))
            if add_rows:
                cur.executemany(
                    """
                    INSERT OR REPLACE INTO market_price_history (
                        product_id, date_str, open_price, high_price, low_price, close_price, vn_market_avg_price, volume
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    add_rows
                )
                conn.commit()
        else:
            # Today's candle already exists -> sync live close/high/low with current product price
            new_high = max(float(last_r.get("high_price") or cur_price), cur_price)
            new_low = min(float(last_r.get("low_price") or cur_price), cur_price)
            vn_avg_cur = float(last_r.get("vn_market_avg_price") or round(cur_price * 1.075, -4))
            if vn_avg_cur <= cur_price * 1.015 or vn_avg_cur > cur_price * 1.38:
                vn_avg_cur = round((cur_price * 1.078) / 10000.0) * 10000.0
            if (
                abs(float(last_r.get("close_price") or 0) - cur_price) >= 1.0
                or abs(float(last_r.get("vn_market_avg_price") or 0) - vn_avg_cur) >= 1.0
            ):
                cur.execute(
                    "UPDATE market_price_history SET close_price = ?, high_price = ?, low_price = ?, vn_market_avg_price = ? WHERE id = ?",
                    (cur_price, new_high, new_low, vn_avg_cur, int(last_r["id"]))
                )
                conn.commit()

    cur.execute(
        "SELECT * FROM market_price_history WHERE product_id = ? ORDER BY date_str DESC LIMIT 30",
        (pid,)
    )
    rows_latest = list(reversed([dict(r) for r in cur.fetchall()]))
    return rows_latest


def _build_watchlist_payload_for_user(conn, user_key):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT w.*, p.name, p.price AS current_price, p.old_price, p.category, p.brand, p.image_url, p.stock
        FROM user_price_watchlist w
        LEFT JOIN products p ON w.product_id = p.id
        WHERE LOWER(w.user_id) = LOWER(?)
        ORDER BY w.is_triggered DESC, w.id DESC
        """,
        (user_key,)
    )
    items = []
    triggered_cnt = 0
    for r in cur.fetchall():
        rd = dict(r)
        pid = int(rd.get("product_id") or 1)
        cur_p = float(rd.get("current_price") or rd.get("initial_price") or 0)
        targ_p = float(rd.get("target_price") or 0)
        init_p = float(rd.get("initial_price") or cur_p)
        is_trig = 1 if (int(rd.get("is_triggered") or 0) == 1 or (cur_p > 0 and cur_p <= targ_p)) else 0
        if is_trig and int(rd.get("is_triggered") or 0) == 0:
            cur.execute("UPDATE user_price_watchlist SET is_triggered = 1, triggered_at = ? WHERE id = ?", (time.strftime("%Y-%m-%d %H:%M:%S"), int(rd["id"])))
        if is_trig:
            triggered_cnt += 1
        cat = str(rd.get("category") or "gpu")
        brand = str(rd.get("brand") or "NVIDIA")
        img = str(rd.get("image_url") or f"/api/settings/product-icon-svg?category={cat}&brand={brand}&id={pid}")
        diff_from_target = cur_p - targ_p
        drop_pct_from_init = round(((init_p - cur_p) / init_p) * 100, 1) if init_p > 0 else 0.0
        items.append({
            "id": int(rd["id"]),
            "user_id": user_key,
            "product_id": pid,
            "name": str(rd.get("name") or f"Sản phẩm công nghệ #{pid}"),
            "category": cat,
            "brand": brand,
            "image_url": img,
            "current_price": cur_p,
            "target_price": targ_p,
            "initial_price": init_p,
            "diff_from_target": diff_from_target,
            "drop_pct_from_initial": drop_pct_from_init,
            "is_triggered": bool(is_trig),
            "status_badge": "⚡ ĐÃ CHẠM GIÁ MỤC TIÊU — MUA NGAY" if is_trig else "🔔 Đang canh giá tự động 24/7",
            "triggered_at": str(rd.get("triggered_at") or ""),
            "created_at": str(rd.get("created_at") or ""),
            "product_url": f"/services/product/product-detail.html?id={pid}"
        })
    conn.commit()
    return {
        "ok": True,
        "user_id": user_key,
        "items": items,
        "watchlist": items,
        "used_quota": len(items),
        "max_quota": WATCHLIST_MAX_QUOTA,
        "remaining_quota": max(0, WATCHLIST_MAX_QUOTA - len(items)),
        "triggered_count": triggered_cnt
    }


def _ensure_stage4_auctions_and_reflex_schema(conn):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS auctions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            seller_id INTEGER NOT NULL DEFAULT 2,
            auction_type TEXT NOT NULL DEFAULT 'standard',
            title TEXT NOT NULL,
            category TEXT DEFAULT 'gpu',
            brand TEXT DEFAULT 'NVIDIA',
            image_url TEXT DEFAULT '',
            start_price REAL NOT NULL,
            current_price REAL NOT NULL,
            min_step_price REAL NOT NULL DEFAULT 200000,
            buy_now_price REAL DEFAULT NULL,
            reserve_price REAL DEFAULT NULL,
            dutch_drop_step REAL DEFAULT 50000,
            dutch_drop_interval_sec INTEGER DEFAULT 2,
            escrow_deposit_pct REAL DEFAULT 10.0,
            start_time REAL NOT NULL,
            end_time REAL NOT NULL,
            anti_snipe_window_sec INTEGER DEFAULT 10,
            anti_snipe_extend_sec INTEGER DEFAULT 30,
            anti_snipe_extensions INTEGER DEFAULT 0,
            highest_bidder_id INTEGER DEFAULT 0,
            highest_bidder_name TEXT DEFAULT '',
            total_bids INTEGER DEFAULT 0,
            winner_order_id INTEGER DEFAULT 0,
            winner_pay_token TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'ACTIVE',
            created_at TEXT DEFAULT ''
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS auction_bids (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            auction_id INTEGER NOT NULL,
            bidder_id INTEGER NOT NULL DEFAULT 13,
            bidder_name TEXT NOT NULL,
            bid_amount REAL NOT NULL,
            deposit_locked REAL NOT NULL DEFAULT 0,
            is_refunded INTEGER NOT NULL DEFAULT 0,
            anti_snipe_triggered INTEGER NOT NULL DEFAULT 0,
            bid_time TEXT DEFAULT ''
        )
        """
    )
    cur.execute("CREATE INDEX IF NOT EXISTS idx_auctions_status_type ON auctions(status, auction_type)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_auction_bids_auction_id ON auction_bids(auction_id, bid_amount DESC)")
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reflex_arena_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            hits INTEGER NOT NULL DEFAULT 0,
            avg_reflex_ms INTEGER NOT NULL DEFAULT 350,
            reward_coins INTEGER NOT NULL DEFAULT 15000,
            free_deposit_ticket INTEGER NOT NULL DEFAULT 1,
            created_at TEXT DEFAULT ''
        )
        """
    )

    cur.execute("SELECT COUNT(*) AS cnt FROM auctions")
    cnt = int((cur.fetchone() or {"cnt": 0})["cnt"] or 0)
    if cnt < 6:
        now_ts = time.time()
        now_s = time.strftime("%Y-%m-%d %H:%M:%S")
        seed_auctions = [
            # 3 Phiên Đấu giá Ký quỹ Chống cướp phút chót (standard)
            (
                1, 2, "standard",
                "Card Đồ Họa ASUS ROG Matrix Platinum GeForce RTX 4090 24GB (Bản Giới Hạn)",
                "gpu", "ASUS ROG",
                "/api/settings/product-icon-svg?category=gpu&brand=ASUS%20ROG&id=1",
                42000000.0, 44500000.0, 500000.0, 58000000.0, 42000000.0,
                0.0, 2, 10.0,
                now_ts - 600, now_ts + 3600, 10, 30, 0,
                14, "Trần Hoàng Hải (Pro Builder)", 3, 0, "", "ACTIVE", now_s
            ),
            (
                2, 7, "standard",
                "Combo Vi Xử Lý AMD Ryzen 7 9800X3D + Bo Mạch Chủ ROG Crosshair X870E Hero",
                "cpu", "AMD",
                "/api/settings/product-icon-svg?category=cpu&brand=AMD&id=2",
                21500000.0, 22800000.0, 300000.0, 29500000.0, 21500000.0,
                0.0, 2, 10.0,
                now_ts - 900, now_ts + 2400, 10, 30, 1,
                15, "Lê Quang Vinh (Esport)", 2, 0, "", "ACTIVE", now_s
            ),
            (
                3, 3, "standard",
                "Laptop Gaming MSI Titan 18 HX AI Core Ultra 9 285HX • RTX 4090 16GB • Mini-LED 4K",
                "gpu", "MSI",
                "/api/settings/product-icon-svg?category=gpu&brand=MSI&id=3",
                68000000.0, 71000000.0, 1000000.0, 89000000.0, 68000000.0,
                0.0, 2, 10.0,
                now_ts - 300, now_ts + 5400, 10, 30, 0,
                16, "Nguyễn Đức Anh (AI Lab)", 2, 0, "", "ACTIVE", now_s
            ),
            # 3 Phiên Đấu giá Ngược Giảm Giá Từng Giây (dutch)
            (
                4, 4, "dutch",
                "Card Đồ Họa GIGABYTE AORUS GeForce RTX 4080 Super Master 16GB GDDR6X",
                "gpu", "GIGABYTE",
                "/api/settings/product-icon-svg?category=gpu&brand=GIGABYTE&id=4",
                31900000.0, 29800000.0, 200000.0, 31900000.0, 23500000.0,
                40000.0, 2, 0.0,
                now_ts - 100, now_ts + 1800, 10, 30, 0,
                0, "", 0, 0, "", "ACTIVE", now_s
            ),
            (
                5, 8, "dutch",
                "Bộ Nhớ RAM Corsair Dominator Titanium RGB 64GB (2x32GB) DDR5 6600MHz",
                "ram", "Corsair",
                "/api/settings/product-icon-svg?category=ram&brand=Corsair&id=5",
                8900000.0, 8200000.0, 100000.0, 8900000.0, 5800000.0,
                20000.0, 2, 0.0,
                now_ts - 80, now_ts + 1800, 10, 30, 0,
                0, "", 0, 0, "", "ACTIVE", now_s
            ),
            (
                6, 9, "dutch",
                "Tai Nghe Không Dây Logitech G PRO X 2 Lightspeed Graphene 50mm Esport",
                "headphones", "Logitech G",
                "/api/settings/product-icon-svg?category=headphones&brand=Logitech%20G&id=6",
                5990000.0, 5450000.0, 50000.0, 5990000.0, 3790000.0,
                15000.0, 2, 0.0,
                now_ts - 60, now_ts + 1800, 10, 30, 0,
                0, "", 0, 0, "", "ACTIVE", now_s
            )
        ]
        cur.executemany(
            """
            INSERT INTO auctions (
                product_id, seller_id, auction_type, title, category, brand, image_url,
                start_price, current_price, min_step_price, buy_now_price, reserve_price,
                dutch_drop_step, dutch_drop_interval_sec, escrow_deposit_pct,
                start_time, end_time, anti_snipe_window_sec, anti_snipe_extend_sec, anti_snipe_extensions,
                highest_bidder_id, highest_bidder_name, total_bids, winner_order_id, winner_pay_token, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            seed_auctions
        )
        # Seed lịch sử đặt giá ban đầu cho phiên #1
        cur.execute("SELECT id FROM auctions WHERE auction_type = 'standard' ORDER BY id ASC LIMIT 1")
        f_auc = cur.fetchone()
        if f_auc:
            aid1 = int(f_auc["id"])
            cur.execute("SELECT COUNT(*) AS c FROM auction_bids WHERE auction_id = ?", (aid1,))
            if int((cur.fetchone() or {"c": 0})["c"] or 0) == 0:
                cur.executemany(
                    """
                    INSERT INTO auction_bids (auction_id, bidder_id, bidder_name, bid_amount, deposit_locked, is_refunded, anti_snipe_triggered, bid_time)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (aid1, 12, "Phạm Minh Tuấn", 43000000.0, 4300000.0, 1, 0, now_s),
                        (aid1, 13, "Nguyễn Hưng (VIP)", 43800000.0, 4380000.0, 1, 0, now_s),
                        (aid1, 14, "Trần Hoàng Hải (Pro Builder)", 44500000.0, 4450000.0, 0, 0, now_s)
                    ]
                )
    conn.commit()


def _compute_live_auction_dict(conn, auc_row):
    a = dict(auc_row)
    aid = int(a["id"])
    now_ts = time.time()
    end_ts = float(a.get("end_time") or (now_ts + 1800))
    start_ts = float(a.get("start_time") or (now_ts - 60))

    # Nếu phiên ACTIVE bị hết giờ quá lâu trong môi trường demo -> Tự động gia hạn thêm 30 phút để sinh viên/giảng viên luôn test được
    if a.get("status") == "ACTIVE" and end_ts <= now_ts:
        end_ts = now_ts + 1800
        start_ts = now_ts - 60
        conn.execute("UPDATE auctions SET start_time = ?, end_time = ? WHERE id = ?", (start_ts, end_ts, aid))
        conn.commit()

    rem_sec = max(0, int(end_ts - now_ts))

    if a.get("auction_type") == "dutch" and a.get("status") == "ACTIVE":
        elapsed = max(0.0, now_ts - start_ts)
        interval = max(1, int(a.get("dutch_drop_interval_sec") or 2))
        step = float(a.get("dutch_drop_step") or 30000)
        start_p = float(a.get("start_price") or 10000000)
        res_p = float(a.get("reserve_price") or (start_p * 0.7))
        ticks = int(elapsed // interval)
        live_p = max(res_p, start_p - ticks * step)
        # Nếu đã chạm giá sàn reserve_price quá lâu, tự động làm mới chu kỳ giảm giá để luôn thấy giá nhảy từng giây
        if live_p <= res_p and elapsed > 240:
            conn.execute("UPDATE auctions SET start_time = ? WHERE id = ?", (now_ts - 10, aid))
            conn.commit()
            live_p = max(res_p, start_p - 5 * step)
        a["current_price"] = round(live_p / 1000.0) * 1000.0

    cur = conn.cursor()
    cur.execute("SELECT * FROM auction_bids WHERE auction_id = ? ORDER BY bid_amount DESC, id DESC LIMIT 12", (aid,))
    bids = [dict(b) for b in cur.fetchall()]

    cur_p = float(a.get("current_price") or a.get("start_price") or 0)
    min_step = float(a.get("min_step_price") or 200000)
    dep_pct = float(a.get("escrow_deposit_pct") or 10.0)
    next_min_bid = cur_p + min_step
    next_deposit = round((next_min_bid * dep_pct) / 100.0, 0)

    a["remaining_seconds"] = rem_sec
    a["next_min_bid"] = next_min_bid
    a["next_required_deposit"] = next_deposit
    a["bids"] = bids
    return a


def _resolve_bidder_user(conn, raw_username_or_id):
    cur = conn.cursor()
    s = str(raw_username_or_id or "").strip()
    row = None
    if s.isdigit():
        cur.execute("SELECT id, username, full_name, bank_balance, coins, wallet_balance FROM users WHERE id = ?", (int(s),))
        row = cur.fetchone()
    elif s:
        cur.execute("SELECT id, username, full_name, bank_balance, coins, wallet_balance FROM users WHERE LOWER(username) = LOWER(?)", (s,))
        row = cur.fetchone()
    if not row:
        cur.execute("SELECT id, username, full_name, bank_balance, coins, wallet_balance FROM users ORDER BY id ASC LIMIT 1")
        row = cur.fetchone()
    if row:
        return dict(row)
    return {"id": 13, "username": s or "khach_hang_vip", "full_name": s or "Khách Hàng VIP", "bank_balance": 95000000.0, "coins": 95000000, "wallet_balance": 95000000.0}


def _ensure_stage5_rfq_and_blockchain_schema(conn):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rfq_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            buyer_id INTEGER NOT NULL DEFAULT 13,
            buyer_username TEXT NOT NULL DEFAULT 'khach_hang_vip',
            buyer_name TEXT NOT NULL DEFAULT 'Khách Hàng VIP',
            title TEXT NOT NULL,
            category TEXT DEFAULT 'gpu',
            max_budget REAL NOT NULL,
            qty INTEGER DEFAULT 1,
            specs_note TEXT DEFAULT '',
            status TEXT DEFAULT 'OPEN',
            awarded_offer_id INTEGER DEFAULT 0,
            awarded_order_id INTEGER DEFAULT 0,
            awarded_pay_token TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rfq_quotes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rfq_id INTEGER NOT NULL,
            seller_id INTEGER NOT NULL DEFAULT 2,
            seller_store_name TEXT NOT NULL,
            quoted_price REAL NOT NULL,
            warranty_commitment TEXT DEFAULT 'Bảo hành chính hãng 36 tháng 1 đổi 1 SOP-01',
            delivery_sla TEXT DEFAULT 'Giao Hỏa Tốc NVX 2H Miễn Phí',
            gift_bonus TEXT DEFAULT 'Tặng Giá đỡ VGA RGB & Keo tản nhiệt Thermal Grizzly',
            is_accepted INTEGER DEFAULT 0,
            created_at TEXT DEFAULT ''
        )
        """
    )

    cur.execute("SELECT COUNT(*) AS cnt FROM rfq_requests")
    cnt = int((cur.fetchone() or {"cnt": 0})["cnt"] or 0)
    if cnt == 0:
        now_s = time.strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            """
            INSERT INTO rfq_requests (
                buyer_id, buyer_username, buyer_name, title, category, max_budget, qty, specs_note, status, created_at
            ) VALUES (
                13, 'khach_hang_vip', 'Nguyễn Minh Quân (Khách Mua)',
                'Cần tìm Combo Card Đồ Họa RTX 4080 Super 16GB + Nguồn ATX 3.1 1000W',
                'gpu', 35500000.0, 1,
                'Ưu tiên hàng chính hãng Fullbox mới 100%, xuất VAT, giao hỏa tốc 2H tại TP.HCM.',
                'OPEN', ?
            )
            """,
            (now_s,)
        )
        first_rfq_id = int(cur.lastrowid)
        cur.executemany(
            """
            INSERT INTO rfq_quotes (
                rfq_id, seller_id, seller_store_name, quoted_price, warranty_commitment, delivery_sla, gift_bonus, is_accepted, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
            """,
            [
                (
                    first_rfq_id, 2, "ASUS ROG Official Flagship Mall",
                    32900000.0, "Bảo hành chính hãng 36 tháng 1 đổi 1 SOP-01",
                    "Giao Hỏa Tốc NVX 2H", "Tặng Giá đỡ VGA ROG Herculx RGB trị giá 1.290.000đ", now_s
                ),
                (
                    first_rfq_id, 3, "MSI Gaming Vietnam Official",
                    32400000.0, "Bảo hành chính hãng 36 tháng tại trung tâm MSI VN",
                    "Giao Hỏa Tốc NVX 2H", "Tặng Chuột Gaming MSI Clutch GM41 + Voucher 200K", now_s
                )
            ]
        )
    conn.commit()


def _build_rfq_requests_list_payload(conn):
    cur = conn.cursor()
    cur.execute("SELECT * FROM rfq_requests ORDER BY id DESC LIMIT 25")
    reqs = [dict(r) for r in cur.fetchall()]
    for rq in reqs:
        rid = int(rq["id"])
        cur.execute("SELECT * FROM rfq_quotes WHERE rfq_id = ? ORDER BY quoted_price ASC, id ASC", (rid,))
        offers = [dict(o) for o in cur.fetchall()]
        rq["offers"] = offers
        rq["quotes"] = offers
        rq["offers_count"] = len(offers)
        rq["lowest_quote"] = min((float(o["quoted_price"]) for o in offers), default=float(rq["max_budget"]))
    return reqs
