# BÁO CÁO KIỂM THỬ CHI TIẾT 1,592 TEST CASES TRUNG THỰC — NEXORA MALL V19.7 (`finnal`)

- **Thời điểm chạy**: `2026-11-26 01:26:11`
- **Tổng số Test Cases thực thi**: **1,592** (Đạt: **1,592** • Lỗi: **0** • Tỉ lệ: **100.0%**)
- **Backend 10 Bot Chi Tiết (`core/qa_1000_engine.py`)**: **1,255 / 1,255 PASS**
- **Google Chrome Headless Responsive (19 trang × 3 màn hình × 5 tiêu chí)**: **315 / 315 PASS**
- **Chrome Interactive E2E**: **22 / 22 PASS**
- **Full JSON chi tiết từng TC**: `qa_1000_latest_report.json` & `qa_honest_report.json` (tải `.CSV`/`.JSON` trực tiếp tại Admin Center → `/api/settings/qa-bot-audit/export?format=csv`).

## 1. Bảng Tổng Hợp Theo 12 Phân Hệ Bot Kiểm Thử

| Phân Hệ (Suite) | Đội Bot Phụ Trách | Đạt (PASS) | Lỗi (FAIL) | Tổng TC |
|---|---|---:|---:|---:|
| `01_HTML_PAGES` | Bot 01 • Kiểm Toán Trang HTML, Vendor Local & Zero-CDN | **195** | 0 | 195 |
| `02_UI_HANDLERS` | Bot 02 • Kiểm Toán Chi Tiết Từng Nút Bấm & Handler JS | **503** | 0 | 503 |
| `03_RBAC_MATRIX` | Bot 03 • Ma Trận Phân Quyền RBAC (5 Vai Trò × 16 API) | **123** | 0 | 123 |
| `04_ICON_PACKS` | Bot 04 • 5 Bộ Icon × 14 Vị Trí & Công Tắc Từng Icon | **84** | 0 | 84 |
| `05_CAT_AI_ACCESSIBILITY` | Bot 05 • Trợ Lý Mèo AI (16 Style • 5 Mù Màu • 4 Cỡ Chữ • 5 Icon • Giọng Nói) | **36** | 0 | 36 |
| `06_AUTH_OTP_SSO` | Bot 06 • Bảo Mật Quên Mật Khẩu OTP (0 Backdoor) & Signed SSO | **20** | 0 | 20 |
| `07_SHIPPER_CARGO` | Bot 07 • Shipper Kép (Đội Xe Shop + Đối Tác 4 Cấp) & 4 Nhóm Hàng | **40** | 0 | 40 |
| `08_WAF_SECURITY` | Bot 08 • Kiểm Thử Tường Lửa WAF (SQLi • XSS • Path Traversal • Fuzzing) | **42** | 0 | 42 |
| `09_DB_AI_LOGIC` | Bot 09 • Toàn Vẹn SQLite, AI Toàn Sàn, Quỹ Robin Hood & Hệ Sinh Thái Bot | **67** | 0 | 67 |
| `10_ASSETS_BAT_SYNC` | Bot 10 • Thư Viện Local, PWA, Đồng Bộ Android & Trình Chạy .BAT | **31** | 0 | 31 |
| `11_MICROSERVICES_8DB` | Bot 11 • Kiến Trúc 08 Microservices, 08 CSDL WAL Độc Lập & Event Bus | **114** | 0 | 114 |
| `11_CHROME_RESPONSIVE` | Bot 11 • Chrome Headless Responsive (21 trang × 3 màn hình × 5 chỉ tiêu) | **315** | 0 | 315 |
| `12_CHROME_INTERACTIVE_E2E` | Bot 12 • Chrome Interactive E2E (Bấm nút, F5, SSO, Shipper, Admin Bot) | **22** | 0 | 22 |
| **TỔNG CỘNG** | **12 Bot Kiểm Thử Trung Thực Toàn Diện** | **1,592** | **0** | **1,592** |

## 2. Chi Tiết 15 Kịch Bản End-to-End API, .BAT & Bảo Mật

| # | Kịch Bản Kiểm Thử | Kết Quả | Chi Tiết Thực Đo |
|---:|---|---|---|
| 1 | Built-in 13-Bot QA Squad 1,200+ Detailed Test Cases (/api/settings/qa-bot-audit) | **PASS** | `status=200, bots=13, passed=1255/1255, issues=0, ms=24734.6` |
| 2 | Reverse Auction (RFQ & Dutch) Removed | **PASS** | `rfq=410, dutch=410, std_auctions=3, dutch_len=0` |
| 3 | Visual / Image Search API | **PASS** | `cat=gpu, color=Xanh lá NVIDIA / Lục bảo, matched=12` |
| 4 | 5 Icon Packs & Per-Slot Switch (Default vs Custom) | **PASS** | `set=set_1, custom_served=True, default_pack_served=True, toggled_back=True` |
| 5 | Strict RBAC Enforcement (Guest=401, Buyer=403, Admin=200) | **PASS** | `guest_fin=401, buyer_fin=403, buyer_reset=403, admin_fin=200` |
| 6 | Admin Finance Policy & Robin Hood Voucher Issuance | **PASS** | `bad_sum=400, update=200, issue_voucher=200` |
| 7 | Chat Persistence & Zero-Leak Isolation Across Users | **PASS** | `guest=401, b2_read_b1=403, b2_send_b1=403, b1_saved=True, b2_leaked=False` |
| 8 | Mobile WebApp OTP Send & Verify (+20.000 Xu) | **PASS** | `send=200, code_len=6, verify=200, bonus=20000` |
| 9 | WebApp -> Web Portal Signed SSO Handoff | **PASS** | `ticket=200, exchange=200, synced_uid=565` |
| 10 | Venv .bat Real cmd.exe & Live Flask Launch (RUN_NEXORA_WEB.bat) | **PASS** | `crlf=True, ascii=True, live=True (HTTP 200 on port 18099 via RUN_NEXORA_WEB.bat)` |
| 11 | Strict OTP Forgot Password (No 888888 Backdoor + Single-Use) | **PASS** | `send=200, bd1=400, bd2=400, reset=200, reuse=400, new_login=200` |
| 12 | Dual-Shipper (Shop Fleet + 4-Tier Partner) & Cargo Mandatory Enforcement | **PASS** | `heavy_mode=mandatory, std_mode=suggested, bad_chk=400, ok_chk=200, t1_blocked=N/A, t4_pod=200` |
| 13 | AI Completeness (Store Chat Auto-Reply + PC Builder AI) | **PASS** | `store_chat_ai=True, pc_bottleneck=0.8%` |
| 14 | Seller / IDOR / Arbitration RBAC Hardening | **PASS** | `sel_guest=401, sel_buyer=403, ord_spoof=403, idor=403, arb_buyer=403` |
| 15 | Admin Ecosystem Bot (RBAC + ON/OFF + Run Tick + Safe Purge) | **PASS** | `g=401, b=403, tick_stats={'active_journeys': 1, 'bot_buyers': 2, 'bot_orders': 2, 'bot_products': 1, 'bot_sellers': 1, 'cancelled_orders': 0, 'completed_journeys': 0, 'completed_orders': 0, 'in_transit_orders': 2, 'live_events_last_60s': 7.0, 'log_count': 18, 'open_disputes': 2, 'resolved_disputes': 3, 'total_reviews': 1, 'trade_in_count': 10, 'warranties_minted': 96}, after_purge={'active_journeys': 0, 'bot_buyers': 0, 'bot_orders': 0, 'bot_products': 0, 'bot_sellers': 0, 'cancelled_orders': 0, 'completed_journeys': 0, 'completed_orders': 0, 'in_transit_orders': 0, 'live_events_last_60s': 0.0, 'log_count': 0, 'open_disputes': 1, 'resolved_disputes': 3, 'total_reviews': 1, 'trade_in_count': 10, 'warranties_minted': 96}` |
| 16 | V20.7 Remaining RBAC Leaks Closed + Trade-In Anti-IDOR + Shop Code + Max 500 Users | **PASS** | `rbac_clean=True([]), tradein_ok=True, shop_code=NXS-0032, cap500=500/150` |
| 17 | V20.8 Auction Bot Sync + Anti-Spam/Rate-Limit/Anti-Exploit Defense | **PASS** | `ledger_ok=True, bot_bid=11->12, chk_403=403, ref_401=401, auc_401=401, top=400/400, qty=400, xss=400, spam429=429, shield=401/403/200` |
| 18 | V20.9 Real VN Clock + Dynamic Live Price Tracker + Admin-Only Demo RBAC + Diverse Bot & Full-Site Pulse | **PASS** | `clock_real=True(h=1/1), today=2026-11-26(ok=True), admin_flag=True, demo_rbac=True, diverse=True(rev=2,can=0,disp=1/4), pulse=True` |

## 3. Chi Tiết 10 Kịch Bản Tương Tác Trình Duyệt Thật (Chrome CDP E2E)

| # | Luồng Tương Tác Trình Duyệt | Kết Quả | Kết Quả Đo Thực Tế |
|---:|---|---|---|
| 1 | Header Color Tone Switcher | **PASS** | `data-nv-skin=cyberpunk_neon` |
| 2 | V19.7 Header Non-Overlap & Compact Circular Cat FAB + Refined Tucked Cat | **PASS** | `{'hdrBot': 126, 'firstTop': 135, 'gapPx': 9, 'noOverlap': True, 'fabW': 58, 'fabH': 58, 'fabCompact': True, 'fabSvg': True, 'noDupWarrantyBtn': True, 'catTuckedState': 'TUCKED_BEHIND_CHAT'}` |
| 3 | V19.7 Visual Image Search (Default Drag-Drop + Camera Tab + Results) | **PASS** | `{'defaultDropVisible': True, 'camVisible': True, 'cards': 12}` |
| 4 | Cat AI Commands (Style + Font Size + Icon Pack) | **PASS** | `{'skin1': 'matcha_zen_light', 'font1': 'large', 'icon1': 'set_1'}` |
| 5 | Fast Pixel Color Reader & Alt+/ Accessibility Hotkey | **PASS** | `{'visible': True, 'colorTxt': 'Xanh cổ vịt đậm', 'metaTxt': '#059669 • RGB(5,150,105) • Vùng Giao Diện', 'hkModal': True}` |
| 6 | Settings 5 Icon Packs & 14 Per-Slot Toggle Switches | **PASS** | `{'cnt': 14, 'packs': 5, 'checkedAfter': True}` |
| 7 | Chat Persists on F5 Reload & Zero-Leak After Logout | **PASS** | `persisted_on_reload=True, leaked_after_logout=False` |
| 8 | V19.7 Warranty Page (Header/Footer Sync + Guest Zero-Leak + No Hash Clip + Friendly Copy) | **PASS** | `{'hasHdr': True, 'hasFtr': True, 'noOverlap': True, 'leakedSerialsToGuest': False, 'hasDevJargon': False, 'ownerMasked': True, 'hashNotClipped': True, 'noB2bText': True, 'ownerTxt': 'Khách hàng chính hãng (Đã ẩn để bảo mật)'}` |
| 9 | Mobile WebApp OTP Send & In-App Web Gateway SSO Login Sync | **PASS** | `{'otpBannerOk': True, 'otpCodeLen': 6, 'webLoggedInUsername': 'qa_buyer_b_1795631198'}` |
| 10 | Checkout Cargo-Class & Dual-Shipper Picker UI (Zero Hardcoded Demo PII) | **PASS** | `{'hasCard': True, 'badge': '📦 Hàng Tiêu Chuẩn (< 5kg)', 'enf': '💡 GỢI Ý: GỢI Ý CHỌN SHIPPER', 'optCards': 5, 'noHardcodedName': True}` |
| 11 | Shipper Portal 4-Tier Operations UI | **PASS** | `{'prof': 'Điều Phối Tổng (Quản Trị Viên Nexora)', 'rulesCnt': 4, 'rowsCnt': 29}` |
| 12 | Admin Ecosystem Bot UI + Shipper Tier Matrix | **PASS** | `{'hasBotSec': True, 'hasShipSec': True, 'shipRows': 5, 'ticksAfter': 1}` |
| 13 | Admin Center 8-Microservices Topology Table & Live Event Bus Ping UI | **PASS** | `{'msRows': 8, 'evMsgOk': True}` |
| 14 | Admin 24/7 Real-Time Supply-Demand Simulator (Start -> Live Stream -> Stop -> Resume) | **PASS** | `{'ticks1': 2, 'sdRows': 9, 'stoppedOk': True, 'resumedOk': True}` |
| 15 | Admin 24-Hour Live Curve Bars (24h), Max 500 Users & Multi-Step Behavior Chains | **PASS** | `{'bars24': 24, 'maxBuyAttr': 500, 'jRows': 1, 'personaCnt': 6, 'bhKeys': 12, 'jCount': 1}` |
| 16 | V20.7 Prominent Customer Trade-In AI Center & Storefront Shop Code Badge | **PASS** | `tradein={'hasCustPane': True, 'hasHdrLink': True, 'hasValuationPrice': True, 'hasEscrowBtn': True}, store={'shopCodeTxt': '🏷️ Mã Gian Hàng: NXS-0001'}` |
| 17 | V20.8 Header Top-Row Tracking + Tucked Shipper & Zero Auction Ledger Desync | **PASS** | `{'trkInTop': True, 'shipperInMain': False, 'shipperInDropdown': True, 'auctionCards': 3, 'desyncedCards': 0}` |
| 18 | V20.9 Price Tracker Real-Time Polish + Admin-Only Demo Visibility + Home Live Pulse | **PASS** | `adm_mt={'adminTopVisible': True, 'adminWatchVisible': True, 'hasNividaTypo': False, 'hasUpdatedVn': True}, pulse={'pulseVisible': True, 'items': 4}, guest_mt={'guestTopHidden': True, 'guestWatchHidden': True}, guest_trk_hidden=True, guest_mg_hidden=True` |
| 19 | Cat Centered Behind FAB, Zero Close-Btn Overlap & 16-Theme Dropdown Contained Scroll | **PASS** | `{'overlapsClose': False, 'hitIsClose': True, 'closedNow': True, 'catBehindFab': True, 'catCenterDiff': 0, 'themeDropdownClean': True, 'themeDebug': {'menuBottom': 408, 'footBottom': 401, 'menuRight': 1314, 'winW': 1440, 'winH': 900, 'scrollOvY': 'auto', 'scrollH': 532, 'clientH': 298}}` |
| 20 | Product Detail Page Excludes Market Price Chart & Technical Tags | **PASS** | `{'hasChartCanvas': False, 'hasChartHeading': False, 'hasRawFeatTag': False}` |
| 21 | Waybill Invoice Prints Cleanly on Exactly 1 Single PDF Page (Zero Split, Zero RFQ Text) | **PASS** | `pdf_pages=1, hasWaybill=True, hasLegacyRfq=False` |
| 22 | Standalone Microservice Process Boot & Dedicated WAL DB Health (:18106) | **PASS** | `db=06_warranty_aftersales.db, tables=3` |
