"""
core/v195_shipper_bot_otp.py
============================================================================
NEXORA MALL V19.5 (FINNAL PHASE 2):
1. Strict OTP-Verified Forgot Password APIs (/api/auth/forgot-password/*)
2. Dual-Shipper (Shop Self-Delivery Fleet + 4-Tier Partner Shippers) &
   4-Class Cargo Classification (standard / fragile_tech / high_value_gpu /
   oversized_heavy) with Mandatory vs Suggested enforcement at Checkout &
   Shipper Operations Portal.
3. Admin-Controlled Living Ecosystem Bot Engine (Toggle ON/OFF + 5 granular
   sub-modules + Run 1 Tick + Safe Purge of ONLY bot-generated records).
4. Comprehensive RBAC Hardening across Seller, Shipper & Arbitration APIs.
============================================================================
"""
import hashlib
import json
import random
import secrets
import threading
import time
from datetime import datetime
from functools import wraps
from flask import jsonify, request, session


# ---------------------------------------------------------------------------
# 1. CARGO CLASSIFICATION & DUAL-SHIPPER QUALITY TIER CATALOG
# ---------------------------------------------------------------------------
CARGO_CLASSES = {
    "standard": {
        "code": "standard",
        "label": "📦 Hàng Tiêu Chuẩn (< 5kg)",
        "short_label": "Tiêu chuẩn",
        "badge_color": "secondary",
        "enforcement_mode": "suggested",
        "enforcement_label": "GỢI Ý CHỌN SHIPPER",
        "min_partner_tier": 1,
        "allow_shop_fleet": True,
        "recommended_tier": "T1_STANDARD",
        "examples": "Chuột, bàn phím, RAM, SSD, tai nghe, phụ kiện công nghệ nhỏ gọn.",
        "rule_reason": "Mặt hàng phổ thông gọn nhẹ: gợi ý Shipper Đối tác Cấp 1 (T1 Standard) tiết kiệm hoặc cấp cao hơn."
    },
    "fragile_tech": {
        "code": "fragile_tech",
        "label": "🧪 Hàng Dễ Vỡ / Chính Xác Cao",
        "short_label": "Dễ vỡ / Kỹ thuật",
        "badge_color": "info",
        "enforcement_mode": "mandatory",
        "enforcement_label": "BẮT BUỘC CHỌN SHIPPER ĐẠT CHUẨN",
        "min_partner_tier": 2,
        "allow_shop_fleet": True,
        "recommended_tier": "T2_PRO_FRAGILE",
        "examples": "Màn hình 2K/4K/OLED, Mainboard, Vỏ Case kính cường lực, Tản nhiệt nước AIO.",
        "rule_reason": "Hàng dễ vỡ / linh kiện nhạy cảm: BẮT BUỘC dùng Shipper Đối tác Cấp 2+ (thùng chống sốc) hoặc Đội xe Shop. Khóa tuyệt đối T1 xe máy thường!"
    },
    "high_value_gpu": {
        "code": "high_value_gpu",
        "label": "💎 Hàng Giá Trị Cao / Niêm Phong Serial (>15 triệu)",
        "short_label": "Giá trị cao (Niêm phong)",
        "badge_color": "warning",
        "enforcement_mode": "mandatory",
        "enforcement_label": "BẮT BUỘC SHIPPER KÝ QUỸ / SHOP FLEET",
        "min_partner_tier": 3,
        "allow_shop_fleet": True,
        "recommended_tier": "T3_ELITE_HIGHVAL",
        "examples": "Card RTX 4080/4090/5090, Workstation, Laptop Flagship, linh kiện giá trị > 15.000.000₫.",
        "rule_reason": "Tài sản giá trị cao: BẮT BUỘC chọn Shipper Đối tác Cấp 3+ (đã ký quỹ bảo hiểm & đồng kiểm Serial) hoặc Đội xe Shop. Khóa T1 & T2!"
    },
    "oversized_heavy": {
        "code": "oversized_heavy",
        "label": "🧊 Hàng Cồng Kềnh / Siêu Trọng (>25kg — Tủ Lạnh, Máy Chủ...)",
        "short_label": "Siêu trọng / Cồng kềnh",
        "badge_color": "danger",
        "enforcement_mode": "mandatory",
        "enforcement_label": "BẮT BUỘC ĐỘI XE SHOP HOẶC XE TẢI CẤP 4",
        "min_partner_tier": 4,
        "allow_shop_fleet": True,
        "prefer_shop_fleet": True,
        "recommended_tier": "SHOP_FLEET",
        "examples": "Tủ lạnh Side-by-Side, Máy chủ Server Rack 4U, Máy giặt, Bàn/Ghế Công thái học nguyên khối.",
        "rule_reason": "Hàng siêu trọng/cồng kềnh cần 2 nhân sự khiêng vác & lắp đặt: BẮT BUỘC tận dụng Đội Shipper/Xe tải của Shop HOẶC Đối tác Cấp 4 (Xe tải Van bửng nâng). Cấm tuyệt đối xe máy T1/T2/T3!"
    }
}

CARGO_SEVERITY_ORDER = {
    "standard": 1,
    "fragile_tech": 2,
    "high_value_gpu": 3,
    "oversized_heavy": 4,
}

PARTNER_TIER_CATALOG = {
    "T1_STANDARD": {
        "tier_code": "T1_STANDARD",
        "tier_level": 1,
        "name": "Đối Tác Cấp 1 — Tiêu Chuẩn (Xe máy)",
        "vehicle_type": "Xe máy phổ thông (≤ 15kg)",
        "base_fee": 25000,
        "sla_text": "Giao nội thành 4–24h",
        "max_weight_kg": 15.0,
        "supports_installation": 0,
        "deposit_escrow": 2000000,
        "min_rating": 4.2,
        "capabilities": ["standard"],
        "badge_color": "secondary"
    },
    "T2_PRO_FRAGILE": {
        "tier_code": "T2_PRO_FRAGILE",
        "tier_level": 2,
        "name": "Đối Tác Cấp 2 — Chuyên Hàng Dễ Vỡ (Thùng chống sốc)",
        "vehicle_type": "Xe máy thùng cứng 3 lớp chống sốc (≤ 25kg)",
        "base_fee": 45000,
        "sla_text": "Giao hỏa tốc an toàn 2–6h",
        "max_weight_kg": 25.0,
        "supports_installation": 0,
        "deposit_escrow": 8000000,
        "min_rating": 4.7,
        "capabilities": ["standard", "fragile_tech"],
        "badge_color": "info"
    },
    "T3_ELITE_HIGHVAL": {
        "tier_code": "T3_ELITE_HIGHVAL",
        "tier_level": 3,
        "name": "Đối Tác Cấp 3 — Tinh Nhuệ Hàng Giá Trị Cao (Ký quỹ 30M)",
        "vehicle_type": "Xe chuyên dụng có Camera hành trình + Ký quỹ Escrow (≤ 35kg)",
        "base_fee": 75000,
        "sla_text": "Giao hẹn giờ + Đồng kiểm Serial 2H",
        "max_weight_kg": 35.0,
        "supports_installation": 0,
        "deposit_escrow": 30000000,
        "min_rating": 4.9,
        "capabilities": ["standard", "fragile_tech", "high_value_gpu"],
        "badge_color": "warning"
    },
    "T4_HEAVY_FREIGHT": {
        "tier_code": "T4_HEAVY_FREIGHT",
        "tier_level": 4,
        "name": "Đối Tác Cấp 4 — Xe Tải Van / Bửng Nâng Hàng Siêu Trọng",
        "vehicle_type": "Xe tải Van 500kg + Bửng nâng + 2 nhân sự bốc xếp",
        "base_fee": 180000,
        "sla_text": "Giao & bốc xếp tận phòng trong ngày",
        "max_weight_kg": 500.0,
        "supports_installation": 1,
        "deposit_escrow": 60000000,
        "min_rating": 4.9,
        "capabilities": ["standard", "fragile_tech", "high_value_gpu", "oversized_heavy"],
        "badge_color": "danger"
    },
    "SHOP_FLEET": {
        "tier_code": "SHOP_FLEET",
        "tier_level": 4,
        "name": "Đội Shipper / Xe Tải Riêng Của Shop (Giao + Lắp Đặt Tận Nơi)",
        "vehicle_type": "Xe tải / Kỹ thuật viên nội bộ của Gian hàng",
        "base_fee": 95000,
        "sla_text": "Tận dụng đội giao lắp Shop — Đấu nối & test tại nhà",
        "max_weight_kg": 600.0,
        "supports_installation": 1,
        "deposit_escrow": 100000000,
        "min_rating": 5.0,
        "capabilities": ["standard", "fragile_tech", "high_value_gpu", "oversized_heavy"],
        "badge_color": "success"
    }
}

_BOT_TICK_LOCK = threading.Lock()
_BOT_THREAD_STARTED = False
_V195_SCHEMA_LOCK = threading.Lock()
_V195_SCHEMA_READY = False


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()


def _infer_cargo_class_for_product(name: str, category: str, price: float) -> tuple:
    """Returns (cargo_class, weight_kg, requires_installation)."""
    n = str(name or "").lower()
    c = str(category or "").lower()
    p = float(price or 0)
    heavy_kw = ("tủ lạnh", "tu lanh", "máy chủ", "may chu", "server", "rack 4u", "máy giặt", "may giat",
                "điều hòa", "dieu hoa", "ghế công thái", "bàn gaming", "tủ đông", "workstation rack", "hgx", "fridge")
    if any(k in n for k in heavy_kw) or c in ("appliance_heavy", "server_rack"):
        return ("oversized_heavy", 68.0, 1)

    high_kw = ("4090", "5090", "4080", "a100", "h100", "workstation", "titan", "macbook pro", "rog strix")
    if p >= 15000000 or any(k in n for k in high_kw):
        return ("high_value_gpu", 3.8, 0)

    fragile_kw = ("màn hình", "man hinh", "monitor", "oled", "ips", "mainboard", "bo mạch", "z790", "b760",
                  "x670", "b650", "case", "kính cường lực", "tản nước", "aio", "đèn")
    if c in ("monitor", "mainboard", "case", "home_living") or any(k in n for k in fragile_kw):
        return ("fragile_tech", 4.5, 0)

    return ("standard", 1.2, 0)


def _safe_add_col(cur, table: str, col_def: str):
    try:
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {col_def}")
    except Exception:
        pass


def ensure_v195_schema(conn, force: bool = False):
    global _V195_SCHEMA_READY
    if _V195_SCHEMA_READY and not force:
        return
    with _V195_SCHEMA_LOCK:
        if _V195_SCHEMA_READY and not force:
            return
        _run_v195_schema_migrations(conn)
        _V195_SCHEMA_READY = True


def _run_v195_schema_migrations(conn):
    cur = conn.cursor()

    # 1. products cargo columns
    for col_def in [
        "cargo_class TEXT DEFAULT 'standard'",
        "weight_kg REAL DEFAULT 1.5",
        "requires_installation INTEGER DEFAULT 0",
        "is_bot_product INTEGER DEFAULT 0",
    ]:
        _safe_add_col(cur, "products", col_def)

    # 2. users shop fleet & bot marker
    for col_def in [
        "shop_self_ship_enabled INTEGER DEFAULT 1",
        "shop_fleet_note TEXT DEFAULT 'Đội xe tải & kỹ thuật viên lắp đặt tận nơi của Shop'",
        "is_bot_account INTEGER DEFAULT 0",
        "otp_code TEXT DEFAULT ''",
        "otp_expires_at INTEGER DEFAULT 0",
    ]:
        _safe_add_col(cur, "users", col_def)

    # 3. orders shipper & cargo columns
    for col_def in [
        "cargo_class TEXT DEFAULT 'standard'",
        "cargo_rule_mode TEXT DEFAULT 'suggested'",
        "shipper_mode TEXT DEFAULT 'partner_fleet'",
        "shipper_id INTEGER DEFAULT 0",
        "shipper_tier TEXT DEFAULT 'T1_STANDARD'",
        "shipper_name TEXT DEFAULT ''",
        "shipping_fee REAL DEFAULT 30000",
        "is_bot_order INTEGER DEFAULT 0",
        "shipper_pod_note TEXT DEFAULT ''",
        "logistics_stage TEXT DEFAULT 'PENDING'",
    ]:
        _safe_add_col(cur, "orders", col_def)

    # 4. account_security_otps
    cur.execute(
        """CREATE TABLE IF NOT EXISTS account_security_otps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            email TEXT DEFAULT '',
            otp_code TEXT NOT NULL,
            purpose TEXT DEFAULT 'forgot_password',
            is_used INTEGER DEFAULT 0,
            expires_at INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    for col_def in ["purpose TEXT DEFAULT 'forgot_password'", "is_used INTEGER DEFAULT 0", "expires_at INTEGER DEFAULT 0"]:
        _safe_add_col(cur, "account_security_otps", col_def)

    # 5. shippers table
    cur.execute(
        """CREATE TABLE IF NOT EXISTS shippers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER DEFAULT 0,
            full_name TEXT NOT NULL,
            phone TEXT DEFAULT '0909888777',
            fleet_type TEXT DEFAULT 'partner_fleet',
            seller_id INTEGER DEFAULT 0,
            partner_company TEXT DEFAULT 'NX Express Partner',
            tier_code TEXT DEFAULT 'T1_STANDARD',
            tier_level INTEGER DEFAULT 1,
            vehicle_type TEXT DEFAULT 'Xe máy tiêu chuẩn',
            max_weight_kg REAL DEFAULT 15.0,
            supports_installation INTEGER DEFAULT 0,
            rating REAL DEFAULT 4.8,
            damage_rate_pct REAL DEFAULT 0.2,
            deposit_escrow REAL DEFAULT 2000000,
            completed_deliveries INTEGER DEFAULT 12,
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )

    # 6. ecosystem bot config & logs
    cur.execute(
        """CREATE TABLE IF NOT EXISTS ecosystem_bot_config (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            enabled INTEGER DEFAULT 0,
            interval_sec INTEGER DEFAULT 45,
            auto_register_seller INTEGER DEFAULT 1,
            auto_register_buyer INTEGER DEFAULT 1,
            auto_place_orders INTEGER DEFAULT 1,
            auto_auction_bids INTEGER DEFAULT 1,
            auto_social_engagement INTEGER DEFAULT 1,
            max_bot_sellers INTEGER DEFAULT 8,
            max_bot_buyers INTEGER DEFAULT 15,
            total_ticks INTEGER DEFAULT 0,
            last_tick_at TEXT DEFAULT '',
            updated_by TEXT DEFAULT 'admin',
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    cur.execute("SELECT id FROM ecosystem_bot_config WHERE id = 1")
    if not cur.fetchone():
        cur.execute("INSERT INTO ecosystem_bot_config (id, enabled, interval_sec) VALUES (1, 0, 45)")

    cur.execute(
        """CREATE TABLE IF NOT EXISTS ecosystem_bot_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tick_no INTEGER DEFAULT 0,
            bot_type TEXT DEFAULT 'system',
            action TEXT DEFAULT '',
            detail TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )

    # 7. Backfill cargo_class on products missing classification
    cur.execute("SELECT id, name, category, price, cargo_class, weight_kg FROM products")
    for p in cur.fetchall():
        curr_cc = (p["cargo_class"] or "").strip()
        inferred_cc, w_kg, req_inst = _infer_cargo_class_for_product(p["name"], p["category"], p["price"])
        if not curr_cc or (curr_cc == "standard" and inferred_cc != "standard"):
            cur.execute(
                "UPDATE products SET cargo_class = ?, weight_kg = ?, requires_installation = ? WHERE id = ?",
                (inferred_cc, w_kg, req_inst, p["id"])
            )

    # 8. Seed 2 realistic oversized heavy items (Tủ lạnh & Máy chủ Rack) if none exist
    cur.execute("SELECT COUNT(*) as c FROM products WHERE cargo_class = 'oversized_heavy'")
    if int(cur.fetchone()["c"] or 0) == 0:
        cur.execute("SELECT id FROM users WHERE role = 'seller' ORDER BY id ASC LIMIT 1")
        s_row = cur.fetchone()
        seller_id = int(s_row["id"]) if s_row else 2
        heavy_seeds = [
            (
                seller_id,
                "Tủ Lạnh Side-by-Side Nexora AI Inverter 617L (Hàng Siêu Trọng • Hỗ Trợ Lắp Đặt Shop)",
                "home_living",
                24990000,
                28900000,
                "-14%",
                12,
                "Chiếc",
                "24 tháng Chính hãng tại nhà",
                "/assets/icons/default/cat_home_living.png",
                "Tủ lạnh dung tích lớn 617L nặng 92kg. Bắt buộc vận chuyển bằng Đội xe tải của Shop (kèm lắp đặt & cân bằng chân đế) hoặc Đối tác Xe tải Cấp 4.",
                0,
                "oversized_heavy",
                92.0,
                1
            ),
            (
                seller_id,
                "Máy Chủ Doanh Nghiệp NVIDIA HGX AI Rack 4U Server (115kg • Chuyên Dụng DataCenter)",
                "gpu",
                148000000,
                165000000,
                "-10%",
                4,
                "Bộ",
                "36 tháng Onsite 24/7",
                "/assets/icons/default/cat_gpu.png",
                "Hệ thống máy chủ Rack 4U nặng 115kg chứa 4x GPU AI. Bắt buộc giao nhận bởi Kỹ thuật viên Đội xe Shop hoặc Đối tác Cấp 4 xe tải bửng nâng.",
                0,
                "oversized_heavy",
                115.0,
                1
            ),
        ]
        for hs in heavy_seeds:
            cur.execute(
                """INSERT INTO products (
                    seller_id, name, category, price, old_price, discount_badge, stock,
                    unit, warranty, image_url, description, is_flash_sale,
                    cargo_class, weight_kg, requires_installation
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                hs
            )

    # 9. Seed demo shipper user accounts + 4 partner tiers + shop fleet
    shipper_pw_hash = _sha256_hex("Shipper@2026")
    for uname, email, fname in [
        ("shipper_pro", "shipper_pro@nexora.vn", "Trần Quốc Bảo (Shipper Xe Tải Cấp 4)"),
        ("shipper_t1", "shipper_t1@nexora.vn", "Lê Văn Tuấn (Shipper Đối Tác Cấp 1)"),
    ]:
        cur.execute("SELECT id FROM users WHERE username = ? OR email = ?", (uname, email))
        if not cur.fetchone():
            try:
                cur.execute(
                    """INSERT INTO users (username, full_name, email, password, password_hash, role, phone, wallet_balance, coins)
                       VALUES (?, ?, ?, 'Shipper@2026', ?, 'shipper', '0909888777', 5000000, 15000)""",
                    (uname, fname, email, shipper_pw_hash)
                )
            except Exception:
                try:
                    cur.execute(
                        """INSERT INTO users (username, full_name, email, password_hash, role, phone, wallet_balance)
                           VALUES (?, ?, ?, ?, 'shipper', '0909888777', 5000000)""",
                        (uname, fname, email, shipper_pw_hash)
                    )
                except Exception:
                    pass

    cur.execute("SELECT COUNT(*) as c FROM shippers")
    if int(cur.fetchone()["c"] or 0) == 0:
        cur.execute("SELECT id FROM users WHERE username = 'shipper_t1'")
        u_t1 = cur.fetchone()
        uid_t1 = int(u_t1["id"]) if u_t1 else 0

        cur.execute("SELECT id FROM users WHERE username = 'shipper_pro'")
        u_t4 = cur.fetchone()
        uid_t4 = int(u_t4["id"]) if u_t4 else 0

        cur.execute("SELECT id, COALESCE(company_name, full_name, username) as sname FROM users WHERE role = 'seller' ORDER BY id ASC LIMIT 2")
        sellers = cur.fetchall()
        first_sid = int(sellers[0]["id"]) if sellers else 2
        first_sname = str(sellers[0]["sname"]) if sellers else "ASUS ROG Official Mall"

        seed_shippers = [
            (uid_t1, "Lê Văn Tuấn — NX Express Standard", "0901112233", "partner_fleet", 0, "NX Express Partner", "T1_STANDARD", 1, "Xe máy phổ thông (≤ 15kg)", 15.0, 0, 4.5, 1.1, 2000000, 142, 1),
            (0, "Phạm Minh Khoa — NX Pro Chống Sốc", "0902223344", "partner_fleet", 0, "NX Express FragileCare", "T2_PRO_FRAGILE", 2, "Xe máy thùng cứng chống sốc 3 lớp (≤ 25kg)", 25.0, 0, 4.82, 0.35, 8000000, 286, 1),
            (0, "Nguyễn Hoàng Long — NX Elite Bảo Hiểm", "0903334455", "partner_fleet", 0, "NX Express VIP Security", "T3_ELITE_HIGHVAL", 3, "Xe chuyên dụng Camera hành trình + Niêm phong Serial", 35.0, 0, 4.95, 0.08, 30000000, 418, 1),
            (uid_t4, "Trần Quốc Bảo — Đội Xe Tải Bửng Nâng Cấp 4", "0904445566", "partner_fleet", 0, "NX Heavy Freight Logistics", "T4_HEAVY_FREIGHT", 4, "Xe tải Van 500kg + Bửng nâng + 2 nhân sự bốc xếp", 500.0, 1, 4.96, 0.05, 60000000, 195, 1),
            (first_sid, f"Đội Giao Lắp Riêng — {first_sname}", "0988777666", "shop_fleet", first_sid, first_sname, "SHOP_FLEET", 4, "Xe tải nội bộ Shop + Kỹ thuật viên lắp đặt tận nơi", 600.0, 1, 4.98, 0.02, 100000000, 310, 1),
        ]
        for sh in seed_shippers:
            cur.execute(
                """INSERT INTO shippers (
                    user_id, full_name, phone, fleet_type, seller_id, partner_company,
                    tier_code, tier_level, vehicle_type, max_weight_kg, supports_installation,
                    rating, damage_rate_pct, deposit_escrow, completed_deliveries, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                sh
            )

    conn.commit()


# ---------------------------------------------------------------------------
# 2. REGISTRATION ENTRYPOINT
# ---------------------------------------------------------------------------
def register_v195_upgrades(app, helpers):
    get_conn = helpers["get_conn"]
    send_otp_email_fn = helpers.get("send_otp_email")

    # Initialize schema safely on startup
    try:
        c0 = get_conn()
        ensure_v195_schema(c0)
        c0.close()
    except Exception:
        pass

    # -----------------------------------------------------------------------
    # AUTH / ROLE RESOLVER HELPER (STRICT SESSION-FIRST)
    # -----------------------------------------------------------------------
    def _resolve_auth_user(cur):
        uid = session.get("user_id")
        if not uid:
            return None
        cur.execute("SELECT * FROM users WHERE id = ?", (int(uid),))
        row = cur.fetchone()
        return dict(row) if row else None

    def _is_admin(u):
        return bool(u and str(u.get("role") or "").strip().lower() == "admin")

    def _is_seller_or_admin(u):
        return bool(u and str(u.get("role") or "").strip().lower() in ("seller", "admin"))

    def _is_shipper_or_ops(u):
        return bool(u and str(u.get("role") or "").strip().lower() in ("shipper", "seller", "admin"))

    def _find_user_any(cur, identifier: str):
        ident = (identifier or "").strip()
        if not ident:
            return None
        cur.execute(
            "SELECT * FROM users WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?) OR phone = ? LIMIT 1",
            (ident, ident, ident)
        )
        r = cur.fetchone()
        return dict(r) if r else None

    def _mask_email(email: str) -> str:
        e = (email or "").strip()
        if "@" not in e:
            return e or "Tài khoản nội bộ"
        lp, dp = e.split("@", 1)
        return (lp[:2] + "***@" + dp) if len(lp) > 2 else (lp[:1] + "***@" + dp)

    # -----------------------------------------------------------------------
    # A. STRICT OTP-VERIFIED FORGOT PASSWORD ENDPOINTS
    # -----------------------------------------------------------------------
    @app.route("/api/auth/forgot-password/send-otp", methods=["POST"])
    def v195_forgot_password_send_otp():
        data = request.get_json(silent=True) or {}
        identifier = str(data.get("identifier") or data.get("email") or data.get("username") or data.get("phone") or "").strip()
        if not identifier:
            return jsonify({"ok": False, "error": "Vui lòng nhập Email, Tên đăng nhập hoặc Số điện thoại!"}), 400

        conn = get_conn()
        ensure_v195_schema(conn)
        cur = conn.cursor()
        user = _find_user_any(cur, identifier)
        if not user:
            conn.close()
            return jsonify({"ok": False, "error": "Không tìm thấy tài khoản khớp với thông tin đã nhập!"}), 404

        otp_code = f"{secrets.randbelow(900000) + 100000:06d}"
        expires_at = int(time.time()) + 600
        recipient_email = str(user.get("email") or "").strip()

        cur.execute(
            "UPDATE account_security_otps SET is_used = 1 WHERE user_id = ? AND purpose = 'forgot_password' AND is_used = 0",
            (user["id"],)
        )
        target_key = f"forgot_pw:{user['id']}:{(recipient_email or user.get('username') or '').lower()}"
        cur.execute(
            "INSERT INTO account_security_otps (user_id, target_key, email, otp_code, purpose, is_used, expires_at, created_at) VALUES (?, ?, ?, ?, 'forgot_password', 0, ?, ?)",
            (user["id"], target_key, recipient_email or f"{user.get('username') or 'user'}@nexora.local", otp_code, expires_at, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        cur.execute(
            "UPDATE users SET otp_code = ?, otp_expires_at = ? WHERE id = ?",
            (otp_code, expires_at, user["id"])
        )
        conn.commit()
        conn.close()

        email_sent = False
        delivery_channel = "Kênh dự phòng cục bộ (Offline/Dev)"
        if recipient_email and "@" in recipient_email and not recipient_email.lower().endswith(".local"):
            send_result = {"sent": False}

            def _bg_send_otp():
                if callable(send_otp_email_fn):
                    try:
                        res_t = send_otp_email_fn(
                            recipient_email,
                            user.get("full_name") or user.get("username") or "Quý khách",
                            otp_code,
                            "Khôi phục mật khẩu tài khoản Nexora Mall"
                        )
                        ok_s = bool(res_t[0]) if isinstance(res_t, (tuple, list)) and len(res_t) > 0 else bool(res_t)
                        if ok_s:
                            send_result["sent"] = True
                    except Exception:
                        pass

            th_mail = threading.Thread(target=_bg_send_otp, daemon=True)
            th_mail.start()
            th_mail.join(timeout=2.5)
            if send_result["sent"]:
                email_sent = True
                delivery_channel = "Email Resend chính chủ"
            elif th_mail.is_alive():
                delivery_channel = "Đang gửi Email Resend nền (kèm dự phòng cục bộ)"

        masked = _mask_email(recipient_email)
        is_local = (request.remote_addr in ("127.0.0.1", "::1", "localhost")) or ("127.0.0.1" in (request.host or "")) or ("localhost" in (request.host or ""))
        payload = {
            "ok": True,
            "user_id": user["id"],
            "username": user.get("username"),
            "role": user.get("role") or "buyer",
            "masked_email": masked,
            "email_sent": email_sent,
            "delivery_channel": delivery_channel,
            "expires_in_seconds": 600,
            "message": (
                f"📩 Đã gửi mã OTP 6 số tới Email {masked} (Hiệu lực 10 phút, dùng 1 lần)!"
                if email_sent
                else f"📩 Đã tạo mã OTP 6 số cho {masked} qua kênh nội bộ (Hiệu lực 10 phút)!"
            )
        }
        if (not email_sent) or is_local:
            payload["demo_otp_hint"] = otp_code
            payload["otp_demo_code"] = otp_code
        return jsonify(payload), 200

    @app.route("/api/auth/forgot-password/reset", methods=["POST"])
    def v195_forgot_password_reset():
        data = request.get_json(silent=True) or {}
        identifier = str(data.get("identifier") or data.get("email") or data.get("username") or data.get("phone") or "").strip()
        otp_code = str(data.get("otp_code") or "").strip()
        new_password = str(data.get("new_password") or "").strip()
        confirm_password = data.get("confirm_password")

        if not identifier:
            return jsonify({"ok": False, "error": "Thiếu thông tin tài khoản (Email / Username / SĐT)!"}), 400
        if not otp_code or len(otp_code) != 6 or not otp_code.isdigit():
            return jsonify({"ok": False, "error": "Bắt buộc nhập mã OTP gồm đúng 6 chữ số!"}), 400
        if len(new_password) < 6:
            return jsonify({"ok": False, "error": "Mật khẩu mới phải có tối thiểu 6 ký tự!"}), 400
        if confirm_password is not None and str(confirm_password).strip() != new_password:
            return jsonify({"ok": False, "error": "Mật khẩu xác nhận không trùng khớp!"}), 400

        conn = get_conn()
        ensure_v195_schema(conn)
        cur = conn.cursor()
        user = _find_user_any(cur, identifier)
        if not user:
            conn.close()
            return jsonify({"ok": False, "error": "Không tìm thấy tài khoản!"}), 404

        now_ts = int(time.time())
        cur.execute(
            """SELECT id, otp_code, expires_at, is_used FROM account_security_otps
               WHERE user_id = ? AND purpose = 'forgot_password' AND is_used = 0
               ORDER BY id DESC LIMIT 1""",
            (user["id"],)
        )
        otp_row = cur.fetchone()
        if not otp_row:
            conn.close()
            return jsonify({"ok": False, "error": "Chưa có mã OTP hợp lệ hoặc mã OTP đã được sử dụng! Vui lòng gửi mã mới."}), 400

        if str(otp_row["otp_code"]).strip() != otp_code:
            conn.close()
            return jsonify({"ok": False, "error": "Mã OTP xác thực không chính xác! Vui lòng kiểm tra lại."}), 400

        if int(otp_row["expires_at"] or 0) > 0 and now_ts > int(otp_row["expires_at"]):
            cur.execute("UPDATE account_security_otps SET is_used = 1 WHERE id = ?", (otp_row["id"],))
            conn.commit()
            conn.close()
            return jsonify({"ok": False, "error": "Mã OTP đã hết hạn (quá 10 phút)! Vui lòng bấm gửi lại mã mới."}), 400

        new_hash = _sha256_hex(new_password)
        cur.execute("UPDATE account_security_otps SET is_used = 1 WHERE user_id = ? AND purpose = 'forgot_password'", (user["id"],))
        cur.execute(
            "UPDATE users SET password = ?, password_hash = ?, otp_code = '', otp_expires_at = 0 WHERE id = ?",
            (new_password, new_hash, user["id"])
        )
        try:
            cur.execute(
                """INSERT INTO security_audit_logs (event_type, severity, source_ip, endpoint, detail)
                   VALUES ('PASSWORD_RESET_OTP', 'INFO', ?, '/api/auth/forgot-password/reset', ?)""",
                (request.remote_addr or "127.0.0.1", f"User #{user['id']} ({user.get('username')}) reset password via verified OTP")
            )
        except Exception:
            pass
        conn.commit()
        conn.close()

        return jsonify({
            "ok": True,
            "username": user.get("username"),
            "role": user.get("role") or "buyer",
            "message": f"✅ Xác thực OTP thành công! Đã đặt lại mật khẩu mới cho tài khoản [{user.get('username') or user.get('email')}]."
        }), 200

    # -----------------------------------------------------------------------
    # B. DUAL-SHIPPER & CARGO CLASSIFICATION ENGINE
    # -----------------------------------------------------------------------
    def _evaluate_cart_cargo_and_shippers(cur, items_list):
        """
        Compute highest cargo_class, total weight, seller fleet availability,
        eligible shipping options, and blocked options.
        """
        highest_cc = "standard"
        total_weight = 0.0
        total_subtotal = 0.0
        needs_install = False
        seller_ids = set()
        item_summaries = []

        for it in (items_list or []):
            if not isinstance(it, dict):
                continue
            pid = int(it.get("product_id") or it.get("id") or 0)
            qty = max(1, int(it.get("quantity") or it.get("qty") or 1))
            price = float(it.get("price") or 0)
            name = str(it.get("name") or "")
            cat = str(it.get("category") or "")
            cc = str(it.get("cargo_class") or "").strip()
            w_kg = float(it.get("weight_kg") or 0)
            req_i = int(it.get("requires_installation") or 0)
            sid = int(it.get("seller_id") or 0)

            if pid > 0:
                cur.execute(
                    "SELECT id, seller_id, name, category, price, COALESCE(cargo_class, '') as cargo_class, COALESCE(weight_kg, 0) as weight_kg, COALESCE(requires_installation, 0) as requires_installation FROM products WHERE id = ?",
                    (pid,)
                )
                prow = cur.fetchone()
                if prow:
                    name = prow["name"] or name
                    cat = prow["category"] or cat
                    price = float(prow["price"] or price)
                    sid = int(prow["seller_id"] or sid or 1)
                    if prow["cargo_class"]:
                        cc = prow["cargo_class"]
                    if float(prow["weight_kg"] or 0) > 0:
                        w_kg = float(prow["weight_kg"])
                    req_i = int(prow["requires_installation"] or req_i)

            if cc not in CARGO_CLASSES:
                cc, inf_w, inf_i = _infer_cargo_class_for_product(name, cat, price)
                if w_kg <= 0:
                    w_kg = inf_w
                req_i = max(req_i, inf_i)
            elif w_kg <= 0:
                _, w_kg, _ = _infer_cargo_class_for_product(name, cat, price)

            if CARGO_SEVERITY_ORDER.get(cc, 1) > CARGO_SEVERITY_ORDER.get(highest_cc, 1):
                highest_cc = cc
            total_weight += round(w_kg * qty, 2)
            total_subtotal += price * qty
            if req_i:
                needs_install = True
            if sid > 0:
                seller_ids.add(sid)
            item_summaries.append({
                "product_id": pid,
                "name": name or f"Sản phẩm #{pid}",
                "cargo_class": cc,
                "cargo_label": CARGO_CLASSES[cc]["short_label"],
                "weight_kg": round(w_kg * qty, 2),
                "quantity": qty,
            })

        # Escalate to high_value_gpu if cart subtotal >= 15M and still standard/fragile
        if total_subtotal >= 15000000 and CARGO_SEVERITY_ORDER[highest_cc] < 3:
            highest_cc = "high_value_gpu"
        # Escalate to oversized_heavy if total weight >= 25kg
        if total_weight >= 25.0:
            highest_cc = "oversized_heavy"

        cargo_meta = CARGO_CLASSES[highest_cc]
        min_tier = int(cargo_meta["min_partner_tier"])

        # Query active shippers from DB
        cur.execute("SELECT * FROM shippers WHERE is_active = 1 ORDER BY fleet_type DESC, tier_level ASC")
        all_shippers = [dict(r) for r in cur.fetchall()]

        # Check if any seller in cart enabled shop_self_ship_enabled
        shop_fleet_available = False
        shop_fleet_row = None
        for sh in all_shippers:
            if sh.get("fleet_type") == "shop_fleet":
                if not seller_ids or int(sh.get("seller_id") or 0) in seller_ids or shop_fleet_row is None:
                    shop_fleet_row = sh
                    shop_fleet_available = True
        if not shop_fleet_available and seller_ids:
            placeholders = ",".join("?" for _ in seller_ids)
            cur.execute(
                f"SELECT id, COALESCE(company_name, full_name, username) as sname, COALESCE(shop_self_ship_enabled, 1) as enabled, COALESCE(shop_fleet_note, '') as note FROM users WHERE id IN ({placeholders}) AND COALESCE(shop_self_ship_enabled, 1) = 1 LIMIT 1",
                tuple(seller_ids)
            )
            sr = cur.fetchone()
            if sr:
                shop_fleet_available = True
                shop_fleet_row = {
                    "id": 0,
                    "full_name": f"Đội Giao Lắp Riêng — {sr['sname']}",
                    "fleet_type": "shop_fleet",
                    "seller_id": sr["id"],
                    "partner_company": sr["sname"],
                    "tier_code": "SHOP_FLEET",
                    "tier_level": 4,
                    "vehicle_type": "Xe tải / Kỹ thuật viên nội bộ của Shop",
                    "max_weight_kg": 600.0,
                    "supports_installation": 1,
                    "rating": 4.98,
                    "damage_rate_pct": 0.02,
                    "deposit_escrow": 100000000,
                    "note": sr["note"]
                }

        eligible_options = []
        blocked_options = []

        # Option Source 1: Shop Self-Delivery Fleet
        if shop_fleet_available and shop_fleet_row:
            sf_fee = 0 if (highest_cc == "oversized_heavy" and total_subtotal >= 20000000) else PARTNER_TIER_CATALOG["SHOP_FLEET"]["base_fee"]
            eligible_options.append({
                "option_id": f"shop_fleet_{shop_fleet_row.get('id', 0)}",
                "shipper_id": int(shop_fleet_row.get("id") or 0),
                "shipper_mode": "shop_fleet",
                "tier_code": "SHOP_FLEET",
                "tier_level": 4,
                "title": shop_fleet_row.get("full_name") or PARTNER_TIER_CATALOG["SHOP_FLEET"]["name"],
                "partner_company": shop_fleet_row.get("partner_company") or "Đội xe nội bộ Gian hàng",
                "vehicle_type": shop_fleet_row.get("vehicle_type") or PARTNER_TIER_CATALOG["SHOP_FLEET"]["vehicle_type"],
                "fee": sf_fee,
                "sla_text": "Tận dụng nhân sự giao & lắp đặt riêng của Shop (Khuyên dùng cho hàng to/nặng)",
                "supports_installation": True,
                "rating": float(shop_fleet_row.get("rating") or 4.98),
                "damage_rate_pct": float(shop_fleet_row.get("damage_rate_pct") or 0.02),
                "deposit_escrow": float(shop_fleet_row.get("deposit_escrow") or 100000000),
                "is_recommended": bool(highest_cc == "oversized_heavy"),
                "badge_text": "⭐ KHUYÊN DÙNG — ĐỘI XE SHOP" if highest_cc == "oversized_heavy" else "🏪 ĐỘI XE RIÊNG CỦA SHOP",
                "badge_color": "success"
            })

        # Option Source 2: Partner Shippers across 4 quality tiers
        by_tier = {}
        for sh in all_shippers:
            if sh.get("fleet_type") == "partner_fleet":
                tc = sh.get("tier_code") or "T1_STANDARD"
                if tc not in by_tier:
                    by_tier[tc] = sh

        for tcode in ("T1_STANDARD", "T2_PRO_FRAGILE", "T3_ELITE_HIGHVAL", "T4_HEAVY_FREIGHT"):
            meta = PARTNER_TIER_CATALOG[tcode]
            db_sh = by_tier.get(tcode) or {}
            t_lvl = int(meta["tier_level"])
            opt_obj = {
                "option_id": f"partner_{tcode}_{db_sh.get('id', t_lvl)}",
                "shipper_id": int(db_sh.get("id") or 0),
                "shipper_mode": "partner_fleet",
                "tier_code": tcode,
                "tier_level": t_lvl,
                "title": db_sh.get("full_name") or meta["name"],
                "partner_company": db_sh.get("partner_company") or "NX Express Partner",
                "vehicle_type": db_sh.get("vehicle_type") or meta["vehicle_type"],
                "fee": int(meta["base_fee"]),
                "sla_text": meta["sla_text"],
                "supports_installation": bool(db_sh.get("supports_installation", meta["supports_installation"])),
                "rating": float(db_sh.get("rating") or meta["min_rating"]),
                "damage_rate_pct": float(db_sh.get("damage_rate_pct") or 0.2),
                "deposit_escrow": float(db_sh.get("deposit_escrow") or meta["deposit_escrow"]),
                "is_recommended": (tcode == cargo_meta["recommended_tier"]),
                "badge_text": f"ĐỐI TÁC CẤP {t_lvl}",
                "badge_color": meta["badge_color"]
            }
            if t_lvl >= min_tier:
                eligible_options.append(opt_obj)
            else:
                opt_obj["blocked"] = True
                opt_obj["blocked_reason"] = (
                    f"Không đủ chuẩn cho [{cargo_meta['short_label']}]: yêu cầu tối thiểu Đối tác Cấp {min_tier} "
                    f"hoặc Đội xe riêng của Shop."
                )
                blocked_options.append(opt_obj)

        # Put recommended option first
        eligible_options.sort(key=lambda x: (0 if x.get("is_recommended") else 1, x.get("fee", 0)))

        return {
            "cargo_class": highest_cc,
            "cargo_meta": cargo_meta,
            "enforcement_mode": cargo_meta["enforcement_mode"],
            "enforcement_label": cargo_meta["enforcement_label"],
            "rule_reason": cargo_meta["rule_reason"],
            "min_partner_tier": min_tier,
            "total_weight_kg": round(total_weight, 2),
            "total_subtotal": round(total_subtotal, 0),
            "requires_installation": needs_install,
            "items_breakdown": item_summaries,
            "eligible_options": eligible_options,
            "blocked_options": blocked_options,
            "default_option": eligible_options[0] if eligible_options else None,
        }

    def _validate_selected_shipper_for_cargo(cargo_class: str, shipper_mode: str, shipper_tier: str):
        meta = CARGO_CLASSES.get(cargo_class, CARGO_CLASSES["standard"])
        min_tier = int(meta["min_partner_tier"])
        smode = (shipper_mode or "partner_fleet").strip().lower()
        stier = (shipper_tier or "").strip().upper()

        if smode == "shop_fleet" or stier == "SHOP_FLEET":
            return True, ""

        t_info = PARTNER_TIER_CATALOG.get(stier)
        if not t_info:
            return False, f"Hạng Shipper [{stier or 'EMPTY'}] không hợp lệ!"
        if int(t_info["tier_level"]) < min_tier:
            return (
                False,
                f"Mặt hàng thuộc nhóm [{meta['label']}] — BẮT BUỘC dùng Shipper Đối tác Cấp {min_tier}+ hoặc Đội xe riêng của Shop (không thể chọn {stier})!"
            )
        return True, ""

    @app.route("/api/shipping/cargo-rules", methods=["GET"])
    def v195_get_cargo_rules():
        return jsonify({
            "ok": True,
            "cargo_classes": CARGO_CLASSES,
            "partner_tiers": PARTNER_TIER_CATALOG
        }), 200

    @app.route("/api/shipping/recommend-options", methods=["POST"])
    def v195_recommend_shipping_options():
        data = request.get_json(silent=True) or {}
        items = data.get("items") or []
        if not items and data.get("product_ids"):
            items = [{"product_id": pid, "quantity": 1} for pid in data.get("product_ids")]

        conn = get_conn()
        ensure_v195_schema(conn)
        cur = conn.cursor()
        rec = _evaluate_cart_cargo_and_shippers(cur, items)
        conn.close()
        return jsonify({"ok": True, **rec}), 200

    # Wrap Checkout endpoints to enforce cargo-class & persist shipper metadata
    def _wrap_checkout_endpoint(endpoint_name: str):
        orig = app.view_functions.get(endpoint_name)
        if not orig or getattr(orig, "_v195_wrapped", False):
            return

        @wraps(orig)
        def wrapped(*args, **kwargs):
            data = request.get_json(silent=True) or {}
            items = data.get("items") or []
            req_shipper_mode = str(data.get("shipper_mode") or "").strip().lower()
            req_shipper_tier = str(data.get("shipper_tier") or "").strip().upper()
            req_shipper_id = int(data.get("shipper_id") or 0)
            req_shipper_name = str(data.get("shipper_name") or "").strip()
            req_ship_fee = data.get("shipping_fee")

            conn = get_conn()
            ensure_v195_schema(conn)
            cur = conn.cursor()
            rec = _evaluate_cart_cargo_and_shippers(cur, items)
            cargo_cc = rec["cargo_class"]
            rule_mode = rec["enforcement_mode"]

            # If client explicitly sent a shipper_tier/mode, validate strictly!
            if req_shipper_tier or req_shipper_mode:
                ok_ship, err_ship = _validate_selected_shipper_for_cargo(
                    cargo_cc,
                    req_shipper_mode or ("shop_fleet" if req_shipper_tier == "SHOP_FLEET" else "partner_fleet"),
                    req_shipper_tier or ("SHOP_FLEET" if req_shipper_mode == "shop_fleet" else "T1_STANDARD")
                )
                if not ok_ship:
                    conn.close()
                    return jsonify({
                        "ok": False,
                        "cargo_class": cargo_cc,
                        "enforcement_mode": rule_mode,
                        "error": err_ship
                    }), 400
                chosen_mode = req_shipper_mode or ("shop_fleet" if req_shipper_tier == "SHOP_FLEET" else "partner_fleet")
                chosen_tier = req_shipper_tier or ("SHOP_FLEET" if chosen_mode == "shop_fleet" else rec["default_option"]["tier_code"])
                chosen_name = req_shipper_name or PARTNER_TIER_CATALOG.get(chosen_tier, {}).get("name", "Shipper Nexora")
                chosen_id = req_shipper_id
                chosen_fee = float(req_ship_fee if req_ship_fee is not None else PARTNER_TIER_CATALOG.get(chosen_tier, {}).get("base_fee", 30000))
            else:
                def_opt = rec.get("default_option") or {}
                chosen_mode = def_opt.get("shipper_mode", "partner_fleet")
                chosen_tier = def_opt.get("tier_code", "T1_STANDARD")
                chosen_name = def_opt.get("title", "NX Express Standard")
                chosen_id = int(def_opt.get("shipper_id") or 0)
                chosen_fee = float(def_opt.get("fee", 30000))
            conn.close()

            resp = orig(*args, **kwargs)
            # Attach cargo/shipper fields to created order in SQLite
            try:
                resp_obj = resp[0] if isinstance(resp, tuple) else resp
                status_c = resp[1] if isinstance(resp, tuple) and len(resp) > 1 else getattr(resp_obj, "status_code", 200)
                if status_c < 400 and hasattr(resp_obj, "get_json"):
                    j = resp_obj.get_json(silent=True) or {}
                    oid = j.get("order_id")
                    if oid:
                        oid_clean = int(str(oid).replace("#NVD-", "").replace("NVD-", "").strip())
                        c2 = get_conn()
                        c2.execute(
                            """UPDATE orders
                               SET cargo_class = ?, cargo_rule_mode = ?, shipper_mode = ?,
                                   shipper_id = ?, shipper_tier = ?, shipper_name = ?,
                                   shipping_fee = ?, carrier_name = ?
                               WHERE id = ?""",
                            (cargo_cc, rule_mode, chosen_mode, chosen_id, chosen_tier, chosen_name, chosen_fee, chosen_name, oid_clean)
                        )
                        c2.commit()
                        c2.close()
            except Exception:
                pass
            return resp

        wrapped._v195_wrapped = True
        app.view_functions[endpoint_name] = wrapped

    _wrap_checkout_endpoint("create_two_step_qr_payment_session")
    _wrap_checkout_endpoint("order_service.checkout")

    # -----------------------------------------------------------------------
    # C. SHIPPER OPERATIONS PORTAL & SELLER SHOP FLEET & ADMIN SHIPPER TIERS
    # -----------------------------------------------------------------------
    @app.route("/api/shipper/dashboard", methods=["GET"])
    def v195_shipper_dashboard():
        conn = get_conn()
        ensure_v195_schema(conn)
        cur = conn.cursor()
        u = _resolve_auth_user(cur)
        if not u:
            conn.close()
            return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập tài khoản Shipper / Shop / Admin!"}), 401
        if not _is_shipper_or_ops(u):
            conn.close()
            return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Cổng Điều Phối Shipper chỉ dành cho Shipper, Chủ Shop (Đội xe nội bộ) hoặc Admin!"}), 403

        role = str(u.get("role") or "").lower()
        uid = int(u["id"])

        # Resolve shipper profile for logged-in user
        cur.execute("SELECT * FROM shippers WHERE user_id = ? LIMIT 1", (uid,))
        sh_row = cur.fetchone()
        if not sh_row and role == "seller":
            cur.execute("SELECT * FROM shippers WHERE seller_id = ? AND fleet_type = 'shop_fleet' LIMIT 1", (uid,))
            sh_row = cur.fetchone()
        if sh_row:
            profile = dict(sh_row)
        elif role == "admin":
            profile = {
                "id": 0,
                "full_name": f"Điều Phối Tổng ({u.get('full_name') or u.get('username')})",
                "fleet_type": "admin_all",
                "tier_code": "T4_HEAVY_FREIGHT",
                "tier_level": 4,
                "vehicle_type": "Toàn quyền điều phối 4 cấp & Đội xe Shop",
                "max_weight_kg": 999.0,
                "supports_installation": 1,
                "rating": 5.0,
                "damage_rate_pct": 0.0,
                "deposit_escrow": 100000000,
                "completed_deliveries": 0
            }
        elif role == "seller":
            profile = {
                "id": 0,
                "full_name": f"Đội Giao Lắp Riêng — {u.get('company_name') or u.get('full_name') or u.get('username')}",
                "fleet_type": "shop_fleet",
                "seller_id": uid,
                "tier_code": "SHOP_FLEET",
                "tier_level": 4,
                "vehicle_type": "Xe tải & Kỹ thuật viên nội bộ Shop",
                "max_weight_kg": 600.0,
                "supports_installation": 1,
                "rating": 4.95,
                "damage_rate_pct": 0.05,
                "deposit_escrow": 50000000,
                "completed_deliveries": 0
            }
        else:
            profile = {
                "id": 0,
                "full_name": u.get("full_name") or u.get("username"),
                "fleet_type": "partner_fleet",
                "tier_code": "T1_STANDARD",
                "tier_level": 1,
                "vehicle_type": "Xe máy phổ thông (≤ 15kg)",
                "max_weight_kg": 15.0,
                "supports_installation": 0,
                "rating": 4.6,
                "damage_rate_pct": 0.5,
                "deposit_escrow": 2000000,
                "completed_deliveries": 0
            }

        my_tier_lvl = int(profile.get("tier_level") or 1)
        my_fleet = str(profile.get("fleet_type") or "partner_fleet")

        cur.execute(
            """SELECT o.*,
                      (SELECT GROUP_CONCAT(COALESCE(oi.product_name_snapshot, p.name), ', ')
                       FROM order_items oi LEFT JOIN products p ON oi.product_id = p.id
                       WHERE oi.order_id = o.id) as items_summary,
                      (SELECT oi.seller_id FROM order_items oi WHERE oi.order_id = o.id LIMIT 1) as order_seller_id
               FROM orders o
               ORDER BY o.id DESC LIMIT 40"""
        )
        raw_orders = [dict(r) for r in cur.fetchall()]

        qualified_orders = []
        restricted_orders = []
        for o in raw_orders:
            cc = (o.get("cargo_class") or "standard").strip()
            if cc not in CARGO_CLASSES:
                cc = "standard"
            cmeta = CARGO_CLASSES[cc]
            req_lvl = int(cmeta["min_partner_tier"])
            o["cargo_class"] = cc
            o["cargo_label"] = cmeta["label"]
            o["cargo_badge_color"] = cmeta["badge_color"]
            o["required_tier_level"] = req_lvl
            o["tracking_code"] = o.get("tracking_code") or f"NVX-{o['id']}"
            o["shipper_mode"] = o.get("shipper_mode") or "partner_fleet"
            o["shipper_tier"] = o.get("shipper_tier") or cmeta["recommended_tier"]

            # Determine qualification
            if role == "admin":
                can_handle = True
                lock_reason = ""
            elif my_fleet == "shop_fleet":
                # Shop fleet handles own shop's orders or shop_fleet orders
                can_handle = (int(o.get("order_seller_id") or 0) == uid) or (o["shipper_mode"] == "shop_fleet")
                lock_reason = "Đơn hàng thuộc gian hàng đối tác khác." if not can_handle else ""
            else:
                if o["shipper_mode"] == "shop_fleet" and cc == "oversized_heavy" and my_tier_lvl < 4:
                    can_handle = False
                    lock_reason = "Đơn siêu trọng ưu tiên Đội xe Shop hoặc Đối tác Xe tải Cấp 4."
                elif my_tier_lvl < req_lvl:
                    can_handle = False
                    lock_reason = f"Yêu cầu Shipper Đối tác Cấp {req_lvl}+ (bạn hiện ở Cấp {my_tier_lvl})."
                else:
                    can_handle = True
                    lock_reason = ""

            o["can_handle"] = can_handle
            o["lock_reason"] = lock_reason
            if can_handle:
                qualified_orders.append(o)
            else:
                restricted_orders.append(o)

        cur.execute("SELECT * FROM shippers ORDER BY fleet_type DESC, tier_level DESC, id ASC")
        all_fleet = [dict(r) for r in cur.fetchall()]
        conn.close()

        return jsonify({
            "ok": True,
            "user_role": role,
            "shipper_profile": profile,
            "cargo_classes": CARGO_CLASSES,
            "partner_tiers": PARTNER_TIER_CATALOG,
            "qualified_orders": qualified_orders,
            "restricted_orders": restricted_orders[:12],
            "all_fleet_summary": all_fleet,
            "stats": {
                "qualified_count": len(qualified_orders),
                "restricted_count": len(restricted_orders),
                "in_transit_count": sum(1 for x in qualified_orders if str(x.get("status") or "").lower() == "shipping"),
                "completed_count": sum(1 for x in qualified_orders if str(x.get("status") or "").lower() == "completed"),
            }
        }), 200

    @app.route("/api/shipper/orders/<int:order_id>/action", methods=["POST"])
    def v195_shipper_order_action(order_id):
        conn = get_conn()
        ensure_v195_schema(conn)
        cur = conn.cursor()
        u = _resolve_auth_user(cur)
        if not u:
            conn.close()
            return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập tài khoản Shipper / Shop / Admin!"}), 401
        if not _is_shipper_or_ops(u):
            conn.close()
            return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Không có quyền tác nghiệp vận đơn Shipper!"}), 403

        data = request.get_json(silent=True) or {}
        action = str(data.get("action") or "accept").strip().lower()
        pod_note = str(data.get("pod_note") or "Đã đồng kiểm Serial & ký nhận nguyên vẹn").strip()

        cur.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        o_row = cur.fetchone()
        if not o_row:
            conn.close()
            return jsonify({"ok": False, "error": f"Không tìm thấy đơn hàng #{order_id}!"}), 404
        order = dict(o_row)

        role = str(u.get("role") or "").lower()
        uid = int(u["id"])
        cc = (order.get("cargo_class") or "standard").strip()
        cmeta = CARGO_CLASSES.get(cc, CARGO_CLASSES["standard"])
        req_lvl = int(cmeta["min_partner_tier"])

        cur.execute("SELECT * FROM shippers WHERE user_id = ? LIMIT 1", (uid,))
        sh_row = cur.fetchone()
        shipper_id = int(sh_row["id"]) if sh_row else 0
        shipper_name = (sh_row["full_name"] if sh_row else (u.get("full_name") or u.get("username") or "Shipper NX"))
        shipper_tier = (sh_row["tier_code"] if sh_row else ("SHOP_FLEET" if role == "seller" else ("T4_HEAVY_FREIGHT" if role == "admin" else "T1_STANDARD")))
        my_lvl = int(sh_row["tier_level"]) if sh_row else (4 if role in ("admin", "seller") else 1)

        if role == "shipper" and my_lvl < req_lvl:
            conn.close()
            return jsonify({
                "ok": False,
                "forbidden": True,
                "error": f"HTTP 403: Hạng Shipper [{shipper_tier} - Cấp {my_lvl}] không đủ chuẩn nhận đơn [{cmeta['label']}] (Yêu cầu tối thiểu Cấp {req_lvl})!"
            }), 403

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if action in ("accept", "pickup"):
            new_status = "confirmed" if action == "accept" else "shipping"
            new_stage = "SHIPPER_ASSIGNED" if action == "accept" else "IN_TRANSIT"
            cur.execute(
                """UPDATE orders
                   SET status = ?, logistics_stage = ?, shipper_id = ?, shipper_name = ?,
                       shipper_tier = ?, carrier_name = ?, shipped_at = CASE WHEN ? = 'shipping' THEN ? ELSE shipped_at END
                   WHERE id = ?""",
                (new_status, new_stage, shipper_id, shipper_name, shipper_tier, shipper_name, new_status, now_str, order_id)
            )
            msg = f"🚚 Đã {'tiếp nhận' if action == 'accept' else 'lấy hàng & xuất phát giao'} đơn #NVD-{order_id} ({cmeta['short_label']})!"
        elif action in ("in_transit", "shipping"):
            cur.execute(
                """UPDATE orders
                   SET status = 'shipping', logistics_stage = 'IN_TRANSIT',
                       shipper_id = ?, shipper_name = ?, shipper_tier = ?, carrier_name = ?, shipped_at = ?
                   WHERE id = ?""",
                (shipper_id, shipper_name, shipper_tier, shipper_name, now_str, order_id)
            )
            msg = f"🚛 Đơn #NVD-{order_id} đang trên tuyến giao hàng ({shipper_name})!"
        elif action in ("complete_pod", "delivered", "complete"):
            cur.execute(
                """UPDATE orders
                   SET status = 'completed', escrow_status = 'released', logistics_stage = 'DELIVERED_POD',
                       shipper_id = ?, shipper_name = ?, shipper_tier = ?, shipper_pod_note = ?
                   WHERE id = ?""",
                (shipper_id, shipper_name, shipper_tier, pod_note[:300], order_id)
            )
            if shipper_id > 0:
                cur.execute("UPDATE shippers SET completed_deliveries = completed_deliveries + 1 WHERE id = ?", (shipper_id,))
            msg = f"✅ Đã xác nhận giao thành công (POD) đơn #NVD-{order_id} & giải ngân Escrow tự động!"
        else:
            conn.close()
            return jsonify({"ok": False, "error": f"Thao tác [{action}] không hợp lệ!"}), 400

        conn.commit()
        conn.close()
        return jsonify({"ok": True, "order_id": order_id, "action": action, "shipper_tier": shipper_tier, "message": msg}), 200

    @app.route("/api/seller/shop-fleet/config", methods=["GET", "POST"])
    def v195_seller_shop_fleet_config():
        conn = get_conn()
        ensure_v195_schema(conn)
        cur = conn.cursor()
        u = _resolve_auth_user(cur)
        if not u:
            conn.close()
            return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập Kênh Người Bán!"}), 401
        if not _is_seller_or_admin(u):
            conn.close()
            return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Chủ Gian Hàng hoặc Admin mới được cấu hình Đội xe giao hàng Shop!"}), 403

        sid = int(u["id"])
        sname = u.get("company_name") or u.get("full_name") or u.get("username") or f"Shop #{sid}"

        if request.method == "GET":
            cur.execute("SELECT * FROM shippers WHERE seller_id = ? AND fleet_type = 'shop_fleet' LIMIT 1", (sid,))
            srow = cur.fetchone()
            conn.close()
            return jsonify({
                "ok": True,
                "seller_id": sid,
                "store_name": sname,
                "shop_self_ship_enabled": bool(int(u.get("shop_self_ship_enabled") if u.get("shop_self_ship_enabled") is not None else 1)),
                "shop_fleet_note": u.get("shop_fleet_note") or "Đội xe tải & kỹ thuật viên lắp đặt tận nơi của Shop",
                "fleet_profile": dict(srow) if srow else None
            }), 200

        data = request.get_json(silent=True) or {}
        enabled = 1 if data.get("shop_self_ship_enabled", True) else 0
        note = str(data.get("shop_fleet_note") or "Xe tải nội bộ Shop + Kỹ thuật viên lắp đặt tận nơi").strip()[:240]
        vehicle = str(data.get("vehicle_type") or "Xe tải 500kg + 2 kỹ thuật viên lắp đặt").strip()[:120]
        max_w = max(20.0, min(2000.0, float(data.get("max_weight_kg") or 600.0)))
        supports_inst = 1 if data.get("supports_installation", True) else 0

        cur.execute(
            "UPDATE users SET shop_self_ship_enabled = ?, shop_fleet_note = ? WHERE id = ?",
            (enabled, note, sid)
        )
        cur.execute("SELECT id FROM shippers WHERE seller_id = ? AND fleet_type = 'shop_fleet' LIMIT 1", (sid,))
        ex = cur.fetchone()
        if ex:
            cur.execute(
                """UPDATE shippers
                   SET full_name = ?, vehicle_type = ?, max_weight_kg = ?, supports_installation = ?, is_active = ?
                   WHERE id = ?""",
                (f"Đội Giao Lắp Riêng — {sname}", vehicle, max_w, supports_inst, enabled, ex["id"])
            )
        else:
            cur.execute(
                """INSERT INTO shippers (
                    user_id, full_name, phone, fleet_type, seller_id, partner_company,
                    tier_code, tier_level, vehicle_type, max_weight_kg, supports_installation,
                    rating, damage_rate_pct, deposit_escrow, completed_deliveries, is_active
                ) VALUES (?, ?, ?, 'shop_fleet', ?, ?, 'SHOP_FLEET', 4, ?, ?, ?, 4.98, 0.02, 100000000, 0, ?)""",
                (sid, f"Đội Giao Lắp Riêng — {sname}", u.get("phone") or "0988777666", sid, sname, vehicle, max_w, supports_inst, enabled)
            )
        conn.commit()
        conn.close()
        return jsonify({
            "ok": True,
            "shop_self_ship_enabled": bool(enabled),
            "shop_fleet_note": note,
            "vehicle_type": vehicle,
            "max_weight_kg": max_w,
            "supports_installation": bool(supports_inst),
            "message": f"🚚 Đã {'BẬT' if enabled else 'TẮT'} Đội Shipper & Lắp Đặt Riêng của Gian hàng [{sname}]!"
        }), 200

    @app.route("/api/admin-dispute/shippers", methods=["GET"])
    def v195_admin_list_shippers():
        conn = get_conn()
        ensure_v195_schema(conn)
        cur = conn.cursor()
        u = _resolve_auth_user(cur)
        if not u:
            conn.close()
            return jsonify({"ok": False, "require_login": True, "error": "Cần đăng nhập Admin!"}), 401
        if not _is_admin(u):
            conn.close()
            return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Admin mới có quyền quản trị phân cấp Shipper!"}), 403

        cur.execute("SELECT * FROM shippers ORDER BY fleet_type DESC, tier_level DESC, id ASC")
        shippers = [dict(r) for r in cur.fetchall()]
        cur.execute("SELECT cargo_class, COUNT(*) as cnt FROM products GROUP BY cargo_class")
        cargo_counts = {str(r["cargo_class"] or "standard"): int(r["cnt"]) for r in cur.fetchall()}
        conn.close()
        return jsonify({
            "ok": True,
            "shippers": shippers,
            "cargo_counts": cargo_counts,
            "cargo_classes": CARGO_CLASSES,
            "partner_tiers": PARTNER_TIER_CATALOG
        }), 200

    @app.route("/api/admin-dispute/shippers/update-tier", methods=["POST"])
    def v195_admin_update_shipper_tier():
        conn = get_conn()
        ensure_v195_schema(conn)
        cur = conn.cursor()
        u = _resolve_auth_user(cur)
        if not u:
            conn.close()
            return jsonify({"ok": False, "require_login": True, "error": "Cần đăng nhập Admin!"}), 401
        if not _is_admin(u):
            conn.close()
            return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Admin mới được đổi cấp chất lượng Shipper!"}), 403

        data = request.get_json(silent=True) or {}
        shipper_id = int(data.get("shipper_id") or 0)
        tier_code = str(data.get("tier_code") or "T1_STANDARD").strip().upper()
        if tier_code not in PARTNER_TIER_CATALOG:
            conn.close()
            return jsonify({"ok": False, "error": f"Hạng Shipper [{tier_code}] không tồn tại!"}), 400

        cur.execute("SELECT * FROM shippers WHERE id = ?", (shipper_id,))
        ex = cur.fetchone()
        if not ex:
            conn.close()
            return jsonify({"ok": False, "error": "Không tìm thấy hồ sơ Shipper!"}), 404

        meta = PARTNER_TIER_CATALOG[tier_code]
        is_active = 1 if data.get("is_active", ex["is_active"]) else 0
        deposit = float(data.get("deposit_escrow") if data.get("deposit_escrow") is not None else meta["deposit_escrow"])
        max_w = float(data.get("max_weight_kg") if data.get("max_weight_kg") is not None else meta["max_weight_kg"])
        supports_inst = 1 if data.get("supports_installation", meta["supports_installation"]) else 0

        cur.execute(
            """UPDATE shippers
               SET tier_code = ?, tier_level = ?, deposit_escrow = ?, max_weight_kg = ?,
                   supports_installation = ?, is_active = ?
               WHERE id = ?""",
            (tier_code, int(meta["tier_level"]), deposit, max_w, supports_inst, is_active, shipper_id)
        )
        conn.commit()
        conn.close()
        return jsonify({
            "ok": True,
            "shipper_id": shipper_id,
            "tier_code": tier_code,
            "tier_level": int(meta["tier_level"]),
            "is_active": bool(is_active),
            "message": f"✅ Admin đã cập nhật Shipper #{shipper_id} sang hạng [{tier_code} — Cấp {meta['tier_level']}]!"
        }), 200

    # -----------------------------------------------------------------------
    # D. ADMIN LIVING ECOSYSTEM BOT ENGINE (TOGGLEABLE ON / OFF)
    # -----------------------------------------------------------------------
    def _run_one_ecosystem_bot_tick(actor_label: str = "daemon"):
        if not _BOT_TICK_LOCK.acquire(blocking=False):
            return {"ok": False, "skipped": True, "message": "Chu kỳ Bot trước đang chạy, bỏ qua lượt trùng."}
        actions_done = []
        conn = None
        try:
            conn = get_conn()
            ensure_v195_schema(conn)
            cur = conn.cursor()

            cur.execute("SELECT * FROM ecosystem_bot_config WHERE id = 1")
            cfg = dict(cur.fetchone())
            tick_no = int(cfg.get("total_ticks") or 0) + 1
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            suffix = f"{int(time.time()) % 100000}_{secrets.randbelow(899) + 100}"

            def _log(btype: str, act: str, detail: str):
                cur.execute(
                    "INSERT INTO ecosystem_bot_logs (tick_no, bot_type, action, detail, created_at) VALUES (?, ?, ?, ?, ?)",
                    (tick_no, btype, act, detail[:400], now_str)
                )
                actions_done.append({"bot_type": btype, "action": act, "detail": detail})

            # 1. Auto-register Bot Seller + Product (with cargo_class & Shop Fleet)
            if int(cfg.get("auto_register_seller") or 0) == 1:
                cur.execute("SELECT COUNT(*) as c FROM users WHERE is_bot_account = 1 AND role = 'seller'")
                cur_bot_sellers = int(cur.fetchone()["c"] or 0)
                max_s = int(cfg.get("max_bot_sellers") or 8)
                bot_seller_id = None
                if cur_bot_sellers < max_s:
                    s_uname = f"bot_shop_{suffix}"
                    s_email = f"{s_uname}@bot.nexora.local"
                    s_store = random.choice([
                        "Nexora Electro Hub", "Apex Cooling & Fridge Store",
                        "Titan Server & AI Rack Mall", "CyberGear Pro Official",
                        "Vanguard Display & PC Lab"
                    ]) + f" #{tick_no}"
                    pw_h = _sha256_hex("BotPass@2026")
                    cur.execute(
                        """INSERT INTO users (
                            username, full_name, email, password, password_hash, role,
                            company_name, phone, wallet_balance, coins,
                            shop_self_ship_enabled, shop_fleet_note, is_bot_account
                        ) VALUES (?, ?, ?, 'BotPass@2026', ?, 'seller', ?, '0981000222', 10000000, 50000, 1, 'Đội xe tải lắp đặt tự động của Bot Shop', 1)""",
                        (s_uname, s_store, s_email, pw_h, s_store)
                    )
                    bot_seller_id = int(cur.lastrowid)
                    _log("seller_bot", "REGISTER_SELLER", f"Đăng ký gian hàng đối tác mới [{s_store}] (User #{bot_seller_id}, đã bật Đội xe Shop).")

                    # Add 1 cargo-classified product for this bot shop
                    sample_catalog = [
                        (f"Tủ Lạnh AI Smart Inverter 550L #{tick_no}", "home_living", 21900000, "oversized_heavy", 82.0, 1, "/assets/icons/default/cat_home_living.png"),
                        (f"Màn Hình OLED Gaming 27 inch 240Hz #{tick_no}", "monitor", 13490000, "fragile_tech", 6.2, 0, "/assets/icons/default/cat_gpu.png"),
                        (f"Card RTX 4080 Super OC 16GB #{tick_no}", "gpu", 27990000, "high_value_gpu", 3.4, 0, "/assets/icons/default/cat_gpu.png"),
                        (f"Bàn Phím Cơ Wireless Gasket Pro #{tick_no}", "keyboard", 1890000, "standard", 1.1, 0, "/assets/icons/default/cat_keyboard.png"),
                    ]
                    pname, pcat, pprice, pcc, pwkg, pinst, pimg = sample_catalog[tick_no % len(sample_catalog)]
                    cur.execute(
                        """INSERT INTO products (
                            seller_id, name, category, price, old_price, discount_badge, stock,
                            unit, warranty, image_url, description, is_flash_sale,
                            cargo_class, weight_kg, requires_installation, is_bot_product
                        ) VALUES (?, ?, ?, ?, ?, '-10%', 15, 'Chiếc', '24 tháng Chính hãng', ?, ?, 0, ?, ?, ?, 1)""",
                        (bot_seller_id, pname, pcat, pprice, round(pprice * 1.12), pimg,
                         f"Sản phẩm tự vận hành bởi Hệ sinh thái Bot (Nhóm hàng: {pcc}).", pcc, pwkg, pinst)
                    )
                    new_pid = int(cur.lastrowid)
                    _log("seller_bot", "LIST_PRODUCT", f"Đăng sản phẩm #{new_pid} [{pname}] thuộc nhóm [{pcc}] ({pwkg}kg).")
                else:
                    cur.execute("SELECT id, company_name FROM users WHERE is_bot_account = 1 AND role = 'seller' ORDER BY RANDOM() LIMIT 1")
                    r_bs = cur.fetchone()
                    if r_bs:
                        _log("seller_bot", "RESTOCK_SYNC", f"Gian hàng Bot [{r_bs['company_name']}] đã chạm ngưỡng {max_s} shop — cập nhật tồn kho định kỳ.")

            # 2. Auto-register Bot Buyer
            bot_buyer_id = None
            bot_buyer_name = "Bot Buyer"
            if int(cfg.get("auto_register_buyer") or 0) == 1:
                cur.execute("SELECT COUNT(*) as c FROM users WHERE is_bot_account = 1 AND role IN ('buyer', 'user')")
                cur_bot_buyers = int(cur.fetchone()["c"] or 0)
                max_b = int(cfg.get("max_bot_buyers") or 15)
                if cur_bot_buyers < max_b:
                    b_uname = f"bot_buyer_{suffix}"
                    b_email = f"{b_uname}@bot.nexora.local"
                    b_name = random.choice(["Minh Quân", "Khánh Linh", "Gia Huy", "Thảo Vy", "Đức Anh"]) + f" (Bot #{tick_no})"
                    pw_h = _sha256_hex("BotPass@2026")
                    cur.execute(
                        """INSERT INTO users (
                            username, full_name, email, password, password_hash, role,
                            phone, address, wallet_balance, coins, is_bot_account
                        ) VALUES (?, ?, ?, 'BotPass@2026', ?, 'buyer', '0912345678', 'Quận 1, TP. Hồ Chí Minh', 50000000, 35000, 1)""",
                        (b_uname, b_name, b_email, pw_h)
                    )
                    bot_buyer_id = int(cur.lastrowid)
                    bot_buyer_name = b_name
                    _log("buyer_bot", "REGISTER_BUYER", f"Đăng ký khách mua mới [{b_name}] (User #{bot_buyer_id}).")
                else:
                    cur.execute("SELECT id, full_name FROM users WHERE is_bot_account = 1 AND role IN ('buyer', 'user') ORDER BY RANDOM() LIMIT 1")
                    rb = cur.fetchone()
                    if rb:
                        bot_buyer_id = int(rb["id"])
                        bot_buyer_name = rb["full_name"]

            if not bot_buyer_id:
                cur.execute("SELECT id, full_name FROM users WHERE is_bot_account = 1 AND role IN ('buyer', 'user') ORDER BY id DESC LIMIT 1")
                rb = cur.fetchone()
                if rb:
                    bot_buyer_id = int(rb["id"])
                    bot_buyer_name = rb["full_name"]

            # 3. Auto-place Cargo-Compliant Order
            if int(cfg.get("auto_place_orders") or 0) == 1 and bot_buyer_id:
                cur.execute("SELECT id, seller_id, name, price, COALESCE(cargo_class, 'standard') as cargo_class FROM products WHERE stock > 0 ORDER BY RANDOM() LIMIT 1")
                prod = cur.fetchone()
                if prod:
                    rec = _evaluate_cart_cargo_and_shippers(cur, [{"product_id": prod["id"], "quantity": 1}])
                    def_opt = rec.get("default_option") or {}
                    ship_fee = float(def_opt.get("fee", 30000))
                    subtotal = float(prod["price"] or 1000000)
                    total = subtotal + ship_fee
                    cur.execute(
                        """INSERT INTO orders (
                            buyer_id, customer_name, phone, shipping_address, payment_method,
                            subtotal_amount, total_amount, transfer_confirmed, status, escrow_status,
                            cargo_class, cargo_rule_mode, shipper_mode, shipper_id, shipper_tier,
                            shipper_name, carrier_name, shipping_fee, is_bot_order, logistics_stage
                        ) VALUES (?, ?, '0912345678', 'TP. Thủ Đức, TP.HCM', 'bank_transfer',
                                  ?, ?, 1, 'confirmed', 'holding', ?, ?, ?, ?, ?, ?, ?, ?, 1, 'ESCROW_LOCKED')""",
                        (
                            bot_buyer_id, bot_buyer_name, subtotal, total,
                            rec["cargo_class"], rec["enforcement_mode"],
                            def_opt.get("shipper_mode", "partner_fleet"),
                            int(def_opt.get("shipper_id") or 0),
                            def_opt.get("tier_code", "T1_STANDARD"),
                            def_opt.get("title", "NX Express"),
                            def_opt.get("title", "NX Express"),
                            ship_fee
                        )
                    )
                    oid = int(cur.lastrowid)
                    cur.execute("UPDATE orders SET tracking_code = ? WHERE id = ?", (f"NVX-BOT-{oid}", oid))
                    cur.execute(
                        """INSERT INTO order_items (order_id, product_id, seller_id, quantity, unit_price, product_name_snapshot)
                           VALUES (?, ?, ?, 1, ?, ?)""",
                        (oid, prod["id"], int(prod["seller_id"] or 1), subtotal, prod["name"])
                    )
                    _log(
                        "order_bot",
                        "PLACE_ORDER",
                        f"Đặt đơn #NVD-{oid} [{prod['name'][:45]}] • Hàng [{rec['cargo_class']}] → Shipper [{def_opt.get('tier_code', 'T1')}] ({int(total):,}₫)."
                    )

            # 4. Auto-bid on Robin Hood Escrow Auction
            if int(cfg.get("auto_auction_bids") or 0) == 1 and bot_buyer_id:
                try:
                    cur.execute("SELECT id, item_name, current_price, bid_step FROM auctions WHERE status = 'active' ORDER BY RANDOM() LIMIT 1")
                    au = cur.fetchone()
                    if au:
                        next_bid = float(au["current_price"] or 1000000) + max(50000.0, float(au["bid_step"] or 100000))
                        cur.execute(
                            "UPDATE auctions SET current_price = ?, highest_bidder_id = ?, highest_bidder_name = ? WHERE id = ?",
                            (next_bid, bot_buyer_id, bot_buyer_name, au["id"])
                        )
                        try:
                            cur.execute(
                                "INSERT INTO auction_bids (auction_id, bidder_id, bidder_name, bid_amount) VALUES (?, ?, ?, ?)",
                                (au["id"], bot_buyer_id, bot_buyer_name, next_bid)
                            )
                        except Exception:
                            pass
                        _log("auction_bot", "ROBIN_HOOD_BID", f"Đặt giá đấu giá #{au['id']} [{au['item_name'][:40]}] lên {int(next_bid):,}₫ → tăng nguồn thu Quỹ Robin Hood.")
                except Exception:
                    pass

            # 5. Auto-social engagement (voucher claim / behavior log)
            if int(cfg.get("auto_social_engagement") or 0) == 1 and bot_buyer_id:
                try:
                    cur.execute("SELECT code FROM vouchers ORDER BY RANDOM() LIMIT 1")
                    vr = cur.fetchone()
                    if vr:
                        cur.execute("INSERT OR IGNORE INTO user_vouchers (user_id, voucher_code) VALUES (?, ?)", (bot_buyer_id, vr["code"]))
                        _log("social_bot", "CLAIM_VOUCHER", f"[{bot_buyer_name}] lưu mã ưu đãi [{vr['code']}] vào Ví cá nhân.")
                except Exception:
                    pass

            cur.execute(
                "UPDATE ecosystem_bot_config SET total_ticks = ?, last_tick_at = ?, updated_at = ? WHERE id = 1",
                (tick_no, now_str, now_str)
            )
            conn.commit()
            return {"ok": True, "tick_no": tick_no, "actor": actor_label, "actions": actions_done, "timestamp": now_str}
        except Exception as ex:
            return {"ok": False, "error": str(ex)}
        finally:
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass
            _BOT_TICK_LOCK.release()

    def _bot_daemon_loop():
        last_run_ts = 0.0
        while True:
            time.sleep(5)
            if globals().get("_V205_REALTIME_ENGINE_ACTIVE"):
                return
            try:
                conn = get_conn()
                cur = conn.cursor()
                cur.execute("SELECT enabled, interval_sec FROM ecosystem_bot_config WHERE id = 1")
                r = cur.fetchone()
                conn.close()
                if r and int(r["enabled"] or 0) == 1:
                    iv = max(15, min(300, int(r["interval_sec"] or 45)))
                    if (time.time() - last_run_ts) >= iv:
                        _run_one_ecosystem_bot_tick("background_daemon")
                        last_run_ts = time.time()
            except Exception:
                pass

    nonlocal_started = globals().get("_BOT_THREAD_STARTED", False)
    if not nonlocal_started:
        globals()["_BOT_THREAD_STARTED"] = True
        t = threading.Thread(target=_bot_daemon_loop, name="NexoraEcosystemBotThread", daemon=True)
        t.start()

    def _build_bot_status_payload(cur):
        cur.execute("SELECT * FROM ecosystem_bot_config WHERE id = 1")
        cfg = dict(cur.fetchone())
        cur.execute("SELECT COUNT(*) as c FROM users WHERE is_bot_account = 1 AND role = 'seller'")
        bot_sellers = int(cur.fetchone()["c"] or 0)
        cur.execute("SELECT COUNT(*) as c FROM users WHERE is_bot_account = 1 AND role IN ('buyer', 'user')")
        bot_buyers = int(cur.fetchone()["c"] or 0)
        cur.execute("SELECT COUNT(*) as c FROM products WHERE is_bot_product = 1")
        bot_products = int(cur.fetchone()["c"] or 0)
        cur.execute("SELECT COUNT(*) as c FROM orders WHERE is_bot_order = 1")
        bot_orders = int(cur.fetchone()["c"] or 0)
        cur.execute("SELECT * FROM ecosystem_bot_logs ORDER BY id DESC LIMIT 30")
        logs = [dict(r) for r in cur.fetchall()]
        return {
            "ok": True,
            "config": {
                "enabled": bool(int(cfg.get("enabled") or 0)),
                "interval_sec": int(cfg.get("interval_sec") or 45),
                "auto_register_seller": bool(int(cfg.get("auto_register_seller") or 0)),
                "auto_register_buyer": bool(int(cfg.get("auto_register_buyer") or 0)),
                "auto_place_orders": bool(int(cfg.get("auto_place_orders") or 0)),
                "auto_auction_bids": bool(int(cfg.get("auto_auction_bids") or 0)),
                "auto_social_engagement": bool(int(cfg.get("auto_social_engagement") or 0)),
                "max_bot_sellers": int(cfg.get("max_bot_sellers") or 8),
                "max_bot_buyers": int(cfg.get("max_bot_buyers") or 15),
                "total_ticks": int(cfg.get("total_ticks") or 0),
                "last_tick_at": cfg.get("last_tick_at") or "",
                "updated_by": cfg.get("updated_by") or "admin",
            },
            "stats": {
                "bot_sellers": bot_sellers,
                "bot_buyers": bot_buyers,
                "bot_products": bot_products,
                "bot_orders": bot_orders,
                "log_count": len(logs),
            },
            "logs": logs
        }

    @app.route("/api/admin-dispute/ecosystem-bot/status", methods=["GET"])
    def v195_admin_ecosystem_bot_status():
        conn = get_conn()
        ensure_v195_schema(conn)
        cur = conn.cursor()
        u = _resolve_auth_user(cur)
        if not u:
            conn.close()
            return jsonify({"ok": False, "require_login": True, "error": "Cần đăng nhập Admin!"}), 401
        if not _is_admin(u):
            conn.close()
            return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Hệ sinh thái Bot tự vận hành chỉ dành cho Admin!"}), 403
        payload = _build_bot_status_payload(cur)
        conn.close()
        return jsonify(payload), 200

    @app.route("/api/admin-dispute/ecosystem-bot/config", methods=["POST"])
    def v195_admin_ecosystem_bot_config():
        conn = get_conn()
        ensure_v195_schema(conn)
        cur = conn.cursor()
        u = _resolve_auth_user(cur)
        if not u:
            conn.close()
            return jsonify({"ok": False, "require_login": True, "error": "Cần đăng nhập Admin!"}), 401
        if not _is_admin(u):
            conn.close()
            return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Admin mới được Bật/Tắt Hệ sinh thái Bot!"}), 403

        data = request.get_json(silent=True) or {}
        cur.execute("SELECT * FROM ecosystem_bot_config WHERE id = 1")
        curr = dict(cur.fetchone())

        enabled = 1 if data.get("enabled", bool(curr["enabled"])) else 0
        interval_sec = max(15, min(300, int(data.get("interval_sec", curr["interval_sec"]))))
        auto_seller = 1 if data.get("auto_register_seller", bool(curr["auto_register_seller"])) else 0
        auto_buyer = 1 if data.get("auto_register_buyer", bool(curr["auto_register_buyer"])) else 0
        auto_orders = 1 if data.get("auto_place_orders", bool(curr["auto_place_orders"])) else 0
        auto_bids = 1 if data.get("auto_auction_bids", bool(curr["auto_auction_bids"])) else 0
        auto_social = 1 if data.get("auto_social_engagement", bool(curr["auto_social_engagement"])) else 0
        max_s = max(1, min(50, int(data.get("max_bot_sellers", curr["max_bot_sellers"]))))
        max_b = max(1, min(100, int(data.get("max_bot_buyers", curr["max_bot_buyers"]))))
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cur.execute(
            """UPDATE ecosystem_bot_config
               SET enabled = ?, interval_sec = ?, auto_register_seller = ?, auto_register_buyer = ?,
                   auto_place_orders = ?, auto_auction_bids = ?, auto_social_engagement = ?,
                   max_bot_sellers = ?, max_bot_buyers = ?, updated_by = ?, updated_at = ?
               WHERE id = 1""",
            (enabled, interval_sec, auto_seller, auto_buyer, auto_orders, auto_bids, auto_social, max_s, max_b, u.get("username") or "admin", now_str)
        )
        cur.execute(
            "INSERT INTO ecosystem_bot_logs (tick_no, bot_type, action, detail, created_at) VALUES (?, 'admin_ctl', 'CONFIG_UPDATE', ?, ?)",
            (int(curr.get("total_ticks") or 0), f"Admin [{u.get('username')}] đã {'BẬT' if enabled else 'TẮT'} Hệ sinh thái Bot (chu kỳ {interval_sec}s).", now_str)
        )
        conn.commit()
        payload = _build_bot_status_payload(cur)
        conn.close()
        payload["message"] = f"🤖 Đã {'KÍCH HOẠT' if enabled else 'TẠM DỪNG'} Hệ Sinh Thái Bot Tự Vận Hành (Chu kỳ {interval_sec}s)!"
        return jsonify(payload), 200

    @app.route("/api/admin-dispute/ecosystem-bot/run-tick", methods=["POST"])
    def v195_admin_ecosystem_bot_run_tick():
        conn = get_conn()
        ensure_v195_schema(conn)
        cur = conn.cursor()
        u = _resolve_auth_user(cur)
        if not u:
            conn.close()
            return jsonify({"ok": False, "require_login": True, "error": "Cần đăng nhập Admin!"}), 401
        if not _is_admin(u):
            conn.close()
            return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Admin mới được chạy chu kỳ Bot!"}), 403
        conn.close()

        tick_res = _run_one_ecosystem_bot_tick(f"admin:{u.get('username')}")
        c2 = get_conn()
        payload = _build_bot_status_payload(c2.cursor())
        c2.close()
        payload["tick_result"] = tick_res
        payload["message"] = (
            f"⚡ Đã chạy xong Chu kỳ Bot #{tick_res.get('tick_no')} — thực thi {len(tick_res.get('actions') or [])} nghiệp vụ thực tế vào SQLite!"
            if tick_res.get("ok") else (tick_res.get("error") or tick_res.get("message") or "Không thể chạy chu kỳ Bot")
        )
        return jsonify(payload), 200

    @app.route("/api/admin-dispute/ecosystem-bot/purge", methods=["POST"])
    def v195_admin_ecosystem_bot_purge():
        conn = get_conn()
        ensure_v195_schema(conn)
        cur = conn.cursor()
        u = _resolve_auth_user(cur)
        if not u:
            conn.close()
            return jsonify({"ok": False, "require_login": True, "error": "Cần đăng nhập Admin!"}), 401
        if not _is_admin(u):
            conn.close()
            return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Admin mới được dọn dữ liệu Bot!"}), 403

        cur.execute("SELECT id FROM users WHERE is_bot_account = 1")
        bot_uids = [int(r["id"]) for r in cur.fetchall()]

        cur.execute("SELECT id FROM orders WHERE is_bot_order = 1")
        bot_oids = [int(r["id"]) for r in cur.fetchall()]

        if bot_oids:
            ph_o = ",".join("?" for _ in bot_oids)
            cur.execute(f"DELETE FROM order_items WHERE order_id IN ({ph_o})", tuple(bot_oids))
            cur.execute(f"DELETE FROM orders WHERE id IN ({ph_o})", tuple(bot_oids))

        cur.execute("DELETE FROM products WHERE is_bot_product = 1")
        if bot_uids:
            ph_u = ",".join("?" for _ in bot_uids)
            try:
                cur.execute(f"DELETE FROM user_vouchers WHERE user_id IN ({ph_u})", tuple(bot_uids))
            except Exception:
                pass
            try:
                cur.execute(f"DELETE FROM auction_bids WHERE bidder_id IN ({ph_u})", tuple(bot_uids))
            except Exception:
                pass
            cur.execute(f"DELETE FROM users WHERE id IN ({ph_u}) AND is_bot_account = 1", tuple(bot_uids))

        cur.execute("DELETE FROM ecosystem_bot_logs")
        cur.execute("UPDATE ecosystem_bot_config SET enabled = 0, total_ticks = 0, last_tick_at = '' WHERE id = 1")
        conn.commit()
        payload = _build_bot_status_payload(cur)
        conn.close()
        payload["purged"] = {"bot_users": len(bot_uids), "bot_orders": len(bot_oids)}
        payload["message"] = f"🧹 Đã dọn sạch {len(bot_uids)} tài khoản Bot & {len(bot_oids)} đơn hàng Bot (bảo toàn 100% dữ liệu người thật)!"
        return jsonify(payload), 200

    # -----------------------------------------------------------------------
    # E. RBAC HARDENING FOR SELLER & ARBITRATION ENDPOINTS + PRODUCT CARGO META
    # -----------------------------------------------------------------------
    def _wrap_seller_products():
        ep = "seller_service.handle_seller_products"
        orig = app.view_functions.get(ep)
        if not orig or getattr(orig, "_v195_wrapped", False):
            return

        @wraps(orig)
        def wrapped(*args, **kwargs):
            conn = get_conn()
            ensure_v195_schema(conn)
            cur = conn.cursor()
            u = _resolve_auth_user(cur)
            if request.method == "POST":
                if not u:
                    conn.close()
                    return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập Kênh Người Bán để đăng sản phẩm!"}), 401
                if not _is_seller_or_admin(u):
                    conn.close()
                    return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Người Bán hoặc Admin mới được phép đăng bán sản phẩm!"}), 403
            elif request.method == "GET":
                # Prevent non-admin from abusing ?role=admin
                if str(request.args.get("role") or "").lower() == "admin" and not _is_admin(u):
                    conn.close()
                    return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Không có quyền xem toàn bộ sản phẩm cấp Admin!"}), 403
            conn.close()

            resp = orig(*args, **kwargs)
            if request.method == "POST":
                try:
                    data = request.get_json(silent=True) or {}
                    resp_obj = resp[0] if isinstance(resp, tuple) else resp
                    j = resp_obj.get_json(silent=True) or {}
                    pid = j.get("product_id")
                    if pid:
                        cc = str(data.get("cargo_class") or "").strip()
                        if cc not in CARGO_CLASSES:
                            cc, inf_w, inf_i = _infer_cargo_class_for_product(data.get("name"), data.get("category"), float(data.get("price") or 0))
                        else:
                            inf_w = float(data.get("weight_kg") or (55.0 if cc == "oversized_heavy" else 2.5))
                            inf_i = int(data.get("requires_installation") or (1 if cc == "oversized_heavy" else 0))
                        w_kg = float(data.get("weight_kg") or inf_w)
                        req_i = int(data.get("requires_installation") if data.get("requires_installation") is not None else inf_i)
                        c2 = get_conn()
                        c2.execute(
                            "UPDATE products SET cargo_class = ?, weight_kg = ?, requires_installation = ? WHERE id = ?",
                            (cc, w_kg, req_i, int(pid))
                        )
                        c2.commit()
                        c2.close()
                except Exception:
                    pass
            return resp

        wrapped._v195_wrapped = True
        app.view_functions[ep] = wrapped

    def _wrap_seller_single_product():
        ep = "seller_service.handle_single_product"
        orig = app.view_functions.get(ep)
        if not orig or getattr(orig, "_v195_wrapped", False):
            return

        @wraps(orig)
        def wrapped(product_id, *args, **kwargs):
            conn = get_conn()
            ensure_v195_schema(conn)
            cur = conn.cursor()
            u = _resolve_auth_user(cur)
            if not u:
                conn.close()
                return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập để sửa/xóa sản phẩm!"}), 401
            if not _is_seller_or_admin(u):
                conn.close()
                return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Người Bán hoặc Admin mới được sửa/xóa sản phẩm!"}), 403
            if not _is_admin(u):
                cur.execute("SELECT seller_id FROM products WHERE id = ?", (int(product_id),))
                pr = cur.fetchone()
                if pr and int(pr["seller_id"] or 0) != int(u["id"]):
                    conn.close()
                    return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Không được phép sửa/xóa sản phẩm của Gian hàng khác!"}), 403
            conn.close()

            resp = orig(product_id, *args, **kwargs)
            if request.method == "PUT":
                try:
                    data = request.get_json(silent=True) or {}
                    if "cargo_class" in data or "weight_kg" in data or "requires_installation" in data:
                        c2 = get_conn()
                        cc = str(data.get("cargo_class") or "standard").strip()
                        if cc not in CARGO_CLASSES:
                            cc = "standard"
                        w_kg = float(data.get("weight_kg") or 1.5)
                        req_i = 1 if data.get("requires_installation") else 0
                        c2.execute(
                            "UPDATE products SET cargo_class = ?, weight_kg = ?, requires_installation = ? WHERE id = ?",
                            (cc, w_kg, req_i, int(product_id))
                        )
                        c2.commit()
                        c2.close()
                except Exception:
                    pass
            return resp

        wrapped._v195_wrapped = True
        app.view_functions[ep] = wrapped

    def _wrap_seller_orders_rbac():
        for ep in ("seller_service.get_seller_orders", "seller_service.save_order_packaging_proof", "seller_service.update_seller_order_status"):
            orig = app.view_functions.get(ep)
            if not orig or getattr(orig, "_v195_wrapped", False):
                continue

            @wraps(orig)
            def make_wrapper(fn=orig, ep_name=ep):
                def wrapped(*args, **kwargs):
                    conn = get_conn()
                    cur = conn.cursor()
                    u = _resolve_auth_user(cur)
                    conn.close()
                    if not u:
                        return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập Kênh Người Bán!"}), 401
                    if not _is_seller_or_admin(u):
                        return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Người Bán hoặc Admin mới được truy cập điều phối đơn hàng Shop!"}), 403
                    if ep_name == "seller_service.get_seller_orders" and str(request.args.get("role") or "").lower() == "admin" and not _is_admin(u):
                        return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Không được giả mạo role=admin khi đọc đơn hàng!"}), 403
                    return fn(*args, **kwargs)
                wrapped._v195_wrapped = True
                return wrapped

            app.view_functions[ep] = make_wrapper()

    def _wrap_admin_only_dispute_verdicts():
        for ep, fn in list(app.view_functions.items()):
            if not ep.startswith("admin_dispute."):
                continue
            if any(k in ep for k in ("resolve", "decide", "verdict")) and not getattr(fn, "_v195_wrapped", False):
                def _make_adm(orig_fn=fn):
                    @wraps(orig_fn)
                    def wrapped(*args, **kwargs):
                        conn = get_conn()
                        cur = conn.cursor()
                        u = _resolve_auth_user(cur)
                        conn.close()
                        if not u:
                            return jsonify({"ok": False, "require_login": True, "error": "Cần đăng nhập Admin để ra phán quyết Trọng tài!"}), 401
                        if not _is_admin(u):
                            return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Thẩm Phán Admin mới có quyền ra phán quyết giải ngân/hoàn tiền Escrow!"}), 403
                        return orig_fn(*args, **kwargs)
                    wrapped._v195_wrapped = True
                    return wrapped
                app.view_functions[ep] = _make_adm()

    _wrap_seller_products()
    _wrap_seller_single_product()
    _wrap_seller_orders_rbac()
    _wrap_admin_only_dispute_verdicts()
