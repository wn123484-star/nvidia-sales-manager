# Kiến Trúc Phase 2 (V19.5 Finnal): Phân Quyền RBAC, Quên Mật Khẩu OTP Nghiêm Ngặt, Shipper Kép 4 Cấp Theo Loại Hàng & Hệ Sinh Thái Bot Tự Vận Hành

> Tài liệu thiết kế kỹ thuật & kết quả kiểm toán hệ thống cho bản nâng cấp **Nexora Mall V19.5 (`finnal`)**.

---

## 1. Kết Quả Rà Soát Lỗ Hổng Phân Quyền, Logic Cô Lập & Tính Năng AI (Audit Report)

| # | Hạng Mục Kiểm Toán | Lỗi Thực Tế Phát Hiện Trong Codebase | Giải Pháp Khắc Phục Đã Áp Dụng |
|---|---|---|---|
| 1 | **Quên Mật Khẩu & OTP (`services/auth/api.py`)** | Tồn tại mã backdoor `888888` bỏ qua kiểm tra OTP; câu hỏi bảo mật chấp nhận từ khóa cứng `nvidia/admin`; endpoint `/update-security-profile` có nguy cơ IDOR (nhận `user_id` từ body không đối chiếu `session`); Seller & Mobile App chưa có luồng quên mật khẩu OTP trực tiếp. | **Xóa 100% mã backdoor `888888` và từ khóa cứng**; xây mới cặp API nghiêm ngặt `/api/auth/forgot-password/send-otp` & `/api/auth/forgot-password/reset` (OTP 6 số 1 lần, lưu bảng `account_security_otps`, kiểm tra hết hạn + `is_used = 1`, chống tái sử dụng, mật khẩu tối thiểu 6 ký tự, ghi nhật ký `security_audit_logs`); vá IDOR `/update-security-profile`; tích hợp đồng bộ vào `auth.html`, `seller-auth.html`, `mobile-app.html`. |
| 2 | **Giả Mạo RBAC Phía Client (`core/main.js`)** | Nút `quickDemoLoginAsRole('admin')` trên màn hình chặn Admin và QuickAuthModal cho phép bất kỳ khách nào tự ghi `role: 'admin'` vào `localStorage` mà không qua xác thực máy chủ, gây lệch UI/Backend. | Loại bỏ nút tự nâng quyền Admin/Seller giả lập ở Client; điều hướng đúng sang cổng đăng nhập có xác thực phiên máy chủ (`/services/auth/auth.html`, `/services/auth/seller-auth.html`); bổ sung Route Guard cho trang `/services/order_tracking/shipper.html` (`shipper`/`seller`/`admin`) và ẩn nút Admin/Shipper với role không phù hợp. |
| 3 | **Phân Quyền Kênh Người Bán (`services/seller/api.py`)** | `POST/PUT/DELETE /api/seller/products`, `POST /orders/<id>/packaging-proof`, `PUT /orders/<id>/status` và `GET /api/seller/orders?role=admin` tin vào tham số client gửi lên, không kiểm tra Flask session/role, cho phép Guest/Buyer sửa/xóa sản phẩm hoặc đọc đơn của shop khác. | Siết chặt RBAC cấp Backend trong `core/v195_shipper_bot_otp.py`: bắt buộc đăng nhập (`401`) và đúng role `seller`/`admin` (`403`) cho toàn bộ thao tác ghi/đọc nhạy cảm; kiểm tra quyền sở hữu `seller_id` trước khi sửa/xóa sản phẩm. |
| 4 | **Tòa Án Trọng Tài 3 Bên (`arbitration-court.js` & API)** | Người mua có thể bấm chuyển góc nhìn sang `Thẩm Phán Admin` trên UI. | Ẩn/khóa nút thực thi phán quyết Admin đối với Buyer/Seller trên UI và đảm bảo Backend chặn HTTP `403` nếu không phải `admin`. |
| 5 | **Logic Cô Lập: Cổng Shipper & Checkout (`shipper.html`, `checkout.html`)** | `services/order_tracking/shipper.html` chỉ là trang placeholder "Đang phát triển"; `checkout.html` chỉ hardcode 2 gói ship tĩnh, không biết mặt hàng dễ vỡ hay cồng kềnh (tủ lạnh, máy chủ...). | Xây dựng hoàn chỉnh **Hệ thống Phân Loại Mặt Hàng (`cargo_class`) + Shipper Kép (Đội xe Shop + Đối tác 4 cấp)** nối thông suốt từ `sell.html` → `seller-dashboard.html` → `checkout.html` → `orders` SQLite → `shipper.html` → `tracking.html` → `admin-center.html`. |
| 6 | **Hoàn Thiện Hệ Sinh Thái AI** | `Store Chat` khi `chat_mode == 'ai'` chỉ lưu tin nhắn Buyer mà **chưa sinh câu trả lời tự động của Trợ lý AI Gian hàng**. | Bổ sung bộ trả lời AI tự động cho Store Chat (tra cứu giá/tồn kho/bảo hành/vận chuyển thực từ SQLite + Groq fallback) mỗi khi Buyer nhắn tin ở chế độ `ai`; kiểm toán 100% các module AI còn lại (Cat AI + Giọng nói + Đọc màu Pixel, Visual Image Search, AI PC Builder, AI Arbitration Court, AI Seller Analytics, AI Trade-In). |
| 7 | **Khởi Động Nhanh `.bat` Vào `venv`** | Chưa có tệp `.bat` một chạm để kích hoạt `venv` và mở web. | Tạo [`RUN_NEXORA_WEB.bat`](file:///c:/Users/Nguyen%20Han%20K4/Downloads/banhangtuhanh-ver17/RUN_NEXORA_WEB.bat) tự phát hiện/tạo `venv`, kích hoạt môi trường, chạy `app.py` và tự mở trình duyệt ngay khi cổng `8000` sẵn sàng. |

---

## 2. Thiết Kế Hệ Thống Phân Loại Hàng Hóa & Shipper Kép 4 Cấp (Dual-Shipper & Cargo-Class)

### 2.1. Bốn Nhóm Phân Loại Mặt Hàng (`products.cargo_class`)

| Mã `cargo_class` | Nhãn Hiển Thị | Ví Dụ Điển Hình | Cơ Chế Áp Dụng Khi Checkout | Yêu Cầu Shipper Bắt Buộc / Gợi Ý |
|---|---|---|---|---|
| `standard` | 📦 Hàng Tiêu Chuẩn | Chuột, bàn phím, RAM, SSD, phụ kiện < 5kg | **GỢI Ý (`suggested`)** | Gợi ý Shipper Đối tác **Cấp 1 (T1 Standard)** trở lên hoặc Đội xe Shop (nếu Shop mở). |
| `fragile_tech` | 🧪 Dễ Vỡ / Chính Xác Cao | Màn hình, Mainboard, Vỏ Case kính cường lực, Tản nước AIO | **BẮT BUỘC (`mandatory`)** | **Bắt buộc** Shipper Đối tác **Cấp 2+ (`T2_PRO_FRAGILE`, `T3`, `T4`)** có thùng chống sốc hoặc **Đội xe Shop (`shop_fleet`)**. *Chặn tuyệt đối T1 xe máy thường.* |
| `high_value_gpu` | 💎 Giá Trị Cao / Niêm Phong Serial | RTX 4080/4090/5090, Workstation, đơn > 15.000.000₫ | **BẮT BUỘC (`mandatory`)** | **Bắt buộc** Shipper Đối tác **Cấp 3+ (`T3_ELITE_HIGHVAL`, `T4`)** đã ký quỹ bảo hiểm & chụp Serial đối soát hoặc **Đội xe Shop**. *Chặn T1 & T2.* |
| `oversized_heavy` | 🧊 Cồng Kềnh / Siêu Trọng (>25kg) | Tủ lạnh, Máy chủ Rack 4U, Máy giặt, Ghế/Bàn nguyên khối | **BẮT BUỘC (`mandatory`)** | **Ưu tiên tận dụng Đội Shipper/Xe Tải Riêng Của Shop (`shop_fleet`)** kèm lắp đặt tận nơi, HOẶC Shipper Đối tác **Cấp 4 (`T4_HEAVY_FREIGHT`)** (xe tải van/bửng nâng). *Chặn tuyệt đối T1, T2, T3 xe máy!* |

### 2.2. Hai Nguồn Shipper & 4 Cấp Chất Lượng Đối Tác (`shippers` Table)

1. **Nguồn 1 — Đội Shipper / Xe Tải Riêng Của Shop (`fleet_type = 'shop_fleet'`, `tier_code = 'SHOP_FLEET'`)**:
   - Tận dụng nhân sự giao lắp sẵn có của cửa hàng cho mặt hàng siêu trọng/cần lắp đặt (tủ lạnh, tủ đông, máy chủ doanh nghiệp, dàn PC custom tản nước).
   - Chủ Shop bật/tắt trực tiếp trên `seller-dashboard.html` (lưu tại `users.shop_self_ship_enabled` + `users.shop_fleet_note` + đồng bộ bảng `shippers`).
   - Giảm phụ thuộc hãng vận chuyển thứ 3, miễn rủi ro hư vỡ khi khiêng vác và giao lắp 1 chạm.
2. **Nguồn 2 — Shipper Đối Tác Phân Cấp 4 Hạng (`fleet_type = 'partner_fleet'`)**:
   - **`T1_STANDARD` (Cấp 1 — Xe máy tiêu chuẩn)**: Tải trọng ≤ 15kg, phí 25.000₫, chỉ nhận `standard`.
   - **`T2_PRO_FRAGILE` (Cấp 2 — Chuyên hàng dễ vỡ)**: Thùng chống sốc 3 lớp, rating ≥ 4.7★, tỉ lệ hư hại < 0.8%, tải ≤ 25kg, phí 45.000₫, nhận `standard` + `fragile_tech`.
   - **`T3_ELITE_HIGHVAL` (Cấp 3 — Tinh nhuệ hàng giá trị cao)**: Ký quỹ bảo hiểm ≥ 30.000.000₫, camera đồng kiểm Serial, phí 75.000₫, nhận `standard` + `fragile_tech` + `high_value_gpu`.
   - **`T4_HEAVY_FREIGHT` (Cấp 4 — Xe tải Van / Bửng nâng 2 người)**: Chở tới 500kg, hỗ trợ khiêng vác & lắp đặt, phí 180.000₫, nhận **mọi loại hàng** kể cả `oversized_heavy`.

### 2.3. Ràng Buộc 2 Lớp (Chống Cô Lập & Chống Lách Luật)
- **Lớp 1 (Checkout & Order Creation)**: `POST /api/shipping/recommend-options` tính `cargo_class` cao nhất trong giỏ hàng; `checkout.html` hiển thị rõ nhãn **BẮT BUỘC** hoặc **GỢI Ý**, vô hiệu hóa nút chọn đối với cấp Shipper không đủ chuẩn; Backend (`create_two_step_qr_payment_session` & `/api/orders/checkout`) kiểm tra lại lần 2 và trả **HTTP 400** nếu client cố tình gửi `shipper_tier` thấp hơn chuẩn mặt hàng.
- **Lớp 2 (Trạm Shipper `shipper.html`)**: Khi Shipper đăng nhập (`shipper`, `seller`, `admin`), API `POST /api/shipper/orders/<id>/action` xác minh `tier_level` của Shipper so với `orders.cargo_class` — trả **HTTP 403** nếu Shipper T1 cố nhận đơn `oversized_heavy` hoặc `high_value_gpu`.

---

## 3. Hệ Sinh Thái Bot Tự Vận Hành Sàn Cho Admin (Toggle ON/OFF)

- **Phân quyền tuyệt đối**: Toàn bộ 4 API `/api/admin-dispute/ecosystem-bot/*` chỉ cho phép `role == 'admin'` (`401` Guest, `403` Buyer/Seller/Shipper).
- **Trạng thái mặc định**: **TẮT (`enabled = 0`)** khi khởi động sạch — chỉ chạy khi Admin gạt công tắc BẬT hoặc bấm `⚡ Chạy 1 Chu Kỳ Ngay`.
- **5 Phân Hệ Con Bật/Tắt Độc Lập** (lưu bền vững trong bảng `ecosystem_bot_config` + nhật ký `ecosystem_bot_logs`):
  1. `auto_register_seller`: Tự tạo tài khoản Gian hàng đối tác Bot (`is_bot_account = 1`) + đăng sản phẩm mới có đủ `cargo_class` (`standard` / `fragile_tech` / `high_value_gpu` / `oversized_heavy`) & bật Đội xe Shop.
  2. `auto_register_buyer`: Tự đăng ký Khách mua mới (`is_bot_account = 1`) có ví Xu & địa chỉ giao hàng.
  3. `auto_place_orders`: Bot Buyer đặt đơn hàng thật chọn đúng Shipper đạt chuẩn `cargo_class` (Shop Fleet hoặc Partner T1–T4) để đơn chảy vào Seller/Shipper/Tracking.
  4. `auto_auction_bids`: Bot Buyer tham gia đặt giá hợp lệ trên Sàn Đấu Giá Ký Quỹ Robin Hood để tạo dòng phí quỹ tái phân phối Voucher.
  5. `auto_social_engagement`: Bot tạo đánh giá sản phẩm / lưu Voucher / tương tác để sàn luôn sống động.
- **Cơ chế An Toàn & Làm Sạch 1 Chạm (`POST /api/admin-dispute/ecosystem-bot/purge`)**:
  - Đánh dấu rõ `is_bot_account = 1` và tiền tố `bot_*` / `BOT-` trên mọi bản ghi sinh bởi Bot.
  - Bấm **🧹 Dọn Dữ Liệu Bot** chỉ xóa dữ liệu do Bot sinh ra, **bảo toàn 100% tài khoản & đơn hàng người thật**.
