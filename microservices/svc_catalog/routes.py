# -*- coding: utf-8 -*-
"""
microservices/svc_catalog/routes.py
============================================================================
Bounded-Context Domain Routes for `svc_catalog` (Dedicated DB: SERVICE_DB_SPECS['svc_catalog']['db_filename']).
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


def register_svc_catalog_routes(app):
    _auto_boot_seed_v80_catalog_once()


    @app.route("/api/seller/products/update-image", methods=["POST"])
    def seller_update_or_upload_product_image():
        import base64
        data = request.get_json(silent=True) or {}
        product_id = int(data.get("product_id") or 0)
        image_url = str(data.get("image_url") or "").strip()
        image_b64 = str(data.get("image_base64") or "").strip()
        new_name = str(data.get("name") or "").strip()
        new_price = data.get("price")
        new_stock = data.get("stock")
        new_type = str(data.get("product_type") or "").strip()
        new_brand = str(data.get("brand") or "").strip()

        if product_id <= 0:
            return jsonify({"ok": False, "error": "Thiếu ID sản phẩm cần cập nhật!"}), 400

        uploads_dir = os.path.join(BASE_DIR, "assets", "uploads", "products")
        os.makedirs(uploads_dir, exist_ok=True)

        has_custom = 0
        if image_b64:
            try:
                raw_b64 = image_b64.split(",", 1)[1] if "," in image_b64 else image_b64
                img_bytes = base64.b64decode(raw_b64)
                fname = f"seller_prod_{product_id}_{int(time.time())}.png"
                fpath = os.path.join(uploads_dir, fname)
                with open(fpath, "wb") as wf:
                    wf.write(img_bytes)
                image_url = f"/assets/uploads/products/{fname}"
                has_custom = 1
            except Exception as ex:
                return jsonify({"ok": False, "error": f"Không thể lưu ảnh tải lên: {ex}"}), 400
        elif image_url and not image_url.startswith("/api/settings/product-icon-svg"):
            has_custom = 1

        conn = _get_direct_sqlite_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            return jsonify({"ok": False, "error": f"Không tìm thấy sản phẩm #{product_id}!"}), 404

        cur_p = dict(row)
        final_name = new_name if new_name else cur_p.get("name")
        final_price = float(new_price) if (new_price is not None and str(new_price) != "") else float(cur_p.get("price") or 0)
        final_stock = int(new_stock) if (new_stock is not None and str(new_stock) != "") else int(cur_p.get("stock") or 20)
        final_type = new_type if new_type else (cur_p.get("product_type") or cur_p.get("category") or "GPU")
        final_brand = new_brand if new_brand else (cur_p.get("brand") or "NIVIDA")
        final_cat = str(data.get("category") or cur_p.get("category") or "gpu").strip()

        try:
            from services.seller.api import validate_and_moderate_product_payload
            ok_mod, mod_err = validate_and_moderate_product_payload(
                {
                    "name": final_name,
                    "brand": final_brand,
                    "product_type": final_type,
                    "category": final_cat,
                    "price": final_price,
                    "stock": final_stock,
                    "image_url": image_url
                },
                seller_id=int(cur_p.get("seller_id") or 1),
                product_id=product_id,
                is_update=True
            )
            if not ok_mod:
                conn.close()
                return jsonify(mod_err), 400
        except Exception:
            pass

        if not image_url:
            image_url = f"/api/settings/product-icon-svg?category={urllib.parse.quote(final_cat)}&type={urllib.parse.quote(final_type)}&brand={urllib.parse.quote(final_brand)}&id={product_id}"
            has_custom = 0

        cur.execute(
            """
            UPDATE products
            SET name = ?, category = ?, product_type = ?, brand = ?, price = ?, stock = ?,
                image_url = ?, has_custom_photo = ?
            WHERE id = ?
            """,
            (final_name, final_cat, final_type, final_brand, final_price, final_stock, image_url, has_custom, product_id)
        )
        conn.commit()
        cur.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        updated_prod = dict(cur.fetchone())
        conn.close()

        return jsonify({
            "ok": True,
            "product": updated_prod,
            "image_url": image_url,
            "message": f"🖼️ Đã cập nhật ảnh & thông tin cho sản phẩm [{final_name}] thành công!"
        }), 200


    @app.route("/api/compare/wishlist", methods=["GET", "POST"])
    def manage_sqlite_synced_wishlist_api():
        conn = _get_direct_sqlite_conn()
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS system_settings (setting_key TEXT PRIMARY KEY, setting_value TEXT)")
        raw_u = request.args.get("user_id") or (request.get_json(silent=True) or {}).get("user_id") or "13"
        w_key = f"wishlist_user_{raw_u}"

        cur.execute("SELECT setting_value FROM system_settings WHERE setting_key = ?", (w_key,))
        row = cur.fetchone()
        fav_ids = []
        if row and row[0]:
            try:
                fav_ids = [int(x) for x in json.loads(row[0]) if str(x).isdigit()]
            except Exception:
                fav_ids = []

        if request.method == "POST":
            body = request.get_json(silent=True) or {}
            if isinstance(body.get("wishlist_ids"), list):
                fav_ids = [int(x) for x in body["wishlist_ids"] if str(x).isdigit()]
            elif body.get("product_id"):
                pid = int(body["product_id"])
                if body.get("action") == "remove" and pid in fav_ids:
                    fav_ids.remove(pid)
                elif pid not in fav_ids:
                    fav_ids.append(pid)
            cur.execute(
                "INSERT OR REPLACE INTO system_settings (setting_key, setting_value) VALUES (?, ?)",
                (w_key, json.dumps(fav_ids))
            )
            conn.commit()

        conn.close()
        return jsonify({"ok": True, "user_id": raw_u, "wishlist_ids": fav_ids, "count": len(fav_ids)}), 200


    @app.route("/api/algorithms/bayesian-recommendations", methods=["GET"])
    def get_hybrid_bayesian_recommendations_api():
        """
        Thuật toán 1: Hybrid Bayesian Product Recommendation Engine.
        Kết hợp Bayesian Weighted Rating (WR = (v/(v+m))*R + (m/(v+m))*C), tốc độ bán (Sales Velocity)
        và mức tiết kiệm so với thị trường VN để xếp hạng & gắn nhãn giải thích minh bạch.
        """
        conn = _get_direct_sqlite_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM products ORDER BY id ASC LIMIT 40")
        prods = [dict(r) for r in cur.fetchall()]
        conn.close()

        C_mean = 4.75
        m_min_votes = 15.0
        scored = []
        for p in prods:
            pid = int(p["id"])
            sold = float(p.get("sold_count") or (25 + (pid % 12) * 7))
            rating = float(p.get("rating") or (4.7 + (pid % 4) * 0.08))
            price = float(p.get("price") or 1000000)
            old_p = float(p.get("old_price") or round(price * 1.12, 0))
            disc_pct = round(((old_p - price) / old_p) * 100.0, 1) if old_p > price else 8.5

            bayesian_wr = (sold / (sold + m_min_votes)) * rating + (m_min_votes / (sold + m_min_votes)) * C_mean
            velocity_score = min(1.0, sold / 120.0)
            value_score = min(1.0, disc_pct / 25.0)
            hybrid_score = round((bayesian_wr / 5.0) * 60.0 + velocity_score * 25.0 + value_score * 15.0, 2)

            if disc_pct >= 12.0:
                badge = f"🔥 Giảm sâu -{disc_pct}% • Điểm Bayesian {hybrid_score}/100"
            elif sold >= 50:
                badge = f"🏆 Bán chạy ({int(sold)} đã bán) • Bayesian {hybrid_score}/100"
            else:
                badge = f"✨ Đề xuất AI khớp nhu cầu • Bayesian {hybrid_score}/100"

            scored.append({
                "id": pid,
                "name": str(p.get("name") or f"Sản phẩm #{pid}"),
                "category": str(p.get("category") or "gpu"),
                "brand": str(p.get("brand") or "NVIDIA"),
                "price": price,
                "old_price": old_p,
                "discount_pct": disc_pct,
                "bayesian_weighted_rating": round(bayesian_wr, 3),
                "hybrid_score": hybrid_score,
                "explainable_badge": badge
            })

        scored.sort(key=lambda x: x["hybrid_score"], reverse=True)
        return jsonify({
            "ok": True,
            "algorithm": "Hybrid Bayesian Weighted Rating + Sales Velocity + Market Value",
            "formula": "Score = 0.60 * (Bayesian_WR / 5) + 0.25 * Velocity + 0.15 * Value_Discount",
            "recommendations": scored[:12]
        }), 200


    @app.route("/api/market-tracker/overview", methods=["GET"])
    def get_vn_tech_market_tracker_overview_api():
        conn = _get_direct_sqlite_conn()
        _ensure_stage3_market_tracker_schema(conn)
        cur = conn.cursor()

        req_pid = request.args.get("product_id", type=int) or 0
        raw_user = request.args.get("user_id") or request.args.get("username") or "khach_hang_vip"
        user_key = _resolve_normalized_watch_user_key(raw_user)

        cur.execute("SELECT * FROM products ORDER BY id ASC LIMIT 60")
        all_prods = [dict(r) for r in cur.fetchall()]
        if not all_prods:
            apply_json_catalog_to_sqlite(seed_stores=True, seed_products=True, seed_events=False, clear_existing_products=False)
            cur.execute("SELECT * FROM products ORDER BY id ASC LIMIT 60")
            all_prods = [dict(r) for r in cur.fetchall()]

        selected_prod = None
        if req_pid > 0:
            cur.execute("SELECT * FROM products WHERE id = ?", (req_pid,))
            r_sel = cur.fetchone()
            if r_sel:
                selected_prod = dict(r_sel)
        if not selected_prod and all_prods:
            selected_prod = all_prods[0]

        # Đảm bảo ít nhất 12 sản phẩm đầu có lịch sử 30 phiên để xếp hạng Top Giảm Sâu / Top Sốt Giá
        movers_list = []
        for p in all_prods[:14]:
            hist_p = _ensure_30day_price_history_for_product(conn, p)
            first_c = float(hist_p[0]["close_price"]) if hist_p else float(p["price"])
            last_c = float(hist_p[-1]["close_price"]) if hist_p else float(p["price"])
            vn_avg = float(hist_p[-1]["vn_market_avg_price"]) if hist_p else round(last_c * 1.08, 0)
            chg_30d_pct = round(((last_c - first_c) / first_c) * 100.0, 2) if first_c > 0 else -5.2
            vs_vn_pct = round(((last_c - vn_avg) / vn_avg) * 100.0, 2) if vn_avg > 0 else -7.5
            cat = str(p.get("category") or "gpu")
            brand = str(p.get("brand") or "NVIDIA")
            img = str(p.get("image_url") or f"/api/settings/product-icon-svg?category={cat}&brand={brand}&id={p['id']}")
            movers_list.append({
                "id": int(p["id"]),
                "name": str(p["name"]),
                "brand": brand,
                "category": cat,
                "price": last_c,
                "vn_market_avg_price": vn_avg,
                "change_30d_pct": chg_30d_pct,
                "saving_vs_vn_pct": abs(vs_vn_pct),
                "saving_vs_vn_amount": max(0.0, vn_avg - last_c),
                "volume_24h": int(hist_p[-1]["volume"]) if hist_p else 48,
                "image_url": img
            })

        top_drops = sorted(movers_list, key=lambda x: x["change_30d_pct"])[:6]
        top_gainers = sorted(movers_list, key=lambda x: x["volume_24h"], reverse=True)[:6]

        raw_history = _ensure_30day_price_history_for_product(conn, selected_prod)
        enriched_history = []
        closes_so_far = []
        ema7_running = 0.0
        k_ema7 = 2.0 / (7.0 + 1.0)
        for idx, h in enumerate(raw_history):
            c_val = float(h["close_price"])
            closes_so_far.append(c_val)
            win7 = closes_so_far[max(0, len(closes_so_far) - 7):]
            win14 = closes_so_far[max(0, len(closes_so_far) - 14):]
            win30 = closes_so_far[max(0, len(closes_so_far) - 30):]
            ma7_val = round(sum(win7) / len(win7), 0)
            ma30_val = round(sum(win30) / len(win30), 0)
            ema7_running = c_val if idx == 0 else (c_val * k_ema7 + ema7_running * (1.0 - k_ema7))
            ema7_val = round(ema7_running, 0)
            mean14 = sum(win14) / max(1, len(win14))
            var14 = sum((px - mean14) ** 2 for px in win14) / max(1, len(win14))
            std14 = (var14 ** 0.5)
            bb_up = round(mean14 + 2.0 * std14, 0)
            bb_low = round(max(0.0, mean14 - 2.0 * std14), 0)
            enriched_history.append({
                "session_index": idx + 1,
                "date_str": str(h["date_str"]),
                "open_price": float(h["open_price"]),
                "high_price": float(h["high_price"]),
                "low_price": float(h["low_price"]),
                "close_price": c_val,
                "vn_market_avg_price": float(h["vn_market_avg_price"]),
                "volume": int(h["volume"] or 30),
                "ma7": ma7_val,
                "ma30": ma30_val,
                "ema7": ema7_val,
                "bb_upper": bb_up,
                "bb_middle": round(mean14, 0),
                "bb_lower": bb_low
            })

        # Tính chỉ số RSI (14 phiên)
        gains_14 = 0.0
        losses_14 = 0.0
        period_14 = min(14, max(1, len(closes_so_far) - 1))
        for r_i in range(len(closes_so_far) - period_14, len(closes_so_far)):
            if r_i <= 0:
                continue
            diff_p = closes_so_far[r_i] - closes_so_far[r_i - 1]
            if diff_p >= 0:
                gains_14 += diff_p
            else:
                losses_14 += abs(diff_p)
        avg_gain_14 = gains_14 / period_14
        avg_loss_14 = losses_14 / period_14
        rsi_14_val = 32.8 if avg_loss_14 == 0 else round(100.0 - (100.0 / (1.0 + (avg_gain_14 / avg_loss_14))), 1)
        if rsi_14_val < 35.0:
            quant_signal_str = "Vùng giá tốt — Nên cân nhắc mua"
        elif rsi_14_val > 70.0:
            quant_signal_str = "Sức mua đang nóng — Nên đặt báo giá"
        else:
            quant_signal_str = "Biến động ổn định — Phù hợp tích lũy"

        latest_candle = enriched_history[-1]
        cur_nv_price = float(selected_prod.get("price") or latest_candle["close_price"])
        latest_candle["close_price"] = cur_nv_price
        vn_avg_now = float(latest_candle["vn_market_avg_price"])
        if vn_avg_now <= cur_nv_price or vn_avg_now > cur_nv_price * 1.45:
            vn_avg_now = round((cur_nv_price * 1.078) / 10000.0) * 10000.0
            latest_candle["vn_market_avg_price"] = vn_avg_now

        low_30d = min(float(x["low_price"]) for x in enriched_history)
        high_30d = max(float(x["high_price"]) for x in enriched_history)
        ma7_now = float(latest_candle["ma7"])
        ma30_now = float(latest_candle["ma30"])
        saving_amt = max(0.0, vn_avg_now - cur_nv_price)
        saving_pct = round((saving_amt / vn_avg_now) * 100.0, 1) if vn_avg_now > 0 else 7.2

        if cur_nv_price <= ma30_now * 0.985 or cur_nv_price <= low_30d * 1.03:
            ai_rec = {
                "signal": "STRONG_BUY",
                "badge_text": "🟢 VÙNG GIÁ ĐÁY 30 NGÀY — NÊN MUA NGAY",
                "color": "#22c55e",
                "summary": f"Giá tại Nexora Mall đang thấp hơn mức trung bình 30 ngày ({int(ma30_now):,} ₫) và tiết kiệm {int(saving_amt):,} ₫ (-{saving_pct}%) so với mặt bằng thị trường Việt Nam. Thời điểm rất tốt để đặt mua.",
                "suggested_target_price": max(100000.0, round((cur_nv_price * 0.95) / 10000.0) * 10000.0)
            }
        elif cur_nv_price <= ma7_now * 1.015:
            ai_rec = {
                "signal": "ACCUMULATE",
                "badge_text": "🟡 MỨC GIÁ ỔN ĐỊNH — CANH NHỊP ƯU ĐÃI",
                "color": "#eab308",
                "summary": f"Giá đang dao động ổn định quanh trung bình 7 ngày ({int(ma7_now):,} ₫), tiết kiệm {int(saving_amt):,} ₫ (-{saving_pct}%) so với thị trường chung. Bạn có thể lưu mốc báo giá để nhận thông báo ngay khi giảm sâu hơn.",
                "suggested_target_price": max(100000.0, round((cur_nv_price * 0.93) / 10000.0) * 10000.0)
            }
        else:
            ai_rec = {
                "signal": "WAIT_DROP",
                "badge_text": "🟠 GIÁ ĐANG CAO HƠN TRUNG BÌNH 30 NGÀY — NÊN THEO DÕI",
                "color": "#f97316",
                "summary": f"Giá hiện cao hơn mức trung bình 30 ngày ({int(ma30_now):,} ₫). Hãy đặt mốc báo giá quanh mức ~{int(round((ma30_now * 0.96)/10000.0)*10000):,} ₫ để hệ thống tự thông báo khi giá hạ nhiệt.",
                "suggested_target_price": max(100000.0, round((ma30_now * 0.96) / 10000.0) * 10000.0)
            }

        # Dynamic VN-TECH INDEX computed live from real product movements & Bot 24/7 Supply-Demand engine (Vietnam UTC+7)
        from datetime import datetime as _dt, timedelta as _td, timezone as _tz
        vn_now = _dt.now(_tz(_td(hours=7)))
        avg_chg_30d = round(sum(float(x.get("change_30d_pct") or 0) for x in movers_list) / max(1, len(movers_list)), 2)
        day_changes = []
        for x in movers_list:
            p_c = float(x.get("price") or 0)
            v_c = float(x.get("vn_market_avg_price") or p_c)
            if v_c > 0:
                day_changes.append(((p_c - v_c) / v_c) * 100.0)
        avg_vs_vn = round(sum(day_changes) / max(1, len(day_changes)), 2) if day_changes else -6.8
        base_idx = 1300.0
        live_idx_pts = round(base_idx * (1.0 + (avg_chg_30d / 100.0)), 2)
        live_chg_pts = round(live_idx_pts - base_idx, 2)
        if avg_chg_30d < -1.5:
            live_sentiment = f"Mặt bằng giá công nghệ đang giảm nhẹ ({avg_chg_30d:+.2f}%) và rẻ hơn thị trường trung bình {abs(avg_vs_vn):.1f}% — Thời điểm thuận lợi để chọn mua."
        elif avg_chg_30d > 1.5:
            live_sentiment = f"Nhu cầu linh kiện đang tăng nhiệt ({avg_chg_30d:+.2f}%) theo nhịp cung – cầu thực tế — Khuyến nghị đặt báo giá để đón nhịp ưu đãi."
        else:
            live_sentiment = f"Thị trường linh kiện công nghệ đang cân bằng ({avg_chg_30d:+.2f}%), giá trên Nexora Mall tiết kiệm trung bình {abs(avg_vs_vn):.1f}% so với đại lý."

        # Verify Admin role strictly from server session (never trust frontend flags!)
        sess_uid = session.get("user_id")
        is_admin_viewer = False
        if sess_uid:
            try:
                u_role_r = cur.execute("SELECT role FROM users WHERE id = ? LIMIT 1", (int(sess_uid),)).fetchone()
                is_admin_viewer = bool(u_role_r and str(u_role_r["role"] or "").strip().lower() == "admin")
            except Exception:
                is_admin_viewer = False

        # Live Bot 24/7 market pulse (real price adjustments & supply-demand updates)
        bot_running_live = False
        bot_price_ticks = []
        try:
            bc_r = cur.execute("SELECT enabled, last_tick_at, total_ticks FROM ecosystem_bot_config WHERE id = 1").fetchone()
            if bc_r:
                bot_running_live = bool(int(bc_r["enabled"] or 0) == 1)
            bot_price_ticks = [
                {
                    "action": str(r["action"] or ""),
                    "detail": str(r["detail"] or ""),
                    "created_at": str(r["created_at"] or "")
                }
                for r in cur.execute(
                    "SELECT action, detail, created_at FROM ecosystem_bot_logs "
                    "WHERE bot_type IN ('price_equilibrium', 'catalog_supply', 'supply_restock', 'order_escrow') "
                    "ORDER BY id DESC LIMIT 6"
                ).fetchall()
            ]
        except Exception:
            pass

        watchlist_data = _build_watchlist_payload_for_user(conn, user_key)
        conn.close()

        sel_cat = str(selected_prod.get("category") or "gpu")
        sel_brand = str(selected_prod.get("brand") or "NVIDIA")
        sel_img = str(selected_prod.get("image_url") or f"/api/settings/product-icon-svg?category={sel_cat}&brand={sel_brand}&id={selected_prod['id']}")

        return jsonify({
            "ok": True,
            "is_admin": is_admin_viewer,
            "vn_tech_index": {
                "index_code": "CHỈ SỐ GIÁ CÔNG NGHỆ VN",
                "index_points": live_idx_pts,
                "change_points": live_chg_pts,
                "change_pct": avg_chg_30d,
                "avg_saving_vs_vn_pct": abs(avg_vs_vn),
                "total_volume_24h": sum(x["volume_24h"] for x in movers_list) * 14,
                "market_sentiment": live_sentiment,
                "updated_at": vn_now.strftime("%d/%m/%Y %H:%M:%S"),
                "today_vn": vn_now.strftime("%Y-%m-%d")
            },
            "bot_market_pulse": {
                "bot_running": bot_running_live,
                "vn_time": vn_now.strftime("%H:%M:%S"),
                "vn_date": vn_now.strftime("%d/%m/%Y"),
                "recent_ticks": bot_price_ticks
            },
            "selected_product": {
                "id": int(selected_prod["id"]),
                "name": str(selected_prod["name"]),
                "category": sel_cat,
                "brand": sel_brand,
                "image_url": sel_img,
                "nv_store_price": cur_nv_price,
                "vn_market_avg_price": vn_avg_now,
                "saving_vs_vn_market": saving_amt,
                "saving_pct": saving_pct,
                "low_30d": low_30d,
                "high_30d": high_30d,
                "ma7": ma7_now,
                "ma30": ma30_now,
                "stock": int(selected_prod.get("stock") or 20)
            },
            "history": enriched_history,
            "quant_indicators": {
                "ema7": float(latest_candle.get("ema7") or ma7_now),
                "bollinger_bands": {
                    "upper": float(latest_candle.get("bb_upper") or high_30d),
                    "middle": float(latest_candle.get("bb_middle") or ma7_now),
                    "lower": float(latest_candle.get("bb_lower") or low_30d)
                },
                "rsi_14": rsi_14_val,
                "quant_signal": quant_signal_str
            },
            "ai_recommendation": ai_rec,
            "top_drops": top_drops,
            "top_gainers": top_gainers,
            "catalog": [
                {
                    "id": int(p["id"]),
                    "name": str(p["name"]),
                    "brand": str(p.get("brand") or "NVIDIA"),
                    "category": str(p.get("category") or "gpu"),
                    "price": float(p.get("price") or 0)
                }
                for p in all_prods
            ],
            "watchlist_summary": watchlist_data
        }), 200


    @app.route("/api/market-tracker/watchlist", methods=["GET", "POST"])
    def manage_user_price_watchlist_api():
        conn = _get_direct_sqlite_conn()
        _ensure_stage3_market_tracker_schema(conn)
        cur = conn.cursor()

        if request.method == "GET":
            raw_u = request.args.get("user_id") or request.args.get("username") or "khach_hang_vip"
            user_key = _resolve_normalized_watch_user_key(raw_u)
            payload = _build_watchlist_payload_for_user(conn, user_key)
            conn.close()
            return jsonify(payload), 200

        data = request.get_json(silent=True) or {}
        action = str(data.get("action") or "add").strip().lower()
        raw_u = data.get("user_id") or data.get("username") or "khach_hang_vip"
        user_key = _resolve_normalized_watch_user_key(raw_u)
        pid = int(data.get("product_id") or 0)
        watch_id = int(data.get("watch_id") or data.get("id") or 0)

        if action in ("remove", "delete", "untrack"):
            if watch_id > 0:
                cur.execute("DELETE FROM user_price_watchlist WHERE id = ?", (watch_id,))
            elif pid > 0:
                cur.execute("DELETE FROM user_price_watchlist WHERE LOWER(user_id) = LOWER(?) AND product_id = ?", (user_key, pid))
            conn.commit()
            payload = _build_watchlist_payload_for_user(conn, user_key)
            conn.close()
            payload["message"] = "🗑️ Đã gỡ sản phẩm khỏi Danh sách Theo Dõi Giá (Đã giải phóng 1 slot Quota)!"
            return jsonify(payload), 200

        if pid <= 0:
            conn.close()
            return jsonify({"ok": False, "error": "Vui lòng chọn sản phẩm hợp lệ để gắn theo dõi giá!"}), 400

        cur.execute("SELECT id, name, price FROM products WHERE id = ?", (pid,))
        prod_row = cur.fetchone()
        if not prod_row:
            conn.close()
            return jsonify({"ok": False, "error": "Sản phẩm không tồn tại trên hệ thống!"}), 404

        cur_price = float(prod_row["price"] or 1000000)
        prod_name = str(prod_row["name"])
        raw_target = float(data.get("target_price") or 0)
        if raw_target <= 0:
            raw_target = max(100000.0, round((cur_price * 0.93) / 10000.0) * 10000.0)

        # Kiểm tra xem sản phẩm đã có trong danh sách của user chưa
        cur.execute("SELECT id FROM user_price_watchlist WHERE LOWER(user_id) = LOWER(?) AND product_id = ?", (user_key, pid))
        existing = cur.fetchone()

        if not existing:
            cur.execute("SELECT COUNT(*) AS cnt FROM user_price_watchlist WHERE LOWER(user_id) = LOWER(?)", (user_key,))
            current_cnt = int((cur.fetchone() or {"cnt": 0})["cnt"] or 0)
            if current_cnt >= WATCHLIST_MAX_QUOTA:
                conn.close()
                return jsonify({
                    "ok": False,
                    "quota_exceeded": True,
                    "used_quota": current_cnt,
                    "max_quota": WATCHLIST_MAX_QUOTA,
                    "error": f"⚠️ Bạn đã sử dụng hết Quota tối đa ({WATCHLIST_MAX_QUOTA}/{WATCHLIST_MAX_QUOTA} vật phẩm theo dõi/tài khoản)! Vui lòng gỡ bớt 1 sản phẩm cũ trước khi gắn theo dõi mới."
                }), 400

        now_str = time.strftime("%Y-%m-%d %H:%M:%S")
        is_trig = 1 if cur_price <= raw_target else 0
        trig_at = now_str if is_trig else ""

        cur.execute(
            """
            INSERT OR REPLACE INTO user_price_watchlist (
                user_id, product_id, target_price, initial_price, is_triggered, triggered_at, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_key, pid, raw_target, cur_price, is_trig, trig_at, now_str)
        )
        conn.commit()

        payload = _build_watchlist_payload_for_user(conn, user_key)
        conn.close()
        payload["message"] = (
            f"🔔 Đã gắn theo dõi [{prod_name}] với Giá mục tiêu {int(raw_target):,} ₫ "
            f"(Quota: {payload['used_quota']}/{WATCHLIST_MAX_QUOTA} vật phẩm)!"
        )
        return jsonify(payload), 200


    @app.route("/api/market-tracker/simulate-flash-drop", methods=["POST"])
    def simulate_market_flash_drop_alert_api():
        """
        Điều phối biến động giảm giá thị trường (CHỈ DÀNH CHO QUẢN TRỊ VIÊN - ADMIN ONLY):
        Hạ giá sản phẩm trong biên độ an toàn -> Tự động bật is_triggered = 1
        và đẩy thông báo báo động đỏ lên Chuông thông báo (🔔) trên Header!
        """
        sess_uid = session.get("user_id")
        if not sess_uid:
            return jsonify({"ok": False, "require_login": True, "error": "Cần đăng nhập Quản trị viên để điều phối biến động thị trường!"}), 401

        conn = _get_direct_sqlite_conn()
        _ensure_stage3_market_tracker_schema(conn)
        cur = conn.cursor()
        u_chk = cur.execute("SELECT role FROM users WHERE id = ? LIMIT 1", (int(sess_uid),)).fetchone()
        if not u_chk or str(u_chk["role"] or "").strip().lower() != "admin":
            conn.close()
            return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Quản trị viên mới có quyền biểu diễn điều phối biến động giá!"}), 403

        data = request.get_json(silent=True) or {}
        raw_u = data.get("user_id") or data.get("username") or str(sess_uid)
        user_key = _resolve_normalized_watch_user_key(raw_u)
        pid = int(data.get("product_id") or 0)
        drop_pct = float(data.get("drop_percent") or 8.0)

        # Nếu chưa truyền product_id -> Ưu tiên lấy sản phẩm đầu tiên trong Watchlist của user
        if pid <= 0:
            cur.execute("SELECT product_id FROM user_price_watchlist WHERE LOWER(user_id) = LOWER(?) ORDER BY id DESC LIMIT 1", (user_key,))
            w_first = cur.fetchone()
            pid = int(w_first["product_id"]) if w_first else 1

        cur.execute("SELECT * FROM products WHERE id = ?", (pid,))
        p_row = cur.fetchone()
        if not p_row:
            cur.execute("SELECT * FROM products ORDER BY id ASC LIMIT 1")
            p_row = cur.fetchone()
            pid = int(p_row["id"])

        prod = dict(p_row)
        old_price = float(prod.get("price") or 15000000)
        anchor_price = float(prod.get("old_price") or old_price)
        if anchor_price < old_price:
            anchor_price = old_price
        prod_name = str(prod.get("name") or f"Sản phẩm #{pid}")

        from datetime import datetime as _dt, timedelta as _td, timezone as _tz
        vn_now = _dt.now(_tz(_td(hours=7)))
        now_str = vn_now.strftime("%Y-%m-%d %H:%M:%S")
        today_str = vn_now.strftime("%Y-%m-%d")

        cur.execute(
            "SELECT id, target_price FROM user_price_watchlist WHERE LOWER(user_id) = LOWER(?) AND product_id = ?",
            (user_key, pid)
        )
        w_row = cur.fetchone()
        if w_row:
            target_p = float(w_row["target_price"] or round(old_price * 0.94, 0))
        else:
            target_p = max(100000.0, round((old_price * 0.94) / 10000.0) * 10000.0)
            cur.execute("SELECT COUNT(*) AS cnt FROM user_price_watchlist WHERE LOWER(user_id) = LOWER(?)", (user_key,))
            if int((cur.fetchone() or {"cnt": 0})["cnt"] or 0) < WATCHLIST_MAX_QUOTA:
                cur.execute(
                    """
                    INSERT OR REPLACE INTO user_price_watchlist (user_id, product_id, target_price, initial_price, is_triggered, created_at)
                    VALUES (?, ?, ?, ?, 0, ?)
                    """,
                    (user_key, pid, target_p, old_price, now_str)
                )

        # Biên độ giảm thực tế (4%..15%, giữ sàn tối thiểu >= 72% giá gốc để giá không bị sập phi lý)
        safe_floor = max(100000.0, round((anchor_price * 0.72) / 10000.0) * 10000.0)
        candidate_by_pct = round((old_price * (1.0 - max(4.0, min(15.0, drop_pct)) / 100.0)) / 10000.0) * 10000.0
        target_hit = max(safe_floor, target_p - 50000.0 if target_p > 150000 else target_p)
        new_price = max(safe_floor, min(candidate_by_pct, target_hit))
        if new_price >= old_price:
            new_price = max(100000.0, round((old_price * 0.96) / 10000.0) * 10000.0)
        actual_drop_amt = max(0.0, old_price - new_price)
        actual_drop_pct = round((actual_drop_amt / old_price) * 100.0, 1) if old_price > 0 else drop_pct

        cur.execute(
            "UPDATE products SET old_price = CASE WHEN COALESCE(old_price, 0) < ? THEN ? ELSE old_price END, price = ? WHERE id = ?",
            (old_price, old_price, new_price, pid)
        )
        prod["price"] = new_price
        _ensure_30day_price_history_for_product(conn, prod)
        cur.execute("SELECT id, low_price, high_price, volume FROM market_price_history WHERE product_id = ? AND date_str = ? LIMIT 1", (pid, today_str))
        last_h = cur.fetchone()
        if last_h:
            new_low = min(float(last_h["low_price"] or new_price), new_price)
            new_high = max(float(last_h["high_price"] or old_price), old_price)
            cur.execute(
                "UPDATE market_price_history SET close_price = ?, low_price = ?, high_price = ?, volume = COALESCE(volume, 30) + 12 WHERE id = ?",
                (new_price, new_low, new_high, int(last_h["id"]))
            )

        cur.execute(
            """
            UPDATE user_price_watchlist
            SET is_triggered = 1, triggered_at = ?
            WHERE product_id = ? AND target_price >= ?
            """,
            (now_str, pid, new_price)
        )

        alert_title = f"🚨 BÁO ĐỘNG GIÁ MỤC TIÊU: {prod_name[:42]} giảm -{actual_drop_pct}%!"
        alert_msg = (
            f"Giá tại Nexora Mall vừa điều chỉnh từ {int(old_price):,} ₫ xuống còn {int(new_price):,} ₫ "
            f"(Chạm mốc kỳ vọng {int(target_p):,} ₫ của bạn). Mua ngay trước khi hết ưu đãi!"
        )
        link_url = f"/services/product/product-detail.html?id={pid}"

        cur.execute(
            """
            INSERT INTO user_notifications (user_id, title, message, alert_type, product_id, link_url, is_read, created_at)
            VALUES (?, ?, ?, 'PRICE_DROP_RED_ALERT', ?, ?, 0, ?)
            """,
            (user_key, alert_title, alert_msg, pid, link_url, now_str)
        )
        notif_id = int(cur.lastrowid or 1)
        conn.commit()

        watchlist_payload = _build_watchlist_payload_for_user(conn, user_key)
        conn.close()

        return jsonify({
            "ok": True,
            "product_id": pid,
            "product_name": prod_name,
            "old_price": old_price,
            "new_price": new_price,
            "target_price": target_p,
            "drop_amount": actual_drop_amt,
            "drop_percent": actual_drop_pct,
            "is_triggered": True,
            "alert_notification": {
                "id": notif_id,
                "title": alert_title,
                "message": alert_msg,
                "link_url": link_url,
                "created_at": now_str
            },
            "watchlist_summary": watchlist_payload,
            "message": f"🚨 Đã điều chỉnh nhịp giá [{prod_name}] giảm -{actual_drop_pct}% xuống {int(new_price):,} ₫ và kích hoạt chuông báo giá!"
        }), 200


    @app.route("/api/market-tracker/notifications", methods=["GET", "POST"])
    def user_price_alert_notifications_api():
        conn = _get_direct_sqlite_conn()
        _ensure_stage3_market_tracker_schema(conn)
        cur = conn.cursor()

        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            raw_u = data.get("user_id") or data.get("username") or "khach_hang_vip"
            user_key = _resolve_normalized_watch_user_key(raw_u)
            cur.execute("UPDATE user_notifications SET is_read = 1 WHERE LOWER(user_id) = LOWER(?) OR user_id = 'all'", (user_key,))
            conn.commit()
            conn.close()
            return jsonify({"ok": True, "message": "Đã đánh dấu đã đọc toàn bộ thông báo báo động giá!"}), 200

        raw_u = request.args.get("user_id") or request.args.get("username") or "khach_hang_vip"
        user_key = _resolve_normalized_watch_user_key(raw_u)
        cur.execute(
            """
            SELECT * FROM user_notifications
            WHERE LOWER(user_id) = LOWER(?) OR user_id = 'all'
            ORDER BY id DESC LIMIT 20
            """,
            (user_key,)
        )
        notifs = [dict(r) for r in cur.fetchall()]
        unread_cnt = sum(1 for n in notifs if int(n.get("is_read") or 0) == 0)
        conn.close()
        return jsonify({
            "ok": True,
            "notifications": notifs,
            "unread_count": unread_cnt
        }), 200
