# -*- coding: utf-8 -*-
"""
microservices/svc_engagement/routes.py
============================================================================
Bounded-Context Domain Routes for `svc_engagement` (Dedicated DB: SERVICE_DB_SPECS['svc_engagement']['db_filename']).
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


def register_svc_engagement_routes(app):
    @app.route("/api/settings/product-discount-mode", methods=["GET", "POST"])
    def set_product_discount_reward_mode():
        conn = _get_direct_sqlite_conn()
        _ensure_user_checkin_columns(conn)
        cur = conn.cursor()

        if request.method == "GET":
            uid = request.args.get("user_id", type=int) or 0
            cart_empty = (request.args.get("cart_empty") or "") == "1"
            st = _resolve_user_discount_reward_state(cur, uid, cart_empty_flag=cart_empty)
            conn.commit()
            conn.close()
            return jsonify({"ok": True, **st}), 200

        data = request.get_json(silent=True) or {}
        raw_uid = data.get("user_id")
        try:
            user_id = int(raw_uid) if raw_uid is not None and str(raw_uid).strip() != "" else 0
        except Exception:
            user_id = 0

        enabled = bool(data.get("enabled"))
        raw_pid = data.get("product_id")
        try:
            product_id = int(raw_pid) if (enabled and raw_pid is not None and str(raw_pid).strip() != "") else 0
        except Exception:
            product_id = 0

        product_name = str(data.get("product_name") or "").strip()
        if enabled and product_id > 0:
            cur.execute("SELECT id, name FROM products WHERE id = ? LIMIT 1", (product_id,))
            p_row = cur.fetchone()
            if not p_row:
                conn.close()
                return jsonify({"ok": False, "error": "Sản phẩm không tồn tại trên hệ thống!"}), 404
            product_name = dict(p_row).get("name") or product_name
        else:
            enabled = False
            product_id = 0

        if user_id > 0:
            cur.execute(
                "UPDATE users SET discount_reward_enabled = ?, discount_reward_product_id = ? WHERE id = ?",
                (1 if enabled else 0, product_id, user_id)
            )
            conn.commit()

        st = _resolve_user_discount_reward_state(cur, user_id, cart_empty_flag=not enabled)
        conn.close()

        msg = (
            f"🏷️ Đã đặt [{product_name}] làm sản phẩm mặc định để giảm giá! Phần thưởng Chuỗi Điểm Danh & Vòng Quay đã chuyển sang Chém Giá (10.000đ - 100.000đ)."
            if enabled else
            "🪙 Đã giữ nguyên chế độ phần thưởng Cộng Xu & Voucher tiêu chuẩn cho Chuỗi Điểm Danh và Vòng Quay!"
        )
        return jsonify({
            "ok": True,
            "discount_reward_enabled": enabled,
            "discount_product_id": product_id if enabled else None,
            "discount_product_name": product_name if enabled else "",
            "schedule": _build_streak_schedule_for_state(st),
            "message": msg
        }), 200


    @app.route("/api/settings/daily-checkin", methods=["GET", "POST"])
    @app.route("/api/minigame/daily-checkin", methods=["GET", "POST"])
    def handle_daily_checkin_streak_api():
        import datetime
        today_str = datetime.date.today().isoformat()
        yesterday_str = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        now_str = time.strftime("%Y-%m-%d %H:%M:%S")

        data = request.get_json(silent=True) or {}
        sess_uid = flask.session.get("user_id")
        raw_uid = data.get("user_id") if "user_id" in data else request.args.get("user_id")
        try:
            req_uid_int = int(raw_uid) if raw_uid is not None and str(raw_uid).strip() != "" else 0
        except Exception:
            req_uid_int = 0
        user_id = int(sess_uid) if (sess_uid and str(sess_uid).isdigit() and int(sess_uid) > 0) else (0 if request.method == "POST" else req_uid_int)

        cart_empty_flag = bool(data.get("cart_empty")) or ((request.args.get("cart_empty") or "") == "1")

        if user_id <= 0:
            if request.method == "POST":
                return jsonify({
                    "ok": False,
                    "authenticated": False,
                    "require_login": True,
                    "error": "🔒 Vui lòng đăng nhập tài khoản để thực hiện Điểm danh nhận thưởng!",
                    "message": "🔒 Vui lòng đăng nhập tài khoản để thực hiện Điểm danh nhận thưởng!"
                }), 401
            return jsonify({
                "ok": True,
                "authenticated": False,
                "require_login": True,
                "checked_in_today": False,
                "current_streak": 0,
                "streak_days": 0,
                "login_streak": 0,
                "display_days": 0,
                "next_cycle_day": 1,
                "next_day_to_claim": 1,
                "total_days": 0,
                "total_checkin_days": 0,
                "total_checkins": 0,
                "claimed_milestones": [],
                "coins": 0,
                "spins_left": 0,
                "discount_reward_enabled": False,
                "discount_product_id": None,
                "discount_product_name": "",
                "schedule": DAILY_CHECKIN_REWARDS_SCHEDULE
            }), 200

        conn = _get_direct_sqlite_conn()
        _ensure_user_checkin_columns(conn)
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE id = ? LIMIT 1", (user_id,))
        u_row = cur.fetchone()
        if not u_row:
            conn.close()
            return jsonify({
                "ok": False,
                "authenticated": False,
                "require_login": True,
                "error": "🔒 Không tìm thấy phiên tài khoản hợp lệ, vui lòng đăng nhập lại!"
            }), 401

        discount_state = _resolve_user_discount_reward_state(cur, user_id, cart_empty_flag=cart_empty_flag)
        active_schedule = DAILY_CHECKIN_REWARDS_SCHEDULE

        u_dict = dict(u_row)
        cur.execute("SELECT * FROM user_daily_checkins WHERE user_id = ? LIMIT 1", (user_id,))
        chk_row = cur.fetchone()

        last_date = str((chk_row["last_checkin_date"] if chk_row else "") or u_dict.get("last_checkin_date") or "").strip()[:10]
        raw_streak = max(
            int((chk_row["current_streak"] if chk_row else 0) or 0),
            int(u_dict.get("checkin_streak") or 0),
            int(u_dict.get("login_streak") or 0),
            int(u_dict.get("streak_days") or 0)
        )
        if not last_date:
            cur_streak = 0
            total_days = 0
        else:
            cur_streak = raw_streak
            total_days = max(
                int((chk_row["total_days"] if chk_row else 0) or 0),
                int(u_dict.get("total_checkin_days") or 0),
                int(u_dict.get("total_checkins") or 0),
                cur_streak
            )

        if request.method == "POST":
            is_admin_caller = str(u_dict.get("role") or "").strip().lower() == "admin"
            action = str(data.get("action") or "checkin").strip().lower()
            is_test_next_day = bool(data.get("force_next_day")) or action in ("test_next_day", "simulate_next_day")
            wants_bypass = is_test_next_day or bool(data.get("force_claim")) or bool(data.get("reset_streak")) or action == "reset"
            if wants_bypass and not is_admin_caller:
                conn.close()
                return jsonify({
                    "ok": False,
                    "forbidden": True,
                    "error": "🛡️ Chống gian lận: Mỗi tài khoản chỉ được điểm danh nhận thưởng 1 lần/ngày!"
                }), 403

            if data.get("reset_streak") or action == "reset":
                for col_r in ("checkin_streak = 0", "login_streak = 0", "streak_days = 0", "total_checkin_days = 0", "total_checkins = 0", "last_checkin_date = ''"):
                    try:
                        cur.execute(f"UPDATE users SET {col_r} WHERE id = ?", (user_id,))
                    except Exception:
                        pass
                cur.execute(
                    """
                    INSERT OR REPLACE INTO user_daily_checkins (user_id, current_streak, total_days, last_checkin_date, claimed_milestones_json, updated_at)
                    VALUES (?, 0, 0, '', '[]', ?)
                    """,
                    (user_id, now_str)
                )
                conn.commit()
                conn.close()
                return jsonify({
                    "ok": True,
                    "authenticated": True,
                    "checked_in_today": False,
                    "current_streak": 0,
                    "streak_days": 0,
                    "login_streak": 0,
                    "display_days": 0,
                    "next_cycle_day": 1,
                    "next_day_to_claim": 1,
                    "total_days": 0,
                    "total_checkin_days": 0,
                    "total_checkins": 0,
                    "claimed_milestones": [],
                    "reward_coins_added": 0,
                    "new_coins_balance": float(u_dict.get("coins") or 0),
                    "schedule": active_schedule,
                    **discount_state,
                    "message": "🔄 Đã đặt lại chuỗi điểm danh của bạn về 0 Ngày!"
                }), 200

            if last_date == today_str and not is_test_next_day and not data.get("force_claim"):
                claimed_list = list(range(1, ((max(1, cur_streak) - 1) % 7) + 2))
                conn.close()
                return jsonify({
                    "ok": False,
                    "authenticated": True,
                    "already_checked_in": True,
                    "checked_in_today": True,
                    "current_streak": max(1, cur_streak),
                    "streak_days": max(1, cur_streak),
                    "login_streak": max(1, cur_streak),
                    "display_days": max(1, cur_streak),
                    "next_cycle_day": ((max(1, cur_streak) - 1) % 7) + 1,
                    "next_day_to_claim": (max(1, cur_streak) % 7) + 1,
                    "total_days": max(1, total_days),
                    "total_checkin_days": max(1, total_days),
                    "total_checkins": max(1, total_days),
                    "claimed_milestones": claimed_list,
                    "reward_coins_added": 0,
                    "new_coins_balance": float(u_dict.get("coins") or 0),
                    "coins": float(u_dict.get("coins") or 0),
                    "spins_left": int(u_dict.get("spins_left") or 0),
                    "schedule": active_schedule,
                    **discount_state,
                    "message": f"✅ Hôm nay bạn đã điểm danh nhận thưởng rồi (Chuỗi hiện tại: 🔥 {max(1, cur_streak)} Ngày)!"
                }), 200

            if is_test_next_day:
                new_streak = (cur_streak % 7) + 1 if cur_streak > 0 else 1
            else:
                new_streak = ((cur_streak % 7) + 1) if (last_date == yesterday_str and cur_streak > 0) else 1

            cycle_day_index = ((new_streak - 1) % 7)
            reward_cfg = active_schedule[cycle_day_index]
            reward_coins = int(reward_cfg.get("coins") or 5000)
            reward_spins = int(reward_cfg.get("spins") or 0)
            granted_voucher_code = ""

            # Mốc Ngày 7: Tự động tặng Siêu Voucher STREAK7VIP Giảm 100.000đ vào Ví Voucher
            if cycle_day_index == 6:
                granted_voucher_code = "STREAK7VIP"
                try:
                    cur.execute(
                        """
                        INSERT OR IGNORE INTO vouchers (code, title, discount_type, discount_value, min_order_value, max_uses, used_count, is_active)
                        VALUES ('STREAK7VIP', 'Siêu Voucher Chuỗi 7 Ngày Điểm Danh (-100.000đ)', 'fixed', 100000, 300000, 9999, 0, 1)
                        """
                    )
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS user_vouchers (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            user_id INTEGER,
                            voucher_code TEXT,
                            is_used INTEGER DEFAULT 0,
                            claimed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                        """
                    )
                    cur.execute(
                        "INSERT INTO user_vouchers (user_id, voucher_code, is_used) VALUES (?, 'STREAK7VIP', 0)",
                        (user_id,)
                    )
                except Exception:
                    pass

            new_coins = float(u_dict.get("coins") or 0) + reward_coins
            new_wallet = float(u_dict.get("wallet_balance") or 0)
            new_bank = float(u_dict.get("bank_balance") or 0)
            new_spins = int(u_dict.get("spins_left") or 0) + reward_spins
            new_total_days = total_days + 1
            claimed_milestones = list(range(1, new_streak + 1))

            cur.execute(
                """
                UPDATE users
                SET coins = ?, wallet_balance = ?, bank_balance = ?, spins_left = ?,
                    checkin_streak = ?, login_streak = ?, last_checkin_date = ?,
                    total_checkin_days = ?, total_checkins = ?
                WHERE id = ?
                """,
                (new_coins, new_wallet, new_bank, new_spins, new_streak, new_streak, today_str, new_total_days, new_total_days, user_id)
            )
            try:
                cur.execute("UPDATE users SET streak_days = ? WHERE id = ?", (new_streak, user_id))
            except Exception:
                pass
            try:
                cur.execute("SELECT balance FROM user_bank_wallets WHERE user_id = ?", (user_id,))
                wb_row = cur.fetchone()
                if wb_row:
                    cur.execute("UPDATE user_bank_wallets SET balance = ? WHERE user_id = ?", (float(wb_row["balance"] or 0) + reward_coins, user_id))
            except Exception:
                pass
            try:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS bank_transactions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        tx_type TEXT,
                        amount REAL,
                        description TEXT,
                        created_at TEXT
                    )
                    """
                )
                cur.execute(
                    "INSERT INTO bank_transactions (user_id, tx_type, amount, description, created_at) VALUES (?, 'DAILY_CHECKIN_REWARD', ?, ?, ?)",
                    (user_id, float(reward_coins), f"Thưởng Điểm danh Ngày {new_streak}/7 (+{reward_coins:,} Xu)", now_str)
                )
            except Exception:
                pass

            cur.execute(
                """
                INSERT OR REPLACE INTO user_daily_checkins (user_id, current_streak, total_days, last_checkin_date, claimed_milestones_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_id, new_streak, new_total_days, today_str, json.dumps(claimed_milestones), now_str)
            )

            conn.commit()
            cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            updated_u = dict(cur.fetchone())
            updated_u.pop("password", None)
            updated_u.pop("password_hash", None)
            conn.close()

            spin_msg = f" & +{reward_spins} Lượt Quay" if reward_spins > 0 else ""
            vip_msg = " & Siêu Voucher STREAK7VIP (-100.000đ)" if granted_voucher_code else ""
            msg_out = f"🎉 Điểm danh Ngày {new_streak} thành công! Bạn nhận được +{reward_coins:,} Xu{spin_msg}{vip_msg} vào Ví Nexora Pay!"

            return jsonify({
                "ok": True,
                "authenticated": True,
                "checked_in_today": True,
                "current_streak": new_streak,
                "streak_days": new_streak,
                "login_streak": new_streak,
                "display_days": new_streak,
                "cycle_day": cycle_day_index + 1,
                "next_cycle_day": ((new_streak - 1) % 7) + 1,
                "next_day_to_claim": (new_streak % 7) + 1,
                "total_days": new_total_days,
                "total_checkin_days": new_total_days,
                "total_checkins": new_total_days,
                "claimed_milestones": claimed_milestones,
                "reward_coins": reward_coins,
                "reward_coins_added": reward_coins,
                "new_coins_balance": new_coins,
                "reward_spins": reward_spins,
                "reward_voucher": granted_voucher_code,
                "coins": new_coins,
                "spins_left": new_spins,
                "user": updated_u,
                "schedule": active_schedule,
                **discount_state,
                "message": msg_out
            }), 200

        checked_today = (last_date == today_str)
        effective_streak = cur_streak if (checked_today or last_date == yesterday_str) else 0
        next_cycle_day = ((effective_streak - 1) % 7) + 1 if checked_today else ((effective_streak % 7) + 1)
        claimed_milestones = list(range(1, effective_streak + 1)) if effective_streak > 0 else []

        conn.commit()
        conn.close()
        return jsonify({
            "ok": True,
            "authenticated": True,
            "checked_in_today": checked_today,
            "current_streak": effective_streak,
            "streak_days": effective_streak,
            "login_streak": effective_streak,
            "display_days": effective_streak,
            "next_cycle_day": next_cycle_day,
            "next_day_to_claim": next_cycle_day,
            "total_days": total_days,
            "total_checkin_days": total_days,
            "total_checkins": total_days,
            "claimed_milestones": claimed_milestones,
            "reward_coins_added": 0,
            "new_coins_balance": float(u_dict.get("coins") or 0),
            "coins": float(u_dict.get("coins") or 0),
            "spins_left": int(u_dict.get("spins_left") or 0),
            "schedule": active_schedule,
            **discount_state
        }), 200


    for _r_chk in list(app.url_map.iter_rules()):
        if _r_chk.rule in ("/api/settings/daily-checkin", "/api/minigame/daily-checkin"):
            app.view_functions[_r_chk.endpoint] = handle_daily_checkin_streak_api


    @app.route("/services/vouchers/vouchers.html", methods=["GET"])
    def _alias_vouchers_page():
        target = os.path.join(BASE_DIR, "services", "vouchers_deals", "vouchers.html")
        if os.path.isfile(target):
            return send_file(target, mimetype="text/html")
        return _render_root_error_page(404)


    @app.route("/api/auctions/list", methods=["GET"])
    def list_live_dual_auctions_api():
        conn = _get_direct_sqlite_conn()
        _ensure_stage4_auctions_and_reflex_schema(conn)
        cur = conn.cursor()
        cur.execute("SELECT * FROM auctions ORDER BY id ASC")
        rows = cur.fetchall()
        auctions_out = [_compute_live_auction_dict(conn, r) for r in rows]

        cur.execute("SELECT * FROM reflex_arena_scores ORDER BY hits DESC, avg_reflex_ms ASC LIMIT 8")
        leaderboard = [dict(r) for r in cur.fetchall()]
        conn.close()

        return jsonify({
            "ok": True,
            "auctions": auctions_out,
            "standard_auctions": [x for x in auctions_out if x.get("auction_type") == "standard"],
            "dutch_auctions": [x for x in auctions_out if x.get("auction_type") == "dutch"],
            "reflex_leaderboard": leaderboard,
            "server_ts": time.time()
        }), 200


    @app.route("/api/auctions/bid", methods=["POST"])
    def place_standard_escrow_auction_bid_api():
        """
        Chế độ 1 — Đấu Giá Ký Quỹ Chống Cướp Phút Chót (standard):
        - Kiểm tra bước giá min_step_price
        - Tạm khóa 10% tiền cọc từ Ví NVIDIA Pay (ESCROW_DEPOSIT)
        - Tự động hoàn trả 100% tiền cọc ngay lập tức (is_refunded = 1) cho người bị vượt giá trước đó
        - Nếu đặt giá khi thời gian còn < 10 giây (hoặc simulate_last_10s = True), tự động cộng thêm +30 giây (Anti-Sniping 30s)
        """
        data = request.get_json(silent=True) or {}
        aid = int(data.get("auction_id") or 1)
        simulate_snipe = bool(data.get("simulate_last_10s") or data.get("simulate_anti_snipe"))

        sess_uid = flask.session.get("user_id")
        if not sess_uid:
            return jsonify({
                "ok": False,
                "require_login": True,
                "error": "🔒 Vui lòng đăng nhập tài khoản trước khi đặt giá ký quỹ 10% trên Sàn Đấu Giá!"
            }), 401

        conn = _get_direct_sqlite_conn()
        _ensure_stage4_auctions_and_reflex_schema(conn)
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE id = ? LIMIT 1", (int(sess_uid),))
        u_bid_row = cur.fetchone()
        if not u_bid_row:
            conn.close()
            return jsonify({"ok": False, "require_login": True, "error": "Phiên đăng nhập không hợp lệ!"}), 401
        bidder = dict(u_bid_row)
        bidder_id = int(bidder["id"])
        bidder_display = str(bidder.get("full_name") or bidder.get("username") or f"Thành viên #{bidder_id}")

        cur.execute("SELECT * FROM auctions WHERE id = ?", (aid,))
        auc_row = cur.fetchone()
        if not auc_row:
            conn.close()
            return jsonify({"ok": False, "error": "Không tìm thấy phiên đấu giá này!"}), 404

        auc = _compute_live_auction_dict(conn, auc_row)
        if auc.get("status") != "ACTIVE":
            cur.execute("UPDATE auctions SET status = 'ACTIVE', end_time = ? WHERE id = ?", (time.time() + 1800, aid))
            conn.commit()
            cur.execute("SELECT * FROM auctions WHERE id = ?", (aid,))
            auc = _compute_live_auction_dict(conn, cur.fetchone())

        # Anti-shill-bidding: prevent bidding against yourself when you are ALREADY leading!
        if int(auc.get("highest_bidder_id") or 0) == bidder_id and str(bidder.get("role") or "").lower() != "admin":
            conn.close()
            return jsonify({
                "ok": False,
                "error": "🛡️ Chống đẩy giá ảo: Bạn đang là người dẫn đầu phiên đấu giá này, không thể tự đặt giá đè lên chính mình!"
            }), 400

        cur_price = float(auc["current_price"])
        min_step = float(auc.get("min_step_price") or 200000)
        min_valid_bid = cur_price + min_step

        try:
            req_bid = float(data.get("bid_amount") or min_valid_bid)
        except Exception:
            conn.close()
            return jsonify({"ok": False, "error": "Số tiền đặt giá không hợp lệ!"}), 400
        if req_bid != req_bid or req_bid < min_valid_bid:
            conn.close()
            return jsonify({
                "ok": False,
                "error": f"Giá đặt ({int(req_bid) if req_bid == req_bid else 0:,} ₫) phải cao hơn giá hiện tại tối thiểu 1 bước giá ({int(min_valid_bid):,} ₫)!"
            }), 400
        max_sane_bid = max(cur_price * 5.0, cur_price + 200000000.0)
        if req_bid > max_sane_bid:
            conn.close()
            return jsonify({
                "ok": False,
                "error": f"🛡️ Chống phá giá đấu giá: Mức đặt giá vượt quá giới hạn hợp lý ({int(max_sane_bid):,} ₫)!"
            }), 400

        dep_pct = float(auc.get("escrow_deposit_pct") or 10.0)
        deposit_required = round((req_bid * dep_pct) / 100.0, 0)

        # Check REAL wallet/bank balance (ZERO free-money minting!)
        cur.execute("SELECT bank_balance, wallet_balance FROM users WHERE id = ?", (bidder_id,))
        u_bal_r = cur.fetchone()
        cur_bal = max(float((u_bal_r["bank_balance"] if u_bal_r else 0) or 0), float((u_bal_r["wallet_balance"] if u_bal_r else 0) or 0))
        if cur_bal < deposit_required:
            conn.close()
            return jsonify({
                "ok": False,
                "error": f"Số dư Ví Nexora Pay ({int(cur_bal):,} ₫) chưa đủ để tạm khóa cọc 10% ({int(deposit_required):,} ₫). Vui lòng nạp thêm vào Ví!"
            }), 400

        # 1. Hoàn trả 100% tiền cọc cho người đặt giá cao nhất trước đó (trong cùng 1 transaction nguyên tử)
        cur.execute("SELECT * FROM auction_bids WHERE auction_id = ? AND is_refunded = 0", (aid,))
        prev_active_bids = [dict(r) for r in cur.fetchall()]
        refunded_previous_bidders = []
        for pb in prev_active_bids:
            prev_uid = int(pb["bidder_id"] or 0)
            prev_dep = float(pb["deposit_locked"] or 0)
            if prev_uid > 0 and prev_dep > 0:
                cur.execute(
                    "UPDATE users SET bank_balance = COALESCE(bank_balance, 0) + ?, wallet_balance = COALESCE(wallet_balance, 0) + ? WHERE id = ?",
                    (prev_dep, prev_dep, prev_uid)
                )
            cur.execute("UPDATE auction_bids SET is_refunded = 1 WHERE id = ?", (int(pb["id"]),))
            refunded_previous_bidders.append({
                "bidder_name": pb["bidder_name"],
                "refunded_deposit": prev_dep
            })

        # 2. Tạm khóa 10% tiền cọc thực từ Ví NVIDIA Pay của người đặt giá mới
        new_bal = max(0.0, cur_bal - deposit_required)
        cur.execute(
            "UPDATE users SET bank_balance = ?, wallet_balance = ? WHERE id = ?",
            (new_bal, new_bal, bidder_id)
        )

        # 3. Kiểm tra cơ chế Anti-Sniping 30s (Nếu còn < 10 giây cuối hoặc bấm nút Giả lập Phút chót)
        now_ts = time.time()
        end_ts = float(auc.get("end_time") or (now_ts + 600))
        if simulate_snipe:
            end_ts = now_ts + 6.0

        rem_before = end_ts - now_ts
        snipe_window = int(auc.get("anti_snipe_window_sec") or 10)
        snipe_extend = int(auc.get("anti_snipe_extend_sec") or 30)
        anti_sniping_extended = False
        new_end_ts = end_ts
        new_ext_count = int(auc.get("anti_snipe_extensions") or 0)

        if rem_before <= snipe_window:
            anti_sniping_extended = True
            new_end_ts = max(now_ts, end_ts) + snipe_extend
            new_ext_count += 1

        now_str = time.strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            """
            INSERT INTO auction_bids (
                auction_id, bidder_id, bidder_name, bid_amount, deposit_locked, is_refunded, anti_snipe_triggered, bid_time
            ) VALUES (?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (aid, bidder_id, bidder_display, req_bid, deposit_required, 1 if anti_sniping_extended else 0, now_str)
        )

        exact_cnt = int(cur.execute("SELECT COUNT(*) FROM auction_bids WHERE auction_id = ?", (aid,)).fetchone()[0] or 1)
        cur.execute(
            """
            UPDATE auctions
            SET current_price = ?,
                highest_bidder_id = ?,
                highest_bidder_name = ?,
                total_bids = ?,
                end_time = ?,
                anti_snipe_extensions = ?
            WHERE id = ?
            """,
            (req_bid, bidder_id, bidder_display, exact_cnt, new_end_ts, new_ext_count, aid)
        )
        try:
            cur.execute(
                "INSERT INTO platform_fund_ledger (event_type, amount, detail, actor_username, created_at) VALUES ('AUCTION_FEE_INFLOW', ?, ?, ?, ?)",
                (round((req_bid - cur_price) * 0.08), f"Phí đấu giá phiên #{aid} từ {bidder_display}", bidder_display, now_str),
            )
        except Exception:
            pass
        conn.commit()

        cur.execute("SELECT * FROM auctions WHERE id = ?", (aid,))
        updated_auc = _compute_live_auction_dict(conn, cur.fetchone())
        conn.close()

        snipe_msg = f" 🛡️ [ANTI-SNIPING KÍCH HOẠT: Đã tự động cộng thêm +{snipe_extend} giây vì đặt giá trong {snipe_window}s cuối!]" if anti_sniping_extended else ""
        refund_msg = f" (Đã tự động hoàn trả 100% cọc cho {refunded_previous_bidders[0]['bidder_name']})" if refunded_previous_bidders else ""

        return jsonify({
            "ok": True,
            "auction": updated_auc,
            "bid_amount": req_bid,
            "deposit_locked": deposit_required,
            "new_wallet_balance": new_bal,
            "refunded_previous_bidders": refunded_previous_bidders,
            "anti_sniping_extended": anti_sniping_extended,
            "added_seconds": snipe_extend if anti_sniping_extended else 0,
            "message": f"🔨 Đặt giá {int(req_bid):,} ₫ thành công (Tạm khóa cọc 10%: {int(deposit_required):,} ₫){refund_msg}!{snipe_msg}"
        }), 200


    @app.route("/api/auctions/dutch-claim", methods=["POST"])
    @app.route("/api/auctions/dutch-buy", methods=["POST"])
    def claim_dutch_flash_auction_api():
        """
        Chế độ 2 — Đấu Giá Ngược Giảm Giá Từng Giây (dutch):
        Người đầu tiên bấm chốt sẽ thắng ngay ở mức giá hiện tại và tự động khởi tạo
        phiên Thanh toán QR 2 bước (cho phép tự trả hoặc copy link nhờ người khác chuyển khoản hộ).
        """
        data = request.get_json(silent=True) or {}
        aid = int(data.get("auction_id") or 4)
        raw_user = data.get("buyer_username") or data.get("user_id") or data.get("username") or "khach_hang_vip"

        conn = _get_direct_sqlite_conn()
        _ensure_stage2_qr_and_logistics_schema(conn)
        _ensure_stage4_auctions_and_reflex_schema(conn)
        cur = conn.cursor()

        cur.execute("SELECT * FROM auctions WHERE id = ?", (aid,))
        auc_row = cur.fetchone()
        if not auc_row:
            cur.execute("SELECT * FROM auctions WHERE auction_type = 'dutch' ORDER BY id ASC LIMIT 1")
            auc_row = cur.fetchone()
            aid = int(auc_row["id"])

        auc = _compute_live_auction_dict(conn, auc_row)
        win_price = float(data.get("claimed_price") or auc["current_price"] or auc["start_price"])
        buyer = _resolve_bidder_user(conn, raw_user)
        buyer_id = int(buyer["id"])
        buyer_name = str(buyer.get("full_name") or buyer.get("username") or raw_user)

        # Tạo đơn hàng ở trạng thái AWAITING_PAYMENT và phiên QR 2 bước
        cur.execute(
            """
            INSERT INTO orders (
                buyer_id, customer_name, phone, shipping_address, payment_method,
                subtotal_amount, voucher_code, voucher_discount, xu_used, total_amount,
                transfer_confirmed, status, escrow_status, logistics_stage
            ) VALUES (?, ?, '0988123456', 'TP. Hồ Chí Minh (Đơn Thắng Đấu Giá Ngược)', 'bank_transfer', ?, 'DUTCH_AUCTION', 0, 0, ?, 0, 'awaiting_payment', 'awaiting_payment', 'AWAITING_PAYMENT')
            """,
            (buyer_id, buyer_name, win_price, win_price)
        )
        order_id = int(cur.lastrowid)
        tracking_code = f"NVX-{order_id}"
        pay_token = f"NVXPAY-AUC{aid}-{order_id}-{random.randint(100, 999)}"
        cur.execute("UPDATE orders SET tracking_code = ?, pay_token = ? WHERE id = ?", (tracking_code, pay_token, order_id))

        prod_id = int(auc.get("product_id") or 1)
        seller_id = int(auc.get("seller_id") or 2)
        title_str = f"[Thắng Đấu Giá Ngược] {auc['title']}"
        cur.execute(
            """
            INSERT INTO order_items (order_id, product_id, seller_id, quantity, unit_price, product_name_snapshot, warranty_snapshot)
            VALUES (?, ?, ?, 1, ?, ?, 'Bảo hành 36 tháng chính hãng SOP-01 (Đấu giá Nexora)')
            """,
            (order_id, prod_id, seller_id, win_price, title_str)
        )

        items_list = [{
            "product_id": prod_id,
            "name": title_str,
            "quantity": 1,
            "price": win_price,
            "subtotal": win_price
        }]
        cur.execute(
            """
            INSERT OR REPLACE INTO qr_payment_sessions (
                qr_token, pay_token, user_id, buyer_id, buyer_name, customer_phone, shipping_address,
                order_id, amount, recipient_name, recipient_acc, description, items_summary_json,
                status, payer_id, payer_name, payer_message, is_paid_on_behalf, tx_code, paid_at, confirmed_at, created_at
            ) VALUES (?, ?, ?, ?, ?, '0988123456', 'TP. Hồ Chí Minh', ?, ?, 'QUỸ BẢO LÃNH ESCROW NEXORA MALL', '998877668888', ?, ?, 'AWAITING_PAYMENT', 0, '', '', 0, '', '', '', ?)
            """,
            (
                pay_token, pay_token, buyer_id, buyer_id, buyer_name,
                f"#NVD-{order_id}", win_price,
                f"Thanh toán Thắng Đấu Giá Ngược #{aid} ({auc['title'][:36]})",
                json.dumps(items_list, ensure_ascii=False),
                time.time()
            )
        )

        now_str = time.strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            """
            INSERT INTO auction_bids (auction_id, bidder_id, bidder_name, bid_amount, deposit_locked, is_refunded, anti_snipe_triggered, bid_time)
            VALUES (?, ?, ?, ?, 0, 0, 0, ?)
            """,
            (aid, buyer_id, buyer_name, win_price, now_str)
        )

        # Giữ phiên ở trạng thái ACTIVE với chu kỳ mới hoặc lưu người thắng gần nhất để nhiều người có thể test liên tiếp
        cur.execute(
            """
            UPDATE auctions
            SET current_price = ?,
                highest_bidder_id = ?,
                highest_bidder_name = ?,
                total_bids = COALESCE(total_bids, 0) + 1,
                winner_order_id = ?,
                winner_pay_token = ?,
                start_time = ?
            WHERE id = ?
            """,
            (win_price, buyer_id, buyer_name, order_id, pay_token, time.time(), aid)
        )
        conn.commit()

        cur.execute("SELECT * FROM auctions WHERE id = ?", (aid,))
        updated_auc = _compute_live_auction_dict(conn, cur.fetchone())
        conn.close()

        inspect_url = f"/services/cart_checkout/bank.html?pay_token={pay_token}&order_id={order_id}"
        share_behalf_url = f"/services/cart_checkout/bank.html?pay_token={pay_token}&order_id={order_id}&mode=behalf"

        return jsonify({
            "ok": True,
            "auction": updated_auc,
            "won_price": win_price,
            "order_id": order_id,
            "order_code": f"#NVD-{order_id}",
            "tracking_code": tracking_code,
            "pay_token": pay_token,
            "inspect_url": inspect_url,
            "share_behalf_url": share_behalf_url,
            "message": f"⚡ CHỐT GIÁ THÀNH CÔNG ở mức {int(win_price):,} ₫! Đã khởi tạo Hóa đơn QR #NVD-{order_id} (Bạn có thể tự thanh toán hoặc copy link nhờ người thân chuyển khoản hộ)."
        }), 200


    @app.route("/api/minigame/reflex-arena/claim", methods=["POST"])
    def claim_esport_reflex_arena_reward_api():
        """
        Trò chơi hằng ngày: Đấu Trường Phản Xạ Tâm Ngắm Esport 30s (Aim Reflex Arena).
        Đo tốc độ phản xạ ms và thưởng Xu (chống farm Xu / tiền mặt vô hạn).
        """
        sess_uid = flask.session.get("user_id")
        if not sess_uid:
            return jsonify({"ok": False, "require_login": True, "error": "🔒 Vui lòng đăng nhập để nhận thưởng Đấu Trường Phản Xạ!"}), 401

        data = request.get_json(silent=True) or {}
        hits = max(1, min(45, int(data.get("hits") or 12)))
        avg_ms = max(120, min(2000, int(data.get("avg_reflex_ms") or 260)))

        conn = _get_direct_sqlite_conn()
        _ensure_stage4_auctions_and_reflex_schema(conn)
        cur = conn.cursor()

        u_r = cur.execute("SELECT * FROM users WHERE id = ? LIMIT 1", (int(sess_uid),)).fetchone()
        if not u_r:
            conn.close()
            return jsonify({"ok": False, "require_login": True, "error": "Phiên tài khoản không hợp lệ!"}), 401
        user = dict(u_r)
        uid = int(user["id"])
        uname = str(user.get("full_name") or user.get("username") or f"User #{uid}")

        # Anti-farm: max 3 rewarded games per day per user
        today_prefix = time.strftime("%Y-%m-%d")
        played_today = int(cur.execute(
            "SELECT COUNT(*) FROM reflex_arena_scores WHERE username = ? AND created_at LIKE ?",
            (uname, f"{today_prefix}%"),
        ).fetchone()[0] or 0)
        if played_today >= 3 and str(user.get("role") or "").lower() != "admin":
            conn.close()
            return jsonify({
                "ok": False,
                "rate_limited": True,
                "error": "🛡️ Chống farm Xu: Bạn đã nhận tối đa 3 lượt thưởng Đấu Trường Phản Xạ hôm nay. Hãy quay lại vào ngày mai!"
            }), 429

        reward_coins = min(25000, 5000 + hits * 450)
        free_ticket = 1 if hits >= 10 else 0
        rank_tier = "👑 Bậc Thầy Phản Xạ Esport (Radiant)" if avg_ms <= 230 else ("🔥 Xạ Thủ Cao Cấp (Immortal)" if avg_ms <= 320 else "⚡ Chiến Binh Tốc Độ")

        # Award ONLY Xu coins (NEVER free-mint bank_balance cash!)
        cur.execute("UPDATE users SET coins = COALESCE(coins, 0) + ? WHERE id = ?", (reward_coins, uid))
        now_str = time.strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            """
            INSERT INTO reflex_arena_scores (username, hits, avg_reflex_ms, reward_coins, free_deposit_ticket, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (uname, hits, avg_ms, reward_coins, free_ticket, now_str)
        )
        conn.commit()

        cur.execute("SELECT coins, bank_balance FROM users WHERE id = ?", (uid,))
        u_after = cur.fetchone()
        new_coins = int((u_after["coins"] if u_after else reward_coins) or reward_coins)

        cur.execute("SELECT * FROM reflex_arena_scores ORDER BY hits DESC, avg_reflex_ms ASC LIMIT 8")
        leaderboard = [dict(r) for r in cur.fetchall()]
        conn.close()

        return jsonify({
            "ok": True,
            "hits": hits,
            "avg_reflex_ms": avg_ms,
            "rank_tier": rank_tier,
            "reward_coins": reward_coins,
            "free_deposit_ticket": free_ticket,
            "new_coins_balance": new_coins,
            "leaderboard": leaderboard,
            "message": f"🎯 Đạt {hits} mục tiêu (Phản xạ TB: {avg_ms} ms — {rank_tier})! Nhận ngay +{reward_coins:,} Xu NVIDIA Pay & +{free_ticket} Vé Miễn Phí Cọc Đấu Giá!"
        }), 200


    @app.route("/api/rfq/requests", methods=["GET", "POST"])
    @app.route("/api/rfq/list", methods=["GET"])
    @app.route("/api/rfq/create", methods=["POST"])
    def handle_reverse_rfq_requests_api():
        conn = _get_direct_sqlite_conn()
        _ensure_stage5_rfq_and_blockchain_schema(conn)
        cur = conn.cursor()

        if request.method == "GET":
            reqs = _build_rfq_requests_list_payload(conn)
            conn.close()
            return jsonify({
                "ok": True,
                "requests": reqs,
                "total": len(reqs)
            }), 200

        data = request.get_json(silent=True) or {}
        raw_u = data.get("buyer_username") or data.get("username") or data.get("user_id") or "khach_hang_vip"
        buyer = _resolve_bidder_user(conn, raw_u)
        buyer_id = int(buyer["id"])
        buyer_uname = str(buyer.get("username") or raw_u)
        buyer_name = str(data.get("buyer_name") or buyer.get("full_name") or buyer_uname)

        title = str(data.get("title") or "Cần tìm Cấu hình PC / Linh kiện Công nghệ Chính hãng").strip()
        cat = str(data.get("category") or "gpu").strip().lower()
        max_budget = max(500000.0, float(data.get("max_budget") or 30000000.0))
        qty = max(1, int(data.get("qty") or 1))
        specs_note = str(data.get("specs_note") or "Yêu cầu hàng chính hãng mới 100%, bảo hành 36 tháng SOP-01, giao nhanh NVX 2H.").strip()
        now_s = time.strftime("%Y-%m-%d %H:%M:%S")

        cur.execute(
            """
            INSERT INTO rfq_requests (
                buyer_id, buyer_username, buyer_name, title, category, max_budget, qty, specs_note, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'OPEN', ?)
            """,
            (buyer_id, buyer_uname, buyer_name, title, cat, max_budget, qty, specs_note, now_s)
        )
        new_rfq_id = int(cur.lastrowid)
        conn.commit()

        reqs = _build_rfq_requests_list_payload(conn)
        created_req = next((x for x in reqs if int(x["id"]) == new_rfq_id), reqs[0] if reqs else {"id": new_rfq_id})
        conn.close()

        return jsonify({
            "ok": True,
            "request": created_req,
            "requests": reqs,
            "message": f"📋 Đã đăng yêu cầu thầu ngược #{new_rfq_id} [{title}] với ngân sách tối đa {int(max_budget):,} ₫! 24 Gian hàng Flagship đã nhận được tín hiệu mời chào giá."
        }), 200


    @app.route("/api/rfq/submit-offer", methods=["POST"])
    @app.route("/api/rfq/submit-quote", methods=["POST"])
    def submit_seller_rfq_competitive_offer_api():
        """
        Gian hàng gửi báo giá cạnh tranh thấp hơn ngân sách hoặc bấm nút
        [⚡ Giả Lập 3 Gian Hàng Flagship Chào Giá Tức Thì (Demo)].
        """
        data = request.get_json(silent=True) or {}
        rfq_id = int(data.get("rfq_id") or 0)
        sim_3_stores = bool(data.get("simulate_3_flagship_stores") or data.get("simulate_stores"))

        conn = _get_direct_sqlite_conn()
        _ensure_stage5_rfq_and_blockchain_schema(conn)
        cur = conn.cursor()

        if rfq_id <= 0:
            cur.execute("SELECT id FROM rfq_requests ORDER BY id DESC LIMIT 1")
            r_last = cur.fetchone()
            rfq_id = int(r_last["id"]) if r_last else 1

        cur.execute("SELECT * FROM rfq_requests WHERE id = ?", (rfq_id,))
        rfq_row = cur.fetchone()
        if not rfq_row:
            conn.close()
            return jsonify({"ok": False, "error": "Không tìm thấy yêu cầu đấu thầu ngược này!"}), 404

        rfq = dict(rfq_row)
        budget = float(rfq.get("max_budget") or 30000000.0)
        now_s = time.strftime("%Y-%m-%d %H:%M:%S")

        if sim_3_stores:
            flagship_candidates = [
                (
                    2, "ASUS ROG Official Flagship Mall",
                    round((budget * 0.92) / 10000.0) * 10000.0,
                    "Bảo hành 36 tháng 1 đổi 1 chính hãng ASUS VN (SOP-01)",
                    "Giao Hỏa Tốc NVX 2H Miễn Phí",
                    "Tặng Giá đỡ VGA ROG + Voucher 300K"
                ),
                (
                    3, "MSI Gaming Vietnam Official",
                    round((budget * 0.89) / 10000.0) * 10000.0,
                    "Bảo hành 36 tháng chính hãng + Hỗ trợ kỹ thuật tận nơi",
                    "Giao Hỏa Tốc NVX 2H",
                    "Tặng Tai nghe Gaming MSI + Keo tản nhiệt"
                ),
                (
                    4, "GIGABYTE AORUS Flagship Store",
                    round((budget * 0.86) / 10000.0) * 10000.0,
                    "Bảo hành 36 tháng AORUS Care + Bảo vệ Quỹ Escrow 100%",
                    "Giao Hỏa Tốc NVX 2H",
                    "Giảm trực tiếp 14% so với ngân sách + Tặng Chuột AORUS"
                )
            ]
            for sid, sname, qprice, warr, sla, gift in flagship_candidates:
                cur.execute(
                    """
                    INSERT INTO rfq_quotes (
                        rfq_id, seller_id, seller_store_name, quoted_price, warranty_commitment, delivery_sla, gift_bonus, is_accepted, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
                    """,
                    (rfq_id, sid, sname, qprice, warr, sla, gift, now_s)
                )
            msg = f"⚡ 3 Gian hàng Flagship (ASUS ROG, MSI, GIGABYTE AORUS) vừa gửi báo giá cạnh tranh giảm sâu tới -14% cho yêu cầu #{rfq_id}!"
        else:
            sid = int(data.get("seller_id") or 2)
            sname = str(data.get("seller_store_name") or "ASUS ROG Official Flagship Mall").strip()
            raw_qprice = float(data.get("quoted_price") or round(budget * 0.90, 0))
            warr = str(data.get("warranty_commitment") or "Bảo hành chính hãng 36 tháng 1 đổi 1 SOP-01").strip()
            sla = str(data.get("delivery_sla") or "Giao Hỏa Tốc NVX 2H").strip()
            gift = str(data.get("gift_bonus") or "Tặng quà chính hãng & Freeship NVX").strip()
            cur.execute(
                """
                INSERT INTO rfq_quotes (
                    rfq_id, seller_id, seller_store_name, quoted_price, warranty_commitment, delivery_sla, gift_bonus, is_accepted, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (rfq_id, sid, sname, raw_qprice, warr, sla, gift, now_s)
            )
            msg = f"✅ Gian hàng [{sname}] đã gửi báo giá {int(raw_qprice):,} ₫ cho yêu cầu #{rfq_id}!"

        conn.commit()
        cur.execute("SELECT * FROM rfq_quotes WHERE rfq_id = ? ORDER BY quoted_price ASC, id ASC", (rfq_id,))
        offers = [dict(o) for o in cur.fetchall()]
        reqs = _build_rfq_requests_list_payload(conn)
        conn.close()

        return jsonify({
            "ok": True,
            "rfq_id": rfq_id,
            "offers": offers,
            "quotes": offers,
            "requests": reqs,
            "message": msg
        }), 200


    @app.route("/api/rfq/accept-offer", methods=["POST"])
    @app.route("/api/rfq/accept-quote", methods=["POST"])
    def accept_seller_rfq_offer_and_create_qr_api():
        """
        Khách mua bấm [✅ Chấp Nhận Báo Giá Này] -> Tự động tạo đơn hàng ở mức giá thầu đó
        và chuyển thẳng sang luồng Quét QR Xem Giá / Chuyển Khoản Hộ!
        """
        data = request.get_json(silent=True) or {}
        rfq_id = int(data.get("rfq_id") or 0)
        offer_id = int(data.get("offer_id") or data.get("quote_id") or 0)
        raw_u = data.get("buyer_username") or data.get("username") or data.get("user_id") or "khach_hang_vip"

        conn = _get_direct_sqlite_conn()
        _ensure_stage2_qr_and_logistics_schema(conn)
        _ensure_stage5_rfq_and_blockchain_schema(conn)
        cur = conn.cursor()

        if offer_id > 0:
            cur.execute("SELECT * FROM rfq_quotes WHERE id = ?", (offer_id,))
            offer_row = cur.fetchone()
        else:
            cur.execute("SELECT * FROM rfq_quotes WHERE rfq_id = ? ORDER BY quoted_price ASC LIMIT 1", (rfq_id,))
            offer_row = cur.fetchone()

        if not offer_row:
            conn.close()
            return jsonify({"ok": False, "error": "Không tìm thấy báo giá hợp lệ để chấp nhận!"}), 404

        offer = dict(offer_row)
        offer_id = int(offer["id"])
        rfq_id = int(offer["rfq_id"])

        cur.execute("SELECT * FROM rfq_requests WHERE id = ?", (rfq_id,))
        rfq_row = cur.fetchone()
        rfq = dict(rfq_row) if rfq_row else {"id": rfq_id, "title": "Đơn hàng Đấu thầu ngược RFQ", "qty": 1, "max_budget": offer["quoted_price"]}

        buyer = _resolve_bidder_user(conn, raw_u)
        buyer_id = int(buyer["id"])
        buyer_name = str(buyer.get("full_name") or buyer.get("username") or raw_u)

        deal_price = float(offer["quoted_price"])
        qty = max(1, int(rfq.get("qty") or 1))
        total_amt = deal_price * qty
        saving_amt = max(0.0, float(rfq.get("max_budget") or deal_price) - deal_price)

        cur.execute(
            """
            INSERT INTO orders (
                buyer_id, customer_name, phone, shipping_address, payment_method,
                subtotal_amount, voucher_code, voucher_discount, xu_used, total_amount,
                transfer_confirmed, status, escrow_status, logistics_stage
            ) VALUES (?, ?, '0988123456', 'TP. Hồ Chí Minh (Đơn Chốt Báo Giá Đấu Thầu Ngược RFQ)', 'bank_transfer', ?, 'RFQ_DEAL', ?, 0, ?, 0, 'awaiting_payment', 'awaiting_payment', 'AWAITING_PAYMENT')
            """,
            (buyer_id, buyer_name, total_amt + saving_amt, saving_amt, total_amt)
        )
        order_id = int(cur.lastrowid)
        tracking_code = f"NVX-{order_id}"
        pay_token = f"NVXPAY-RFQ{rfq_id}-{order_id}-{random.randint(100, 999)}"
        cur.execute("UPDATE orders SET tracking_code = ?, pay_token = ? WHERE id = ?", (tracking_code, pay_token, order_id))

        item_title = f"[Chốt Thầu RFQ #{rfq_id}] {rfq.get('title')} — {offer.get('seller_store_name')}"
        cur.execute(
            """
            INSERT INTO order_items (order_id, product_id, seller_id, quantity, unit_price, product_name_snapshot, warranty_snapshot)
            VALUES (?, 1, ?, ?, ?, ?, ?)
            """,
            (order_id, int(offer.get("seller_id") or 2), qty, deal_price, item_title, str(offer.get("warranty_commitment") or "Bảo hành 36 tháng SOP-01"))
        )

        items_list = [{
            "product_id": 1,
            "name": item_title,
            "quantity": qty,
            "price": deal_price,
            "subtotal": total_amt
        }]
        cur.execute(
            """
            INSERT OR REPLACE INTO qr_payment_sessions (
                qr_token, pay_token, user_id, buyer_id, buyer_name, customer_phone, shipping_address,
                order_id, amount, recipient_name, recipient_acc, description, items_summary_json,
                status, payer_id, payer_name, payer_message, is_paid_on_behalf, tx_code, paid_at, confirmed_at, created_at
            ) VALUES (?, ?, ?, ?, ?, '0988123456', 'TP. Hồ Chí Minh', ?, ?, 'QUỸ BẢO LÃNH ESCROW NEXORA MALL', '998877668888', ?, ?, 'AWAITING_PAYMENT', 0, '', '', 0, '', '', '', ?)
            """,
            (
                pay_token, pay_token, buyer_id, buyer_id, buyer_name,
                f"#NVD-{order_id}", total_amt,
                f"Thanh toán Đơn Đấu Thầu Ngược RFQ #{rfq_id} ({offer.get('seller_store_name')})",
                json.dumps(items_list, ensure_ascii=False),
                time.time()
            )
        )

        cur.execute("UPDATE rfq_quotes SET is_accepted = CASE WHEN id = ? THEN 1 ELSE 0 END WHERE rfq_id = ?", (offer_id, rfq_id))
        cur.execute(
            """
            UPDATE rfq_requests
            SET status = 'AWARDED',
                awarded_offer_id = ?,
                awarded_order_id = ?,
                awarded_pay_token = ?
            WHERE id = ?
            """,
            (offer_id, order_id, pay_token, rfq_id)
        )
        conn.commit()
        reqs = _build_rfq_requests_list_payload(conn)
        conn.close()

        inspect_url = f"/services/cart_checkout/bank.html?pay_token={pay_token}&order_id={order_id}"
        share_behalf_url = f"/services/cart_checkout/bank.html?pay_token={pay_token}&order_id={order_id}&mode=behalf"

        return jsonify({
            "ok": True,
            "rfq_id": rfq_id,
            "offer_id": offer_id,
            "seller_store_name": offer.get("seller_store_name"),
            "quoted_price": deal_price,
            "total_amount": total_amt,
            "saving_amount": saving_amt,
            "order_id": order_id,
            "order_code": f"#NVD-{order_id}",
            "tracking_code": tracking_code,
            "pay_token": pay_token,
            "inspect_url": inspect_url,
            "share_behalf_url": share_behalf_url,
            "requests": reqs,
            "message": f"✅ Đã chấp nhận báo giá của [{offer.get('seller_store_name')}] ở mức {int(total_amt):,} ₫ (Tiết kiệm {int(saving_amt):,} ₫)! Đã tạo Hóa đơn QR #NVD-{order_id}."
        }), 200


    @app.route("/api/mobile/theme-sync", methods=["GET", "POST"])
    def nexora_mobile_theme_sync_api():
        if request.method == "POST":
            body = request.get_json(silent=True) or {}
            req_theme = str(body.get("theme_id") or body.get("theme") or "emerald_fintech_light").strip()
            saved = _save_nexora_theme_state(req_theme, updated_by=str(body.get("source") or "nexora_mobile"))
            theme_obj = next((t for t in NEXORA_6_THEMES_CATALOG if t["id"] == saved["theme_id"]), NEXORA_6_THEMES_CATALOG[0])
            return jsonify({
                "ok": True,
                "active_theme": saved["theme_id"],
                "theme_detail": theme_obj,
                "themes_catalog": NEXORA_6_THEMES_CATALOG,
                "updated_at": saved["updated_at"],
                "message": f"[NEXORA THEME] Đã đồng bộ giao diện [{theme_obj['short_name']}] trên toàn hệ sinh thái!"
            }), 200

        cur_st = _get_nexora_theme_state()
        theme_obj = next((t for t in NEXORA_6_THEMES_CATALOG if t["id"] == cur_st["theme_id"]), NEXORA_6_THEMES_CATALOG[0])
        return jsonify({
            "ok": True,
            "active_theme": cur_st["theme_id"],
            "theme_detail": theme_obj,
            "themes_catalog": NEXORA_6_THEMES_CATALOG,
            "updated_at": cur_st.get("updated_at", int(time.time() * 1000))
        }), 200


    @app.route("/api/mobile/sensors/shake-reward", methods=["POST"])
    def nexora_mobile_sensor_shake_reward_api():
        data = request.get_json(silent=True) or {}
        conn = _get_direct_sqlite_conn()
        user = _resolve_authenticated_mobile_user(conn, data)
        if not user:
            conn.close()
            return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập để mở Rương Lì Xì Lục Bảo khi lắc máy!"}), 401

        uid = int(user["id"])
        reward_xu = random.choice([5000, 10000, 15000, 20000, 25000])
        cur_bal = float(user.get("bank_balance") if user.get("bank_balance") is not None else (user.get("wallet_balance") or 0.0))
        cur_coins = int(user.get("coins") or 0)
        new_bal = cur_bal + float(reward_xu)
        new_coins = cur_coins + reward_xu
        tx_code = f"NXSHAKE-{int(time.time()) % 1000000}"
        now_str = time.strftime("%Y-%m-%d %H:%M:%S")

        cur = conn.cursor()
        try:
            cur.execute(
                "UPDATE users SET bank_balance = ?, wallet_balance = ?, coins = ? WHERE id = ?",
                (new_bal, new_bal, new_coins, uid)
            )
            cur.execute(
                """
                INSERT INTO bank_transactions (user_id, tx_code, tx_type, amount, balance_after, note, created_at)
                VALUES (?, ?, 'SHAKE_REWARD', ?, ?, ?, ?)
                """,
                (uid, tx_code, float(reward_xu), new_bal, f"[SHAKE TO WIN] Lắc điện thoại trúng thưởng +{reward_xu:,} Xu Lục Bảo", now_str)
            )
            conn.commit()
        except Exception:
            pass
        conn.close()
        return jsonify({
            "ok": True,
            "reward_coins": reward_xu,
            "new_balance": new_bal,
            "new_coins": new_coins,
            "tx_code": tx_code,
            "soundbox_speech": f"Chúc mừng bạn vừa lắc điện thoại nhận được {reward_xu} xu lì xì Lục Bảo!",
            "message": f"[LÌ XÌ LỤC BẢO] Chúc mừng bạn nhận được +{reward_xu:,} Xu vào Ví Nexora Pay!"
        }), 200


    @app.route("/services/minigame/lucky-wheel.html", methods=["GET"])
    @app.route("/services/minigame/index.html", methods=["GET"])
    def _serve_nexora_minigame_gateway_alias():
        target = os.path.join(BASE_DIR, "services", "minigame", "minigame.html")
        if os.path.isfile(target):
            return send_file(target, mimetype="text/html")
        return _render_root_error_page(404)


    @app.route("/services/farm/farm.html", methods=["GET"])
    @app.route("/services/farm/index.html", methods=["GET"])
    def _serve_nexora_farm_gateway_alias():
        target = os.path.join(BASE_DIR, "services", "minigame", "farm.html")
        if os.path.isfile(target):
            return send_file(target, mimetype="text/html")
        return _render_root_error_page(404)


    @app.route("/services/voucher/voucher.html", methods=["GET"])
    def _serve_nexora_voucher_gateway_alias():
        target = os.path.join(BASE_DIR, "services", "vouchers_deals", "vouchers.html")
        if os.path.isfile(target):
            return send_file(target, mimetype="text/html")
        return _render_root_error_page(404)


    @app.route("/services/build_pc/build-pc.html", methods=["GET"])
    def _serve_nexora_build_pc_gateway_alias():
        target = os.path.join(BASE_DIR, "services", "pc_builder", "pc-builder.html")
        if os.path.isfile(target):
            return send_file(target, mimetype="text/html")
        return _render_root_error_page(404)


    @app.route("/services/vouchers/vouchers.html", methods=["GET"])
    @app.route("/services/vouchers/voucher.html", methods=["GET"])
    @app.route("/services/vouchers/index.html", methods=["GET"])
    @app.route("/services/voucher/vouchers.html", methods=["GET"])
    @app.route("/services/voucher/index.html", methods=["GET"])
    @app.route("/services/vouchers_deals/voucher.html", methods=["GET"])
    @app.route("/services/vouchers_deals/index.html", methods=["GET"])
    @app.route("/services/events/events.html", methods=["GET"])
    @app.route("/services/events/index.html", methods=["GET"])
    @app.route("/vouchers.html", methods=["GET"])
    @app.route("/voucher.html", methods=["GET"])
    @app.route("/vouchers", methods=["GET"])
    @app.route("/events", methods=["GET"])
    def nexora_v18_serve_voucher_and_event_aliases():
        target = os.path.join(BASE_DIR, "services", "vouchers_deals", "vouchers.html")
        if os.path.isfile(target):
            return send_file(target, mimetype="text/html")
        return _render_root_error_page(404)
