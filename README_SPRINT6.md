# Bàn giao Sprint 6

Bản hoàn thiện dựa trên `nvidia-sales-manager-mainforSprint6.zip`, theo các yêu cầu header ba tầng, trang Cài đặt hai cột và Mèo AI/trợ năng hover hai giây.

## Chạy website cục bộ trên Windows

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python app.py
```

Mở `http://127.0.0.1:8000/services/home/index.html` hoặc `http://127.0.0.1:8000/services/settings/settings.html`. Có thể đặt biến môi trường `PORT` để chọn cổng khác. Không cần API AI để dùng các lệnh tìm/mua, Cất/Gọi Mèo và các tùy chỉnh Sprint 6.

## Những thay đổi trong bản này

- Giữ ba hàng header trong một khối cố định với z-index 2147483000; gỡ hai bộ điều khiển header bị trùng và dùng một spacer tự đo chiều cao.
- Giãn ô tìm kiếm, micro, nút tìm, dải gợi ý và cụm tài khoản; tự xuống hàng theo chiều rộng và theo cỡ chữ.
- Cài đặt có sáu nút lối tắt dùng được bằng bàn phím và chuột, năm danh mục bên trái, một panel tương ứng bên phải. Có nút xem tất cả khi cần.
- Bốn mức cỡ chữ và bốn mức chiều cao header được lưu khi chuyển trang/tải lại; sửa live preview và vị trí sidebar theo chiều cao header thực tế.
- Giữ nháy đúp cất Mèo, nút gọi Mèo, hình tai/đuôi lấp ló và các hoạt ảnh cũ.
- Đồng bộ trạng thái công tắc hover với tính năng thật; giữ chuột hai giây để báo màu, rời rồi quay lại cùng mục vẫn báo được.
- Lệnh chỉ tìm kiếm/gợi ý giữ nguyên giỏ hàng. Lệnh `mua 2 RTX 4070` chọn một sản phẩm phù hợp với số lượng 2; chữ số trong mã sản phẩm không bị hiểu thành số lượng.

## Chạy kiểm thử nghiệm thu

```powershell
.\.venv\Scripts\python -m pip install -r requirements-test.txt
.\.venv\Scripts\python -m playwright install chromium
.\.venv\Scripts\python -m unittest discover -s tests -v
```

Kiểm thử chạy Chrome/Chromium headless cùng Flask trên cổng local tự chọn. Mỗi lần chạy sao chép ứng dụng và DB vào thư mục tạm; các thao tác kiểm thử không ghi vào DB bàn giao. Bộ kiểm thử không gọi dịch vụ email/AI bên ngoài. Nếu chưa cài Chromium của Playwright, bộ kiểm thử có thể dùng Chrome đã cài trên máy.

Kết quả nghiệm thu và ảnh giao diện của bản bàn giao nằm trong `SPRINT6_DELIVERY.md` và `artifacts/sprint6/`.
