# Kết quả bàn giao Sprint 6

Ngày: 17/11/2026. Nguồn ban đầu: `nvidia-sales-manager-mainforSprint6.zip`.

Đã hoàn thiện trong phạm vi header, Cài đặt và Mèo AI/trợ năng mà nhóm cung cấp. Bộ nghiệm thu tự động chạy trên bản sao ứng dụng và DB, dùng Chrome headless: **13 kiểm thử đạt, 0 thất bại** trong lần chạy cuối. Log đầy đủ: [acceptance-tests.log](artifacts/sprint6/acceptance-tests.log).

| Hạng mục | Kết quả đã kiểm tra |
|---|---|
| Header ba tầng | Fixed ở top 0 khi cuộn; z-index 2147483000; chỉ một spacer đo chiều cao thực tế |
| Layer dropdown | Tiện Ích và Sàn Giao Dịch vẫn nhận chuột khi phủ lên bộ lọc; bộ lọc z-index 1 |
| Filter/transform trên html/body | Computed styles bằng `none` qua 12 theme |
| Giãn tìm kiếm | Input–micro cách 8 px, dải gợi ý cách input 8 px; cụm người dùng được giãn riêng |
| Màn hình hẹp | Kiểm tra chiều rộng 1440, 1024 và 390 px; không tràn ngang trang |
| Cài đặt | Sáu nút lối tắt ở đầu trang; năm danh mục bên trái; bấm chọn hiện đúng một panel bên phải |
| Widget OTP/khiếu nại | Nằm trong nhóm Bảo mật; không đẩy sáu lối tắt xuống dưới |
| Cỡ chữ | A−/A/A+/A++; preview hợp lệ, control header phóng theo chữ; lưu khi chuyển trang |
| Độ cao header | Bốn chế độ hoạt động, spacer theo chiều cao mới; lựa chọn còn sau tải lại |
| Cất/Gọi Mèo | Nháy đúp cất, bấm nút gọi ra; có trạng thái tai/chỏm đầu lấp ló sau chat |
| Hover hai giây | Chờ đủ hai giây mới báo; rời rồi quay lại cùng mục báo lại; tắt công tắc thì dừng báo |
| Lệnh Mèo | Tìm/gợi ý không thêm giỏ; mua một không nhầm số 4 trong RTX 4070; mua hai thêm đúng hai chiếc của một sản phẩm |
| Hoạt ảnh tìm/tha hàng | Kiểm tra đường lệnh thật có leo/tìm và carrying; giỏ nhận đúng số lượng sau khi hoạt ảnh hoàn tất |

## Thay đổi source

1. `core/main.js`: gom bộ điều khiển header, bỏ spacer trùng, giãn và tổ chức control, sửa vòng hover và vị trí widget Cài đặt.
2. `core/global.css`: bố cục header responsive, khoảng cách, cỡ chữ control, trạng thái danh mục và sidebar Cài đặt.
3. `services/settings/settings.html`: sáu lối tắt dùng nút native, sửa phần preview.
4. `services/settings/settings.js`: mặc định một panel, cập nhật trạng thái danh mục, dùng chung cấu hình font, đồng bộ công tắc hover.
5. `core/cat_widget.js`: tách lệnh chỉ tìm khỏi hoạt ảnh mua/tha hàng; các hàm vẽ, cất/gọi và các hoạt ảnh khác được giữ lại.
6. `ai_engine/cat_assistant_engine.py`: tách ý định tìm/gợi ý/mua và đọc số lượng độc lập với mã sản phẩm.

Diff sáu file: [source-changes.patch](artifacts/sprint6/source-changes.patch). Kiểm thử chạy lại: `python -m unittest discover -s tests -v`. Cài đặt và chạy app xem [README_SPRINT6.md](README_SPRINT6.md).

Kiểm tra cú pháp: 33 file Python và 28 file JavaScript không có lỗi cú pháp. Python 3.14 còn báo một SyntaxWarning về escape trong script build mobile có sẵn; không thay đổi script đó trong phạm vi Sprint 6.

## Ảnh nghiệm thu

- [Header và dropdown desktop](artifacts/sprint6/header-dropdown-desktop.png)
- [Sáu lối tắt và bố cục hai cột](artifacts/sprint6/settings-two-columns.png)
- [Bốn mức chữ và độ cao header](artifacts/sprint6/settings-font-header-controls.png)
- [Màn hình 390 px](artifacts/sprint6/header-mobile-390.png)
- [Mèo cất sau chat](artifacts/sprint6/cat-hidden-behind-chat.png)

Số đo UI: [ui-measurements.json](artifacts/sprint6/ui-measurements.json). DB trong bản source bàn giao giữ nguyên byte so với gói nguồn; dữ liệu thử nghiệm nằm trong thư mục tạm riêng.

Phạm vi xác nhận là các yêu cầu Sprint 6 và các trường hợp ở bộ nghiệm thu. Chưa build lại APK, chưa kiểm thử Safari/Firefox hay chạy kiểm thử tải; các nhận xét xác thực/giao dịch ở báo cáo review toàn hệ thống trước đó nằm ngoài bản sửa này.
