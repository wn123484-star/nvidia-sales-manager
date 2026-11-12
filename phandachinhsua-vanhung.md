# Phần đã chỉnh sửa

## 1. Sửa chữ chuỗi điểm danh bị chồng

- Bỏ lớp cỡ chữ Bootstrap xung đột ở phần hiển thị chuỗi điểm danh.
- Thêm kiểu hiển thị riêng để cố định chiều cao dòng và tránh chữ chồng lên nhau.
- Tệp: `services/minigame/minigame.html`, `services/minigame/minigame.css`.

## 2. Sửa giới hạn điểm danh một lần mỗi ngày

- Loại bỏ chế độ giả lập ngày tiếp theo khỏi API và giao diện; chỉ mốc của ngày hiện tại mới có thể bấm nhận.
- Không cho phép cờ `force_next_day` hoặc `simulate_next_day` bỏ qua kiểm tra đã điểm danh.
- Dùng khóa giao dịch SQLite để các yêu cầu đồng thời không cùng nhận thưởng.
- Khi đặt lại chuỗi, giữ nguyên ngày điểm danh gần nhất để không thể nhận thêm thưởng trong cùng ngày.
- Áp dụng khóa giao dịch và xử lý kiểm tra đã điểm danh cho cả hai API điểm danh.
- Tệp: `app.py`, `services/minigame/api.py`, `core/main.js`.

## 3. Thêm phần thưởng giảm giá theo sản phẩm trong giỏ hàng

- Mỗi lần thêm sản phẩm vào giỏ, hỏi người dùng có muốn chọn sản phẩm đó làm sản phẩm được giảm giá hay không.
- Khi chọn “Có”, lưu sản phẩm theo tài khoản; phần thưởng vòng quay và điểm danh chuyển thành voucher giảm từ 10.000đ đến 100.000đ, chỉ áp dụng cho sản phẩm đã chọn. Khi chọn “Không”, các phần thưởng mới tiếp tục là Xu.
- Tạo mã voucher riêng cho từng lần nhận thưởng, gắn mã với tài khoản và sản phẩm; voucher đã cấp vẫn giữ nguyên kể cả khi người dùng đổi lựa chọn cho các phần thưởng tiếp theo.
- Kiểm tra phía máy chủ quyền sở hữu, trạng thái sử dụng, sản phẩm mục tiêu và dữ liệu giỏ hàng khi xác thực voucher và thanh toán; không dùng giá sản phẩm do trình duyệt gửi để tính giảm giá.
- Đồng bộ ID tài khoản mặc định giữa điểm danh, vòng quay và thanh toán để voucher được cấp và đổi cùng một tài khoản.
- Tệp: `services/discount_rewards.py`, `app.py`, `services/minigame/api.py`, `services/minigame/minigame.js`, `core/main.js`, `services/product/product-detail.js`, `services/vouchers_deals/api.py`, `services/cart_checkout/checkout.js`, `services/settings/api.py`.

## Kiểm tra

- Biên dịch cú pháp Python cho `app.py` và `services/minigame/api.py`: đạt.
- Kiểm thử API với cơ sở dữ liệu tạm: yêu cầu lặp lại, cờ giả lập, đặt lại chuỗi và gọi API thay thế không cấp thưởng lần hai trong ngày.
- Kiểm thử hai yêu cầu đồng thời qua hai API: chỉ một yêu cầu nhận thưởng.
- Chưa kiểm tra cú pháp JavaScript bằng Node.js vì môi trường hiện tại không cài Node.js.
- Với phần thưởng giảm giá: biên dịch cú pháp Python cho các tệp backend đã đổi và kiểm thử API voucher trên SQLite tạm; xác nhận chỉ giảm cho đúng sản phẩm, chặn sai tài khoản/sản phẩm, giỏ hàng sai định dạng và voucher bị vô hiệu hóa.
- Chưa kiểm tra cú pháp JavaScript của các thay đổi phần thưởng giảm giá bằng Node.js vì môi trường hiện tại không cài Node.js.
