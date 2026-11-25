# -*- coding: utf-8 -*-
"""
microservices/svc_arbitration/routes.py
============================================================================
Bounded-Context Domain Routes for `svc_arbitration` (Dedicated DB: SERVICE_DB_SPECS['svc_arbitration']['db_filename']).
============================================================================
"""
from microservices.shared_context import *
from microservices.shared_context import (
    _get_direct_sqlite_conn, _load_admin_control_state, _save_admin_control_state,
    _ensure_icon_sets_directories_and_manifest, _save_icon_sets_manifest,
    _resolve_slot_custom_file_path, _build_default_slot_svg_xml,
    _REALTIME_PAYMENT_TRACKER, _execute_guaranteed_wallet_or_qr_transaction,
    _RUNTIME_SERVER_LOG_BUFFER, _append_structured_server_log,
    _build_24_official_stores_catalog, _build_120_diverse_products_catalog,
    _build_6_campaigns_events_catalog, _build_9_campaigns_events_catalog,
    _auto_boot_seed_v80_catalog_once, _ensure_user_checkin_columns,
    _resolve_user_discount_reward_state, _build_streak_schedule_for_state,
    _issue_product_slash_voucher, _EMAIL_OTP_VERIFICATION_STORE,
    _is_clean_ascii_resend_key, _resolve_clean_resend_config,
    _resolve_recipient_display_name_safe, _build_resend_otp_html_template,
    _build_light_theme_no_icon_otp_html, _send_otp_email_via_resend_engine,
    _ensure_user_streak_columns, _ensure_stage2_qr_and_logistics_schema,
    _parse_clean_token, _resolve_qr_session_details,
    _build_nvx_order_lifecycle_payload, _ensure_stage3_market_tracker_schema,
    _resolve_normalized_watch_user_key, _ensure_30day_price_history_for_product,
    _build_watchlist_payload_for_user, _ensure_stage4_auctions_and_reflex_schema,
    _compute_live_auction_dict, _resolve_bidder_user,
    _ensure_stage5_rfq_and_blockchain_schema, _build_rfq_requests_list_payload,
    _load_claimed_google_bonuses_set, _save_claimed_google_bonus_email,
    _resolve_real_google_client_id, _get_nexora_theme_state,
    _save_nexora_theme_state, _is_admin_user_row, _build_virtual_card_metadata,
    _ensure_account_security_and_settings_schema, _build_4block_sha256_chain,
    _sync_and_get_user_hardware_garage, _push_mobile_notification_row,
    _resolve_authenticated_mobile_user, _build_enriched_mobile_bridge_payload,
    _render_root_error_page, _ensure_nexora_v18_backend_schema,
    _boot_nexora_v18_schema_on_startup, _resolve_gemini_api_key_from_env,
)


def register_svc_arbitration_routes(app):
    @app.route("/api/settings/cat-assistant/command", methods=["POST"])
    @app.route("/api/cat-assistant/command", methods=["POST"])
    def handle_cat_assistant_nlp_command_api():
        """
        [FEAT-CAT-002.6] & [FEAT-ACC-009.4] API xử lý lệnh ngôn ngữ tự nhiên (NLP) cho Mèo AI:
        - Cất Mèo Đi / Gọi Mèo Ra (HIDE_CAT_BEHIND_CHAT / TUCK_CAT_BEHIND_CHAT / SUMMON_CAT_BACK_OUT)
        - Phân biệt thông minh câu hỏi màu sắc biến thể sản phẩm vs. câu báo khó khăn thị giác/mù màu (ENABLE_COLORBLIND_HOVER_ASSIST)
        """
        from ai_engine.cat_assistant_engine import process_cat_assistant_command
        data = request.get_json(silent=True) or {}
        res = process_cat_assistant_command(data) or {}
        act_type = str(res.get("action_type") or "CHAT_REPLY")
        actions_list = [{"type": act_type}]
        if act_type == "TUCK_CAT_BEHIND_CHAT":
            actions_list.append({"type": "HIDE_CAT_BEHIND_CHAT"})
        return jsonify({
            "ok": True,
            **res,
            "actions": actions_list
        }), 200

    for _r_cat in list(app.url_map.iter_rules()):
        if _r_cat.rule in ("/api/settings/cat-assistant/command", "/api/cat-assistant/command"):
            app.view_functions[_r_cat.endpoint] = handle_cat_assistant_nlp_command_api


    @app.route("/api/admin-dispute/disputes/create-user-case", methods=["POST"])
    def create_user_dispute_case_from_settings_or_court():
        data = request.get_json(silent=True) or {}
        raw_uid = data.get("user_id") or data.get("buyer_id")
        try:
            buyer_id = int(raw_uid) if raw_uid is not None and str(raw_uid).strip() != "" else 0
        except Exception:
            buyer_id = 0

        if buyer_id <= 0:
            return jsonify({"ok": False, "require_login": True, "error": "🔒 Vui lòng đăng nhập tài khoản để gửi hồ sơ khiếu nại lên Tòa án Trọng tài AI!"}), 401

        order_id_raw = str(data.get("order_id") or "").replace("#NVD-", "").replace("NVD-", "").strip()
        order_id = int(order_id_raw) if order_id_raw.isdigit() else random.randint(101, 999)
        buyer_name = str(data.get("buyer_name") or f"Thành viên #{buyer_id}").strip()
        seller_id = int(data.get("seller_id") or 2)
        seller_name = str(data.get("seller_name") or "ASUS ROG Official Flagship Mall").strip()
        sop_code = str(data.get("sop_code") or "SOP-01").strip().upper()
        reason = str(data.get("reason") or "Yêu cầu đối chiếu chính sách bảo hành & cam kết giao hàng SLA").strip()
        amount = float(data.get("amount") or 1890000)

        ai_initial_verdict = (
            f"⚖️ [PHÁN QUYẾT SƠ BỘ TỪ TRỌNG TÀI GEMINI AI - {sop_code}]:\n"
            f"• Hồ sơ khiếu nại Đơn hàng #NVD-{order_id} của [{buyer_name}] đã được bảo vệ bởi Quỹ Bảo Lãnh Escrow ({int(amount):,} ₫).\n"
            f"• Nội dung yêu cầu: {reason}\n"
            f"• Đề xuất giải quyết: Tạm khóa giải ngân cho [{seller_name}], yêu cầu đối chiếu lịch sử bảo hành bất biến SOP-01 hoặc hoàn tiền 100% / cấp mã đền bù HOATOC50K cho Người mua."
        )

        conn = _get_direct_sqlite_conn()
        cur = conn.cursor()
        for d_col in (
            "ALTER TABLE disputes ADD COLUMN buyer_name TEXT DEFAULT 'Khách mua hàng'",
            "ALTER TABLE disputes ADD COLUMN case_code TEXT DEFAULT ''",
            "ALTER TABLE disputes ADD COLUMN sop_code TEXT DEFAULT 'SOP-01'"
        ):
            try:
                cur.execute(d_col)
            except Exception:
                pass

        cur.execute(
            """
            INSERT INTO disputes (order_id, buyer_id, buyer_name, seller_id, seller_name, reason, description, amount, status, sop_code, ai_suggestion)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
            """,
            (order_id, buyer_id, buyer_name, seller_id, seller_name, reason, reason, amount, sop_code, ai_initial_verdict)
        )
        new_case_id = cur.lastrowid
        case_code = f"ARB-2026-{new_case_id:04d}"
        cur.execute("UPDATE disputes SET case_code = ? WHERE id = ?", (case_code, new_case_id))
        conn.commit()
        conn.close()

        return jsonify({
            "ok": True,
            "case_id": new_case_id,
            "case_code": case_code,
            "order_id": order_id,
            "ai_suggestion": ai_initial_verdict,
            "message": f"⚖️ Đã khởi tạo Hồ sơ Khiếu nại #{case_code} (Đơn #NVD-{order_id}) và kích hoạt Trọng tài AI bảo vệ quyền lợi của bạn!"
        }), 200


    @app.route("/api/mobile/notifications", methods=["GET", "POST"])
    def nexora_mobile_notifications_center_api():
        conn = _get_direct_sqlite_conn()
        user = _resolve_authenticated_mobile_user(conn)
        uid = int(user["id"]) if user else 0
        cur = conn.cursor()

        if request.method == "POST":
            body = request.get_json(silent=True) or {}
            action = str(body.get("action") or "push_lockscreen").strip().lower()

            if action == "mark_all_read":
                try:
                    cur.execute("UPDATE mobile_user_notifications SET is_read = 1 WHERE user_id IN (0, ?)", (uid,))
                    conn.commit()
                except Exception:
                    pass
                conn.close()
                return jsonify({"ok": True, "message": "Đã đánh dấu đã đọc toàn bộ thông báo!"}), 200

            if action == "mark_read":
                nid = int(body.get("notification_id") or 0)
                try:
                    cur.execute("UPDATE mobile_user_notifications SET is_read = 1 WHERE id = ?", (nid,))
                    conn.commit()
                except Exception:
                    pass
                conn.close()
                return jsonify({"ok": True}), 200

            if not user or not _is_admin_user_row(user):
                conn.close()
                return jsonify({
                    "ok": False,
                    "forbidden": True,
                    "error": "Chức năng phát thông báo kịch bản chỉ dành cho Quản trị viên (Admin)!"
                }), 403

            cat = str(body.get("category") or "deal").strip().lower()
            title = str(body.get("title") or "").strip()
            msg = str(body.get("message") or "").strip()
            target_url = str(body.get("target_url") or "/services/mobile/mobile-app.html").strip()

            if not title:
                if cat == "deal":
                    title = "[Nexora Price Alert] Báo Động Giảm Giá Sâu Trên Sàn Nexora!"
                    msg = msg or "Card đồ họa RTX 4070 Super FE & màn hình OLED vừa giảm giá chạm mốc mục tiêu (-15%). Chạm để xem ngay!"
                    target_url = "/services/market_tracker/price-tracker.html"
                elif cat == "terms":
                    title = "[Nexora Security SOP-01] Cập Nhật Điều Khoản & Chính Sách Bảo Lãnh Escrow"
                    msg = msg or "Nexora vừa cập nhật Chính sách Bảo vệ Người mua 100% và Quy chuẩn Khóa Smart OTP V17. Vui lòng xác nhận đồng ý!"
                    target_url = "/services/legal/terms.html"
                else:
                    title = "[Nexora Pay] Biến Động Số Dư Ví Lục Bảo Nexora Pay"
                    msg = msg or "Tài khoản của bạn vừa phát sinh giao dịch bảo chứng thành công trên hệ thống SQLite."

            new_id = _push_mobile_notification_row(conn, uid, cat, title, msg, target_url)
            conn.close()
            return jsonify({
                "ok": True,
                "notification_id": new_id,
                "category": cat,
                "title": title,
                "body": msg,
                "message": msg,
                "target_url": target_url,
                "lockscreen_ready": True
            }), 200

        unread_only = str(request.args.get("unread_only") or "0") == "1"
        cat_filter = str(request.args.get("category") or "all").strip().lower()
        mark_polled = str(request.args.get("mark_polled") or "0") == "1"

        sql = "SELECT * FROM mobile_user_notifications WHERE user_id IN (0, ?)"
        params = [uid]
        if unread_only:
            sql += " AND is_read = 0"
        if cat_filter in ("deal", "terms", "balance"):
            sql += " AND category = ?"
            params.append(cat_filter)
        sql += " ORDER BY id DESC LIMIT 30"

        rows = []
        try:
            cur.execute(sql, tuple(params))
            rows = [dict(r) for r in cur.fetchall()]
            if mark_polled and rows:
                ids = [int(r["id"]) for r in rows]
                q_marks = ",".join(["?"] * len(ids))
                cur.execute(f"UPDATE mobile_user_notifications SET is_read = 1 WHERE id IN ({q_marks})", tuple(ids))
                conn.commit()
        except Exception:
            rows = []

        unread_cnt = 0
        deal_cnt = 0
        terms_cnt = 0
        bal_cnt = 0
        try:
            cur.execute("SELECT COUNT(*) AS c FROM mobile_user_notifications WHERE user_id IN (0, ?) AND is_read = 0", (uid,))
            unread_cnt = int((cur.fetchone() or {"c": 0})["c"] or 0)
            cur.execute("SELECT COUNT(*) AS c FROM mobile_user_notifications WHERE user_id IN (0, ?) AND category = 'deal'", (uid,))
            deal_cnt = int((cur.fetchone() or {"c": 0})["c"] or 0)
            cur.execute("SELECT COUNT(*) AS c FROM mobile_user_notifications WHERE user_id IN (0, ?) AND category = 'terms'", (uid,))
            terms_cnt = int((cur.fetchone() or {"c": 0})["c"] or 0)
            cur.execute("SELECT COUNT(*) AS c FROM mobile_user_notifications WHERE user_id IN (0, ?) AND category = 'balance'", (uid,))
            bal_cnt = int((cur.fetchone() or {"c": 0})["c"] or 0)
        except Exception:
            pass

        conn.close()
        return jsonify({
            "ok": True,
            "unread_count": unread_cnt,
            "counts": {
                "deal": deal_cnt,
                "terms": terms_cnt,
                "balance": bal_cnt
            },
            "notifications": rows
        }), 200


    @app.route("/api/mobile/notifications/agree-terms", methods=["POST"])
    def nexora_mobile_agree_terms_notification_api():
        data = request.get_json(silent=True) or {}
        conn = _get_direct_sqlite_conn()
        user = _resolve_authenticated_mobile_user(conn, data)
        uid = int(user["id"]) if user else 0
        uname = str(user.get("username") or "khach_mobile") if user else "khach_mobile"
        cur = conn.cursor()
        now_str = time.strftime("%Y-%m-%d %H:%M:%S")

        try:
            cur.execute("UPDATE mobile_user_notifications SET terms_agreed = 1, is_read = 1 WHERE category = 'terms' AND user_id IN (0, ?)", (uid,))
            if uid > 0:
                cur.execute("UPDATE users SET terms_accepted_version = 'V17-SOP01' WHERE id = ?", (uid,))
            cur.execute(
                """
                INSERT INTO security_audit_logs (user_id, username, event_type, detail, ip_addr, created_at)
                VALUES (?, ?, 'TERMS_ACCEPTED_V17', 'Đã đọc và đồng ý Điều khoản Bảo lãnh Escrow SOP-01 & Smart OTP V17', ?, ?)
                """,
                (uid, uname, str(request.remote_addr or "127.0.0.1"), now_str)
            )
            conn.commit()
        except Exception:
            pass

        conn.close()
        return jsonify({
            "ok": True,
            "terms_agreed": True,
            "version": "V17-SOP01",
            "accepted_at": now_str,
            "message": "[NEXORA SOP-01] Đã ghi nhận Xác Nhận Đồng Ý Điều Khoản & Chính Sách V17 vào SQLite!"
        }), 200
