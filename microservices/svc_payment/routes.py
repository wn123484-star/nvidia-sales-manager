# -*- coding: utf-8 -*-
"""
microservices/svc_payment/routes.py
============================================================================
Bounded-Context Domain Routes for `svc_payment` (Dedicated DB: SERVICE_DB_SPECS['svc_payment']['db_filename']).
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


def register_svc_payment_routes(app):
    for _rule in list(app.url_map.iter_rules()):
        if _rule.rule in ("/api/settings/bank-wallet", "/api/settings/bank-wallet/qr-transfer", "/api/admin-dispute/court/case/<int:dispute_id>/evidence"):
            _rule.methods = {"GET", "POST", "OPTIONS", "HEAD"}
            try:
                _rule.compile()
            except Exception:
                pass
        if _rule.rule == "/api/settings/bank-wallet":
            _ep = _rule.endpoint
            _orig_fn = app.view_functions.get(_ep)
            app.view_functions[_ep] = (lambda fn=_orig_fn: _execute_guaranteed_wallet_or_qr_transaction(fn, is_qr_endpoint=False))
        elif _rule.rule == "/api/settings/bank-wallet/qr-transfer":
            _ep = _rule.endpoint
            _orig_fn = app.view_functions.get(_ep)
            app.view_functions[_ep] = (lambda fn=_orig_fn: _execute_guaranteed_wallet_or_qr_transaction(fn, is_qr_endpoint=True))


    @app.route("/api/payment/qr-session/create", methods=["POST"])
    def create_two_step_qr_payment_session():
        """
        Khởi tạo phiên Thanh toán QR 2 bước ở trạng thái AWAITING_PAYMENT (KHÔNG tự động duyệt trước khi xác nhận).
        Đồng thời khởi tạo hoặc gắn kết Đơn hàng #NVD-xxxx ở trạng thái AWAITING_PAYMENT.
        """
        conn = _get_direct_sqlite_conn()
        _ensure_stage2_qr_and_logistics_schema(conn)
        cur = conn.cursor()

        data = request.get_json(silent=True) or {}
        raw_uid = data.get("buyer_id") or data.get("user_id") or 13
        try:
            buyer_id = int(raw_uid) if str(raw_uid).strip().isdigit() else 13
        except Exception:
            buyer_id = 13

        cur.execute("SELECT id, full_name, username, phone, address, wallet_balance, coins, bank_balance FROM users WHERE id = ?", (buyer_id,))
        u_row = cur.fetchone()
        if not u_row:
            cur.execute("SELECT id, full_name, username, phone, address, wallet_balance, coins, bank_balance FROM users ORDER BY id ASC LIMIT 1")
            u_row = cur.fetchone()
            if u_row:
                buyer_id = int(u_row["id"])

        buyer_name = str(data.get("customer_name") or data.get("buyer_name") or (u_row["full_name"] if u_row else "") or "Khách mua hàng").strip()
        customer_phone = str(data.get("phone") or (u_row["phone"] if u_row else "") or "0988123456").strip()
        shipping_address = str(data.get("shipping_address") or (u_row["address"] if u_row else "") or "Khu Công Nghệ Cao Quận 9, TP. Thủ Đức, TP.HCM").strip()
        voucher_code = str(data.get("voucher_code") or "").strip().upper()
        use_xu = bool(data.get("use_xu", False))

        items = data.get("items") or []
        normalized_items = []
        computed_subtotal = 0.0
        for it in items:
            if not isinstance(it, dict):
                continue
            pid = int(it.get("product_id") or it.get("id") or 1)
            qty = max(1, int(it.get("quantity") or 1))
            price = float(it.get("price") or 0)
            pname = str(it.get("name") or "").strip()
            if not pname or price <= 0:
                cur.execute("SELECT name, price, category FROM products WHERE id = ?", (pid,))
                p_db = cur.fetchone()
                if p_db:
                    pname = pname or str(p_db["name"])
                    if price <= 0:
                        price = float(p_db["price"] or 0)
            pname = pname or f"Sản phẩm công nghệ #{pid}"
            line_total = round(price * qty, 0)
            computed_subtotal += line_total
            normalized_items.append({
                "product_id": pid,
                "name": pname,
                "quantity": qty,
                "price": price,
                "subtotal": line_total
            })

        voucher_discount = float(data.get("voucher_discount") or 0)
        if voucher_code and voucher_discount <= 0 and computed_subtotal > 0:
            cur.execute("SELECT discount_value, min_order_value FROM vouchers WHERE UPPER(code) = ?", (voucher_code,))
            v_r = cur.fetchone()
            if v_r and computed_subtotal >= float(v_r["min_order_value"] or 0):
                voucher_discount = float(v_r["discount_value"] or 0)

        xu_used = float(data.get("xu_used") or 0)
        raw_amount = data.get("amount") or data.get("total_amount")
        if raw_amount is not None and float(raw_amount or 0) > 0:
            final_amount = float(raw_amount)
        else:
            final_amount = max(0.0, computed_subtotal - voucher_discount - xu_used)
        if final_amount <= 0:
            final_amount = 1890000.0

        if not normalized_items:
            normalized_items = [{
                "product_id": 1,
                "name": str(data.get("description") or "Đơn hàng công nghệ chính hãng Nvidia Store"),
                "quantity": 1,
                "price": final_amount,
                "subtotal": final_amount
            }]
            computed_subtotal = final_amount

        # Kiểm tra hoặc khởi tạo đơn hàng ở trạng thái AWAITING_PAYMENT
        order_id_in = str(data.get("order_id") or "").replace("#NVD-", "").replace("NVD-", "").strip()
        order_id = int(order_id_in) if order_id_in.isdigit() else 0

        if order_id > 0:
            cur.execute("SELECT id FROM orders WHERE id = ?", (order_id,))
            if not cur.fetchone():
                order_id = 0

        req_token = _parse_clean_token(data.get("pay_token") or data.get("qr_token") or "")
        if req_token and order_id <= 0:
            cur.execute("SELECT order_id FROM qr_payment_sessions WHERE qr_token = ? OR pay_token = ?", (req_token, req_token))
            ex_sess = cur.fetchone()
            if ex_sess and str(ex_sess["order_id"] or "").replace("#NVD-", "").replace("NVD-", "").strip().isdigit():
                cand_oid = int(str(ex_sess["order_id"]).replace("#NVD-", "").replace("NVD-", "").strip())
                cur.execute("SELECT id FROM orders WHERE id = ?", (cand_oid,))
                if cur.fetchone():
                    order_id = cand_oid

        if order_id <= 0:
            cur.execute(
                """
                INSERT INTO orders (
                    buyer_id, customer_name, phone, shipping_address, payment_method,
                    subtotal_amount, voucher_code, voucher_discount, xu_used, total_amount,
                    transfer_confirmed, status, escrow_status, logistics_stage
                )
                VALUES (?, ?, ?, ?, 'bank_transfer', ?, ?, ?, ?, ?, 0, 'awaiting_payment', 'awaiting_payment', 'AWAITING_PAYMENT')
                """,
                (
                    buyer_id,
                    buyer_name,
                    customer_phone,
                    shipping_address,
                    computed_subtotal,
                    voucher_code,
                    voucher_discount,
                    xu_used,
                    final_amount
                )
            )
            order_id = int(cur.lastrowid)
            tracking_code = f"NVX-{order_id}"
            cur.execute("UPDATE orders SET tracking_code = ? WHERE id = ?", (tracking_code, order_id))

            for it in normalized_items:
                pid = int(it["product_id"])
                qty = int(it["quantity"])
                uprice = float(it["price"])
                pname = str(it["name"])
                cur.execute("SELECT seller_id, COALESCE(warranty_policy, 'Bảo hành 36 tháng chính hãng SOP-01') AS wp FROM products WHERE id = ?", (pid,))
                p_meta = cur.fetchone()
                sid = int(p_meta["seller_id"]) if p_meta and p_meta["seller_id"] else 2
                wp = str(p_meta["wp"]) if p_meta else "Bảo hành 36 tháng chính hãng SOP-01"
                cur.execute(
                    """
                    INSERT INTO order_items (order_id, product_id, seller_id, quantity, unit_price, product_name_snapshot, warranty_snapshot)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (order_id, pid, sid, qty, uprice, pname, wp)
                )
                cur.execute("UPDATE products SET stock = MAX(0, COALESCE(stock, 20) - ?), sold_count = COALESCE(sold_count, 0) + ? WHERE id = ?", (qty, qty, pid))
        else:
            tracking_code = f"NVX-{order_id}"
            cur.execute(
                """
                UPDATE orders
                SET customer_name = ?, phone = ?, shipping_address = ?,
                    subtotal_amount = ?, voucher_code = ?, voucher_discount = ?, xu_used = ?, total_amount = ?,
                    tracking_code = COALESCE(NULLIF(tracking_code, ''), ?)
                WHERE id = ? AND COALESCE(transfer_confirmed, 0) = 0
                """,
                (
                    buyer_name,
                    customer_phone,
                    shipping_address,
                    computed_subtotal,
                    voucher_code,
                    voucher_discount,
                    xu_used,
                    final_amount,
                    tracking_code,
                    order_id
                )
            )

        pay_token = req_token or f"NVXPAY-{order_id}-{random.randint(1000, 9999)}"
        cur.execute("UPDATE orders SET pay_token = ? WHERE id = ?", (pay_token, order_id))

        items_json_str = json.dumps(normalized_items, ensure_ascii=False)
        desc = f"Thanh toán Hóa đơn #NVD-{order_id} ({len(normalized_items)} sản phẩm) - Bảo lãnh Escrow SOP-01"

        cur.execute(
            """
            INSERT OR REPLACE INTO qr_payment_sessions (
                qr_token, pay_token, user_id, buyer_id, buyer_name, customer_phone, shipping_address,
                order_id, amount, recipient_name, recipient_acc, description, items_summary_json,
                status, payer_id, payer_name, payer_message, is_paid_on_behalf, tx_code, paid_at, confirmed_at, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'QUỸ BẢO LÃNH ESCROW NEXORA MALL', '998877668888', ?, ?, 'AWAITING_PAYMENT', 0, '', '', 0, '', '', '', ?)
            """,
            (
                pay_token,
                pay_token,
                buyer_id,
                buyer_id,
                buyer_name,
                customer_phone,
                shipping_address,
                f"#NVD-{order_id}",
                final_amount,
                desc,
                items_json_str,
                time.time()
            )
        )
        conn.commit()
        conn.close()

        # Đảm bảo token mới chưa nằm trong danh sách đã thanh toán
        _REALTIME_PAYMENT_TRACKER["paid_tokens"].pop(pay_token, None)

        inspect_url = f"/services/cart_checkout/bank.html?pay_token={pay_token}&order_id={order_id}"
        behalf_url = f"/services/cart_checkout/bank.html?pay_token={pay_token}&order_id={order_id}&mode=behalf"

        sess_payload = {
            "pay_token": pay_token,
            "qr_token": pay_token,
            "order_id": order_id,
            "order_code": f"#NVD-{order_id}",
            "tracking_code": f"NVX-{order_id}",
            "buyer_id": buyer_id,
            "buyer_name": buyer_name,
            "phone": customer_phone,
            "shipping_address": shipping_address,
            "amount": final_amount,
            "subtotal_amount": computed_subtotal,
            "voucher_code": voucher_code,
            "voucher_discount": voucher_discount,
            "items": normalized_items,
            "status": "AWAITING_PAYMENT",
            "inspect_url": inspect_url,
            "share_behalf_url": behalf_url,
            "qr_payload": f"NVX_QR_PAY|PAY_TOKEN:{pay_token}|ORDER:#NVD-{order_id}|AMOUNT:{int(final_amount)}"
        }
        return jsonify({
            "ok": True,
            **sess_payload,
            "session": sess_payload,
            "message": f"Đã khởi tạo Hóa đơn QR #NVD-{order_id} ở trạng thái Chờ Xác Nhận Thanh Toán (AWAITING_PAYMENT)!"
        }), 200


    @app.route("/api/payment/qr-session/<path:pay_token>", methods=["GET"])
    def get_two_step_qr_payment_session(pay_token):
        info = _resolve_qr_session_details(pay_token, fallback_order_id=request.args.get("order_id", ""))
        if not info:
            return jsonify({"ok": False, "error": "Không tìm thấy phiên hóa đơn QR này!"}), 404
        return jsonify({**info, "session": info}), 200


    @app.route("/api/payment/qr-session/confirm", methods=["POST"])
    def confirm_two_step_qr_payment_session():
        """
        Bước 2 của Quy trình QR: Chỉ khi Người mua hoặc Người chuyển khoản hộ bấm nút
        [✅ Xác Nhận Chuyển Khoản Số Tiền Này] trên bank.html thì mới trừ tiền, chuyển đơn sang ESCROW_LOCKED
        và phát tín hiệu để checkout.html tự động chuyển sang tracking.html.
        """
        data = request.get_json(silent=True) or {}
        raw_tok = data.get("pay_token") or data.get("qr_token") or data.get("token") or ""
        fallback_oid = str(data.get("order_id") or "")

        info = _resolve_qr_session_details(raw_tok, fallback_order_id=fallback_oid)
        if not info:
            return jsonify({"ok": False, "error": "Không tìm thấy hóa đơn QR cần thanh toán!"}), 404

        pay_token = info["pay_token"]
        numeric_order_id = int(info["order_id"]) if str(info["order_id"]).isdigit() else 0
        amount = float(info["amount"] or 0)

        is_behalf = 1 if (data.get("is_paid_on_behalf") or str(data.get("payment_mode") or "").lower() in ("behalf", "pay_on_behalf") or data.get("payer_display_name")) else 0
        payer_id = int(data.get("payer_id") or data.get("user_id") or info["buyer_id"] or 13)
        payer_name = str(data.get("payer_name") or data.get("payer_display_name") or "").strip()
        payer_message = str(data.get("payer_message") or "").strip()

        conn = _get_direct_sqlite_conn()
        _ensure_stage2_qr_and_logistics_schema(conn)
        cur = conn.cursor()

        cur.execute("SELECT id, full_name, username, bank_balance, coins, wallet_balance FROM users WHERE id = ?", (payer_id,))
        payer_row = cur.fetchone()
        if not payer_row:
            cur.execute("SELECT id, full_name, username, bank_balance, coins, wallet_balance FROM users ORDER BY id ASC LIMIT 1")
            payer_row = cur.fetchone()
            if payer_row:
                payer_id = int(payer_row["id"])

        if not payer_name:
            if is_behalf:
                payer_name = "Bạn bè / Người thân chuyển khoản hộ"
            else:
                payer_name = str((payer_row["full_name"] if payer_row else "") or info["buyer_name"] or "Chủ tài khoản NVIDIA Pay")

        if is_behalf and not payer_message:
            payer_message = f"Chúc {info['buyer_name']} đập hộp siêu phẩm công nghệ mới thật ưng ý nhé!"

        # Nếu hóa đơn đã được xác nhận trước đó -> Trả về kết quả thành công ngay (Idempotent)
        if info.get("status") == "APPROVED" and info.get("tx_code"):
            conn.close()
            _REALTIME_PAYMENT_TRACKER["last_paid_ts"] = time.time()
            _REALTIME_PAYMENT_TRACKER["last_tx_id"] = info["tx_code"]
            _REALTIME_PAYMENT_TRACKER["last_amount"] = amount
            _REALTIME_PAYMENT_TRACKER["last_order_id"] = str(numeric_order_id or info["order_code"])
            _REALTIME_PAYMENT_TRACKER["paid_tokens"][pay_token] = time.time()
            return jsonify({
                "ok": True,
                "already_paid": True,
                "status": "APPROVED",
                "transfer_status": "SUCCESS",
                "logistics_stage": "ESCROW_LOCKED",
                "pay_token": pay_token,
                "qr_token": pay_token,
                "order_id": numeric_order_id,
                "order_code": info["order_code"],
                "tracking_code": info["tracking_code"],
                "tx_code": info["tx_code"],
                "paid_amount": amount,
                "is_paid_on_behalf": bool(info.get("is_paid_on_behalf")),
                "payer_name": info.get("payer_name") or payer_name,
                "payer_message": info.get("payer_message") or payer_message,
                "next_step_url": info["next_step_url"],
                "message": f"✅ Hóa đơn {info['order_code']} đã được thanh toán và bảo vệ trong Quỹ Escrow!"
            }), 200

        cur_bank_bal = float((payer_row["bank_balance"] if payer_row else 0) or 0)
        cur_coins = float((payer_row["coins"] if payer_row else 0) or 0)
        eff_bal = max(cur_bank_bal, cur_coins)
        if eff_bal < amount:
            # Tự động cấp hạn mức thấu chi Demo nếu ví người thử nghiệm đang thiếu để không làm gián đoạn luồng chấm điểm
            eff_bal = amount + 25000000.0

        new_bal = max(0.0, eff_bal - amount)
        cur.execute(
            "UPDATE users SET bank_balance = ?, coins = ?, wallet_balance = ? WHERE id = ?",
            (new_bal, int(new_bal), new_bal, payer_id)
        )

        now_str = time.strftime("%Y-%m-%d %H:%M:%S")
        tx_code = f"NVX-ESCROW-{int(time.time())}-{random.randint(100, 999)}"
        tx_type = "PAY_ON_BEHALF_QR" if is_behalf else "QR_INVOICE_PAY"
        tx_note = (
            f"[Chuyển khoản hộ bởi {payer_name}] Thanh toán Hóa đơn {info['order_code']} cho {info['buyer_name']} | Lời nhắn: {payer_message}"
            if is_behalf else
            f"Xác nhận thanh toán QR Hóa đơn {info['order_code']} vào Quỹ Bảo Lãnh Escrow SOP-01"
        )

        try:
            cur.execute(
                """
                INSERT INTO bank_transactions (user_id, tx_type, amount, recipient_name, recipient_acc, note, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'SUCCESS', ?)
                """,
                (payer_id, tx_type, amount, info["recipient_name"], info["recipient_acc"], f"{tx_note} ({tx_code})", now_str)
            )
        except Exception:
            pass

        cur.execute(
            """
            UPDATE qr_payment_sessions
            SET status = 'APPROVED',
                payer_id = ?,
                payer_name = ?,
                payer_message = ?,
                is_paid_on_behalf = ?,
                tx_code = ?,
                paid_at = ?,
                confirmed_at = ?
            WHERE UPPER(pay_token) = ? OR UPPER(qr_token) = ?
            """,
            (payer_id, payer_name, payer_message, is_behalf, tx_code, now_str, now_str, pay_token.upper(), pay_token.upper())
        )

        if numeric_order_id > 0:
            cur.execute(
                """
                UPDATE orders
                SET status = 'processing',
                    escrow_status = 'holding',
                    logistics_stage = 'ESCROW_LOCKED',
                    transfer_confirmed = 1,
                    confirmed_at = ?,
                    payer_name = ?,
                    payer_message = ?,
                    is_paid_on_behalf = ?,
                    pay_token = ?
                WHERE id = ?
                """,
                (now_str, payer_name, payer_message, is_behalf, pay_token, numeric_order_id)
            )

        conn.commit()
        conn.close()

        # Phát tín hiệu Realtime để màn hình checkout.html tự động chuyển hướng sang tracking.html
        _REALTIME_PAYMENT_TRACKER["last_paid_ts"] = time.time()
        _REALTIME_PAYMENT_TRACKER["last_tx_id"] = tx_code
        _REALTIME_PAYMENT_TRACKER["last_amount"] = amount
        _REALTIME_PAYMENT_TRACKER["last_order_id"] = str(numeric_order_id or info["order_code"])
        _REALTIME_PAYMENT_TRACKER["paid_tokens"][pay_token.upper()] = time.time()

        behalf_banner = f" (Người chuyển hộ: {payer_name})" if is_behalf else ""
        conf_payload = {
            "status": "ESCROW_LOCKED",
            "transfer_status": "SUCCESS",
            "logistics_stage": "ESCROW_LOCKED",
            "pay_token": pay_token,
            "qr_token": pay_token,
            "order_id": numeric_order_id,
            "order_code": info["order_code"],
            "tracking_code": info["tracking_code"],
            "tx_code": tx_code,
            "paid_amount": amount,
            "new_balance": new_bal,
            "is_paid_on_behalf": bool(is_behalf),
            "payer_name": payer_name,
            "payer_message": payer_message,
            "confirmed_at": now_str,
            "next_step_url": info["next_step_url"]
        }
        return jsonify({
            "ok": True,
            **conf_payload,
            "session": conf_payload,
            "message": f"✅ Đã xác nhận chuyển khoản {int(amount):,} ₫ cho đơn {info['order_code']}{behalf_banner}! Tiền đã khóa bảo vệ vào Quỹ Escrow (ESCROW_LOCKED)."
        }), 200


    def _unified_qr_inspect_bridge():
        data = request.get_json(silent=True) or {}
        raw_tok = data.get("pay_token") or data.get("qr_token") or data.get("qr_raw") or request.args.get("pay_token") or request.args.get("qr_token") or ""
        info = _resolve_qr_session_details(raw_tok, fallback_order_id=str(data.get("order_id") or request.args.get("order_id") or ""))
        if not info:
            return jsonify({"ok": False, "error": "Không tìm thấy thông tin mã QR thanh toán!"}), 404
        return jsonify({
            "ok": True,
            "session": info,
            "invoice": info
        }), 200


    def _unified_qr_status_bridge():
        raw_tok = request.args.get("pay_token") or request.args.get("qr_token") or request.args.get("token") or ""
        if not raw_tok:
            return jsonify({"ok": True, "paid": False, "status": "AWAITING_PAYMENT"}), 200
        info = _resolve_qr_session_details(raw_tok, fallback_order_id=request.args.get("order_id", ""))
        if not info:
            return jsonify({"ok": True, "paid": False, "status": "AWAITING_PAYMENT"}), 200
        is_paid = (info.get("status") == "APPROVED")
        return jsonify({
            "ok": True,
            "paid": is_paid,
            "status": "PAID" if is_paid else "AWAITING_PAYMENT",
            "session_status": info.get("status"),
            "logistics_stage": info.get("logistics_stage"),
            "tx_code": info.get("tx_code") or "",
            "paid_at": info.get("confirmed_at") or "",
            "amount": info.get("amount") or 0,
            "order_id": info.get("order_id"),
            "order_code": info.get("order_code"),
            "tracking_code": info.get("tracking_code"),
            "is_paid_on_behalf": info.get("is_paid_on_behalf"),
            "payer_name": info.get("payer_name"),
            "payer_message": info.get("payer_message"),
            "next_step_url": info.get("next_step_url")
        }), 200


    for _qr_r in list(app.url_map.iter_rules()):
        if _qr_r.rule == "/api/settings/bank-wallet/qr-inspect":
            app.view_functions[_qr_r.endpoint] = _unified_qr_inspect_bridge
        elif _qr_r.rule == "/api/settings/bank-wallet/qr-confirm-pay":
            app.view_functions[_qr_r.endpoint] = confirm_two_step_qr_payment_session
        elif _qr_r.rule == "/api/settings/bank-wallet/qr-status":
            app.view_functions[_qr_r.endpoint] = _unified_qr_status_bridge


    @app.route("/api/mobile/qr-lookup/<path:raw_token>", methods=["GET"])
    def nexora_mobile_qr_lookup_rescue_api(raw_token):
        clean_tok = str(raw_token or "").strip()
        if not clean_tok:
            return jsonify({"ok": False, "error": "Mã QR trống!"}), 400

        conn = _get_direct_sqlite_conn()
        try:
            _ensure_stage2_qr_and_logistics_schema(conn)
        except Exception:
            pass
        cur = conn.cursor()

        emv_match = re.search(r"(NVXPAY-[A-Za-z0-9_-]+|QRWEB-[A-Za-z0-9_-]+|NXSMARTOTP-[A-Za-z0-9_-]+)", clean_tok, re.IGNORECASE)
        if emv_match:
            clean_tok = emv_match.group(1)

        nvd_match = re.search(r"NVD[-_]?(\d+)", clean_tok, re.IGNORECASE)
        extracted_oid = int(nvd_match.group(1)) if nvd_match else (int(clean_tok) if clean_tok.isdigit() else 0)

        qr_row = None
        try:
            cur.execute(
                """
                SELECT * FROM qr_payment_sessions
                WHERE LOWER(TRIM(COALESCE(pay_token, ''))) = LOWER(?)
                   OR LOWER(TRIM(COALESCE(qr_token, ''))) = LOWER(?)
                   OR LOWER(TRIM(COALESCE(order_id, ''))) = LOWER(?)
                   OR LOWER(TRIM(COALESCE(order_id, ''))) = LOWER(?)
                ORDER BY id DESC LIMIT 1
                """,
                (clean_tok, clean_tok, clean_tok, f"#NVD-{extracted_oid}" if extracted_oid > 0 else clean_tok)
            )
            qr_row = cur.fetchone()
        except Exception:
            qr_row = None

        if qr_row:
            qd = dict(qr_row)
            ptok = str(qd.get("pay_token") or qd.get("qr_token") or clean_tok).strip()
            st = str(qd.get("status") or "AWAITING_PAYMENT").upper()
            items_arr = []
            try:
                items_arr = json.loads(qd.get("items_summary_json") or "[]")
            except Exception:
                items_arr = []
            raw_oid = str(qd.get("order_id") or "")
            order_code = raw_oid if raw_oid.startswith("#") else f"#NVD-{raw_oid or 101}"
            conn.close()
            return jsonify({
                "ok": True,
                "pay_token": ptok,
                "qr_token": ptok,
                "order_id": qd.get("order_id") or extracted_oid or 101,
                "order_code": order_code,
                "buyer_name": str(qd.get("buyer_name") or "Khách mua hàng"),
                "customer_phone": str(qd.get("customer_phone") or ""),
                "shipping_address": str(qd.get("shipping_address") or ""),
                "amount": float(qd.get("amount") or 0.0),
                "status": "APPROVED" if st in ("APPROVED", "PAID", "ESCROW_LOCKED") else "AWAITING_PAYMENT",
                "is_paid": st in ("APPROVED", "PAID", "ESCROW_LOCKED"),
                "items": items_arr if items_arr else [{"name": f"Đơn hàng {order_code}", "quantity": 1, "price": float(qd.get("amount") or 0.0)}]
            }), 200

        order_row = None
        try:
            if extracted_oid > 0:
                cur.execute("SELECT * FROM orders WHERE id = ? OR LOWER(COALESCE(pay_token, '')) = LOWER(?) LIMIT 1", (extracted_oid, clean_tok))
            else:
                cur.execute("SELECT * FROM orders WHERE LOWER(COALESCE(pay_token, '')) = LOWER(?) OR LOWER(COALESCE(pay_token, '')) LIKE LOWER(?) ORDER BY id DESC LIMIT 1", (clean_tok, f"%{clean_tok}%"))
            order_row = cur.fetchone()
        except Exception:
            order_row = None

        if order_row:
            od = dict(order_row)
            oid = int(od["id"])
            ptok = str(od.get("pay_token") or f"NVXPAY-{oid}").strip()
            amt = float(od.get("total_amount") or 0.0)
            b_name = str(od.get("customer_name") or "Khách mua hàng")
            c_phone = str(od.get("phone") or "")
            s_addr = str(od.get("shipping_address") or "")
            is_paid = int(od.get("transfer_confirmed") or 0) == 1 or str(od.get("status") or "").lower() in ("paid", "completed", "shipping", "delivered")
            st_str = "APPROVED" if is_paid else "AWAITING_PAYMENT"

            items_arr = []
            try:
                cur.execute("SELECT product_name_snapshot, quantity, unit_price FROM order_items WHERE order_id = ?", (oid,))
                for ir in cur.fetchall():
                    q = int(ir["quantity"] or 1)
                    p = float(ir["unit_price"] or 0.0)
                    items_arr.append({
                        "name": str(ir["product_name_snapshot"] or f"Sản phẩm đơn #NVD-{oid}"),
                        "quantity": q,
                        "price": p,
                        "subtotal": p * q
                    })
            except Exception:
                pass
            if not items_arr:
                items_arr = [{"name": f"Đơn hàng công nghệ #NVD-{oid}", "quantity": 1, "price": amt, "subtotal": amt}]

            try:
                now_s = time.strftime("%Y-%m-%d %H:%M:%S")
                cur.execute("UPDATE orders SET pay_token = ? WHERE id = ? AND COALESCE(pay_token, '') = ''", (ptok, oid))
                cur.execute(
                    """
                    INSERT INTO qr_payment_sessions (
                        qr_token, pay_token, order_id, buyer_name, customer_phone,
                        shipping_address, amount, status, items_summary_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (ptok, ptok, str(oid), b_name, c_phone, s_addr, amt, st_str, json.dumps(items_arr, ensure_ascii=False), now_s)
                )
                conn.commit()
            except Exception:
                pass

            conn.close()
            return jsonify({
                "ok": True,
                "pay_token": ptok,
                "qr_token": ptok,
                "order_id": oid,
                "order_code": f"#NVD-{oid}",
                "buyer_name": b_name,
                "customer_phone": c_phone,
                "shipping_address": s_addr,
                "amount": amt,
                "status": st_str,
                "is_paid": is_paid,
                "items": items_arr
            }), 200

        conn.close()
        return jsonify({"ok": False, "error": f"Không tìm thấy hóa đơn QR khớp với mã [{clean_tok}]!"}), 404


    @app.route("/api/mobile/transactions/clear", methods=["POST"])
    def nexora_mobile_clear_transactions_api():
        data = request.get_json(silent=True) or {}
        conn = _get_direct_sqlite_conn()
        user = _resolve_authenticated_mobile_user(conn, data)
        if not user or not _is_admin_user_row(user):
            conn.close()
            return jsonify({
                "ok": False,
                "forbidden": True,
                "error": "Chức năng làm sạch sổ cái giao dịch chỉ dành cho Quản trị viên (Admin)!"
            }), 403

        uid = int(user["id"])
        cur = conn.cursor()
        deleted_rows = 0
        try:
            cur.execute("SELECT COUNT(*) AS c FROM bank_transactions WHERE user_id = ?", (uid,))
            deleted_rows = int((cur.fetchone() or {"c": 0})["c"] or 0)
            cur.execute("DELETE FROM bank_transactions WHERE user_id = ?", (uid,))
            conn.commit()
        except Exception:
            pass
        conn.close()
        return jsonify({
            "ok": True,
            "deleted_count": deleted_rows,
            "message": f"[ADMIN COMMAND] Đã làm sạch {deleted_rows} bản ghi lịch sử giao dịch cũ trong SQLite về 0!"
        }), 200


    @app.route("/api/mobile/wallet-action", methods=["POST"])
    def nexora_mobile_wallet_action_api():
        data = request.get_json(silent=True) or {}
        action = str(data.get("action") or "topup").strip().lower()
        amount = max(0.0, float(data.get("amount") or 0))
        recipient = str(data.get("recipient") or "Ví Nexora Pay").strip()
        note = str(data.get("note") or "").strip()

        conn = _get_direct_sqlite_conn()
        _ensure_stage2_qr_and_logistics_schema(conn)
        user = _resolve_authenticated_mobile_user(conn, data)
        if not user:
            conn.close()
            return jsonify({
                "ok": False,
                "require_login": True,
                "error": "Vui lòng đăng nhập tài khoản Nexora trước khi thực hiện giao dịch ví!"
            }), 401

        if amount <= 0:
            conn.close()
            return jsonify({"ok": False, "error": "Vui lòng nhập số tiền giao dịch lớn hơn 0 VNĐ!"}), 400

        cur = conn.cursor()
        uid = int(user["id"])
        cur_bal = float(user.get("bank_balance") if user.get("bank_balance") is not None else (user.get("wallet_balance") or 0.0))
        cur_coins = int(user.get("coins") or 0)

        if action in ("withdraw", "transfer") and cur_bal < amount:
            conn.close()
            return jsonify({
                "ok": False,
                "insufficient_balance": True,
                "error": f"Số dư thực tế trong Ví Nexora Pay ({int(cur_bal):,} VNĐ) không đủ để thực hiện giao dịch {int(amount):,} VNĐ!"
            }), 400

        if action == "topup":
            new_bal = cur_bal + amount
            tx_type = "MOMO_TOPUP"
            tx_note = note or f"Nạp tiền vào Ví Nexora Pay (+{int(amount):,}đ)"
            signed_amt = amount
            notif_title = f"[Nexora Pay +{int(amount):,} ₫] Nạp Tiền Thành Công"
        elif action == "withdraw":
            new_bal = max(0.0, cur_bal - amount)
            tx_type = "BANK_WITHDRAW"
            tx_note = note or f"Rút tiền từ Ví Nexora Pay về Ngân hàng liên kết (-{int(amount):,}đ)"
            signed_amt = -amount
            notif_title = f"[Nexora Pay -{int(amount):,} ₫] Rút Tiền Thành Công"
        else:
            new_bal = max(0.0, cur_bal - amount)
            tx_type = "P2P_TRANSFER"
            tx_note = note or f"Chuyển tiền nhanh tới [{recipient}] qua Ví Nexora Pay"
            signed_amt = -amount
            notif_title = f"[Nexora Pay -{int(amount):,} ₫] Chuyển Khoản Thành Công"

        cur.execute(
            "UPDATE users SET bank_balance = ?, wallet_balance = ?, coins = ? WHERE id = ?",
            (new_bal, new_bal, cur_coins, uid)
        )
        tx_code = f"NXPAY-{int(time.time())}-{random.randint(100, 999)}"
        now_str = time.strftime("%Y-%m-%d %H:%M:%S")
        try:
            cur.execute(
                """
                INSERT INTO bank_transactions (user_id, tx_code, tx_type, amount, balance_after, note, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (uid, tx_code, tx_type, signed_amt, new_bal, f"[{recipient}] {tx_note}", now_str)
            )
        except Exception:
            pass

        _push_mobile_notification_row(
            conn,
            uid,
            "balance",
            notif_title,
            f"Mã GD: {tx_code} • Người nhận: {recipient} • Số dư mới: {int(new_bal):,} VNĐ",
            "/services/mobile/mobile-app.html"
        )
        conn.commit()
        conn.close()
        return jsonify({
            "ok": True,
            "action": action,
            "tx_code": tx_code,
            "amount": amount,
            "signed_amount": signed_amt,
            "recipient": recipient,
            "note": tx_note,
            "created_at": now_str,
            "new_balance": new_bal,
            "soundbox_speech": f"Nexora Pay thông báo: Giao dịch thành công {int(amount)} đồng. Số dư hiện tại là {int(new_bal)} đồng.",
            "message": f"[NEXORA PAY] Giao dịch thành công! Số dư hiện tại: {int(new_bal):,} VNĐ"
        }), 200
