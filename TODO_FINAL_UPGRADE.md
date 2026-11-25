# TODO KẾ HOẠCH NÂNG CẤP TOÀN DIỆN NEXORA MALL — BẢN `finnal` (V19.0)

> Toàn bộ các hạng mục dưới đây đã được triển khai, kiểm chứng thực tế bằng Bộ 12 Bot QA nội bộ + Bot trình duyệt Chrome Headless trung thực (`qa_honest_browser_bot.py`) và nghiệm thu 100%.

---

## 1. Tài Liệu & Thư Viện Local (Offline-Ready)
- [x] Lập `TODO_FINAL_UPGRADE.md` và cập nhật `CASE_STUDIES_V19_FINAL.md` (loại bỏ hoàn toàn Đấu Thầu Ngược RFQ & Đấu Giá Ngược).
- [x] Kiểm tra toàn bộ đường dẫn thư viện ngoài (CDN) trên tất cả tệp `.html` / `.js` / `.css`.
- [x] Tải đầy đủ 6 thư viện về local tại `assets/vendor/`: `bootstrap.min.css`, `bootstrap.bundle.min.js`, `JsBarcode.all.min.js`, `qrcode.min.js`, `chart.umd.min.js`, `jsQR.min.js` (và đồng bộ vào `android_nexora_app/app/src/main/assets/` + `sw.js`).
- [x] Thay thế 100% thẻ `<link>` / `<script>` CDN trên 27 tệp HTML sang `/assets/vendor/...` (0 CDN leak khi quét lại).

## 2. Loại Bỏ Đấu Giá Ngược & Đấu Thầu Ngược B2B (RFQ)
- [x] Gỡ bỏ hoàn toàn mục Đấu Thầu Ngược B2B (RFQ) khỏi Header menu, Mobile Web App Portal, Cat AI Engine, Seller Dashboard, trang Đấu giá và QA Bot.
- [x] Gỡ bỏ hoàn toàn Chế Độ 2: Đấu Giá Ngược (Dutch Flash Auction) khỏi `services/auction/auction.html`, `auction.js`, `mobile-app.html`, `mobile-app.js` và API `/api/auctions/list`.
- [x] Khóa các endpoint cũ `/api/rfq/*` và `/api/auctions/dutch-*` (trả về HTTP `410 Gone` rõ ràng), giữ trang `/services/rfq/rfq.html` thông báo tinh gọn và dẫn về Sàn Đấu Giá Ký Quỹ Robin Hood.
- [x] Nâng cấp **Sàn Đấu Giá Ký Quỹ Minh Bạch (+30s Anti-Sniping)** liên kết thời gian thực với **Quỹ Robin Hood** (`/api/finance/public-robinhood-summary`).

## 3. Tìm Kiếm Bằng Hình Ảnh (Visual / Image Search)
- [x] Bổ sung nút **📷 Tìm bằng hình ảnh** cạnh nút Giọng nói trên thanh tìm kiếm Header toàn sàn (`#headerImageSearchBtn`) và Trang chủ (`#homeImageSearchBtn`).
- [x] Xây dựng Modal Tìm Kiếm Hình Ảnh (`#nvxImageSearchModal`) hỗ trợ tải ảnh từ máy/camera, gợi ý từ khóa và 4 ảnh mẫu thử nhanh.
- [x] Trích xuất màu chủ đạo Canvas RGB & gọi API `POST /api/products/visual-search` truy vấn SQLite trả về sản phẩm tương đồng kèm điểm khớp (%).

## 4. Giao Diện Chuyên Nghiệp, 16 Style, Thanh Đổi Tông Màu Header & Cài Đặt Công Tắc Từng Icon
- [x] Bổ sung 4 phong cách giao diện mới (tổng **16 Giao diện**): `cyberpunk_neon`, `matcha_zen_light`, `sunset_coral_warm`, `royal_indigo_pro`.
- [x] Bổ sung menu **🎨 Tông Màu ▾** chuyên nghiệp ngay trên thanh Header để chọn nhanh 16 tông màu từ mọi trang.
- [x] Nâng cấp hệ thống Icon 14 vị trí (`core/v19_finnal_upgrade.py`, `core/main.js`, `services/settings/settings.html`, `settings.js`):
  - [x] Sửa lỗi `activate_set` vs `switch_set` khiến nút đổi bộ icon trong Settings không có tác dụng.
  - [x] Tạo **5 Bộ Icon SVG khác biệt rõ ràng** (`default`, `set_1` Cyber Neon, `set_2` Minimal Line, `set_3` Luxury Gold, `set_4` Pastel Matcha).
  - [x] Bổ sung **Công tắc riêng cho từng vị trí trong 14 Icon** trong trang Cài đặt (`TẮT = Icon Mặc Định theo Bộ` ⇄ `BẬT = Ảnh Icon Tải Lên`) + tải ảnh ngay tại chỗ.

## 5. Nâng Cấp Trợ Lý Mèo AI (Giọng Nói + Đổi Style/Icon/Cỡ Chữ) & Trợ Năng Mù Màu / Khuyết Tật
- [x] Bổ sung nút **🎙️ Ra Lệnh Giọng Nói Cho Mèo** ngay tại khung Trợ lý Mèo (`#nividaCatVoiceBtn`) + TTS tiếng Việt.
- [x] Sửa lỗi `cat_widget.js` bỏ qua `skin_key`; bổ sung đầy đủ lệnh cho Mèo AI: đổi 16 style, đổi 5 bộ icon, tăng/giảm/đặt 4 cỡ chữ, bật/tắt đọc màu pixel, mở tìm kiếm hình ảnh, mở bảng phím tắt.
- [x] Nâng cấp **Trợ Năng Mù Màu — Đọc Màu Nhanh Vùng Pixel Dưới Con Trỏ Chuột** (`core/v19_ux_accessibility.js`): lấy mẫu pixel trực tiếp từ `<canvas>`, `<img>`, DOM/CSS/gradient (~90ms), hiển thị kính lúp nổi `#nvxPixelColorLoupe` (45+ tên màu Tiếng Việt, HEX, RGB) + đọc TTS chống spam.
- [x] Bổ sung **Phím Tắt Đơn Giản cho người khuyết tật khó gõ chữ** (`F2`/`Alt+V`, `Alt+C`, `Alt+M`, `Alt+T`, `Alt+=/-`, `Alt+I`, `Alt+H`, `Alt+K`, `Alt+S`, `Alt+/`) cùng bảng phím tắt chạm nhanh 1 chạm.

## 6. Nâng Cấp Logic Tài Chính, Quỹ & Chính Sách Trong Admin
- [x] Tạo bảng SQLite `platform_finance_policies` và `platform_fund_ledger` + backup `database/platform_finance_policy.json`.
- [x] Phân tách minh bạch 3 nguồn thu từ SQLite: **Nguồn thu Bán hàng (GMV & Thực nhận Shop)**, **Nguồn thu Phí Sàn Giao Dịch (Gốc vs Sau giảm giá)** và **Nguồn thu Đấu Giá Ký Quỹ (Quỹ Robin Hood)**.
- [x] Cho phép Admin tùy chỉnh động `% phí sàn gốc`, `% phí đấu giá`, tỷ lệ trích Quỹ Robin Hood (Giảm phí sàn / Tài trợ Voucher Wishlist / Dự phòng Escrow, kiểm tra tổng = 100%) và lưu nhật ký kiểm toán.
- [x] Nút **Giải Ngân Quỹ Đấu Giá → Phát Hành Voucher Wishlist** tạo/bơm mã Voucher thật (`ROBINHOOD50K`) trực tiếp vào bảng `vouchers` SQLite.

## 7. Rà Soát Phân Quyền (RBAC) & Bảo Mật Lịch Sử Chat
- [x] Siết chặt RBAC Backend: chặn HTTP `401` (Guest) và `403` (Buyer/Seller) trên các API Admin (`finance-policy`, `issue-robinhood-vouchers`, `data-reset`, `mission-control`, `qa-bug-matrix/toggle`, `defense-action`).
- [x] Xóa lỗ hổng hardcoded `role=admin` trong `loadMessengerContactsList()` và khóa quyền đọc/gửi tin nhắn `store-chat` theo đúng `buyer_id`/`seller_id`/`admin` (trả `403` nếu truy cập chéo tài khoản).
- [x] Lưu lịch sử Chat Mèo AI vào SQLite (`cat_chat_history`) theo `user_id` + hiển thị trong Dock; F5 tự động khôi phục cả Chat Mèo AI lẫn phiên Chat Gian hàng.
- [x] Đăng xuất trên Web & Web App xóa sạch DOM chat, RAM, `localStorage` chat & auth keys, `sessionStorage`, hủy Flask session và đồng bộ đăng xuất xuyên tab — 0% rò rỉ.

## 8. Sửa Lỗi Web App (`services/mobile/mobile-app.html`, `mobile-app.js`, `android_nexora_app`)
- [x] Sửa lỗi gửi OTP trên Web App (`/api/account/send-security-otp` gọi `_ensure_account_security_and_settings_schema` + engine `_send_otp_email_via_resend_engine` chuẩn User-Agent/Resend + banner hiển thị trạng thái OTP rõ ràng).
- [x] Sửa triệt để lỗi đăng nhập trên Web App nhưng mở Cổng Web bị chưa đăng nhập:
  - [x] Xóa 2 hàm `persistNexoraCrossAuthProfile` trùng đè & 7 khối `DOMContentLoaded` lặp ở cuối `core/main.js`.
  - [x] Ghi đồng bộ `nvx_explicit_login = '1'`, `nvidia_user`, `auth_user`, `credentials: 'include'`.
  - [x] Triển khai **Signed SSO Ticket** (`/api/auth/sso-ticket` & `/api/auth/sso-exchange`) truyền `_nx_sso` cho cả In-App Web Gateway và trình duyệt ngoài.
- [x] Sửa toàn bộ đường dẫn hỏng trong Web App (`minigame.html`, `farm.html`, `vouchers.html`, `pc-builder.html`, thay RFQ bằng `warranty-check.html`) và đồng bộ vào `android_nexora_app/app/src/main/assets/`.

## 9. Kiểm Thử Trung Thực, Responsive Mobile/Tablet/Desktop & Nghiệm Thu GitHub `finnal`
- [x] Nâng cấp **Đội Quân 12 Bot QA (V19.0)** (`/api/settings/qa-bot-audit`) — đạt **55/55 PASS (0 lỗi)**.
- [x] Xây dựng và chạy **Bot Kiểm Thử Trình Duyệt Thật Trung Thực (`qa_honest_browser_bot.py`)** trên Google Chrome Headless qua CDP:
  - [x] **9/9 API & RBAC/Security/Finance/OTP/SSO checks PASS**.
  - [x] **51/51 Responsive & CSS checks PASS** (17 trang × 3 màn hình: Mobile `390×844`, Tablet `768×1024`, Desktop `1440×900` — `0px` tràn ngang, `0` JS exception, `0` ảnh vỡ, `0` CDN ngoài).
  - [x] **7/7 Real Browser Interactive E2E flows PASS**.
- [x] Lập báo cáo nghiệm thu `FINAL_ACCEPTANCE_REPORT.md` và đẩy lên GitHub nhánh **`finnal`**.
