# 1.2. HỆ THỐNG 07 CASE STUDY NGHIỆP VỤ TRỌNG TÂM — NEXORA MALL V19.0 (`finnal`)
**(02 Cơ bản + 05 Đột phá — Đã Tinh Gọn Loại Bỏ Đấu Giá Ngược & Đấu Thầu Ngược B2B)**

---

## Nhóm A — 02 Case Study Cơ Bản

### Case Study Cơ Bản 01 — Web App "Radar Check Giá & Thông Báo Tức Thì" (Thay Thế Email)
- **Vấn đề:** Giá linh kiện phần cứng biến động liên tục; thông báo khuyến mãi qua Email dễ trôi vào mục Spam khiến người dùng mở đọc thì đã hết ưu đãi.
- **Giải pháp:** Cài đặt PWA (`sw.js`, `manifest.json`) / Siêu Web App (`services/mobile/mobile-app.html`) & Android APK ngoài màn hình chính để mở biểu đồ lịch sử giá (`services/market_tracker/price-tracker.html`) bằng 1 chạm, xác thực OTP bảo mật ngay trong App, đồng bộ đăng nhập SSO xuyên suốt khi mở Cổng Web và nhận cảnh báo đẩy tức thì.

### Case Study Cơ Bản 02 — Auto PC Builder, VietQR, Camera Ngân Hàng & Tìm Kiếm Hình Ảnh AI
- **Vấn đề:** Người mua dễ ghép sai chân cắm CPU/Mainboard, thiếu công suất nguồn, khó nhớ tên mã linh kiện để gõ tìm kiếm, hoặc chuyển khoản thủ công nhầm số tiền/mã đơn.
- **Giải pháp:**
  - `services/pc_builder/pc-builder.html` tự lọc linh kiện tương thích theo khe cắm và cộng tổng công suất nguồn (PSU).
  - Nút **Tìm kiếm bằng hình ảnh (`📷`)** trên Header & Trang chủ phân tích đặc trưng màu sắc/nhãn sản phẩm và truy vấn trực tiếp SQLite (`/api/products/visual-search`).
  - `services/cart_checkout/bank.html` dùng thư viện local `/assets/vendor/qrcode.min.js` & `/assets/vendor/jsQR.min.js` sinh mã QR khóa cứng số tiền/mã đơn, quét trực tiếp qua Camera tích hợp trên Mobile Web App / APK.

---

## Nhóm B — 05 Case Study Đột Phá

### Case Study Đột Phá 01 — Phiếu Bảo Hành Điện Tử = "Tài Sản Số Định Danh"
- **Vấn đề:** Bảo hành truyền thống chỉ lưu qua SĐT gây mập mờ, thiếu bằng chứng khi mất hóa đơn giấy và khó chứng minh nguồn gốc khi bán lại thiết bị cũ.
- **Giải pháp:** Tích hợp sẵn Phiếu bảo hành điện tử trong tài khoản (`services/warranty/warranty-check.html`) gắn mã vạch Serial local (`JsBarcode.all.min.js`) và chuỗi băm `SHA-256` để tra cứu hạn bảo hành và lịch sử RMA 1 chạm.
- **Giá trị mở rộng:** Liên thông trực tiếp với Thu cũ Đổi mới (`services/admin_dispute/trade-in-manager.html`) để định giá thu mua cao hơn cho thiết bị có hồ sơ tài sản số minh bạch.

### Case Study Đột Phá 02 — Inclusive Tech (Trợ Năng Toàn Diện Cho Người Yếu Thế & Mù Màu)
- **Người khuyết tật tay / khó gõ bàn phím:**
  - Tích hợp Trợ lý AI Mèo (`ai_engine/cat_assistant_engine.py`, `core/cat_widget.js`) hỗ trợ **ra lệnh bằng giọng nói (`🎙️`)** điều khiển đổi 16 giao diện, đổi 5 bộ icon, tăng/giảm cỡ chữ, tìm kiếm và săn deal 1 chạm.
  - Hệ thống **Phím tắt đơn giản (`Alt+V`/`F2`, `Alt+C`, `Alt+M`, `Alt+T`, `Alt+=/-`, `Alt+I`, `Alt+/`)** cùng thanh phím tắt chạm nhanh giúp giảm tối đa thao tác gõ phím.
- **Người mù màu (Đỏ–Lục, Xanh–Vàng, Tương phản AAA):**
  - Bố cục Cài đặt 2 cột (`services/settings/settings.html`) cho phép bật 5 chế độ CVD, chọn 16 giao diện, **công tắc riêng cho từng trong 14 vị trí Icon** (Icon mặc định theo bộ vs Ảnh tải lên) và thanh **Đổi tông màu nhanh** ngay trên Header.
  - **Kính lúp đọc màu nhanh theo vùng pixel con trỏ chuột**: di chuột tới bất kỳ vùng ảnh, biểu đồ Canvas hay nút bấm nào, hệ thống lấy mẫu màu pixel thực tế và Mèo AI đọc tên màu tiếng Việt + mã HEX + độ tương phản tức thì.

### Case Study Đột Phá 03 — Kinh Tế Tuần Hoàn "Robin Hood" (Quỹ Đấu Giá Tài Trợ Giảm Phí Sàn & Wishlist Voucher)
- **Đầu vào minh bạch:** Phân khúc khách hàng thu nhập cao tham gia **Sàn Đấu Giá Ký Quỹ Minh Bạch** (`services/auction/auction.html`, cọc 10% hoàn cọc tức thì, chống cướp phút chót `+30s Anti-Sniping` — đã loại bỏ hoàn toàn cơ chế Đấu giá ngược / Đấu thầu ngược gây phiền hà).
- **Quản trị Quỹ & Tái phân phối động trong Admin:** Trung tâm Admin (`services/admin_dispute/admin-center.html`) tách bạch rõ 3 dòng tiền (**Doanh thu bán hàng GMV**, **Phí sàn giao dịch**, **Nguồn thu & Phí Đấu giá**) và cho phép tùy chỉnh chính sách tỷ lệ trích từ Quỹ Đấu Giá để:
  1. **Trợ giá giảm phí sàn** cho gian hàng/người mua (`effective_platform_fee_pct`).
  2. **Giải ngân trực tiếp thành Voucher Wishlist** (`ROBINHOOD50K`, `ROBINHOOD100K`) trên `services/vouchers_deals/vouchers.html`.
  3. **Quỹ dự phòng bảo lãnh Escrow** bảo vệ giao dịch.

### Case Study Đột Phá 04 — "Tòa Án Trọng Tài 3 Bên" & "Radar Bóc Trần Sale Ảo"
- **Chống sale ảo:** Biểu đồ lịch sử giá (`services/market_tracker/price-tracker.html`) tích hợp chỉ báo định lượng `EMA-7`, `Bollinger Bands`, `RSI-14` giúp người mua nhận diện khuyến mãi thật.
- **Phân xử tranh chấp & Bảo mật RBAC:** Phòng đối chất trực tuyến (`services/admin_dispute/arbitration-court.html`) giữa Buyer – Seller – Admin Trọng tài, đối chiếu bằng chứng mở hộp và mã Serial bảo hành; hệ thống chat sàn & chat Mèo AI phân quyền chặt theo tài khoản, lưu bền vững khi tải lại trang và xóa sạch hoàn toàn khi đăng xuất không gây rò rỉ dữ liệu.

### Case Study Đột Phá 05 — Nông Trại Giữ Chân (Gamification Zero-CAC) & Tự Động Hóa Voucher Sự Kiện
- **Nông trại giữ chân & Voucher sự kiện:** Kết hợp trò chơi chăm sóc nông trại tích xu (`services/minigame/farm.html`) và Vòng quay / Bắn tâm Esport (`services/minigame/minigame.html`) với cơ chế tự động hóa chiến dịch theo sự kiện (`data_json/3_danh_sach_su_kien.json`), giữ chân người dùng với chi phí quảng cáo bằng 0.
- **Tinh gọn nghiệp vụ thực tế:** Đã chính thức loại bỏ hoàn toàn nghiệp vụ Đấu Thầu Ngược B2B (RFQ) và Đấu Giá Ngược (Dutch Flash) để tập trung nguồn lực vào trải nghiệm mua sắm, đấu giá ký quỹ Robin Hood và giữ chân khách hàng thực tế.
