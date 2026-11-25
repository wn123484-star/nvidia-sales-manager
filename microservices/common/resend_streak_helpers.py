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
    BASE_DIR, DB_DIR, _get_direct_sqlite_conn, _append_structured_server_log,
)


STREAK_SLASH_DISCOUNT_VALUES = [10000, 20000, 30000, 45000, 60000, 80000, 100000]


DAILY_CHECKIN_REWARDS_SCHEDULE = [
    {"day": 1, "coins": 5000, "spins": 0, "voucher": "", "label": "+5.000 Xu", "bonus_tag": "+5.000 Xu"},
    {"day": 2, "coins": 8000, "spins": 0, "voucher": "", "label": "+8.000 Xu", "bonus_tag": "+8.000 Xu"},
    {"day": 3, "coins": 12000, "spins": 1, "voucher": "", "label": "+12K Xu + 1 Quay", "bonus_tag": "+12.000 Xu & +1 Quay"},
    {"day": 4, "coins": 15000, "spins": 0, "voucher": "", "label": "+15.000 Xu", "bonus_tag": "+15.000 Xu"},
    {"day": 5, "coins": 20000, "spins": 1, "voucher": "", "label": "+20K Xu + 1 Quay", "bonus_tag": "+20.000 Xu & +1 Quay"},
    {"day": 6, "coins": 25000, "spins": 0, "voucher": "", "label": "+25.000 Xu", "bonus_tag": "+25.000 Xu"},
    {"day": 7, "coins": 50000, "spins": 3, "voucher": "STREAK7VIP", "label": "+50K Xu + 3 Quay + VIP", "bonus_tag": "👑 +50.000 Xu, +3 Quay & Voucher 100K"}
]


def _ensure_user_checkin_columns(conn):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS user_daily_checkins (
            user_id INTEGER PRIMARY KEY,
            current_streak INTEGER DEFAULT 0,
            total_days INTEGER DEFAULT 0,
            last_checkin_date TEXT DEFAULT '',
            claimed_milestones_json TEXT DEFAULT '[]',
            updated_at TEXT DEFAULT ''
        )
        """
    )
    for col_sql in (
        "ALTER TABLE users ADD COLUMN checkin_streak INTEGER DEFAULT 1",
        "ALTER TABLE users ADD COLUMN login_streak INTEGER DEFAULT 1",
        "ALTER TABLE users ADD COLUMN last_checkin_date TEXT DEFAULT ''",
        "ALTER TABLE users ADD COLUMN total_checkin_days INTEGER DEFAULT 1",
        "ALTER TABLE users ADD COLUMN total_checkins INTEGER DEFAULT 1",
        "ALTER TABLE users ADD COLUMN discount_reward_enabled INTEGER DEFAULT 0",
        "ALTER TABLE users ADD COLUMN discount_reward_product_id INTEGER DEFAULT 0",
        "ALTER TABLE vouchers ADD COLUMN target_product_id INTEGER DEFAULT 0",
        "ALTER TABLE vouchers ADD COLUMN target_product_name TEXT DEFAULT ''",
        "ALTER TABLE users ADD COLUMN wallet_balance REAL DEFAULT 50000000",
        "ALTER TABLE users ADD COLUMN bank_balance REAL DEFAULT 50000000"
    ):
        try:
            cur.execute(col_sql)
        except Exception:
            pass
    conn.commit()


def _resolve_user_discount_reward_state(cur, user_id, cart_empty_flag=False):
    if not user_id or int(user_id) <= 0:
        return {
            "discount_reward_enabled": False,
            "discount_product_id": None,
            "discount_product_name": "",
            "discount_product_price": 0
        }
    uid = int(user_id)
    if cart_empty_flag:
        try:
            cur.execute("UPDATE users SET discount_reward_enabled = 0, discount_reward_product_id = 0 WHERE id = ?", (uid,))
        except Exception:
            pass
        return {
            "discount_reward_enabled": False,
            "discount_product_id": None,
            "discount_product_name": "",
            "discount_product_price": 0
        }

    cur.execute("SELECT discount_reward_enabled, discount_reward_product_id FROM users WHERE id = ? LIMIT 1", (uid,))
    u_row = cur.fetchone()
    if not u_row:
        return {
            "discount_reward_enabled": False,
            "discount_product_id": None,
            "discount_product_name": "",
            "discount_product_price": 0
        }
    ud = dict(u_row)
    enabled = bool(int(ud.get("discount_reward_enabled") or 0) == 1)
    pid = int(ud.get("discount_reward_product_id") or 0)
    if not enabled or pid <= 0:
        return {
            "discount_reward_enabled": False,
            "discount_product_id": None,
            "discount_product_name": "",
            "discount_product_price": 0
        }

    cur.execute("SELECT id, name, price FROM products WHERE id = ? LIMIT 1", (pid,))
    p_row = cur.fetchone()
    if not p_row:
        try:
            cur.execute("UPDATE users SET discount_reward_enabled = 0, discount_reward_product_id = 0 WHERE id = ?", (uid,))
        except Exception:
            pass
        return {
            "discount_reward_enabled": False,
            "discount_product_id": None,
            "discount_product_name": "",
            "discount_product_price": 0
        }
    pd = dict(p_row)
    return {
        "discount_reward_enabled": True,
        "discount_product_id": int(pd["id"]),
        "discount_product_name": str(pd.get("name") or f"Sản phẩm #{pid}"),
        "discount_product_price": float(pd.get("price") or 0)
    }


def _build_streak_schedule_for_state(discount_state):
    if not discount_state or not discount_state.get("discount_reward_enabled"):
        return DAILY_CHECKIN_REWARDS_SCHEDULE
    pname = discount_state.get("discount_product_name") or "Sản phẩm mặc định"
    short_p = pname[:28] + ("..." if len(pname) > 28 else "")
    spins_by_day = [0, 0, 1, 0, 1, 1, 3]
    out = []
    for idx, val in enumerate(STREAK_SLASH_DISCOUNT_VALUES):
        d = idx + 1
        sp = spins_by_day[idx]
        spin_txt = f" & +{sp} Quay" if sp > 0 else ""
        out.append({
            "day": d,
            "coins": 0,
            "spins": sp,
            "reward_type": "product_discount",
            "discount_value": val,
            "label": f"Ngày {d}" if d < 7 else "Ngày 7 (Siêu Chém Giá)",
            "bonus_tag": f"🏷️ Chém giá -{val:,}đ{spin_txt}",
            "target_product_name": short_p
        })
    return out


def _issue_product_slash_voucher(cur, user_id, product_id, product_name, discount_val, prefix="CHEM"):
    val_int = max(10000, min(100000, int(discount_val or 10000)))
    k_part = val_int // 1000
    v_code = f"{prefix}{k_part}K_SP{int(product_id)}_{int(time.time()) % 10000}"
    short_name = str(product_name or f"SP #{product_id}")[:42]
    v_title = f"Voucher Chém Giá {val_int:,}đ cho [{short_name}]"
    try:
        cur.execute(
            """
            INSERT OR IGNORE INTO vouchers (
                code, title, discount_type, discount_value, min_order_value,
                usage_limit, used_count, expiry_date, is_active, target_product_id, target_product_name
            ) VALUES (?, ?, 'fixed', ?, 0, 100, 1, '2027-12-31', 1, ?, ?)
            """,
            (v_code, v_title, val_int, int(product_id), str(product_name or ""))
        )
        cur.execute(
            "INSERT OR IGNORE INTO user_vouchers (user_id, voucher_code, is_used) VALUES (?, ?, 0)",
            (int(user_id), v_code)
        )
    except Exception:
        pass
    return {
        "code": v_code,
        "title": v_title,
        "discount_value": val_int,
        "product_id": int(product_id),
        "display_product_name": short_name
    }


_EMAIL_OTP_VERIFICATION_STORE = {}


DEFAULT_WORKING_RESEND_KEY = os.environ.get("RESEND_API_KEY", "")


DEFAULT_WORKING_RESEND_FROM = "Nexora Mall CSKH <noreply@mail.castle-tech.cloud>"


DEFAULT_WORKING_RESEND_REPLY = "cskh@mail.castle-tech.cloud"


def _is_clean_ascii_resend_key(k):
    if not k or not isinstance(k, str):
        return False
    k = k.strip()
    if not k.startswith("re_") or len(k) < 20:
        return False
    if "•" in k or "*" in k or "..." in k:
        return False
    return all(32 < ord(ch) < 127 for ch in k)


def _resolve_clean_resend_config(custom_key="", custom_from=""):
    try:
        from dotenv import load_dotenv
        load_dotenv(override=True)
    except Exception:
        pass

    env_file_path = os.path.join(BASE_DIR, ".env")
    env_map = {}
    if os.path.isfile(env_file_path):
        try:
            with open(env_file_path, "r", encoding="utf-8", errors="ignore") as ef:
                for line in ef:
                    s = line.strip()
                    if s and not s.startswith("#") and "=" in s:
                        k_part, v_part = s.split("=", 1)
                        env_map[k_part.strip()] = v_part.strip().strip('"').strip("'")
        except Exception:
            pass

    db_cfg = {}
    try:
        conn = _get_direct_sqlite_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM ai_settings WHERE id = 1")
        r = cur.fetchone()
        if r:
            db_cfg = dict(r)
        conn.close()
    except Exception:
        pass

    chosen_key = ""
    for candidate in (
        custom_key,
        env_map.get("RESEND_API_KEY"),
        os.environ.get("RESEND_API_KEY"),
        db_cfg.get("resend_api_key"),
        DEFAULT_WORKING_RESEND_KEY
    ):
        if _is_clean_ascii_resend_key(candidate):
            chosen_key = candidate.strip()
            break

    if not chosen_key:
        chosen_key = DEFAULT_WORKING_RESEND_KEY

    chosen_from = ""
    for f_cand in (
        custom_from,
        env_map.get("RESEND_FROM_EMAIL"),
        os.environ.get("RESEND_FROM_EMAIL"),
        db_cfg.get("resend_from_email"),
        DEFAULT_WORKING_RESEND_FROM
    ):
        f_str = str(f_cand or "").strip()
        if f_str and "@" in f_str and "•" not in f_str:
            chosen_from = f_str
            break

    if not chosen_from:
        chosen_from = DEFAULT_WORKING_RESEND_FROM
    chosen_from = (
        chosen_from
        .replace("NVIDIA Store", "Nexora Mall")
        .replace("Nivida Store", "Nexora Mall")
        .replace("Nexora Tech", "Nexora Mall")
        .replace("@nvidia.castle-tech.cloud", "@mail.castle-tech.cloud")
        .replace("@nexora.castle-tech.cloud", "@mail.castle-tech.cloud")
    )

    reply_to = (env_map.get("RESEND_REPLY_TO") or os.environ.get("RESEND_REPLY_TO") or db_cfg.get("resend_reply_to") or DEFAULT_WORKING_RESEND_REPLY).strip()
    reply_to = (
        reply_to
        .replace("@nvidia.castle-tech.cloud", "@mail.castle-tech.cloud")
        .replace("@nexora.castle-tech.cloud", "@mail.castle-tech.cloud")
    )
    return chosen_key, chosen_from, reply_to


def _resolve_recipient_display_name_safe(to_email, explicit_name="", user_id=None):
    clean_name = str(explicit_name or "").strip()
    if clean_name and "@" not in clean_name:
        return clean_name

    try:
        conn = _get_direct_sqlite_conn()
        cur = conn.cursor()
        if user_id:
            cur.execute("SELECT full_name, username FROM users WHERE id = ? LIMIT 1", (int(user_id),))
            row = cur.fetchone()
            if row:
                fn = str(row["full_name"] or row["username"] or "").strip()
                if fn and "@" not in fn:
                    conn.close()
                    return fn
        if to_email:
            cur.execute("SELECT full_name, username FROM users WHERE LOWER(COALESCE(email, '')) = LOWER(?) LIMIT 1", (to_email.strip(),))
            row2 = cur.fetchone()
            if row2:
                fn2 = str(row2["full_name"] or row2["username"] or "").strip()
                if fn2 and "@" not in fn2:
                    conn.close()
                    return fn2
        conn.close()
    except Exception:
        pass

    prefix = (to_email or "Quý khách").split("@")[0].strip()
    if prefix.lower().startswith("hungnguyen"):
        return "Nguyễn Hưng"
    return prefix.replace(".", " ").replace("_", " ").title() or "Quý khách"


def _build_resend_otp_html_template(recipient_name, otp_code, purpose_label, from_email, reward_note=""):
    safe_name = str(recipient_name or "Nguyễn Hưng").replace("<", "&lt;").replace(">", "&gt;")
    safe_from = str(from_email or DEFAULT_WORKING_RESEND_FROM).replace("<", "&lt;").replace(">", "&gt;")
    safe_purpose = str(purpose_label or "XÁC THỰC BẢO MẬT TÀI KHOẢN").replace("<", "&lt;").replace(">", "&gt;")

    reward_html = ""
    if reward_note:
        safe_reward = str(reward_note).replace("<", "&lt;").replace(">", "&gt;")
        reward_html = f"""
        <div style="margin-top:18px;padding:14px 18px;background-color:#f0fdf4;border:1px solid #bbf7d0;border-radius:12px;color:#166534;font-size:13.5px;line-height:1.55;">
            <strong>🎁 Quyền lợi kích hoạt sau khi xác minh:</strong> {safe_reward}
        </div>
        """

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>[Nexora Mall] Mã xác thực bảo mật tài khoản của bạn</title>
</head>
<body style="margin:0;padding:0;background-color:#f1f5f9;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#0f172a;">
    <div style="background-color:#f1f5f9;padding:36px 16px;">
        <div style="max-width:560px;margin:0 auto;background-color:#ffffff;border-radius:18px;overflow:hidden;border:1px solid #e2e8f0;box-shadow:0 12px 32px rgba(15,23,42,0.08);">
            <!-- Dải màu nhận diện NEXORA MALL • FINTECH ESCROW -->
            <div style="background:linear-gradient(135deg,#059669 0%,#047857 55%,#1e3a8a 100%);padding:22px 28px;color:#ffffff;">
                <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;">
                    <div style="font-size:18px;font-weight:800;letter-spacing:0.8px;">NEXORA MALL • FINTECH ESCROW</div>
                    <span style="background:rgba(255,255,255,0.18);color:#ecfdf5;font-weight:700;padding:4px 12px;border-radius:99px;font-size:11px;text-transform:uppercase;letter-spacing:0.5px;">{safe_purpose}</span>
                </div>
                <div style="font-size:12px;color:#d1fae5;margin-top:4px;">Hệ thống Bảo vệ Tài khoản &amp; Thanh toán Bảo lãnh Đa tầng</div>
            </div>

            <div style="padding:30px 28px;">
                <p style="font-size:16px;color:#0f172a;margin-top:0;margin-bottom:12px;">
                    Kính chào <strong>{safe_name}</strong>,
                </p>

                <p style="font-size:14.5px;color:#334155;line-height:1.65;margin-top:0;margin-bottom:22px;">
                    Trung tâm An ninh <strong>Nexora Mall</strong> vừa nhận được yêu cầu <strong>{safe_purpose.lower()}</strong> liên kết với địa chỉ email này. Để đảm bảo an toàn tuyệt đối cho tài khoản và Ví Nexora Pay của bạn, vui lòng nhập mã xác thực một lần (OTP) gồm 6 chữ số dưới đây:
                </p>

                <div style="margin:24px 0;text-align:center;">
                    <div style="font-size:11px;color:#475569;text-transform:uppercase;letter-spacing:1.4px;font-weight:700;margin-bottom:10px;">
                        MÃ XÁC THỰC BẢO MẬT (6 CHỮ SỐ)
                    </div>
                    <div style="font-size:34px;font-weight:800;letter-spacing:10px;font-family:'Courier New',monospace;color:#059669;background:#ecfdf5;border:2px dashed #10b981;border-radius:14px;padding:18px 28px;text-align:center;">
                        {otp_code}
                    </div>
                </div>

                {reward_html}

                <!-- Khung thông tin bảo mật -->
                <div style="margin-top:22px;padding:14px 18px;background-color:#f8fafc;border-left:4px solid #f59e0b;border-radius:10px;font-size:13px;color:#334155;line-height:1.6;">
                    <div>⏱️ <strong>Thời hạn hiệu lực:</strong> Mã xác thực này có hiệu lực trong vòng <strong>5 phút</strong> kể từ thời điểm cấp.</div>
                    <div style="margin-top:4px;">🛡️ <strong>Cảnh báo an ninh:</strong> <em>Tuyệt đối không chia sẻ mã này cho bất kỳ ai</em> (kể cả nhân viên hỗ trợ). Nexora Mall không bao giờ yêu cầu bạn cung cấp mã OTP qua điện thoại hoặc tin nhắn.</div>
                </div>

                <div style="border-top:1px solid #e2e8f0;padding-top:16px;margin-top:26px;font-size:12px;color:#64748b;line-height:1.6;">
                    <div>Đơn vị phát hành: <strong>{safe_from}</strong></div>
                    <div>Cổng thương mại điện tử chính thức: <strong>Nexora Mall (nexora.castle-tech.cloud)</strong></div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>"""


_build_light_theme_no_icon_otp_html = _build_resend_otp_html_template


def _send_otp_email_via_resend_engine(to_email, recipient_name, otp_code, purpose_label="XÁC THỰC OTP RESEND", reward_note="", custom_key="", custom_from="", custom_subject=""):
    import urllib.request
    import urllib.error
    import ssl

    resend_key, from_email, reply_to = _resolve_clean_resend_config(custom_key=custom_key, custom_from=custom_from)

    html_body = _build_resend_otp_html_template(
        recipient_name=recipient_name,
        otp_code=otp_code,
        purpose_label=purpose_label,
        from_email=from_email,
        reward_note=reward_note
    )

    ssl_ctx = ssl.create_default_context()
    safe_subject = custom_subject if (custom_subject and not any(ch.isdigit() for ch in custom_subject)) else "[Nexora Mall] Mã xác thực bảo mật tài khoản của bạn"

    def _call_resend_http(sender_address):
        payload_bytes = json.dumps({
            "from": sender_address,
            "to": [to_email],
            "reply_to": reply_to,
            "subject": safe_subject,
            "html": html_body
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://api.resend.com/emails",
            data=payload_bytes,
            headers={
                "Authorization": f"Bearer {resend_key}",
                "Content-Type": "application/json",
                "User-Agent": "NexoraMall-ResendClient/9.5"
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=12, context=ssl_ctx) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    try:
        _, resp_json = _call_resend_http(from_email)
        msg_id = resp_json.get("id") or "RESEND-OK"
        return True, {
            "ok": True,
            "provider": "Resend API",
            "message_id": msg_id,
            "from_email": from_email,
            "subject": safe_subject,
            "recipient_email": to_email,
            "recipient_name": recipient_name,
            "otp_code": otp_code,
            "message": f"Đã gửi thành công email xác thực bảo mật tới {to_email} (Kính chào {recipient_name})!"
        }, 200
    except urllib.error.HTTPError as http_err:
        err_body = ""
        try:
            err_body = http_err.read().decode("utf-8", errors="ignore")
        except Exception:
            err_body = str(http_err)

        if http_err.code in (400, 403, 422) and "onboarding@resend.dev" not in from_email:
            try:
                fallback_sender = "Nexora Mall CSKH <onboarding@resend.dev>"
                _, resp2 = _call_resend_http(fallback_sender)
                msg_id2 = resp2.get("id") or "RESEND-SANDBOX-OK"
                return True, {
                    "ok": True,
                    "provider": "Resend Sandbox",
                    "message_id": msg_id2,
                    "from_email": fallback_sender,
                    "subject": safe_subject,
                    "recipient_email": to_email,
                    "recipient_name": recipient_name,
                    "otp_code": otp_code,
                    "message": f"Đã gửi email xác thực bảo mật tới {to_email} (Kính chào {recipient_name}) thành công!"
                }, 200
            except Exception:
                pass

        return False, {
            "ok": False,
            "otp_code": otp_code,
            "subject": safe_subject,
            "recipient_name": recipient_name,
            "from_email": from_email,
            "recipient_email": to_email,
            "error": f"Resend phản hồi HTTP {http_err.code}: {err_body}"
        }, 400
    except Exception as ex:
        return False, {
            "ok": False,
            "otp_code": otp_code,
            "subject": safe_subject,
            "recipient_name": recipient_name,
            "error": f"Lỗi kết nối Resend: {ex}"
        }, 500


DAILY_STREAK_REWARDS = [
    {"day": 1, "coins": 5000, "spins": 0, "voucher": "", "label": "+5.000 Xu"},
    {"day": 2, "coins": 8000, "spins": 0, "voucher": "", "label": "+8.000 Xu"},
    {"day": 3, "coins": 12000, "spins": 1, "voucher": "", "label": "+12.000 Xu & +1 Lượt quay"},
    {"day": 4, "coins": 15000, "spins": 0, "voucher": "", "label": "+15.000 Xu"},
    {"day": 5, "coins": 20000, "spins": 1, "voucher": "", "label": "+20.000 Xu & +1 Lượt quay"},
    {"day": 6, "coins": 25000, "spins": 0, "voucher": "", "label": "+25.000 Xu"},
    {"day": 7, "coins": 50000, "spins": 3, "voucher": "STREAK7VIP", "label": "+50.000 Xu, +3 Lượt quay & Mã STREAK7VIP"}
]


def _ensure_user_streak_columns(cur):
    for sql_cmd in (
        "ALTER TABLE users ADD COLUMN login_streak INTEGER DEFAULT 1",
        "ALTER TABLE users ADD COLUMN last_checkin_date TEXT DEFAULT ''",
        "ALTER TABLE users ADD COLUMN total_checkins INTEGER DEFAULT 0"
    ):
        try:
            cur.execute(sql_cmd)
        except Exception:
            pass
