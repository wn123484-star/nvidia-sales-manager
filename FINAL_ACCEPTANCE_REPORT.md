# BÁO CÁO NGHIỆM THU TRUNG THỰC — NEXORA MALL V19.5 (`finnal`)

> **Nguyên tắc Tester Trung Thực**: Không bỏ qua assertion, không mock kết quả trình duyệt, không che giấu lỗi. Toàn bộ 100% kết quả dưới đây được đo thực tế trên **Flask Server sống (`app.py`)**, **SQLite WAL thật (`database/nvidia_store.db`)** và **Google Chrome Headless thật qua CDP** bằng script [`qa_honest_browser_bot.py`](qa_honest_browser_bot.py) — lưu kết quả máy tại [`qa_honest_report.json`](qa_honest_report.json).

---

## 1. Tổng Quan Kết Quả Kiểm Thử Trung Thực (V19.5 Finnal)

| Bộ Kiểm Thử | Phạm Vi Kiểm Chứng Thực Tế | Kết Quả |
|---|---|---|
| **Đội Quân 12 Bot QA Nội Bộ** (`/api/settings/qa-bot-audit`) | 24 trang HTML (444 nút, 178 hàm JS `onclick`), 25 API, 0 CDN ngoài, gỡ Đấu giá ngược, Tìm kiếm Ảnh, 5 Bộ Icon, RBAC 401/403, Quỹ Robin Hood | **55 / 55 PASS (0 lỗi)** |
| **API, RBAC, OTP, Shipper 4 Cấp, AI & Ecosystem Bot** | 15 kịch bản xác thực chéo thực tế (xem bảng chi tiết mục 2) | **15 / 15 PASS** |
| **Chrome Headless Responsive & CSS Audit** | **19 trang** × **3 màn hình** (`Mobile 390×844`, `Tablet 768×1024`, `Desktop 1440×900`) — tràn ngang `≤ 6px` (thực tế `0px`), `0` JS Exception, `0` ảnh vỡ, `0` CDN | **57 / 57 PASS** |
| **Real Browser Interactive E2E** | 10 luồng thao tác bấm nút, tải lại F5, đăng xuất, iframe SSO, Checkout Shipper, Shipper Portal & Admin Bot thật trên Chrome | **10 / 10 PASS** |

---

## 2. Chi Tiết 15 Kịch Bản API, Bảo Mật & Nghiệp Vụ Đã Kiểm Chứng

1. **12-Bot QA Squad (`/api/settings/qa-bot-audit`)**: `55/55 PASS`, `0 issues`.
2. **Loại bỏ Đấu giá ngược & RFQ**: `/api/rfq/requests` = `410`, `/api/auctions/dutch-claim` = `410`, `dutch_auctions = []`, Đấu giá Ký quỹ Robin Hood hoạt động bình thường (`3` phiên).
3. **Tìm kiếm bằng Hình ảnh (`POST /api/products/visual-search`)**: Nhận diện tông màu & danh mục (`gpu` • Xanh lá NVIDIA), trả về `12` sản phẩm tương đồng kèm điểm `%`.
4. **5 Bộ Icon + Công tắc 14 vị trí (Mặc định vs Ảnh tải lên)**: Đổi `set_1`, upload ảnh tùy chỉnh, gạt về mặc định và gạt lại tùy chỉnh phục vụ đúng SVG/ảnh tương ứng; khôi phục sạch `icon_sets_manifest.json`.
5. **RBAC Admin Nghiêm Ngặt**: Guest = `401`, Buyer = `403` (`/finance-policy`, `/data-reset`), Admin = `200`.
6. **Quỹ Robin Hood & Chính Sách Động Admin**: Chặn tổng tỷ lệ ≠ 100% (`400`), lưu chính sách (`200`), phát hành mã `ROBINHOOD50K` thật vào SQLite (`200`).
7. **Cô Lập & Lưu Trữ Chat (Store Chat + Mèo AI)**: Guest = `401`, Buyer B đọc/gửi vào phiên Buyer A = `403`, lịch sử Cat AI lưu SQLite theo `user_id` không rò rỉ chéo.
8. **OTP Bảo Mật Mobile Web App**: Gửi OTP = `200`, xác minh = `200` (+20.000 Xu lần đầu).
9. **Signed SSO Web App → Web Portal**: Cấp ticket HMAC (`/api/auth/sso-ticket`), đổi phiên (`/api/auth/sso-exchange`) đồng bộ chính xác `user_id`.
10. **Trình Khởi Động `.bat` Vào `venv`**: Tồn tại [`RUN_NEXORA_WEB.bat`](RUN_NEXORA_WEB.bat) có kích hoạt `venv\Scripts\activate.bat`, khởi chạy `app.py` và tự mở trình duyệt.
11. **Quên Mật Khẩu Bắt Buộc OTP Nghiêm Ngặt**:
    - Thử mã backdoor cũ `888888` trên cả `/api/auth/forgot-password/reset` và `/api/auth/reset-password` → **Bị chặn `HTTP 400`**!
    - Đổi mật khẩu bằng đúng OTP 6 số thật → **`HTTP 200`**; dùng lại chính OTP đó lần 2 → **Bị chặn `HTTP 400`**; đăng nhập bằng mật khẩu mới → **`HTTP 200`**!
12. **Shipper Kép (Đội Xe Shop + Đối Tác 4 Cấp) & Phân Loại Mặt Hàng**:
    - Hàng `oversized_heavy` (Tủ lạnh / Máy chủ Rack 4U) → `enforcement_mode = mandatory`, mở `SHOP_FLEET` & `T4_HEAVY_FREIGHT`, khóa `T1_STANDARD`/`T2`/`T3`.
    - Hàng `standard` → `enforcement_mode = suggested`.
    - Checkout cố ép `T1_STANDARD` cho hàng siêu trọng → **Bị chặn `HTTP 400`**; chọn `SHOP_FLEET` → **`HTTP 200`**.
    - Trạm Shipper (`/api/shipper/dashboard`): Guest = `401`, Buyer = `403`. Shipper Cấp 1 (`shipper_t1`) cố nhận đơn siêu trọng → **Bị chặn `HTTP 403`**! Shipper Xe tải Cấp 4 (`shipper_pro`) hoàn tất giao POD → **`HTTP 200`**.
13. **Hoàn Thiện Hệ Sinh Thái AI**: `Store Chat` khi `chat_mode == 'ai'` tự động trả lời (`ai_replied = True`) có dữ liệu thực từ SQLite; `PC Builder AI` trả chẩn đoán bottleneck & công suất nguồn (`200`).
14. **Siết Chặt RBAC Seller, IDOR & Tòa Án Trọng Tài**: Guest tạo SP = `401`, Buyer tạo SP = `403`, Buyer giả mạo `?role=admin` đọc đơn Shop = `403`, Buyer sửa bảo mật `user_id=1` (IDOR) = `403`, Buyer ra phán quyết Trọng tài = `403`.
15. **Hệ Sinh Thái Bot Tự Vận Hành Sàn Cho Admin**:
    - Guest = `401`, Buyer = `403`.
    - Admin gạt BẬT (`enabled = True`) → chạy `run-tick` sinh thật `bot_sellers ≥ 1`, `bot_buyers ≥ 1`, `bot_products ≥ 1`, `bot_orders ≥ 1` đúng chuẩn Shipper → gạt TẮT (`enabled = False`) → `purge` dọn sạch về `0` mọi dữ liệu Bot và bảo toàn 100% tài khoản người thật.

---

## 3. Các Lỗi Thực Tế Đã Được Bot Trung Thực Phát Hiện & Vá Triệt Để Trong Phase 2

1. **Backdoor `888888` & Từ khóa cứng câu hỏi bảo mật** trong `services/auth/api.py` → Đã xóa bỏ hoàn toàn, thay bằng xác thực OTP 6 số 1 lần nghiêm ngặt.
2. **Giả mạo RBAC phía Client (`quickDemoLoginAsRole`)** trong `core/main.js` & thiếu RBAC ở `services/seller/api.py` → Đã gỡ bỏ nút tự nâng quyền giả lập và khóa chặt quyền ở cả Frontend lẫn Backend.
3. **Trang Shipper bị cô lập (`shipper.html` chỉ là placeholder)** & Checkout hardcode 2 gói ship → Đã nối thông suốt Phân loại hàng hóa 4 nhóm + Đội xe Shop + Đối tác 4 cấp từ lúc đăng bán đến Checkout, Trạm Shipper và Admin Center.
4. **Store Chat chế độ AI không tự phản hồi** → Đã nâng cấp `send_store_chat_message` trả lời tự động có tra cứu SQLite + Groq fallback.
5. **Khóa ghi SQLite & thiếu cột `target_key` trong `account_security_otps` + treo gửi Email đồng bộ** (phát hiện trực tiếp qua lần chạy đầu của `qa_honest_browser_bot.py`) → Đã bật WAL/`busy_timeout=15000` ở `database/db_manager.py`, cố định chạy migration 1 lần duy nhất (`_V195_SCHEMA_READY`), truyền đầy đủ `target_key` và gửi email Resend bất đồng bộ không treo request.
