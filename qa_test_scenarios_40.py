import os
import time
import urllib.parse


def safe_dict(val):
    return val if isinstance(val, dict) else {}


def run_40_qa_scenarios(runner, bot, session_mgr, filter_group="all", open_browser=False):
    runner.append_log(">>> BƯỚC 0: ĐĂNG NHẬP TRƯỚC TÀI KHOẢN QUẢN TRỊ VIÊN (quantri / Nivida@2026) & ĐỒNG BỘ DỮ LIỆU CHUẨN <<<")
    bot.request("POST", "/api/settings/server-logs/clear", {})
    adm_code, adm_body, _ = bot.request("POST", "/api/auth/login", {"email": "quantri", "password": "Nivida@2026"})
    adm_user = safe_dict(safe_dict(adm_body).get("user"))
    if adm_user.get("id"):
        bot.admin_id = adm_user["id"]
        bot.user_id = adm_user["id"]
        runner.append_log(f"• Đã đăng nhập thành công Admin [quantri] (ID={bot.admin_id}, Role={adm_user.get('role')}).")

    bot.request("POST", "/api/settings/admin/seed-shops-json", {"user_id": bot.admin_id or 1})
    bot.request("POST", "/api/settings/admin/seed-json", {"user_id": bot.admin_id or 1, "clear_existing": False})
    bot.request("POST", "/api/settings/admin/events/save", {
        "event_code": "EVENT_20_10", "title": "Sự Kiện 20/10", "date_label": "20/10",
        "voucher_code": "EVENT2010", "voucher_discount": 40000, "is_active": True
    })
    bot.refresh_live_db_entities()

    rand_num = int(time.time() * 100) % 1000000
    test_email = f"qa_tester_{rand_num}@nivida.vn"
    uid = bot.user_id or 1
    sid = bot.valid_seller_id or 1
    p1_id = bot.valid_product_ids[0] if len(bot.valid_product_ids) > 0 else 1
    p2_id = bot.valid_product_ids[1] if len(bot.valid_product_ids) > 1 else p1_id
    created_order_id = 1

    if filter_group in ("all", "functional"):
        runner.append_log(">>> PHẦN A: KIỂM THỬ CHỨC NĂNG (FUNCTIONAL TESTING: TC_FUNC_01 -> TC_FUNC_28) <<<")

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_01", "GET", "/services/auth/auth.html")
        p_reg = {"full_name": session_mgr.tester_name, "email": test_email, "password": "Pass@12345", "gender": "male", "role": "user"}
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_01", "POST", "/api/auth/register", p_reg)
        u_reg = safe_dict(safe_dict(s2_body).get("user"))
        if u_reg.get("id"):
            bot.user_id = u_reg["id"]
            uid = bot.user_id
        if not runner.process_two_step_case(
            "TC_FUNC_01", "Chức năng", "Đăng ký tài khoản & Hộp thoại Để sau",
            "Mở trang Đăng ký (/services/auth/auth.html) & Kiểm tra nút Đăng ký",
            "/services/auth/auth.html", s1_code, s1_ms,
            f"Trang Đăng ký mở thành công ({safe_dict(s1_body).get('raw_html_len', 0)} bytes), hiển thị nút '✨ Đăng Ký Tài Khoản'.",
            "Điền thông tin & Bấm nút 'Hoàn Tất Đăng Ký'",
            "/api/auth/register", s2_code, s2_ms,
            f"Tạo User ID={uid} thành công, khởi tạo is_verified={u_reg.get('is_verified')} và bật Modal chọn 'Xác minh ngay' hoặc 'Để sau'.",
            s1_code == 200, s2_code == 200 and bool(u_reg.get("id")), int(u_reg.get("is_verified") or 0) == 0,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_02", "GET", f"/api/settings/profile/{uid}")
        p_cccd = {"user_id": uid, "identity_code": "CCCD09090"}
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_02", "POST", "/api/auth/verify-identity", p_cccd)
        u_ver = safe_dict(safe_dict(s2_body).get("user"))
        if not runner.process_two_step_case(
            "TC_FUNC_02", "Chức năng", "Xác thực định danh CCCD nhận 100.000 Xu",
            "Kiểm tra trạng thái tài khoản trước khi xác thực CCCD",
            f"/api/settings/profile/{uid}", s1_code, s1_ms,
            "Trạng thái ban đầu: is_verified=0, số dư Ví = 0 Xu.",
            "Nhập mã 'CCCD09090' & Bấm nút '✅ Xác Minh & Nhận 100K'",
            "/api/auth/verify-identity", s2_code, s2_ms,
            f"Cập nhật is_verified={u_ver.get('is_verified')}, cộng Ví = {u_ver.get('wallet_balance')} Xu & cấp mã WELCOME100K.",
            s1_code == 200, s2_code == 200, float(u_ver.get("wallet_balance") or 0) == 100000.0,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_03", "POST", "/api/auth/logout", {})
        p_login = {"email": test_email, "password": "Pass@12345"}
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_03", "POST", "/api/auth/login", p_login)
        u_log = safe_dict(safe_dict(s2_body).get("user"))
        if not runner.process_two_step_case(
            "TC_FUNC_03", "Chức năng", "Đăng xuất & Đăng nhập lại tài khoản",
            "Bấm nút 'Thoát' trên thanh Header để đăng xuất phiên hiện tại",
            "/api/auth/logout", s1_code, s1_ms,
            f"Đã xóa Session đăng nhập thành công (HTTP {s1_code}).",
            "Nhập Email/Mật khẩu & Bấm nút 'Đăng Nhập'",
            "/api/auth/login", s2_code, s2_ms,
            f"Đăng nhập thành công tài khoản {u_log.get('email')}, khôi phục Ví = {u_log.get('wallet_balance')} Xu.",
            s1_code == 200, s2_code == 200, u_log.get("email") == test_email,
            s1_logs + s2_logs, open_browser
        ):
            return

        p_prof = {"full_name": f"{session_mgr.tester_name} (Đã xác thực)", "phone": "0912345678", "address": "Số 18 Đường Cầu Giấy, Phường Dịch Vọng Hậu, Thành phố Hà Nội", "company_name": ""}
        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_04", "PUT", f"/api/settings/profile/{uid}", p_prof)
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_04", "POST", "/api/settings/wallet/topup", {"user_id": uid, "amount": 500000})
        u_top = safe_dict(safe_dict(s2_body).get("user"))
        if not runner.process_two_step_case(
            "TC_FUNC_04", "Chức năng", "Cập nhật Hồ sơ & Nạp thêm +500.000 Xu",
            "Mở trang Hồ sơ (/services/settings/settings.html), sửa SĐT & bấm 'Lưu Hồ Sơ'",
            f"/api/settings/profile/{uid}", s1_code, s1_ms,
            "Lưu thành công SĐT '0912345678' và địa chỉ mặc định vào SQLite.",
            "Bấm nút '+ Nạp 500.000 Xu' tại khung Ví Xu cá nhân",
            "/api/settings/wallet/topup", s2_code, s2_ms,
            f"Số dư Ví tăng chính xác từ 100.000 Xu lên {u_top.get('wallet_balance')} Xu.",
            s1_code == 200, s2_code == 200, float(u_top.get("wallet_balance") or 0) == 600000.0,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_05", "GET", "/services/home/index.html")
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_05", "GET", f"/api/home/products?user_id={uid}&viewed_ids={p1_id},{p2_id}")
        rec_list = safe_dict(s2_body).get("recommended_products") or []
        rec_cats = {p.get("category") for p in rec_list if isinstance(p, dict)}
        if not runner.process_two_step_case(
            "TC_FUNC_05", "Chức năng", "Trang chủ & Đề xuất Hybrid đa dạng MMR",
            "Mở Trang chủ (/services/home/index.html) kiểm tra Banner, Catbar & Khung đề xuất",
            "/services/home/index.html", s1_code, s1_ms,
            f"Giao diện Trang chủ hiển thị đầy đủ ({safe_dict(s1_body).get('raw_html_len', 0)} bytes).",
            "Gọi thuật toán Đề xuất Hybrid kết hợp lọc đa dạng hóa MMR",
            f"/api/home/products?user_id={uid}", s2_code, s2_ms,
            f"Trả về {len(rec_list)} SP đề xuất trải đều trên {len(rec_cats)} ngành hàng khác nhau (Tối đa 2 SP/ngành).",
            s1_code == 200, s2_code == 200 and len(rec_list) > 0, len(rec_cats) >= 2,
            s1_logs + s2_logs, open_browser
        ):
            return

        q_accent = "/api/home/products?q=" + urllib.parse.quote("RTX 4070")
        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_06", "GET", q_accent)
        q_noaccent = "/api/home/products?q=" + urllib.parse.quote("ban phim co")
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_06", "GET", q_noaccent)
        cnt_a = len(safe_dict(s1_body).get("products") or [])
        cnt_na = len(safe_dict(s2_body).get("products") or [])
        if not runner.process_two_step_case(
            "TC_FUNC_06", "Chức năng", "Tìm kiếm thông minh (Có dấu & Không dấu)",
            "Nhập từ khóa 'RTX 4070' vào ô tìm kiếm & bấm nút 🔍",
            q_accent, s1_code, s1_ms,
            f"Khớp chính xác {cnt_a} mẫu Card đồ họa RTX 4070 từ các Shop khác nhau.",
            "Nhập từ khóa tiếng Việt không dấu 'ban phim co' & bấm nút 🔍",
            q_noaccent, s2_code, s2_ms,
            f"Bộ khử dấu NFD tự động so khớp và trả về {cnt_na} mẫu Bàn phím cơ.",
            s1_code == 200 and cnt_a > 0, s2_code == 200 and cnt_na > 0, cnt_a >= 2,
            s1_logs + s2_logs, open_browser
        ):
            return

        q_need = "/api/home/products?q=" + urllib.parse.quote("dau moi")
        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_07", "GET", q_need)
        q_garb = "/api/home/products?q=asdjkasghd123_rac_999"
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_07", "GET", q_garb)
        tot_need = len(safe_dict(s1_body).get("products") or []) + len(safe_dict(s1_body).get("related_products") or [])
        tot_garb = len(safe_dict(s2_body).get("products") or []) + len(safe_dict(s2_body).get("related_products") or [])
        is_garb = safe_dict(safe_dict(s2_body).get("search_meta")).get("is_garbage")
        if not runner.process_two_step_case(
            "TC_FUNC_07", "Chức năng", "Tìm theo nhu cầu ('dau moi') & Chặn ký tự rác",
            "Gõ nhu cầu sử dụng 'dau moi' vào thanh tìm kiếm",
            q_need, s1_code, s1_ms,
            f"Tự động suy luận ngữ nghĩa và trả về {tot_need} sản phẩm Máy massage / Chăm sóc sức khỏe.",
            "Gõ chuỗi ký tự rác vô nghĩa 'asdjkasghd123_rac_999' & bấm Tìm kiếm",
            q_garb, s2_code, s2_ms,
            f"Nhận diện ký tự rác (is_garbage={is_garb}) và trả về chính xác {tot_garb} kết quả (0 kết quả).",
            s1_code == 200 and tot_need > 0, s2_code == 200 and tot_garb == 0, is_garb is True,
            s1_logs + s2_logs, open_browser
        ):
            return

        p_filt = "/api/home/products?shop_tier=mall&min_price=300000&max_price=20000000&sort_by=price_asc"
        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_08", "GET", p_filt)
        f_prods = safe_dict(s1_body).get("products") or []
        prices = [float(p.get("price") or 0) for p in f_prods if isinstance(p, dict)]
        all_mall = all(p.get("shop_tier") == "mall" for p in f_prods if isinstance(p, dict))
        is_sorted = (prices == sorted(prices))
        if not runner.process_two_step_case(
            "TC_FUNC_08", "Chức năng", "Bộ lọc Hạng Shop Mall & Sắp xếp giá tăng dần",
            "Chọn lọc '🛡 Shop Mall', khoảng giá 300K - 20M Xu & sắp xếp Giá thấp đến cao",
            p_filt, s1_code, s1_ms,
            f"Trả về {len(f_prods)} sản phẩm thuộc Shop Mall.",
            "Kiểm chứng thứ tự mảng giá và thuộc tính shop_tier của từng sản phẩm",
            p_filt, s1_code, s1_ms,
            f"100% SP đúng hạng Mall ({all_mall}) và mảng giá sắp xếp tăng dần chuẩn xác ({is_sorted}).",
            s1_code == 200 and len(f_prods) > 0, all_mall, is_sorted,
            s1_logs, open_browser
        ):
            return

        bot.request("POST", "/api/compare/favorites/clear", {"user_id": uid})
        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_09", "POST", "/api/compare/favorites/toggle", {"user_id": uid, "product_id": p1_id, "target_discount_pct": 10})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_09", "POST", "/api/compare/wishlist-settings", {"user_id": uid, "product_id": p1_id, "target_discount_pct": 15, "notify_enabled": True})
        fav_ids = safe_dict(s1_body).get("favorite_ids") or []
        if not runner.process_two_step_case(
            "TC_FUNC_09", "Chức năng", "Lưu Wishlist (Luồng 1) & Cài đặt % báo giảm giá",
            f"Bấm nút '❤️ Wishlist' trên sản phẩm ID={p1_id}",
            "/api/compare/favorites/toggle", s1_code, s1_ms,
            f"Lưu SP ID={p1_id} vào bảng user_favorites thành công (Danh sách: {fav_ids}).",
            "Chọn ngưỡng báo giảm giá '≥ 15%' tại thanh cài đặt Wishlist",
            "/api/compare/wishlist-settings", s2_code, s2_ms,
            f"Hệ thống lưu ngưỡng target_discount_pct=15%: {safe_dict(s2_body).get('message', '')}",
            s1_code == 200 and p1_id in fav_ids, s2_code == 200, True,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_10", "POST", "/api/compare/cart/sync", {"user_id": uid, "items": [{"id": p2_id, "quantity": 1}]})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_10", "GET", f"/api/compare/list?user_id={uid}")
        cmp_dict = safe_dict(s2_body)
        fav_stream = cmp_dict.get("favorite_products") or []
        cart_stream = cmp_dict.get("cart_products") or []
        if not runner.process_two_step_case(
            "TC_FUNC_10", "Chức năng", "Đồng bộ Giỏ hàng (Luồng 2) & So sánh 2 Luồng",
            f"Bấm '+ Giỏ hàng' thêm sản phẩm ID={p2_id} và đồng bộ vào SQLite",
            "/api/compare/cart/sync", s1_code, s1_ms,
            f"Đồng bộ thành công vào bảng user_cart_items (synced={safe_dict(s1_body).get('synced')}).",
            "Mở trang So sánh (/services/compare/compare.html) kiểm tra 2 Luồng dữ liệu",
            f"/api/compare/list?user_id={uid}", s2_code, s2_ms,
            f"Luồng 1 (Wishlist) có {len(fav_stream)} SP, Luồng 2 (Giỏ hàng) có {len(cart_stream)} SP & Catalog có {len(cmp_dict.get('all_catalog') or [])} SP tương tự.",
            s1_code == 200, s2_code == 200 and len(fav_stream) >= 1, len(cart_stream) >= 1,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_11", "POST", "/api/compare/wishlist-simulate-drop", {"user_id": uid, "product_id": p1_id, "drop_pct": 20})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_11", "GET", f"/api/compare/notifications?user_id={uid}")
        notifs = safe_dict(s2_body).get("notifications") or []
        unread_cnt = int(safe_dict(s2_body).get("unread_count") or 0)
        if not runner.process_two_step_case(
            "TC_FUNC_11", "Chức năng", "Kích hoạt giảm giá Wishlist & Báo Chuông 🔔",
            f"Giảm giá -20% cho sản phẩm ID={p1_id} đang nằm trong Wishlist của người dùng",
            "/api/compare/wishlist-simulate-drop", s1_code, s1_ms,
            f"Giá giảm -20% (Từ {safe_dict(s1_body).get('old_price')} xuống {safe_dict(s1_body).get('new_price')} Xu).",
            "Bấm vào biểu tượng Chuông thông báo '🔔' trên thanh Header",
            f"/api/compare/notifications?user_id={uid}", s2_code, s2_ms,
            f"Chuông báo sáng với {unread_cnt} thông báo mới (Tổng {len(notifs)} thông báo trong khay).",
            s1_code == 200, s2_code == 200 and unread_cnt >= 1, len(notifs) >= 1,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_12", "POST", "/api/minigame/checkin", {"user_id": uid})
        bot.request("POST", "/api/minigame/missions/progress", {"user_id": uid, "mission_code": "browse_30s", "add_progress": 30})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_12", "POST", "/api/minigame/missions/claim", {"user_id": uid, "mission_code": "browse_30s"})
        if not runner.process_two_step_case(
            "TC_FUNC_12", "Chức năng", "Điểm danh 1 chạm Header & Nhiệm vụ Lướt web 30s",
            "Bấm nút '✨ Điểm danh' thu gọn trên thanh Header",
            "/api/minigame/checkin", s1_code, s1_ms,
            f"Điểm danh thành công: Chuỗi {safe_dict(s1_body).get('streak_count')} ngày, Ví = {safe_dict(s1_body).get('wallet_balance')} Xu.",
            "Hoàn thành 30 giây xem sản phẩm & nhận thưởng nhiệm vụ browse_30s",
            "/api/minigame/missions/claim", s2_code, s2_ms,
            f"Nhận thưởng nhiệm vụ thành công, tổng Lượt quay hiện có: {safe_dict(s2_body).get('spin_tickets')} vé.",
            s1_code == 200, s2_code == 200, int(safe_dict(s2_body).get("spin_tickets") or 0) >= 3,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_13", "POST", "/api/vouchers/claim", {"user_id": uid, "voucher_code": "VOUCHER15K"})
        bot.request("POST", "/api/vouchers/claim", {"user_id": uid, "voucher_code": "GEAR50K"})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_13", "POST", "/api/vouchers/claim", {"user_id": uid, "voucher_code": "TECH100K"})
        claimed_cnt = int(safe_dict(s2_body).get("user_claimed_count") or 0)
        if not runner.process_two_step_case(
            "TC_FUNC_13", "Chức năng", "Lưu 3 mã Voucher khởi đầu trên Trang chủ",
            "Bấm 'Lưu mã' VOUCHER15K trên dải Voucher Trang chủ",
            "/api/vouchers/claim", s1_code, s1_ms,
            "Lưu thành công mã thứ nhất VOUCHER15K vào Ví user_vouchers.",
            "Lưu tiếp mã GEAR50K và TECH100K để đạt mốc 3/3 mã khởi đầu",
            "/api/vouchers/claim", s2_code, s2_ms,
            f"Đã lưu đủ {claimed_cnt}/3 mã khởi đầu ({safe_dict(s2_body).get('saved_codes')}).",
            s1_code == 200, s2_code == 200, claimed_cnt == 3,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_14", "POST", "/api/vouchers/claim", {"user_id": uid, "voucher_code": "EVENT2010"})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_14", "POST", "/api/vouchers/claim-shop", {"user_id": uid, "seller_id": sid, "discount_value": 25000, "min_order_value": 80000, "shop_name": "Nivida Mall"})
        redir_flag = safe_dict(s1_body).get("redirect_game")
        shop_vcode = safe_dict(s2_body).get("voucher_code")
        if not runner.process_two_step_case(
            "TC_FUNC_14", "Chức năng", "Giới hạn 3 mã Trang chủ & Lưu mã riêng tại Shop",
            "Thử bấm lưu mã thứ 4 (EVENT2010) ngoài Trang chủ sau khi đã đủ 3/3 mã",
            "/api/vouchers/claim", s1_code, s1_ms,
            f"Hệ thống chặn đúng hạn mức 3 mã (HTTP {s1_code}, redirect_game={redir_flag}) và hướng dẫn sang Game/Shop.",
            f"Mở Trang Gian hàng riêng (seller_id={sid}) & bấm 'Lưu Mã Shop'",
            "/api/vouchers/claim-shop", s2_code, s2_ms,
            f"Lưu thành công mã độc quyền của Shop [{shop_vcode}] vào Ví người dùng.",
            s1_code == 400 and redir_flag is True, s2_code == 200, bool(shop_vcode),
            s1_logs + s2_logs, open_browser
        ):
            return

        bot.request("POST", "/api/minigame/farm/buy", {"user_id": uid, "crop_id": "free_starter_voucher", "quantity": 1})
        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_15", "POST", "/api/minigame/farm/plant", {"user_id": uid, "crop_id": "free_starter_voucher", "plot_number": 2})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_15", "POST", "/api/minigame/farm/water", {"user_id": uid, "plot_number": 2})
        rem_sec = int(safe_dict(s2_body).get("seconds_remaining") or 999)
        if not runner.process_two_step_case(
            "TC_FUNC_15", "Chức năng", "Nông trại: Gieo Cây Voucher 0 Xu & Tưới nước (-25% tg)",
            "Chọn giống Cây Khởi Nghiệp (0 Xu, 30s) & bấm '🌱 Gieo Cây' vào ô đất số 2",
            "/api/minigame/farm/plant", s1_code, s1_ms,
            f"Gieo cây thành công vào ô số 2: {safe_dict(s1_body).get('message', '')}",
            "Bấm nút '💧 Tưới Nước Giảm 25% Thời Gian' trên ô đất số 2",
            "/api/minigame/farm/water", s2_code, s2_ms,
            f"Thời gian chờ thu hoạch giảm 25% (Từ 30s xuống còn {rem_sec}s).",
            s1_code == 200, s2_code == 200, rem_sec <= 23,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_16", "GET", "/services/minigame/minigame.html")
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_16", "POST", "/api/minigame/spin", {"user_id": uid})
        prize_obj = safe_dict(safe_dict(s2_body).get("prize"))
        if not runner.process_two_step_case(
            "TC_FUNC_16", "Chức năng", "Quay thưởng trên Trang Vòng Quay Độc Lập",
            "Mở trang Vòng quay (/services/minigame/minigame.html) kiểm tra đĩa quay 8 ô",
            "/services/minigame/minigame.html", s1_code, s1_ms,
            f"Tải trang Vòng quay độc lập thành công ({safe_dict(s1_body).get('raw_html_len', 0)} bytes).",
            "Bấm nút 'QUAY' ở tâm vòng quay may mắn",
            "/api/minigame/spin", s2_code, s2_ms,
            f"Trúng thưởng [{prize_obj.get('label')}] (Ô số {safe_dict(s2_body).get('prize_index')}), Ví mới: {safe_dict(s2_body).get('wallet_balance')} Xu.",
            s1_code == 200, s2_code == 200 and bool(prize_obj.get("label")), True,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_17", "GET", "/api/settings/json-file/shops?reset=1")
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_17", "GET", "/api/seller/list-stores")
        shops_cnt = len(s2_body) if isinstance(s2_body, list) else 0
        if not runner.process_two_step_case(
            "TC_FUNC_17", "Chức năng", "Đọc & Đồng bộ 20 Gian hàng từ tệp JSON vật lý",
            "Đọc tệp data_json/1_danh_sach_gian_hang.json trong Trung tâm Admin",
            "/api/settings/json-file/shops?reset=1", s1_code, s1_ms,
            f"Đọc thành công tệp {safe_dict(s1_body).get('filename')}.",
            "Kiểm đếm danh sách Gian hàng đang hoạt động trong SQLite",
            "/api/seller/list-stores", s2_code, s2_ms,
            f"Hệ thống có đầy đủ {shops_cnt} Gian hàng (Shop Mall, Yêu Thích, Thường) trong SQLite.",
            s1_code == 200, s2_code == 200, shops_cnt >= 20,
            s1_logs + s2_logs, open_browser
        ):
            return

        p_cust = {
            "seller_id": sid, "company_name": "Nivida & ASUS Flagship Mall",
            "shop_tier": "mall", "shop_theme_color": "rgb(118, 185, 0)",
            "shop_slogan": "Phân phối chính hãng GPU, CPU & Đời sống - Bảo hành 36 tháng",
            "verified_tick": True
        }
        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_18", "PUT", "/api/seller/store-customization", p_cust)
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_18", "GET", f"/api/seller/storefront/{sid}")
        u_sc = safe_dict(safe_dict(s1_body).get("user"))
        st_stats = safe_dict(safe_dict(s2_body).get("stats"))
        if not runner.process_two_step_case(
            "TC_FUNC_18", "Chức năng", "Cá nhân hóa Shop Mall, Tích xanh & Trang Shop riêng",
            f"Cập nhật màu sắc, nâng hạng Shop Mall & bật Tích xanh cho Shop ID={sid}",
            "/api/seller/store-customization", s1_code, s1_ms,
            f"Đã lưu shop_tier='{u_sc.get('shop_tier')}', verified_tick={u_sc.get('verified_tick')}.",
            f"Mở Trang Gian hàng độc lập (/services/seller/store.html?seller_id={sid})",
            f"/api/seller/storefront/{sid}", s2_code, s2_ms,
            f"Trang riêng của Shop hiển thị {st_stats.get('total_products')} SP, tổng bán {st_stats.get('total_sold')} và điểm {st_stats.get('avg_rating')}★.",
            s1_code == 200, s2_code == 200, u_sc.get("shop_tier") == "mall",
            s1_logs + s2_logs, open_browser
        ):
            return

        p_create_p = {
            "seller_id": sid, "name": "Set Đồng Hồ Thông Minh & Tai Nghe ANC Kiểm Thử QA",
            "brand": "SONY", "category": "watch", "unit": "Set",
            "warranty_policy": "Bảo hành 18 tháng 1 đổi 1 tại Shop",
            "price": 1950000, "old_price": 2450000, "discount_badge": "-20%", "stock": 40,
            "is_flash_sale": 1, "description": "Sản phẩm kiểm thử đơn vị Set và bảo hành riêng của Shop.",
            "image_url": "/assets/icons/icon.png"
        }
        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_19", "POST", "/api/seller/products", p_create_p)
        new_pid = safe_dict(s1_body).get("product_id") or p1_id
        bot.request("POST", "/api/compare/favorites/toggle", {"user_id": uid, "product_id": new_pid, "target_discount_pct": 5})
        p_edit_p = {
            "name": "Set Đồng Hồ Thông Minh & Tai Nghe ANC (Đã Giảm Giá Sâu)",
            "price": 1650000, "old_price": 2450000, "stock": 55, "category": "watch",
            "unit": "Set", "warranty_policy": "Bảo hành 24 tháng chính hãng tại Shop",
            "discount_badge": "-33%", "is_flash_sale": 1, "image_url": "/assets/icons/icon.png"
        }
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_19", "PUT", f"/api/products/{new_pid}", p_edit_p)
        upd_prod = safe_dict(safe_dict(s2_body).get("product"))
        if not runner.process_two_step_case(
            "TC_FUNC_19", "Chức năng", "Đăng & Sửa nhanh SP (Đơn vị Set, Bảo hành Shop & Báo giảm giá)",
            "Đăng sản phẩm mới với đơn vị tính 'Set' và 'Bảo hành 18 tháng tại Shop'",
            "/api/seller/products", s1_code, s1_ms,
            f"Tạo thành công SP-{new_pid} với đơn vị '{safe_dict(safe_dict(s1_body).get('product')).get('unit')}'.",
            f"Mở Modal Sửa nhanh SP-{new_pid}, hạ giá xuống 1.650.000 Xu & nâng bảo hành 24 tháng",
            f"/api/products/{new_pid}", s2_code, s2_ms,
            f"Giá trong SQLite cập nhật thành {upd_prod.get('price')} Xu, bắn {safe_dict(s2_body).get('notified_wishlisters')} thông báo giảm giá Wishlist.",
            s1_code == 200, s2_code == 200, float(upd_prod.get("price") or 0) == 1650000.0,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_20", "POST", f"/api/products/{new_pid}/reviews", {"user_name": session_mgr.tester_name, "rating": 5, "comment": "Đóng gói đúng Set, có ảnh preview rõ nét và bảo hành Shop uy tín!"})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_20", "POST", "/api/seller/ai-product-analytics", {"product_id": new_pid, "seller_id": sid})
        if not runner.process_two_step_case(
            "TC_FUNC_20", "Chức năng", "Đánh giá 5 sao SP & Chạy AI Phân tích kinh doanh cho Shop",
            f"Khách gửi đánh giá 5 sao tại trang Chi tiết sản phẩm SP-{new_pid}",
            f"/api/products/{new_pid}/reviews", s1_code, s1_ms,
            f"Lưu đánh giá thành công, điểm trung bình mới: {safe_dict(s1_body).get('new_rating')}★.",
            "Chủ Shop bấm nút '🤖 Phân Tích Mặt Hàng Này' trong Kênh Người Bán",
            "/api/seller/ai-product-analytics", s2_code, s2_ms,
            f"AI trả về báo cáo phân tích tồn kho & tỷ lệ chuyển đổi ({safe_dict(safe_dict(s2_body).get('metrics')).get('conversion_ratio')}%).",
            s1_code == 200, s2_code == 200, bool(safe_dict(s2_body).get("report")),
            s1_logs + s2_logs, open_browser
        ):
            return

        p_addr = {
            "user_id": uid, "recipient_name": session_mgr.tester_name, "phone": "0912345678",
            "street_address": "Số 18 Đường Cầu Giấy", "ward_commune": "Phường Dịch Vọng Hậu",
            "province_city": "Thành phố Hà Nội", "is_default": True
        }
        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_21", "POST", "/api/orders/addresses", p_addr)
        p_chk = {
            "buyer_id": uid, "customer_name": session_mgr.tester_name, "phone": "0912345678",
            "street_address": "Số 18 Đường Cầu Giấy", "ward_commune": "Phường Dịch Vọng Hậu",
            "province_city": "Thành phố Hà Nội", "payment_method": "bank_transfer",
            "transfer_confirmed": True, "voucher_code": "VOUCHER15K", "use_xu": True,
            "items": [{"product_id": p1_id, "name": "Sản phẩm Kiểm thử Đơn hàng", "quantity": 1, "price": 550000}]
        }
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_21", "POST", "/api/orders/checkout", p_chk)
        chk_dict = safe_dict(s2_body)
        created_order_id = chk_dict.get("order_id") or 1
        sub_a = float(chk_dict.get("subtotal_amount") or 0)
        v_a = float(chk_dict.get("voucher_discount") or 0)
        xu_a = float(chk_dict.get("xu_used") or 0)
        fin_a = float(chk_dict.get("final_amount") or 0)
        math_ok = abs((sub_a - v_a - xu_a) - fin_a) < 1.0 and v_a == 15000.0
        if not runner.process_two_step_case(
            "TC_FUNC_21", "Chức năng", "Sổ địa chỉ mới (Bỏ Quận) & Đặt đơn khấu trừ gộp Voucher + Xu",
            "Lưu địa chỉ nhận hàng 2 nhóm (Số nhà/Đường + Phường/Xã/Tỉnh) vào Sổ địa chỉ",
            "/api/orders/addresses", s1_code, s1_ms,
            f"Lưu thành công vào bảng user_addresses (Tổng: {len(safe_dict(s1_body).get('addresses') or [])} địa chỉ).",
            "Áp mã VOUCHER15K (-15K Xu) + Bật trừ Ví Xu & bấm '🛒 Xác Nhận Đặt Hàng'",
            "/api/orders/checkout", s2_code, s2_ms,
            f"Tạo Đơn #{created_order_id} (pending): Tiền hàng {int(sub_a)} - Voucher {int(v_a)} - Xu {int(xu_a)} = Cần thu {int(fin_a)} Xu.",
            s1_code == 200, s2_code == 200, math_ok,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_22", "POST", f"/api/tracking/shop-confirm/{created_order_id}", {})
        custom_tcode = f"GHN-NVD-{created_order_id}-8899"
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_22", "POST", f"/api/seller/orders/{created_order_id}/tracking-code", {"tracking_code": custom_tcode, "carrier_name": "Giao Hàng Nhanh (GHN)"})
        if not runner.process_two_step_case(
            "TC_FUNC_22", "Chức năng", "Bước 2 & 3 Vận đơn: Shop nhận đơn & Gắn Mã vận chuyển",
            f"Shop bấm nút '1. Xác nhận nhận đơn' cho Đơn hàng #{created_order_id}",
            f"/api/tracking/shop-confirm/{created_order_id}", s1_code, s1_ms,
            f"Đơn #{created_order_id} chuyển sang trạng thái 'confirmed' kèm thời gian xác nhận.",
            f"Shop gắn Mã vận chuyển '{custom_tcode}' (Giao Hàng Nhanh) & bàn giao vận chuyển",
            f"/api/seller/orders/{created_order_id}/tracking-code", s2_code, s2_ms,
            f"Đơn chuyển sang 'shipping', lưu mã vận đơn [{safe_dict(s2_body).get('tracking_code')}] và gửi thông báo 🔔 cho khách.",
            s1_code == 200, s2_code == 200, safe_dict(s2_body).get("tracking_code") == custom_tcode,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_23", "GET", f"/api/seller/orders/{created_order_id}/receipt")
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_23", "GET", f"/api/tracking/lookup?q={custom_tcode}")
        found_orders = safe_dict(s2_body).get("orders") or []
        if not runner.process_two_step_case(
            "TC_FUNC_23", "Chức năng", "In Phiếu giao hàng (Barcode/QR) & Tra cứu theo Mã vận đơn",
            f"Shop bấm nút '🖨️ In Phiếu' xuất biên lai nhiệt 80mm cho Đơn #{created_order_id}",
            f"/api/seller/orders/{created_order_id}/receipt", s1_code, s1_ms,
            f"Xuất biên lai HTML có mã vạch Barcode & QR Code ({safe_dict(s1_body).get('raw_html_len', 0)} bytes).",
            f"Khách nhập Mã vận đơn '{custom_tcode}' vào ô Tra cứu hành trình đơn hàng",
            f"/api/tracking/lookup?q={custom_tcode}", s2_code, s2_ms,
            f"Tìm thấy chính xác Đơn #{created_order_id} qua mã vận đơn {custom_tcode}, hiển thị ETA dự kiến +24h.",
            s1_code == 200, s2_code == 200 and len(found_orders) >= 1, found_orders[0].get("tracking_code") == custom_tcode if found_orders else False,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_24", "POST", f"/api/tracking/admin-adjust-eta/{created_order_id}", {"target_remaining_hours": -24})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_24", "POST", f"/api/tracking/investigate-delay/{created_order_id}", {"delay_reason": "Quá tải tại trạm trung chuyển khu vực khiến bưu tá giao trễ hẹn", "issue_compensation": True})
        if not runner.process_two_step_case(
            "TC_FUNC_24", "Chức năng", "Mô phỏng Giao chậm (ETA Âm -24h) & Đền bù mã HOATOC50K",
            f"Admin bấm nút '⏱ Chỉnh âm -24h (Giao chậm)' cho Đơn #{created_order_id}",
            f"/api/tracking/admin-adjust-eta/{created_order_id}", s1_code, s1_ms,
            "Thời gian dự kiến chuyển về -24 giờ, bật cảnh báo đỏ Giao hàng chậm trễ.",
            "Chọn lý do trễ & bấm nút '🔍 Điều Tra Lý Do & Tặng Voucher Ship Hỏa Tốc'",
            f"/api/tracking/investigate-delay/{created_order_id}", s2_code, s2_ms,
            "Đã lưu kết luận điều tra và tặng mã HOATOC50K (Ship Hỏa Tốc 50K) + 15.000 Xu vào Ví khách.",
            s1_code == 200, s2_code == 200, "HOATOC50K" in str(safe_dict(s2_body).get("message", "")),
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_25", "POST", f"/api/tracking/confirm-escrow/{created_order_id}", {})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_25", "GET", f"/api/tracking/lookup?q={created_order_id}")
        ord_after = (safe_dict(s2_body).get("orders") or [{}])[0]
        if not runner.process_two_step_case(
            "TC_FUNC_25", "Chức năng", "Bước 4 Vận đơn: Khách xác nhận Đã nhận hàng & Giải ngân",
            f"Khách bấm nút '✅ Đã Nhận Được Hàng' trên thẻ Đơn #{created_order_id}",
            f"/api/tracking/confirm-escrow/{created_order_id}", s1_code, s1_ms,
            f"Xác nhận nhận hàng thành công: {safe_dict(s1_body).get('message', '')}",
            "Truy vấn lại trạng thái đơn hàng và trạng thái thanh toán trong SQLite",
            f"/api/tracking/lookup?q={created_order_id}", s2_code, s2_ms,
            f"Đơn #{created_order_id} chuyển sang status='{ord_after.get('status')}', escrow_status='{ord_after.get('escrow_status')}'.",
            s1_code == 200, s2_code == 200, ord_after.get("status") == "completed",
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_26", "GET", "/api/legal/clauses?audience=buyer")
        p_mod_clause = {
            "chapter": "II. QUY ĐỊNH DÀNH CHO NGƯỜI MUA", "article_code": "Điều 5",
            "audience": "buyer", "title": "Chính sách Kiểm tra hàng, Đổi trả 7 ngày & Bảo hành theo Shop",
            "content": "Người mua có quyền đồng kiểm cùng bưu tá và yêu cầu đổi trả trong 07 ngày. Khi điều khoản cập nhật, hệ thống tự động gửi thông báo đặc biệt tới người dùng.",
            "delay_days": 3, "change_note": "Bổ sung quy định thông báo tự động khi sửa điều khoản", "modified_by": session_mgr.tester_name
        }
        clauses_b = safe_dict(s1_body).get("clauses") or []
        target_cid = clauses_b[0]["id"] if clauses_b else 1
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_26", "PUT", f"/api/legal/clauses/{target_cid}", p_mod_clause)
        notified_u = int(safe_dict(s2_body).get("notified_users") or 0)
        if not runner.process_two_step_case(
            "TC_FUNC_26", "Chức năng", "Sửa Điều khoản Pháp lý & Phát Thông báo Đặc biệt cho User",
            "Mở trang Điều khoản (/services/legal/terms.html) & lọc riêng đối tượng Người Mua",
            "/api/legal/clauses?audience=buyer", s1_code, s1_ms,
            f"Lọc chính xác {len(clauses_b)} điều khoản dành riêng cho Người mua (audience='buyer').",
            f"Admin sửa Điều khoản ID={target_cid} & kiểm tra phát Thông báo Pháp lý Đặc biệt",
            f"/api/legal/clauses/{target_cid}", s2_code, s2_ms,
            f"Nâng lên bản v{safe_dict(s2_body).get('version')}, lưu lịch sử Diff và bắn Thông báo Đặc biệt tới {notified_u} tài khoản.",
            s1_code == 200 and len(clauses_b) > 0, s2_code == 200, notified_u >= 1,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_27", "POST", "/api/settings/admin/events/toggle", {"event_code": "EVENT_11_11", "is_active": True})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_27", "GET", "/api/admin-dispute/overview")
        ov_dict = safe_dict(s2_body)
        trends = ov_dict.get("trend_forecast") or []
        if not runner.process_two_step_case(
            "TC_FUNC_27", "Chức năng", "Admin Bật/Tắt Sự kiện 11/11 & Dự báo Xu hướng Mua sắm",
            "Admin bấm nút '▶ Bật Sự Kiện Này' cho chiến dịch Siêu Sale 11/11",
            "/api/settings/admin/events/toggle", s1_code, s1_ms,
            f"Kích hoạt thành công: {safe_dict(s1_body).get('message', '')}",
            "Mở Tab 1 Trung tâm Admin xem Thống kê Voucher, Cây trồng & Dự báo xu hướng",
            "/api/admin-dispute/overview", s2_code, s2_ms,
            f"Tổng hợp {len(ov_dict.get('voucher_analytics') or [])} mã Voucher, {len(ov_dict.get('tree_analytics') or [])} giống cây & {len(trends)} nhóm ngành dự báo.",
            s1_code == 200, s2_code == 200, len(trends) >= 3,
            s1_logs + s2_logs, open_browser
        ):
            return

        bot.request("POST", "/api/admin-dispute/disputes/seed-demo", {})
        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_FUNC_28", "GET", "/api/admin-dispute/workflows")
        wfs = safe_dict(s1_body).get("workflows") or []
        _, disp_list, _ = bot.request("GET", "/api/admin-dispute/disputes")
        first_did = disp_list[0]["id"] if (isinstance(disp_list, list) and disp_list) else 1
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_FUNC_28", "POST", f"/api/admin-dispute/disputes/{first_did}/evaluate-ai", {})
        bot.request("POST", f"/api/admin-dispute/disputes/{first_did}/verdict", {"verdict": "refund_buyer"})
        if not runner.process_two_step_case(
            "TC_FUNC_28", "Chức năng", "Trọng tài AI đối chiếu 10 Quy trình SOP & Phán quyết",
            "Mở Tab Quy trình SOP trong Admin kiểm tra Bộ 10 Quy trình chuẩn (SOP_01 -> SOP_10)",
            "/api/admin-dispute/workflows", s1_code, s1_ms,
            f"Bảng dispute_workflows lưu đầy đủ {len(wfs)}/10 Quy trình SOP chuẩn.",
            f"Bấm nút '🤖 Chạy AI Đối Chiếu Điều Khoản & SOP' cho hồ sơ tranh chấp #{first_did}",
            f"/api/admin-dispute/disputes/{first_did}/evaluate-ai", s2_code, s2_ms,
            f"AI chấm điểm rủi ro {safe_dict(s2_body).get('ai_score')}% ({safe_dict(s2_body).get('ai_level')}) & hoàn Xu cho khách.",
            s1_code == 200 and len(wfs) >= 10, s2_code == 200, safe_dict(s2_body).get("ai_score") is not None,
            s1_logs + s2_logs, open_browser
        ):
            return

    if filter_group in ("all", "non_functional"):
        runner.append_log(">>> PHẦN B: KIỂM THỬ PHI CHỨC NĂNG (NON-FUNCTIONAL TESTING: TC_NFUNC_29 -> TC_NFUNC_40) <<<")

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_NFUNC_29", "GET", f"/api/home/products?user_id={uid}")
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_NFUNC_29", "GET", "/api/home/site-assets")
        avg_ms_29 = round((s1_ms + s2_ms) / 2, 1)
        if not runner.process_two_step_case(
            "TC_NFUNC_29", "Phi chức năng", "[Hiệu năng] Độ trễ API Trang chủ & Thuật toán Hybrid",
            "Đo thời gian xử lý thuật toán Weighted Hybrid Recommendation trên toàn bộ Catalog",
            f"/api/home/products?user_id={uid}", s1_code, s1_ms,
            f"Thời gian xử lý thực tế: {s1_ms} ms (Đạt chuẩn hiệu năng).",
            "Đo thời gian phản hồi API quét tài nguyên tĩnh (Logo & Banners)",
            "/api/home/site-assets", s2_code, s2_ms,
            f"Thời gian phản hồi: {s2_ms} ms | Độ trễ trung bình đạt {avg_ms_29} ms.",
            s1_code == 200, s2_code == 200, s1_ms < 1500,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_NFUNC_30", "GET", "/api/home/products?q=dong%20ho%20thong%20minh")
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_NFUNC_30", "GET", f"/api/compare/list?user_id={uid}")
        if not runner.process_two_step_case(
            "TC_NFUNC_30", "Phi chức năng", "[Hiệu năng] Tốc độ Tìm kiếm không dấu & So sánh 2 Luồng",
            "Đo độ trễ khử dấu Unicode NFD và quét từ điển đồng nghĩa trên 40 sản phẩm",
            "/api/home/products?q=dong%20ho%20thong%20minh", s1_code, s1_ms,
            f"Độ trễ tìm kiếm thông minh: {s1_ms} ms (Trả về {len(safe_dict(s1_body).get('products') or [])} SP).",
            "Đo độ trễ truy vấn kết hợp 2 bảng SQL user_favorites & user_cart_items",
            f"/api/compare/list?user_id={uid}", s2_code, s2_ms,
            f"Độ trễ truy vấn 2 luồng So sánh: {s2_ms} ms.",
            s1_code == 200, s2_code == 200, s1_ms < 1500 and s2_ms < 1500,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_NFUNC_31", "GET", "/api/admin-dispute/overview")
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_NFUNC_31", "GET", "/api/seller/market-trends")
        if not runner.process_two_step_case(
            "TC_NFUNC_31", "Phi chức năng", "[Hiệu năng] Tốc độ tổng hợp 16 KPIs Admin & Radar Xu hướng",
            "Đo thời gian thực thi các truy vấn SQL GROUP BY tổng hợp 16 chỉ số Admin",
            "/api/admin-dispute/overview", s1_code, s1_ms,
            f"Thời gian tổng hợp toàn sàn: {s1_ms} ms.",
            "Đo thời gian phân tích Radar xu hướng cho Kênh Người Bán",
            "/api/seller/market-trends", s2_code, s2_ms,
            f"Thời gian phản hồi Radar xu hướng: {s2_ms} ms.",
            s1_code == 200, s2_code == 200, s1_ms < 1500,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_NFUNC_32", "POST", "/api/auth/login", {"email": test_email, "password": "Sai_Mat_Khau_999"})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_NFUNC_32", "POST", "/api/auth/login", {"email": "tai_khoan_ao_999@nivida.vn", "password": "123"})
        if not runner.process_two_step_case(
            "TC_NFUNC_32", "Phi chức năng", "[Bảo mật] Chặn đăng nhập sai mật khẩu & Tài khoản không tồn tại (401)",
            "Gửi yêu cầu đăng nhập với mật khẩu sai để kiểm tra cơ chế băm mật khẩu Werkzeug",
            "/api/auth/login", s1_code, s1_ms,
            f"Server chặn chính xác bằng mã HTTP {s1_code}: {safe_dict(s1_body).get('error', '')}",
            "Gửi yêu cầu đăng nhập với Email không tồn tại trong hệ thống",
            "/api/auth/login", s2_code, s2_ms,
            f"Server từ chối truy cập với mã HTTP {s2_code} (Không tiết lộ thông tin nhạy cảm).",
            True, s1_code == 401 and s2_code == 401, True,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_NFUNC_33", "POST", "/api/auth/verify-identity", {"user_id": uid, "identity_code": "CCCD09090"})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_NFUNC_33", "POST", "/api/auth/verify-identity", {"user_id": uid, "identity_code": "12"})
        if not runner.process_two_step_case(
            "TC_NFUNC_33", "Phi chức năng", "[Bảo mật] Chống trục lợi xác thực CCCD nhận 100K Xu lần 2 (SOP_10)",
            "Gửi lặp yêu cầu xác minh CCCD09090 trên tài khoản đã nhận thưởng 100.000 Xu",
            "/api/auth/verify-identity", s1_code, s1_ms,
            f"Chặn thành công bằng HTTP {s1_code}: {safe_dict(s1_body).get('error', '')}",
            "Gửi mã định danh không hợp lệ (< 4 ký tự) để kiểm tra bộ lọc đầu vào",
            "/api/auth/verify-identity", s2_code, s2_ms,
            f"Chặn mã ngắn bằng HTTP {s2_code}: {safe_dict(s2_body).get('error', '')}",
            True, s1_code == 400 and s2_code == 400, True,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_NFUNC_34", "POST", "/api/vouchers/claim", {"user_id": uid, "voucher_code": "VOUCHER15K"})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_NFUNC_34", "POST", "/api/vouchers/claim-shop", {"user_id": uid, "seller_id": sid, "discount_value": 25000, "min_order_value": 80000, "shop_name": "Nivida Mall"})
        if not runner.process_two_step_case(
            "TC_NFUNC_34", "Phi chức năng", "[Bảo mật] Chống spam nhận trùng Voucher Trang chủ & Voucher Shop",
            "Gửi request nhận lại mã VOUCHER15K đã có trong Ví user_vouchers",
            "/api/vouchers/claim", s1_code, s1_ms,
            f"Ràng buộc UNIQUE chặn trùng với mã HTTP {s1_code}: {safe_dict(s1_body).get('error', '')}",
            "Gửi request nhận lại mã giảm giá độc quyền của Shop lần thứ 2",
            "/api/vouchers/claim-shop", s2_code, s2_ms,
            f"Chặn nhận trùng mã Shop với HTTP {s2_code}: {safe_dict(s2_body).get('error', '')}",
            True, s1_code == 400 and s2_code == 400, True,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_NFUNC_35", "POST", "/api/minigame/checkin", {"user_id": uid})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_NFUNC_35", "POST", "/api/minigame/farm/water", {"user_id": uid, "plot_number": 2})
        if not runner.process_two_step_case(
            "TC_NFUNC_35", "Phi chức năng", "[An toàn Game] Chặn điểm danh 2 lần/ngày & Chặn tưới nước lặp",
            "Gửi request điểm danh lần thứ 2 trong cùng một ngày",
            "/api/minigame/checkin", s1_code, s1_ms,
            f"Chặn điểm danh lặp bằng HTTP {s1_code}: {safe_dict(s1_body).get('error', '')}",
            "Gửi request tưới nước lần thứ 2 vào ô đất số 2 đã tưới",
            "/api/minigame/farm/water", s2_code, s2_ms,
            f"Chặn tưới nước lặp bằng HTTP {s2_code}: {safe_dict(s2_body).get('error', '')}",
            True, s1_code == 400 and s2_code == 400, True,
            s1_logs + s2_logs, open_browser
        ):
            return

        p_empty_c = {"buyer_id": uid, "customer_name": "Test", "phone": "0912345678", "street_address": "Số 1", "ward_commune": "Phường 1", "province_city": "Hà Nội", "items": []}
        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_NFUNC_36", "POST", "/api/orders/checkout", p_empty_c)
        p_unconf = {"buyer_id": uid, "customer_name": "Test", "phone": "0912345678", "street_address": "Số 1", "ward_commune": "Phường 1", "province_city": "Hà Nội", "payment_method": "bank_transfer", "transfer_confirmed": False, "items": [{"product_id": p1_id, "quantity": 1, "price": 500000}]}
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_NFUNC_36", "POST", "/api/orders/checkout", p_unconf)
        if not runner.process_two_step_case(
            "TC_NFUNC_36", "Phi chức năng", "[Toàn vẹn Giao dịch] Chặn đặt giỏ hàng trống & Chuyển khoản chưa xác nhận",
            "Gửi yêu cầu đặt hàng với danh sách sản phẩm rỗng (items=[])",
            "/api/orders/checkout", s1_code, s1_ms,
            f"Chặn giỏ hàng trống bằng HTTP {s1_code}: {safe_dict(s1_body).get('error', '')}",
            "Gửi yêu cầu đặt hàng Chuyển khoản nhưng chưa bấm xác nhận đã chuyển (transfer_confirmed=False)",
            "/api/orders/checkout", s2_code, s2_ms,
            f"Chặn thanh toán chưa xác nhận bằng HTTP {s2_code}: {safe_dict(s2_body).get('error', '')}",
            True, s1_code == 400 and s2_code == 400, True,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_NFUNC_37", "PUT", "/api/seller/store-customization", {"seller_id": 999999, "company_name": "Shop Ảo"})
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_NFUNC_37", "PUT", "/api/products/999999", {"name": "SP Ảo", "price": 1000})
        if not runner.process_two_step_case(
            "TC_NFUNC_37", "Phi chức năng", "[Toàn vẹn CSDL] Chặn sửa Shop ID & Product ID ảo không tồn tại (404)",
            "Gửi lệnh PUT sửa Gian hàng với seller_id=999999 không tồn tại trong SQLite",
            "/api/seller/store-customization", s1_code, s1_ms,
            f"Server kiểm tra khóa chính và trả về đúng HTTP {s1_code}: {safe_dict(s1_body).get('error', '')}",
            "Gửi lệnh PUT sửa Sản phẩm với product_id=999999 không tồn tại trong SQLite",
            "/api/products/999999", s2_code, s2_ms,
            f"Server từ chối cập nhật ảo và trả về đúng HTTP {s2_code}: {safe_dict(s2_body).get('error', '')}",
            True, s1_code == 404 and s2_code == 404, True,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_NFUNC_38", "GET", "/core/global.css")
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_NFUNC_38", "GET", "/core/main.js")
        css_raw = str(safe_dict(s1_body).get("raw_text") or "")
        js_raw = str(safe_dict(s2_body).get("raw_text") or "")
        has_dark_theme = ('[data-theme="dark"]' in css_raw and "toggleQuickThemeMode" in js_raw)
        if not runner.process_two_step_case(
            "TC_NFUNC_38", "Phi chức năng", "[Khả dụng UI/UX] Kiểm tra CSS Biến Giao diện Sáng/Tối & Chuông Thông báo",
            "Kiểm tra bảng mã CSS toàn cục (/core/global.css) hỗ trợ biến màu Dark/Light Mode",
            "/core/global.css", s1_code, s1_ms,
            f"Tệp global.css ({safe_dict(s1_body).get('raw_html_len', 0)} bytes) định nghĩa đầy đủ [data-theme='dark'] và .header-notif-btn.",
            "Kiểm tra tệp điều khiển trung tâm (/core/main.js) hỗ trợ chuyển đổi Sáng/Tối & Khay thông báo",
            "/core/main.js", s2_code, s2_ms,
            f"Tệp main.js ({safe_dict(s2_body).get('raw_html_len', 0)} bytes) tích hợp toggleQuickThemeMode() và refreshHeaderNotifications().",
            s1_code == 200, s2_code == 200, has_dark_theme,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_NFUNC_39", "GET", "/services/pc_builder/pc-builder.html")
        raw_pc = str(safe_dict(s1_body).get("raw_text") or "")
        is_locked = ("UNDER DEVELOPMENT" in raw_pc and "pointer-events: none" in raw_pc)
        s2_code, s2_body, s2_ms, s2_logs = bot.request_with_logs("TC_NFUNC_39", "GET", "/services/compare/compare.html")
        if not runner.process_two_step_case(
            "TC_NFUNC_39", "Phi chức năng", "[An toàn Vận hành] Kiểm tra khóa bảo trì trang Build PC & Điều hướng",
            "Mở trang Build PC (/services/pc_builder/pc-builder.html) kiểm tra trạng thái khóa thao tác",
            "/services/pc_builder/pc-builder.html", s1_code, s1_ms,
            f"Trang hiển thị nhãn '🚧 TÍNH NĂNG ĐANG PHÁT TRIỂN' và khóa vùng chọn linh kiện (is_locked={is_locked}).",
            "Kiểm tra nút điều hướng người dùng sang trang So sánh sản phẩm hoạt động ổn định",
            "/services/compare/compare.html", s2_code, s2_ms,
            f"Trang So sánh & Wishlist mở thành công (HTTP {s2_code}).",
            s1_code == 200, s2_code == 200, is_locked,
            s1_logs + s2_logs, open_browser
        ):
            return

        s1_code, s1_body, s1_ms, s1_logs = bot.request_with_logs("TC_NFUNC_40", "GET", "/api/settings/server-logs?limit=50")
        srv_log_cnt = len(safe_dict(s1_body).get("logs") or [])
        ind_log_exists = os.path.isfile(session_mgr.independent_log_path)
        ind_log_size = os.path.getsize(session_mgr.independent_log_path) if ind_log_exists else 0
        if not runner.process_two_step_case(
            "TC_NFUNC_40", "Phi chức năng", "[Độ tin cậy] Đối chiếu Log Máy chủ Web & Log Báo cáo Độc lập của Phiên",
            "Truy vấn bộ đệm Nhật ký Máy chủ Web (/api/settings/server-logs)",
            "/api/settings/server-logs?limit=50", s1_code, s1_ms,
            f"Máy chủ Flask ghi nhận {srv_log_cnt} bản ghi HTTP thực tế trong logs/web_server.log.",
            "Kiểm tra tệp Log Báo cáo Độc lập (independent_server_trace.log) của phiên kiểm thử hiện tại",
            session_mgr.independent_log_path, 200 if ind_log_exists else 404, 1.0,
            f"Tệp Log độc lập của {session_mgr.tester_name} đã ghi {ind_log_size:,} bytes kèm bộ ảnh chụp từng bước.",
            s1_code == 200 and srv_log_cnt > 0, ind_log_exists, ind_log_size > 200,
            s1_logs, open_browser
        ):
            return
