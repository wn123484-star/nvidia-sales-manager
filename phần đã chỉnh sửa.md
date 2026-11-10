# Phần đã chỉnh sửa

## Tìm kiếm trang chủ

- Tìm kiếm sản phẩm theo từng từ khóa trong tên, mô tả, danh mục và thương hiệu.
- Không phân biệt chữ hoa/chữ thường Unicode; các ký tự `%` và `_` được tìm như văn bản thường.
- Giữ từ khóa trên thanh tìm kiếm khi kết quả được mở tại trang chủ.
- Hiển thị từ khóa thịnh hành bằng DOM `textContent` thay vì chèn HTML/inline handler, ngăn chuỗi tìm kiếm chứa dấu nháy hoặc thẻ HTML tạo mã ngoài ý muốn.
- Đã đo API cục bộ với 10 sản phẩm: tìm `RTX 5090` có thời gian trung vị 1,43 ms và p95 2,00 ms trong 40 lần gọi (không tính độ trễ mạng); các truy vấn có dấu nháy, `%_`, dấu gạch chéo ngược, thẻ HTML và chuỗi giống SQL injection đều trả HTTP 200.

## Voucher

- Trang chủ chỉ hiển thị voucher chưa hết hạn và còn lượt; trạng thái lưu của người dùng được đồng bộ.
- Danh sách voucher hiển thị trạng thái đang áp dụng, hết hạn hoặc hết lượt.
- API từ chối lưu mã không tồn tại, hết hạn, hết lượt hoặc tài khoản không tồn tại; cập nhật số lượt và lưu mã trong cùng một giao dịch.
- Ví Voucher yêu cầu đăng nhập và chỉ hiển thị voucher còn hạn đã lưu theo đúng tài khoản; trạng thái lưu được giữ riêng trong cơ sở dữ liệu cho từng tài khoản.
- Sau khi lưu voucher còn hiệu lực, trạng thái được giữ lại khi tải lại trang hoặc đăng nhập lại; khách chưa đăng nhập được yêu cầu đăng nhập và quay lại đúng trang Ví. Voucher hết hạn không còn xuất hiện trong Ví.
- Có thể áp dụng voucher đã lưu tại bước thanh toán; máy chủ kiểm tra điều kiện, tính giảm giá theo giá sản phẩm hiện tại và chỉ sử dụng mã một lần.
- Các nút lưu voucher chỉ có thể bấm khi mã còn hợp lệ.

## Tệp mã nguồn

- `database/db_manager.py`
- `services/home/api.py`
- `services/home/home.js`
- `core/main.js`
- `services/vouchers_deals/api.py`
- `services/vouchers_deals/vouchers.js`
- `services/vouchers_deals/vouchers.html`
- `services/auth/auth.js`
- `components/header.html`
- `services/cart_checkout/api.py`
- `services/cart_checkout/checkout.html`
- `services/cart_checkout/checkout.js`
