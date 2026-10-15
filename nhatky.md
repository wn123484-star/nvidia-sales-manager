# Nhật ký dự án - Nvidia Sales Manager

## 1. Ngày khởi tạo dự án
- Dự án bắt đầu dưới dạng website demo bán hàng thương hiệu NVIDIA.
- Mục tiêu ban đầu: xây dựng một front-end bán hàng đẹp mắt và có cơ chế đăng nhập, xác minh email, giỏ hàng và session.
- Dự án được tổ chức thành các thư mục frontend/public và backend Python.

## 2. Tính năng đã hoàn thành
### Phiên bản sơ khai
- Xây dựng giao diện trang chủ, header, footer, banner và layout chung.
- Tạo các trang riêng cho đăng nhập, đăng ký, tài khoản và chi tiết sản phẩm.
- Tách CSS/JS theo module để dễ quản lý.

### Tài khoản và xác minh
- Thêm chức năng đăng ký tài khoản với email, username, mật khẩu.
- Kiểm tra độ mạnh mật khẩu (chữ hoa, chữ thường, số, ký tự đặc biệt).
- Kiểm tra username theo quy định.
- Thêm xác minh Gmail bằng mã 6 số.
- Cho phép gửi lại mã xác minh sau 60 giây.
- Chống tài khoản chưa xác minh đăng nhập.
- Tạo session cookie và lưu trên browser.

### Giỏ hàng
- Thêm chức năng thêm/xóa sản phẩm trong giỏ hàng.
- Giữ giỏ hàng riêng theo từng tài khoản.
- Lưu giỏ hàng vào SQLite.
- Xử lý dữ liệu không hợp lệ và duplicate item.

### Hỗ trợ khách hàng
- Thêm nút chatbot ở góc dưới màn hình.
- Tạo hộp chat popup.
- Triển khai bot FAQ cho các câu hỏi thường gặp về giao hàng, thanh toán, đổi trả, tài khoản và liên hệ hỗ trợ.
- Thêm endpoint /api/chatbot để xử lý câu hỏi.

## 3. Kết quả đạt được
- Dự án hiện đã có một giao diện demo bán hàng hoàn chỉnh, cơ bản nhưng có tính thực dụng cao.
- Hệ thống đăng nhập và xác thực đã hoạt động ổn định.
- Giỏ hàng được lưu theo quyền của từng người dùng.
- Chatbot FAQ đã giúp nâng nhận diện năng lực hỗ trợ khách hàng.
- Các chức năng chính đã được kiểm thử bằng unit test, đảm bảo không làm ảnh hưởng đến login, cart, session và validation.

## 4. Lưu ý kỹ thuật quan trọng
- Không phát triển trực tiếp như app lớn; ưu tiên module đơn giản, dễ bảo trì.
- Live Server dùng cho frontend; backend Python chạy riêng trên cổng xác định.
- Cần cẩn trọng khi thao tác với config.json và database vì là dữ liệu nhạy cảm.
- Bất kỳ tính năng nào thêm mới nên đi kèm test tương ứng.

## 5. Mốc tiếp theo đề xuất
- Tích hợp chatbot AI thật bằng OpenAI hoặc nền tảng tương đương.
- Thêm quản lý đơn hàng và trạng thái giao dịch.
- Thêm admin dashboard cho quản lý sản phẩm và khách hàng.
- Tăng tính tương tác của chatbot với sản phẩm, giá và tồn kho.

## 6. Cập nhật gần đây
- 2026-10-13: thêm chatbot hỗ trợ khách hàng với FAQ cơ bản.
- 2026-10-13: khóa chatbot chỉ cho người đã đăng nhập, nếu chưa đăng nhập hiện thông báo “Vui lòng đăng nhập”.
- 2026-10-13: xóa lịch sử chat khi người dùng đăng xuất để tránh rò rỉ dữ liệu giữa các tài khoản.
- 2026-10-13: tích hợp chatbot AI thật qua OpenAI API khi cấu hình key; nếu API lỗi hoặc không có key, hệ thống tự fallback về FAQ nội bộ.
- 2026-10-13: hoàn thiện tri thức dự án và nhật ký dự án để lưu lại ngữ cảnh và tiến độ.
- 2026-10-13: đã xác nhận chatbot hoạt động qua unit test kiểm tra câu hỏi thường gặp, xác thực đăng nhập bắt buộc và luồng AI khi API key được cấu hình.

## 7. Ghi chú cuối cùng
- Hệ thống hiện đang ở trạng thái suitable demo/prototype nhưng có thể mở rộng mạnh.
- Tri thức dự án và nhật ký phải được cập nhật liên tục khi thêm tính năng mới.
- Mỗi khi thay đổi chức năng, cần ghi rõ mục tiêu, file liên quan và kết quả kiểm thử.
