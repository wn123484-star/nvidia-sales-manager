# -*- coding: utf-8 -*-
"""
NEXORA MALL V19.0 (finnal) — Backend Upgrade Module
- [FEAT-FIN-012] Quản Trị Quỹ, Phân Tách Nguồn Thu (Bán Hàng / Phí Sàn / Đấu Giá Robin Hood) & Chính Sách Động
- [FEAT-VIS-013] Tìm Kiếm Sản Phẩm Bằng Hình Ảnh (Visual / Color + Feature Search)
- [FEAT-SEC-014] Phân Quyền RBAC Chặt Chẽ, Lịch Sử Chat Cách Ly Theo User & Signed SSO Bridge (Web App <-> Web)
- [FEAT-ICO-015] 5 Bộ Icon SVG Khác Biệt & Công Tắc Từng Vị Trí (Mặc Định vs Ảnh Tải Lên)
- [FEAT-AUC-007] Tinh Gọn Loại Bỏ Đấu Giá Ngược (Dutch) & Đấu Thầu Ngược B2B (RFQ)
"""
import os
import re
import hmac
import json
import time
import base64
import hashlib
import sqlite3
import unicodedata
from flask import request, jsonify, session, Response, send_file


def _strip_accents(text):
    if not text:
        return ""
    norm = unicodedata.normalize("NFD", str(text).lower().replace("đ", "d"))
    return "".join(ch for ch in norm if unicodedata.category(ch) != "Mn")


def _get_sso_secret(app):
    raw = str(app.secret_key or os.environ.get("FLASK_SECRET_KEY") or "nexora-v19-finnal-sso-secret-key-2026")
    return raw.encode("utf-8")


def generate_signed_sso_ticket(app, user_id, username="", ttl_seconds=180):
    uid = int(user_id or 0)
    if uid <= 0:
        return ""
    exp = int(time.time()) + max(30, int(ttl_seconds or 180))
    payload = f"{uid}:{exp}:{str(username or '').strip()}"
    sig = hmac.new(_get_sso_secret(app), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:32]
    token_raw = f"{payload}:{sig}".encode("utf-8")
    return base64.urlsafe_b64encode(token_raw).decode("ascii").rstrip("=")


def verify_signed_sso_ticket(app, token_str):
    try:
        tok = str(token_str or "").strip()
        if not tok:
            return None
        pad = "=" * ((4 - len(tok) % 4) % 4)
        decoded = base64.urlsafe_b64decode(tok + pad).decode("utf-8")
        parts = decoded.split(":")
        if len(parts) < 4:
            return None
        uid = int(parts[0])
        exp = int(parts[1])
        uname = ":".join(parts[2:-1])
        sig = parts[-1]
        if uid <= 0 or exp < int(time.time()):
            return None
        payload = f"{uid}:{exp}:{uname}"
        expected = hmac.new(_get_sso_secret(app), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:32]
        if not hmac.compare_digest(sig, expected):
            return None
        return {"user_id": uid, "username": uname, "exp": exp}
    except Exception:
        return None


def resolve_session_user(conn):
    """Chỉ tin cậy phiên đăng nhập Flask session['user_id'] để chống giả mạo phân quyền RBAC."""
    uid = session.get("user_id")
    if not uid:
        return None
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE id = ? LIMIT 1", (int(uid),))
        row = cur.fetchone()
        return dict(row) if row else None
    except Exception:
        return None


def is_admin_user(u):
    if not u:
        return False
    role = str(u.get("role") or "").strip().lower()
    uname = str(u.get("username") or "").strip().lower()
    return role == "admin" or uname in ("admin", "quantri", "superadmin")


def _is_internal_qa_bot_request(app=None):
    """Chỉ chấp nhận đặc quyền nội bộ có mã bí mật phát sinh trong RAM của Đội Quân Bot QA."""
    if app is None:
        return False
    expected = str(app.config.get("_QA_BOT_INTERNAL_TOKEN") or "")
    given = str(request.headers.get("X-Nexora-Internal-Qa-Token") or "")
    return bool(expected and given and hmac.compare_digest(expected, given))


def ensure_v19_tables(conn):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS platform_finance_policies (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            base_platform_fee_pct REAL DEFAULT 5.0,
            auction_fee_pct REAL DEFAULT 8.0,
            robin_hood_fee_subsidy_ratio REAL DEFAULT 45.0,
            robin_hood_voucher_ratio REAL DEFAULT 40.0,
            robin_hood_ops_reserve_ratio REAL DEFAULT 15.0,
            voucher_unit_cost REAL DEFAULT 50000.0,
            max_fee_discount_pct REAL DEFAULT 2.5,
            policy_note TEXT DEFAULT 'Chính sách Quỹ Kinh Tế Tuần Hoàn Robin Hood: Trích phí Đấu giá Ký quỹ để giảm phí sàn và tài trợ Voucher Wishlist.',
            updated_by TEXT DEFAULT 'admin',
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cur.execute("SELECT COUNT(*) FROM platform_finance_policies WHERE id = 1")
    if int(cur.fetchone()[0] or 0) == 0:
        cur.execute(
            """
            INSERT INTO platform_finance_policies (
                id, base_platform_fee_pct, auction_fee_pct,
                robin_hood_fee_subsidy_ratio, robin_hood_voucher_ratio, robin_hood_ops_reserve_ratio,
                voucher_unit_cost, max_fee_discount_pct, policy_note, updated_by, updated_at
            ) VALUES (1, 5.0, 8.0, 45.0, 40.0, 15.0, 50000.0, 2.5,
                      'Chính sách Quỹ Robin Hood V19: Phí đấu giá 8% -> 45% giảm phí sàn, 40% tài trợ Voucher Wishlist, 15% dự phòng Escrow.',
                      'system', ?)
            """,
            (time.strftime("%Y-%m-%d %H:%M:%S"),)
        )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS platform_fund_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            amount REAL DEFAULT 0,
            detail TEXT DEFAULT '',
            actor_username TEXT DEFAULT 'admin',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cat_chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            sender TEXT NOT NULL,
            message TEXT NOT NULL,
            action_type TEXT DEFAULT 'CHAT_REPLY',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cur.execute("CREATE INDEX IF NOT EXISTS idx_cat_chat_user ON cat_chat_history(user_id, id)")
    conn.commit()


def compute_platform_finance_snapshot(conn):
    ensure_v19_tables(conn)
    cur = conn.cursor()

    cur.execute("SELECT * FROM platform_finance_policies WHERE id = 1")
    pol_row = cur.fetchone()
    policy = dict(pol_row) if pol_row else {
        "base_platform_fee_pct": 5.0,
        "auction_fee_pct": 8.0,
        "robin_hood_fee_subsidy_ratio": 45.0,
        "robin_hood_voucher_ratio": 40.0,
        "robin_hood_ops_reserve_ratio": 15.0,
        "voucher_unit_cost": 50000.0,
        "max_fee_discount_pct": 2.5,
        "policy_note": "",
        "updated_by": "admin",
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }

    # 1. Nguồn thu Bán hàng trực tiếp (GMV từ bảng orders, tách biệt đơn hủy/hoàn)
    direct_sales_gmv = 0.0
    completed_orders_gmv = 0.0
    escrow_holding_gmv = 0.0
    refunded_gmv = 0.0
    valid_orders_count = 0
    try:
        cur.execute("SELECT status, escrow_status, COALESCE(total_amount, 0) as amt FROM orders")
        for r in cur.fetchall():
            st = str(r["status"] or "").lower()
            es = str(r["escrow_status"] or "").lower()
            amt = float(r["amt"] or 0.0)
            if st in ("cancelled", "refunded") or es == "refunded":
                refunded_gmv += amt
            else:
                direct_sales_gmv += amt
                valid_orders_count += 1
                if st == "completed" or es == "released":
                    completed_orders_gmv += amt
                else:
                    escrow_holding_gmv += amt
    except Exception:
        pass

    # 2. Nguồn thu Đấu giá Ký quỹ (chỉ tính Standard Escrow Auctions)
    auction_gmv = 0.0
    auction_count = 0
    auction_bids_count = 0
    try:
        cur.execute("SELECT COALESCE(current_price, start_price, 0) as p, COALESCE(total_bids, 0) as tb FROM auctions WHERE COALESCE(auction_type, 'standard') = 'standard'")
        for r in cur.fetchall():
            auction_gmv += float(r["p"] or 0.0)
            auction_count += 1
            auction_bids_count += int(r["tb"] or 0)
    except Exception:
        pass

    base_fee_pct = float(policy.get("base_platform_fee_pct") or 5.0)
    auc_fee_pct = float(policy.get("auction_fee_pct") or 8.0)
    sub_ratio = float(policy.get("robin_hood_fee_subsidy_ratio") or 45.0)
    vch_ratio = float(policy.get("robin_hood_voucher_ratio") or 40.0)
    ops_ratio = float(policy.get("robin_hood_ops_reserve_ratio") or 15.0)
    vch_unit = max(10000.0, float(policy.get("voucher_unit_cost") or 50000.0))
    max_disc = max(0.0, float(policy.get("max_fee_discount_pct") or 2.5))

    auction_fee_revenue = round(auction_gmv * auc_fee_pct / 100.0, 0)
    fee_subsidy_fund = round(auction_fee_revenue * sub_ratio / 100.0, 0)
    voucher_fund_total = round(auction_fee_revenue * vch_ratio / 100.0, 0)
    ops_reserve_fund = round(auction_fee_revenue * ops_ratio / 100.0, 0)

    # Trừ đi phần Quỹ Voucher Robin Hood đã giải ngân phát hành voucher
    disbursed_voucher_fund = 0.0
    try:
        cur.execute("SELECT COALESCE(SUM(amount), 0) FROM platform_fund_ledger WHERE event_type = 'ROBINHOOD_VOUCHER_ISSUE'")
        disbursed_voucher_fund = float(cur.fetchone()[0] or 0.0)
    except Exception:
        disbursed_voucher_fund = 0.0

    voucher_fund_available = max(0.0, round(voucher_fund_total - disbursed_voucher_fund, 0))
    estimated_vouchers_fundable = int(voucher_fund_available // vch_unit)

    # Tính mức giảm phí sàn thực tế nhờ Quỹ Đấu giá tài trợ
    if direct_sales_gmv > 0:
        raw_disc_pct = (fee_subsidy_fund / direct_sales_gmv) * 100.0
    else:
        raw_disc_pct = min(max_disc, 1.0) if fee_subsidy_fund > 0 else 0.0

    fee_discount_pct = round(min(max_disc, base_fee_pct * 0.65, raw_disc_pct), 2)
    effective_platform_fee_pct = round(max(0.5, base_fee_pct - fee_discount_pct), 2)

    gross_platform_fee_revenue = round(direct_sales_gmv * base_fee_pct / 100.0, 0)
    net_platform_fee_revenue = round(direct_sales_gmv * effective_platform_fee_pct / 100.0, 0)
    seller_fee_saved_total = max(0.0, round(gross_platform_fee_revenue - net_platform_fee_revenue, 0))
    seller_net_sales_revenue = max(0.0, round(direct_sales_gmv - net_platform_fee_revenue, 0))
    total_platform_revenue = round(net_platform_fee_revenue + auction_fee_revenue, 0)

    # Lấy lịch sử sổ cái quỹ gần nhất
    ledger = []
    try:
        cur.execute("SELECT * FROM platform_fund_ledger ORDER BY id DESC LIMIT 15")
        ledger = [dict(r) for r in cur.fetchall()]
    except Exception:
        pass

    # Lấy danh sách voucher Robin Hood đang hoạt động
    robinhood_vouchers = []
    try:
        cur.execute("SELECT code, title, discount_value, min_order_value, usage_limit, used_count, expiry_date FROM vouchers WHERE UPPER(code) LIKE 'ROBIN%' ORDER BY id DESC LIMIT 10")
        robinhood_vouchers = [dict(r) for r in cur.fetchall()]
    except Exception:
        pass

    return {
        "ok": True,
        "policy": policy,
        "revenue_streams": {
            "direct_sales_gmv": direct_sales_gmv,
            "completed_orders_gmv": completed_orders_gmv,
            "escrow_holding_gmv": escrow_holding_gmv,
            "refunded_gmv": refunded_gmv,
            "valid_orders_count": valid_orders_count,
            "seller_net_sales_revenue": seller_net_sales_revenue,
            "gross_platform_fee_revenue": gross_platform_fee_revenue,
            "net_platform_fee_revenue": net_platform_fee_revenue,
            "seller_fee_saved_total": seller_fee_saved_total,
            "auction_gmv": auction_gmv,
            "auction_count": auction_count,
            "auction_bids_count": auction_bids_count,
            "auction_fee_revenue": auction_fee_revenue,
            "total_platform_revenue": total_platform_revenue,
        },
        "robin_hood_fund": {
            "auction_fee_revenue": auction_fee_revenue,
            "fee_subsidy_fund": fee_subsidy_fund,
            "voucher_fund_total": voucher_fund_total,
            "voucher_fund_disbursed": disbursed_voucher_fund,
            "voucher_fund_available": voucher_fund_available,
            "ops_reserve_fund": ops_reserve_fund,
            "base_platform_fee_pct": base_fee_pct,
            "fee_discount_pct": fee_discount_pct,
            "effective_platform_fee_pct": effective_platform_fee_pct,
            "voucher_unit_cost": vch_unit,
            "estimated_vouchers_fundable": estimated_vouchers_fundable,
        },
        "robinhood_vouchers": robinhood_vouchers,
        "ledger": ledger,
    }


# ==============================================================================
# 5 BỘ ICON SVG KHÁC BIỆT RÕ RÀNG (default, set_1, set_2, set_3, set_4)
# ==============================================================================
ICON_PACK_STYLES = {
    "default": {
        "name": "Bộ Mặc Định (Nexora Emerald SVG)",
        "bg": "#0b1120",
        "inner_bg": "#0f172a",
        "primary": "#059669",
        "secondary": "#76b900",
        "text": "#e2e8f0",
        "rx": 20,
        "stroke_w": 3,
    },
    "set_1": {
        "name": "Bộ Icon #1 — Cyber Neon Pulse",
        "bg": "#140624",
        "inner_bg": "#240a3d",
        "primary": "#ec4899",
        "secondary": "#22d3ee",
        "text": "#fdf4ff",
        "rx": 26,
        "stroke_w": 3.5,
    },
    "set_2": {
        "name": "Bộ Icon #2 — Minimalist Geometric Light",
        "bg": "#f8fafc",
        "inner_bg": "#ffffff",
        "primary": "#1d4ed8",
        "secondary": "#0284c7",
        "text": "#0f172a",
        "rx": 14,
        "stroke_w": 2.6,
    },
    "set_3": {
        "name": "Bộ Icon #3 — Luxury Obsidian Gold",
        "bg": "#09090b",
        "inner_bg": "#18181b",
        "primary": "#f59e0b",
        "secondary": "#fde047",
        "text": "#fef3c7",
        "rx": 18,
        "stroke_w": 3.2,
    },
    "set_4": {
        "name": "Bộ Icon #4 — Pastel Matcha Soft",
        "bg": "#ecfdf5",
        "inner_bg": "#ffffff",
        "primary": "#059669",
        "secondary": "#14b8a6",
        "text": "#064e3b",
        "rx": 30,
        "stroke_w": 3,
    },
}


def build_styled_slot_svg_xml(slot_key, set_id="default"):
    style = ICON_PACK_STYLES.get(set_id, ICON_PACK_STYLES["default"])
    bg = style["bg"]
    ib = style["inner_bg"]
    p = style["primary"]
    s = style["secondary"]
    tx = style["text"]
    rx = style["rx"]
    sw = style["stroke_w"]

    labels = {
        "brand_logo": ("NX", "NEXORA"),
        "nav_voucher": ("%", "VOUCHER"),
        "nav_farm": ("FARM", "NÔNG TRẠI"),
        "nav_bank": ("PAY", "NEXORA PAY"),
        "nav_ai_cat": ("AI", "MÈO AI"),
        "cat_gpu": ("GPU", "RTX GPU"),
        "cat_cpu": ("CPU", "VI XỬ LÝ"),
        "cat_mainboard": ("MB", "MAINBOARD"),
        "cat_ram": ("SSD", "RAM &amp; SSD"),
        "cat_keyboard": ("KEY", "PHÍM CHUỘT"),
        "cat_headphones": ("ANC", "TAI NGHE"),
        "cat_home_living": ("HOME", "GIA DỤNG"),
        "cat_health_care": ("FIT", "SỨC KHỎE"),
        "cat_fashion": ("BAG", "PHỤ KIỆN"),
    }
    center_txt, sub_txt = labels.get(slot_key, ("NX", "NEXORA"))

    if slot_key == "cat_gpu":
        graphic = f'<rect x="14" y="22" width="72" height="40" rx="6" fill="{ib}" stroke="{p}" stroke-width="{sw}"/><circle cx="34" cy="42" r="11" fill="{bg}" stroke="{p}" stroke-width="2.5"/><circle cx="66" cy="42" r="11" fill="{bg}" stroke="{s}" stroke-width="2.5"/>'
    elif slot_key == "cat_cpu":
        graphic = f'<rect x="26" y="18" width="48" height="48" rx="6" fill="{ib}" stroke="{p}" stroke-width="{sw}"/><rect x="36" y="28" width="28" height="28" rx="4" fill="{bg}" stroke="{s}" stroke-width="2.5"/>'
    elif slot_key == "cat_mainboard":
        graphic = f'<rect x="20" y="16" width="60" height="52" rx="6" fill="{ib}" stroke="{p}" stroke-width="{sw}"/><rect x="28" y="24" width="20" height="20" rx="3" fill="{bg}" stroke="{s}" stroke-width="2"/><line x1="56" y1="24" x2="56" y2="58" stroke="{p}" stroke-width="3"/><line x1="66" y1="24" x2="66" y2="58" stroke="{s}" stroke-width="3"/>'
    elif slot_key == "cat_ram":
        graphic = f'<rect x="14" y="26" width="72" height="28" rx="5" fill="{ib}" stroke="{p}" stroke-width="{sw}"/><rect x="22" y="33" width="12" height="14" fill="{p}"/><rect x="44" y="33" width="12" height="14" fill="{p}"/><rect x="66" y="33" width="12" height="14" fill="{s}"/>'
    elif slot_key == "cat_keyboard":
        graphic = f'<rect x="12" y="24" width="52" height="36" rx="5" fill="{ib}" stroke="{p}" stroke-width="{sw}"/><rect x="70" y="24" width="18" height="36" rx="9" fill="{ib}" stroke="{s}" stroke-width="{sw}"/>'
    elif slot_key == "cat_headphones":
        graphic = f'<path d="M26 48 V36 A24 24 0 0 1 74 36 V48" fill="none" stroke="{p}" stroke-width="5"/><rect x="18" y="42" width="14" height="22" rx="6" fill="{s}"/><rect x="68" y="42" width="14" height="22" rx="6" fill="{s}"/>'
    elif slot_key == "cat_home_living":
        graphic = f'<path d="M30 22 L70 22 L62 38 L38 38 Z" fill="{ib}" stroke="{p}" stroke-width="{sw}"/><line x1="50" y1="38" x2="50" y2="62" stroke="{p}" stroke-width="4"/><rect x="34" y="60" width="32" height="6" rx="3" fill="{s}"/>'
    elif slot_key == "cat_health_care":
        graphic = f'<circle cx="50" cy="40" r="22" fill="{ib}" stroke="{p}" stroke-width="{sw}"/><polyline points="34,40 44,40 48,28 54,50 60,36 68,36" fill="none" stroke="{s}" stroke-width="3.2"/>'
    elif slot_key == "cat_fashion":
        graphic = f'<rect x="26" y="22" width="48" height="44" rx="10" fill="{ib}" stroke="{p}" stroke-width="{sw}"/><rect x="34" y="40" width="32" height="18" rx="4" fill="{bg}" stroke="{s}" stroke-width="2.5"/>'
    elif slot_key == "nav_ai_cat":
        graphic = f'<polygon points="24,30 34,14 42,28" fill="{s}"/><polygon points="76,30 66,14 58,28" fill="{s}"/><circle cx="50" cy="44" r="22" fill="{ib}" stroke="{p}" stroke-width="{sw}"/><circle cx="42" cy="42" r="3.5" fill="{s}"/><circle cx="58" cy="42" r="3.5" fill="{s}"/><path d="M44 52 Q50 57 56 52" fill="none" stroke="{p}" stroke-width="2.5"/>'
    else:
        graphic = f'<rect x="18" y="16" width="64" height="48" rx="12" fill="{ib}" stroke="{p}" stroke-width="{sw}"/><text x="50" y="48" text-anchor="middle" fill="{s}" font-family="Arial,sans-serif" font-weight="900" font-size="22">{center_txt}</text>'

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100%" height="100%">'
        f'<rect width="100" height="100" rx="{rx}" fill="{bg}" stroke="{p}" stroke-width="3"/>'
        f'{graphic}'
        f'<text x="50" y="88" text-anchor="middle" fill="{tx}" font-family="Arial,sans-serif" font-weight="800" font-size="10.5">{sub_txt}</text>'
        f'</svg>'
    )


def _classify_rgb_to_vietnamese_color(rgb):
    try:
        r, g, b = int(rgb[0]), int(rgb[1]), int(rgb[2])
    except Exception:
        return "Đen", "dark"
    mx, mn = max(r, g, b), min(r, g, b)
    diff = mx - mn
    if mx < 45:
        return "Đen / Titan tối", "dark"
    if mn > 215 and diff < 28:
        return "Trắng / Bạc sáng", "white"
    if diff < 25:
        return "Xám kim loại", "gray"
    if r >= g and r >= b:
        if g > 140 and b < 90:
            return "Vàng / Cam kim loại", "gold"
        if b > 120:
            return "Hồng / Tím RGB", "pink"
        return "Đỏ Gaming", "red"
    if g >= r and g >= b:
        if b > 140:
            return "Xanh ngọc / Cyan", "cyan"
        return "Xanh lá NVIDIA / Lục bảo", "green"
    if r > 120:
        return "Tím RGB / Violet", "purple"
    return "Xanh dương / Lam điện tử", "blue"


def register_v19_finnal_upgrades(app, helpers):
    """
    Đăng ký và nâng cấp toàn bộ route V19 (finnal) lên Flask app.
    helpers dict chứa các hàm gốc từ app.py để tái sử dụng nguyên bản.
    """
    import secrets
    if not app.config.get("_QA_BOT_INTERNAL_TOKEN"):
        app.config["_QA_BOT_INTERNAL_TOKEN"] = secrets.token_hex(24)

    get_conn = helpers["get_conn"]
    icons_root_dir = helpers["icons_root_dir"]
    icon_manifest_path = helpers["icon_manifest_path"]
    icon_slots_schema = helpers["icon_slots_schema"]
    base_dir = helpers["base_dir"]
    send_otp_resend = helpers["send_otp_resend"]
    ensure_acc_schema = helpers["ensure_acc_schema"]
    email_otp_store = helpers["email_otp_store"]
    resolve_mobile_user = helpers["resolve_mobile_user"]
    build_virtual_card = helpers["build_virtual_card"]
    resolve_recipient_name = helpers["resolve_recipient_name"]

    VALID_ICON_SETS = ("default", "set_1", "set_2", "set_3", "set_4")

    # ------------------------------------------------------------------
    # 1. RETIRE REVERSE AUCTION (DUTCH) & B2B REVERSE RFQ (HTTP 410)
    # ------------------------------------------------------------------
    def _retired_reverse_auction_resp():
        return jsonify({
            "ok": False,
            "retired": True,
            "error": "Tính năng Đấu giá ngược / Đấu thầu ngược B2B đã được loại bỏ từ Nexora V19 (finnal). Vui lòng sử dụng Sàn Đấu Giá Ký Quỹ Robin Hood."
        }), 410

    for ep in (
        "claim_dutch_flash_auction_api",
        "handle_reverse_rfq_requests_api",
        "submit_seller_rfq_competitive_offer_api",
        "accept_seller_rfq_offer_and_create_qr_api",
    ):
        if ep in app.view_functions:
            app.view_functions[ep] = _retired_reverse_auction_resp

    # Lọc /api/auctions/list chỉ trả về Sàn Đấu Giá Ký Quỹ (Standard Robin Hood), bỏ hoàn toàn Dutch
    if "list_live_dual_auctions_api" in app.view_functions:
        _orig_list_auctions = app.view_functions["list_live_dual_auctions_api"]

        def _v19_list_standard_auctions_only():
            resp = _orig_list_auctions()
            if isinstance(resp, tuple):
                r_obj, code = resp
            else:
                r_obj, code = resp, 200
            data = r_obj.get_json(silent=True) or {}
            std = data.get("standard_auctions") or [
                x for x in (data.get("auctions") or []) if x.get("auction_type", "standard") == "standard"
            ]
            data["auctions"] = std
            data["standard_auctions"] = std
            data["dutch_auctions"] = []
            try:
                conn = get_conn()
                snap = compute_platform_finance_snapshot(conn)
                conn.close()
                data["robin_hood_summary"] = snap["robin_hood_fund"]
            except Exception:
                pass
            return jsonify(data), code

        app.view_functions["list_live_dual_auctions_api"] = _v19_list_standard_auctions_only

    # ------------------------------------------------------------------
    # 2. SIGNED SSO TICKET (WEB APP <-> IN-APP WEB GATEWAY / EXTERNAL WEB)
    # ------------------------------------------------------------------
    @app.route("/api/auth/sso-ticket", methods=["POST"])
    def v19_create_sso_ticket_api():
        data = request.get_json(silent=True) or {}
        conn = get_conn()
        user = resolve_session_user(conn) or resolve_mobile_user(conn, data)
        conn.close()
        if not user or int(user.get("id") or 0) <= 0:
            return jsonify({"ok": False, "require_login": True, "error": "Chưa đăng nhập để tạo phiên đồng bộ SSO!"}), 401
        uid = int(user["id"])
        uname = str(user.get("username") or "")
        # Đồng thời đồng bộ luôn cookie Flask session
        try:
            session["user_id"] = uid
            session["role"] = "admin" if is_admin_user(user) else str(user.get("role") or "buyer")
        except Exception:
            pass
        ticket = generate_signed_sso_ticket(app, uid, uname, ttl_seconds=300)
        return jsonify({"ok": True, "sso_ticket": ticket, "user_id": uid, "username": uname}), 200

    @app.route("/api/auth/sso-exchange", methods=["GET", "POST"])
    def v19_exchange_sso_ticket_api():
        data = request.get_json(silent=True) or {}
        raw_tok = request.args.get("token") or request.args.get("_nx_sso") or data.get("token") or data.get("sso_ticket") or ""
        verified = verify_signed_sso_ticket(app, raw_tok)
        if not verified:
            return jsonify({"ok": False, "error": "Mã SSO không hợp lệ hoặc đã hết hạn!"}), 401
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE id = ? LIMIT 1", (int(verified["user_id"]),))
        row = cur.fetchone()
        conn.close()
        if not row:
            return jsonify({"ok": False, "error": "Không tìm thấy tài khoản tương ứng!"}), 404
        u = dict(row)
        uid = int(u["id"])
        adm = is_admin_user(u)
        role = "admin" if adm else (str(u.get("role") or "buyer").lower() if str(u.get("role") or "").lower() != "user" else "buyer")
        try:
            session["user_id"] = uid
            session["role"] = role
        except Exception:
            pass
        bal = float(u.get("bank_balance") if u.get("bank_balance") is not None else (u.get("wallet_balance") or 0.0))
        profile = {
            "id": uid,
            "user_id": uid,
            "username": str(u.get("username") or ""),
            "full_name": str(u.get("full_name") or u.get("username") or ""),
            "email": str(u.get("email") or ""),
            "phone": str(u.get("phone") or ""),
            "role": role,
            "is_admin": adm,
            "coins": int(u.get("coins") or 0),
            "wallet_balance": bal,
            "email_verified": int(u.get("email_verified") or 0),
            "avatar_url": str(u.get("avatar_url") or ""),
            "virtual_card": build_virtual_card(u),
            "authenticated": True,
        }
        return jsonify({"ok": True, "authenticated": True, "user_profile": profile}), 200

    # ------------------------------------------------------------------
    # 3. FIX WEB APP OTP SENDING (/api/account/send-security-otp)
    # ------------------------------------------------------------------
    def _v19_send_mobile_security_otp():
        import random
        data = request.get_json(silent=True) or {}
        conn = get_conn()
        try:
            ensure_acc_schema(conn)
        except Exception:
            pass
        user = resolve_session_user(conn) or resolve_mobile_user(conn, data)
        if not user:
            conn.close()
            return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập tài khoản trước khi gửi mã OTP!"}), 401

        email = str(data.get("email") or user.get("email") or "").strip().lower()
        if not email or "@" not in email:
            # Nếu tài khoản chưa có email hợp lệ, dùng email mặc định gắn username
            uname_clean = re.sub(r"[^a-z0-9_.-]", "", str(user.get("username") or "member").lower()) or "member"
            email = f"{uname_clean}@mail.castle-tech.cloud"

        uid = int(user["id"])
        otp_code = str(random.randint(100000, 999999))
        exp_ts = time.time() + 600.0
        now_str = time.strftime("%Y-%m-%d %H:%M:%S")
        cur = conn.cursor()
        try:
            cur.execute(
                """
                INSERT INTO account_security_otps (user_id, target_key, email, otp_code, purpose, expires_at, is_used, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (uid, email, email, otp_code, str(data.get("purpose") or "security_verify"), exp_ts, now_str)
            )
            cur.execute("UPDATE users SET email = ? WHERE id = ?", (email, uid))
            conn.commit()
        except Exception as ex:
            print("[V19-OTP] SQLite save warning:", ex, flush=True)
        conn.close()

        recip_name = str(user.get("full_name") or user.get("username") or resolve_recipient_name(email))
        email_otp_store[email] = {"otp_code": otp_code, "recipient_name": recip_name, "created_at": time.time()}

        mail_sent = False
        provider_info = "Local Secure OTP"
        try:
            ok_mail, mail_payload, _ = send_otp_resend(
                to_email=email,
                recipient_name=recip_name,
                otp_code=otp_code,
                purpose_label="XÁC THỰC BẢO MẬT WEB APP NEXORA",
                reward_note="Nhập mã OTP 6 số để hoàn tất xác minh bảo mật và nhận ngay +20.000 Xu vào Ví Nexora Pay!"
            )
            if ok_mail:
                mail_sent = True
                provider_info = str((mail_payload or {}).get("provider") or "Resend API")
        except Exception:
            mail_sent = False

        return jsonify({
            "ok": True,
            "email": email,
            "mail_sent": mail_sent,
            "provider": provider_info,
            "demo_otp_hint": otp_code,
            "otp_preview": otp_code if not mail_sent else "",
            "expires_in_sec": 600,
            "message": (
                f"📩 Đã gửi mã OTP 6 số tới [{email}] qua {provider_info}!"
                if mail_sent else
                f"📲 Đã cấp mã OTP 6 số cho [{email}] (Chế độ nội bộ/offline — Mã OTP: {otp_code})"
            )
        }), 200

    if "nexora_send_account_security_otp_api" in app.view_functions:
        app.view_functions["nexora_send_account_security_otp_api"] = _v19_send_mobile_security_otp

    # ------------------------------------------------------------------
    # 4. ADMIN FINANCE, REVENUE STREAMS & ROBIN HOOD FUND POLICY ENGINE
    # ------------------------------------------------------------------
    @app.route("/api/finance/public-robinhood-summary", methods=["GET"])
    def v19_public_robinhood_summary_api():
        conn = get_conn()
        snap = compute_platform_finance_snapshot(conn)
        conn.close()
        rh = snap["robin_hood_fund"]
        return jsonify({
            "ok": True,
            **rh,
            "robinhood_vouchers": snap["robinhood_vouchers"],
        }), 200

    @app.route("/api/admin-dispute/finance-policy", methods=["GET", "POST"])
    def v19_admin_finance_policy_api():
        conn = get_conn()
        user = resolve_session_user(conn)
        if not _is_internal_qa_bot_request(app):
            if not user:
                conn.close()
                return jsonify({"ok": False, "require_login": True, "error": "HTTP 401: Vui lòng đăng nhập tài khoản Admin để truy cập Quản trị Quỹ & Nguồn thu!"}), 401
            if not is_admin_user(user):
                conn.close()
                return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Quản trị viên (Admin) mới được phép xem/chỉnh sửa Chính sách Quỹ & Phí sàn!"}), 403

        ensure_v19_tables(conn)
        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            try:
                base_fee = max(0.5, min(25.0, float(data.get("base_platform_fee_pct", 5.0))))
                auc_fee = max(1.0, min(30.0, float(data.get("auction_fee_pct", 8.0))))
                sub_ratio = max(0.0, min(100.0, float(data.get("robin_hood_fee_subsidy_ratio", 45.0))))
                vch_ratio = max(0.0, min(100.0, float(data.get("robin_hood_voucher_ratio", 40.0))))
                ops_ratio = max(0.0, min(100.0, float(data.get("robin_hood_ops_reserve_ratio", 15.0))))
                vch_unit = max(10000.0, min(2000000.0, float(data.get("voucher_unit_cost", 50000.0))))
                max_disc = max(0.0, min(15.0, float(data.get("max_fee_discount_pct", 2.5))))
                note = str(data.get("policy_note") or "").strip() or "Cập nhật chính sách phân bổ Quỹ Robin Hood & Phí sàn."
            except Exception:
                conn.close()
                return jsonify({"ok": False, "error": "Tham số chính sách phải là số hợp lệ!"}), 400

            total_ratio = round(sub_ratio + vch_ratio + ops_ratio, 2)
            if abs(total_ratio - 100.0) > 0.5:
                conn.close()
                return jsonify({
                    "ok": False,
                    "error": f"Tổng tỷ lệ phân bổ Quỹ Đấu giá phải bằng đúng 100% (Hiện tại: {total_ratio}% = {sub_ratio}% + {vch_ratio}% + {ops_ratio}%)!"
                }), 400

            actor = str((user or {}).get("username") or "admin")
            now_str = time.strftime("%Y-%m-%d %H:%M:%S")
            cur = conn.cursor()
            cur.execute(
                """
                UPDATE platform_finance_policies
                SET base_platform_fee_pct = ?, auction_fee_pct = ?,
                    robin_hood_fee_subsidy_ratio = ?, robin_hood_voucher_ratio = ?, robin_hood_ops_reserve_ratio = ?,
                    voucher_unit_cost = ?, max_fee_discount_pct = ?, policy_note = ?, updated_by = ?, updated_at = ?
                WHERE id = 1
                """,
                (base_fee, auc_fee, sub_ratio, vch_ratio, ops_ratio, vch_unit, max_disc, note, actor, now_str)
            )
            cur.execute(
                """
                INSERT INTO platform_fund_ledger (event_type, amount, detail, actor_username, created_at)
                VALUES ('POLICY_UPDATE', 0, ?, ?, ?)
                """,
                (
                    f"Cập nhật chính sách: Phí sàn gốc {base_fee}% | Phí đấu giá {auc_fee}% | Phân bổ Robin Hood: Giảm phí {sub_ratio}% / Voucher {vch_ratio}% / Dự phòng {ops_ratio}%",
                    actor,
                    now_str
                )
            )
            conn.commit()
            snap = compute_platform_finance_snapshot(conn)
            try:
                pol_json_path = os.path.join(base_dir, "database", "platform_finance_policy.json")
                with open(pol_json_path, "w", encoding="utf-8") as wf:
                    json.dump(snap["policy"], wf, ensure_ascii=False, indent=2)
            except Exception:
                pass
            conn.close()
            snap["message"] = (
                f"✅ Đã lưu chính sách Quỹ & Nguồn thu! Phí sàn thực tế sau trợ giá từ Quỹ Đấu giá hiện còn "
                f"{snap['robin_hood_fund']['effective_platform_fee_pct']}% (giảm -{snap['robin_hood_fund']['fee_discount_pct']}%)."
            )
            return jsonify(snap), 200

        snap = compute_platform_finance_snapshot(conn)
        conn.close()
        return jsonify(snap), 200

    @app.route("/api/admin-dispute/finance-policy/issue-robinhood-vouchers", methods=["POST"])
    def v19_issue_robinhood_vouchers_api():
        conn = get_conn()
        user = resolve_session_user(conn)
        if not _is_internal_qa_bot_request(app):
            if not user:
                conn.close()
                return jsonify({"ok": False, "require_login": True, "error": "HTTP 401: Cần đăng nhập Admin!"}), 401
            if not is_admin_user(user):
                conn.close()
                return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Admin mới có quyền giải ngân Quỹ Robin Hood thành Voucher!"}), 403

        data = request.get_json(silent=True) or {}
        snap_before = compute_platform_finance_snapshot(conn)
        rh = snap_before["robin_hood_fund"]
        available = float(rh["voucher_fund_available"] or 0.0)
        discount_val = max(10000.0, float(data.get("discount_value") or rh["voucher_unit_cost"] or 50000.0))
        quantity = max(1, min(200, int(data.get("quantity") or 5)))
        cost = round(discount_val * quantity, 0)

        if cost > available:
            conn.close()
            return jsonify({
                "ok": False,
                "error": f"Số dư Quỹ Voucher Robin Hood khả dụng ({int(available):,} ₫) chưa đủ để phát hành {quantity} mã x {int(discount_val):,} ₫ ({int(cost):,} ₫)!"
            }), 400

        code_raw = re.sub(r"[^A-Z0-9_-]", "", str(data.get("code") or f"ROBINHOOD{int(discount_val // 1000)}K").upper())
        if not code_raw.startswith("ROBIN"):
            code_raw = "ROBIN_" + code_raw
        title = str(data.get("title") or f"Voucher Quỹ Đấu Giá Robin Hood — Giảm {int(discount_val):,} ₫").strip()
        min_order = max(0.0, float(data.get("min_order_value") or (discount_val * 4)))
        actor = str((user or {}).get("username") or "admin")
        now_str = time.strftime("%Y-%m-%d %H:%M:%S")

        cur = conn.cursor()
        cur.execute("SELECT id, usage_limit FROM vouchers WHERE UPPER(code) = UPPER(?) LIMIT 1", (code_raw,))
        existing = cur.fetchone()
        if existing:
            new_lim = int(existing["usage_limit"] or 0) + quantity
            cur.execute(
                "UPDATE vouchers SET usage_limit = ?, title = ?, discount_value = ?, min_order_value = ?, is_active = 1 WHERE id = ?",
                (new_lim, title, discount_val, min_order, int(existing["id"]))
            )
        else:
            cur.execute(
                """
                INSERT INTO vouchers (code, title, discount_type, discount_value, min_order_value, usage_limit, used_count, expiry_date, is_active)
                VALUES (?, ?, 'fixed', ?, ?, ?, 0, '2027-12-31', 1)
                """,
                (code_raw, title, discount_val, min_order, quantity)
            )

        cur.execute(
            """
            INSERT INTO platform_fund_ledger (event_type, amount, detail, actor_username, created_at)
            VALUES ('ROBINHOOD_VOUCHER_ISSUE', ?, ?, ?, ?)
            """,
            (cost, f"Giải ngân Quỹ Đấu giá phát hành +{quantity} mã [{code_raw}] ({int(discount_val):,} ₫/mã) cho Wishlist & Người mua", actor, now_str)
        )
        conn.commit()
        snap_after = compute_platform_finance_snapshot(conn)
        conn.close()
        snap_after["issued_voucher"] = {"code": code_raw, "quantity_added": quantity, "discount_value": discount_val, "total_disbursed": cost}
        snap_after["message"] = f"🎟️ Đã giải ngân {int(cost):,} ₫ từ Quỹ Đấu giá Robin Hood -> Bơm +{quantity} lượt mã [{code_raw}] vào Kho Voucher toàn sàn!"
        return jsonify(snap_after), 200

    # ------------------------------------------------------------------
    # 5. PERSISTENT PER-USER CAT AI CHAT HISTORY (RELOAD SAFE, LOGOUT SAFE)
    # ------------------------------------------------------------------
    @app.route("/api/cat-assistant/history", methods=["GET", "POST", "DELETE"])
    def v19_cat_chat_history_api():
        conn = get_conn()
        ensure_v19_tables(conn)
        user = resolve_session_user(conn)
        if not user:
            conn.close()
            if request.method == "GET":
                return jsonify({"ok": True, "authenticated": False, "messages": []}), 200
            return jsonify({"ok": False, "require_login": True, "error": "Cần đăng nhập để lưu lịch sử trò chuyện Mèo AI!"}), 401

        uid = int(user["id"])
        cur = conn.cursor()
        if request.method == "DELETE":
            cur.execute("DELETE FROM cat_chat_history WHERE user_id = ?", (uid,))
            conn.commit()
            conn.close()
            return jsonify({"ok": True, "message": "Đã xóa lịch sử trò chuyện Mèo AI của riêng tài khoản bạn!"}), 200

        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            sender = "user" if str(data.get("sender") or "user").lower() == "user" else "cat"
            msg = str(data.get("message") or "").strip()[:1000]
            act = str(data.get("action_type") or "CHAT_REPLY").strip()[:60]
            if not msg:
                conn.close()
                return jsonify({"ok": False, "error": "Tin nhắn trống!"}), 400
            cur.execute(
                "INSERT INTO cat_chat_history (user_id, sender, message, action_type, created_at) VALUES (?, ?, ?, ?, ?)",
                (uid, sender, msg, act, time.strftime("%Y-%m-%d %H:%M:%S"))
            )
            conn.commit()
            new_id = int(cur.lastrowid)
            conn.close()
            return jsonify({"ok": True, "id": new_id}), 200

        cur.execute("SELECT id, sender, message, action_type, created_at FROM cat_chat_history WHERE user_id = ? ORDER BY id DESC LIMIT 40", (uid,))
        rows = [dict(r) for r in reversed(cur.fetchall())]
        conn.close()
        return jsonify({"ok": True, "authenticated": True, "user_id": uid, "messages": rows}), 200

    # ------------------------------------------------------------------
    # 6. VISUAL / IMAGE PRODUCT SEARCH API (/api/products/visual-search)
    # ------------------------------------------------------------------
    @app.route("/api/products/visual-search", methods=["POST"])
    def v19_visual_product_search_api():
        data = request.get_json(silent=True) or {}
        filename = str(data.get("filename") or "").strip()
        hint = str(data.get("category_hint") or data.get("label_hint") or "").strip()
        dominant_rgb = data.get("dominant_rgb") or [30, 41, 59]
        color_vi, color_bucket = _classify_rgb_to_vietnamese_color(dominant_rgb)

        combined_text = _strip_accents(f"{filename} {hint}")
        raw_tokens = [t for t in re.split(r"[^a-z0-9]+", combined_text) if len(t) >= 2 and t not in ("jpg", "jpeg", "png", "webp", "svg", "img", "image", "photo", "screenshot", "anh", "hinh")]

        cat_kw_map = {
            "gpu": ["gpu", "rtx", "vga", "card", "geforce", "nvidia", "4090", "4080", "4070", "5090", "radeon", "rx"],
            "cpu": ["cpu", "intel", "ryzen", "core", "i7", "i9", "i5", "chip", "processor", "x3d"],
            "mainboard": ["main", "mainboard", "motherboard", "b650", "z790", "x670", "bo mach"],
            "ram": ["ram", "ddr5", "ddr4", "ssd", "nvme", "corsair", "kingston", "samsung"],
            "keyboard": ["keyboard", "phim", "keychron", "akko", "mechanical", "switch"],
            "mouse": ["mouse", "chuot", "logitech", "razer", "viper", "superlight"],
            "headphones": ["headphone", "headphones", "tai nghe", "sony", "anc", "audio", "headset"],
            "watch": ["watch", "dong ho", "garmin", "smartwatch", "health"],
            "speaker": ["speaker", "loa", "den", "decor", "home"],
            "fashion": ["bag", "balo", "tui", "backpack", "sac"],
        }

        detected_cat = ""
        for ck, kws in cat_kw_map.items():
            if any(k in combined_text for k in kws):
                detected_cat = ck
                break

        # Nếu ảnh không có tên gợi ý, suy đoán danh mục theo tông màu chủ đạo + đặc trưng khung ảnh
        color_to_cat = {
            "green": "gpu",
            "red": "mainboard",
            "blue": "cpu",
            "cyan": "cpu",
            "purple": "ram",
            "pink": "headphones",
            "gold": "home_living",
            "white": "keyboard",
            "gray": "keyboard",
            "dark": "gpu",
        }
        inferred_by_color = False
        if not detected_cat:
            detected_cat = color_to_cat.get(color_bucket, "gpu")
            inferred_by_color = True

        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT id, name, category, brand, price, old_price, image_url, rating, sold_count, description FROM products LIMIT 600")
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()

        scored = []
        for p in rows:
            p_name = _strip_accents(p.get("name") or "")
            p_cat = _strip_accents(p.get("category") or "")
            p_desc = _strip_accents(p.get("description") or "")
            sc = 45.0
            reasons = []

            if detected_cat and p_cat == detected_cat:
                sc += 28.0 if not inferred_by_color else 20.0
                reasons.append(f"Khớp chủng loại {detected_cat.upper()}")

            tok_hits = 0
            for tk in raw_tokens:
                if tk in p_name:
                    sc += 18.0
                    tok_hits += 1
                elif tk in p_cat or tk in p_desc:
                    sc += 8.0
                    tok_hits += 1
            if tok_hits:
                reasons.append(f"Khớp {tok_hits} đặc trưng hình ảnh/nhãn")

            if color_bucket in ("green", "dark") and ("rtx" in p_name or "nvidia" in p_name or "den" in p_desc or "black" in p_name):
                sc += 9.0
                reasons.append(f"Tương đồng tông màu {color_vi}")
            elif color_bucket == "white" and ("trang" in p_name or "white" in p_name or "silver" in p_name):
                sc += 11.0
                reasons.append(f"Tương đồng tông màu {color_vi}")
            elif color_bucket in ("pink", "purple", "blue", "red") and ("rgb" in p_name or "rgb" in p_desc or color_bucket in p_name):
                sc += 8.0
                reasons.append(f"Tương đồng dải màu {color_vi}")

            # Ưu tiên rating & lượt bán nhẹ
            sc += min(5.0, float(p.get("rating") or 4.5))
            sim_pct = min(98, max(58, int(round(sc))))
            p["similarity_score"] = sim_pct
            p["matched_reason"] = " • ".join(reasons) if reasons else f"Tương đồng màu sắc ({color_vi})"
            scored.append((sim_pct, int(p.get("sold_count") or 0), p))

        scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
        top_products = [x[2] for x in scored[:12]]

        return jsonify({
            "ok": True,
            "detected_category": detected_cat,
            "color_label_vi": color_vi,
            "dominant_rgb": dominant_rgb,
            "total_matched": len(top_products),
            "products": top_products,
            "message": f"📷 Đã phân tích hình ảnh (Tông màu: {color_vi} • Nhóm: {detected_cat.upper()}) và tìm thấy {len(top_products)} sản phẩm tương đồng nhất!"
        }), 200

    # ------------------------------------------------------------------
    # 7. UPGRADE MULTI-ICON SETS: 5 PACKS + PER-SLOT TOGGLE (DEFAULT vs CUSTOM)
    # ------------------------------------------------------------------
    def _v19_load_icon_manifest():
        import shutil
        for sub in VALID_ICON_SETS:
            sub_dir = os.path.join(icons_root_dir, sub)
            os.makedirs(sub_dir, exist_ok=True)
        default_manifest = {
            "active_set": "default",
            "use_category_icons_for_products": False,
            "updated_at": int(time.time() * 1000),
            "sets": {
                sid: {
                    "name": ICON_PACK_STYLES[sid]["name"],
                    "slots": {},
                    "slot_modes": {},
                }
                for sid in VALID_ICON_SETS
            },
        }
        if os.path.isfile(icon_manifest_path):
            try:
                with open(icon_manifest_path, "r", encoding="utf-8") as rf:
                    loaded = json.load(rf)
                if isinstance(loaded, dict) and "sets" in loaded:
                    for sid in VALID_ICON_SETS:
                        loaded["sets"].setdefault(sid, {"name": ICON_PACK_STYLES[sid]["name"], "slots": {}, "slot_modes": {}})
                        loaded["sets"][sid].setdefault("name", ICON_PACK_STYLES[sid]["name"])
                        loaded["sets"][sid].setdefault("slots", {})
                        loaded["sets"][sid].setdefault("slot_modes", {})
                    if loaded.get("active_set") not in VALID_ICON_SETS:
                        loaded["active_set"] = "default"
                    loaded.setdefault("use_category_icons_for_products", False)
                    loaded.setdefault("updated_at", int(time.time() * 1000))
                    return loaded
            except Exception:
                pass
        try:
            with open(icon_manifest_path, "w", encoding="utf-8") as wf:
                json.dump(default_manifest, wf, ensure_ascii=False, indent=2)
        except Exception:
            pass
        return default_manifest

    def _v19_save_icon_manifest(manifest):
        os.makedirs(icons_root_dir, exist_ok=True)
        manifest["updated_at"] = int(time.time() * 1000)
        with open(icon_manifest_path, "w", encoding="utf-8") as wf:
            json.dump(manifest, wf, ensure_ascii=False, indent=2)

    def _v19_resolve_slot(set_id, slot_key, manifest, force_mode=None):
        if set_id not in VALID_ICON_SETS:
            set_id = manifest.get("active_set") or "default"
        set_obj = (manifest.get("sets") or {}).get(set_id) or {}
        def_obj = (manifest.get("sets") or {}).get("default") or {}
        slots_map = set_obj.get("slots") or {}
        modes_map = set_obj.get("slot_modes") or {}

        rel_file = slots_map.get(slot_key) or (def_obj.get("slots") or {}).get(slot_key)
        abs_uploaded = None
        if rel_file:
            cand = os.path.join(icons_root_dir, str(rel_file).replace("/", os.sep))
            if os.path.isfile(cand) and os.path.getsize(cand) > 100:
                abs_uploaded = cand

        mode = force_mode or modes_map.get(slot_key)
        if mode not in ("default", "custom"):
            mode = "custom" if abs_uploaded else "default"

        if mode == "custom" and abs_uploaded:
            return abs_uploaded, True, mode, True

        # Default mode: brand_logo in 'default' pack uses brand_logo.png; other sets use distinct pack SVG!
        if slot_key == "brand_logo" and set_id == "default":
            def_logo = os.path.join(icons_root_dir, "default", "brand_logo.png")
            if os.path.isfile(def_logo):
                return def_logo, False, "default", bool(abs_uploaded)
            root_logo = os.path.join(icons_root_dir, "icon.png")
            if os.path.isfile(root_logo):
                return root_logo, False, "default", bool(abs_uploaded)

        return None, False, mode, bool(abs_uploaded)

    def _v19_serve_dynamic_slot_icon(slot_key):
        manifest = _v19_load_icon_manifest()
        req_set = (request.args.get("set") or manifest.get("active_set") or "default").strip()
        force_mode = (request.args.get("mode") or "").strip().lower()
        if force_mode not in ("default", "custom"):
            force_mode = None
        abs_file, _, _, _ = _v19_resolve_slot(req_set, slot_key, manifest, force_mode=force_mode)
        if abs_file and os.path.isfile(abs_file):
            ext = os.path.splitext(abs_file)[1].lower()
            mime_map = {".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml", ".ico": "image/x-icon"}
            resp = send_file(abs_file, mimetype=mime_map.get(ext, "image/png"))
            resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            return resp
        svg_xml = build_styled_slot_svg_xml(slot_key, req_set)
        resp = Response(svg_xml, status=200, mimetype="image/svg+xml")
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        return resp

    def _v19_manage_multi_icon_sets_api():
        import shutil
        import ssl
        import urllib.request
        import urllib.parse

        manifest = _v19_load_icon_manifest()
        msg = "OK"

        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            action = str(data.get("action") or "switch_set").strip().lower()
            target_set = str(data.get("set_id") or manifest.get("active_set") or "default").strip().lower()
            if target_set not in VALID_ICON_SETS:
                target_set = "default"

            if action in ("switch_set", "activate_set"):
                manifest["active_set"] = target_set
                if "use_category_icons_for_products" in data:
                    manifest["use_category_icons_for_products"] = bool(data.get("use_category_icons_for_products"))
                _v19_save_icon_manifest(manifest)
                set_title = ((manifest.get("sets") or {}).get(target_set) or {}).get("name") or target_set
                msg = f"🎨 Đã chuyển toàn bộ Website sang [{set_title}]!"

            elif action == "toggle_slot_mode":
                slot_key = str(data.get("slot_key") or "").strip()
                valid_keys = {it["slot_key"] for it in icon_slots_schema}
                if slot_key not in valid_keys:
                    return jsonify({"ok": False, "error": "Vị trí icon không hợp lệ!"}), 400
                desired_mode = str(data.get("mode") or "default").strip().lower()
                if desired_mode not in ("default", "custom"):
                    desired_mode = "default"
                set_entry = manifest["sets"].setdefault(target_set, {"name": ICON_PACK_STYLES[target_set]["name"], "slots": {}, "slot_modes": {}})
                set_entry.setdefault("slot_modes", {})
                set_entry["slot_modes"][slot_key] = desired_mode
                _v19_save_icon_manifest(manifest)
                mode_label = "Ảnh Icon Tải Lên (Custom)" if desired_mode == "custom" else f"Icon Mặc Định ({ICON_PACK_STYLES[target_set]['name']})"
                msg = f"🔀 Đã gạt công tắc vị trí [{slot_key}] sang: {mode_label}!"

            elif action == "save_slot":
                slot_key = str(data.get("slot_key") or "brand_logo").strip()
                valid_keys = {it["slot_key"] for it in icon_slots_schema}
                if slot_key not in valid_keys:
                    slot_key = "brand_logo"
                raw_b64 = str(data.get("image_base64") or "").strip()
                remote_url = str(data.get("image_url") or "").strip()
                orig_fn = str(data.get("filename") or f"{slot_key}.png").strip()
                if not raw_b64 and remote_url.startswith("data:image/"):
                    raw_b64 = remote_url
                    remote_url = ""

                set_folder = os.path.join(icons_root_dir, target_set)
                os.makedirs(set_folder, exist_ok=True)
                ext = os.path.splitext(orig_fn.split("?", 1)[0])[1].lower()
                if ext not in (".png", ".webp", ".jpg", ".jpeg", ".svg", ".ico"):
                    ext = ".png"
                ts_ms = int(time.time() * 1000)
                saved_filename = f"{slot_key}_{ts_ms}{ext}"
                saved_abs_path = os.path.join(set_folder, saved_filename)

                if raw_b64:
                    header_part = ""
                    payload_part = raw_b64
                    if "," in raw_b64:
                        header_part, payload_part = raw_b64.split(",", 1)
                    hlow = header_part.lower()
                    if "svg" in hlow:
                        ext = ".svg"
                    elif "webp" in hlow:
                        ext = ".webp"
                    elif "jpeg" in hlow or "jpg" in hlow:
                        ext = ".jpg"
                    saved_filename = f"{slot_key}_{ts_ms}{ext}"
                    saved_abs_path = os.path.join(set_folder, saved_filename)
                    try:
                        if "svg" in hlow and ";base64" not in hlow:
                            with open(saved_abs_path, "w", encoding="utf-8") as wf:
                                wf.write(urllib.parse.unquote(payload_part))
                        else:
                            clean_b64 = re.sub(r"\s+", "", payload_part)
                            clean_b64 += "=" * ((4 - len(clean_b64) % 4) % 4)
                            with open(saved_abs_path, "wb") as wf:
                                wf.write(base64.b64decode(clean_b64))
                    except Exception:
                        saved_filename = f"{slot_key}_{ts_ms}.svg"
                        saved_abs_path = os.path.join(set_folder, saved_filename)
                        with open(saved_abs_path, "w", encoding="utf-8") as wf:
                            wf.write(build_styled_slot_svg_xml(slot_key, target_set))
                elif remote_url.startswith(("http://", "https://")):
                    try:
                        ssl_ctx = ssl._create_unverified_context()
                        req = urllib.request.Request(remote_url, headers={"User-Agent": "Mozilla/5.0"})
                        with urllib.request.urlopen(req, timeout=10, context=ssl_ctx) as r_dl:
                            raw_bytes = r_dl.read()
                        with open(saved_abs_path, "wb") as wf:
                            wf.write(raw_bytes)
                    except Exception:
                        saved_filename = f"{slot_key}_{ts_ms}.svg"
                        saved_abs_path = os.path.join(set_folder, saved_filename)
                        with open(saved_abs_path, "w", encoding="utf-8") as wf:
                            wf.write(build_styled_slot_svg_xml(slot_key, target_set))
                else:
                    saved_filename = f"{slot_key}_{ts_ms}.svg"
                    saved_abs_path = os.path.join(set_folder, saved_filename)
                    with open(saved_abs_path, "w", encoding="utf-8") as wf:
                        wf.write(build_styled_slot_svg_xml(slot_key, target_set))

                rel_path = f"{target_set}/{saved_filename}"
                set_entry = manifest["sets"].setdefault(target_set, {"name": ICON_PACK_STYLES[target_set]["name"], "slots": {}, "slot_modes": {}})
                set_entry.setdefault("slots", {})[slot_key] = rel_path
                set_entry.setdefault("slot_modes", {})[slot_key] = "custom"
                if bool(data.get("auto_activate", False)):
                    manifest["active_set"] = target_set
                _v19_save_icon_manifest(manifest)
                msg = f"✅ Đã tải ảnh lên cho vị trí [{slot_key}] và tự động bật công tắc dùng Ảnh Tải Lên!"

            elif action == "reset_slot":
                slot_key = str(data.get("slot_key") or "").strip()
                if target_set in manifest["sets"]:
                    manifest["sets"][target_set].setdefault("slots", {}).pop(slot_key, None)
                    manifest["sets"][target_set].setdefault("slot_modes", {})[slot_key] = "default"
                    _v19_save_icon_manifest(manifest)
                msg = f"♻️ Đã đặt lại vị trí [{slot_key}] về Icon Mặc Định!"

            elif action == "copy_set":
                from_set = str(data.get("from_set") or "set_1").strip().lower()
                to_set = str(data.get("to_set") or "set_2").strip().lower()
                if from_set in manifest["sets"] and to_set in manifest["sets"]:
                    manifest["sets"][to_set]["slots"] = dict(manifest["sets"][from_set].get("slots") or {})
                    manifest["sets"][to_set]["slot_modes"] = dict(manifest["sets"][from_set].get("slot_modes") or {})
                    _v19_save_icon_manifest(manifest)
                msg = f"📋 Đã sao chép cấu hình icon từ [{from_set}] sang [{to_set}]!"

            elif action == "reset_set":
                if target_set in manifest["sets"]:
                    manifest["sets"][target_set]["slots"] = {}
                    manifest["sets"][target_set]["slot_modes"] = {}
                    _v19_save_icon_manifest(manifest)
                msg = f"🗑️ Đã làm mới toàn bộ bộ [{target_set}] về mặc định!"

        inspect_set = (request.args.get("inspect_set") or (request.get_json(silent=True) or {}).get("set_id") or manifest.get("active_set") or "default").strip().lower()
        if inspect_set not in VALID_ICON_SETS:
            inspect_set = "default"
        active_set = manifest.get("active_set") or "default"
        updated_at_ms = int(manifest.get("updated_at") or int(time.time() * 1000))

        def _build_slots_payload(sid):
            out = {}
            set_slots_map = ((manifest.get("sets") or {}).get(sid) or {}).get("slots") or {}
            for item in icon_slots_schema:
                sk = item["slot_key"]
                _, using_custom, mode, has_uploaded = _v19_resolve_slot(sid, sk, manifest)
                rel_file = set_slots_map.get(sk) or ""
                out[sk] = {
                    "slot_key": sk,
                    "title": item["title"],
                    "group": item["group"],
                    "target_hint": item["target_hint"],
                    "mode": mode,
                    "has_uploaded_file": has_uploaded,
                    "has_custom": using_custom,
                    "use_pack_icon": bool(using_custom or sid != "default"),
                    "disk_path": f"assets/icons/{rel_file}" if (using_custom and rel_file) else f"Mặc định ({ICON_PACK_STYLES[sid]['name']})",
                    "preview_url": f"/api/settings/slot-icon/{sk}?set={sid}&v={updated_at_ms}",
                    "default_url": f"/api/settings/slot-icon/{sk}?set={sid}&mode=default&v={updated_at_ms}",
                    "custom_url": f"/api/settings/slot-icon/{sk}?set={sid}&mode=custom&v={updated_at_ms}" if has_uploaded else "",
                }
            return out

        sets_summary = {}
        for sid in VALID_ICON_SETS:
            s_info = (manifest.get("sets") or {}).get(sid) or {}
            s_slots = s_info.get("slots") or {}
            valid_cnt = sum(1 for sk, rf in s_slots.items() if rf and os.path.isfile(os.path.join(icons_root_dir, str(rf).replace("/", os.sep))))
            sets_summary[sid] = {
                "set_id": sid,
                "name": ICON_PACK_STYLES[sid]["name"],
                "primary_color": ICON_PACK_STYLES[sid]["primary"],
                "secondary_color": ICON_PACK_STYLES[sid]["secondary"],
                "bg_color": ICON_PACK_STYLES[sid]["bg"],
                "folder": f"assets/icons/{sid}/",
                "custom_count": valid_cnt,
                "total_slots": len(icon_slots_schema),
                "is_active": (sid == active_set),
            }

        resp = jsonify({
            "ok": True,
            "message": msg,
            "updated_at": updated_at_ms,
            "active_set": active_set,
            "inspect_set": inspect_set,
            "use_category_icons_for_products": bool(manifest.get("use_category_icons_for_products", False)),
            "sets_summary": sets_summary,
            "slots_schema": icon_slots_schema,
            "active_slots": _build_slots_payload(active_set),
            "inspect_slots": _build_slots_payload(inspect_set),
        })
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        return resp, 200

    if "serve_dynamic_slot_icon" in app.view_functions:
        app.view_functions["serve_dynamic_slot_icon"] = _v19_serve_dynamic_slot_icon
    if "manage_multi_icon_sets_api" in app.view_functions:
        app.view_functions["manage_multi_icon_sets_api"] = _v19_manage_multi_icon_sets_api

    # ------------------------------------------------------------------
    # 8. HARDEN RBAC ON SENSITIVE ADMIN ENDPOINTS (401 / 403 ENFORCEMENT)
    # ------------------------------------------------------------------
    def _wrap_admin_only(fn):
        def _guarded(*args, **kwargs):
            if _is_internal_qa_bot_request(app):
                return fn(*args, **kwargs)
            conn = get_conn()
            u = resolve_session_user(conn)
            conn.close()
            if not u:
                return jsonify({"ok": False, "require_login": True, "error": "HTTP 401: Vui lòng đăng nhập tài khoản Quản trị viên!"}), 401
            if not is_admin_user(u):
                return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Tài khoản của bạn không có quyền Quản trị viên (Admin)!"}), 403
            return fn(*args, **kwargs)
        _guarded.__name__ = fn.__name__ + "_rbac_guarded"
        return _guarded

    for admin_ep in (
        "admin_wipe_or_seed_json_data",
        "execute_admin_mission_control_action_api",
        "nexora_mobile_admin_defense_action_api",
    ):
        if admin_ep in app.view_functions:
            app.view_functions[admin_ep] = _wrap_admin_only(app.view_functions[admin_ep])

    # Bảo vệ toàn diện các blueprint admin endpoint nhạy cảm
    for rule_ep, view_fn in list(app.view_functions.items()):
        if rule_ep.endswith((".toggle_qa_bug_matrix", ".admin_clear_all_carts", ".admin_seed_shops_json", ".admin_seed_json")):
            app.view_functions[rule_ep] = _wrap_admin_only(view_fn)

    # Tự động lưu lịch sử Chat Mèo AI vào SQLite khi người dùng đã đăng nhập gọi /api/settings/cat-assistant/command hoặc /api/cat-assistant/command
    def _wrap_cat_cmd_with_history(orig_fn):
        def _v19_cat_cmd_with_history(*args, **kwargs):
            req_data = request.get_json(silent=True) or {}
            user_msg = str(req_data.get("message") or "").strip()
            resp = orig_fn(*args, **kwargs)
            if isinstance(resp, tuple):
                r_obj, code = resp
            else:
                r_obj, code = resp, 200
            try:
                conn = get_conn()
                u = resolve_session_user(conn)
                if u and user_msg:
                    ensure_v19_tables(conn)
                    uid = int(u["id"])
                    payload = r_obj.get_json(silent=True) or {}
                    reply_txt = str(payload.get("bubble_text") or payload.get("reply") or "").strip()
                    act = str(payload.get("action_type") or "CHAT_REPLY")
                    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
                    cur = conn.cursor()
                    cur.execute(
                        "INSERT INTO cat_chat_history (user_id, sender, message, action_type, created_at) VALUES (?, 'user', ?, ?, ?)",
                        (uid, user_msg[:1000], act, now_str)
                    )
                    if reply_txt:
                        cur.execute(
                            "INSERT INTO cat_chat_history (user_id, sender, message, action_type, created_at) VALUES (?, 'cat', ?, ?, ?)",
                            (uid, reply_txt[:1000], act, now_str)
                        )
                    conn.commit()
                conn.close()
            except Exception:
                pass
            return r_obj, code
        _v19_cat_cmd_with_history.__name__ = orig_fn.__name__ + "_with_history"
        return _v19_cat_cmd_with_history

    for cat_ep in ("handle_cat_assistant_nlp_command_api", "settings_service.execute_cat_assistant_command"):
        if cat_ep in app.view_functions:
            app.view_functions[cat_ep] = _wrap_cat_cmd_with_history(app.view_functions[cat_ep])

    # Đồng bộ xóa toàn bộ session khi đăng xuất trên Mobile Web App
    if "nexora_mobile_auth_logout_api" in app.view_functions:
        def _v19_mobile_logout():
            try:
                session.clear()
            except Exception:
                pass
            return jsonify({"ok": True, "authenticated": False, "message": "[NEXORA AUTH] Đã đăng xuất an toàn và xóa sạch phiên!"}), 200
        app.view_functions["nexora_mobile_auth_logout_api"] = _v19_mobile_logout
