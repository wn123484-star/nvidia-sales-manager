# Tích hợp bộ nút và icon — 09/11/2026

Bộ nút đề xuất 01 đã được người dùng duyệt và ghép vào giao diện hiện có của dự án.

Chạy ứng dụng như trước: `pip install -r requirements.txt`, sau đó `python app.py`; mở `http://127.0.0.1:8000/`.

## Phần được cập nhật

- `core/buttons.css`: bộ nút đã duyệt, với tiền tố `nv-`.
- `core/ui.css`: nối bộ nút với các biến thể Bootstrap hiện có, đồng bộ sáng/tối, khoảng cách, focus, các menu và cách xuống dòng trên màn hình nhỏ.
- `core/ui.js`: helper icon, label an toàn, loading/khôi phục nội dung nút và màu chữ tương phản cho theme tùy chỉnh.
- `assets/icons/ui-icons.svg`: sprite vector dùng chung; 46 icon gốc và 5 icon bổ sung cho các chức năng có trong ứng dụng.
- Các trang trong `services/`, header/footer và công cụ điều khoản độc lập đều tải CSS dùng chung. Nút tạo bởi JavaScript cũng sử dụng bộ mới.
- `core/main.js`: giữ nhãn giỏ hàng cho trình đọc màn hình và dùng helper icon cho trạng thái chat/theme.

Các ID, form và event handler cũ được giữ để các thao tác tiếp tục gọi logic hiện có. Các file backend Python và schema SQL được đối chiếu với bản sao lưu, không thay đổi. Những cập nhật người bán đã có sẵn trước lúc ghép UI được giữ lại.

## Khi bổ sung nút

```html
<button class="btn btn-nvidia nv-btn" type="button">
  <svg class="nv-icon" aria-hidden="true" focusable="false">
    <use href="/assets/icons/ui-icons.svg#i-save"></use>
  </svg>
  Lưu thay đổi
</button>
```

Nút chỉ có icon cần `aria-label`. Nút thông thường cao tối thiểu 44px; `btn-sm` 36px và `btn-lg` 52px. Dùng `nvSetBusy(button, true)` rồi `nvSetBusy(button, false)` trong `finally` khi cần trạng thái đang xử lý; helper khôi phục cả icon và trạng thái disabled ban đầu.

## Kiểm tra đã thực hiện

Nhánh `icon_update` được ghép trên `main` tại commit `8c67a15` và kiểm tra lại ngày 10/11/2026. Các chức năng seller có trên `main`, gồm sửa ảnh sản phẩm, in biên lai và thông báo shipper, được giữ nguyên; nút biên lai và shipper cũng dùng sprite icon chung.

Đã chạy Chromium trên 17 trang, kiểm tra sáng/tối ở 390px và 1440px: không có lỗi JavaScript và không tràn ngang. Đã thử đăng nhập, thêm giỏ hàng và đặt một đơn COD qua API thật trên bản sao cơ sở dữ liệu riêng. Đã kiểm tra loading/khôi phục nhãn, focus bàn phím và tên truy cập của nút chỉ có icon. Việc kiểm tra không gửi email hay gọi Groq AI.

Ứng dụng được kiểm tra trong phiên làm việc dùng cơ sở dữ liệu thử nằm ngoài source. `python app.py` vẫn dùng cấu hình và dữ liệu gốc như trước.
