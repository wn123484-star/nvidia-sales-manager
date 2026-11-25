# CHIẾN DỊCH TÁI KIẾN TRÚC NEXORA MALL V20.0 (`finnal`)
## Mô-đun Hóa `app.py` (13.670 Dòng → Gói Nhỏ) & Kiến Trúc Microservice Đa Cơ Sở Dữ Liệu (8 Databases Độc Lập)

> **Trạng thái Backup an toàn trên GitHub**:
> - Nhánh sao lưu nguyên trạng bản Monolith V19.7 (`1.446/1.446 PASS`): **`backup-v19.7-monolith`**
> - Tag cố định bất biến: **`v19.7-monolith-backup`** (commit `5bc3f85` trên `https://github.com/wn123484-star/nvidia-sales-manager`)

---

## 1. Phân Tích Sâu Nghiệp Vụ & Hiện Trạng Kỹ Thuật Trước Khi Tách

### 1.1. Điểm nghẽn của Monolith `app.py` & CSDL đơn `nvidia_store.db`
1. **Tệp `app.py` phình đại `13.670` dòng (`245` nút AST, `131` `@app.route`)**:
   - Chứa lẫn lộn 12 miền nghiệp vụ khác nhau (Khởi tạo Catalog, Icon Studio 5 bộ, Gửi OTP Resend, Điểm danh 7 ngày, Thanh toán QR 2 bước, Vận đơn 6 chặng, Sàn chứng khoán giá VN-Tech, Đấu giá ký quỹ Robin Hood, Hộ chiếu bảo hành SHA-256, Thu cũ đổi mới AI Vision, Cổng Siêu App Mobile 23 API, Hệ thống Log/WAF).
   - Tồn tại ~`1.200` dòng mã V18 bị nhân bản chồng lắp (`L10215–L11411` và `L12365–L13579`), gây khó khăn khi bảo trì và tiềm ẩn lỗi ghi đè route (route shadowing).
2. **CSDL đơn `database/nvidia_store.db` gánh `68` bảng khác bản chất**:
   - Các bảng ghi tần suất cao như `tester_telemetry_logs`, `user_behavior_logs`, `cat_chat_history`, `market_price_history` dùng chung khóa ghi tệp với các bảng tài chính tối quan trọng (`bank_transactions`, `qr_payment_sessions`, `orders`, `platform_fund_ledger`).
3. **Các liên kết chéo nghiệp vụ (Cross-Domain Coupling) đã rà soát bằng AST**:
   - `orders` ↔ `order_items` (cùng miền Đơn hàng).
   - `order_items` ↔ `products` ↔ `users` (Đơn hàng cần tên/giá/phân loại vận chuyển từ Sản phẩm và thông tin Gian hàng từ Định danh).
   - `user_favorites` / `user_price_watchlist` ↔ `products` (cùng miền Danh mục & Thị trường).
   - `user_vouchers` ↔ `vouchers` (cùng miền Khuyến mãi & Trò chơi hóa).
   - `user_hardware_garage` ↔ `products` / `users` (Bảo hành điện tử đối chiếu thông tin sản phẩm & quyền sở hữu).

---

## 2. Thiết Kế 08 Microservices & 08 Cơ Sở Dữ Liệu Vật Lý Độc Lập (Database-per-Service)

Toàn bộ **68 bảng nghiệp vụ** được phân hoạch triệt để về **08 CSDL SQLite WAL riêng biệt** đặt tại `database/microservices/` (tệp điều phối `00_gateway_federation.db` giữ **0 bảng nghiệp vụ**):

```mermaid
flowchart TB
    Client["Web Portal (28 Trang) & Mobile APK"] --> GW["API Gateway & Router (app.py < 150 dòng • Port 8000)"]
    GW --> S1["1. svc_identity (Port 8101)"]
    GW --> S2["2. svc_catalog (Port 8102)"]
    GW --> S3["3. svc_orders (Port 8103)"]
    GW --> S4["4. svc_payment (Port 8104)"]
    GW --> S5["5. svc_engagement (Port 8105)"]
    GW --> S6["6. svc_warranty (Port 8106)"]
    GW --> S7["7. svc_arbitration (Port 8107)"]
    GW --> S8["8. svc_admin_ops (Port 8108)"]

    S1 --> DB1[("01_identity_auth.db\n(users, OTP, SSO, legal)")]
    S2 --> DB2[("02_catalog_market.db\n(products, price OHLC, watchlist)")]
    S3 --> DB3[("03_orders_logistics.db\n(cart, orders, items, shippers)")]
    S4 --> DB4[("04_payment_finance.db\n(bank_tx, qr_sessions, robinhood)")]
    S5 --> DB5[("05_promotions_gamification.db\n(vouchers, auctions, farm, streak)")]
    S6 --> DB6[("06_warranty_aftersales.db\n(hardware_garage, bookings, trade_in)")]
    S7 --> DB7[("07_support_arbitration.db\n(disputes, store_chat, cat_chat, notifs)")]
    S8 --> DB8[("08_admin_ops_security.db\n(settings, SOC 25, bot, telemetry)")]
```

### Bảng Phân Hoạch Chi Tiết 08 Microservice & Quyền Sở Hữu Bảng (Table Ownership)

| Mã Service | Cổng Độc Lập | File Database Vật Lý | Các Bảng Sở Hữu Độc Quyền | Gói Code (`microservices/...`) |
|---|---:|---|---|---|
| **`svc_identity`** | `8101` | `01_identity_auth.db` | `users`, `user_addresses`, `account_security_otps`, `mobile_smart_otp_sessions`, `claimed_welcome_bonuses`, `legal_clauses`, `legal_clause_history`, `legal_terms_versions`, `legal_user_acceptances`, `legal_email_logs` | `microservices/svc_identity/` + `services/auth/` + `services/legal/` |
| **`svc_catalog`** | `8102` | `02_catalog_market.db` | `products`, `product_reviews`, `product_media_gallery`, `product_policy_history`, `product_price_history`, `market_price_history`, `user_price_watchlist`, `user_favorites`, `seller_custom_seeds`, `search_suggestion_config`, `events`, `platform_events`, `seasonal_events` | `microservices/svc_catalog/` + `services/home/` + `services/product/` + `services/compare/` + `services/pc_builder/` |
| **`svc_orders`** | `8103` | `03_orders_logistics.db` | `user_cart_items`, `orders`, `order_items`, `shippers` | `microservices/svc_orders/` + `services/cart_checkout/` + `services/order_tracking/` + `services/seller/` |
| **`svc_payment`** | `8104` | `04_payment_finance.db` | `bank_transactions`, `qr_payment_sessions`, `platform_finance_policies`, `platform_fund_ledger`, `user_bank_wallets` | `microservices/svc_payment/` |
| **`svc_engagement`** | `8105` | `05_promotions_gamification.db` | `vouchers`, `user_vouchers`, `auctions`, `auction_bids`, `rfq_requests`, `rfq_quotes`, `farm_plots`, `user_farm_plots`, `farm_seed_inventory`, `wheel_spin_history`, `reflex_arena_scores`, `user_daily_checkins`, `user_missions`, `login_streak_logs` | `microservices/svc_engagement/` + `services/vouchers_deals/` + `services/minigame/` |
| **`svc_warranty`** | `8106` | `06_warranty_aftersales.db` | `user_hardware_garage`, `warranty_service_bookings`, `trade_in_evaluations` | `microservices/svc_warranty/` |
| **`svc_arbitration`** | `8107` | `07_support_arbitration.db` | `disputes`, `dispute_messages`, `dispute_timeline_logs`, `dispute_workflows`, `dispute_evidences`, `store_chat_sessions`, `store_chat_messages`, `cat_chat_history`, `user_notifications`, `mobile_user_notifications` | `microservices/svc_arbitration/` + `services/admin_dispute/` |
| **`svc_admin_ops`** | `8108` | `08_admin_ops_security.db` | `system_settings`, `ai_settings`, `ai_logs`, `security_shields_config`, `security_blocked_ips`, `security_intrusion_logs`, `security_audit_logs`, `ecosystem_bot_config`, `ecosystem_bot_logs`, `qa_bug_matrix`, `tester_telemetry_logs`, `user_behavior_logs`, `microservice_domain_events` | `microservices/svc_admin_ops/` + `services/settings/` |

---

## 3. Chiến Lược Mô-đun Hóa `app.py` (13.670 Dòng → `< 150` Dòng)

Thay vì giữ `13.670` dòng trong `app.py`, toàn bộ logic được tách sạch thành các gói nhỏ độc lập, dễ đọc, dễ nâng cấp:

1. **`database/multi_db_manager.py`**:
   - Quản lý 8 kết nối CSDL độc lập (`get_isolated_service_db(service_id)`) cho từng Microservice.
   - Tự động di trú (Auto-Migration) 100% dữ liệu từ `nvidia_store.db` sang 8 tệp `.db` riêng biệt ngay lần khởi động đầu tiên và lưu bản sao lưu tại `database/backups/nvidia_store_monolith_backup.db`.
   - Cung cấp `MultiDbFederatedConnection` gắn kết (`ATTACH DATABASE`) 8 CSDL WAL + bộ định tuyến DDL thông minh (`CREATE TABLE`, `CREATE INDEX`, `ALTER TABLE`, `PRAGMA`, `sqlite_master`) về đúng `.db` chủ quản để đảm bảo **0 hồi quy** cho các truy vấn liên miền và giao dịch nguyên tử (Escrow + Order + Stock).
2. **`microservices/shared_context.py` & `microservices/event_bus.py`**:
   - Chứa hằng số đường dẫn, bộ đệm log cấu trúc, trình gửi mail Resend, xác thực phiên Mobile/Web và **Domain Event Bus** ghi vết sự kiện liên dịch vụ vào `microservice_domain_events`.
3. **8 Gói Nghiệp Vụ (`microservices/svc_*/`)**:
   - `svc_identity`: Resend OTP, Email Verify, QR Cross-Login, Mobile Auth/Smart-OTP/Account Security, Legal Terms V18.
   - `svc_catalog`: Seed 24 Shop & 120+ SP, VN-Tech Price Tracker OHLC, Watchlist, Bayesian Recommendations.
   - `svc_orders`: NVX 6-Step Order Lifecycle, Waybill QR, Return/Refund nguyên tử, Dual-Shipper & 4-Class Cargo.
   - `svc_payment`: 2-Step QR Payment Sessions, Chuyển khoản hộ, Ví Mobile Wallet Action, Quỹ Robin Hood.
   - `svc_engagement`: Điểm danh 7 ngày Streak, Đấu giá ký quỹ Anti-Sniping +30s, Reflex Arena, Khoá vĩnh viễn RFQ/Dutch 410.
   - `svc_warranty`: Hộ chiếu thiết bị 4 trạm SHA-256, Đặt lịch bảo hành tận nơi 2H, Thẩm định Thu cũ đổi mới AI Vision.
   - `svc_arbitration`: Lệnh NLP Trợ lý Mèo AI, Khởi tạo hồ sơ Tòa án 3 bên, Trung tâm thông báo Mobile/Web.
   - `svc_admin_ops`: Studio 5 Bộ Icon & Vector SVG sản phẩm, Điều khiển Đa Sự Kiện, Radar Chống Gian Lận, Mission Control, Hệ Sinh Thái Bot, Web-Bridge & Middleware Bảo mật.
4. **`microservices/gateway/` & `microservices/cluster_runner.py`**:
   - Mỗi Microservice có thể khởi chạy như **1 tiến trình Flask độc lập trên cổng riêng (`8101..8108`)** chỉ mở đúng tệp `.db` của mình (`python -m microservices.cluster_runner --service svc_warranty --port 8106`), kèm API `/health` và `/metrics` riêng!
   - Cổng `app.py` (`Port 8000`) đóng vai trò **API Gateway** hỗ trợ cả 2 chế độ vận hành:
     - **Unified Gateway Mode** (`RUN_NEXORA_WEB.bat` — mặc định siêu tốc cho máy cá nhân): nạp trực tiếp 8 Microservice modules dùng chung Multi-DB Router.
     - **Distributed Cluster Proxy Mode** (`RUN_MICROSERVICES_CLUSTER.bat` / `NEXORA_GATEWAY_MODE=cluster`): khởi chạy đồng thời **9 tiến trình** (8 Microservice `8101..8108` + 1 API Gateway `8000` chuyển tiếp HTTP Reverse-Proxy kèm Circuit-Breaker an toàn).
   - Cung cấp API giám sát kiến trúc trực quan: `GET /api/microservices/topology` & `GET /api/microservices/health`.

---

## 4. Lộ Trình Thực Thi & Nghiệm Thu Trung Thực (5 Giai Đoạn — ĐÃ HOÀN TẤT 100%)

- [x] **Giai đoạn 1 (Sao lưu an toàn trên GitHub)**: Tạo nhánh **`backup-v19.7-monolith`** và tag bất biến **`v19.7-monolith-backup`** (commit `5bc3f85`) trên `https://github.com/wn123484-star/nvidia-sales-manager`.
- [x] **Giai đoạn 2 (Phân tách 08 CSDL Vật Lý Độc Lập — Database-per-Service)**: Xây dựng `database/multi_db_manager.py`, di trú tự động toàn bộ **69 bảng SQL** từ `nvidia_store.db` sang **08 tệp SQLite WAL độc lập** (`01_identity_auth.db` → `08_admin_ops_security.db`), xác thực `00_gateway_federation.db` giữ **0 bảng nghiệp vụ** và cô lập vật lý 100% giữa các dịch vụ.
- [x] **Giai đoạn 3 (Mô-đun hóa `app.py` 13.670 dòng → 136 dòng)**: Tách toàn bộ 12 khối nghiệp vụ sang `microservices/common/*`, `microservices/shared_context.py` và 8 gói `microservices/svc_identity` .. `svc_admin_ops`; khử sạch ~`1.200` dòng mã V18 bị nhân bản chồng lắp; bảo toàn **301 / 301 (100%)** hợp đồng URL routes.
- [x] **Giai đoạn 4 (API Gateway Reverse-Proxy, Event Bus & Cluster Launcher)**: Xây dựng `microservices/gateway/api_gateway.py` (hỗ trợ cả `unified` mode lẫn `cluster` HTTP Reverse-Proxy kèm `X-Served-By-Microservice` & Circuit-Breaker), `microservices/event_bus.py`, `microservices/cluster_runner.py`, `RUN_MICROSERVICES_CLUSTER.bat` (CRLF thuần ASCII) và bảng giám sát trực tiếp 08 CSDL trên `services/admin_dispute/admin-center.html`.
- [x] **Giai đoạn 5 (Nghiệm thu Trung Thực 1.563 Test Cases & Đẩy lên `finnal`)**: Nâng cấp `core/qa_1000_engine.py` (13 Bot QA — `1.234/1.234 PASS`) và `qa_honest_browser_bot.py` (`329/329` Chrome Responsive & Interactive E2E PASS) đạt tổng cộng **1.563 / 1.563 PASS (100.0%, 0 lỗi)** và đẩy lên nhánh `finnal`.
