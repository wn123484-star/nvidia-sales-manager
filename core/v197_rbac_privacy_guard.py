"""
core/v197_rbac_privacy_guard.py
============================================================================
NEXORA MALL V19.7 (FINNAL PHASE 4 — RBAC, PRIVACY & DATA SANITIZATION):
1. One-time safe sanitization of legacy '[Đấu Thầu Doanh Nghiệp B2B]' rows
   in user_hardware_garage / products and missing 'buyer_name' column in disputes.
2. Strict Role-Based Access Control (RBAC) & PII Masking across:
   - /api/warranty/lookup (Zero serial dump or owner leak to Guests/other users)
   - /api/tracking/lookup & /api/tracking/order-lifecycle & POST /api/tracking/*
   - /api/admin/trade-in-evaluations (Admin-only)
   - /api/admin-dispute/* (Admin-only ops vs scoped Buyer/Seller arbitration court)
   - /api/settings/bank-wallet (401 for Guests, strict anti-IDOR for non-admins)
   - /api/minigame/status, /api/minigame/farm, /api/compare/wishlist,
     /api/mobile/notifications, /api/market-tracker/notifications, /api/vouchers/claim
============================================================================
"""
import json
import re
import threading
import time
from functools import wraps
from flask import jsonify, request, session
from werkzeug.datastructures import ImmutableMultiDict


_V197_INIT_LOCK = threading.Lock()
_V197_SANITIZED = False


def _mask_person_name(name: str) -> str:
    s = (name or "").strip()
    if not s:
        return "Khách hàng (Đã ẩn)"
    parts = s.split()
    if len(parts) == 1:
        return parts[0][:2] + "***"
    return f"{parts[0]} {'*' * max(3, len(parts[-1]))}"


def _mask_phone(phone: str) -> str:
    digits = re.sub(r"\D+", "", str(phone or ""))
    if len(digits) < 6:
        return "••••••••••"
    return f"{digits[:3]}****{digits[-3:]}"


def _clean_product_label(text: str) -> str:
    if not text:
        return ""
    s = str(text)
    s = re.sub(r"^Lô\s+\d+\s+Cái:\s*", "", s, flags=re.I)
    s = s.replace("[Đấu Thầu Doanh Nghiệp B2B]", "[Phân Phối Chính Hãng]")
    s = s.replace("Đấu Thầu Doanh Nghiệp B2B", "Phân Phối Chính Hãng")
    s = s.replace("user_hardware_garage", "hệ thống bảo hành điện tử")
    return s.strip()


def _sanitize_legacy_db_once(get_conn):
    global _V197_SANITIZED
    if _V197_SANITIZED:
        return
    with _V197_INIT_LOCK:
        if _V197_SANITIZED:
            return
        conn = None
        try:
            conn = get_conn()
            cur = conn.cursor()

            # 1. Ensure disputes.buyer_name exists (fixes OperationalError in arbitration court)
            try:
                cur.execute("PRAGMA table_info(disputes)")
                d_cols = {r[1] for r in cur.fetchall()}
                if d_cols and "buyer_name" not in d_cols:
                    cur.execute("ALTER TABLE disputes ADD COLUMN buyer_name TEXT DEFAULT 'Khách hàng'")
            except Exception:
                pass

            # 2. Sanitize legacy B2B bulk lot labels in user_hardware_garage
            try:
                cur.execute(
                    "SELECT id, product_name, brand, chain_json FROM user_hardware_garage "
                    "WHERE product_name LIKE '%Đấu Thầu%' OR product_name LIKE '%B2B%' OR brand LIKE '%B2B%'"
                )
                rows = cur.fetchall()
                for r in rows:
                    rid = r["id"]
                    new_name = _clean_product_label(r["product_name"])
                    if "Core i3-14100F" in new_name and not new_name.lower().startswith(("intel", "vi xử lý")):
                        new_name = "Vi xử lý Intel " + new_name
                    new_brand = "Intel Official" if "B2B" in str(r["brand"] or "").upper() else (r["brand"] or "Nexora Official")
                    new_chain = _clean_product_label(r["chain_json"] or "[]")
                    cur.execute(
                        "UPDATE user_hardware_garage SET product_name = ?, brand = ?, chain_json = ? WHERE id = ?",
                        (new_name, new_brand, new_chain, rid)
                    )
            except Exception:
                pass

            # 3. Sanitize legacy '[Đấu Thầu Doanh Nghiệp B2B]' tags in products catalog
            try:
                cur.execute(
                    "UPDATE products "
                    "SET name = REPLACE(name, '[Đấu Thầu Doanh Nghiệp B2B]', '[Phân Phối Chính Hãng]') "
                    "WHERE name LIKE '%[Đấu Thầu Doanh Nghiệp B2B]%'"
                )
                cur.execute(
                    "UPDATE products SET brand = 'Intel Official' WHERE UPPER(TRIM(COALESCE(brand, ''))) = 'B2B GPU'"
                )
                cur.execute(
                    "UPDATE products SET brand = REPLACE(brand, 'B2B ', 'Nexora ') WHERE brand LIKE 'B2B %'"
                )
            except Exception:
                pass

            conn.commit()
            _V197_SANITIZED = True
        except Exception:
            pass
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass


def register_v197_rbac_privacy_guards(app, deps):
    get_conn = deps["get_conn"]
    resolve_mobile_user = deps.get("resolve_mobile_user")

    _sanitize_legacy_db_once(get_conn)

    def _resolve_user(conn):
        uid = session.get("user_id")
        cur = conn.cursor()
        if uid:
            try:
                cur.execute("SELECT * FROM users WHERE id = ? LIMIT 1", (int(uid),))
                r = cur.fetchone()
                if r:
                    return dict(r)
            except Exception:
                pass
        if callable(resolve_mobile_user):
            try:
                auth_hdr = (request.headers.get("Authorization") or "").strip()
                tok_hdr = (request.headers.get("X-Nexora-Token") or request.headers.get("X-Mobile-Token") or "").strip()
                if auth_hdr or tok_hdr:
                    mu = resolve_mobile_user(conn)
                    if mu:
                        return dict(mu)
            except Exception:
                pass
        return None

    def _role(u) -> str:
        return str((u or {}).get("role") or "").strip().lower()

    def _is_admin(u) -> bool:
        return _role(u) == "admin"

    def _is_seller(u) -> bool:
        return _role(u) == "seller"

    def _is_shipper(u) -> bool:
        return _role(u) == "shipper"

    # -----------------------------------------------------------------------
    # 1. STRICT RBAC + PRIVACY FOR /api/warranty/lookup
    # -----------------------------------------------------------------------
    def _v197_warranty_lookup_handler():
        serial_no = str(request.args.get("serial_no") or request.args.get("serial") or request.args.get("q") or "").strip()
        conn = get_conn()
        _sanitize_legacy_db_once(get_conn)
        u = _resolve_user(conn)
        cur = conn.cursor()

        def _fetch_scoped_serials(limit=12):
            if not u:
                return []
            try:
                r_low = _role(u)
                if r_low == "admin":
                    cur.execute(
                        "SELECT serial_no, product_name, brand, category, purchase_date, warranty_months, status "
                        "FROM user_hardware_garage ORDER BY id DESC LIMIT ?",
                        (limit,)
                    )
                elif r_low == "seller":
                    cur.execute(
                        """
                        SELECT g.serial_no, g.product_name, g.brand, g.category, g.purchase_date, g.warranty_months, g.status
                        FROM user_hardware_garage g
                        LEFT JOIN products p ON g.product_id = p.id
                        WHERE g.user_id = ? OR p.seller_id = ?
                        ORDER BY g.id DESC LIMIT ?
                        """,
                        (int(u["id"]), int(u["id"]), limit)
                    )
                else:
                    cur.execute(
                        "SELECT serial_no, product_name, brand, category, purchase_date, warranty_months, status "
                        "FROM user_hardware_garage WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                        (int(u["id"]), limit)
                    )
                out = []
                for row_s in cur.fetchall():
                    d = dict(row_s)
                    d["product_name"] = _clean_product_label(d.get("product_name"))
                    out.append(d)
                return out
            except Exception:
                return []

        scoped_serials = _fetch_scoped_serials(12)

        if not serial_no:
            conn.close()
            return jsonify({
                "ok": True,
                "found": False,
                "is_authenticated": bool(u),
                "role": _role(u) or "guest",
                "available_serials": scoped_serials,
                "message": (
                    "Chọn thiết bị bên dưới hoặc nhập mã Serial (S/N) in trên tem sản phẩm để kiểm tra bảo hành chính hãng."
                    if u
                    else "Nhập chính xác mã Serial (S/N) in trên tem sản phẩm để kiểm tra chính hãng, hoặc đăng nhập để xem thiết bị bạn đã mua."
                )
            }), 200

        row = None
        try:
            cur.execute(
                "SELECT * FROM user_hardware_garage WHERE UPPER(TRIM(serial_no)) = UPPER(TRIM(?)) ORDER BY id DESC LIMIT 1",
                (serial_no,)
            )
            row = cur.fetchone()
        except Exception:
            row = None

        if not row:
            conn.close()
            return jsonify({
                "ok": False,
                "found": False,
                "is_authenticated": bool(u),
                "serial_no": serial_no,
                "available_serials": scoped_serials,
                "error": f"Không tìm thấy thiết bị khớp mã Serial [{serial_no}]. Vui lòng kiểm tra lại tem bảo hành chính hãng trên sản phẩm."
            }), 404

        item = dict(row)
        item["product_name"] = _clean_product_label(item.get("product_name"))
        now_ts = time.time()
        act_ts = float(item.get("activated_ts") or now_ts)
        elapsed_days = max(1, int((now_ts - act_ts) // 86400))
        total_days = max(30, int(item.get("total_days") or (int(item.get("warranty_months") or 36) * 30)))
        remaining_days = max(0, total_days - elapsed_days)

        chain_arr = []
        try:
            raw_chain = json.loads(item.get("chain_json") or "[]")
            for blk in raw_chain:
                if isinstance(blk, dict):
                    b2 = dict(blk)
                    b2["title"] = _clean_product_label(b2.get("title", ""))
                    b2["summary"] = _clean_product_label(b2.get("summary", ""))
                    chain_arr.append(b2)
        except Exception:
            chain_arr = []

        item_uid = int(item.get("user_id") or 0)
        is_owner = bool(u and int(u["id"]) == item_uid and item_uid > 0)
        is_seller_of_item = False
        if u and _is_seller(u) and item.get("product_id"):
            try:
                cur.execute("SELECT seller_id FROM products WHERE id = ? LIMIT 1", (int(item["product_id"]),))
                pr = cur.fetchone()
                if pr and int(pr["seller_id"] or 0) == int(u["id"]):
                    is_seller_of_item = True
            except Exception:
                pass
        can_view_pii = is_owner or _is_admin(u) or is_seller_of_item

        owner_name = "Khách hàng chính hãng (Đã ẩn để bảo mật)"
        bookings = []
        if can_view_pii:
            try:
                if item_uid > 0:
                    cur.execute("SELECT username, full_name FROM users WHERE id = ? LIMIT 1", (item_uid,))
                    u_r = cur.fetchone()
                    if u_r:
                        owner_name = str(u_r["full_name"] or u_r["username"] or "Khách hàng")
            except Exception:
                owner_name = "Khách hàng"
            try:
                cur.execute(
                    "SELECT * FROM warranty_service_bookings WHERE UPPER(TRIM(serial_no)) = UPPER(TRIM(?)) ORDER BY id DESC LIMIT 5",
                    (serial_no,)
                )
                bookings = [dict(b) for b in cur.fetchall()]
            except Exception:
                bookings = []
        else:
            item.pop("user_id", None)
            item.pop("order_id", None)

        conn.close()
        raw_status = str(item.get("status") or "ACTIVE").upper()
        status_label = "Đang còn bảo hành" if (raw_status == "ACTIVE" and remaining_days > 0) else "Hết hạn bảo hành"
        item["elapsed_days"] = elapsed_days
        item["remaining_days"] = remaining_days
        item["total_days"] = total_days
        item["owner_name"] = owner_name
        item["owner_masked"] = not can_view_pii
        item["status_label"] = status_label
        item["chain"] = chain_arr
        item["service_bookings"] = bookings

        return jsonify({
            "ok": True,
            "found": True,
            "is_authenticated": bool(u),
            "owner_masked": not can_view_pii,
            "serial_no": item.get("serial_no"),
            "passport": item,
            "chain": chain_arr,
            "bookings": bookings,
            "available_serials": scoped_serials
        }), 200

    for ep_name in list(app.view_functions.keys()):
        if ep_name == "nexora_v18_warranty_lookup_api":
            app.view_functions[ep_name] = _v197_warranty_lookup_handler

    # -----------------------------------------------------------------------
    # 2. ADMIN-ONLY ENDPOINTS GUARD
    # -----------------------------------------------------------------------
    admin_only_endpoints = {
        "nexora_v18_admin_trade_in_list_api",
        "admin_dispute.get_admin_overview",
        "admin_dispute.get_security_operations_center",
        "admin_dispute.create_hot_sqlite_backup_snapshot",
        "admin_dispute.manage_security_ip_blocklist",
        "admin_dispute.simulate_security_penetration_test",
        "admin_dispute.verify_sqlite_and_ledger_integrity",
        "admin_dispute.toggle_security_shield_pillar",
        "admin_dispute.seed_demo_disputes",
        "admin_dispute.update_ai_config",
        "admin_dispute.get_qa_bug_matrix",
        "admin_dispute.toggle_qa_bug_matrix",
        "admin_dispute.handle_admin_json_files_sync",
        "admin_dispute.discover_available_ai_models",
        "get_admin_realtime_fraud_risk_radar_api",
        "execute_admin_mission_control_action_api",
        "admin_wipe_or_seed_json_data",
        "nexora_v18_publish_legal_terms_api",
        "tracking_service.admin_adjust_order_eta",
        "tracking_service.investigate_and_compensate_delay",
        "settings_service.get_captured_server_logs",
        "settings_service.export_server_logs_txt",
        "settings_service.clear_captured_server_logs",
        "settings_service.read_json_file_from_disk",
        "settings_service.admin_toggle_event",
        "settings_service.admin_save_single_event",
        "admin_multi_events_controller",
        "settings_service.admin_seed_events_json",
        "settings_service.admin_test_send_otp_email",
        "root_admin_test_send_otp_email",
        "settings_service.save_cat_assistant_api_key",
        "settings_service.preload_external_vendors_to_local",
        "export_qa_1000_detailed_report",
    }

    def _guard_admin_only(orig_fn):
        @wraps(orig_fn)
        def wrapped(*args, **kwargs):
            conn = get_conn()
            u = _resolve_user(conn)
            conn.close()
            if not u:
                return jsonify({
                    "ok": False,
                    "require_login": True,
                    "error": "Vui lòng đăng nhập bằng tài khoản Quản trị viên (Admin) để truy cập chức năng này."
                }), 401
            if not _is_admin(u):
                return jsonify({
                    "ok": False,
                    "forbidden": True,
                    "error": "Bạn không có quyền Quản trị viên (Admin) để truy cập dữ liệu này."
                }), 403
            return orig_fn(*args, **kwargs)
        wrapped._v197_wrapped = True
        return wrapped

    for ep in admin_only_endpoints:
        fn = app.view_functions.get(ep)
        if fn and not getattr(fn, "_v197_wrapped", False):
            app.view_functions[ep] = _guard_admin_only(fn)

    # -----------------------------------------------------------------------
    # 3. ARBITRATION COURT & DISPUTES SCOPED RBAC
    # -----------------------------------------------------------------------
    def _case_belongs_to_user(case_row: dict, u: dict) -> bool:
        if not u:
            return False
        if _is_admin(u):
            return True
        uid = int(u["id"])
        r_low = _role(u)
        uname = str(u.get("username") or "").strip().lower()
        fname = str(u.get("full_name") or "").strip().lower()
        cname = str(u.get("company_name") or "").strip().lower()
        if r_low == "seller":
            if int(case_row.get("seller_id") or 0) == uid:
                return True
            sn = str(case_row.get("seller_name") or "").strip().lower()
            if sn and ((cname and cname in sn) or (fname and fname in sn) or (uname and uname in sn)):
                return True
            return int(case_row.get("buyer_id") or 0) == uid
        # buyer / shipper
        if int(case_row.get("buyer_id") or 0) == uid:
            return True
        bn = str(case_row.get("buyer_name") or "").strip().lower()
        if bn and ((fname and bn == fname) or (uname and bn == uname)):
            return True
        return False

    def _wrap_court_cases():
        for ep in ("admin_dispute.get_arbitration_court_cases", "admin_dispute.handle_admin_disputes"):
            orig = app.view_functions.get(ep)
            if not orig or getattr(orig, "_v197_wrapped", False):
                continue

            def _make(orig_fn=orig, is_court=(ep == "admin_dispute.get_arbitration_court_cases")):
                @wraps(orig_fn)
                def wrapped(*args, **kwargs):
                    conn = get_conn()
                    _sanitize_legacy_db_once(get_conn)
                    u = _resolve_user(conn)
                    if not u:
                        conn.close()
                        return jsonify({
                            "ok": False,
                            "require_login": True,
                            "cases": [],
                            "disputes": [],
                            "recent_orders": [],
                            "error": "Vui lòng đăng nhập tài khoản để xem hoặc gửi yêu cầu phân xử đơn hàng của bạn."
                        }), 401
                    conn.close()

                    resp = orig_fn(*args, **kwargs)
                    if _is_admin(u):
                        return resp

                    resp_obj, code = (resp[0], resp[1]) if isinstance(resp, tuple) else (resp, 200)
                    payload = resp_obj.get_json(silent=True)
                    if not isinstance(payload, dict):
                        return resp

                    if "cases" in payload and isinstance(payload["cases"], list):
                        scoped_cases = [c for c in payload["cases"] if _case_belongs_to_user(c, u)]
                        payload["cases"] = scoped_cases
                        payload["total_cases"] = len(scoped_cases)
                        res_cnt = sum(1 for x in scoped_cases if x.get("status") == "resolved")
                        payload["resolved_cases"] = res_cnt
                        payload["pending_cases"] = len(scoped_cases) - res_cnt
                        payload["total_escrow_frozen"] = sum(float(x.get("amount") or 0) for x in scoped_cases if x.get("status") != "resolved")
                    if "disputes" in payload and isinstance(payload["disputes"], list):
                        payload["disputes"] = [c for c in payload["disputes"] if _case_belongs_to_user(c, u)]
                    if "recent_orders" in payload and isinstance(payload["recent_orders"], list):
                        c2 = get_conn()
                        cur2 = c2.cursor()
                        if _is_seller(u):
                            cur2.execute(
                                """
                                SELECT DISTINCT o.id, o.customer_name, o.status, COALESCE(o.total_amount, 0) AS total_amount
                                FROM orders o
                                JOIN order_items oi ON oi.order_id = o.id
                                WHERE oi.seller_id = ?
                                ORDER BY o.id DESC LIMIT 20
                                """,
                                (int(u["id"]),)
                            )
                        else:
                            cur2.execute(
                                "SELECT id, customer_name, status, COALESCE(total_amount, 0) AS total_amount "
                                "FROM orders WHERE buyer_id = ? ORDER BY id DESC LIMIT 20",
                                (int(u["id"]),)
                            )
                        payload["recent_orders"] = [dict(r) for r in cur2.fetchall()]
                        c2.close()
                    return jsonify(payload), code
                wrapped._v197_wrapped = True
                return wrapped
            app.view_functions[ep] = _make()

    def _wrap_court_single_and_write():
        for ep in (
            "admin_dispute.get_single_arbitration_case_detail",
            "admin_dispute.create_new_arbitration_case",
            "admin_dispute.submit_arbitration_party_evidence",
            "admin_dispute.ai_triage_single_dispute",
            "create_user_dispute_case_from_settings_or_court",
        ):
            orig = app.view_functions.get(ep)
            if not orig or getattr(orig, "_v197_wrapped", False):
                continue

            def _make(orig_fn=orig, ep_name=ep):
                @wraps(orig_fn)
                def wrapped(*args, **kwargs):
                    conn = get_conn()
                    u = _resolve_user(conn)
                    if not u:
                        conn.close()
                        return jsonify({
                            "ok": False,
                            "require_login": True,
                            "error": "Vui lòng đăng nhập để thực hiện thao tác tại Phòng Phân Xử!"
                        }), 401
                    did = kwargs.get("dispute_id")
                    if did is not None and not _is_admin(u):
                        cur = conn.cursor()
                        cur.execute("SELECT * FROM disputes WHERE id = ? LIMIT 1", (int(did),))
                        row = cur.fetchone()
                        if row and not _case_belongs_to_user(dict(row), u):
                            conn.close()
                            return jsonify({
                                "ok": False,
                                "forbidden": True,
                                "error": "Bạn không có quyền truy cập hồ sơ khiếu nại của tài khoản khác."
                            }), 403
                    conn.close()
                    return orig_fn(*args, **kwargs)
                wrapped._v197_wrapped = True
                return wrapped
            app.view_functions[ep] = _make()

    _wrap_court_cases()
    _wrap_court_single_and_write()

    # -----------------------------------------------------------------------
    # 4. ORDER TRACKING STRICT RBAC & PII MASKING
    # -----------------------------------------------------------------------
    def _order_belongs_to_user(conn, order_dict: dict, u: dict) -> bool:
        if not u:
            return False
        if _is_admin(u) or _is_shipper(u):
            return True
        uid = int(u["id"])
        if int(order_dict.get("buyer_id") or 0) == uid:
            return True
        oid = int(order_dict.get("id") or order_dict.get("order_id") or 0)
        if _is_seller(u) and oid > 0:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM order_items WHERE order_id = ? AND seller_id = ? LIMIT 1", (oid, uid))
            if cur.fetchone():
                return True
        return False

    def _mask_order_dict_pii(o: dict) -> dict:
        m = dict(o)
        m["customer_name"] = _mask_person_name(m.get("customer_name") or "")
        m["phone"] = _mask_phone(m.get("phone") or "")
        m["shipping_address"] = "Đã ẩn địa chỉ chi tiết (Đăng nhập tài khoản chủ đơn để xem)"
        m["buyer_id"] = None
        if "buyer_wallet_balance" in m:
            m["buyer_wallet_balance"] = 0
        if "can_confirm_or_return" in m:
            m["can_confirm_or_return"] = False
        m["pii_masked"] = True
        return m

    def _wrap_tracking_lookup():
        ep = "tracking_service.lookup_order_or_warranty"
        orig = app.view_functions.get(ep)
        if not orig or getattr(orig, "_v197_wrapped", False):
            return

        @wraps(orig)
        def wrapped(*args, **kwargs):
            q = str(request.args.get("q") or "").strip()
            conn = get_conn()
            u = _resolve_user(conn)

            if not u:
                if not q:
                    conn.close()
                    return jsonify({
                        "ok": True,
                        "require_login": True,
                        "orders": [],
                        "message": "Vui lòng nhập chính xác Mã vận đơn (VD: NVX-...) hoặc đăng nhập để xem đơn hàng của bạn."
                    }), 200
                # Exact match only on tracking_code or numeric order_id for Guests
                cur = conn.cursor()
                if q.isdigit():
                    cur.execute("SELECT * FROM orders WHERE id = ? LIMIT 1", (int(q),))
                else:
                    cur.execute("SELECT * FROM orders WHERE UPPER(TRIM(tracking_code)) = UPPER(TRIM(?)) LIMIT 1", (q,))
                rows = [dict(r) for r in cur.fetchall()]
                conn.close()
                return jsonify({
                    "ok": True,
                    "pii_masked": True,
                    "orders": [_mask_order_dict_pii(r) for r in rows]
                }), 200

            if _is_admin(u) or _is_shipper(u):
                conn.close()
                return orig(*args, **kwargs)

            # Buyer or Seller
            resp = orig(*args, **kwargs)
            resp_obj, code = (resp[0], resp[1]) if isinstance(resp, tuple) else (resp, 200)
            payload = resp_obj.get_json(silent=True)
            if not isinstance(payload, dict) or not isinstance(payload.get("orders"), list):
                conn.close()
                return resp

            filtered = []
            for o in payload["orders"]:
                if _order_belongs_to_user(conn, o, u):
                    filtered.append(o)
                elif q and (str(o.get("tracking_code") or "").strip().upper() == q.upper()):
                    filtered.append(_mask_order_dict_pii(o))
            conn.close()
            payload["orders"] = filtered
            return jsonify(payload), code

        wrapped._v197_wrapped = True
        app.view_functions[ep] = wrapped

    def _wrap_tracking_lifecycle():
        ep = "get_nvx_order_lifecycle_api"
        orig = app.view_functions.get(ep)
        if not orig or getattr(orig, "_v197_wrapped", False):
            return

        @wraps(orig)
        def wrapped(*args, **kwargs):
            q_code = str(request.args.get("code") or request.args.get("order_id") or request.args.get("id") or "").strip()
            conn = get_conn()
            u = _resolve_user(conn)

            if not u and not q_code:
                conn.close()
                return jsonify({
                    "ok": False,
                    "require_login": True,
                    "error": "Vui lòng nhập chính xác Mã vận đơn để tra cứu, hoặc đăng nhập để xem đơn hàng của bạn."
                }), 401

            # If logged-in buyer/seller requests without code, look up THEIR OWN latest order instead of global latest!
            if u and not q_code and not (_is_admin(u) or _is_shipper(u)):
                cur = conn.cursor()
                if _is_seller(u):
                    cur.execute(
                        "SELECT o.id FROM orders o JOIN order_items oi ON oi.order_id = o.id WHERE oi.seller_id = ? ORDER BY o.id DESC LIMIT 1",
                        (int(u["id"]),)
                    )
                else:
                    cur.execute("SELECT id FROM orders WHERE buyer_id = ? ORDER BY id DESC LIMIT 1", (int(u["id"]),))
                own_row = cur.fetchone()
                if not own_row:
                    conn.close()
                    return jsonify({
                        "ok": False,
                        "empty": True,
                        "error": "Tài khoản của bạn hiện chưa có đơn hàng nào. Hãy đặt hàng trên Nexora Mall để theo dõi lộ trình giao hàng!"
                    }), 200
                # Inject own order_id into request.args safely
                new_args = request.args.to_dict(flat=False)
                new_args["order_id"] = [str(own_row["id"])]
                request.args = ImmutableMultiDict(new_args)

            resp = orig(*args, **kwargs)
            resp_obj, code = (resp[0], resp[1]) if isinstance(resp, tuple) else (resp, 200)
            payload = resp_obj.get_json(silent=True)
            if not isinstance(payload, dict) or not payload.get("ok"):
                conn.close()
                return resp

            if _is_admin(u) or _is_shipper(u):
                conn.close()
                return resp

            belongs = _order_belongs_to_user(conn, payload, u) if u else False
            conn.close()

            if not belongs:
                masked = _mask_order_dict_pii(payload)
                return jsonify(masked), code

            # Seller should not see Buyer's personal bank wallet balance
            if u and _is_seller(u) and int(payload.get("buyer_id") or 0) != int(u["id"]):
                payload["buyer_wallet_balance"] = 0
                payload["can_confirm_or_return"] = False
                return jsonify(payload), code

            return resp

        wrapped._v197_wrapped = True
        app.view_functions[ep] = wrapped

    def _wrap_tracking_mutations():
        ops_only = {
            "tracking_service.shop_confirm_order",
            "tracking_service.shop_handover_to_carrier",
            "advance_nvx_order_logistics_stage_api",
        }
        buyer_owner_only = {
            "tracking_service.confirm_order_escrow",
            "confirm_nvx_delivery_and_release_escrow_api",
            "request_nvx_return_and_atomic_refund_api",
        }

        for ep in ops_only:
            orig = app.view_functions.get(ep)
            if not orig or getattr(orig, "_v197_wrapped", False):
                continue

            def _make_ops(orig_fn=orig):
                @wraps(orig_fn)
                def wrapped(*args, **kwargs):
                    conn = get_conn()
                    u = _resolve_user(conn)
                    conn.close()
                    if not u:
                        return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập để thao tác vận đơn!"}), 401
                    if _role(u) not in ("seller", "shipper", "admin"):
                        return jsonify({"ok": False, "forbidden": True, "error": "Chỉ Gian hàng, Shipper hoặc Admin mới có quyền cập nhật trạng thái vận chuyển!"}), 403
                    return orig_fn(*args, **kwargs)
                wrapped._v197_wrapped = True
                return wrapped
            app.view_functions[ep] = _make_ops()

        for ep in buyer_owner_only:
            orig = app.view_functions.get(ep)
            if not orig or getattr(orig, "_v197_wrapped", False):
                continue

            def _make_buyer(orig_fn=orig):
                @wraps(orig_fn)
                def wrapped(*args, **kwargs):
                    conn = get_conn()
                    u = _resolve_user(conn)
                    if not u:
                        conn.close()
                        return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập tài khoản mua hàng để xác nhận đơn!"}), 401
                    if not _is_admin(u):
                        oid = kwargs.get("order_id")
                        if oid is None:
                            body = request.get_json(silent=True) or {}
                            oid = body.get("order_id")
                        if oid:
                            cur = conn.cursor()
                            cur.execute("SELECT buyer_id FROM orders WHERE id = ? LIMIT 1", (int(oid),))
                            r = cur.fetchone()
                            if r and int(r["buyer_id"] or 0) != int(u["id"]):
                                conn.close()
                                return jsonify({"ok": False, "forbidden": True, "error": "Bạn chỉ có thể xác nhận hoặc hoàn đơn đối với đơn hàng của chính mình!"}), 403
                    conn.close()
                    return orig_fn(*args, **kwargs)
                wrapped._v197_wrapped = True
                return wrapped
            app.view_functions[ep] = _make_buyer()

    _wrap_tracking_lookup()
    _wrap_tracking_lifecycle()
    _wrap_tracking_mutations()

    # -----------------------------------------------------------------------
    # 5. WALLET, MINIGAME, WISHLIST, VOUCHERS, NOTIFICATIONS — ZERO GUEST LEAK & ANTI-IDOR
    # -----------------------------------------------------------------------
    def _wrap_bank_wallet_get():
        ep = "settings_service.get_user_bank_wallet"
        orig = app.view_functions.get(ep)
        if not orig or getattr(orig, "_v197_wrapped", False):
            return

        @wraps(orig)
        def wrapped(*args, **kwargs):
            conn = get_conn()
            u = _resolve_user(conn)
            conn.close()
            if not u:
                return jsonify({
                    "ok": False,
                    "require_login": True,
                    "bank_balance": 0,
                    "coins": 0,
                    "account_holder": "",
                    "account_no": "•••• •••• ••••",
                    "transactions": [],
                    "error": "Vui lòng đăng nhập để xem thông tin Ví Nexora Pay."
                }), 401
            req_uid = request.args.get("user_id")
            if not _is_admin(u) and req_uid and str(req_uid).isdigit() and int(req_uid) != int(u["id"]):
                return jsonify({
                    "ok": False,
                    "forbidden": True,
                    "error": "Không được phép xem thông tin Ví Nexora Pay của tài khoản khác!"
                }), 403
            if not _is_admin(u):
                new_args = request.args.to_dict(flat=False)
                new_args["user_id"] = [str(u["id"])]
                request.args = ImmutableMultiDict(new_args)
            return orig(*args, **kwargs)

        wrapped._v197_wrapped = True
        app.view_functions[ep] = wrapped

    def _wrap_guest_safe_user_endpoints():
        # Resolve exact endpoint names dynamically by URL rule so blueprint/function names never miss!
        rule_mode_map = {
            "/api/minigame/status": "minigame_status",
            "/api/minigame/farm": "minigame_farm",
            "/api/compare/wishlist": "wishlist",
            "/api/mobile/notifications": "mobile_notifs",
            "/api/market-tracker/notifications": "price_notifs",
        }
        ep_to_mode = {}
        for r in app.url_map.iter_rules():
            if r.rule in rule_mode_map:
                ep_to_mode[r.endpoint] = rule_mode_map[r.rule]

        for ep, mode in ep_to_mode.items():
            orig = app.view_functions.get(ep)
            if not orig or getattr(orig, "_v197_wrapped", False):
                continue

            def _make(orig_fn=orig, ep_mode=mode):
                @wraps(orig_fn)
                def wrapped(*args, **kwargs):
                    conn = get_conn()
                    u = _resolve_user(conn)
                    conn.close()
                    if not u:
                        if request.method != "GET":
                            return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập để thực hiện thao tác này!"}), 401
                        if ep_mode == "minigame_status":
                            return jsonify({
                                "ok": True,
                                "require_login": True,
                                "coins": 0,
                                "spins_left": 0,
                                "checked_in_today": False,
                                "full_name": "Khách tham quan",
                                "history": [],
                                "prizes": [
                                    {"name": "+50.000 Xu Nexora", "desc": "Cộng trực tiếp vào ví Xu khi đăng nhập"},
                                    {"name": "Voucher Giảm 100K", "desc": "Áp dụng toàn sàn Nexora Mall"},
                                    {"name": "Freeship Hỏa Tốc", "desc": "Miễn phí vận chuyển nhanh"}
                                ],
                                "message": "Đăng nhập để nhận lượt quay miễn phí và tích Xu hàng ngày!"
                            }), 200
                        if ep_mode == "minigame_farm":
                            return jsonify({
                                "ok": True,
                                "require_login": True,
                                "coins": 0,
                                "farm": None,
                                "cooldown_remaining": 0,
                                "message": "Đăng nhập để trồng cây tích Xu và thu hoạch Voucher độc quyền!"
                            }), 200
                        if ep_mode == "wishlist":
                            return jsonify({
                                "ok": True,
                                "require_login": True,
                                "count": 0,
                                "wishlist_ids": [],
                                "products": []
                            }), 200
                        return jsonify({
                            "ok": True,
                            "require_login": True,
                            "unread_count": 0,
                            "counts": {"balance": 0, "deal": 0, "terms": 0},
                            "notifications": []
                        }), 200

                    # Logged-in non-admin: prevent ?user_id=<other>
                    if not _is_admin(u):
                        req_uid = request.args.get("user_id")
                        if req_uid and str(req_uid).isdigit() and int(req_uid) != int(u["id"]):
                            return jsonify({"ok": False, "forbidden": True, "error": "Không có quyền truy cập dữ liệu của tài khoản khác!"}), 403
                        new_args = request.args.to_dict(flat=False)
                        new_args["user_id"] = [str(u["id"])]
                        request.args = ImmutableMultiDict(new_args)
                    return orig_fn(*args, **kwargs)
                wrapped._v197_wrapped = True
                return wrapped
            app.view_functions[ep] = _make()

        # 5b. Vouchers list (public browse OK, but never leak another user's claimed_codes) & claim (auth required)
        v_list_ep = None
        v_claim_ep = None
        for r in app.url_map.iter_rules():
            if r.rule == "/api/vouchers/list":
                v_list_ep = r.endpoint
            elif r.rule == "/api/vouchers/claim":
                v_claim_ep = r.endpoint

        if v_list_ep and app.view_functions.get(v_list_ep) and not getattr(app.view_functions[v_list_ep], "_v197_wrapped", False):
            orig_vl = app.view_functions[v_list_ep]

            @wraps(orig_vl)
            def wrapped_vl(*args, **kwargs):
                conn = get_conn()
                u = _resolve_user(conn)
                conn.close()
                new_args = request.args.to_dict(flat=False)
                if not u:
                    new_args["user_id"] = ["0"]
                elif not _is_admin(u):
                    new_args["user_id"] = [str(u["id"])]
                request.args = ImmutableMultiDict(new_args)
                return orig_vl(*args, **kwargs)
            wrapped_vl._v197_wrapped = True
            app.view_functions[v_list_ep] = wrapped_vl

        if v_claim_ep and app.view_functions.get(v_claim_ep) and not getattr(app.view_functions[v_claim_ep], "_v197_wrapped", False):
            orig_vc = app.view_functions[v_claim_ep]

            @wraps(orig_vc)
            def wrapped_vc(*args, **kwargs):
                conn = get_conn()
                u = _resolve_user(conn)
                conn.close()
                if not u:
                    return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập để lưu mã giảm giá vào Ví của bạn!"}), 401
                return orig_vc(*args, **kwargs)
            wrapped_vc._v197_wrapped = True
            app.view_functions[v_claim_ep] = wrapped_vc

    def _wrap_seller_order_detail_privacy():
        target_ep = None
        for r in app.url_map.iter_rules():
            if r.rule == "/api/seller/orders/<int:order_id>/detail":
                target_ep = r.endpoint
                break
        if not target_ep:
            return
        orig = app.view_functions.get(target_ep)
        if not orig or getattr(orig, "_v197_wrapped", False):
            return

        @wraps(orig)
        def wrapped(order_id, *args, **kwargs):
            conn = get_conn()
            u = _resolve_user(conn)
            resp = orig(order_id, *args, **kwargs)
            resp_obj, code = (resp[0], resp[1]) if isinstance(resp, tuple) else (resp, 200)
            payload = resp_obj.get_json(silent=True)
            if not isinstance(payload, dict) or code >= 400:
                conn.close()
                return resp
            if _is_admin(u) or _is_shipper(u):
                conn.close()
                return resp
            belongs = _order_belongs_to_user(conn, payload, u) if u else False
            conn.close()
            if not belongs:
                masked = _mask_order_dict_pii(payload)
                return jsonify(masked), code
            return resp

        wrapped._v197_wrapped = True
        app.view_functions[target_ep] = wrapped

    def _wrap_v207_remaining_rbac_leaks():
        # 6A. POST-only Admin guard for public-read / admin-write catalog settings
        post_admin_rules = {"/api/settings/smart-search-keywords", "/api/settings/brand-icons"}
        for r in app.url_map.iter_rules():
            if r.rule in post_admin_rules:
                orig_fn = app.view_functions.get(r.endpoint)
                if orig_fn and not getattr(orig_fn, "_v207_wrapped", False):
                    def _make_post_adm(fn=orig_fn):
                        @wraps(fn)
                        def wrapped(*args, **kwargs):
                            if request.method != "GET":
                                conn = get_conn()
                                u = _resolve_user(conn)
                                conn.close()
                                if not u:
                                    return jsonify({"ok": False, "require_login": True, "error": "Cần đăng nhập Quản trị viên (Admin)!"}), 401
                                if not _is_admin(u):
                                    return jsonify({"ok": False, "forbidden": True, "error": "Chỉ Quản trị viên (Admin) mới được sửa cấu hình này!"}), 403
                            return fn(*args, **kwargs)
                        wrapped._v207_wrapped = True
                        return wrapped
                    app.view_functions[r.endpoint] = _make_post_adm()

        # 6B. Strict Auth + Anti-IDOR for Profile, Account Settings, Wallet Topup & PIN
        self_only_rules = {
            "/api/settings/profile/<int:user_id>",
            "/api/account/update-profile-and-settings",
            "/api/account/update-settings",
            "/api/settings/bank-wallet/topup",
            "/api/settings/wallet/topup",
            "/api/settings/bank-wallet/set-pin",
        }
        seen_eps = set()
        for r in app.url_map.iter_rules():
            if r.rule in self_only_rules and r.endpoint not in seen_eps:
                seen_eps.add(r.endpoint)
                orig_fn = app.view_functions.get(r.endpoint)
                if orig_fn and not getattr(orig_fn, "_v207_wrapped", False):
                    def _make_self_only(fn=orig_fn):
                        @wraps(fn)
                        def wrapped(*args, **kwargs):
                            conn = get_conn()
                            u = _resolve_user(conn)
                            conn.close()
                            if not u:
                                return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập tài khoản để thực hiện thao tác này!"}), 401
                            if not _is_admin(u):
                                target_uid = kwargs.get("user_id")
                                if target_uid is None:
                                    body = request.get_json(silent=True) or {}
                                    target_uid = body.get("user_id") or request.args.get("user_id")
                                if target_uid is not None and str(target_uid).strip().isdigit() and int(target_uid) != int(u["id"]):
                                    return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Không được phép đọc hoặc chỉnh sửa tài khoản/ví của người dùng khác!"}), 403
                            return fn(*args, **kwargs)
                        wrapped._v207_wrapped = True
                        return wrapped
                    app.view_functions[r.endpoint] = _make_self_only()

        # 6C. Strict PII protection on /api/order-tracking/waybill-detail
        for r in app.url_map.iter_rules():
            if r.rule == "/api/order-tracking/waybill-detail":
                orig_wb = app.view_functions.get(r.endpoint)
                if orig_wb and not getattr(orig_wb, "_v207_wrapped", False):
                    @wraps(orig_wb)
                    def wrapped_wb(*args, **kwargs):
                        conn = get_conn()
                        u = _resolve_user(conn)
                        req_oid = str(request.args.get("order_id") or request.args.get("tracking_code") or "").strip()
                        if not u and not req_oid:
                            conn.close()
                            return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập hoặc nhập chính xác mã vận đơn cần tra cứu!"}), 401
                        if u and not (_is_admin(u) or _is_shipper(u)):
                            req_uid = request.args.get("user_id")
                            if req_uid and str(req_uid).isdigit() and int(req_uid) != int(u["id"]):
                                conn.close()
                                return jsonify({"ok": False, "forbidden": True, "error": "Không có quyền xem vận đơn của tài khoản khác!"}), 403
                        resp = orig_wb(*args, **kwargs)
                        resp_obj, code = (resp[0], resp[1]) if isinstance(resp, tuple) else (resp, 200)
                        payload = resp_obj.get_json(silent=True)
                        if not isinstance(payload, dict) or code >= 400:
                            conn.close()
                            return resp
                        if _is_admin(u) or _is_shipper(u):
                            conn.close()
                            return resp
                        ord_obj = payload.get("order") if isinstance(payload.get("order"), dict) else payload
                        belongs = _order_belongs_to_user(conn, ord_obj, u) if u else False
                        conn.close()
                        if not belongs:
                            if isinstance(payload.get("order"), dict):
                                payload["order"] = _mask_order_dict_pii(payload["order"])
                            else:
                                payload = _mask_order_dict_pii(payload)
                            return jsonify(payload), code
                        return resp
                    wrapped_wb._v207_wrapped = True
                    app.view_functions[r.endpoint] = wrapped_wb

        # 6D. Scope GET /api/admin-dispute/disputes so non-admins never see other users' disputes
        for r in app.url_map.iter_rules():
            if r.rule == "/api/admin-dispute/disputes":
                orig_dp = app.view_functions.get(r.endpoint)
                if orig_dp and not getattr(orig_dp, "_v207_wrapped", False):
                    @wraps(orig_dp)
                    def wrapped_dp(*args, **kwargs):
                        conn = get_conn()
                        u = _resolve_user(conn)
                        conn.close()
                        if not u:
                            return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập để xem hồ sơ khiếu nại!"}), 401
                        resp = orig_dp(*args, **kwargs)
                        if _is_admin(u) or request.method != "GET":
                            return resp
                        resp_obj, code = (resp[0], resp[1]) if isinstance(resp, tuple) else (resp, 200)
                        payload = resp_obj.get_json(silent=True)
                        if isinstance(payload, dict) and isinstance(payload.get("disputes"), list):
                            uid_i = int(u["id"])
                            payload["disputes"] = [
                                d for d in payload["disputes"]
                                if int(d.get("buyer_id") or 0) == uid_i or int(d.get("seller_id") or 0) == uid_i
                            ]
                            payload["total"] = len(payload["disputes"])
                            return jsonify(payload), code
                        return resp
                    wrapped_dp._v207_wrapped = True
                    app.view_functions[r.endpoint] = wrapped_dp

    _wrap_bank_wallet_get()
    _wrap_guest_safe_user_endpoints()
    _wrap_seller_order_detail_privacy()
    _wrap_v207_remaining_rbac_leaks()
