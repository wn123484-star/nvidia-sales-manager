# -*- coding: utf-8 -*-
"""
microservices/svc_orders/routes.py
============================================================================
Bounded-Context Domain Routes for `svc_orders` (Dedicated DB: SERVICE_DB_SPECS['svc_orders']['db_filename']).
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


def register_svc_orders_routes(app):
    @app.route("/services/shipping/tracking.html", methods=["GET"])
    def _alias_tracking_page():
        target = os.path.join(BASE_DIR, "services", "order_tracking", "tracking.html")
        if os.path.isfile(target):
            return send_file(target, mimetype="text/html")
        return _render_root_error_page(404)


    @app.route("/api/tracking/order-lifecycle", methods=["GET"])
    def get_nvx_order_lifecycle_api():
        q = request.args.get("order_id") or request.args.get("id") or request.args.get("code") or ""
        payload = _build_nvx_order_lifecycle_payload(q)
        return jsonify(payload), 200


    @app.route("/api/tracking/advance-stage", methods=["POST"])
    def advance_nvx_order_logistics_stage_api():
        """
        Chuyển trạng thái vận đơn (Chỉ Quản trị viên / Gian hàng / Shipper;
        hoặc chính chủ đơn COD vừa tạo chuyển sang SELLER_PACKING).
        """
        sess_uid = session.get("user_id")
        if not sess_uid:
            return jsonify({"ok": False, "require_login": True, "error": "Cần đăng nhập để cập nhật trạng thái vận đơn!"}), 401

        data = request.get_json(silent=True) or {}
        q = data.get("order_id") or data.get("id") or data.get("code") or ""
        target_stage = str(data.get("target_stage") or "").strip().upper()

        cur_info = _build_nvx_order_lifecycle_payload(q)
        oid = int(cur_info["order_id"])

        conn_chk = _get_direct_sqlite_conn()
        u_chk = conn_chk.execute("SELECT role FROM users WHERE id = ? LIMIT 1", (int(sess_uid),)).fetchone()
        o_chk = conn_chk.execute("SELECT buyer_id, logistics_stage FROM orders WHERE id = ? LIMIT 1", (oid,)).fetchone()
        conn_chk.close()

        u_role = str(u_chk["role"] or "buyer").strip().lower() if u_chk else "buyer"
        is_owner_cod = (
            o_chk is not None
            and int(o_chk["buyer_id"] or 0) == int(sess_uid)
            and target_stage == "SELLER_PACKING"
            and str(o_chk["logistics_stage"] or "").upper() in ("", "AWAITING_PAYMENT", "ESCROW_LOCKED")
        )
        if u_role not in ("admin", "seller", "shipper") and not is_owner_cod:
            return jsonify({"ok": False, "forbidden": True, "error": "HTTP 403: Chỉ Quản trị viên hoặc Đơn vị vận chuyển mới có quyền chuyển nhanh trạng thái giao hàng!"}), 403

        ordered_keys = ["AWAITING_PAYMENT", "ESCROW_LOCKED", "SELLER_PACKING", "NVX_IN_TRANSIT", "DELIVERED_INSPECTING", "COMPLETED"]

        if not target_stage or target_stage == "NEXT":
            cur_st = cur_info["logistics_stage"]
            if cur_st in ordered_keys:
                idx = ordered_keys.index(cur_st)
                target_stage = ordered_keys[min(len(ordered_keys) - 1, idx + 1)]
            else:
                target_stage = "DELIVERED_INSPECTING"

        status_map = {
            "AWAITING_PAYMENT": ("awaiting_payment", "awaiting_payment", 0),
            "ESCROW_LOCKED": ("processing", "holding", 1),
            "SELLER_PACKING": ("packing", "holding", 1),
            "NVX_IN_TRANSIT": ("shipping", "holding", 1),
            "DELIVERED_INSPECTING": ("delivered", "holding", 1),
            "COMPLETED": ("completed", "released", 1)
        }
        new_status, new_escrow, tf_conf = status_map.get(target_stage, ("processing", "holding", 1))

        conn = _get_direct_sqlite_conn()
        _ensure_stage2_qr_and_logistics_schema(conn)
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE orders
            SET logistics_stage = ?, status = ?, escrow_status = ?, transfer_confirmed = ?
            WHERE id = ?
            """,
            (target_stage, new_status, new_escrow, tf_conf, oid)
        )
        conn.commit()
        conn.close()

        updated = _build_nvx_order_lifecycle_payload(oid)
        updated["message"] = f"⚡ Đã chuyển trạng thái vận đơn {updated['tracking_code']} ({updated['order_code']}) sang [{target_stage}]!"
        return jsonify(updated), 200


    @app.route("/api/tracking/confirm-delivery", methods=["POST"])
    def confirm_nvx_delivery_and_release_escrow_api():
        """
        Bước Đồng kiểm 1: Khách bấm [✅ Xác Nhận Nhận Hàng & Giải Ngân Cho Shop] -> Chuyển sang COMPLETED.
        """
        data = request.get_json(silent=True) or {}
        q = data.get("order_id") or data.get("id") or data.get("code") or ""
        cur_info = _build_nvx_order_lifecycle_payload(q)
        oid = int(cur_info["order_id"])
        total_amt = float(cur_info["total_amount"] or 0)

        conn = _get_direct_sqlite_conn()
        _ensure_stage2_qr_and_logistics_schema(conn)
        cur = conn.cursor()

        now_str = time.strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            """
            UPDATE orders
            SET logistics_stage = 'COMPLETED',
                status = 'completed',
                escrow_status = 'released',
                transfer_confirmed = 1,
                confirmed_at = COALESCE(NULLIF(confirmed_at, ''), ?)
            WHERE id = ?
            """,
            (now_str, oid)
        )

        # Giải ngân vào ví Seller
        cur.execute("SELECT seller_id FROM order_items WHERE order_id = ? LIMIT 1", (oid,))
        s_row = cur.fetchone()
        seller_id = int(s_row["seller_id"]) if s_row and s_row["seller_id"] else 2
        cur.execute(
            "UPDATE users SET wallet_balance = COALESCE(wallet_balance, 0) + ?, bank_balance = COALESCE(bank_balance, 0) + ? WHERE id = ?",
            (total_amt, total_amt, seller_id)
        )
        conn.commit()
        conn.close()

        updated = _build_nvx_order_lifecycle_payload(oid)
        updated["message"] = f"✅ Đã xác nhận đồng kiểm hài lòng! Quỹ Bảo Lãnh Escrow đã giải ngân {int(total_amt):,} ₫ cho Gian hàng và kích hoạt Bảo hành điện tử 36 tháng."
        return jsonify(updated), 200


    @app.route("/api/tracking/request-return-refund", methods=["POST"])
    def request_nvx_return_and_atomic_refund_api():
        """
        Bước Đồng kiểm 2: Khách bấm [🔄 Yêu Cầu Hoàn Đơn & Hoàn Tiền 100%]
        - Hỗ trợ cấp mã thu hồi NVX-RET-xxxx và hoàn tất thu hồi -> Đổi sang REFUNDED,
          cộng hoàn trả 100% tiền về lại Ví NVIDIA Pay của khách hàng và cộng trả lại tồn kho stock cho sản phẩm.
        """
        data = request.get_json(silent=True) or {}
        q = data.get("order_id") or data.get("id") or data.get("code") or ""
        reason = str(data.get("reason") or data.get("return_reason") or "Sản phẩm phát sinh lỗi kỹ thuật / Không đúng cam kết đồng kiểm SOP-01").strip()
        step_mode = str(data.get("step") or data.get("stage") or "complete").strip().lower()

        cur_info = _build_nvx_order_lifecycle_payload(q)
        oid = int(cur_info["order_id"])
        buyer_id = int(cur_info["buyer_id"] or 13)
        refund_amount = float(cur_info["total_amount"] or 0)
        if refund_amount <= 0:
            refund_amount = float(cur_info["subtotal_amount"] or 1890000)

        conn = _get_direct_sqlite_conn()
        _ensure_stage2_qr_and_logistics_schema(conn)
        cur = conn.cursor()

        ret_code = str(cur_info.get("return_tracking_code") or "").strip()
        if not ret_code:
            ret_code = f"NVX-RET-{oid}-{random.randint(1000, 9999)}"

        if step_mode == "issue_code":
            cur.execute(
                """
                UPDATE orders
                SET logistics_stage = 'RETURN_PROCESSING',
                    status = 'return_processing',
                    return_reason = ?,
                    return_tracking_code = ?
                WHERE id = ?
                """,
                (reason, ret_code, oid)
            )
            conn.commit()
            conn.close()
            updated = _build_nvx_order_lifecycle_payload(oid)
            updated["return_code"] = ret_code
            updated["return_tracking_code"] = ret_code
            updated["message"] = f"📦 Đã cấp Mã Thu Hồi Hoàn Đơn [{ret_code}]! Bấm 'Xác Nhận Hoàn Tất Thu Hồi & Hoàn Tiền 100%' để nhận lại tiền ngay."
            return jsonify(updated), 200

        # Nếu đơn chưa hoàn tiền trước đó -> Thực hiện giao dịch nguyên tử (ATOMIC): Hoàn tiền 100% + Cộng lại tồn kho stock
        was_already_refunded = (str(cur_info.get("logistics_stage") or "").upper() == "REFUNDED")
        restored_items_summary = []

        if not was_already_refunded:
            cur.execute(
                """
                UPDATE orders
                SET logistics_stage = 'REFUNDED',
                    status = 'refunded',
                    escrow_status = 'refunded',
                    return_reason = ?,
                    return_tracking_code = ?,
                    refunded_amount = ?
                WHERE id = ?
                """,
                (reason, ret_code, refund_amount, oid)
            )

            # 1. Cộng hoàn trả 100% tiền về Ví NVIDIA Pay của khách hàng
            cur.execute(
                """
                UPDATE users
                SET bank_balance = COALESCE(bank_balance, 0) + ?,
                    coins = COALESCE(coins, 0) + ?,
                    wallet_balance = COALESCE(wallet_balance, 0) + ?
                WHERE id = ?
                """,
                (refund_amount, int(refund_amount), refund_amount, buyer_id)
            )

            # 2. Cộng trả lại số lượng tồn kho (stock) cho từng sản phẩm trong đơn
            cur.execute("SELECT product_id, quantity, product_name_snapshot FROM order_items WHERE order_id = ?", (oid,))
            for item_r in cur.fetchall():
                pid = int(item_r["product_id"] or 0)
                qty = max(1, int(item_r["quantity"] or 1))
                if pid > 0:
                    cur.execute(
                        "UPDATE products SET stock = COALESCE(stock, 0) + ?, sold_count = MAX(0, COALESCE(sold_count, 0) - ?) WHERE id = ?",
                        (qty, qty, pid)
                    )
                    cur.execute("SELECT stock, name FROM products WHERE id = ?", (pid,))
                    p_after = cur.fetchone()
                    if p_after:
                        restored_items_summary.append({
                            "product_id": pid,
                            "name": str(p_after["name"]),
                            "restored_qty": qty,
                            "new_stock": int(p_after["stock"] or 0)
                        })

            # 3. Ghi sổ cái giao dịch hoàn tiền tại Ngân hàng số NVIDIA Pay
            now_str = time.strftime("%Y-%m-%d %H:%M:%S")
            try:
                cur.execute(
                    """
                    INSERT INTO bank_transactions (user_id, tx_type, amount, recipient_name, recipient_acc, note, status, created_at)
                    VALUES (?, 'REFUND_ESCROW', ?, ?, 'NVIDIA-PAY-WALLET', ?, 'SUCCESS', ?)
                    """,
                    (
                        buyer_id,
                        refund_amount,
                        cur_info["customer_name"],
                        f"Hoàn tiền 100% Đơn hàng #NVD-{oid} (Mã thu hồi: {ret_code} | Lý do: {reason})",
                        now_str
                    )
                )
            except Exception:
                pass

        conn.commit()
        conn.close()

        updated = _build_nvx_order_lifecycle_payload(oid)
        updated["restored_items"] = restored_items_summary
        updated["refunded_amount"] = refund_amount
        updated["refund_amount"] = refund_amount
        updated["return_tracking_code"] = ret_code
        updated["return_code"] = ret_code
        updated["new_wallet_balance"] = updated.get("buyer_wallet_balance")
        updated["message"] = (
            f"🔄 Đã hoàn tất thu hồi ({ret_code}) & chuyển đơn #NVD-{oid} sang REFUNDED! "
            f"Đã cộng hoàn trả 100% ({int(refund_amount):,} ₫) về Ví NVIDIA Pay của khách hàng và cộng lại tồn kho sản phẩm!"
        )
        return jsonify(updated), 200


    @app.route("/api/order-tracking/waybill-detail", methods=["GET"])
    @app.route("/api/orders/waybill-detail", methods=["GET"])
    def nexora_v18_order_waybill_detail_api():
        raw_query = str(
            request.args.get("order_id")
            or request.args.get("code")
            or request.args.get("tracking_code")
            or request.args.get("pay_token")
            or ""
        ).strip()
        req_uid = request.args.get("user_id", type=int) or 0

        conn = _get_direct_sqlite_conn()
        _ensure_nexora_v18_backend_schema(conn)
        cur = conn.cursor()

        extracted_oid = 0
        if raw_query:
            if raw_query.isdigit():
                extracted_oid = int(raw_query)
            else:
                m_oid = re.search(r"NVD[-_]?(\d+)", raw_query, re.IGNORECASE)
                if m_oid:
                    extracted_oid = int(m_oid.group(1))
                else:
                    m_nx = re.search(r"NXVN\d{8}(\d+)", raw_query, re.IGNORECASE)
                    if m_nx:
                        extracted_oid = int(m_nx.group(1))

        all_orders_summary = []
        try:
            cur.execute(
                """
                SELECT id, buyer_id, customer_name, phone, shipping_address, total_amount,
                       status, escrow_status, logistics_stage, transfer_confirmed, pay_token, created_at
                FROM orders
                WHERE LOWER(COALESCE(customer_name, '')) NOT LIKE '%autotest%'
                  AND LOWER(COALESCE(customer_name, '')) NOT LIKE '%nivida%'
                ORDER BY
                    CASE WHEN ? > 0 AND buyer_id = ? THEN 0 ELSE 1 END ASC,
                    id DESC
                LIMIT 30
                """,
                (req_uid, req_uid)
            )
            for r in cur.fetchall():
                od = dict(r)
                oid_num = int(od["id"])
                all_orders_summary.append({
                    "id": oid_num,
                    "order_code": f"#NVD-{oid_num}",
                    "tracking_code": f"NXVN20261116{oid_num:04d}B",
                    "customer_name": str(od.get("customer_name") or "Khách hàng Nexora"),
                    "total_amount": float(od.get("total_amount") or 0.0),
                    "status": str(od.get("status") or "processing"),
                    "created_at": str(od.get("created_at") or "")
                })
        except Exception:
            all_orders_summary = []

        target_order = None
        try:
            if extracted_oid > 0:
                cur.execute("SELECT * FROM orders WHERE id = ? LIMIT 1", (extracted_oid,))
                r = cur.fetchone()
                if r:
                    target_order = dict(r)
            if not target_order and raw_query:
                cur.execute(
                    """
                    SELECT * FROM orders
                    WHERE LOWER(COALESCE(pay_token, '')) = LOWER(?)
                       OR LOWER(COALESCE(pay_token, '')) LIKE LOWER(?)
                    ORDER BY id DESC LIMIT 1
                    """,
                    (raw_query, f"%{raw_query}%")
                )
                r = cur.fetchone()
                if r:
                    target_order = dict(r)
            if not target_order and all_orders_summary:
                first_id = int(all_orders_summary[0]["id"])
                cur.execute("SELECT * FROM orders WHERE id = ? LIMIT 1", (first_id,))
                r = cur.fetchone()
                if r:
                    target_order = dict(r)
        except Exception:
            target_order = None

        if not target_order:
            conn.close()
            return jsonify({
                "ok": False,
                "error": "Chưa tìm thấy đơn hàng nào trong cơ sở dữ liệu!",
                "orders_list": all_orders_summary
            }), 404

        oid = int(target_order["id"])
        order_code = f"#NVD-{oid}"
        tracking_code = f"NXVN20261116{oid:04d}B"
        pay_token = str(target_order.get("pay_token") or f"NVXPAY-{oid}").strip()

        items_list = []
        total_qty = 0
        total_weight_g = 0
        primary_brand = "NEXORA"
        primary_seller_id = 1

        try:
            cur.execute(
                """
                SELECT oi.product_id, oi.product_name_snapshot, oi.quantity, oi.unit_price,
                       p.name AS db_prod_name, p.brand AS db_brand, p.category AS db_category,
                       p.seller_id AS db_seller_id, p.warranty_months AS db_warranty_months
                FROM order_items oi
                LEFT JOIN products p ON oi.product_id = p.id
                WHERE oi.order_id = ?
                """,
                (oid,)
            )
            for ir in cur.fetchall():
                ird = dict(ir)
                pid = int(ird.get("product_id") or 1)
                qty = max(1, int(ird.get("quantity") or 1))
                u_price = float(ird.get("unit_price") or 0.0)
                raw_pname = str(ird.get("db_prod_name") or ird.get("product_name_snapshot") or f"Thiết bị Công nghệ #{pid}").strip()
                raw_brand = str(ird.get("db_brand") or "").strip()

                if not raw_brand or raw_brand.lower() == "nivida":
                    raw_brand = "NVIDIA"
                    for cand_b in ("ASUS ROG", "MSI", "GIGABYTE", "CORSAIR", "KINGSTON", "SAMSUNG", "INTEL", "AMD", "LOGITECH", "RAZER", "APPLE", "SONY", "LG", "DELL"):
                        if cand_b.lower() in raw_pname.lower():
                            raw_brand = cand_b
                            break

                if raw_pname.lower().startswith(raw_brand.lower()):
                    full_display_name = f"[{raw_brand.upper()}] {raw_pname}"
                else:
                    full_display_name = f"[{raw_brand.upper()}] {raw_pname}"

                cat_low = str(ird.get("db_category") or "gpu").lower()
                unit_w = 1350 if cat_low in ("gpu", "laptop", "monitor", "pc") else (650 if cat_low in ("mainboard", "psu", "cpu") else 320)
                total_weight_g += unit_w * qty
                total_qty += qty

                if len(items_list) == 0:
                    primary_brand = raw_brand.upper()
                    if ird.get("db_seller_id"):
                        primary_seller_id = int(ird["db_seller_id"])

                items_list.append({
                    "product_id": pid,
                    "brand": raw_brand.upper(),
                    "product_name": raw_pname,
                    "full_branded_name": full_display_name,
                    "category": cat_low,
                    "warranty_months": int(ird.get("db_warranty_months") or 36),
                    "quantity": qty,
                    "unit_price": u_price,
                    "subtotal": u_price * qty
                })
        except Exception:
            items_list = []

        if not items_list:
            try:
                cur.execute(
                    "SELECT items_summary_json FROM qr_payment_sessions WHERE order_id = ? OR pay_token = ? ORDER BY id DESC LIMIT 1",
                    (str(oid), pay_token)
                )
                qr_r = cur.fetchone()
                if qr_r and qr_r["items_summary_json"]:
                    parsed_qr_items = json.loads(qr_r["items_summary_json"])
                    for idx_q, qit in enumerate(parsed_qr_items):
                        q_name = str(qit.get("name") or f"Sản phẩm đơn {order_code}").strip()
                        q_qty = max(1, int(qit.get("quantity") or 1))
                        q_price = float(qit.get("price") or target_order.get("total_amount") or 0.0)
                        q_brand = "NVIDIA"
                        for cand_b in ("ASUS ROG", "MSI", "GIGABYTE", "CORSAIR", "KINGSTON", "SAMSUNG", "INTEL", "AMD", "LOGITECH", "RAZER"):
                            if cand_b.lower() in q_name.lower():
                                q_brand = cand_b
                                break
                        total_qty += q_qty
                        total_weight_g += 850 * q_qty
                        if idx_q == 0:
                            primary_brand = q_brand
                        items_list.append({
                            "product_id": idx_q + 1,
                            "brand": q_brand,
                            "product_name": q_name,
                            "full_branded_name": f"[{q_brand}] {q_name}",
                            "category": "gpu",
                            "warranty_months": 36,
                            "quantity": q_qty,
                            "unit_price": q_price,
                            "subtotal": q_price * q_qty
                        })
            except Exception:
                pass

        if not items_list:
            try:
                cur.execute("SELECT id, name, brand, category, price, seller_id, warranty_months FROM products ORDER BY id ASC LIMIT 1")
                p_fallback = cur.fetchone()
                if p_fallback:
                    pf = dict(p_fallback)
                    b_str = str(pf.get("brand") or "NVIDIA").upper()
                    if b_str == "NIVIDA":
                        b_str = "NVIDIA"
                    p_name = str(pf.get("name") or "GeForce RTX 4070 Super Founders Edition")
                    primary_brand = b_str
                    primary_seller_id = int(pf.get("seller_id") or 1)
                    total_qty = 1
                    total_weight_g = 1420
                    items_list.append({
                        "product_id": int(pf["id"]),
                        "brand": b_str,
                        "product_name": p_name,
                        "full_branded_name": f"[{b_str}] {p_name}",
                        "category": str(pf.get("category") or "gpu"),
                        "warranty_months": int(pf.get("warranty_months") or 36),
                        "quantity": 1,
                        "unit_price": float(target_order.get("total_amount") or pf.get("price") or 0.0),
                        "subtotal": float(target_order.get("total_amount") or pf.get("price") or 0.0)
                    })
            except Exception:
                pass

        seller_store_name = f"Nexora {primary_brand} Official Flagship Store"
        seller_address = "Khu Công Nghệ Cao Hòa Lạc / Lô E2a-7 Đường D1 Khu CNC, TP. Thủ Đức (Kho Tổng Kiểm Định SOP-01)"
        seller_phone = "1900 6885 - 0988.000.111"
        try:
            cur.execute("SELECT store_name, company_name, full_name, phone, address, shipping_address FROM users WHERE id = ? LIMIT 1", (primary_seller_id,))
            s_row = cur.fetchone()
            if s_row:
                sd = dict(s_row)
                cand_s_name = str(sd.get("store_name") or sd.get("company_name") or "").strip()
                if cand_s_name and "nivida" not in cand_s_name.lower():
                    seller_store_name = f"{cand_s_name} ({primary_brand} Authorized)"
                if sd.get("phone"):
                    seller_phone = str(sd["phone"])
                if sd.get("address") or sd.get("shipping_address"):
                    seller_address = str(sd.get("address") or sd.get("shipping_address"))
        except Exception:
            pass

        buyer_name = str(target_order.get("customer_name") or "Khách hàng Nexora").strip()
        buyer_phone = str(target_order.get("phone") or "").strip()
        buyer_addr = str(target_order.get("shipping_address") or "").strip()
        buyer_uid = int(target_order.get("buyer_id") or 0)

        if (not buyer_phone or not buyer_addr) and buyer_uid > 0:
            try:
                cur.execute("SELECT full_name, phone, shipping_address, address FROM users WHERE id = ? LIMIT 1", (buyer_uid,))
                b_row = cur.fetchone()
                if b_row:
                    bd = dict(b_row)
                    if not buyer_phone:
                        buyer_phone = str(bd.get("phone") or "0912.345.678")
                    if not buyer_addr:
                        buyer_addr = str(bd.get("shipping_address") or bd.get("address") or "")
            except Exception:
                pass

        if not buyer_phone:
            buyer_phone = "0912.888.999"
        if not buyer_addr:
            buyer_addr = "Số 1 Đại Cồ Việt, Quận Hai Bà Trưng, TP. Hà Nội (Giao giờ hành chính)"
        buyer_addr = re.sub(r"\s*\([^)]*(?:Đấu Thầu Ngược|RFQ)[^)]*\)", "", buyer_addr, flags=re.I).strip()
        buyer_addr = buyer_addr.replace("Đấu Thầu Ngược", "").replace("RFQ", "").strip(" -•,")

        addr_low = buyer_addr.lower()
        if any(k in addr_low for k in ("hồ chí minh", "hcm", "sài gòn", "gò vấp", "tân bình", "quận 1", "thủ đức", "quận 7")):
            sorting_code = f"SG-51-03-GV{(oid % 89) + 10:02d}"
        elif any(k in addr_low for k in ("đà nẵng", "hải châu", "sơn trà")):
            sorting_code = f"DN-43-02-HC{(oid % 89) + 10:02d}"
        else:
            sorting_code = f"HN-01-03-NX{(oid % 89) + 10:02d}"

        total_amount = float(target_order.get("total_amount") or 0.0)
        is_escrow_paid = int(target_order.get("transfer_confirmed") or 0) == 1 or str(target_order.get("status") or "").lower() in ("paid", "completed", "shipping", "delivered")
        cod_collect_amount = 0.0 if is_escrow_paid else total_amount

        created_raw = str(target_order.get("created_at") or time.strftime("%Y-%m-%d %H:%M:%S"))
        conn.close()

        host_origin = request.host_url.rstrip("/")
        qr_tracking_url = f"{host_origin}/services/order_tracking/tracking.html?order_id={oid}&code=NVD-{oid}&pay_token={pay_token}"

        return jsonify({
            "ok": True,
            "waybill": {
                "order_id": oid,
                "order_code": order_code,
                "bar_order_code": f"261116NVD{oid:04d}M",
                "tracking_code": tracking_code,
                "pay_token": pay_token,
                "sorting_code": sorting_code,
                "created_at": created_raw,
                "package_weight_grams": max(350, total_weight_g),
                "total_quantity": max(1, total_qty),
                "total_amount": total_amount,
                "is_escrow_paid": is_escrow_paid,
                "cod_collect_amount": cod_collect_amount,
                "primary_brand": primary_brand,
                "seller": {
                    "store_name": seller_store_name,
                    "address": seller_address,
                    "phone": seller_phone
                },
                "buyer": {
                    "name": buyer_name,
                    "address": buyer_addr,
                    "phone": buyer_phone
                },
                "items": items_list,
                "qr_tracking_url": qr_tracking_url,
                "delivery_note": "Hỗ trợ Đồng kiểm 24H SOP-01 (Quét QR trên phiếu để xem đơn & kích hoạt Hộ chiếu Bảo hành); Chuyển hoàn sau 3 lần phát; Lưu kho tối đa 5 ngày."
            },
            "orders_list": all_orders_summary
        }), 200
