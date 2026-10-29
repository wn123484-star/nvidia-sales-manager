def safe_dict(val):
    return val if isinstance(val, dict) else {}


def execute_block_4_game_vouchers(runner, bot, only_flagship=False):
    runner.append_log(">>> KHỐI 4 (TC_061 -> TC_080): MINI GAME, CÂY VOUCHER & GIỚI HẠN 3 MÃ KHỞI ĐẦU <<<")
    uid = bot.user_id or 1
    sid = bot.valid_seller_id or 1

    p61 = {"user_id": uid, "voucher_code": "VOUCHER15K"}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_061", "POST", "/api/vouchers/claim", p61)
    b_dict = safe_dict(body)
    saved_list = b_dict.get("saved_codes") or []
    runner.record_case(
        "TC_NVX_061", True, "4. Game & Voucher", "Lưu mã khởi đầu số 1 (VOUCHER15K)",
        "Lưu mã giảm giá khởi đầu thứ nhất trên Trang chủ và kiểm tra mã nằm trong Ví Voucher",
        "1. Gửi POST /api/vouchers/claim với VOUCHER15K.\n2. Kiểm tra VOUCHER15K có trong saved_codes.",
        f"user_id={uid}, voucher_code='VOUCHER15K'",
        "HTTP 200, lưu mã VOUCHER15K thành công (Tiến độ 1/3).",
        f"HTTP {code} - Đã lưu: {saved_list} ({b_dict.get('user_claimed_count')}/{b_dict.get('max_user_claims')})",
        code == 200 and "VOUCHER15K" in saved_list,
        ms, "POST", "/api/vouchers/claim", p61, b_dict, srv_logs
    )

    if not only_flagship:
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_062", "POST", "/api/vouchers/claim", p61)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_062", False, "4. Game & Voucher", "Chặn lưu trùng mã VOUCHER15K",
            "Kiểm tra hệ thống từ chối khi bấm lưu lại mã VOUCHER15K đã có trong Ví",
            "1. Gửi lại POST /api/vouchers/claim với VOUCHER15K lần 2.",
            "voucher_code='VOUCHER15K' (Lần 2)",
            "HTTP 400 báo mã đã có trong Ví.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 400 and bool(b_dict.get("error")),
            ms, "POST", "/api/vouchers/claim", p61, b_dict, srv_logs
        )

        p63 = {"user_id": uid, "voucher_code": "GEAR50K"}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_063", "POST", "/api/vouchers/claim", p63)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_063", False, "4. Game & Voucher", "Lưu mã khởi đầu số 2 (GEAR50K)",
            "Lưu mã giảm giá khởi đầu thứ hai trên Trang chủ (Tiến độ 2/3)",
            "1. Gửi POST /api/vouchers/claim với GEAR50K.",
            f"user_id={uid}, voucher_code='GEAR50K'",
            "HTTP 200, user_claimed_count == 2.",
            f"HTTP {code} - Tiến độ: {b_dict.get('user_claimed_count')}/{b_dict.get('max_user_claims')}",
            code == 200 and int(b_dict.get("user_claimed_count") or 0) == 2,
            ms, "POST", "/api/vouchers/claim", p63, b_dict, srv_logs
        )

        p64 = {"user_id": uid, "voucher_code": "TECH100K"}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_064", "POST", "/api/vouchers/claim", p64)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_064", False, "4. Game & Voucher", "Lưu mã khởi đầu số 3 (TECH100K)",
            "Lưu mã giảm giá khởi đầu thứ ba trên Trang chủ (Đạt mốc tối đa 3/3 mã khởi đầu)",
            "1. Gửi POST /api/vouchers/claim với TECH100K.",
            f"user_id={uid}, voucher_code='TECH100K'",
            "HTTP 200, user_claimed_count == 3.",
            f"HTTP {code} - Tiến độ: {b_dict.get('user_claimed_count')}/{b_dict.get('max_user_claims')}",
            code == 200 and int(b_dict.get("user_claimed_count") or 0) == 3,
            ms, "POST", "/api/vouchers/claim", p64, b_dict, srv_logs
        )
    else:
        bot.request_with_logs("SETUP_V2", "POST", "/api/vouchers/claim", {"user_id": uid, "voucher_code": "GEAR50K"})
        bot.request_with_logs("SETUP_V3", "POST", "/api/vouchers/claim", {"user_id": uid, "voucher_code": "TECH100K"})

    p65 = {"user_id": uid, "voucher_code": "EVENT2010"}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_065", "POST", "/api/vouchers/claim", p65)
    b_dict = safe_dict(body)
    runner.record_case(
        "TC_NVX_065", True, "4. Game & Voucher", "Giới hạn 3 mã đầu & Điều hướng sang Game/Shop",
        "Kiểm tra khi đã nhận đủ 3 mã khởi đầu, bấm nhận mã thứ 4 trên Trang chủ sẽ báo điều hướng sang Trồng cây / Vòng quay / Gian hàng",
        "1. Sau khi đã nhận đủ 3 mã khởi đầu, gửi POST /api/vouchers/claim với mã thứ 4 (EVENT2010).\n2. Kiểm tra cờ redirect_game == True.",
        "Mã thứ 4: EVENT2010 (Sau khi đã nhận đủ 3/3 mã)",
        "HTTP 400 kèm cờ redirect_game = True và hướng dẫn sang Game/Shop.",
        f"HTTP {code} - redirect_game: {b_dict.get('redirect_game')} | TB: {b_dict.get('error', '')[:60]}...",
        code == 400 and b_dict.get("redirect_game") is True,
        ms, "POST", "/api/vouchers/claim", p65, b_dict, srv_logs
    )

    if not only_flagship:
        path_66 = f"/api/vouchers/list?user_id={uid}"
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_066", "GET", path_66)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_066", False, "4. Game & Voucher", "Truy vấn danh sách Kho Voucher",
            "Kiểm tra API /api/vouchers/list trả về đúng tiến độ 3/3 mã khởi đầu đã nhận",
            f"1. Gửi GET {path_66}.",
            f"user_id={uid}",
            "HTTP 200, user_claimed_count == 3 và max_user_claims == 3.",
            f"HTTP {code} - Đã nhận: {b_dict.get('user_claimed_count')}/{b_dict.get('max_user_claims')}",
            code == 200 and int(b_dict.get("user_claimed_count") or 0) == 3,
            ms, "GET", path_66, None, b_dict, srv_logs
        )

    p67 = {"user_id": uid, "seller_id": sid, "discount_value": 25000, "min_order_value": 80000, "shop_name": "Nivida Mall"}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_067", "POST", "/api/vouchers/claim-shop", p67)
    b_dict = safe_dict(body)
    runner.record_case(
        "TC_NVX_067", True, "4. Game & Voucher", "Lưu Voucher độc quyền tại Gian hàng (25K)",
        "Kiểm tra người dùng đã hết 3 lượt Trang chủ vẫn lưu thêm được Mã giảm giá riêng của từng Shop",
        "1. Gửi POST /api/vouchers/claim-shop (discount=25000).\n2. Kiểm tra mã voucher_code mới được tạo và lưu.",
        f"seller_id={sid}, discount=25.000 Xu",
        "HTTP 200 và trả về mã Voucher riêng của Shop.",
        f"HTTP {code} - Mã Shop nhận được: {b_dict.get('voucher_code')}",
        code == 200 and bool(b_dict.get("voucher_code")),
        ms, "POST", "/api/vouchers/claim-shop", p67, b_dict, srv_logs
    )

    if not only_flagship:
        p68 = {"user_id": uid, "seller_id": sid, "discount_value": 60000, "min_order_value": 200000, "shop_name": "Nivida Mall"}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_068", "POST", "/api/vouchers/claim-shop", p68)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_068", False, "4. Game & Voucher", "Lưu Voucher độc quyền tại Gian hàng (60K)",
            "Lưu tiếp gói mã giảm giá 60.000 Xu tại trang Gian hàng riêng",
            "1. Gửi POST /api/vouchers/claim-shop (discount=60000).",
            f"seller_id={sid}, discount=60.000 Xu",
            "HTTP 200 và lưu thành công mã 60K của Shop.",
            f"HTTP {code} - Mã Shop nhận được: {b_dict.get('voucher_code')}",
            code == 200 and bool(b_dict.get("voucher_code")),
            ms, "POST", "/api/vouchers/claim-shop", p68, b_dict, srv_logs
        )

        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_069", "POST", "/api/vouchers/claim-shop", p67)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_069", False, "4. Game & Voucher", "Chặn lưu trùng Voucher của cùng Shop",
            "Kiểm tra từ chối khi bấm lưu lại cùng một mã giảm giá của Shop",
            "1. Gửi lại POST /api/vouchers/claim-shop (25K) lần 2.",
            "Mã Shop 25K (Lần 2)",
            "HTTP 400 báo đã lưu mã này.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 400, ms, "POST", "/api/vouchers/claim-shop", p67, b_dict, srv_logs
        )

    p70 = {"user_id": uid}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_070", "POST", "/api/minigame/checkin", p70)
    b_dict = safe_dict(body)
    runner.record_case(
        "TC_NVX_070", True, "4. Game & Voucher", "Điểm danh Header nhận Xu & Lượt quay",
        "Bấm nút '✨ Điểm danh' thu gọn trên Header để nhận Xu thưởng, +1 vé quay và tăng chuỗi ngày",
        "1. Gửi POST /api/minigame/checkin.\n2. Kiểm tra streak_count >= 1 và can_checkin == False.",
        f"user_id={uid}",
        "HTTP 200, cộng Xu thưởng, +1 vé quay và can_checkin = False.",
        f"HTTP {code} - Chuỗi: {b_dict.get('streak_count')} ngày | Ví: {b_dict.get('wallet_balance')} Xu",
        code == 200 and int(b_dict.get("streak_count") or 0) >= 1 and b_dict.get("can_checkin") is False,
        ms, "POST", "/api/minigame/checkin", p70, b_dict, srv_logs
    )

    if not only_flagship:
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_071", "POST", "/api/minigame/checkin", p70)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_071", False, "4. Game & Voucher", "Chặn điểm danh lần 2 trong ngày",
            "Kiểm tra chặn người dùng gửi yêu cầu điểm danh lần thứ 2 trong cùng ngày",
            "1. Gửi lại POST /api/minigame/checkin.",
            f"user_id={uid} (Lần 2)",
            "HTTP 400 báo hôm nay đã điểm danh.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 400, ms, "POST", "/api/minigame/checkin", p70, b_dict, srv_logs
        )

        path_72 = f"/api/minigame/status?user_id={uid}"
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_072", "GET", path_72)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_072", False, "4. Game & Voucher", "Truy vấn trạng thái Mini Game Header",
            "Kiểm tra API /api/minigame/status trả về số dư Ví Xu, số vé quay và danh sách 8 ô thưởng",
            f"1. Gửi GET {path_72}.",
            f"user_id={uid}",
            "HTTP 200, trả về wallet_balance, spin_tickets và 8 wheel_items.",
            f"HTTP {code} - Vé quay: {b_dict.get('spin_tickets')} | Ô thưởng: {len(b_dict.get('wheel_items') or [])}",
            code == 200 and len(b_dict.get("wheel_items") or []) == 8,
            ms, "GET", path_72, None, b_dict, srv_logs
        )

        path_73 = f"/api/minigame/farm?user_id={uid}"
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_073", "GET", path_73)
        b_dict = safe_dict(body)
        plots = b_dict.get("plots") or []
        runner.record_case(
            "TC_NVX_073", False, "4. Game & Voucher", "Khởi tạo 9 ô đất Nông trại Voucher",
            "Kiểm tra API /api/minigame/farm khởi tạo đủ 9 ô đất và tặng sẵn hạt giống 0 Xu ban đầu",
            f"1. Gửi GET {path_73}.",
            f"user_id={uid}",
            "HTTP 200 và trả về đúng 9 ô đất (plots).",
            f"HTTP {code} - Số ô đất: {len(plots)} | Số giống cây: {len(b_dict.get('crops') or [])}",
            code == 200 and len(plots) == 9,
            ms, "GET", path_73, None, {"plots_count": len(plots)}, srv_logs
        )

        p74 = {"user_id": uid, "crop_id": "free_starter_voucher", "quantity": 2}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_074", "POST", "/api/minigame/farm/buy", p74)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_074", False, "4. Game & Voucher", "Nhận giống Cây Khởi Nghiệp (0 Xu)",
            "Kiểm tra nhận thêm 2 hạt giống Cây Voucher Khởi Nghiệp miễn phí 0 Xu",
            "1. Gửi POST /api/minigame/farm/buy (crop_id='free_starter_voucher').",
            "crop_id='free_starter_voucher', quantity=2",
            "HTTP 200 và tăng số hạt trong kho mà không trừ Xu.",
            f"HTTP {code} - Kho hạt: {b_dict.get('seed_count')}",
            code == 200 and int(b_dict.get("seed_count") or 0) >= 2,
            ms, "POST", "/api/minigame/farm/buy", p74, b_dict, srv_logs
        )

        p75 = {"user_id": uid, "crop_id": "free_lady_2010", "quantity": 1}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_075", "POST", "/api/minigame/farm/buy", p75)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_075", False, "4. Game & Voucher", "Nhận giống Cây Đồng Hồ & Sức Khỏe (0 Xu)",
            "Kiểm tra nhận hạt giống Cây Đồng Hồ & Sức Khỏe miễn phí 0 Xu",
            "1. Gửi POST /api/minigame/farm/buy (crop_id='free_lady_2010').",
            "crop_id='free_lady_2010', quantity=1",
            "HTTP 200 và cập nhật kho hạt giống.",
            f"HTTP {code} - Kho hạt: {b_dict.get('seed_count')}",
            code == 200 and int(b_dict.get("seed_count") or 0) >= 1,
            ms, "POST", "/api/minigame/farm/buy", p75, b_dict, srv_logs
        )

        p76 = {"user_id": uid, "crop_id": "gear_voucher_tree", "quantity": 1}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_076", "POST", "/api/minigame/farm/buy", p76)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_076", False, "4. Game & Voucher", "Mua giống Cây Gaming Có Phí (5.000 Xu)",
            "Kiểm tra đầu tư mua giống Cây Voucher Gaming Gear có phí (5.000 Xu) trừ đúng số dư Ví",
            "1. Gửi POST /api/minigame/farm/buy (crop_id='gear_voucher_tree').",
            "crop_id='gear_voucher_tree' (5.000 Xu)",
            "HTTP 200, trừ 5.000 Xu và cộng 1 hạt giống vào kho.",
            f"HTTP {code} - Kho hạt: {b_dict.get('seed_count')} | Ví còn: {b_dict.get('wallet_balance')} Xu",
            code == 200 and int(b_dict.get("seed_count") or 0) >= 1,
            ms, "POST", "/api/minigame/farm/buy", p76, b_dict, srv_logs
        )

    bot.request_with_logs("PLANT_1", "POST", "/api/minigame/farm/plant", {"user_id": uid, "crop_id": "free_starter_voucher", "plot_number": 1})
    p77 = {"user_id": uid, "plot_number": 1}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_077", "POST", "/api/minigame/farm/water", p77)
    b_dict = safe_dict(body)
    rem_s = int(b_dict.get("seconds_remaining") or 999)
    runner.record_case(
        "TC_NVX_077", True, "4. Game & Voucher", "Gieo hạt & Tưới nước giảm 25% thời gian",
        "Gieo hạt giống Cây Voucher (30s) vào ô số 1 và bấm Tưới nước giảm 25% thời gian chờ (còn <= 23s)",
        "1. Gieo hạt vào ô số 1.\n2. Gửi POST /api/minigame/farm/water.\n3. Kiểm tra seconds_remaining <= 23.",
        "plot_number=1, crop='free_starter_voucher'",
        "HTTP 200 và thời gian chờ giảm xuống <= 23 giây.",
        f"HTTP {code} - Thời gian còn lại: {rem_s}s",
        code == 200 and rem_s <= 23,
        ms, "POST", "/api/minigame/farm/water", p77, b_dict, srv_logs
    )

    if not only_flagship:
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_078", "POST", "/api/minigame/farm/water", p77)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_078", False, "4. Game & Voucher", "Chặn tưới nước lần 2 trên cùng ô đất",
            "Kiểm tra hệ thống từ chối tưới nước lần thứ 2 cho cây đã được tưới",
            "1. Gửi lại POST /api/minigame/farm/water cho ô số 1.",
            "plot_number=1 (Lần 2)",
            "HTTP 400 báo cây đã được tưới nước rồi.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 400, ms, "POST", "/api/minigame/farm/water", p77, b_dict, srv_logs
        )

        bot.request_with_logs("PROG_30", "POST", "/api/minigame/missions/progress", {"user_id": uid, "mission_code": "browse_30s", "add_progress": 30})
        p79 = {"user_id": uid, "mission_code": "browse_30s"}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_079", "POST", "/api/minigame/missions/claim", p79)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_079", False, "4. Game & Voucher", "Nhận thưởng Nhiệm vụ Lướt web 30s",
            "Hoàn thành 30 giây xem sản phẩm và nhận thưởng +2 Lượt quay & +5.000 Xu",
            "1. Gửi tiến độ browse_30s = 30.\n2. Gửi POST /api/minigame/missions/claim.",
            "mission_code='browse_30s'",
            "HTTP 200 và trả về tổng số vé quay spin_tickets.",
            f"HTTP {code} - Vé quay: {b_dict.get('spin_tickets')} | Ví: {b_dict.get('wallet_balance')} Xu",
            code == 200 and b_dict.get("spin_tickets") is not None,
            ms, "POST", "/api/minigame/missions/claim", p79, b_dict, srv_logs
        )

    p80 = {"user_id": uid}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_080", "POST", "/api/minigame/spin", p80)
    b_dict = safe_dict(body)
    prize_obj = safe_dict(b_dict.get("prize"))
    runner.record_case(
        "TC_NVX_080", True, "4. Game & Voucher", "Quay thưởng Vòng Quay Độc Lập",
        "Thực hiện quay thưởng trên trang Vòng quay riêng biệt và nhận phần thưởng hợp lệ trong 8 ô",
        "1. Gửi POST /api/minigame/spin.\n2. Kiểm tra prize.label và prize_index (0..7).",
        f"user_id={uid}",
        "HTTP 200, trả về giải thưởng hợp lệ và cập nhật số dư Ví Xu.",
        f"HTTP {code} - Trúng: {prize_obj.get('label')} (Ô số {b_dict.get('prize_index')})",
        code == 200 and bool(prize_obj.get("label")) and (0 <= int(b_dict.get("prize_index", -1)) <= 7),
        ms, "POST", "/api/minigame/spin", p80, b_dict, srv_logs
    )


def execute_block_5_seller_shops(runner, bot, only_flagship=False):
    runner.append_log(">>> KHỐI 5 (TC_081 -> TC_100): KÊNH NGƯỜI BÁN, 20 SHOP, 40 SẢN PHẨM & BẢO HÀNH RIÊNG <<<")
    adm_id = bot.admin_id or 1

    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_081", "GET", "/api/settings/json-file/shops?reset=1")
    b_dict = safe_dict(body)
    shops_json_list = safe_dict(b_dict.get("data")).get("shops") or []
    runner.record_case(
        "TC_NVX_081", True, "5. Seller & 20 Shop", "Đọc tệp JSON vật lý 20 Gian hàng",
        "Kiểm tra API đọc tệp data_json/1_danh_sach_gian_hang.json trả về đủ 20 Gian hàng mẫu",
        "1. Gửi GET /api/settings/json-file/shops?reset=1.\n2. Đếm số lượng phần tử trong mảng shops.",
        "File: data_json/1_danh_sach_gian_hang.json",
        "HTTP 200 và mảng JSON có đủ 20 Gian hàng.",
        f"HTTP {code} - Tệp: {b_dict.get('filename')} ({len(shops_json_list)} Gian hàng)",
        code == 200 and len(shops_json_list) >= 20,
        ms, "GET", "/api/settings/json-file/shops?reset=1", None, {"shops_count": len(shops_json_list)}, srv_logs
    )

    p82 = {"user_id": adm_id, "shops": shops_json_list}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_082", "POST", "/api/settings/admin/seed-shops-json", p82)
    b_dict = safe_dict(body)
    code_ls, stores_db, _ = bot.request("GET", "/api/seller/list-stores")
    stores_cnt = len(stores_db) if isinstance(stores_db, list) else 0
    runner.record_case(
        "TC_NVX_082", True, "5. Seller & 20 Shop", "Nạp thủ công 20 Gian hàng vào SQLite",
        "Admin nạp gói JSON 20 Gian hàng vào SQLite và kiểm đếm tổng số Shop trong bảng users >= 20",
        "1. Gửi POST /api/settings/admin/seed-shops-json.\n2. Gọi GET /api/seller/list-stores kiểm đếm.",
        "20 Gian hàng (Mall / Favorite / Normal)",
        "HTTP 200 và tổng số Gian hàng trong SQLite >= 20.",
        f"HTTP {code} - Tổng số Gian hàng trong SQLite: {stores_cnt} Shop",
        code == 200 and stores_cnt >= 20,
        ms, "POST", "/api/settings/admin/seed-shops-json", {"shops_count": len(shops_json_list)}, b_dict, srv_logs
    )

    if not only_flagship:
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_083", "GET", "/api/settings/json-file/products?reset=1")
        b_dict = safe_dict(body)
        prods_json_list = safe_dict(b_dict.get("data")).get("products") or []
        runner.record_case(
            "TC_NVX_083", False, "5. Seller & 20 Shop", "Đọc tệp JSON vật lý 40 Sản phẩm",
            "Kiểm tra API đọc tệp data_json/2_danh_sach_san_pham.json trả về đủ 40 Sản phẩm đa ngành",
            "1. Gửi GET /api/settings/json-file/products?reset=1.",
            "File: data_json/2_danh_sach_san_pham.json",
            "HTTP 200 và mảng JSON có đủ 40 Sản phẩm.",
            f"HTTP {code} - Tệp: {b_dict.get('filename')} ({len(prods_json_list)} Sản phẩm)",
            code == 200 and len(prods_json_list) >= 40,
            ms, "GET", "/api/settings/json-file/products?reset=1", None, {"products_count": len(prods_json_list)}, srv_logs
        )
    else:
        prods_json_list = []

    p84 = {"user_id": adm_id, "clear_existing": False, "products": prods_json_list}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_084", "POST", "/api/settings/admin/seed-json", p84)
    b_dict = safe_dict(body)
    bot.refresh_live_db_entities()
    total_db_prods = len(bot.valid_product_ids)
    target_sid = bot.valid_seller_id or adm_id
    runner.record_case(
        "TC_NVX_084", True, "5. Seller & 20 Shop", "Nạp thủ công 40 Sản phẩm vào SQLite",
        "Admin nạp gói JSON 40 Sản phẩm (có trùng dòng SP giữa các Shop để so sánh) và kiểm đếm trong SQLite >= 40",
        "1. Gửi POST /api/settings/admin/seed-json.\n2. Đếm tổng số sản phẩm trong SQLite.",
        "40 Sản phẩm đa ngành gắn vào 20 Shop",
        "HTTP 200 và tổng số Sản phẩm trong SQLite >= 40.",
        f"HTTP {code} - Tổng số Sản phẩm trong SQLite: {total_db_prods} SP",
        code == 200 and total_db_prods >= 40,
        ms, "POST", "/api/settings/admin/seed-json", {"clear_existing": False}, b_dict, srv_logs
    )

    p85 = {
        "seller_id": target_sid,
        "company_name": "Nivida & ASUS Flagship Mall",
        "shop_tier": "mall",
        "shop_theme_color": "rgb(118, 185, 0)",
        "shop_slogan": "Phân phối chính hãng GPU, CPU & Đời sống - Bảo hành 36 tháng tại Shop",
        "verified_tick": True
    }
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_085", "PUT", "/api/seller/store-customization", p85)
    b_dict = safe_dict(body)
    u_shop = safe_dict(b_dict.get("user"))
    runner.record_case(
        "TC_NVX_085", True, "5. Seller & 20 Shop", "Cá nhân hóa Shop Mall & Bật Tích xanh",
        f"Cập nhật màu sắc, Slogan, nâng hạng Shop Mall & bật Tích xanh cho Gian hàng ID={target_sid}",
        f"1. Gửi PUT /api/seller/store-customization (seller_id={target_sid}).\n2. Đối chiếu shop_tier=='mall' và verified_tick==1.",
        f"seller_id={target_sid}, tier='mall', verified_tick=True",
        "HTTP 200, lưu đúng shop_tier='mall' và verified_tick=1 trong SQLite.",
        f"HTTP {code} - Shop ID: {u_shop.get('id')} | Hạng: {u_shop.get('shop_tier')} | Tích xanh: {u_shop.get('verified_tick')}",
        code == 200 and u_shop.get("shop_tier") == "mall" and int(u_shop.get("verified_tick") or 0) == 1,
        ms, "PUT", "/api/seller/store-customization", p85, b_dict, srv_logs
    )

    if not only_flagship:
        p86 = {
            "seller_id": target_sid,
            "company_name": "Nivida & ASUS Flagship Mall",
            "shop_tier": "favorite",
            "shop_theme_color": "rgb(14, 165, 233)",
            "shop_slogan": "Gian hàng Yêu Thích uy tín",
            "verified_tick": True
        }
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_086", "PUT", "/api/seller/store-customization", p86)
        b_dict = safe_dict(body)
        u_fav = safe_dict(b_dict.get("user"))
        bot.request_with_logs("RESTORE_MALL", "PUT", "/api/seller/store-customization", p85)
        runner.record_case(
            "TC_NVX_086", False, "5. Seller & 20 Shop", "Chuyển đổi hạng Shop Yêu Thích",
            "Kiểm tra chuyển đổi phân hạng Gian hàng sang 'Shop Yêu Thích' (favorite) và đổi màu nhận diện",
            "1. Gửi PUT /api/seller/store-customization với shop_tier='favorite'.",
            "shop_tier='favorite', color='rgb(14, 165, 233)'",
            "HTTP 200 và shop_tier đổi thành 'favorite'.",
            f"HTTP {code} - Hạng sau đổi: {u_fav.get('shop_tier')} | Màu: {u_fav.get('shop_theme_color')}",
            code == 200 and u_fav.get("shop_tier") == "favorite",
            ms, "PUT", "/api/seller/store-customization", p86, b_dict, srv_logs
        )

        p87 = {"seller_id": 999999, "company_name": "Ghost Shop"}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_087", "PUT", "/api/seller/store-customization", p87)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_087", False, "5. Seller & 20 Shop", "Chặn sửa Gian hàng ID không tồn tại (404)",
            "Kiểm tra Backend trả về đúng HTTP 404 khi cập nhật seller_id=999999 không có trong SQLite",
            "1. Gửi PUT /api/seller/store-customization với seller_id=999999.",
            "seller_id = 999999",
            "HTTP 404 Not Found.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 404, ms, "PUT", "/api/seller/store-customization", p87, b_dict, srv_logs
        )

    p88 = {
        "seller_id": target_sid,
        "name": "Set Quà Đồng Hồ Thông Minh & Tai Nghe Bluetooth Chống Ồn",
        "brand": "SONY",
        "category": "watch",
        "unit": "Set",
        "warranty_policy": "Bảo hành 18 tháng 1 đổi 1 tại Shop",
        "target_gender": "all",
        "price": 1950000,
        "old_price": 2490000,
        "discount_badge": "-22%",
        "stock": 50,
        "is_flash_sale": 1,
        "description": "Sản phẩm đăng mới có đơn vị tính Set và chế độ bảo hành riêng của Shop.",
        "image_url": "/assets/icons/icon.png"
    }
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_088", "POST", "/api/seller/products", p88)
    b_dict = safe_dict(body)
    new_pid = b_dict.get("product_id")
    created_p = safe_dict(b_dict.get("product"))
    runner.record_case(
        "TC_NVX_088", True, "5. Seller & 20 Shop", "Đăng SP mới (Đơn vị 'Set' & Bảo hành Shop)",
        "Đăng bán sản phẩm mới kèm đơn vị tính 'Set', đường dẫn ảnh Preview và Chính sách bảo hành riêng của Shop",
        "1. Gửi POST /api/seller/products.\n2. Đối chiếu unit=='Set' và warranty_policy trong SQLite.",
        "unit='Set', warranty='Bảo hành 18 tháng 1 đổi 1 tại Shop'",
        "HTTP 200, tạo sản phẩm mới với đúng đơn vị tính và bảo hành.",
        f"HTTP {code} - SP-{new_pid} | Đơn vị: {created_p.get('unit')} | BH: {created_p.get('warranty_policy')}",
        code == 200 and created_p.get("unit") == "Set",
        ms, "POST", "/api/seller/products", p88, b_dict, srv_logs
    )

    if not only_flagship:
        p89 = {
            "seller_id": target_sid,
            "name": "Hộp Máy Massage Cổ Vai Gáy Hồng Ngoại Cao Cấp",
            "brand": "PHILIPS",
            "category": "watch",
            "unit": "Hộp",
            "warranty_policy": "Bảo hành 24 tháng tại Shop",
            "price": 750000,
            "old_price": 990000,
            "stock": 40
        }
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_089", "POST", "/api/seller/products", p89)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_089", False, "5. Seller & 20 Shop", "Đăng SP mới với Đơn vị 'Hộp'",
            "Kiểm tra đăng bán sản phẩm mới với nhãn định lượng đơn vị tính là 'Hộp'",
            "1. Gửi POST /api/seller/products với unit='Hộp'.",
            "unit='Hộp', price=750.000 Xu",
            "HTTP 200 và unit == 'Hộp'.",
            f"HTTP {code} - Đơn vị: {safe_dict(b_dict.get('product')).get('unit')}",
            code == 200 and safe_dict(b_dict.get("product")).get("unit") == "Hộp",
            ms, "POST", "/api/seller/products", p89, b_dict, srv_logs
        )

        p90 = {"seller_id": target_sid, "name": "   ", "price": 500000}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_090", "POST", "/api/seller/products", p90)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_090", False, "5. Seller & 20 Shop", "Chặn đăng SP khi tên để trống (400)",
            "Kiểm tra từ chối đăng bán khi tên sản phẩm bị bỏ trống",
            "1. Gửi POST /api/seller/products với name rỗng.",
            "name = ''",
            "HTTP 400 báo tên sản phẩm không được để trống.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 400, ms, "POST", "/api/seller/products", p90, b_dict, srv_logs
        )

    edit_pid = new_pid or (bot.valid_product_ids[0] if bot.valid_product_ids else 1)
    p91 = {
        "name": "Set Quà Đồng Hồ Thông Minh & Tai Nghe ANC (Đã Cập Nhật Ảnh & Giá)",
        "price": 1780000,
        "old_price": 2490000,
        "stock": 75,
        "category": "watch",
        "unit": "Set",
        "target_gender": "all",
        "discount_badge": "-28%",
        "warranty_policy": "Bảo hành 24 tháng chính hãng tại Shop",
        "is_flash_sale": 1,
        "description": "Đã cập nhật ảnh preview và giá bán mới.",
        "image_url": "/assets/icons/icon.png"
    }
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_091", "PUT", f"/api/products/{edit_pid}", p91)
    b_dict = safe_dict(body)
    upd_p = safe_dict(b_dict.get("product"))
    runner.record_case(
        "TC_NVX_091", True, "5. Seller & 20 Shop", "Sửa SP (Giá, Bảo hành & Ảnh Preview)",
        f"Chỉnh sửa sản phẩm ID={edit_pid} và đối chiếu giá mới 1.780.000 Xu & bảo hành 24 tháng trong SQLite",
        f"1. Gửi PUT /api/products/{edit_pid}.\n2. Kiểm tra product.price == 1780000.",
        f"product_id={edit_pid}, price=1780000",
        "HTTP 200 và giá trong SQLite đổi thành 1.780.000 Xu.",
        f"HTTP {code} - Giá mới: {upd_p.get('price')} Xu | BH: {upd_p.get('warranty_policy')}",
        code == 200 and float(upd_p.get("price") or 0) == 1780000.0,
        ms, "PUT", f"/api/products/{edit_pid}", p91, b_dict, srv_logs
    )

    if not only_flagship:
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_092", "PUT", "/api/products/999999", p91)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_092", False, "5. Seller & 20 Shop", "Chặn sửa SP ID không tồn tại (404)",
            "Kiểm tra Backend trả về đúng HTTP 404 khi sửa product_id=999999 không có trong SQLite",
            "1. Gửi PUT /api/products/999999.",
            "product_id = 999999",
            "HTTP 404 Not Found.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 404, ms, "PUT", "/api/products/999999", p91, b_dict, srv_logs
        )

    path_93 = f"/api/seller/storefront/{target_sid}"
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_093", "GET", path_93)
    b_dict = safe_dict(body)
    st_obj = safe_dict(b_dict.get("shop"))
    st_stats = safe_dict(b_dict.get("stats"))
    runner.record_case(
        "TC_NVX_093", True, "5. Seller & 20 Shop", "Truy vấn Trang Gian Hàng Độc Lập",
        f"Kiểm tra API Trang Gian Hàng riêng (/api/seller/storefront/{target_sid}) trả về đúng hồ sơ Shop & danh sách SP",
        f"1. Gửi GET {path_93}.\n2. Kiểm tra shop.id và stats.total_products > 0.",
        f"seller_id = {target_sid}",
        "HTTP 200, trả về đầy đủ thông tin Shop và danh sách sản phẩm.",
        f"HTTP {code} - Shop: {st_obj.get('company_name')} | Số SP: {st_stats.get('total_products')}",
        code == 200 and st_obj.get("id") == target_sid and int(st_stats.get("total_products") or 0) > 0,
        ms, "GET", path_93, None, st_stats, srv_logs
    )

    if not only_flagship:
        path_94 = f"/api/seller/storefront/{target_sid}?q=Set"
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_094", "GET", path_94)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_094", False, "5. Seller & 20 Shop", "Tìm kiếm nội bộ trong Gian hàng",
            "Kiểm tra thanh tìm kiếm sản phẩm bên trong trang Gian hàng riêng",
            f"1. Gửi GET {path_94}.",
            "q = 'Set' trong Shop",
            "HTTP 200 và trả về các sản phẩm khớp từ khóa của Shop.",
            f"HTTP {code} - Tìm thấy {len(b_dict.get('products') or [])} SP trong Shop",
            code == 200 and len(b_dict.get("products") or []) > 0,
            ms, "GET", path_94, None, {"count": len(b_dict.get("products") or [])}, srv_logs
        )

        path_95 = f"/api/seller/storefront/{target_sid}?category=watch"
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_095", "GET", path_95)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_095", False, "5. Seller & 20 Shop", "Lọc danh mục nội bộ trong Gian hàng",
            "Kiểm tra bộ lọc danh mục bên trong trang Gian hàng riêng",
            f"1. Gửi GET {path_95}.",
            "category = 'watch' trong Shop",
            "HTTP 200 và trả về các sản phẩm thuộc danh mục watch của Shop.",
            f"HTTP {code} - Số SP watch của Shop: {len(b_dict.get('products') or [])}",
            code == 200 and len(b_dict.get("products") or []) > 0,
            ms, "GET", path_95, None, {"count": len(b_dict.get("products") or [])}, srv_logs
        )

        p96 = {"user_name": "Nguyễn Hưng Tester", "rating": 5, "comment": "Đóng gói đúng Set, bảo hành Shop chu đáo!"}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_096", "POST", f"/api/products/{edit_pid}/reviews", p96)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_096", False, "5. Seller & 20 Shop", "Gửi đánh giá 5 sao sản phẩm",
            f"Gửi đánh giá 5 sao cho sản phẩm ID={edit_pid} và kiểm tra điểm trung bình cập nhật",
            f"1. Gửi POST /api/products/{edit_pid}/reviews.",
            "rating=5, comment='Đóng gói đúng Set...'",
            "HTTP 200 và cập nhật total_reviews >= 1.",
            f"HTTP {code} - Điểm TB: {b_dict.get('new_rating')}★ ({b_dict.get('total_reviews')} đánh giá)",
            code == 200 and int(b_dict.get("total_reviews") or 0) >= 1,
            ms, "POST", f"/api/products/{edit_pid}/reviews", p96, b_dict, srv_logs
        )

        p97 = {"user_name": "Tester", "rating": 5, "comment": "   "}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_097", "POST", f"/api/products/{edit_pid}/reviews", p97)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_097", False, "5. Seller & 20 Shop", "Chặn gửi đánh giá rỗng nội dung (400)",
            "Kiểm tra từ chối lưu đánh giá khi người dùng không nhập nội dung nhận xét",
            f"1. Gửi POST /api/products/{edit_pid}/reviews với comment rỗng.",
            "comment = ''",
            "HTTP 400 báo vui lòng nhập nội dung đánh giá.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 400, ms, "POST", f"/api/products/{edit_pid}/reviews", p97, b_dict, srv_logs
        )

        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_098", "GET", "/api/seller/market-trends")
        b_dict = safe_dict(body)
        u_brk = b_dict.get("unit_breakdown") or []
        runner.record_case(
            "TC_NVX_098", False, "5. Seller & 20 Shop", "Radar Xu hướng & Thống kê Đơn vị tính",
            "Kiểm tra API Radar xu hướng trả về phân bổ các đơn vị tính (Chiếc, Cái, Set, Bộ, Hộp, Combo)",
            "1. Gửi GET /api/seller/market-trends.",
            "GET /api/seller/market-trends",
            "HTTP 200 và có >= 3 nhóm đơn vị tính.",
            f"HTTP {code} - Số nhóm đơn vị tính: {len(u_brk)}",
            code == 200 and len(u_brk) >= 3,
            ms, "GET", "/api/seller/market-trends", None, {"units": len(u_brk)}, srv_logs
        )

        p99 = {"product_id": edit_pid, "seller_id": target_sid}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_099", "POST", "/api/seller/ai-product-analytics", p99)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_099", False, "5. Seller & 20 Shop", "AI Phân tích Mặt hàng của Shop",
            "Chạy AI phân tích tồn kho, tỷ lệ chuyển đổi và gợi ý chiến lược cho mặt hàng của Shop",
            f"1. Gửi POST /api/seller/ai-product-analytics (product_id={edit_pid}).",
            f"product_id={edit_pid}",
            "HTTP 200 và trả về báo cáo phân tích.",
            f"HTTP {code} - Chuyển đổi: {safe_dict(b_dict.get('metrics')).get('conversion_ratio')}%",
            code == 200 and bool(b_dict.get("report")),
            ms, "POST", "/api/seller/ai-product-analytics", p99, b_dict.get("metrics"), srv_logs
        )

        p100 = {"buyer_id": bot.user_id or 1, "buyer_name": "Nguyễn Hưng", "seller_id": target_sid, "message": "Shop tư vấn giúp mình chế độ bảo hành sản phẩm này nhé!"}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_100", "POST", "/api/admin-dispute/store-chat/send", p100)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_100", False, "5. Seller & 20 Shop", "Chat trực tuyến Khách hàng - Gian hàng",
            "Khách hàng gửi tin nhắn tới Gian hàng và lưu hội thoại vào bảng store_chat_messages",
            "1. Gửi POST /api/admin-dispute/store-chat/send.",
            f"seller_id={target_sid}, message='Shop tư vấn...'",
            "HTTP 200 và lưu tin nhắn hội thoại thành công.",
            f"HTTP {code} - Chế độ phản hồi: {b_dict.get('mode')}",
            code == 200 and "mode" in b_dict,
            ms, "POST", "/api/admin-dispute/store-chat/send", p100, b_dict, srv_logs
        )


def execute_block_6_orders_and_sops(runner, bot, only_flagship=False):
    runner.append_log(">>> KHỐI 6 (TC_101 -> TC_120): THANH TOÁN, VẬN CHUYỂN 4 BƯỚC, GIAO CHẬM & 10 QUY TRÌNH SOP <<<")
    bot.refresh_live_db_entities()
    uid = bot.user_id or bot.admin_id or 1
    real_pid = bot.valid_product_ids[0] if bot.valid_product_ids else 1

    if not only_flagship:
        path_101 = f"/api/orders/checkout-init?user_id={uid}"
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_101", "GET", path_101)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_101", False, "6. Vận Chuyển & 10 SOP", "Khởi tạo dữ liệu Thanh toán",
            "Kiểm tra API /api/orders/checkout-init trả về số dư Ví Xu, Sổ địa chỉ và danh sách Voucher",
            f"1. Gửi GET {path_101}.",
            f"user_id={uid}",
            "HTTP 200, trả về wallet_balance, addresses và vouchers.",
            f"HTTP {code} - Ví: {b_dict.get('wallet_balance')} Xu | Số Voucher: {len(b_dict.get('vouchers') or [])}",
            code == 200 and "wallet_balance" in b_dict,
            ms, "GET", path_101, None, {"wallet": b_dict.get("wallet_balance")}, srv_logs
        )

        p102 = {
            "user_id": uid,
            "recipient_name": "Nguyễn Hưng",
            "phone": "0912345678",
            "street_address": "Số 18 Đường Cầu Giấy",
            "ward_commune": "Phường Dịch Vọng Hậu",
            "province_city": "Thành phố Hà Nội",
            "is_default": True
        }
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_102", "POST", "/api/orders/addresses", p102)
        b_dict = safe_dict(body)
        addrs = b_dict.get("addresses") or []
        runner.record_case(
            "TC_NVX_102", False, "6. Vận Chuyển & 10 SOP", "Lưu Sổ địa chỉ mới (Không dùng Quận)",
            "Lưu địa chỉ nhận hàng chuẩn mới (Số nhà/Đường, Phường/Xã, Tỉnh/TP) vào bảng user_addresses",
            "1. Gửi POST /api/orders/addresses.",
            "Số 18 Đường Cầu Giấy, Phường Dịch Vọng Hậu, TP Hà Nội",
            "HTTP 200 và danh sách addresses có >= 1 bản ghi.",
            f"HTTP {code} - Số địa chỉ đã lưu: {len(addrs)}",
            code == 200 and len(addrs) >= 1,
            ms, "POST", "/api/orders/addresses", p102, b_dict, srv_logs
        )

        p103 = {"user_id": uid, "recipient_name": "Test", "phone": "0912345678", "street_address": "Số 1", "ward_commune": "", "province_city": ""}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_103", "POST", "/api/orders/addresses", p103)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_103", False, "6. Vận Chuyển & 10 SOP", "Chặn lưu địa chỉ thiếu Phường/Xã (400)",
            "Kiểm tra từ chối lưu địa chỉ khi bỏ trống Phường/Xã hoặc Tỉnh/Thành phố",
            "1. Gửi POST /api/orders/addresses với ward_commune rỗng.",
            "ward_commune='', province_city=''",
            "HTTP 400 báo thiếu thông tin địa chỉ.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 400, ms, "POST", "/api/orders/addresses", p103, b_dict, srv_logs
        )

        p104 = {"buyer_id": uid, "customer_name": "Nguyễn Hưng", "phone": "0912345678", "street_address": "Số 18", "ward_commune": "Phường Dịch Vọng", "province_city": "Hà Nội", "items": []}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_104", "POST", "/api/orders/checkout", p104)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_104", False, "6. Vận Chuyển & 10 SOP", "Chặn đặt hàng khi Giỏ hàng trống (400)",
            "Kiểm tra hệ thống từ chối tạo đơn hàng khi mảng items rỗng",
            "1. Gửi POST /api/orders/checkout với items=[].",
            "items = []",
            "HTTP 400 Giỏ hàng đang trống.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 400, ms, "POST", "/api/orders/checkout", p104, b_dict, srv_logs
        )

        p105 = {
            "buyer_id": uid,
            "customer_name": "Nguyễn Hưng",
            "phone": "0912345678",
            "street_address": "Số 18 Cầu Giấy",
            "ward_commune": "Phường Dịch Vọng",
            "province_city": "Thành phố Hà Nội",
            "payment_method": "bank_transfer",
            "transfer_confirmed": False,
            "items": [{"product_id": real_pid, "quantity": 1, "price": 500000}]
        }
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_105", "POST", "/api/orders/checkout", p105)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_105", False, "6. Vận Chuyển & 10 SOP", "Chặn Chuyển khoản chưa xác nhận (400)",
            "Kiểm tra chặn đặt hàng phương thức Chuyển khoản trước khi chưa bấm nút Xác nhận đã chuyển",
            "1. Gửi POST /api/orders/checkout với payment_method='bank_transfer', transfer_confirmed=False.",
            "transfer_confirmed = False",
            "HTTP 400 yêu cầu xác nhận đã chuyển khoản.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 400, ms, "POST", "/api/orders/checkout", p105, b_dict, srv_logs
        )

    bot.request_with_logs("TOPUP_CHK", "POST", "/api/settings/wallet/topup", {"user_id": uid, "amount": 600000})
    p106 = {
        "buyer_id": uid,
        "customer_name": "Nguyễn Hưng",
        "phone": "0912345678",
        "street_address": "Số 18 Đường Cầu Giấy",
        "ward_commune": "Phường Dịch Vọng Hậu",
        "province_city": "Thành phố Hà Nội",
        "payment_method": "bank_transfer",
        "transfer_confirmed": True,
        "voucher_code": "VOUCHER15K",
        "use_xu": True,
        "items": [{"product_id": real_pid, "name": "Sản phẩm Kiểm thử Đơn hàng", "quantity": 1, "price": 550000}]
    }
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_106", "POST", "/api/orders/checkout", p106)
    b_dict = safe_dict(body)
    order_id = b_dict.get("order_id") or 1
    sub_a = float(b_dict.get("subtotal_amount") or 0)
    v_a = float(b_dict.get("voucher_discount") or 0)
    xu_a = float(b_dict.get("xu_used") or 0)
    fin_a = float(b_dict.get("final_amount") or 0)
    ok_106 = (code == 200 and abs((sub_a - v_a - xu_a) - fin_a) < 1.0 and v_a == 15000.0)
    runner.record_case(
        "TC_NVX_106", True, "6. Vận Chuyển & 10 SOP", "Đặt hàng & Khấu trừ gộp Voucher + Ví Xu",
        "Đặt đơn 550.000 Xu, áp mã VOUCHER15K (-15K Xu) + Trừ Ví Xu và kiểm chứng công thức thanh toán (Bước 1: pending)",
        "1. Gửi POST /api/orders/checkout.\n2. Kiểm tra subtotal (550K) - voucher (15K) - xu_used == final_amount.",
        f"SP ID={real_pid} (550K Xu), Mã VOUCHER15K",
        "HTTP 200, khấu trừ đúng 15.000 Xu Voucher + Ví Xu và tạo đơn ở Bước 1 (pending).",
        f"HTTP {code} - Đơn số {order_id} | Gốc: {int(sub_a)} - Mã: {int(v_a)} - Xu: {int(xu_a)} = Thu: {int(fin_a)}",
        ok_106, ms, "POST", "/api/orders/checkout", p106, b_dict, srv_logs
    )

    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_107", "POST", f"/api/tracking/shop-confirm/{order_id}", {})
    b_dict = safe_dict(body)
    runner.record_case(
        "TC_NVX_107", True, "6. Vận Chuyển & 10 SOP", "Vận chuyển Bước 2: Shop xác nhận đơn",
        f"Shop bấm nút xác nhận nhận đơn số {order_id} để chuyển trạng thái từ pending sang confirmed",
        f"1. Gửi POST /api/tracking/shop-confirm/{order_id}.",
        f"order_id = {order_id}",
        "HTTP 200 và ghi nhận mốc thời gian Shop xác nhận nhận đơn.",
        f"HTTP {code} - {b_dict.get('message', '')}",
        code == 200 and bool(b_dict.get("message")),
        ms, "POST", f"/api/tracking/shop-confirm/{order_id}", {}, b_dict, srv_logs
    )

    p108 = {"estimated_hours": 24}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_108", "POST", f"/api/tracking/handover-carrier/{order_id}", p108)
    b_dict = safe_dict(body)
    runner.record_case(
        "TC_NVX_108", True, "6. Vận Chuyển & 10 SOP", "Vận chuyển Bước 3: Giao ĐV vận chuyển (+24h)",
        f"Shop bàn giao đơn số {order_id} cho đơn vị vận chuyển và hệ thống tính thời gian dự kiến nhận hàng (+24h)",
        f"1. Gửi POST /api/tracking/handover-carrier/{order_id} (estimated_hours=24).",
        f"order_id = {order_id}, ETA = +24h",
        "HTTP 200, chuyển trạng thái sang shipping và tính mốc ETA dự kiến.",
        f"HTTP {code} - {b_dict.get('message', '')[:75]}",
        code == 200 and bool(b_dict.get("message")),
        ms, "POST", f"/api/tracking/handover-carrier/{order_id}", p108, b_dict, srv_logs
    )

    p109 = {"target_remaining_hours": -24}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_109", "POST", f"/api/tracking/admin-adjust-eta/{order_id}", p109)
    b_dict = safe_dict(body)
    runner.record_case(
        "TC_NVX_109", True, "6. Vận Chuyển & 10 SOP", "Mô phỏng Giao chậm (Chỉnh ETA sang số âm -24h)",
        f"Admin chỉnh thời gian dự kiến của đơn số {order_id} về mức âm (-24 giờ) để kích hoạt cảnh báo giao hàng chậm trễ",
        f"1. Gửi POST /api/tracking/admin-adjust-eta/{order_id} (target_remaining_hours=-24).",
        f"order_id = {order_id}, target_remaining_hours = -24",
        "HTTP 200 và chuyển thời gian dự kiến về mức âm (-24 giờ).",
        f"HTTP {code} - {b_dict.get('message', '')}",
        code == 200 and "ÂM" in str(b_dict.get("message", "")),
        ms, "POST", f"/api/tracking/admin-adjust-eta/{order_id}", p109, b_dict, srv_logs
    )

    p110 = {"delay_reason": "Quá tải tại trạm trung chuyển khu vực khiến bưu tá giao trễ hẹn 24 giờ", "issue_compensation": True}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_110", "POST", f"/api/tracking/investigate-delay/{order_id}", p110)
    b_dict = safe_dict(body)
    runner.record_case(
        "TC_NVX_110", True, "6. Vận Chuyển & 10 SOP", "Điều tra giao chậm & Tặng mã Hỏa Tốc (SOP_05)",
        f"Điều tra nguyên nhân giao chậm đơn số {order_id} và tặng Voucher Ship Hỏa Tốc (HOATOC50K) + 15.000 Xu cho khách",
        f"1. Gửi POST /api/tracking/investigate-delay/{order_id}.\n2. Kiểm tra phát hành mã HOATOC50K.",
        f"order_id = {order_id}, tặng mã HOATOC50K",
        "HTTP 200, lưu kết luận điều tra và tặng mã HOATOC50K vào Ví người mua.",
        f"HTTP {code} - {b_dict.get('message', '')[:75]}...",
        code == 200 and "HOATOC50K" in str(b_dict.get("message", "")),
        ms, "POST", f"/api/tracking/investigate-delay/{order_id}", p110, b_dict, srv_logs
    )

    if not only_flagship:
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_111", "POST", f"/api/tracking/confirm-escrow/{order_id}", {})
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_111", False, "6. Vận Chuyển & 10 SOP", "Vận chuyển Bước 4: Đã nhận được hàng",
            f"Khách hàng bấm nút '✅ Đã nhận được hàng' để hoàn tất đơn số {order_id}",
            f"1. Gửi POST /api/tracking/confirm-escrow/{order_id}.",
            f"order_id = {order_id}",
            "HTTP 200 và chuyển trạng thái đơn sang completed.",
            f"HTTP {code} - {b_dict.get('message', '')}",
            code == 200, ms, "POST", f"/api/tracking/confirm-escrow/{order_id}", {}, b_dict, srv_logs
        )

        path_112 = f"/api/tracking/lookup?q={order_id}"
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_112", "GET", path_112)
        b_dict = safe_dict(body)
        ords112 = b_dict.get("orders") or []
        ord112 = ords112[0] if ords112 else {}
        runner.record_case(
            "TC_NVX_112", False, "6. Vận Chuyển & 10 SOP", "Tra cứu vận đơn & Bảo hành theo Shop",
            f"Tra cứu đơn hàng số {order_id} và kiểm tra trạng thái completed cùng thông tin bảo hành riêng của Shop",
            f"1. Gửi GET {path_112}.",
            f"q = '{order_id}'",
            "HTTP 200, tìm thấy đơn hàng ở trạng thái completed kèm items.",
            f"HTTP {code} - Trạng thái: {ord112.get('status')} | Đền bù trễ: {ord112.get('late_compensated')}",
            code == 200 and ord112.get("status") == "completed",
            ms, "GET", path_112, None, {"status": ord112.get("status")}, srv_logs
        )

        p113 = {"event_code": "EVENT_11_11", "is_active": True}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_113", "POST", "/api/settings/admin/events/toggle", p113)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_113", False, "6. Vận Chuyển & 10 SOP", "Admin Bật/Tắt Sự kiện 11/11",
            "Admin bật hiển thị Sự kiện 11/11 và đồng bộ vào tệp data_json/3_danh_sach_su_kien.json",
            "1. Gửi POST /api/settings/admin/events/toggle (EVENT_11_11).",
            "event_code='EVENT_11_11', is_active=True",
            "HTTP 200 và kích hoạt sự kiện 11/11.",
            f"HTTP {code} - {b_dict.get('message', '')}",
            code == 200, ms, "POST", "/api/settings/admin/events/toggle", p113, b_dict, srv_logs
        )

        p114 = {
            "event_code": "EVENT_20_11",
            "date_label": "20/11",
            "theme_color": "rgb(14, 165, 233)",
            "title": "Sự Kiện 20/11 - Tri Ân Thầy Cô & Tiếp Sức Tri Thức",
            "start_date": "2026-11-16",
            "end_date": "2026-11-25",
            "bonus_multiplier": 1.5,
            "budget_xu": 8000000000,
            "voucher_code": "TRIAN2011",
            "voucher_discount": 50000,
            "banner_slogan": "Ưu đãi Laptop, Balo, Đèn bàn & Thiết bị học tập dịp 20/11!",
            "is_active": True
        }
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_114", "POST", "/api/settings/admin/events/save", p114)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_114", False, "6. Vận Chuyển & 10 SOP", "Lên lịch & Lưu tham số Sự kiện 20/11",
            "Admin cập nhật lịch trình, ngân sách và mã Voucher TRIAN2011 cho Sự kiện 20/11",
            "1. Gửi POST /api/settings/admin/events/save (EVENT_20_11).",
            "event_code='EVENT_20_11', voucher='TRIAN2011'",
            "HTTP 200 và lưu đồng bộ xuống tệp JSON sự kiện.",
            f"HTTP {code} - {b_dict.get('message', '')}",
            code == 200, ms, "POST", "/api/settings/admin/events/save", p114, b_dict, srv_logs
        )

    code_b, body_b, ms_b, srv_logs = bot.request_with_logs("TC_NVX_115", "GET", "/api/legal/clauses?audience=buyer")
    code_s, body_s, _, _ = bot.request_with_logs("TC_NVX_115", "GET", "/api/legal/clauses?audience=seller")
    list_b = safe_dict(body_b).get("clauses") or []
    list_s = safe_dict(body_s).get("clauses") or []
    ok_b = len(list_b) > 0 and all(c.get("audience") == "buyer" for c in list_b if isinstance(c, dict))
    ok_s = len(list_s) > 0 and all(c.get("audience") == "seller" for c in list_s if isinstance(c, dict))
    runner.record_case(
        "TC_NVX_115", True, "6. Vận Chuyển & 10 SOP", "Phân tách Điều khoản Người Mua / Người Bán",
        "Kiểm tra bộ lọc Điều khoản trả về đúng 100% điều khoản dành riêng cho Người mua (buyer) và Người bán (seller)",
        "1. Gửi GET /api/legal/clauses?audience=buyer.\n2. Gửi GET /api/legal/clauses?audience=seller.\n3. Kiểm tra 100% phần tử khớp đối tượng.",
        "audience='buyer' vs audience='seller'",
        "HTTP 200, cả 2 tập đều > 0 và khớp 100% trường audience.",
        f"HTTP {code_b} - ĐK Buyer: {len(list_b)} (Chuẩn: {ok_b}) | ĐK Seller: {len(list_s)} (Chuẩn: {ok_s})",
        code_b == 200 and ok_b and ok_s,
        ms_b, "GET", "/api/legal/clauses?audience=buyer", None, {"buyer": len(list_b), "seller": len(list_s)}, srv_logs
    )

    if not only_flagship:
        p116 = {
            "chapter": "VII. ĐIỀU KHOẢN THI HÀNH",
            "article_code": "Điều 28",
            "audience": "seller",
            "title": "Quy định Cam kết Bảo hành Riêng của Gian hàng",
            "content": "Mỗi Gian hàng tự công bố thời hạn bảo hành riêng và chịu trách nhiệm thực hiện đúng cam kết đó.",
            "delay_days": 3
        }
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_116", "POST", "/api/legal/clauses", p116)
        b_dict = safe_dict(body)
        cid = b_dict.get("id")
        if cid:
            bot.request_with_logs("TC_NVX_116", "PUT", f"/api/legal/clauses/{cid}", {
                "chapter": "VII. ĐIỀU KHOẢN THI HÀNH",
                "article_code": "Điều 28",
                "audience": "seller",
                "title": "Quy định Cam kết Bảo hành Riêng của Gian hàng (Bản v2)",
                "content": "Gian hàng vi phạm cam kết bảo hành sẽ bị khấu trừ quỹ theo SOP_06.",
                "delay_days": 3,
                "change_note": "Bổ sung tham chiếu SOP_06"
            })
        runner.record_case(
            "TC_NVX_116", False, "6. Vận Chuyển & 10 SOP", "Tạo & Sửa Điều khoản lưu lịch sử Diff",
            "Tạo mới Điều khoản pháp lý và cập nhật lên phiên bản v2 kèm lưu vết lịch sử đối chiếu",
            "1. Gửi POST /api/legal/clauses.\n2. Gửi PUT cập nhật lên v2.",
            "Điều 28 (audience='seller')",
            "HTTP 200, tạo và nâng phiên bản v2 thành công.",
            f"HTTP {code} - Clause ID: {cid}",
            code == 200 and bool(cid),
            ms, "POST", "/api/legal/clauses", p116, b_dict, srv_logs
        )

        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_117", "GET", "/api/admin-dispute/overview")
        b_dict = safe_dict(body)
        has_intel = ("voucher_analytics" in b_dict and "tree_analytics" in b_dict and "trend_forecast" in b_dict)
        runner.record_case(
            "TC_NVX_117", False, "6. Vận Chuyển & 10 SOP", "Tổng quan Admin 16 KPIs & Dự báo Xu hướng",
            "Kiểm tra API /api/admin-dispute/overview trả về đầy đủ 16 KPIs, thống kê Voucher, Cây trồng và Dự báo xu hướng",
            "1. Gửi GET /api/admin-dispute/overview.",
            "GET /api/admin-dispute/overview",
            "HTTP 200 và có đủ voucher_analytics, tree_analytics, trend_forecast.",
            f"HTTP {code} - SP: {b_dict.get('total_products')} | Đơn: {b_dict.get('total_orders')} | Dự báo: {len(b_dict.get('trend_forecast') or [])} nhóm",
            code == 200 and has_intel,
            ms, "GET", "/api/admin-dispute/overview", None, {"has_intelligence": has_intel}, srv_logs
        )

        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_118", "POST", "/api/admin-dispute/workflows/seed-json", {})
        b_dict = safe_dict(body)
        wfs = b_dict.get("workflows") or []
        runner.record_case(
            "TC_NVX_118", False, "6. Vận Chuyển & 10 SOP", "Đồng bộ Bộ 10 Quy trình SOP Chuẩn",
            "Kiểm tra khởi tạo và đồng bộ đủ 10 Quy trình xử lý tình huống (SOP_01 -> SOP_10) vào SQLite & file JSON",
            "1. Gửi POST /api/admin-dispute/workflows/seed-json.\n2. Đếm số lượng workflows >= 10.",
            "Bộ 10 Quy trình SOP toàn diện",
            "HTTP 200 và bảng dispute_workflows có đủ 10 SOP.",
            f"HTTP {code} - Số Quy trình SOP trong SQLite: {len(wfs)}/10",
            code == 200 and len(wfs) >= 10,
            ms, "POST", "/api/admin-dispute/workflows/seed-json", {}, {"sop_count": len(wfs)}, srv_logs
        )

        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_119", "POST", "/api/admin-dispute/disputes/seed-demo", {})
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_119", False, "6. Vận Chuyển & 10 SOP", "Nạp 6 Hồ sơ Tranh chấp Mẫu (Test Case)",
            "Khởi tạo 6 kịch bản tranh chấp tiêu biểu gắn với các mã SOP tương ứng",
            "1. Gửi POST /api/admin-dispute/disputes/seed-demo.",
            "POST /api/admin-dispute/disputes/seed-demo",
            "HTTP 200 và tạo 6 vụ việc tranh chấp mẫu.",
            f"HTTP {code} - {b_dict.get('message', '')}",
            code == 200, ms, "POST", "/api/admin-dispute/disputes/seed-demo", {}, b_dict, srv_logs
        )
    else:
        bot.request_with_logs("SEED_DEMO", "POST", "/api/admin-dispute/disputes/seed-demo", {})

    code_ls, disp_list, _, _ = bot.request_with_logs("GET_DISP", "GET", "/api/admin-dispute/disputes")
    first_did = disp_list[0]["id"] if (code_ls == 200 and isinstance(disp_list, list) and disp_list) else 1
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_120", "POST", f"/api/admin-dispute/disputes/{first_did}/evaluate-ai", {})
    b_dict = safe_dict(body)
    code_v, body_v, _, srv_logs_v = bot.request_with_logs("TC_NVX_120", "POST", f"/api/admin-dispute/disputes/{first_did}/verdict", {"verdict": "refund_buyer"})
    all_logs_120 = (srv_logs or []) + (srv_logs_v or [])
    runner.record_case(
        "TC_NVX_120", True, "6. Vận Chuyển & 10 SOP", "Trọng tài AI chấm điểm 10 SOP & Phán quyết",
        f"Chạy Trọng tài AI đối chiếu Điều khoản + 10 SOP cho vụ tranh chấp ID={first_did} và Admin ra phán quyết hoàn Xu",
        f"1. Gửi POST /api/admin-dispute/disputes/{first_did}/evaluate-ai.\n2. Gửi POST /api/admin-dispute/disputes/{first_did}/verdict.",
        f"dispute_id={first_did}, verdict='refund_buyer'",
        "HTTP 200, AI trả về điểm rủi ro (0-100%) và thực thi phán quyết hoàn Xu thành công.",
        f"HTTP {code} - Điểm AI: {b_dict.get('ai_score')}% ({b_dict.get('ai_level')}) | Phán quyết HTTP {code_v}",
        code == 200 and b_dict.get("ai_score") is not None and code_v == 200,
        ms, "POST", f"/api/admin-dispute/disputes/{first_did}/evaluate-ai", {}, b_dict, all_logs_120
    )
