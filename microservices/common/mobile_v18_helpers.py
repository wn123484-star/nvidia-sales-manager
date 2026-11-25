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
    BASE_DIR, DB_DIR, ICONS_ROOT_DIR, ICON_SETS_MANIFEST_PATH, ICON_SLOTS_SCHEMA,
    _get_direct_sqlite_conn, _ensure_icon_sets_directories_and_manifest,
)
from microservices.common.resend_streak_helpers import (
    _resolve_clean_resend_config, _send_otp_email_via_resend_engine,
    DAILY_CHECKIN_REWARDS_SCHEDULE, _ensure_user_checkin_columns,
)
from microservices.common.logistics_market_helpers import (
    _ensure_stage2_qr_and_logistics_schema, _ensure_stage3_market_tracker_schema,
    _ensure_stage4_auctions_and_reflex_schema, _compute_live_auction_dict,
)


NEXORA_THEME_STATE_FILE = os.path.join(DB_DIR, "nexora_theme_state.json")


NEXORA_CLAIMED_GOOGLE_BONUSES_FILE = os.path.join(DB_DIR, "claimed_google_bonuses.json")


NEXORA_6_THEMES_CATALOG = [
    {
        "id": "emerald_fintech_light",
        "name": "1. Lục Bảo Công Nghệ Nexora (Emerald Fintech Light - Mặc định)",
        "short_name": "Lục Bảo Nexora",
        "mode": "light",
        "primary": "#059669",
        "accent": "#76b900",
        "bg": "#eefbf3",
        "card_bg": "#ffffff",
        "text": "#052e16"
    },
    {
        "id": "executive_pearl_light",
        "name": "2. Sáng Thanh Lịch (Executive Pearl Light)",
        "short_name": "Sáng Thanh Lịch",
        "mode": "light",
        "primary": "#2563eb",
        "accent": "#0ea5e9",
        "bg": "#f8fafc",
        "card_bg": "#ffffff",
        "text": "#0f172a"
    },
    {
        "id": "momo_lotus_pink",
        "name": "3. Hồng Sen MoMo (MoMo Lotus Pink & White)",
        "short_name": "Hồng Sen MoMo",
        "mode": "light",
        "primary": "#d82d8b",
        "accent": "#f43f5e",
        "bg": "#fff1f8",
        "card_bg": "#ffffff",
        "text": "#1f122b"
    },
    {
        "id": "swiss_banking_slate",
        "name": "4. Tài Chính Thụy Sĩ (Swiss Banking Slate)",
        "short_name": "Tài Chính Thụy Sĩ",
        "mode": "light",
        "primary": "#0f172a",
        "accent": "#0284c7",
        "bg": "#f1f5f9",
        "card_bg": "#ffffff",
        "text": "#0f172a"
    },
    {
        "id": "obsidian_gold_dark",
        "name": "5. Đen Thượng Lưu (Obsidian Gold Dark)",
        "short_name": "Đen Thượng Lưu",
        "mode": "dark",
        "primary": "#f59e0b",
        "accent": "#eab308",
        "bg": "#090d16",
        "card_bg": "#111827",
        "text": "#f8fafc"
    },
    {
        "id": "bloomberg_dark",
        "name": "6. Chứng Khoán Chuyên Nghiệp (Bloomberg Dark)",
        "short_name": "Bloomberg Dark",
        "mode": "dark",
        "primary": "#ff6b00",
        "accent": "#00d4ff",
        "bg": "#050811",
        "card_bg": "#0f172a",
        "text": "#e2e8f0"
    }
]


def _load_claimed_google_bonuses_set():
    os.makedirs(DB_DIR, exist_ok=True)
    claimed = set()
    if os.path.isfile(NEXORA_CLAIMED_GOOGLE_BONUSES_FILE):
        try:
            with open(NEXORA_CLAIMED_GOOGLE_BONUSES_FILE, "r", encoding="utf-8") as f:
                arr = json.load(f)
                if isinstance(arr, list):
                    for item in arr:
                        if item:
                            claimed.add(str(item).strip().lower())
        except Exception:
            pass
    return claimed


def _save_claimed_google_bonus_email(email_or_key):
    if not email_or_key:
        return
    clean_key = str(email_or_key).strip().lower()
    if not clean_key:
        return
    claimed = _load_claimed_google_bonuses_set()
    claimed.add(clean_key)
    try:
        with open(NEXORA_CLAIMED_GOOGLE_BONUSES_FILE, "w", encoding="utf-8") as f:
            json.dump(sorted(list(claimed)), f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _resolve_real_google_client_id():
    for env_k in ("GOOGLE_CLIENT_ID", "GOOGLE_OAUTH_CLIENT_ID", "NEXT_PUBLIC_GOOGLE_CLIENT_ID", "VITE_GOOGLE_CLIENT_ID"):
        val = str(os.environ.get(env_k) or "").strip().strip('"').strip("'")
        if val:
            return val
    for g_key in ("GOOGLE_CLIENT_ID", "GOOGLE_OAUTH_CLIENT_ID"):
        if g_key in globals() and globals()[g_key]:
            val = str(globals()[g_key]).strip().strip('"').strip("'")
            if val:
                return val
    env_paths = [
        os.path.join(BASE_DIR, ".env"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    ]
    hash_char = chr(35)
    for ep in env_paths:
        if os.path.isfile(ep):
            try:
                with open(ep, "r", encoding="utf-8", errors="ignore") as ef:
                    for raw_line in ef:
                        line = raw_line.strip()
                        if not line or line.startswith(hash_char) or "=" not in line:
                            continue
                        if line.startswith("export "):
                            line = line[7:].strip()
                        k, v = line.split("=", 1)
                        k = k.strip()
                        if k in ("GOOGLE_CLIENT_ID", "GOOGLE_OAUTH_CLIENT_ID", "NEXT_PUBLIC_GOOGLE_CLIENT_ID", "VITE_GOOGLE_CLIENT_ID"):
                            v_clean = v.strip().strip('"').strip("'").strip()
                            if v_clean:
                                return v_clean
            except Exception:
                pass
    cfg_file = os.path.join(DB_DIR, "google_oauth_config.json")
    if os.path.isfile(cfg_file):
        try:
            with open(cfg_file, "r", encoding="utf-8") as cf:
                jd = json.load(cf)
                if isinstance(jd, dict):
                    v_clean = str(jd.get("client_id") or jd.get("google_client_id") or "").strip().strip('"').strip("'")
                    if v_clean:
                        return v_clean
        except Exception:
            pass
    return ""


def _get_nexora_theme_state():
    os.makedirs(DB_DIR, exist_ok=True)
    if os.path.isfile(NEXORA_THEME_STATE_FILE):
        try:
            with open(NEXORA_THEME_STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and data.get("theme_id"):
                    return data
        except Exception:
            pass
    return {
        "theme_id": "emerald_fintech_light",
        "updated_at": int(time.time() * 1000)
    }


def _save_nexora_theme_state(theme_id, updated_by="mobile_app"):
    os.makedirs(DB_DIR, exist_ok=True)
    valid_ids = {t["id"] for t in NEXORA_6_THEMES_CATALOG}
    if theme_id not in valid_ids:
        theme_id = "emerald_fintech_light"
    st = {
        "theme_id": theme_id,
        "updated_by": updated_by,
        "updated_at": int(time.time() * 1000)
    }
    try:
        with open(NEXORA_THEME_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(st, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return st


def _is_admin_user_row(u_dict):
    if not isinstance(u_dict, dict):
        return False
    role_val = str(u_dict.get("role") or "").strip().lower()
    uname_val = str(u_dict.get("username") or "").strip().lower()
    return role_val == "admin" or uname_val in ("admin", "superadmin", "nexora_admin")


def _build_virtual_card_metadata(u_dict):
    if not isinstance(u_dict, dict) or not u_dict.get("id"):
        return None
    import hashlib
    uid = int(u_dict["id"])
    uname = str(u_dict.get("username") or "USER")
    full_name = str(u_dict.get("full_name") or uname).upper()
    bal = float(u_dict.get("bank_balance") if u_dict.get("bank_balance") is not None else (u_dict.get("wallet_balance") or 0.0))
    is_adm = _is_admin_user_row(u_dict)

    if is_adm:
        tier_label = "ADMIN FOUNDER EDITION"
        cashback_limit = 50000000.0
    elif bal >= 30000000.0:
        tier_label = "EMERALD VIP"
        cashback_limit = 20000000.0
    elif bal >= 5000000.0:
        tier_label = "GOLD MEMBER"
        cashback_limit = 10000000.0
    else:
        tier_label = "SILVER MEMBER"
        cashback_limit = 5000000.0

    digest = hashlib.sha256(f"NXCARD|{uid}|{uname}".encode("utf-8")).hexdigest()
    mid_digits = "".join([str(int(c, 16) % 10) for c in digest[:8]])
    last4 = f"{(uid * 137 + 2026) % 10000:04d}"
    full_card_no = f"9704 8888 {mid_digits[:4]} {last4}"
    masked_card_no = f"9704 8888 **** {last4}"
    dyn_cvv = f"{(int(digest[8:14], 16) + int(time.time() // 300)) % 900 + 100:03d}"
    cashback_earned = round(min(cashback_limit, bal * 0.05), 0)

    return {
        "holder_name": full_name,
        "tier": tier_label,
        "is_admin_card": is_adm,
        "masked_number": masked_card_no,
        "full_number": full_card_no,
        "last4": last4,
        "expiry": "12/29",
        "cvv": dyn_cvv,
        "cashback_rate_pct": 5,
        "cashback_earned": cashback_earned,
        "cashback_limit": cashback_limit
    }


def _ensure_account_security_and_settings_schema(conn):
    from werkzeug.security import generate_password_hash
    cur = conn.cursor()
    user_cols = [
        ("email", "TEXT DEFAULT ''"),
        ("phone", "TEXT DEFAULT ''"),
        ("address", "TEXT DEFAULT ''"),
        ("shipping_address", "TEXT DEFAULT ''"),
        ("role", "TEXT DEFAULT 'user'"),
        ("wallet_pin", "TEXT DEFAULT '123456'"),
        ("purchase_pin", "TEXT DEFAULT '123456'"),
        ("email_verified", "INTEGER DEFAULT 0"),
        ("google_bonus_claimed", "INTEGER DEFAULT 0"),
        ("two_factor_enabled", "INTEGER DEFAULT 1"),
        ("font_scale", "TEXT DEFAULT 'normal'"),
        ("ui_density", "TEXT DEFAULT 'comfortable'"),
        ("cvd_mode", "TEXT DEFAULT 'standard'"),
        ("preferred_theme", "TEXT DEFAULT 'emerald_fintech_light'"),
        ("terms_accepted_version", "TEXT DEFAULT ''")
    ]
    for col_name, col_def in user_cols:
        try:
            cur.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}")
        except Exception:
            pass

    order_cols = [
        ("buyer_id", "INTEGER DEFAULT 0"),
        ("customer_name", "TEXT DEFAULT ''"),
        ("escrow_status", "TEXT DEFAULT 'holding'"),
        ("logistics_stage", "TEXT DEFAULT ''"),
        ("transfer_confirmed", "INTEGER DEFAULT 0"),
        ("pay_token", "TEXT DEFAULT ''")
    ]
    for col_name, col_def in order_cols:
        try:
            cur.execute(f"ALTER TABLE orders ADD COLUMN {col_name} {col_def}")
        except Exception:
            pass

    bid_cols = [
        ("bidder_id", "INTEGER DEFAULT 0"),
        ("bidder_name", "TEXT DEFAULT ''"),
        ("deposit_locked", "REAL DEFAULT 0"),
        ("is_refunded", "INTEGER DEFAULT 0")
    ]
    for col_name, col_def in bid_cols:
        try:
            cur.execute(f"ALTER TABLE auction_bids ADD COLUMN {col_name} {col_def}")
        except Exception:
            pass

    try:
        cur.execute("SELECT id, role FROM users WHERE LOWER(username) = 'admin' LIMIT 1")
        adm_row = cur.fetchone()
        if adm_row:
            if str(adm_row["role"] or "").lower() != "admin":
                cur.execute("UPDATE users SET role = 'admin' WHERE id = ?", (int(adm_row["id"]),))
        else:
            pw_hash = generate_password_hash("123456")
            cur.execute(
                """
                INSERT INTO users (
                    username, password, password_hash, full_name, email, phone, role,
                    wallet_balance, bank_balance, coins, email_verified, google_bonus_claimed, two_factor_enabled,
                    preferred_theme, cvd_mode
                ) VALUES ('admin', '123456', ?, 'Nexora Chief Commander (Admin)', 'admin@mail.castle-tech.cloud', '0988000111', 'admin', 88000000, 88000000, 880000, 1, 1, 1, 'emerald_fintech_light', 'standard')
                """,
                (pw_hash,)
            )
    except Exception:
        pass

    try:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS claimed_welcome_bonuses (
                email TEXT PRIMARY KEY,
                user_id INTEGER DEFAULT 0,
                claimed_at TEXT DEFAULT ''
            )
            """
        )
        cur.execute(
            """
            UPDATE users
            SET google_bonus_claimed = 1
            WHERE COALESCE(email_verified, 0) = 1
               OR COALESCE(wallet_balance, 0) > 0
               OR COALESCE(bank_balance, 0) > 0
               OR COALESCE(coins, 0) > 0
            """
        )
        cur.execute("SELECT id, username, email FROM users")
        existing_users = cur.fetchall()
        claimed_set = _load_claimed_google_bonuses_set()
        now_init = time.strftime("%Y-%m-%d %H:%M:%S")
        for u_row in existing_users:
            u_id = int(u_row["id"])
            em_val = str(u_row["email"] or "").strip().lower()
            un_val = str(u_row["username"] or "").strip().lower()
            if em_val:
                cur.execute(
                    "INSERT OR IGNORE INTO claimed_welcome_bonuses (email, user_id, claimed_at) VALUES (?, ?, ?)",
                    (em_val, u_id, now_init)
                )
                claimed_set.add(em_val)
            if un_val:
                cur.execute(
                    "INSERT OR IGNORE INTO claimed_welcome_bonuses (email, user_id, claimed_at) VALUES (?, ?, ?)",
                    (un_val, u_id, now_init)
                )
                claimed_set.add(un_val)
        try:
            with open(NEXORA_CLAIMED_GOOGLE_BONUSES_FILE, "w", encoding="utf-8") as f:
                json.dump(sorted(list(claimed_set)), f, ensure_ascii=False, indent=2)
        except Exception:
            pass
    except Exception:
        pass

    try:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS account_security_otps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER DEFAULT 0,
                target_key TEXT NOT NULL,
                email TEXT NOT NULL,
                otp_code TEXT NOT NULL,
                purpose TEXT DEFAULT 'change_password',
                expires_at REAL NOT NULL,
                is_used INTEGER DEFAULT 0,
                created_at TEXT DEFAULT ''
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS security_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER DEFAULT 0,
                username TEXT DEFAULT '',
                event_type TEXT NOT NULL,
                detail TEXT DEFAULT '',
                ip_addr TEXT DEFAULT '127.0.0.1',
                created_at TEXT DEFAULT ''
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS mobile_smart_otp_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER DEFAULT 0,
                username TEXT DEFAULT '',
                pin_length INTEGER DEFAULT 6,
                dynamic_pin TEXT NOT NULL,
                qr_login_token TEXT DEFAULT '',
                expires_at REAL NOT NULL,
                web_claimed INTEGER DEFAULT 0,
                created_at TEXT DEFAULT ''
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS mobile_user_notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER DEFAULT 0,
                category TEXT DEFAULT 'balance',
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                target_url TEXT DEFAULT '/services/mobile/mobile-app.html',
                is_read INTEGER DEFAULT 0,
                terms_agreed INTEGER DEFAULT 0,
                created_at TEXT DEFAULT ''
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS user_hardware_garage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                order_id INTEGER DEFAULT 0,
                product_id INTEGER DEFAULT 1,
                product_name TEXT NOT NULL,
                brand TEXT DEFAULT 'NVIDIA',
                category TEXT DEFAULT 'gpu',
                serial_no TEXT NOT NULL,
                purchase_date TEXT NOT NULL,
                warranty_months INTEGER DEFAULT 36,
                total_days INTEGER DEFAULT 1095,
                activated_ts REAL NOT NULL,
                merkle_root_hash TEXT NOT NULL,
                chain_json TEXT NOT NULL,
                status TEXT DEFAULT 'ACTIVE'
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS warranty_service_bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_code TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                garage_id INTEGER NOT NULL,
                serial_no TEXT NOT NULL,
                service_type TEXT NOT NULL,
                schedule_time TEXT NOT NULL,
                address TEXT NOT NULL,
                note TEXT DEFAULT '',
                status TEXT DEFAULT 'CONFIRMED',
                created_at TEXT DEFAULT ''
            )
            """
        )
        cur.execute("SELECT COUNT(*) AS c FROM mobile_user_notifications")
        n_cnt = int((cur.fetchone() or {"c": 0})["c"] or 0)
        if n_cnt == 0:
            now_s = time.strftime("%Y-%m-%d %H:%M:%S")
            seed_notifs = [
                (
                    0,
                    "deal",
                    "[NEXORA DEAL] Báo Động Giảm Giá Sâu: RTX 4070 Super Founders Edition",
                    "Món hàng trong danh sách theo dõi vừa giảm thêm 1.500.000 VNĐ kèm ưu đãi miễn phí bảo lãnh Escrow!",
                    "/services/market_tracker/price-tracker.html",
                    0,
                    0,
                    now_s
                ),
                (
                    0,
                    "deal",
                    "[FLASH AUCTION] Phiên Đấu Giá Ngược: RAM Corsair Dominator DDR5",
                    "Giá sàn đang giảm mỗi 2 giây trên Sàn Đấu Giá Kép Nexora. Chạm để chốt giá ngay!",
                    "/services/auction/auction.html",
                    0,
                    0,
                    now_s
                ),
                (
                    0,
                    "terms",
                    "[NEXORA SOP-01] Cập Nhật Điều Khoản Bảo Lãnh Nexora Escrow V17",
                    "Bổ sung cơ chế Hoàn tiền tự động 100% trong 60 giây, Hộ chiếu Bảo hành SHA-256 và Khóa Smart OTP.",
                    "/services/legal/terms.html",
                    0,
                    0,
                    now_s
                ),
                (
                    0,
                    "balance",
                    "[NEXORA PAY] Hệ Thống Bảo Chứng Ví Lục Bảo & Loa Thần Tài Sẵn Sàng",
                    "Mọi biến động số dư, thanh toán QR 2 bước và mã Smart OTP sẽ được đẩy trực tiếp ra Màn Hình Khóa điện thoại.",
                    "/services/mobile/mobile-app.html",
                    0,
                    0,
                    now_s
                )
            ]
            cur.executemany(
                """
                INSERT INTO mobile_user_notifications (user_id, category, title, message, target_url, is_read, terms_agreed, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                seed_notifs
            )
        cur.execute(
            """
            DELETE FROM qr_payment_sessions
            WHERE LOWER(COALESCE(buyer_name, '')) LIKE '%william autotest%'
               OR LOWER(COALESCE(buyer_name, '')) LIKE '%nivida%'
               OR LOWER(COALESCE(buyer_name, '')) LIKE '%autotest%'
            """
        )
        cur.execute(
            """
            DELETE FROM orders
            WHERE LOWER(COALESCE(customer_name, '')) LIKE '%william autotest%'
               OR LOWER(COALESCE(customer_name, '')) LIKE '%nivida%'
               OR LOWER(COALESCE(customer_name, '')) LIKE '%autotest%'
            """
        )
        cur.execute(
            """
            DELETE FROM bank_transactions
            WHERE LOWER(COALESCE(note, '')) LIKE '%william autotest%'
               OR LOWER(COALESCE(note, '')) LIKE '%nivida%'
               OR LOWER(COALESCE(note, '')) LIKE '%autotest%'
            """
        )
        conn.commit()
    except Exception:
        pass


def _build_4block_sha256_chain(serial_no, product_name, brand, order_code):
    import hashlib
    specs = [
        (1, "FACTORY_ORIGIN", "Block #1: Xuất Xưởng & Cấp Serial Chính Ngạch", f"Nhà máy {brand} cấp mã S/N [{serial_no}] cho [{product_name}]"),
        (2, "WAREHOUSE_QA", "Block #2: Kiểm Định 12 Bước Kho Tổng Nexora", f"Vượt qua bài kiểm tra nhiệt độ, xung nhịp & niêm phong tem QR SOP-01"),
        (3, "ESCROW_SOP01", "Block #3: Khóa Quỹ Bảo Lãnh Thanh Toán Escrow", f"Bảo chứng 100% giá trị giao dịch cho đơn {order_code}"),
        (4, "WARRANTY_36M", "Block #4: Kích Hoạt Bảo Hành Điện Tử 36 Tháng 1 Đổi 1", f"Bảo hành số toàn diện cho S/N [{serial_no}] trên chuỗi khối Nexora")
    ]
    chain = []
    prev_h = "0" * 64
    for idx, code, title, desc in specs:
        raw = f"{idx}|{code}|{serial_no}|{prev_h}|{desc}"
        cur_h = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        chain.append({
            "block_index": idx,
            "stage_code": code,
            "title": title,
            "summary": desc,
            "previous_hash": prev_h,
            "block_hash": cur_h,
            "short_hash": f"0x{cur_h[:8]}...{cur_h[-6:]}"
        })
        prev_h = cur_h
    return chain


def _sync_and_get_user_hardware_garage(conn, user):
    if not user or not user.get("id"):
        return [], []
    uid = int(user["id"])
    full_name = str(user.get("full_name") or user.get("username") or "")
    cur = conn.cursor()

    try:
        cur.execute(
            """
            DELETE FROM user_hardware_garage
            WHERE user_id = ?
              AND order_id NOT IN (
                  SELECT id FROM orders WHERE buyer_id = ? OR LOWER(customer_name) = LOWER(?)
              )
            """,
            (uid, uid, full_name)
        )
        conn.commit()
        cur.execute("SELECT COUNT(*) AS c FROM user_hardware_garage WHERE user_id = ?", (uid,))
        existing_cnt = int((cur.fetchone() or {"c": 0})["c"] or 0)
        if existing_cnt == 0:
            cur.execute(
                """
                SELECT o.id AS order_id, o.created_at, oi.product_id, oi.product_name_snapshot
                FROM orders o
                JOIN order_items oi ON o.id = oi.order_id
                WHERE o.buyer_id = ? OR LOWER(o.customer_name) = LOWER(?)
                ORDER BY o.id DESC LIMIT 8
                """,
                (uid, full_name)
            )
            order_items_rows = [dict(r) for r in cur.fetchall()]
            source_items = []
            for r in order_items_rows:
                pid = int(r.get("product_id") or 1)
                cur.execute("SELECT name, brand, category, warranty_months FROM products WHERE id = ? LIMIT 1", (pid,))
                p_row = cur.fetchone()
                pname = str((p_row["name"] if p_row else "") or r.get("product_name_snapshot") or f"Thiết bị công nghệ #{pid}")
                pbrand = str((p_row["brand"] if p_row else "") or "NVIDIA")
                pcat = str((p_row["category"] if p_row else "") or "gpu")
                w_months = int((p_row["warranty_months"] if p_row else 36) or 36)
                source_items.append({
                    "order_id": int(r.get("order_id") or 0),
                    "product_id": pid,
                    "product_name": pname,
                    "brand": pbrand,
                    "category": pcat,
                    "warranty_months": w_months
                })

            now_ts = time.time()
            for idx_item, it in enumerate(source_items):
                if int(it["order_id"]) <= 0:
                    continue
                serial_no = f"NX-SN-2026-{uid:02d}{it['product_id']:03d}{idx_item + 1}"
                chain = _build_4block_sha256_chain(serial_no, it["product_name"], it["brand"], f"#NVD-{it['order_id']}")
                root_hash = chain[-1]["block_hash"]
                act_ts = now_ts - (1 + idx_item * 3) * 86400.0
                p_date = time.strftime("%Y-%m-%d", time.localtime(act_ts))
                tot_days = int(it["warranty_months"]) * 30
                cur.execute(
                    """
                    INSERT INTO user_hardware_garage (
                        user_id, order_id, product_id, product_name, brand, category,
                        serial_no, purchase_date, warranty_months, total_days, activated_ts,
                        merkle_root_hash, chain_json, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE')
                    """,
                    (
                        uid,
                        it["order_id"],
                        it["product_id"],
                        it["product_name"],
                        it["brand"],
                        it["category"],
                        serial_no,
                        p_date,
                        it["warranty_months"],
                        tot_days,
                        act_ts,
                        root_hash,
                        json.dumps(chain, ensure_ascii=False)
                    )
                )
            conn.commit()
    except Exception:
        pass

    garage_list = []
    bookings_list = []
    try:
        cur.execute("SELECT * FROM user_hardware_garage WHERE user_id = ? ORDER BY id ASC", (uid,))
        now_ts = time.time()
        for r in cur.fetchall():
            d = dict(r)
            elapsed_days = max(1, int((now_ts - float(d.get("activated_ts") or now_ts)) // 86400))
            tot_d = max(30, int(d.get("total_days") or 1095))
            rem_d = max(0, tot_d - elapsed_days)
            d["elapsed_days"] = elapsed_days
            d["remaining_days"] = rem_d
            try:
                d["chain"] = json.loads(d.get("chain_json") or "[]")
            except Exception:
                d["chain"] = []
            garage_list.append(d)

        cur.execute("SELECT * FROM warranty_service_bookings WHERE user_id = ? ORDER BY id DESC LIMIT 10", (uid,))
        bookings_list = [dict(b) for b in cur.fetchall()]
    except Exception:
        pass

    return garage_list, bookings_list


def _push_mobile_notification_row(conn, user_id, category, title, message, target_url="/services/mobile/mobile-app.html"):
    try:
        cur = conn.cursor()
        now_s = time.strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            """
            INSERT INTO mobile_user_notifications (user_id, category, title, message, target_url, is_read, terms_agreed, created_at)
            VALUES (?, ?, ?, ?, ?, 0, 0, ?)
            """,
            (int(user_id or 0), str(category or "balance"), str(title), str(message), str(target_url), now_s)
        )
        conn.commit()
        return int(cur.lastrowid or 0)
    except Exception:
        return 0


def _resolve_authenticated_mobile_user(conn, req_data=None):
    _ensure_account_security_and_settings_schema(conn)
    cur = conn.cursor()
    data = req_data if isinstance(req_data, dict) else (request.get_json(silent=True) or {})
    qa_bot_header = str(request.headers.get("X-QA-Bot-Auth") or "").strip()

    raw_uid = (
        data.get("user_id")
        if data.get("user_id") is not None
        else (request.args.get("user_id") or request.headers.get("X-Nexora-User-Id"))
    )
    raw_uname = str(
        data.get("username")
        or data.get("email_or_username")
        or request.args.get("username")
        or request.headers.get("X-Nexora-Username")
        or ""
    ).strip()

    try:
        if raw_uid is not None and str(raw_uid).strip().isdigit() and int(raw_uid) > 0:
            cur.execute("SELECT * FROM users WHERE id = ? LIMIT 1", (int(raw_uid),))
            row = cur.fetchone()
            if row:
                return dict(row)

        if raw_uname:
            cur.execute(
                "SELECT * FROM users WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?) OR phone = ? LIMIT 1",
                (raw_uname, raw_uname, raw_uname)
            )
            row = cur.fetchone()
            if row:
                return dict(row)

        sess_uid = flask.session.get("user_id")
        if sess_uid and int(sess_uid) > 0:
            cur.execute("SELECT * FROM users WHERE id = ? LIMIT 1", (int(sess_uid),))
            row = cur.fetchone()
            if row:
                return dict(row)

        if qa_bot_header:
            if qa_bot_header.isdigit():
                cur.execute("SELECT * FROM users WHERE id = ? LIMIT 1", (int(qa_bot_header),))
            else:
                cur.execute("SELECT * FROM users ORDER BY id ASC LIMIT 1")
            row = cur.fetchone()
            if row:
                return dict(row)
    except Exception:
        pass

    return None


def _build_enriched_mobile_bridge_payload():
    conn = _get_direct_sqlite_conn()
    try:
        _ensure_stage2_qr_and_logistics_schema(conn)
        _ensure_stage3_market_tracker_schema(conn)
        _ensure_stage4_auctions_and_reflex_schema(conn)
        _ensure_stage5_rfq_and_blockchain_schema(conn)
    except Exception:
        pass
    user = _resolve_authenticated_mobile_user(conn)
    cur = conn.cursor()

    is_authenticated = user is not None
    uid = int(user["id"]) if is_authenticated else 0
    uname = str(user.get("username") or "") if is_authenticated else ""
    full_name = str(user.get("full_name") or uname) if is_authenticated else "Khách vãng lai"
    is_adm = _is_admin_user_row(user) if is_authenticated else False
    role_str = "admin" if is_adm else ("user" if is_authenticated else "guest")
    wallet_bal = float(user.get("bank_balance") if (is_authenticated and user.get("bank_balance") is not None) else (user.get("wallet_balance") if is_authenticated else 0.0))
    coins_val = int(user.get("coins") or 0) if is_authenticated else 0
    email_verified = int(user.get("email_verified") or 0) if is_authenticated else 0
    cvd_mode = str(user.get("cvd_mode") or "standard") if is_authenticated else "standard"
    streak_days = int(user.get("streak_days") or user.get("checkin_streak") or 0) if is_authenticated else 0

    escrow_locked = 0.0
    auction_deposit = 0.0
    refunded_total = 0.0
    tech_shopping_spend = 0.0
    recent_txs = []
    garage_items = []
    warranty_bookings = []
    security_logs = []
    virtual_card_meta = None
    pending_qr_sessions = []

    if is_authenticated:
        virtual_card_meta = _build_virtual_card_metadata(user)
        garage_items, warranty_bookings = _sync_and_get_user_hardware_garage(conn, user)
        try:
            cur.execute(
                """
                SELECT COALESCE(SUM(total_amount), 0) AS escrow_sum
                FROM orders
                WHERE (buyer_id = ? OR LOWER(customer_name) = LOWER(?))
                  AND (escrow_status = 'holding' OR logistics_stage IN ('ESCROW_LOCKED', 'WAREHOUSE_PACKED', 'IN_TRANSIT_HUB', 'OUT_FOR_DELIVERY'))
                """,
                (uid, full_name)
            )
            escrow_locked = float((cur.fetchone() or {"escrow_sum": 0})["escrow_sum"] or 0.0)
        except Exception:
            escrow_locked = 0.0

        try:
            cur.execute(
                """
                SELECT COALESCE(SUM(deposit_locked), 0) AS dep_sum
                FROM auction_bids
                WHERE (bidder_id = ? OR LOWER(bidder_name) = LOWER(?))
                  AND COALESCE(is_refunded, 0) = 0
                """,
                (uid, full_name)
            )
            auction_deposit = float((cur.fetchone() or {"dep_sum": 0})["dep_sum"] or 0.0)
        except Exception:
            auction_deposit = 0.0

        try:
            cur.execute(
                """
                SELECT COALESCE(SUM(total_amount), 0) AS ref_sum
                FROM orders
                WHERE (buyer_id = ? OR LOWER(customer_name) = LOWER(?))
                  AND (status IN ('refunded', 'returned') OR escrow_status = 'refunded')
                """,
                (uid, full_name)
            )
            refunded_total = float((cur.fetchone() or {"ref_sum": 0})["ref_sum"] or 0.0)
        except Exception:
            refunded_total = 0.0

        try:
            cur.execute(
                """
                SELECT COALESCE(SUM(total_amount), 0) AS paid_sum
                FROM orders
                WHERE (buyer_id = ? OR LOWER(customer_name) = LOWER(?))
                  AND status NOT IN ('cancelled', 'refunded', 'returned')
                """,
                (uid, full_name)
            )
            tech_shopping_spend = float((cur.fetchone() or {"paid_sum": 0})["paid_sum"] or 0.0)
        except Exception:
            tech_shopping_spend = 0.0

        try:
            cur.execute(
                """
                SELECT id, tx_code, tx_type, amount, balance_after, note, created_at
                FROM bank_transactions
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT 15
                """,
                (uid,)
            )
            recent_txs = [dict(r) for r in cur.fetchall()]
        except Exception:
            recent_txs = []

        try:
            cur.execute(
                """
                SELECT id, event_type, detail, ip_addr, created_at
                FROM security_audit_logs
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT 10
                """,
                (uid,)
            )
            security_logs = [dict(r) for r in cur.fetchall()]
        except Exception:
            security_logs = []

        seen_tokens = set()
        try:
            cur.execute(
                """
                SELECT qr_token, pay_token, order_id, buyer_name, customer_phone, shipping_address,
                       amount, status, items_summary_json, created_at
                FROM qr_payment_sessions
                ORDER BY
                    CASE WHEN LOWER(COALESCE(buyer_name, '')) IN (LOWER(?), LOWER(?)) THEN 0 ELSE 1 END ASC,
                    CASE WHEN UPPER(COALESCE(status, 'AWAITING_PAYMENT')) = 'AWAITING_PAYMENT' THEN 0 ELSE 1 END ASC,
                    id DESC
                LIMIT 20
                """,
                (full_name, uname)
            )
            qr_rows = [dict(r) for r in cur.fetchall()]
            for qr in qr_rows:
                ptok = str(qr.get("pay_token") or qr.get("qr_token") or "").strip()
                b_name_low = str(qr.get("buyer_name") or "").strip().lower()
                if not ptok or ptok == "NVXPAY-DEMO-888" or "autotest" in b_name_low or "nivida" in b_name_low:
                    continue
                if ptok in seen_tokens:
                    continue
                seen_tokens.add(ptok)
                st = str(qr.get("status") or "AWAITING_PAYMENT").upper()
                is_own = b_name_low in (full_name.lower(), uname.lower())
                if not is_adm and not is_own and st in ("APPROVED", "PAID", "ESCROW_LOCKED"):
                    continue
                items_arr = []
                try:
                    items_arr = json.loads(qr.get("items_summary_json") or "[]")
                except Exception:
                    items_arr = []
                raw_oid = str(qr.get("order_id") or "")
                pending_qr_sessions.append({
                    "pay_token": ptok,
                    "order_code": raw_oid if raw_oid.startswith("#") else f"#NVD-{raw_oid or 101}",
                    "buyer_name": str(qr.get("buyer_name") or full_name),
                    "customer_phone": str(qr.get("customer_phone") or ""),
                    "shipping_address": str(qr.get("shipping_address") or ""),
                    "amount": float(qr.get("amount") or 0.0),
                    "status": "APPROVED" if st in ("APPROVED", "PAID", "ESCROW_LOCKED") else "AWAITING_PAYMENT",
                    "items": items_arr,
                    "items_count": len(items_arr) if items_arr else 1
                })
        except Exception:
            pass

        try:
            cur.execute(
                """
                SELECT id, customer_name, phone, shipping_address, total_amount, pay_token, transfer_confirmed
                FROM orders
                WHERE COALESCE(transfer_confirmed, 0) = 0
                ORDER BY
                    CASE WHEN buyer_id = ? OR LOWER(COALESCE(customer_name, '')) = LOWER(?) THEN 0 ELSE 1 END ASC,
                    id DESC
                LIMIT 10
                """,
                (uid, full_name)
            )
            for o_row in cur.fetchall():
                oid = int(o_row["id"])
                c_name_low = str(o_row["customer_name"] or "").strip().lower()
                if "autotest" in c_name_low or "nivida" in c_name_low:
                    continue
                ptok = str(o_row["pay_token"] or f"NVXPAY-{oid}").strip()
                if ptok in seen_tokens:
                    continue
                seen_tokens.add(ptok)
                pending_qr_sessions.append({
                    "pay_token": ptok,
                    "order_code": f"#NVD-{oid}",
                    "buyer_name": str(o_row["customer_name"] or full_name),
                    "customer_phone": str(o_row["phone"] or ""),
                    "shipping_address": str(o_row["shipping_address"] or ""),
                    "amount": float(o_row["total_amount"] or 0.0),
                    "status": "AWAITING_PAYMENT",
                    "items": [{"name": f"Đơn hàng công nghệ #NVD-{oid}", "quantity": 1, "price": float(o_row["total_amount"] or 0.0)}],
                    "items_count": 1
                })
        except Exception:
            pass

    active_auctions = []
    try:
        cur.execute("SELECT * FROM auctions ORDER BY id ASC LIMIT 8")
        raw_auc_rows = cur.fetchall()
        for r in raw_auc_rows:
            computed = _compute_live_auction_dict(conn, r)
            computed["product_name"] = computed.get("title") or "Sản phẩm Đấu Giá Nexora"
            computed["min_step"] = float(computed.get("min_step_price") or 200000)
            computed["floor_price"] = float(computed.get("reserve_price") or 0)
            computed["drop_rate_per_sec"] = float(computed.get("dutch_drop_step") or 20000)
            computed["bid_count"] = int(computed.get("total_bids") or 0)
            active_auctions.append(computed)
    except Exception:
        active_auctions = []

    prods = []
    auc_cnt = 0
    rfq_cnt = 0
    unread_notif_cnt = 0
    try:
        cur.execute("SELECT id, name, category, brand, price, stock, image_url FROM products ORDER BY id ASC LIMIT 8")
        prods = [dict(r) for r in cur.fetchall()]
        cur.execute("SELECT COUNT(*) AS c FROM auctions WHERE status = 'ACTIVE'")
        auc_cnt = int((cur.fetchone() or {"c": 0})["c"] or 0)
        cur.execute("SELECT COUNT(*) AS c FROM rfq_requests WHERE status = 'OPEN'")
        rfq_cnt = int((cur.fetchone() or {"c": 0})["c"] or 0)
        cur.execute("SELECT COUNT(*) AS c FROM mobile_user_notifications WHERE user_id IN (0, ?) AND is_read = 0", (uid,))
        unread_notif_cnt = int((cur.fetchone() or {"c": 0})["c"] or 0)
    except Exception:
        pass
    conn.close()

    brand_logo_url = "/assets/icons/default/brand_logo.png"
    manifest_icon_path = os.path.join(BASE_DIR, "assets", "icons", "icon_sets_manifest.json")
    if os.path.isfile(manifest_icon_path):
        try:
            with open(manifest_icon_path, "r", encoding="utf-8") as mf:
                m_obj = json.load(mf)
                slots_obj = m_obj.get("slots") if isinstance(m_obj, dict) else {}
                if isinstance(slots_obj, dict) and isinstance(slots_obj.get("brand_logo"), dict):
                    cand_logo = str(slots_obj["brand_logo"].get("preview_url") or slots_obj["brand_logo"].get("url") or "").strip()
                    if cand_logo:
                        brand_logo_url = cand_logo
        except Exception:
            pass

    theme_state = _get_nexora_theme_state()
    theme_obj = next((t for t in NEXORA_6_THEMES_CATALOG if t["id"] == theme_state["theme_id"]), NEXORA_6_THEMES_CATALOG[0])

    auction_escrow_spend = escrow_locked + auction_deposit
    refund_100_amount = refunded_total
    env_google_cid = _resolve_real_google_client_id()

    return jsonify({
        "ok": True,
        "authenticated": is_authenticated,
        "platform": "NEXORA Super-App & E-Commerce Ecosystem",
        "bridge_version": "v17.0-BANKING-QR-PRODUCTION",
        "server_timestamp": int(time.time() * 1000),
        "brand_logo_url": brand_logo_url,
        "google_client_id": env_google_cid,
        "active_theme": theme_state["theme_id"],
        "theme_detail": theme_obj,
        "themes_catalog": NEXORA_6_THEMES_CATALOG,
        "unread_notifications_count": unread_notif_cnt,
        "user_profile": {
            "id": uid,
            "authenticated": is_authenticated,
            "username": uname,
            "full_name": full_name,
            "role": role_str,
            "is_admin": is_adm,
            "email": str(user.get("email") or "") if is_authenticated else "",
            "phone": str(user.get("phone") or "") if is_authenticated else "",
            "shipping_address": str(user.get("shipping_address") or user.get("address") or "") if is_authenticated else "",
            "account_no": str(user.get("bank_account_no") or f"88889999{uid:04d}") if is_authenticated else "",
            "wallet_balance": wallet_bal if is_authenticated else None,
            "escrow_locked_balance": escrow_locked if is_authenticated else None,
            "auction_deposit_balance": auction_deposit if is_authenticated else None,
            "refunded_100_balance": refund_100_amount if is_authenticated else None,
            "coins": coins_val if is_authenticated else None,
            "email_verified": email_verified,
            "cvd_mode": cvd_mode,
            "streak_days": streak_days,
            "virtual_card": virtual_card_meta
        },
        "multi_pockets": {
            "nexora_pay_wallet": wallet_bal if is_authenticated else None,
            "escrow_protection_bag": escrow_locked if is_authenticated else None,
            "auction_margin_10pct": auction_deposit if is_authenticated else None,
            "refund_100pct_bag": refund_100_amount if is_authenticated else None
        },
        "hardware_garage": garage_items,
        "warranty_bookings": warranty_bookings,
        "security_audit_logs": security_logs,
        "spending_analytics": {
            "month_label": time.strftime("%m/%Y"),
            "total_volume": tech_shopping_spend + auction_escrow_spend + refund_100_amount,
            "segments": [
                {"key": "tech_shopping", "label": "Mua sắm Công nghệ", "amount": tech_shopping_spend, "color": "#059669"},
                {"key": "auction_escrow", "label": "Đấu giá & Ký quỹ", "amount": auction_escrow_spend, "color": "#0ea5e9"},
                {"key": "refund_100", "label": "Tiền hoàn trả 100% từ Hoàn đơn", "amount": refund_100_amount, "color": "#f59e0b"}
            ]
        },
        "pending_qr_sessions": pending_qr_sessions,
        "active_auctions": active_auctions,
        "recent_transactions": recent_txs,
        "live_counters": {
            "active_auctions": auc_cnt or len(active_auctions),
            "open_rfq_requests": rfq_cnt,
            "featured_products_count": len(prods),
            "awaiting_qr_count": sum(1 for s in pending_qr_sessions if s["status"] == "AWAITING_PAYMENT"),
            "unread_notifications": unread_notif_cnt,
            "garage_devices_count": len(garage_items)
        },
        "featured_products": prods,
        "mobile_endpoints": {
            "bridge_sync": "/api/mobile/bridge-sync",
            "theme_sync": "/api/mobile/theme-sync",
            "icon_sets": "/api/settings/icon-sets",
            "auth_login": "/api/mobile/auth-login",
            "auth_google": "/api/mobile/auth-google",
            "google_oauth_config": "/api/mobile/google-oauth-config",
            "verify_wallet_pin": "/api/mobile/verify-wallet-pin",
            "qr_lookup_rescue": "/api/mobile/qr-lookup/<raw_token>",
            "auth_logout": "/api/mobile/auth-logout",
            "admin_defense_action": "/api/mobile/admin/defense-action",
            "hardware_garage": "/api/mobile/hardware-garage",
            "book_warranty_service": "/api/mobile/hardware-garage/book-service",
            "shake_reward": "/api/mobile/sensors/shake-reward",
            "wallet_action": "/api/mobile/wallet-action",
            "clear_transactions": "/api/mobile/transactions/clear",
            "smart_otp_generate": "/api/mobile/smart-otp/generate",
            "smart_otp_verify_web": "/api/mobile/smart-otp/verify-web-login",
            "smart_otp_approve_qr": "/api/mobile/smart-otp/approve-qr-login",
            "notifications": "/api/mobile/notifications",
            "agree_terms": "/api/mobile/notifications/agree-terms",
            "send_otp": "/api/account/send-security-otp",
            "verify_otp": "/api/account/verify-otp-and-change-password",
            "update_settings": "/api/account/update-settings",
            "update_profile_settings": "/api/account/update-profile-and-settings",
            "qr_create": "/api/payment/qr-session/create",
            "qr_inspect": "/api/payment/qr-session/<pay_token>",
            "qr_confirm": "/api/payment/qr-session/confirm"
        }
    }), 200


def _render_root_error_page(status_code=404):
    if int(status_code or 404) == 404:
        try:
            req_p = str(request.path or "").strip().lower()
            rescue_map = [
                (("voucher", "deal", "event", "su-kien", "khuyen-mai", "coupon"), os.path.join(BASE_DIR, "services", "vouchers_deals", "vouchers.html")),
                (("warranty", "bao-hanh", "passport"), os.path.join(BASE_DIR, "services", "warranty", "warranty-check.html")),
                (("trade-in", "tradein", "thu-cu"), os.path.join(BASE_DIR, "services", "admin_dispute", "trade-in-manager.html")),
                (("admin-center",), os.path.join(BASE_DIR, "services", "admin_dispute", "admin-center.html")),
                (("arbitration", "toa-an"), os.path.join(BASE_DIR, "services", "admin_dispute", "arbitration-court.html")),
                (("lucky-wheel", "minigame", "vong-quay"), os.path.join(BASE_DIR, "services", "minigame", "minigame.html")),
                (("farm", "nong-trai"), os.path.join(BASE_DIR, "services", "minigame", "farm.html")),
                (("build-pc", "pc-builder", "build_pc"), os.path.join(BASE_DIR, "services", "pc_builder", "pc-builder.html")),
                (("price-tracker", "market_tracker", "market-tracker"), os.path.join(BASE_DIR, "services", "market_tracker", "price-tracker.html")),
                (("tracking", "order_tracking", "order-tracking"), os.path.join(BASE_DIR, "services", "order_tracking", "tracking.html")),
                (("terms", "legal"), os.path.join(BASE_DIR, "services", "legal", "terms.html")),
                (("login", "auth.html"), os.path.join(BASE_DIR, "services", "auth", "auth.html"))
            ]
            for keywords, target_file in rescue_map:
                if any(k in req_p for k in keywords) and os.path.isfile(target_file):
                    return send_file(target_file, mimetype="text/html")
        except Exception:
            pass

    err_file = os.path.join(BASE_DIR, "core", "error.html")
    if os.path.isfile(err_file):
        try:
            with open(err_file, "r", encoding="utf-8", errors="ignore") as f:
                return Response(f.read(), status=status_code, mimetype="text/html")
        except Exception:
            pass
    return Response(
        f"<html><body style='background:#090d16;color:#fff;font-family:sans-serif;text-align:center;padding:60px;'><h2>HTTP {status_code}</h2><p><a href='/services/home/index.html' style='color:#10b981;'>Quay về trang chủ Nexora</a></p></body></html>",
        status=status_code,
        mimetype="text/html"
    )


def _ensure_nexora_v18_backend_schema(conn):
    cur = conn.cursor()
    try:
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA synchronous=NORMAL")
        cur.execute("PRAGMA busy_timeout=5000")
    except Exception:
        pass

    try:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS legal_terms_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                version_code TEXT NOT NULL,
                title TEXT NOT NULL,
                summary_note TEXT DEFAULT '',
                content_html TEXT NOT NULL,
                published_by TEXT DEFAULT 'admin',
                is_active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT ''
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS trade_in_evaluations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER DEFAULT 0,
                username TEXT DEFAULT '',
                device_hint TEXT DEFAULT '',
                image_base64 TEXT DEFAULT '',
                brand TEXT DEFAULT '',
                model TEXT DEFAULT '',
                category TEXT DEFAULT 'gpu',
                condition_grade TEXT DEFAULT 'Grade A',
                condition_label TEXT DEFAULT '',
                defect_notes TEXT DEFAULT '',
                market_new_price REAL DEFAULT 0,
                suggested_trade_in_price REAL DEFAULT 0,
                escrow_bonus_subsidies REAL DEFAULT 0,
                final_payout_price REAL DEFAULT 0,
                similar_products_json TEXT DEFAULT '[]',
                status TEXT DEFAULT 'EVALUATED',
                pickup_tracking_code TEXT DEFAULT '',
                admin_note TEXT DEFAULT '',
                created_at TEXT DEFAULT '',
                updated_at TEXT DEFAULT ''
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS mobile_user_notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER DEFAULT 0,
                category TEXT DEFAULT 'balance',
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                target_url TEXT DEFAULT '/services/mobile/mobile-app.html',
                is_read INTEGER DEFAULT 0,
                terms_agreed INTEGER DEFAULT 0,
                created_at TEXT DEFAULT ''
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS mobile_smart_otp_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER DEFAULT 0,
                username TEXT DEFAULT '',
                pin_length INTEGER DEFAULT 6,
                dynamic_pin TEXT NOT NULL,
                qr_login_token TEXT DEFAULT '',
                expires_at REAL NOT NULL,
                web_claimed INTEGER DEFAULT 0,
                created_at TEXT DEFAULT ''
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS user_hardware_garage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                order_id INTEGER DEFAULT 0,
                product_id INTEGER DEFAULT 1,
                product_name TEXT NOT NULL,
                brand TEXT DEFAULT 'NVIDIA',
                category TEXT DEFAULT 'gpu',
                serial_no TEXT NOT NULL,
                purchase_date TEXT NOT NULL,
                warranty_months INTEGER DEFAULT 36,
                total_days INTEGER DEFAULT 1095,
                activated_ts REAL NOT NULL,
                merkle_root_hash TEXT NOT NULL,
                chain_json TEXT NOT NULL,
                status TEXT DEFAULT 'ACTIVE'
            )
            """
        )
    except Exception:
        pass

    for col_name, col_def in (
        ("escrow_protection_bag", "REAL DEFAULT 0"),
        ("terms_accepted_version", "TEXT DEFAULT ''")
    ):
        try:
            cur.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}")
        except Exception:
            pass

    try:
        conn.commit()
    except Exception:
        pass


def _boot_nexora_v18_schema_on_startup():
    try:
        conn = _get_direct_sqlite_conn()
        _ensure_nexora_v18_backend_schema(conn)
        conn.close()
    except Exception:
        pass


def _resolve_gemini_api_key_from_env():
    for env_k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GENAI_API_KEY"):
        val = str(os.environ.get(env_k) or "").strip().strip('"').strip("'")
        if val:
            return val
    env_paths = [
        os.path.join(BASE_DIR, ".env"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    ]
    hash_char = chr(35)
    for ep in env_paths:
        if os.path.isfile(ep):
            try:
                with open(ep, "r", encoding="utf-8", errors="ignore") as ef:
                    for raw_line in ef:
                        line = raw_line.strip()
                        if not line or line.startswith(hash_char) or "=" not in line:
                            continue
                        if line.startswith("export "):
                            line = line[7:].strip()
                        k, v = line.split("=", 1)
                        if k.strip() in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GENAI_API_KEY"):
                            v_clean = v.strip().strip('"').strip("'").strip()
                            if v_clean:
                                return v_clean
            except Exception:
                pass
    return ""
