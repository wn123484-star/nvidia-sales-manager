# Tri thức dự án - Nvidia Sales Manager

## 1. Tổng quan dự án
- Dự án là website bán hàng / quản lý bán hàng cho thương hiệu NVIDIA có giao diện hiện đại, theo phong cách xanh navy + trắng.
- Mục tiêu chính: hiển thị sản phẩm, cho phép khách hàng đăng ký/đăng nhập, thêm sản phẩm vào giỏ, xem chi tiết sản phẩm, và hỗ trợ khách hàng qua chatbot FAQ.
- Dự án đang được phát triển theo mô hình web tĩnh + backend Python nhẹ bằng thư viện chuẩn.
- Website có 2 lớp chính:
  - Frontend: HTML/CSS/JavaScript, phục vụ bằng Live Server hoặc file tĩnh.
  - Backend: Python (HTTP server) với SQLite để quản lý tài khoản, phiên đăng nhập và giỏ hàng.

## 2. Công nghệ và kiến trúc
### Frontend
- HTML tách theo từng trang: index, login, register, account, product-detail.
- CSS chia theo chức năng: global.css, home.css, auth.css, product.css.
- JavaScript module dùng ES modules, có các file: main.js, home.js, auth.js, product-detail.js.
- Header/Footer được load bằng fetch và nhúng vào từng trang bằng DOMParser.

### Backend
- Server Python chạy trên 127.0.0.1 với HTTP server riêng.
- Dữ liệu lưu trong SQLite tại: data/accounts.sqlite3.
- Chức năng chính:
  - đăng ký tài khoản
  - xác minh Gmail bằng mã 6 số
  - đăng nhập bằng username hoặc email
  - lưu phiên cookie HttpOnly, SameSite=Lax
  - lưu giỏ hàng theo từng tài khoản
  - hỗ trợ chatbot FAQ trả lời cơ bản

### Cấu hình
- Config của Gmail được lưu trong config.json, mẫu ở config.example.json.
- Có hỗ trợ biến môi trường SMTP_USER và SMTP_PASSWORD.
- Dự án chạy cùng lúc với Live Server ở cổng 5500 và backend ở cổng 8002/8000 tùy cấu hình.

## 3. Ngữ cảnh dự án
- Dự án này là một mini e-commerce website hướng đến thử nghiệm UI/UX và logic flow cho một hệ thống bán hàng chuyên nghiệp.
- Mục tiêu của dự án không phải là build nền tảng e-commerce hoàn chỉnh như Shopify/Adobe Commerce, mà là một hệ thống demo có chức năng rõ ràng và có thể mở rộng.
- Đây là một project học tập + prototype, phù hợp cho:
  - thực hành frontend web
  - backend auth + session
  - database SQLite
  - xử lý form và xác thực dữ liệu
  - tích hợp chatbot hỗ trợ khách hàng đơn giản
- Chữ viết và tên thương hiệu: website theo phong cách hãng công nghệ, mang cảm giác chuyên nghiệp, sạch và tin cậy.
- Mẫu sản phẩm và nội dung hiện đang là dữ liệu minh họa, không phải dữ liệu thực tế từ NVIDIA chính thức.

## 4. Tính năng hiện có
### 4.1. Giao diện và layout
- Header và footer dùng chung cho các trang.
- Trang chủ có banner, danh mục, sản phẩm, khuyến mãi, flash sale.
- Trang chi tiết sản phẩm hiển thị thông tin sản phẩm theo tham số ?id=...
- Các nút nâng cấp feature đang dùng dạng dialog cảnh báo thay vì triển khai thực sự.

### 4.2. Xác thực người dùng
- Đăng ký tài khoản với:
  - họ tên
  - username
  - Gmail @gmail.com
  - mật khẩu đủ mạnh
- Mật khẩu yêu cầu có chữ hoa, chữ thường, số và ký tự đặc biệt.
- Username quy định rõ ràng: chữ số, dấu chấm, gạch dưới, không dấu, không bắt đầu bằng ký tự đặc biệt.
- Email xác minh qua mã 6 chữ số.
- Đăng nhập bằng username hoặc Gmail.
- Tài khoản chưa xác minh không được đăng nhập.
- Session được lưu trong cookie và duy trì qua lần tải lại.

### 4.3. Giỏ hàng
- Thêm/xóa sản phẩm khỏi giỏ hàng.
- Giỏ hàng tách theo từng tài khoản.
- Dữ liệu được lưu trong SQLite.
- Có kiểm tra dữ liệu đầu vào, ngăn dữ liệu lỗi, duplicate và dữ liệu không hợp lệ.

### 4.4. Chatbot hỗ trợ khách hàng
- Có nút chat góc dưới màn hình.
- Hộp chat riêng cho hỗ trợ trực tiếp khách hàng.
- Bot trả lời theo FAQ cơ bản về:
  - thời gian giao hàng
  - đổi trả/hoàn trả
  - đăng nhập/tài khoản
  - mua hàng và thanh toán
  - liên hệ hỗ trợ
- Mỗi tin nhắn đều được xử lý qua api /api/chatbot.
- Chatbot chỉ hoạt động khi người dùng đã đăng nhập.
- Nếu chưa đăng nhập, hệ thống hiện cửa sổ yêu cầu xác thực: “Vui lòng đăng nhập”.
- Khi đăng xuất, lịch sử chat được xóa để tránh hiển thị dữ liệu của người dùng cũ cho tài khoản khác.
- Chatbot hỗ trợ AI thật bằng OpenAI API khi có OPENAI_API_KEY hoặc config.json openai_api_key; nếu không có key hoặc API lỗi, hệ thống sẽ dùng chế độ FAQ fallback để giữ web vẫn hoạt động.

### 4.5. Bảo mật và kiểm tra dữ liệu
- Domain/Origin kiểm tra cẩn thận cho yêu cầu HTTP.
- Cookie chỉ chấp nhận origin hợp lệ.
- Không cho phép truy cập các file nhạy cảm như config.json, database và file private.
- Có giới hạn số lượng request để chống spam / abuse.

## 5. Quy chuẩn phát triển của dự án
- Không phụ thuộc framework lớn như React/Vue/Node khi chưa cần thiết.
- Ưu tiên code đơn giản, dễ đọc, dễ kiểm thử.
- Dùng Python chuẩn và SQLite để giảm độ phức tạp.
- Mỗi tính năng nên được thêm vào đồng thời với test kiểm tra logic cá nhân.
- Khi thêm tính năng mới, phải cập nhật cả tri thức lẫn nhật ký làm việc.

## 6. Định hướng phát triển tiếp theo
- Kết nối AI chatbot mạnh hơn bằng API LLM thật.
- Thêm quản lý đơn hàng, trạng thái đơn hàng, thanh toán nâng cao.
- Thêm tích hợp quản trị admin cho nhân viên bán hàng.
- Thêm lọc sản phẩm, sắp xếp, tìm kiếm nâng cao.
- Thêm analytics và báo cáo bán hàng.
- Cải tiến chatbot thành agent có thể truy xuất sản phẩm, hỏi về tồn kho và hướng dẫn thanh toán.

## 7. Ghi chú quan trọng
- Dự án có file README mô tả nhiều mốc phát triển và hướng dẫn chạy.
- Cấu hình Gmail và database là phần nhạy cảm, cần bảo mật.
- Không vội triển khai công nghệ quá phức tạp nếu chưa có nhu cầu rõ ràng.
- Tính năng mới phải giữ được tính tương thích với UI hiện có và không làm hỏng flow đăng ký / đăng nhập / giỏ hàng.

## 8. Tóm tắt lập trình
- Dự án hiện đã có nền tảng web bán hàng cơ bản, có auth, cart, session, product pages và chatbot FAQ.
- Đây là một project phù hợp để tiếp tục mở rộng theo mô hình e-commerce demo với tính ứng dụng thực tế cao.
- Cập nhật tri thức và nhật ký là bắt buộc để theo dõi tiến độ và tránh mất ngữ cảnh.
