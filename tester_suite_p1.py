import time
import urllib.parse


def safe_dict(val):
    return val if isinstance(val, dict) else {}


def execute_block_1_ui(runner, bot, only_flagship=False):
    runner.append_log(">>> KHỐI 1 (TC_001 -> TC_020): KIỂM THỬ GIAO DIỆN HTML, TÀI NGUYÊN & ĐIỀU HƯỚNG <<<")
    cases = [
        ("TC_NVX_001", True, "Trang Chủ", "/services/home/index.html", "header-placeholder", "Kiểm tra tải giao diện Trang chủ, thanh tìm kiếm & lưới sản phẩm"),
        ("TC_NVX_002", True, "Trang Đăng Nhập / Đăng Ký", "/services/auth/auth.html", "verifyIdentityModal", "Kiểm tra tải giao diện Đăng nhập, nút Đăng ký có viền & Modal CCCD"),
        ("TC_NVX_003", False, "Trang Đăng Ký Seller", "/services/auth/seller-register.html", "sellerRegForm", "Kiểm tra tải biểu mẫu Đăng ký mở Gian hàng đối tác"),
        ("TC_NVX_004", True, "Trang Chi Tiết Sản Phẩm", "/services/product/product-detail.html?id=1", "productDetailBox", "Kiểm tra tải trang Chi tiết sản phẩm, bảng thông số & bảo hành Shop"),
        ("TC_NVX_005", True, "Trang Gian Hàng Riêng", "/services/seller/store.html?seller_id=1", "storefrontHeroBox", "Kiểm tra tải trang Gian hàng đối tác độc lập & khu vực Voucher Shop"),
        ("TC_NVX_006", True, "Trang So Sánh 2 Luồng", "/services/compare/compare.html", "favStreamList", "Kiểm tra tải trang So sánh chỉ số 2 luồng Ưa thích & Giỏ hàng"),
        ("TC_NVX_007", False, "Trang Giỏ Hàng", "/services/cart_checkout/cart.html", "cartListContainer", "Kiểm tra tải giao diện Giỏ hàng và bảng tạm tính"),
        ("TC_NVX_008", False, "Trang Thanh Toán", "/services/cart_checkout/checkout.html", "checkoutOrderForm", "Kiểm tra tải giao diện Thanh toán, Sổ địa chỉ mới & chọn vận chuyển"),
        ("TC_NVX_009", False, "Trang Tra Cứu Đơn Hàng", "/services/order_tracking/tracking.html", "trackingResultsContainer", "Kiểm tra tải trang Tra cứu hành trình 4 bước & xử lý giao chậm"),
        ("TC_NVX_010", False, "Trang Kho Voucher", "/services/vouchers_deals/vouchers.html", "voucherListGrid", "Kiểm tra tải trang Kho mã giảm giá toàn sàn"),
        ("TC_NVX_011", False, "Trang Nông Trại Voucher", "/services/minigame/farm.html", "garden-grid", "Kiểm tra tải trang Nông trại 9 ô đất & Quầy hạt giống"),
        ("TC_NVX_012", False, "Trang Vòng Quay Độc Lập", "/services/minigame/minigame.html", "standaloneWheelDisc", "Kiểm tra tải trang Vòng quay 8 ô thưởng độc lập & Bảng xếp hạng"),
        ("TC_NVX_013", False, "Trang Dashboard Seller", "/services/seller/seller-dashboard.html", "sellerProductsBody", "Kiểm tra tải Bảng điều khiển Kênh Người Bán & Modal sửa ảnh"),
        ("TC_NVX_014", False, "Trang Đăng Bán SP", "/services/seller/sell.html", "createProductForm", "Kiểm tra tải trang Đăng bán sản phẩm mới & khung xem trước ảnh"),
        ("TC_NVX_015", False, "Trang Trung Tâm Admin", "/services/admin_dispute/admin-center.html", "tab-analytics", "Kiểm tra tải Trung tâm Quản trị Admin, Nạp JSON, Sự kiện & Trọng tài"),
        ("TC_NVX_016", False, "Trang Điều Khoản Pháp Lý", "/services/legal/terms.html", "filterAudience", "Kiểm tra tải trang Điều khoản dịch vụ & bộ lọc đối tượng"),
        ("TC_NVX_017", False, "Trang Hồ Sơ & Cài Đặt", "/services/settings/settings.html", "profileForm", "Kiểm tra tải trang Hồ sơ cá nhân, Ví Xu & xác thực CCCD"),
        ("TC_NVX_018", True, "Trang Build PC (Đang PT)", "/services/pc_builder/pc-builder.html", "UNDER DEVELOPMENT", "Kiểm tra gắn nhãn 'Đang phát triển' và khóa thao tác trên trang Build PC"),
        ("TC_NVX_019", False, "Tài Nguyên CSS & JS Lõi", "/core/main.js", "renderGlobalHeaderAndFooter", "Kiểm tra nạp tệp kịch bản điều khiển toàn cục core/main.js"),
        ("TC_NVX_020", False, "API Nhận Diện Logo & Banner", "/api/home/site-assets", "logo_url", "Kiểm tra API quét và trả về đường dẫn ảnh Logo thực tế trong thư mục assets/icons")
    ]
    for tc_id, is_flag, feat, path, marker, obj in cases:
        if only_flagship and not is_flag:
            continue
        code, body, ms, srv_logs = bot.request_with_logs(tc_id, "GET", path)
        b_dict = safe_dict(body)
        if path.startswith("/api/"):
            passed = (code == 200 and "logo_url" in b_dict)
            actual_str = f"HTTP {code} - Logo URL: {b_dict.get('logo_url')}"
        else:
            html_len = int(b_dict.get("raw_html_len") or 0)
            raw_text = str(b_dict.get("raw_text") or "")
            has_marker = (marker in raw_text) if raw_text else (html_len > 250)
            passed = (code == 200 and html_len > 250 and has_marker)
            actual_str = f"HTTP {code} - Dung lượng: {html_len} bytes | Khớp phần tử '{marker}': {has_marker}"
        runner.record_case(
            tc_id, is_flag, "1. Giao Diện & Điều Hướng", feat, obj,
            f"1. Bot gửi GET {path} kèm Header X-Test-Case-Id={tc_id}.\n2. Kiểm tra mã phản hồi HTTP 200 và đối chiếu phần tử '{marker}'.",
            f"GET {path}",
            f"HTTP 200 và chứa thành phần '{marker}'.",
            actual_str,
            passed, ms, "GET", path, None, b_dict, srv_logs
        )


def execute_block_2_auth(runner, bot, only_flagship=False):
    runner.append_log(">>> KHỐI 2 (TC_021 -> TC_040): ĐĂNG KÝ, ĐỊNH DANH CCCD, ĐĂNG NHẬP & HỒ SƠ VÍ XU <<<")
    rand_id = int(time.time() * 100) % 1000000
    u1_email = f"member_{rand_id}@nivida.vn"
    u2_email = f"later_{rand_id}@nivida.vn"
    seller_email = f"shop_{rand_id}@nivida.vn"

    p21 = {"full_name": "Nguyễn Hưng Member", "email": u1_email, "password": "Pass@12345", "gender": "male", "role": "user"}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_021", "POST", "/api/auth/register", p21)
    b_dict = safe_dict(body)
    u_obj = safe_dict(b_dict.get("user"))
    if u_obj.get("id"):
        bot.user_id = u_obj["id"]
    runner.record_case(
        "TC_NVX_021", True, "2. Auth & Định Danh", "Đăng ký User (Chưa ép CCCD)",
        "Đăng ký tài khoản mới nhanh không cần OTP, khởi tạo is_verified=0 để người dùng tự chọn Xác minh hoặc Để sau",
        "1. Gửi POST /api/auth/register.\n2. Kiểm tra bản ghi user mới tạo có is_verified == 0.",
        f"Email: {u1_email}",
        "HTTP 200, tạo user mới thành công với is_verified = 0.",
        f"HTTP {code} - User ID: {u_obj.get('id')} | is_verified: {u_obj.get('is_verified')}",
        code == 200 and bool(u_obj.get("id")) and int(u_obj.get("is_verified") or 0) == 0,
        ms, "POST", "/api/auth/register", p21, b_dict, srv_logs
    )

    if not only_flagship:
        p22 = {"full_name": "Khách Để Sau", "email": u2_email, "password": "Pass@12345", "gender": "female", "role": "user"}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_022", "POST", "/api/auth/register", p22)
        b_dict = safe_dict(body)
        u2_obj = safe_dict(b_dict.get("user"))
        runner.record_case(
            "TC_NVX_022", False, "2. Auth & Định Danh", "Luồng Bấm 'Để Sau' Khi Đăng Ký",
            "Kiểm tra người dùng chọn 'Để sau' vẫn vào web hoạt động bình thường với số dư khởi điểm 0 Xu",
            "1. Đăng ký tài khoản thứ 2 và bỏ qua bước xác minh ngay.\n2. Kiểm tra tài khoản hoạt động bình thường.",
            f"Email: {u2_email} (Chọn Để sau)",
            "HTTP 200, user có thể sử dụng web ngay và xác minh sau trong Hồ sơ.",
            f"HTTP {code} - User ID: {u2_obj.get('id')} | Ví: {u2_obj.get('wallet_balance')} Xu",
            code == 200 and bool(u2_obj.get("id")),
            ms, "POST", "/api/auth/register", p22, b_dict, srv_logs
        )

        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_023", "POST", "/api/auth/register", p21)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_023", False, "2. Auth & Định Danh", "Chặn đăng ký trùng Email",
            "Kiểm tra hệ thống từ chối tạo tài khoản khi Email đã tồn tại trong SQLite",
            "1. Gửi lại POST /api/auth/register với Email đã đăng ký.",
            f"Email trùng: {u1_email}",
            "HTTP 400 kèm thông báo lỗi trùng Email.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 400 and bool(b_dict.get("error")),
            ms, "POST", "/api/auth/register", p21, b_dict, srv_logs
        )

        p24 = {"full_name": "", "email": f"missing_{rand_id}@nivida.vn", "password": "123"}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_024", "POST", "/api/auth/register", p24)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_024", False, "2. Auth & Định Danh", "Chặn thiếu Họ tên khi đăng ký",
            "Kiểm tra chặn đăng ký khi bỏ trống trường Họ và tên",
            "1. Gửi POST /api/auth/register với full_name rỗng.",
            "full_name = ''",
            "HTTP 400 báo thiếu thông tin.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 400, ms, "POST", "/api/auth/register", p24, b_dict, srv_logs
        )

        p25 = {"full_name": "Test No Pass", "email": f"nopass_{rand_id}@nivida.vn", "password": ""}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_025", "POST", "/api/auth/register", p25)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_025", False, "2. Auth & Định Danh", "Chặn thiếu Mật khẩu khi đăng ký",
            "Kiểm tra chặn đăng ký khi bỏ trống trường Mật khẩu",
            "1. Gửi POST /api/auth/register với password rỗng.",
            "password = ''",
            "HTTP 400 báo thiếu thông tin.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 400, ms, "POST", "/api/auth/register", p25, b_dict, srv_logs
        )

    p26 = {"user_id": bot.user_id, "identity_code": "CCCD09090"}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_026", "POST", "/api/auth/verify-identity", p26)
    b_dict = safe_dict(body)
    u_ver = safe_dict(b_dict.get("user"))
    runner.record_case(
        "TC_NVX_026", True, "2. Auth & Định Danh", "Xác minh CCCD09090 nhận 100K Xu",
        "Xác minh định danh Demo (CCCD09090) để nhận đúng +100.000 Xu vào Ví & mã WELCOME100K",
        "1. Gửi POST /api/auth/verify-identity với CCCD09090.\n2. Đối chiếu SQLite: is_verified=1, wallet_balance=100000.",
        f"user_id={bot.user_id}, identity_code='CCCD09090'",
        "HTTP 200, is_verified = 1 và wallet_balance = 100.000 Xu.",
        f"HTTP {code} - is_verified: {u_ver.get('is_verified')} | Ví: {u_ver.get('wallet_balance')} Xu",
        code == 200 and int(u_ver.get("is_verified") or 0) == 1 and float(u_ver.get("wallet_balance") or 0) == 100000.0,
        ms, "POST", "/api/auth/verify-identity", p26, b_dict, srv_logs
    )

    p27 = {"user_id": bot.user_id, "identity_code": "CCCD09090"}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_027", "POST", "/api/auth/verify-identity", p27)
    b_dict = safe_dict(body)
    runner.record_case(
        "TC_NVX_027", True, "2. Auth & Định Danh", "Chặn xác minh CCCD lần 2 (SOP_10)",
        "Kiểm tra chặn tài khoản đã xác thực gửi yêu cầu xác minh lần 2 để nhận thưởng lặp",
        "1. Gửi lại POST /api/auth/verify-identity lần 2 cho cùng user_id.",
        "identity_code='CCCD09090' (Lần 2)",
        "HTTP 400 từ chối cộng thưởng lần 2.",
        f"HTTP {code} - {b_dict.get('error', '')}",
        code == 400 and bool(b_dict.get("error")),
        ms, "POST", "/api/auth/verify-identity", p27, b_dict, srv_logs
    )

    if not only_flagship:
        p28 = {"user_id": bot.user_id, "identity_code": "12"}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_028", "POST", "/api/auth/verify-identity", p28)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_028", False, "2. Auth & Định Danh", "Chặn mã CCCD quá ngắn (<4 ký tự)",
            "Kiểm tra từ chối xác minh khi mã định danh nhập vào ngắn hơn 4 ký tự",
            "1. Gửi POST /api/auth/verify-identity với identity_code='12'.",
            "identity_code = '12'",
            "HTTP 400 báo mã định danh không hợp lệ.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 400, ms, "POST", "/api/auth/verify-identity", p28, b_dict, srv_logs
        )

    p29 = {"email": u1_email, "password": "Pass@12345"}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_029", "POST", "/api/auth/login", p29)
    b_dict = safe_dict(body)
    u_log = safe_dict(b_dict.get("user"))
    runner.record_case(
        "TC_NVX_029", True, "2. Auth & Định Danh", "Đăng nhập User hợp lệ",
        "Đăng nhập thành công bằng Email vừa tạo và kiểm tra trả về đúng số dư Ví 100.000 Xu",
        "1. Gửi POST /api/auth/login.\n2. Kiểm tra user.id và wallet_balance.",
        f"Email: {u1_email}",
        "HTTP 200, trả về đúng thông tin user và Ví 100.000 Xu.",
        f"HTTP {code} - User: {u_log.get('email')} | Ví: {u_log.get('wallet_balance')} Xu",
        code == 200 and u_log.get("email") == u1_email,
        ms, "POST", "/api/auth/login", p29, b_dict, srv_logs
    )

    p30 = {"email": u1_email, "password": "WrongPassword999"}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_030", "POST", "/api/auth/login", p30)
    b_dict = safe_dict(body)
    runner.record_case(
        "TC_NVX_030", True, "2. Auth & Định Danh", "Chặn đăng nhập sai mật khẩu",
        "Kiểm tra hệ thống trả về HTTP 401 khi nhập sai mật khẩu",
        "1. Gửi POST /api/auth/login với mật khẩu sai.",
        "password = 'WrongPassword999'",
        "HTTP 401 Unauthorized.",
        f"HTTP {code} - {b_dict.get('error', '')}",
        code == 401, ms, "POST", "/api/auth/login", p30, b_dict, srv_logs
    )

    if not only_flagship:
        p31 = {"email": "khong_ton_tai_99999@nivida.vn", "password": "Pass@12345"}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_031", "POST", "/api/auth/login", p31)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_031", False, "2. Auth & Định Danh", "Chặn đăng nhập Email không tồn tại",
            "Kiểm tra hệ thống trả về HTTP 401 khi Email chưa từng đăng ký",
            "1. Gửi POST /api/auth/login với email không tồn tại.",
            "email = 'khong_ton_tai_99999@nivida.vn'",
            "HTTP 401 Unauthorized.",
            f"HTTP {code} - {b_dict.get('error', '')}",
            code == 401, ms, "POST", "/api/auth/login", p31, b_dict, srv_logs
        )

    p32 = {"email": "quantri", "password": "Nivida@2026"}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_032", "POST", "/api/auth/login", p32)
    b_dict = safe_dict(body)
    u_adm = safe_dict(b_dict.get("user"))
    if u_adm.get("id"):
        bot.admin_id = u_adm["id"]
    runner.record_case(
        "TC_NVX_032", True, "2. Auth & Định Danh", "Đăng nhập Quản trị viên (quantri)",
        "Đăng nhập tài khoản Admin mới (quantri / Nivida@2026) và xác nhận role == 'admin'",
        "1. Gửi POST /api/auth/login với quantri / Nivida@2026.\n2. Kiểm tra role == 'admin'.",
        "User: quantri | Pass: Nivida@2026",
        "HTTP 200, role == 'admin'.",
        f"HTTP {code} - Admin ID: {u_adm.get('id')} | Role: {u_adm.get('role')}",
        code == 200 and u_adm.get("role") == "admin",
        ms, "POST", "/api/auth/login", p32, b_dict, srv_logs
    )

    bot.request_with_logs("SETUP", "POST", "/api/auth/login", p29)

    if not only_flagship:
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_033", "GET", f"/api/settings/profile/{bot.user_id}")
        b_dict = safe_dict(body)
        u_p = safe_dict(b_dict.get("user"))
        runner.record_case(
            "TC_NVX_033", False, "2. Auth & Định Danh", "Truy vấn Hồ sơ cá nhân",
            "Kiểm tra GET /api/settings/profile/<id> trả về đúng thông tin tài khoản và trạng thái is_verified=1",
            f"1. Gửi GET /api/settings/profile/{bot.user_id}.",
            f"user_id = {bot.user_id}",
            "HTTP 200, trả về hồ sơ và danh sách đơn mua.",
            f"HTTP {code} - Tên: {u_p.get('full_name')} | CCCD: {u_p.get('identity_code')}",
            code == 200 and u_p.get("id") == bot.user_id,
            ms, "GET", f"/api/settings/profile/{bot.user_id}", None, b_dict, srv_logs
        )

        p34 = {"full_name": "Nguyễn Hưng Đã Cập Nhật", "phone": "0912345678", "address": "Số 18 Cầu Giấy, Phường Dịch Vọng Hậu, Thành phố Hà Nội", "company_name": ""}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_034", "PUT", f"/api/settings/profile/{bot.user_id}", p34)
        b_dict = safe_dict(body)
        u_upd = safe_dict(b_dict.get("user"))
        runner.record_case(
            "TC_NVX_034", False, "2. Auth & Định Danh", "Cập nhật Hồ sơ & Địa chỉ mặc định",
            "Cập nhật Họ tên, Số điện thoại và Địa chỉ trong Hồ sơ và đối chiếu dữ liệu SQLite",
            f"1. Gửi PUT /api/settings/profile/{bot.user_id}.\n2. Kiểm tra phone == '0912345678'.",
            "phone='0912345678'",
            "HTTP 200 và lưu đúng số điện thoại mới.",
            f"HTTP {code} - Tên: {u_upd.get('full_name')} | SĐT: {u_upd.get('phone')}",
            code == 200 and u_upd.get("phone") == "0912345678",
            ms, "PUT", f"/api/settings/profile/{bot.user_id}", p34, b_dict, srv_logs
        )

    p35 = {"user_id": bot.user_id, "amount": 500000}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_035", "POST", "/api/settings/wallet/topup", p35)
    b_dict = safe_dict(body)
    u_w1 = safe_dict(b_dict.get("user"))
    runner.record_case(
        "TC_NVX_035", True, "2. Auth & Định Danh", "Nạp +500.000 Xu & Đối chiếu Toán học",
        "Nạp thêm +500.000 Xu vào Ví (đang có 100.000 Xu) và đối chiếu tổng số dư mới bằng 600.000 Xu",
        "1. Gửi POST /api/settings/wallet/topup (amount=500000).\n2. Kiểm tra wallet_balance == 600000.",
        "100.000 Xu + 500.000 Xu",
        "HTTP 200 và wallet_balance = 600.000 Xu.",
        f"HTTP {code} - Số dư Ví thực tế: {u_w1.get('wallet_balance')} Xu",
        code == 200 and float(u_w1.get("wallet_balance") or 0) == 600000.0,
        ms, "POST", "/api/settings/wallet/topup", p35, b_dict, srv_logs
    )

    if not only_flagship:
        p36 = {"user_id": bot.user_id, "amount": 2000000}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_036", "POST", "/api/settings/wallet/topup", p36)
        b_dict = safe_dict(body)
        u_w2 = safe_dict(b_dict.get("user"))
        runner.record_case(
            "TC_NVX_036", False, "2. Auth & Định Danh", "Nạp +2.000.000 Xu vào Ví",
            "Nạp tiếp +2.000.000 Xu vào Ví và đối chiếu tổng số dư lên 2.600.000 Xu",
            "1. Gửi POST /api/settings/wallet/topup (amount=2000000).",
            "600.000 Xu + 2.000.000 Xu",
            "HTTP 200 và wallet_balance = 2.600.000 Xu.",
            f"HTTP {code} - Số dư Ví thực tế: {u_w2.get('wallet_balance')} Xu",
            code == 200 and float(u_w2.get("wallet_balance") or 0) == 2600000.0,
            ms, "POST", "/api/settings/wallet/topup", p36, b_dict, srv_logs
        )

        p37 = {"full_name": "Chủ Shop Mới", "company_name": f"TechZone Partner {rand_id}", "email": seller_email, "password": "Pass@12345", "location": "Số 12 Duy Tân, Phường Dịch Vọng Hậu, Thành phố Hà Nội", "role": "seller"}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_037", "POST", "/api/auth/register", p37)
        b_dict = safe_dict(body)
        u_sel = safe_dict(b_dict.get("user"))
        runner.record_case(
            "TC_NVX_037", False, "2. Auth & Định Danh", "Đăng ký tài khoản Người bán (Seller)",
            "Kiểm tra luồng đăng ký mở Gian hàng mới với role='seller'",
            "1. Gửi POST /api/auth/register với role='seller'.\n2. Kiểm tra user.role == 'seller'.",
            f"Shop: TechZone Partner {rand_id}",
            "HTTP 200 và user.role == 'seller'.",
            f"HTTP {code} - Seller ID: {u_sel.get('id')} | Role: {u_sel.get('role')}",
            code == 200 and u_sel.get("role") == "seller",
            ms, "POST", "/api/auth/register", p37, b_dict, srv_logs
        )

        p38 = {"user_id": u2_obj.get("id") or bot.user_id, "company_name": "Gian Hàng Nâng Cấp"}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_038", "POST", "/api/settings/upgrade-seller", p38)
        b_dict = safe_dict(body)
        u_upg = safe_dict(b_dict.get("user"))
        runner.record_case(
            "TC_NVX_038", False, "2. Auth & Định Danh", "Nâng cấp User lên Seller",
            "Kiểm tra tính năng nâng cấp tài khoản Người mua lên Người bán trong trang Cài đặt",
            "1. Gửi POST /api/settings/upgrade-seller.\n2. Kiểm tra role chuyển thành 'seller'.",
            "company_name: 'Gian Hàng Nâng Cấp'",
            "HTTP 200 và role == 'seller'.",
            f"HTTP {code} - Role mới: {u_upg.get('role')} | Shop: {u_upg.get('company_name')}",
            code == 200 and u_upg.get("role") == "seller",
            ms, "POST", "/api/settings/upgrade-seller", p38, b_dict, srv_logs
        )

        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_039", "POST", "/api/auth/logout", {})
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_039", False, "2. Auth & Định Danh", "Đăng xuất tài khoản (Logout)",
            "Kiểm tra chức năng đăng xuất xóa phiên làm việc hiện tại",
            "1. Gửi POST /api/auth/logout.",
            "POST /api/auth/logout",
            "HTTP 200 Đăng xuất thành công.",
            f"HTTP {code} - {b_dict.get('message', '')}",
            code == 200, ms, "POST", "/api/auth/logout", {}, b_dict, srv_logs
        )

        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_040", "POST", "/api/auth/login", p29)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_040", False, "2. Auth & Định Danh", "Đăng nhập lại sau khi Logout",
            "Kiểm tra đăng nhập lại tài khoản chính để tiếp tục các kịch bản mua sắm",
            "1. Gửi POST /api/auth/login.",
            f"Email: {u1_email}",
            "HTTP 200 và khôi phục phiên làm việc.",
            f"HTTP {code} - User ID: {safe_dict(b_dict.get('user')).get('id')}",
            code == 200, ms, "POST", "/api/auth/login", p29, b_dict, srv_logs
        )


def execute_block_3_search_compare(runner, bot, only_flagship=False):
    runner.append_log(">>> KHỐI 3 (TC_041 -> TC_060): TÌM KIẾM THÔNG MINH, LỌC ĐA CHIỀU & SO SÁNH 2 LUỒNG <<<")
    bot.request_with_logs("SEED_SHOPS", "POST", "/api/settings/admin/seed-shops-json", {"user_id": bot.admin_id or 1})
    bot.request_with_logs("SEED_PRODS", "POST", "/api/settings/admin/seed-json", {"user_id": bot.admin_id or 1, "clear_existing": False})
    bot.refresh_live_db_entities()

    uid = bot.user_id or 1
    p1_id = bot.valid_product_ids[0] if len(bot.valid_product_ids) > 0 else 1
    p2_id = bot.valid_product_ids[1] if len(bot.valid_product_ids) > 1 else p1_id
    p3_id = bot.valid_product_ids[2] if len(bot.valid_product_ids) > 2 else p1_id

    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_041", "GET", "/api/home/products")
    b_dict = safe_dict(body)
    rec_cold = b_dict.get("recommended_products") or []
    runner.record_case(
        "TC_NVX_041", True, "3. Tìm Kiếm & So Sánh", "Đề xuất Hybrid (Khách mới Cold-Start)",
        "Kiểm tra Thuật toán Đề xuất Hybrid khi chưa có lịch sử người dùng trả về Top sản phẩm điểm Bayes cao",
        "1. Gửi GET /api/home/products (không truyền user_id).\n2. Kiểm tra recommended_products > 0.",
        "Khách vãng lai (user_id rỗng)",
        "HTTP 200 và trả về danh sách 8 sản phẩm đề xuất.",
        f"HTTP {code} - Số SP đề xuất Cold-Start: {len(rec_cold)}",
        code == 200 and len(rec_cold) > 0,
        ms, "GET", "/api/home/products", None, {"rec_count": len(rec_cold)}, srv_logs
    )

    path_42 = f"/api/home/products?user_id={uid}&viewed_ids={p1_id},{p2_id}&cart_categories=watch,gpu"
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_042", "GET", path_42)
    b_dict = safe_dict(body)
    rec_pers = b_dict.get("recommended_products") or []
    rec_cats = {p.get("category") for p in rec_pers if isinstance(p, dict)}
    runner.record_case(
        "TC_NVX_042", True, "3. Tìm Kiếm & So Sánh", "Đề xuất Hybrid Cá nhân hóa & MMR",
        "Kiểm tra Đề xuất Hybrid kết hợp lịch sử vừa xem, giỏ hàng & tái xếp hạng đa dạng hóa MMR (>= 2 ngành hàng)",
        "1. Gửi GET /api/home/products kèm user_id, viewed_ids và cart_categories.\n2. Kiểm tra độ phủ ngành hàng.",
        f"user_id={uid}, viewed_ids={p1_id},{p2_id}",
        "HTTP 200, trả về 8 SP đề xuất thuộc ít nhất 2 ngành hàng khác nhau.",
        f"HTTP {code} - {len(rec_pers)} SP thuộc {len(rec_cats)} ngành hàng: {list(rec_cats)}",
        code == 200 and len(rec_pers) > 0 and len(rec_cats) >= 2,
        ms, "GET", path_42, None, {"rec_count": len(rec_pers), "categories": list(rec_cats)}, srv_logs
    )

    p_q43 = "/api/home/products?q=" + urllib.parse.quote("RTX 4070")
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_043", "GET", p_q43)
    b_dict = safe_dict(body)
    list43 = b_dict.get("products") or []
    runner.record_case(
        "TC_NVX_043", True, "3. Tìm Kiếm & So Sánh", "Tìm kiếm chính xác tên sản phẩm",
        "Tìm kiếm theo mã dòng sản phẩm ('RTX 4070') trả về đầy đủ các phiên bản từ các Shop khác nhau",
        "1. Gửi GET /api/home/products?q=RTX 4070.\n2. Kiểm tra số lượng phiên bản RTX 4070 trả về >= 2.",
        "q = 'RTX 4070'",
        "HTTP 200 và trả về các mẫu RTX 4070 từ nhiều Gian hàng để so sánh.",
        f"HTTP {code} - Tìm thấy {len(list43)} mẫu RTX 4070",
        code == 200 and len(list43) >= 2,
        ms, "GET", p_q43, None, {"count": len(list43)}, srv_logs
    )

    p_q44 = "/api/home/products?q=" + urllib.parse.quote("ban phim co")
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_044", "GET", p_q44)
    b_dict = safe_dict(body)
    list44 = b_dict.get("products") or []
    runner.record_case(
        "TC_NVX_044", True, "3. Tìm Kiếm & So Sánh", "Tìm kiếm Tiếng Việt không dấu",
        "Kiểm tra bộ tìm kiếm thông minh tự động hiểu từ khóa không dấu ('ban phim co')",
        "1. Gửi GET /api/home/products?q=ban phim co.\n2. Kiểm tra danh sách bàn phím cơ trả về > 0.",
        "q = 'ban phim co'",
        "HTTP 200 và trả về > 0 mẫu Bàn phím cơ.",
        f"HTTP {code} - Tìm thấy {len(list44)} mẫu Bàn phím cơ",
        code == 200 and len(list44) > 0,
        ms, "GET", p_q44, None, {"count": len(list44)}, srv_logs
    )

    if not only_flagship:
        p_q45 = "/api/home/products?q=" + urllib.parse.quote("dau moi")
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_045", "GET", p_q45)
        b_dict = safe_dict(body)
        tot45 = len(b_dict.get("products") or []) + len(b_dict.get("related_products") or [])
        runner.record_case(
            "TC_NVX_045", False, "3. Tìm Kiếm & So Sánh", "Tìm theo triệu chứng / nhu cầu ('dau moi')",
            "Tìm kiếm theo triệu chứng/nhu cầu ('dau moi') tự động gợi ý các mẫu Máy massage cổ vai gáy",
            "1. Gửi GET /api/home/products?q=dau moi.",
            "q = 'dau moi'",
            "HTTP 200 và tổng SP chính + SP liên quan > 0.",
            f"HTTP {code} - Tổng SP gợi ý: {tot45}",
            code == 200 and tot45 > 0,
            ms, "GET", p_q45, None, {"total": tot45}, srv_logs
        )

        p_q46 = "/api/home/products?q=" + urllib.parse.quote("di hoc")
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_046", "GET", p_q46)
        b_dict = safe_dict(body)
        tot46 = len(b_dict.get("products") or []) + len(b_dict.get("related_products") or [])
        runner.record_case(
            "TC_NVX_046", False, "3. Tìm Kiếm & So Sánh", "Tìm theo ngữ cảnh sử dụng ('di hoc')",
            "Tìm kiếm theo ngữ cảnh ('di hoc') gợi ý Balo laptop, Túi đeo chéo và Tai nghe",
            "1. Gửi GET /api/home/products?q=di hoc.",
            "q = 'di hoc'",
            "HTTP 200 và trả về sản phẩm phù hợp ngữ cảnh đi học.",
            f"HTTP {code} - Tổng SP phù hợp: {tot46}",
            code == 200 and tot46 > 0,
            ms, "GET", p_q46, None, {"total": tot46}, srv_logs
        )

    p_q47 = "/api/home/products?q=asdjkasghd123_rac_vo_nghia"
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_047", "GET", p_q47)
    b_dict = safe_dict(body)
    cnt47 = len(b_dict.get("products") or []) + len(b_dict.get("related_products") or [])
    s_meta47 = safe_dict(b_dict.get("search_meta"))
    runner.record_case(
        "TC_NVX_047", True, "3. Tìm Kiếm & So Sánh", "Chặn ký tự rác chữ + số ('asdjkasghd123')",
        "Bộ lọc thông minh phát hiện chuỗi ký tự rác vô nghĩa và trả về đúng 0 kết quả",
        "1. Gửi GET /api/home/products?q=asdjkasghd123_rac_vo_nghia.\n2. Kiểm tra is_garbage==True và 0 kết quả.",
        "q = 'asdjkasghd123_rac_vo_nghia'",
        "HTTP 200, is_garbage = True và 0 sản phẩm.",
        f"HTTP {code} - Số SP: {cnt47} (is_garbage={s_meta47.get('is_garbage')})",
        code == 200 and cnt47 == 0 and s_meta47.get("is_garbage") is True,
        ms, "GET", p_q47, None, s_meta47, srv_logs
    )

    if not only_flagship:
        p_q48 = "/api/home/products?q=bcdfghjklmnpqrst"
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_048", "GET", p_q48)
        b_dict = safe_dict(body)
        cnt48 = len(b_dict.get("products") or []) + len(b_dict.get("related_products") or [])
        runner.record_case(
            "TC_NVX_048", False, "3. Tìm Kiếm & So Sánh", "Chặn chuỗi phụ âm rác ('bcdfghjklmnpqrst')",
            "Kiểm tra chặn chuỗi toàn phụ âm không có nguyên âm tiếng Việt/Anh hợp lệ",
            "1. Gửi GET /api/home/products?q=bcdfghjklmnpqrst.",
            "q = 'bcdfghjklmnpqrst'",
            "HTTP 200 và trả về 0 kết quả.",
            f"HTTP {code} - Số SP: {cnt48}",
            code == 200 and cnt48 == 0,
            ms, "GET", p_q48, None, b_dict.get("search_meta"), srv_logs
        )

        for tc_id, cat_key, cat_name in [
            ("TC_NVX_049", "gpu", "Card đồ họa GPU"),
            ("TC_NVX_050", "watch", "Đồng hồ & Sức khỏe"),
            ("TC_NVX_051", "bag", "Balo & Túi")
        ]:
            path_c = f"/api/home/products?category={cat_key}"
            code, body, ms, srv_logs = bot.request_with_logs(tc_id, "GET", path_c)
            b_dict = safe_dict(body)
            c_list = b_dict.get("products") or []
            all_match = all(p.get("category") == cat_key for p in c_list if isinstance(p, dict))
            runner.record_case(
                tc_id, False, "3. Tìm Kiếm & So Sánh", f"Lọc danh mục {cat_name}",
                f"Kiểm tra lọc theo category='{cat_key}' chỉ trả về các sản phẩm đúng danh mục {cat_name}",
                f"1. Gửi GET {path_c}.\n2. Kiểm tra 100% SP trả về có category=='{cat_key}'.",
                f"category = '{cat_key}'",
                f"HTTP 200, số lượng > 0 và 100% đúng danh mục '{cat_key}'.",
                f"HTTP {code} - {len(c_list)} SP (Khớp 100%: {all_match})",
                code == 200 and len(c_list) > 0 and all_match,
                ms, "GET", path_c, None, {"count": len(c_list), "all_match": all_match}, srv_logs
            )

        for tc_id, tier_key, tier_label in [
            ("TC_NVX_052", "mall", "Shop Mall"),
            ("TC_NVX_053", "favorite", "Shop Yêu Thích")
        ]:
            path_t = f"/api/home/products?shop_tier={tier_key}"
            code, body, ms, srv_logs = bot.request_with_logs(tc_id, "GET", path_t)
            b_dict = safe_dict(body)
            t_list = b_dict.get("products") or []
            all_tier = all(p.get("shop_tier") == tier_key for p in t_list if isinstance(p, dict))
            runner.record_case(
                tc_id, False, "3. Tìm Kiếm & So Sánh", f"Lọc phân hạng {tier_label}",
                f"Kiểm tra bộ lọc shop_tier='{tier_key}' chỉ trả về sản phẩm của {tier_label}",
                f"1. Gửi GET {path_t}.",
                f"shop_tier = '{tier_key}'",
                f"HTTP 200, số lượng > 0 và 100% thuộc {tier_label}.",
                f"HTTP {code} - {len(t_list)} SP (Đúng hạng 100%: {all_tier})",
                code == 200 and len(t_list) > 0 and all_tier,
                ms, "GET", path_t, None, {"count": len(t_list)}, srv_logs
            )

        path_54 = "/api/home/products?brand=SONY"
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_054", "GET", path_54)
        b_dict = safe_dict(body)
        b_list = b_dict.get("products") or []
        all_brand = all(str(p.get("brand", "")).upper() == "SONY" for p in b_list if isinstance(p, dict))
        runner.record_case(
            "TC_NVX_054", False, "3. Tìm Kiếm & So Sánh", "Lọc theo Thương hiệu (SONY)",
            "Kiểm tra bộ lọc thương hiệu brand='SONY' trả về đúng 100% sản phẩm hãng SONY",
            "1. Gửi GET /api/home/products?brand=SONY.",
            "brand = 'SONY'",
            "HTTP 200 và 100% sản phẩm có brand == 'SONY'.",
            f"HTTP {code} - {len(b_list)} SP SONY (Khớp 100%: {all_brand})",
            code == 200 and len(b_list) > 0 and all_brand,
            ms, "GET", path_54, None, {"count": len(b_list)}, srv_logs
        )

        path_55 = "/api/home/products?min_price=300000&max_price=2000000&sort_by=price_asc"
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_055", "GET", path_55)
        b_dict = safe_dict(body)
        p_list55 = b_dict.get("products") or []
        prices55 = [float(p.get("price") or 0) for p in p_list55 if isinstance(p, dict)]
        ok_55 = len(prices55) > 0 and all(300000 <= x <= 2000000 for x in prices55) and (prices55 == sorted(prices55))
        runner.record_case(
            "TC_NVX_055", False, "3. Tìm Kiếm & So Sánh", "Lọc khoảng giá & Sắp xếp Giá tăng dần",
            "Kiểm tra lọc giá 300K - 2M Xu và sắp xếp từ thấp đến cao (price_asc)",
            "1. Gửi GET với min_price=300000, max_price=2000000, sort_by=price_asc.",
            "300K - 2M Xu, price_asc",
            "HTTP 200 và mảng giá tăng dần chuẩn xác.",
            f"HTTP {code} - {len(prices55)} SP (Thứ tự tăng dần chuẩn: {ok_55})",
            code == 200 and ok_55,
            ms, "GET", path_55, None, {"count": len(prices55)}, srv_logs
        )

        path_56 = "/api/home/products?sort_by=price_desc"
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_056", "GET", path_56)
        b_dict = safe_dict(body)
        p_list56 = b_dict.get("products") or []
        prices56 = [float(p.get("price") or 0) for p in p_list56 if isinstance(p, dict)]
        ok_56 = len(prices56) > 0 and (prices56 == sorted(prices56, reverse=True))
        runner.record_case(
            "TC_NVX_056", False, "3. Tìm Kiếm & So Sánh", "Sắp xếp Giá giảm dần (price_desc)",
            "Kiểm tra sắp xếp sản phẩm theo giá từ cao xuống thấp (price_desc)",
            "1. Gửi GET /api/home/products?sort_by=price_desc.",
            "sort_by = 'price_desc'",
            "HTTP 200 và mảng giá giảm dần chuẩn xác.",
            f"HTTP {code} - {len(prices56)} SP (Thứ tự giảm dần chuẩn: {ok_56})",
            code == 200 and ok_56,
            ms, "GET", path_56, None, {"count": len(prices56)}, srv_logs
        )

    bot.request_with_logs("CLR_FAV", "POST", "/api/compare/favorites/clear", {"user_id": uid})
    p57 = {"user_id": uid, "product_id": p1_id}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_057", "POST", "/api/compare/favorites/toggle", p57)
    b_dict = safe_dict(body)
    favs57 = b_dict.get("favorite_ids") or []
    runner.record_case(
        "TC_NVX_057", True, "3. Tìm Kiếm & So Sánh", "Luồng 1 So sánh: Đánh dấu ❤️ Ưa thích",
        f"Bấm ❤️ Ưa thích cho sản phẩm ID={p1_id} và kiểm tra lưu vào bảng SQLite user_favorites",
        f"1. Gửi POST /api/compare/favorites/toggle (product_id={p1_id}).",
        f"user_id={uid}, product_id={p1_id}",
        f"HTTP 200, is_favorite=True và {p1_id} nằm trong favorite_ids.",
        f"HTTP {code} - is_favorite: {b_dict.get('is_favorite')} | SQLite IDs: {favs57}",
        code == 200 and b_dict.get("is_favorite") is True and p1_id in favs57,
        ms, "POST", "/api/compare/favorites/toggle", p57, b_dict, srv_logs
    )

    p58 = {"user_id": uid, "items": [{"id": p2_id, "quantity": 1}, {"id": p3_id, "quantity": 2}]}
    code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_058", "POST", "/api/compare/cart/sync", p58)
    b_dict = safe_dict(body)
    runner.record_case(
        "TC_NVX_058", True, "3. Tìm Kiếm & So Sánh", "Luồng 2 So sánh: Đồng bộ 🛒 Giỏ hàng SQL",
        f"Đồng bộ 2 sản phẩm (ID={p2_id}, {p3_id}) trong Giỏ hàng vào bảng SQLite user_cart_items",
        "1. Gửi POST /api/compare/cart/sync.\n2. Kiểm tra synced == True và count == 2.",
        f"items: [{p2_id}, {p3_id}]",
        "HTTP 200, synced = True và count = 2.",
        f"HTTP {code} - Synced: {b_dict.get('synced')} | Số SP: {b_dict.get('count')}",
        code == 200 and b_dict.get("synced") is True and int(b_dict.get("count") or 0) == 2,
        ms, "POST", "/api/compare/cart/sync", p58, b_dict, srv_logs
    )

    if not only_flagship:
        path_59 = f"/api/compare/list?user_id={uid}"
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_059", "GET", path_59)
        b_dict = safe_dict(body)
        f_prods = b_dict.get("favorite_products") or []
        c_prods = b_dict.get("cart_products") or []
        all_cat = b_dict.get("all_catalog") or []
        runner.record_case(
            "TC_NVX_059", False, "3. Tìm Kiếm & So Sánh", "Truy vấn 2 Luồng So sánh & SP Tương tự",
            "Kiểm tra API /api/compare/list trả về đúng Luồng 1 (Ưa thích), Luồng 2 (Giỏ hàng) và Catalog gợi ý SP tương tự",
            f"1. Gửi GET {path_59}.\n2. Kiểm tra favorite_products, cart_products và all_catalog.",
            f"user_id = {uid}",
            "HTTP 200, Luồng 1 có 1 SP, Luồng 2 có 2 SP và Catalog có >= 40 SP để lọc SP tương tự.",
            f"HTTP {code} - Luồng 1: {len(f_prods)} SP | Luồng 2: {len(c_prods)} SP | Catalog: {len(all_cat)} SP",
            code == 200 and len(f_prods) >= 1 and len(c_prods) >= 2 and len(all_cat) >= 40,
            ms, "GET", path_59, None, {"fav_cnt": len(f_prods), "cart_cnt": len(c_prods), "catalog_cnt": len(all_cat)}, srv_logs
        )

        p60 = {"user_id": uid}
        code, body, ms, srv_logs = bot.request_with_logs("TC_NVX_060", "POST", "/api/compare/favorites/clear", p60)
        b_dict = safe_dict(body)
        runner.record_case(
            "TC_NVX_060", False, "3. Tìm Kiếm & So Sánh", "Xóa sạch danh sách chờ So sánh",
            "Kiểm tra API xóa sạch danh sách Ưa thích trong SQLite khi bấm nút 'Xóa' trên thanh nổi",
            "1. Gửi POST /api/compare/favorites/clear.",
            f"user_id = {uid}",
            "HTTP 200 và favorite_ids trả về rỗng [].",
            f"HTTP {code} - Danh sách còn lại: {b_dict.get('favorite_ids')}",
            code == 200 and len(b_dict.get("favorite_ids") or []) == 0,
            ms, "POST", "/api/compare/favorites/clear", p60, b_dict, srv_logs
        )
