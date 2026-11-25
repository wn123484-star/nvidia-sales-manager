# -*- coding: utf-8 -*-
"""
core/v208_anti_spam_abuse_guard.py
============================================================================
NEXORA MALL V20.8 — ANTI-SPAM, RATE-LIMITING & ANTI-EXPLOIT DEFENSE ENGINE
============================================================================
1. Thread-safe sliding-window rate limiter (HTTP 429 + Retry-After) protecting:
   - OTP bombing (forgot-password/send-otp, send-security-otp, email-otp/send)
   - Login brute-force & account registration spam
   - Store Chat & Cat AI spam flooding + duplicate consecutive message spam
   - Review spam, Dispute spam (plus duplicate open dispute per order_id -> 409)
   - Trade-In valuation / Escrow farming cap (max 2 active ACCEPTED_ESCROW / 24h)
   - Auction bid flooding & Wallet self-topup abuse (strict bounds + hourly cap)
   - Checkout / QR creation quantity & negative/tampered price protection
2. Active XSS payload rejection (<script>, javascript:, onerror=, onload=)
   and oversized payload bomb defense (> 5 MB -> HTTP 413).
3. Logs blocked abuse events into `security_intrusion_logs` (08_admin_ops_security.db)
   and exposes Admin-only `GET /api/admin-dispute/anti-spam/status`.
============================================================================
"""
import hashlib
import math
import re
import threading
import time
from collections import deque
from flask import jsonify, request, session


_GUARD_LOCK = threading.RLock()
_RATE_BUCKETS = {}      # key -> deque[timestamps]
_DUP_MSG_CACHE = {}     # key -> (msg_hash, count, last_ts)
_RECENT_BLOCKS = deque(maxlen=100)
_TOTAL_BLOCKED_COUNT = 0

_XSS_PATTERN = re.compile(
    r"<\s*script\b|javascript\s*:|on(?:error|load|click|mouseover|focus)\s*=|<\s*iframe\b|document\s*\.\s*cookie",
    re.IGNORECASE,
)

# Sliding-window rate rules: path_prefix -> (rule_name, max_hits, window_sec, use_identifier)
_POST_RATE_RULES = [
    ("/api/auth/forgot-password/send-otp", "otp_forgot_bomb", 6, 300, True),
    ("/api/account/send-security-otp", "otp_security_bomb", 6, 300, True),
    ("/api/settings/email-otp/send", "otp_email_bomb", 6, 300, True),
    ("/api/auth/login", "auth_login_bruteforce", 18, 180, True),
    ("/api/mobile/auth-login", "mobile_login_bruteforce", 18, 180, True),
    ("/api/admin-dispute/store-chat/send", "store_chat_spam", 15, 60, False),
    ("/api/settings/cat-assistant/command", "cat_ai_spam", 50, 60, False),
    ("/api/auctions/bid", "auction_bid_flood", 10, 60, False),
    ("/api/mobile/ai-trade-in-valuation", "tradein_val_flood", 8, 300, False),
    ("/api/mobile/ai-trade-in-accept", "tradein_accept_flood", 4, 600, False),
    ("/api/settings/bank-wallet/topup", "wallet_topup_abuse", 5, 3600, False),
    ("/api/settings/wallet/topup", "wallet_topup_abuse", 5, 3600, False),
    ("/api/payment/qr-session/create", "checkout_flood", 12, 120, False),
    ("/api/orders/checkout", "checkout_flood", 12, 120, False),
    ("/api/vouchers/claim", "voucher_claim_flood", 15, 120, False),
    ("/api/admin-dispute/court/create", "dispute_flood", 4, 600, False),
    ("/api/admin-dispute/disputes/create-user-case", "dispute_flood", 4, 600, False),
]


def _client_ip() -> str:
    xff = str(request.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
    return xff or str(request.remote_addr or "127.0.0.1")


def _record_block(get_conn, rule_name: str, path: str, reason: str, ip: str, uid):
    global _TOTAL_BLOCKED_COUNT
    now_s = time.strftime("%Y-%m-%d %H:%M:%S")
    with _GUARD_LOCK:
        _TOTAL_BLOCKED_COUNT += 1
        _RECENT_BLOCKS.appendleft({
            "rule": rule_name,
            "path": path,
            "reason": reason[:220],
            "ip": ip,
            "user_id": uid or 0,
            "created_at": now_s,
        })
    try:
        conn = get_conn()
        conn.execute(
            """INSERT INTO security_intrusion_logs (source_ip, attack_type, endpoint, payload_sample, severity, action_taken, created_at)
               VALUES (?, ?, ?, ?, 'MEDIUM', 'BLOCKED_ANTI_SPAM', ?)""",
            (ip, f"ANTI_ABUSE:{rule_name}", path, reason[:200], now_s),
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


def _check_sliding_rate(bucket_key: str, limit: int, window_sec: int):
    now = time.time()
    cutoff = now - window_sec
    with _GUARD_LOCK:
        dq = _RATE_BUCKETS.get(bucket_key)
        if dq is None:
            dq = deque()
            _RATE_BUCKETS[bucket_key] = dq
        while dq and dq[0] < cutoff:
            dq.popleft()
        if len(dq) >= limit:
            retry_after = max(1, int(math.ceil(dq[0] + window_sec - now)))
            return False, retry_after, len(dq)
        dq.append(now)
        return True, 0, len(dq)


def _contains_active_xss(obj, depth: int = 0) -> bool:
    if depth > 4 or obj is None:
        return False
    if isinstance(obj, str):
        # Skip pure base64 image payloads
        if obj.startswith("data:image/"):
            return False
        return bool(_XSS_PATTERN.search(obj))
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in ("image_base64", "avatar_base64", "evidence_image"):
                continue
            if _contains_active_xss(v, depth + 1):
                return True
    elif isinstance(obj, list):
        for item in obj[:40]:
            if _contains_active_xss(item, depth + 1):
                return True
    return False


def register_v208_anti_spam_abuse_guard(app, get_conn):
    def _resolve_session_role():
        uid = session.get("user_id")
        if not uid:
            return 0, "guest"
        try:
            conn = get_conn()
            r = conn.execute("SELECT role FROM users WHERE id = ? LIMIT 1", (int(uid),)).fetchone()
            conn.close()
            if r:
                return int(uid), str(r["role"] or "buyer").strip().lower()
        except Exception:
            pass
        return int(uid), "buyer"

    @app.before_request
    def _v208_anti_spam_and_exploit_shield():
        path = request.path or ""
        if not path.startswith("/api/"):
            return None
        if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
            return None

        ip = _client_ip()
        uid = session.get("user_id")

        # 1. Payload bomb defense (> 5 MB)
        content_len = request.content_length or 0
        if content_len > 5 * 1024 * 1024:
            _record_block(get_conn, "payload_bomb", path, f"Content-Length={content_len} > 5MB", ip, uid)
            return jsonify({"ok": False, "error": "🛡️ Dữ liệu gửi lên vượt quá giới hạn an toàn (tối đa 5MB)!"}), 413

        data = request.get_json(silent=True)

        # 2. Active XSS guard on user-generated content endpoints
        xss_protected_prefixes = (
            "/api/admin-dispute/store-chat/send",
            "/api/products/",
            "/api/admin-dispute/court/",
            "/api/admin-dispute/disputes/create-user-case",
            "/api/mobile/ai-trade-in-valuation",
            "/api/account/update",
            "/api/auth/register",
        )
        if isinstance(data, dict) and any(path.startswith(p) for p in xss_protected_prefixes):
            if _contains_active_xss(data):
                _record_block(get_conn, "xss_payload_blocked", path, "Phát hiện mã độc XSS/script trong nội dung gửi lên", ip, uid)
                return jsonify({
                    "ok": False,
                    "blocked": True,
                    "error": "🛡️ Phát hiện mã kịch bản không hợp lệ (XSS/Script) — hệ thống đã chặn tự động để bảo vệ người dùng!"
                }), 400

        # 3. Wallet self-topup bounds validation (anti-negative / anti-infinite-money exploit)
        if path in ("/api/settings/bank-wallet/topup", "/api/settings/wallet/topup") and isinstance(data, dict):
            try:
                amt = float(data.get("amount") or 0)
            except Exception:
                amt = -1.0
            if not math.isfinite(amt) or amt < 10000 or amt > 50000000:
                _record_block(get_conn, "wallet_topup_tamper", path, f"Invalid topup amount={data.get('amount')}", ip, uid)
                return jsonify({
                    "ok": False,
                    "error": "🛡️ Số tiền nạp mỗi lần phải từ 10.000 ₫ đến tối đa 50.000.000 ₫!"
                }), 400

        # 4. Checkout / Order anti-tampering (negative qty, qty > 50, negative xu/amount)
        if path in ("/api/payment/qr-session/create", "/api/orders/checkout", "/api/orders/create") and isinstance(data, dict):
            if data.get("amount") is not None:
                try:
                    amt_v = float(data.get("amount"))
                    if not math.isfinite(amt_v) or amt_v <= 0:
                        _record_block(get_conn, "checkout_negative_amount", path, f"amount={amt_v}", ip, uid)
                        return jsonify({"ok": False, "error": "🛡️ Tổng tiền đơn hàng không hợp lệ (phải > 0 ₫)!"}), 400
                except Exception:
                    return jsonify({"ok": False, "error": "🛡️ Số tiền đơn hàng không hợp lệ!"}), 400
            if data.get("xu_used") is not None:
                try:
                    xu_v = float(data.get("xu_used"))
                    if not math.isfinite(xu_v) or xu_v < 0:
                        _record_block(get_conn, "checkout_negative_xu", path, f"xu_used={xu_v}", ip, uid)
                        return jsonify({"ok": False, "error": "🛡️ Số Xu áp dụng không được âm!"}), 400
                except Exception:
                    return jsonify({"ok": False, "error": "🛡️ Số Xu áp dụng không hợp lệ!"}), 400
            items = data.get("items")
            if isinstance(items, list):
                if len(items) > 30:
                    return jsonify({"ok": False, "error": "🛡️ Mỗi đơn hàng tối đa 30 dòng sản phẩm!"}), 400
                for it in items:
                    if not isinstance(it, dict):
                        continue
                    try:
                        q_v = int(it.get("quantity") if it.get("quantity") is not None else (it.get("qty") if it.get("qty") is not None else 1))
                    except Exception:
                        q_v = 0
                    if q_v <= 0 or q_v > 50:
                        _record_block(get_conn, "checkout_invalid_qty", path, f"qty={q_v}", ip, uid)
                        return jsonify({"ok": False, "error": "🛡️ Số lượng mỗi sản phẩm phải từ 1 đến 50 (chống gian lận số lượng âm)!"}), 400
                    if it.get("price") is not None:
                        try:
                            p_v = float(it.get("price"))
                            if not math.isfinite(p_v) or p_v < 0:
                                _record_block(get_conn, "checkout_negative_price", path, f"price={p_v}", ip, uid)
                                return jsonify({"ok": False, "error": "🛡️ Đơn giá sản phẩm không hợp lệ!"}), 400
                        except Exception:
                            return jsonify({"ok": False, "error": "🛡️ Đơn giá sản phẩm không hợp lệ!"}), 400

        # 5. Anti-duplicate spam message detection on Store Chat
        if path == "/api/admin-dispute/store-chat/send" and isinstance(data, dict):
            msg_txt = str(data.get("message") or "").strip()
            if len(msg_txt) > 1500:
                return jsonify({"ok": False, "error": "🛡️ Tin nhắn vượt quá độ dài cho phép (tối đa 1.500 ký tự)!"}), 400
            if msg_txt:
                m_hash = hashlib.md5(msg_txt.lower().encode("utf-8")).hexdigest()
                dk = f"chatdup:{uid or ip}"
                now_t = time.time()
                dup_triggered = 0
                with _GUARD_LOCK:
                    prev = _DUP_MSG_CACHE.get(dk)
                    if prev and prev[0] == m_hash and (now_t - prev[2]) <= 30.0:
                        new_cnt = prev[1] + 1
                        _DUP_MSG_CACHE[dk] = (m_hash, new_cnt, now_t)
                        if new_cnt >= 3:
                            dup_triggered = new_cnt
                    else:
                        _DUP_MSG_CACHE[dk] = (m_hash, 1, now_t)
                if dup_triggered >= 3:
                    _record_block(get_conn, "chat_duplicate_spam", path, f"Repeated message x{dup_triggered}", ip, uid)
                    return jsonify({
                        "ok": False,
                        "rate_limited": True,
                        "error": "🛡️ Chống spam Chat: Bạn đang gửi lặp lại cùng một nội dung quá nhanh. Vui lòng đợi vài giây!"
                    }), 429

        # 6. Anti-farming Trade-In Escrow acceptance (max 2 active claims / 24h for non-admins)
        if path == "/api/mobile/ai-trade-in-accept" and uid:
            u_id_i, u_role = _resolve_session_role()
            if u_role != "admin":
                try:
                    c_ti = get_conn()
                    today_pref = time.strftime("%Y-%m-%d")
                    cnt_acc = int(c_ti.execute(
                        "SELECT COUNT(*) FROM trade_in_evaluations WHERE user_id = ? AND UPPER(status) = 'ACCEPTED_ESCROW' AND updated_at LIKE ?",
                        (u_id_i, f"{today_pref}%"),
                    ).fetchone()[0] or 0)
                    c_ti.close()
                    if cnt_acc >= 2:
                        _record_block(get_conn, "tradein_escrow_farm", path, f"cnt_acc={cnt_acc} in 24h", ip, u_id_i)
                        return jsonify({
                            "ok": False,
                            "rate_limited": True,
                            "error": "🛡️ Chống trục lợi Thu Cũ Đổi Mới: Mỗi tài khoản tối đa 2 đơn chốt bảo lãnh Escrow trong 24 giờ!"
                        }), 429
                except Exception:
                    pass

        # 7. Anti-duplicate open dispute on same order_id
        if path in ("/api/admin-dispute/court/create", "/api/admin-dispute/disputes/create-user-case") and isinstance(data, dict):
            oid_d = int(data.get("order_id") or 0)
            if oid_d > 0:
                try:
                    c_dp = get_conn()
                    ex_d = c_dp.execute(
                        "SELECT id FROM disputes WHERE order_id = ? AND LOWER(COALESCE(status, '')) NOT IN ('resolved', 'closed', 'rejected') LIMIT 1",
                        (oid_d,),
                    ).fetchone()
                    c_dp.close()
                    if ex_d:
                        _record_block(get_conn, "duplicate_dispute_spam", path, f"order_id={oid_d} already open", ip, uid)
                        return jsonify({
                            "ok": False,
                            "error": f"🛡️ Đơn hàng #NVD-{oid_d} đang có hồ sơ khiếu nại mở (#{ex_d['id']}). Không thể mở trùng lặp!"
                        }), 409
                except Exception:
                    pass

        # 8. Anti-review spam (max 4 reviews / 5min per user)
        if re.match(r"^/api/products/\d+/reviews$", path):
            r_key = f"review_spam:{uid or ip}"
            ok_r, retry_r, _ = _check_sliding_rate(r_key, 4, 300)
            if not ok_r:
                _record_block(get_conn, "review_spam", path, f"Review flood retry={retry_r}s", ip, uid)
                resp = jsonify({"ok": False, "rate_limited": True, "error": f"🛡️ Chống spam đánh giá: Vui lòng thử lại sau {retry_r} giây!"})
                resp.headers["Retry-After"] = str(retry_r)
                return resp, 429

        # 9. Sliding-window rate limits for sensitive mutation endpoints
        for prefix, r_name, max_hits, win_sec, use_ident in _POST_RATE_RULES:
            if path == prefix:
                ident_part = ""
                if use_ident and isinstance(data, dict):
                    ident_part = ":" + str(data.get("identifier") or data.get("username") or data.get("email") or "").strip().lower()[:40]
                # Separate per-user buckets so logged-in users on shared IP don't collide
                actor_part = f"u:{uid}" if uid else f"ip:{ip}"
                b_key = f"{r_name}:{actor_part}{ident_part}"
                ok_rl, retry_after, cur_cnt = _check_sliding_rate(b_key, max_hits, win_sec)
                if not ok_rl:
                    _record_block(get_conn, r_name, path, f"Rate exceeded ({cur_cnt}/{max_hits} in {win_sec}s)", ip, uid)
                    resp = jsonify({
                        "ok": False,
                        "rate_limited": True,
                        "retry_after_sec": retry_after,
                        "error": f"🛡️ Chống spam tự động: Thao tác quá nhanh ({max_hits} lần/{win_sec}s). Vui lòng đợi {retry_after} giây rồi thử lại!"
                    })
                    resp.headers["Retry-After"] = str(retry_after)
                    return resp, 429
                break

        return None

    @app.route("/api/admin-dispute/anti-spam/status", methods=["GET"])
    def v208_anti_spam_status_api():
        uid_i, role = _resolve_session_role()
        if not uid_i:
            return jsonify({"ok": False, "require_login": True, "error": "Cần đăng nhập Quản trị viên (Admin)!"}), 401
        if role != "admin":
            return jsonify({"ok": False, "forbidden": True, "error": "Chỉ Quản trị viên (Admin) mới được xem trạng thái Anti-Spam!"}), 403
        with _GUARD_LOCK:
            recent = list(_RECENT_BLOCKS)[:25]
            tot = int(_TOTAL_BLOCKED_COUNT)
            active_buckets = len(_RATE_BUCKETS)
        return jsonify({
            "ok": True,
            "engine": "NEXORA-ANTI-SPAM-EXPLOIT-SHIELD-V20.8",
            "rules_active": len(_POST_RATE_RULES) + 6,
            "total_blocked_requests": tot,
            "active_rate_buckets": active_buckets,
            "recent_blocks": recent,
        }), 200
