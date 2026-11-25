# -*- coding: utf-8 -*-
"""
microservices/svc_warranty/routes.py
============================================================================
Bounded-Context Domain Routes for `svc_warranty` (Dedicated DB: SERVICE_DB_SPECS['svc_warranty']['db_filename']).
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


def register_svc_warranty_routes(app):
    _boot_nexora_v18_schema_on_startup()


    @app.route("/api/blockchain/device-passport", methods=["GET"])
    def get_sha256_blockchain_device_passport_api():
        """
        Hộ Chiếu Thiết Bị Chuỗi Băm Bất Biến (SHA-256 Blockchain Device Passport):
        Genesis Block -> Factory QA -> Escrow Order -> Warranty Activation.
        """
        pid = request.args.get("product_id", type=int) or 1
        raw_oid = str(request.args.get("order_id") or "101").replace("#NVD-", "").replace("NVD-", "").strip()

        conn = _get_direct_sqlite_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM products WHERE id = ?", (pid,))
        p_row = cur.fetchone()
        if not p_row:
            cur.execute("SELECT * FROM products ORDER BY id ASC LIMIT 1")
            p_row = cur.fetchone()
        prod = dict(p_row) if p_row else {"id": pid, "name": "NVIDIA GeForce RTX Hardware", "brand": "NVIDIA", "price": 25900000}
        conn.close()

        pname = str(prod.get("name") or f"Thiết bị #{pid}")
        brand = str(prod.get("brand") or "NVIDIA")
        serial_no = f"NVX-SN-{brand[:3].upper()}-{int(prod.get('id') or 1):04d}-{hashlib.sha256(pname.encode('utf-8')).hexdigest()[:8].upper()}"

        raw_blocks_spec = [
            (
                1, "GENESIS_BLOCK", "Block #1: Xuất Xưởng Chính Hãng & Cấp Serial Thiết Bị",
                f"Nhà máy {brand} Global Manufacturing",
                f"Khởi tạo Serial phần cứng [{serial_no}] cho [{pname}] • Chứng nhận CO/CQ chính ngạch."
            ),
            (
                2, "FACTORY_QA_NVX", "Block #2: Kiểm Định Chất Lượng 12 Bước Tại Kho Tổng NVX",
                "Trung Tâm Kiểm Định Phần Cứng NVX Express (Q.9)",
                f"Vượt qua bài kiểm tra Stress-Test nhiệt độ, xung nhịp & dán tem niêm phong chống giả QR SOP-01."
            ),
            (
                3, "ESCROW_CONTRACT", "Block #3: Khóa Quỹ Bảo Lãnh Thanh Toán Escrow & Lưu Vết Chính Sách",
                "Hợp Đồng Thông Minh NVIDIA Pay Escrow",
                f"Bảo vệ 100% giá trị giao dịch cho đơn #NVD-{raw_oid} • Bất biến hóa bản chụp chính sách tại thời điểm mua."
            ),
            (
                4, "WARRANTY_ACTIVATION", "Block #4: Kích Hoạt Hộ Chiếu Bảo Hành Điện Tử 36 Tháng 1 Đổi 1",
                "Hệ Thống Bảo Hành Chuỗi Khối Nexora Mall",
                f"Bảo hành chính hãng 36 tháng cho Serial [{serial_no}] • Hỗ trợ Trọng tài AI đối chiếu tự động."
            )
        ]

        chain = []
        prev_hash = "0" * 64
        for idx, code, title, actor, payload_desc in raw_blocks_spec:
            block_input = f"{idx}|{code}|{serial_no}|{prev_hash}|{payload_desc}"
            blk_hash = hashlib.sha256(block_input.encode("utf-8")).hexdigest()
            chain.append({
                "block_index": idx,
                "stage_code": code,
                "title": title,
                "actor": actor,
                "payload_summary": payload_desc,
                "previous_hash": prev_hash,
                "block_hash": blk_hash,
                "short_hash": f"0x{blk_hash[:10]}...{blk_hash[-8:]}",
                "verified": True
            })
            prev_hash = blk_hash

        return jsonify({
            "ok": True,
            "verified": True,
            "hash_algorithm": "SHA-256 (Immutable Hash Chain)",
            "product_id": int(prod.get("id") or pid),
            "product_name": pname,
            "brand": brand,
            "device_serial": serial_no,
            "root_merkle_hash": chain[-1]["block_hash"],
            "chain": chain
        }), 200


    @app.route("/api/mobile/hardware-garage", methods=["GET"])
    def nexora_mobile_hardware_garage_api():
        conn = _get_direct_sqlite_conn()
        user = _resolve_authenticated_mobile_user(conn)
        if not user:
            conn.close()
            return jsonify({
                "ok": False,
                "require_login": True,
                "garage_items": [],
                "bookings": [],
                "error": "Vui lòng đăng nhập để mở Tủ Thiết Bị & Thẻ Bảo Hành Số SHA-256!"
            }), 401

        garage_items, bookings = _sync_and_get_user_hardware_garage(conn, user)
        conn.close()
        return jsonify({
            "ok": True,
            "user_id": int(user["id"]),
            "garage_items": garage_items,
            "bookings": bookings
        }), 200


    @app.route("/api/mobile/hardware-garage/book-service", methods=["POST"])
    def nexora_mobile_hardware_garage_book_service_api():
        data = request.get_json(silent=True) or {}
        conn = _get_direct_sqlite_conn()
        user = _resolve_authenticated_mobile_user(conn, data)
        if not user:
            conn.close()
            return jsonify({"ok": False, "require_login": True, "error": "Vui lòng đăng nhập để đặt lịch bảo hành tận nơi 2H!"}), 401

        uid = int(user["id"])
        garage_id = int(data.get("garage_id") or 1)
        serial_no = str(data.get("serial_no") or f"NX-SN-2026-{uid:02d}001").strip()
        service_type = str(data.get("service_type") or "Vệ sinh tản nhiệt & Tra keo kim loại lỏng tận nơi 2H").strip()
        schedule_time = str(data.get("schedule_time") or "Hôm nay (Khung giờ 14:00 - 16:00)").strip()
        address = str(data.get("address") or user.get("shipping_address") or user.get("address") or "Hà Nội / TP.HCM").strip()
        note = str(data.get("note") or "Kỹ thuật viên mang theo bộ đo xung nhịp & tem niêm phong SOP-01").strip()
        booking_code = f"NXCARE-{int(time.time()) % 1000000}"
        now_str = time.strftime("%Y-%m-%d %H:%M:%S")

        cur = conn.cursor()
        try:
            cur.execute(
                """
                INSERT INTO warranty_service_bookings (
                    booking_code, user_id, garage_id, serial_no, service_type,
                    schedule_time, address, note, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'CONFIRMED', ?)
                """,
                (booking_code, uid, garage_id, serial_no, service_type, schedule_time, address, note, now_str)
            )
            conn.commit()
        except Exception:
            pass

        _push_mobile_notification_row(
            conn,
            uid,
            "balance",
            f"[NEXORA CARE 2H] Đã Xác Nhận Lịch Bảo Hành #{booking_code}",
            f"Thiết bị S/N [{serial_no}] • Dịch vụ: {service_type} • Thời gian: {schedule_time}",
            "/services/mobile/mobile-app.html"
        )
        garage_items, bookings = _sync_and_get_user_hardware_garage(conn, user)
        conn.close()
        return jsonify({
            "ok": True,
            "booking_code": booking_code,
            "serial_no": serial_no,
            "service_type": service_type,
            "schedule_time": schedule_time,
            "bookings": bookings,
            "message": f"[NEXORA CARE 2H] Đã đặt lịch [{service_type}] cho S/N {serial_no} (Mã hẹn: {booking_code})!"
        }), 200


    @app.route("/api/mobile/ai-trade-in-valuation", methods=["POST"])
    def nexora_v18_ai_trade_in_valuation_api():
        import base64
        import io
        data = request.get_json(silent=True) or {}
        conn = _get_direct_sqlite_conn()
        _ensure_nexora_v18_backend_schema(conn)

        user = None
        if flask.session.get("user_id"):
            try:
                u_s = conn.execute("SELECT * FROM users WHERE id = ? LIMIT 1", (int(flask.session.get("user_id")),)).fetchone()
                if u_s:
                    user = dict(u_s)
            except Exception:
                user = None
        if not user and (request.headers.get("Authorization") or request.headers.get("X-Nexora-Token")):
            try:
                if "_resolve_authenticated_mobile_user" in globals():
                    user = _resolve_authenticated_mobile_user(conn, {})
            except Exception:
                user = None

        # Strict RBAC: never allow unauthenticated callers to forge another user's user_id
        uid = int(user["id"]) if user else 0
        uname = str((user.get("username") or user.get("full_name")) if user else "guest_preview").strip()
        device_hint = str(data.get("device_hint") or "").strip()
        serial_no = str(data.get("serial_no") or "").strip().upper()
        condition_choice = str(data.get("condition_choice") or "like_new").strip().lower()
        image_b64_raw = str(data.get("image_base64") or "").strip()

        verified_sn_row = None
        if serial_no:
            try:
                sn_q = conn.execute(
                    "SELECT * FROM user_hardware_garage WHERE UPPER(TRIM(serial_no)) = ? LIMIT 1",
                    (serial_no,)
                ).fetchone()
                if sn_q:
                    sn_d = dict(sn_q)
                    if uid > 0 and (int(sn_d.get("user_id") or 0) == uid or str((user or {}).get("role") or "").lower() == "admin"):
                        verified_sn_row = sn_d
                        if not device_hint:
                            device_hint = str(sn_d.get("product_name") or "").strip()
            except Exception:
                verified_sn_row = None

        if not image_b64_raw and not device_hint:
            conn.close()
            return jsonify({
                "ok": False,
                "error": "Vui lòng cung cấp ảnh thiết bị, mã Serial S/N hoặc tên thiết bị cần định giá!"
            }), 400

        clean_b64 = image_b64_raw
        if "," in clean_b64 and clean_b64.startswith("data:"):
            clean_b64 = clean_b64.split(",", 1)[1].strip()

        img_bytes = b""
        if clean_b64:
            try:
                pad_len = (4 - len(clean_b64) % 4) % 4
                img_bytes = base64.b64decode(clean_b64 + ("=" * pad_len))
            except Exception:
                img_bytes = b""

        if img_bytes:
            try:
                import rembg
                stripped_bytes = rembg.remove(img_bytes)
                if stripped_bytes:
                    img_bytes = stripped_bytes
            except ImportError:
                pass
            except Exception:
                pass

        pil_img = None
        if img_bytes:
            try:
                from PIL import Image
                pil_img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
                pil_img.thumbnail((1024, 1024))
            except ImportError:
                pil_img = None
            except Exception:
                pil_img = None

        ai_parsed = None
        gemini_key = _resolve_gemini_api_key_from_env()
        if gemini_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=gemini_key)
                sys_prompt = (
                    "Phân tích ảnh linh kiện/đồ công nghệ này. Hãy nhận diện (Hãng, Model), "
                    "phân tích ngoại hình (Grade S, A, B, C - vết xước/móp) và định giá (Price) bằng VNĐ sát giá thị trường Việt Nam. "
                    "Trả về duy nhất 1 chuỗi JSON hợp lệ với các khóa: "
                    "brand (string), model (string), category (gpu/cpu/laptop/monitor/ram/mainboard/storage/gear), "
                    "condition_grade (Grade S / Grade A / Grade B / Grade C), "
                    "condition_label (mô tả ngắn độ mới %), "
                    "defect_notes (nhận xét chi tiết ngoại hình/vết xước/bụi/ốc), "
                    "market_new_price (số nguyên VNĐ), "
                    "suggested_trade_in_price (số nguyên VNĐ), "
                    "escrow_bonus_subsidies (số nguyên VNĐ trợ giá thu cũ lên đời)."
                )
                if device_hint:
                    sys_prompt += f" Gợi ý từ người dùng: {device_hint}."

                model_names = ["gemini-2.5-flash", "gemini-1.5-pro", "gemini-1.5-flash"]
                for m_name in model_names:
                    try:
                        model_inst = genai.GenerativeModel(m_name)
                        if pil_img is not None:
                            resp = model_inst.generate_content([sys_prompt, pil_img])
                        elif img_bytes:
                            resp = model_inst.generate_content([
                                sys_prompt,
                                {"mime_type": "image/jpeg", "data": img_bytes}
                            ])
                        else:
                            resp = model_inst.generate_content(sys_prompt)

                        raw_text = str(getattr(resp, "text", "") or "").strip()
                        if raw_text:
                            json_match = re.search(r"\{[\s\S]*\}", raw_text)
                            cand_str = json_match.group(0) if json_match else raw_text
                            parsed_obj = json.loads(cand_str)
                            if isinstance(parsed_obj, dict) and (parsed_obj.get("model") or parsed_obj.get("brand")):
                                ai_parsed = parsed_obj
                                break
                    except Exception:
                        continue
            except ImportError:
                pass
            except Exception:
                pass

        cur = conn.cursor()
        if not isinstance(ai_parsed, dict):
            matched_prod = None
            if device_hint:
                try:
                    cur.execute(
                        """
                        SELECT name, brand, category, price
                        FROM products
                        WHERE LOWER(name) LIKE LOWER(?) OR LOWER(brand) LIKE LOWER(?) OR LOWER(category) LIKE LOWER(?)
                        ORDER BY price DESC LIMIT 1
                        """,
                        (f"%{device_hint}%", f"%{device_hint}%", f"%{device_hint}%")
                    )
                    r_p = cur.fetchone()
                    if r_p:
                        matched_prod = dict(r_p)
                except Exception:
                    matched_prod = None

            if not matched_prod:
                try:
                    cur.execute("SELECT name, brand, category, price FROM products ORDER BY id ASC LIMIT 1")
                    r_p = cur.fetchone()
                    if r_p:
                        matched_prod = dict(r_p)
                except Exception:
                    matched_prod = None

            base_new_price = float((matched_prod.get("price") if matched_prod else 0) or 19500000)
            if base_new_price <= 0:
                base_new_price = 19500000.0
            cond_map = {
                "like_new": (0.78, "Grade S", "Đẹp 99% — Như mới, nguyên tem niêm phong", "Bề mặt linh kiện sạch sẽ, cổng kết nối sáng bóng, không vết trầy xước."),
                "good": (0.70, "Grade A", "Đẹp 94% — Hoạt động ổn định, không móp méo", "Ngoại hình tốt, có dấu vết sử dụng nhẹ nhưng hiệu năng & tản nhiệt đạt chuẩn."),
                "fair": (0.58, "Grade B", "Khá 85% — Trầy xước nhẹ vỏ ngoài", "Có vết xước nhỏ ở vỏ ngoài, bo mạch & quạt hoạt động bình thường."),
            }
            c_ratio, c_grade, c_label, c_note = cond_map.get(condition_choice, cond_map["like_new"])
            sug_price = round((base_new_price * c_ratio) / 50000.0) * 50000.0
            bonus_rate = 0.12 if verified_sn_row else 0.04
            bonus_sub = round((sug_price * bonus_rate) / 50000.0) * 50000.0
            if bonus_sub < 350000:
                bonus_sub = 500000.0
            if verified_sn_row:
                c_grade = "Grade S+ (S/N Chính Hãng)"
                c_label = f"Hộ chiếu S/N {serial_no} hợp lệ — Cộng thưởng +12% Tài Sản Số!"
                c_note = f"Đã xác thực nguồn gốc chính ngạch trên chuỗi khối bảo hành Nexora ({serial_no}). " + c_note

            ai_parsed = {
                "brand": str((verified_sn_row.get("brand") if verified_sn_row else "") or (matched_prod.get("brand") if matched_prod else "") or "ASUS ROG"),
                "model": str(device_hint or (matched_prod.get("name") if matched_prod else "") or "RTX 4070 Super Strix 12GB"),
                "category": str((verified_sn_row.get("category") if verified_sn_row else "") or (matched_prod.get("category") if matched_prod else "") or "gpu").lower(),
                "condition_grade": c_grade,
                "condition_label": c_label,
                "defect_notes": c_note,
                "market_new_price": int(base_new_price),
                "suggested_trade_in_price": int(sug_price),
                "escrow_bonus_subsidies": int(bonus_sub)
            }

        brand = str(ai_parsed.get("brand") or "NVIDIA").strip()
        model_name = str(ai_parsed.get("model") or device_hint or "Thiết bị Công nghệ").strip()
        category = str(ai_parsed.get("category") or "gpu").strip().lower()
        condition_grade = str(ai_parsed.get("condition_grade") or "Grade A").strip()
        condition_label = str(ai_parsed.get("condition_label") or f"{condition_grade} - Ngoại hình đạt chuẩn kiểm định").strip()
        defect_notes = str(ai_parsed.get("defect_notes") or "Không phát hiện nứt vỡ mạch hoặc biến dạng vật lý.").strip()

        try:
            market_new_price = int(float(ai_parsed.get("market_new_price") or ai_parsed.get("Price") or ai_parsed.get("price") or 19500000))
        except Exception:
            market_new_price = 19500000

        try:
            suggested_trade_in_price = int(float(ai_parsed.get("suggested_trade_in_price") or round(market_new_price * 0.76)))
        except Exception:
            suggested_trade_in_price = int(round(market_new_price * 0.76))

        try:
            escrow_bonus = int(float(ai_parsed.get("escrow_bonus_subsidies") or ai_parsed.get("escrow_bonus_ subsidies") or 500000))
        except Exception:
            escrow_bonus = 500000
        if verified_sn_row:
            min_sn_bonus = int(round((suggested_trade_in_price * 0.12) / 50000.0) * 50000)
            if escrow_bonus < min_sn_bonus:
                escrow_bonus = min_sn_bonus

        final_payout_price = suggested_trade_in_price + escrow_bonus

        similar_products = []
        try:
            cur.execute(
                """
                SELECT id, name, brand, category, price, image_url, stock
                FROM products
                WHERE LOWER(COALESCE(category, '')) = LOWER(?)
                   OR LOWER(COALESCE(brand, '')) = LOWER(?)
                ORDER BY price DESC LIMIT 4
                """,
                (category, brand)
            )
            for pr in cur.fetchall():
                pd = dict(pr)
                p_price = int(float(pd.get("price") or 0))
                pd["upgrade_diff_price"] = max(0, p_price - final_payout_price)
                similar_products.append(pd)
            if not similar_products:
                cur.execute("SELECT id, name, brand, category, price, image_url, stock FROM products ORDER BY price DESC LIMIT 4")
                for pr in cur.fetchall():
                    pd = dict(pr)
                    p_price = int(float(pd.get("price") or 0))
                    pd["upgrade_diff_price"] = max(0, p_price - final_payout_price)
                    similar_products.append(pd)
        except Exception:
            similar_products = []

        now_s = time.strftime("%Y-%m-%d %H:%M:%S")
        eval_id = 0
        stored_b64 = image_b64_raw if len(image_b64_raw) <= 350000 else image_b64_raw[:350000]
        if uid > 0:
            try:
                cur.execute(
                    """
                    INSERT INTO trade_in_evaluations (
                        user_id, username, device_hint, image_base64, brand, model, category,
                        condition_grade, condition_label, defect_notes, market_new_price,
                        suggested_trade_in_price, escrow_bonus_subsidies, final_payout_price,
                        similar_products_json, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'EVALUATED', ?, ?)
                    """,
                    (
                        uid, uname, (f"[{serial_no}] " + device_hint) if verified_sn_row else device_hint, stored_b64, brand, model_name, category,
                        condition_grade, condition_label, defect_notes, market_new_price,
                        suggested_trade_in_price, escrow_bonus, final_payout_price,
                        json.dumps(similar_products, ensure_ascii=False), now_s, now_s
                    )
                )
                eval_id = int(cur.lastrowid or 0)
                conn.commit()
            except Exception:
                pass
        conn.close()

        return jsonify({
            "ok": True,
            "preview_only": uid <= 0,
            "verified_serial_bonus": bool(verified_sn_row),
            "serial_no": serial_no if verified_sn_row else "",
            "evaluation_id": eval_id,
            "brand": brand,
            "model": model_name,
            "category": category,
            "condition_grade": condition_grade,
            "condition_label": condition_label,
            "defect_notes": defect_notes,
            "market_new_price": market_new_price,
            "suggested_trade_in_price": suggested_trade_in_price,
            "escrow_bonus_subsidies": escrow_bonus,
            "escrow_bonus_ subsidies": escrow_bonus,
            "final_payout_price": final_payout_price,
            "similar_products": similar_products,
            "created_at": now_s
        }), 200


    @app.route("/api/trade-in/my-evaluations", methods=["GET"])
    def nexora_v207_my_trade_in_evaluations_api():
        conn = _get_direct_sqlite_conn()
        _ensure_nexora_v18_backend_schema(conn)
        user = None
        if flask.session.get("user_id"):
            try:
                u_r = conn.execute("SELECT * FROM users WHERE id = ? LIMIT 1", (int(flask.session.get("user_id")),)).fetchone()
                if u_r:
                    user = dict(u_r)
            except Exception:
                user = None
        if not user and (request.headers.get("Authorization") or request.headers.get("X-Nexora-Token")):
            try:
                if "_resolve_authenticated_mobile_user" in globals():
                    user = _resolve_authenticated_mobile_user(conn, {})
            except Exception:
                user = None

        if not user:
            conn.close()
            return jsonify({
                "ok": False,
                "require_login": True,
                "evaluations": [],
                "garage_devices": [],
                "error": "Vui lòng đăng nhập để xem lịch sử Thu Cũ Đổi Mới và danh sách thiết bị có Hộ chiếu Bảo hành S/N của bạn!"
            }), 401

        uid = int(user["id"])
        cur = conn.cursor()
        evals = []
        try:
            cur.execute("SELECT * FROM trade_in_evaluations WHERE user_id = ? ORDER BY id DESC LIMIT 40", (uid,))
            for r in cur.fetchall():
                d = dict(r)
                try:
                    d["similar_products"] = json.loads(d.get("similar_products_json") or "[]")
                except Exception:
                    d["similar_products"] = []
                evals.append(d)
        except Exception:
            evals = []

        garage = []
        try:
            cur.execute(
                "SELECT id, serial_no, product_name, brand, category, purchase_date, warranty_months, status "
                "FROM user_hardware_garage WHERE user_id = ? ORDER BY id DESC LIMIT 15",
                (uid,)
            )
            garage = [dict(g) for g in cur.fetchall()]
        except Exception:
            garage = []

        conn.close()
        return jsonify({
            "ok": True,
            "user_id": uid,
            "role": str(user.get("role") or "buyer").lower(),
            "escrow_protection_bag": float(user.get("escrow_protection_bag") or 0),
            "evaluations": evals,
            "garage_devices": garage
        }), 200


    @app.route("/api/mobile/ai-trade-in-accept", methods=["POST"])
    def nexora_v18_ai_trade_in_accept_api():
        data = request.get_json(silent=True) or {}
        conn = _get_direct_sqlite_conn()
        _ensure_nexora_v18_backend_schema(conn)
        cur = conn.cursor()

        user = None
        if flask.session.get("user_id"):
            try:
                u_r = cur.execute("SELECT * FROM users WHERE id = ? LIMIT 1", (int(flask.session.get("user_id")),)).fetchone()
                if u_r:
                    user = dict(u_r)
            except Exception:
                user = None
        if not user and (request.headers.get("Authorization") or request.headers.get("X-Nexora-Token")):
            try:
                if "_resolve_authenticated_mobile_user" in globals():
                    user = _resolve_authenticated_mobile_user(conn, {})
            except Exception:
                user = None

        if not user:
            conn.close()
            return jsonify({
                "ok": False,
                "require_login": True,
                "error": "Vui lòng đăng nhập tài khoản để chốt bán Thu Cũ Đổi Mới và nhận tiền tạm giữ Escrow!"
            }), 401

        uid = int(user["id"])
        is_adm = str(user.get("role") or "").strip().lower() == "admin"
        uname = str(user.get("username") or "")
        full_name = str(user.get("full_name") or uname)
        eval_id = int(data.get("evaluation_id") or 0)

        eval_row = None
        if eval_id > 0:
            cur.execute("SELECT * FROM trade_in_evaluations WHERE id = ? LIMIT 1", (eval_id,))
            eval_row = cur.fetchone()
            if eval_row and (not is_adm) and int(eval_row["user_id"] or 0) not in (0, uid):
                conn.close()
                return jsonify({
                    "ok": False,
                    "forbidden": True,
                    "error": "Bạn không có quyền chốt hồ sơ Thu Cũ Đổi Mới của tài khoản khác!"
                }), 403
        if not eval_row:
            cur.execute(
                "SELECT * FROM trade_in_evaluations WHERE user_id = ? ORDER BY id DESC LIMIT 1",
                (uid,)
            )
            eval_row = cur.fetchone()

        if not eval_row:
            conn.close()
            return jsonify({
                "ok": False,
                "error": "Không tìm thấy hồ sơ thẩm định thiết bị cần chốt bán!"
            }), 404

        ev = dict(eval_row)
        eval_id = int(ev["id"])
        if str(ev.get("status") or "").upper() == "ACCEPTED_ESCROW":
            conn.close()
            return jsonify({
                "ok": True,
                "already_accepted": True,
                "evaluation_id": eval_id,
                "pickup_tracking_code": ev.get("pickup_tracking_code") or f"NX-TRADEIN-{eval_id}",
                "final_payout_price": float(ev.get("final_payout_price") or 0),
                "message": "Hồ sơ thu cũ đổi mới này đã được khóa bảo lãnh Escrow trước đó!"
            }), 200

        payout = float(ev.get("final_payout_price") or data.get("final_payout_price") or 0)
        brand_model = f"{ev.get('brand') or ''} {ev.get('model') or ''}".strip()
        pickup_code = f"NX-TRADEIN-{int(time.time()) % 1000000}-{eval_id}"
        now_s = time.strftime("%Y-%m-%d %H:%M:%S")

        new_escrow_bag = float(user.get("escrow_protection_bag") or 0.0) + payout
        try:
            cur.execute(
                """
                UPDATE trade_in_evaluations
                SET status = 'ACCEPTED_ESCROW',
                    user_id = ?,
                    username = ?,
                    pickup_tracking_code = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (uid, uname, pickup_code, now_s, eval_id)
            )
            cur.execute(
                "UPDATE users SET escrow_protection_bag = ? WHERE id = ?",
                (new_escrow_bag, uid)
            )
            cur.execute(
                """
                INSERT INTO orders (
                    buyer_id, customer_name, phone, shipping_address, total_amount,
                    status, escrow_status, logistics_stage, transfer_confirmed, pay_token, created_at
                ) VALUES (?, ?, ?, ?, ?, 'processing', 'holding', 'ESCROW_LOCKED', 1, ?, ?)
                """,
                (
                    uid,
                    full_name,
                    str(user.get("phone") or ""),
                    str(user.get("shipping_address") or user.get("address") or ""),
                    payout,
                    pickup_code,
                    now_s
                )
            )
            cur.execute(
                """
                INSERT INTO mobile_user_notifications (
                    user_id, category, title, message, target_url, is_read, terms_agreed, created_at
                ) VALUES (?, 'balance', ?, ?, '/services/mobile/mobile-app.html', 0, 0, ?)
                """,
                (
                    uid,
                    f"[ESCROW TRADE-IN +{int(payout):,} ₫] Đã Khóa Tiền Thu Mua {brand_model}",
                    f"Mã vận đơn thu hồi: {pickup_code} • Tiền bảo lãnh +{int(payout):,} VNĐ đã cộng vào Túi Bảo Lãnh Escrow.",
                    now_s
                )
            )
            conn.commit()
        except Exception as ex:
            conn.rollback()
            conn.close()
            return jsonify({"ok": False, "error": f"Không thể khóa lệnh Escrow: {ex}"}), 500

        conn.close()
        return jsonify({
            "ok": True,
            "evaluation_id": eval_id,
            "status": "ACCEPTED_ESCROW",
            "pickup_tracking_code": pickup_code,
            "final_payout_price": int(payout),
            "escrow_protection_bag": new_escrow_bag,
            "soundbox_speech": f"Nexora Escrow thông báo: Đã khóa bảo lãnh thành công {int(payout)} đồng cho thiết bị thu cũ đổi mới!",
            "message": f"[ESCROW TRADE-IN] Đã chốt thu mua [{brand_model}]! Cộng +{int(payout):,} VNĐ vào Túi Bảo Lãnh Escrow (Mã vận đơn thu hồi: {pickup_code})."
        }), 200


    @app.route("/api/admin/trade-in-evaluations", methods=["GET", "POST"])
    def nexora_v18_admin_trade_in_list_api():
        conn = _get_direct_sqlite_conn()
        _ensure_nexora_v18_backend_schema(conn)
        cur = conn.cursor()

        if request.method == "POST":
            body = request.get_json(silent=True) or {}
            eval_id = int(body.get("evaluation_id") or body.get("id") or 0)
            new_status = str(body.get("status") or "APPROVED").strip().upper()
            new_grade = str(body.get("condition_grade") or "").strip()
            admin_note = str(body.get("admin_note") or "").strip()
            new_payout = body.get("final_payout_price")
            now_s = time.strftime("%Y-%m-%d %H:%M:%S")

            if eval_id <= 0:
                conn.close()
                return jsonify({"ok": False, "error": "Thiếu evaluation_id cần cập nhật!"}), 400

            try:
                if new_payout is not None and str(new_payout).strip() != "":
                    payout_val = float(new_payout)
                    cur.execute(
                        """
                        UPDATE trade_in_evaluations
                        SET status = ?,
                            condition_grade = COALESCE(NULLIF(?, ''), condition_grade),
                            final_payout_price = ?,
                            admin_note = ?,
                            updated_at = ?
                        WHERE id = ?
                        """,
                        (new_status, new_grade, payout_val, admin_note, now_s, eval_id)
                    )
                else:
                    cur.execute(
                        """
                        UPDATE trade_in_evaluations
                        SET status = ?,
                            condition_grade = COALESCE(NULLIF(?, ''), condition_grade),
                            admin_note = ?,
                            updated_at = ?
                        WHERE id = ?
                        """,
                        (new_status, new_grade, admin_note, now_s, eval_id)
                    )
                conn.commit()
            except Exception as ex:
                conn.close()
                return jsonify({"ok": False, "error": f"Lỗi cập nhật: {ex}"}), 500

            conn.close()
            return jsonify({
                "ok": True,
                "evaluation_id": eval_id,
                "status": new_status,
                "message": f"Đã cập nhật hồ sơ thẩm định #{eval_id} sang trạng thái [{new_status}]!"
            }), 200

        status_filter = str(request.args.get("status") or "").strip().upper()
        rows = []
        try:
            if status_filter and status_filter != "ALL":
                cur.execute(
                    "SELECT * FROM trade_in_evaluations WHERE UPPER(status) = ? ORDER BY id DESC LIMIT 100",
                    (status_filter,)
                )
            else:
                cur.execute("SELECT * FROM trade_in_evaluations ORDER BY id DESC LIMIT 100")
            for r in cur.fetchall():
                d = dict(r)
                try:
                    d["similar_products"] = json.loads(d.get("similar_products_json") or "[]")
                except Exception:
                    d["similar_products"] = []
                rows.append(d)
        except Exception:
            rows = []

        conn.close()
        return jsonify({
            "ok": True,
            "total": len(rows),
            "evaluations": rows
        }), 200


    @app.route("/api/warranty/lookup", methods=["GET"])
    def nexora_v18_warranty_lookup_api():
        serial_no = str(request.args.get("serial_no") or request.args.get("serial") or request.args.get("q") or "").strip()
        conn = _get_direct_sqlite_conn()
        _ensure_nexora_v18_backend_schema(conn)
        cur = conn.cursor()

        if not serial_no:
            avail_list = []
            try:
                cur.execute(
                    """
                    SELECT serial_no, product_name, brand, category, purchase_date, warranty_months, status
                    FROM user_hardware_garage
                    ORDER BY id DESC LIMIT 12
                    """
                )
                avail_list = [dict(r) for r in cur.fetchall()]
            except Exception:
                avail_list = []
            conn.close()
            return jsonify({
                "ok": True,
                "found": False,
                "available_serials": avail_list,
                "message": "Nhập mã Serial (S/N) để tra cứu Hộ chiếu Bảo hành 4-Block SHA-256."
            }), 200

        row = None
        try:
            cur.execute(
                """
                SELECT * FROM user_hardware_garage
                WHERE UPPER(TRIM(serial_no)) = UPPER(TRIM(?))
                ORDER BY id DESC LIMIT 1
                """,
                (serial_no,)
            )
            row = cur.fetchone()
        except Exception:
            row = None

        if not row:
            avail_list = []
            try:
                cur.execute(
                    """
                    SELECT serial_no, product_name, brand, category, purchase_date, warranty_months, status
                    FROM user_hardware_garage
                    ORDER BY id DESC LIMIT 8
                    """
                )
                avail_list = [dict(r) for r in cur.fetchall()]
            except Exception:
                avail_list = []
            conn.close()
            return jsonify({
                "ok": False,
                "found": False,
                "serial_no": serial_no,
                "available_serials": avail_list,
                "error": f"Không tìm thấy thiết bị nào khớp với mã Serial [{serial_no}] trong sổ cái user_hardware_garage!"
            }), 404

        item = dict(row)
        now_ts = time.time()
        act_ts = float(item.get("activated_ts") or now_ts)
        elapsed_days = max(1, int((now_ts - act_ts) // 86400))
        total_days = max(30, int(item.get("total_days") or (int(item.get("warranty_months") or 36) * 30)))
        remaining_days = max(0, total_days - elapsed_days)

        chain_arr = []
        try:
            chain_arr = json.loads(item.get("chain_json") or "[]")
        except Exception:
            chain_arr = []

        owner_name = ""
        try:
            if item.get("user_id"):
                cur.execute("SELECT username, full_name FROM users WHERE id = ? LIMIT 1", (int(item["user_id"]),))
                u_r = cur.fetchone()
                if u_r:
                    owner_name = str(u_r["full_name"] or u_r["username"] or "")
        except Exception:
            owner_name = ""

        bookings = []
        try:
            cur.execute(
                "SELECT * FROM warranty_service_bookings WHERE UPPER(TRIM(serial_no)) = UPPER(TRIM(?)) ORDER BY id DESC LIMIT 5",
                (serial_no,)
            )
            bookings = [dict(b) for b in cur.fetchall()]
        except Exception:
            bookings = []

        conn.close()
        item["elapsed_days"] = elapsed_days
        item["remaining_days"] = remaining_days
        item["total_days"] = total_days
        item["owner_name"] = owner_name
        item["chain"] = chain_arr
        item["service_bookings"] = bookings

        return jsonify({
            "ok": True,
            "found": True,
            "serial_no": item.get("serial_no"),
            "passport": item,
            "chain": chain_arr,
            "bookings": bookings
        }), 200


    @app.route("/services/warranty/warranty-check.html", methods=["GET"])
    @app.route("/services/warranty/index.html", methods=["GET"])
    @app.route("/warranty-check", methods=["GET"])
    def nexora_v18_serve_warranty_and_admin_pages():
        target = os.path.join(BASE_DIR, "services", "warranty", "warranty-check.html")
        if os.path.isfile(target):
            return send_file(target, mimetype="text/html")
        return _render_root_error_page(404)


    @app.route("/services/admin/trade-in-manager.html", methods=["GET"])
    @app.route("/services/admin_dispute/trade-in-manager.html", methods=["GET"])
    @app.route("/trade-in-manager", methods=["GET"])
    @app.route("/trade-in", methods=["GET"])
    def nexora_v18_serve_trade_in_manager_page():
        candidates = [
            os.path.join(BASE_DIR, "services", "admin_dispute", "trade-in-manager.html"),
            os.path.join(BASE_DIR, "services", "admin", "trade-in-manager.html")
        ]
        for c in candidates:
            if os.path.isfile(c):
                return send_file(c, mimetype="text/html")
        return _render_root_error_page(404)
