# Nvidia – Đăng ký và đăng nhập

Website khởi đầu, HTML/CSS/JavaScript và máy chủ Python dùng SQLite. Python chỉ dùng thư viện chuẩn, không cần cài package bổ sung. Yêu cầu Python 3.10 trở lên.

## Sprint 1 – Mốc 1 đến Mốc 5: giao diện, tài khoản và Live Server

```text
public/
  index.html
  login.html        (đăng nhập bằng username hoặc Gmail)
  register.html     (đăng ký và xác minh Gmail tại #verify)
  account.html      (thông tin tài khoản và đăng xuất)
  product-detail.html (chi tiết sản phẩm theo tham số ?id=...)
  components/
    header.html     (logo, tìm kiếm, điều hướng và nút tài khoản/mua sắm)
    footer.html     (Footer, nút chat/lên đầu trang và hộp thông báo nâng cấp)
  css/
    global.css      (kiểu dùng chung, Header/Footer, điều hướng, hộp thông báo)
    home.css        (banner, danh mục, sản phẩm và các phần của trang chủ)
    auth.css        (form đăng nhập/đăng ký/xác minh và thẻ tài khoản)
    product.css     (bố cục trang chi tiết sản phẩm)
  js/
    main.js         (fetch Header/Footer, API dùng chung, điều hướng, hộp thông báo)
    home.js         (mảng sản phẩm dùng chung và render trang chủ)
    product-detail.js (chọn và hiển thị sản phẩm theo liên kết)
    auth.js         (validate mật khẩu, hiện mật khẩu, đăng ký/xác minh/đăng nhập)
  assets/
```

JavaScript dùng ES modules (`import`/`export`) thuần, không cần framework hoặc bước build. Mỗi trang tải `global.css` và CSS riêng (`home.css` hoặc `auth.css`). `main.js` dùng `fetch()` để nhúng Header/Footer vào các vùng `site-header`/`site-footer`; các module chờ `layoutReady` trước khi gắn sự kiện. Nếu không tải được component, trang hiện lỗi và giữ vùng tương tác ở trạng thái chờ, tránh gửi form khi JavaScript chưa sẵn sàng.

Mốc 1 đã tách CSS/JS; Mốc 2 đã tách các trang HTML và bố cục dùng chung. Các liên kết Đăng nhập/Đăng ký/Trang chủ chuyển sang file HTML tương ứng. Link cũ `/#login`, `/#register`, `/#verify`, `/#account` vẫn chuyển đến trang mới. Bước xác minh nằm trong `register.html#verify`; tải lại bước này giữ địa chỉ Gmail đang xác minh trong `sessionStorage`. Thông báo thành công được chuyển sang trang kế tiếp; mật khẩu không được lưu trong bộ nhớ này.

Mốc 3 đã thêm hiệu ứng nổi lên cho thẻ sản phẩm khi hover hoặc focus bằng bàn phím. Khi bật giảm chuyển động trong hệ điều hành, hiệu ứng di chuyển được tắt. Bấm ảnh hoặc tên ở Flash sale, Gợi ý hôm nay và Sản phẩm bán chạy mở `product-detail.html?id=...`, ví dụ `product-detail.html?id=headphones`. Trang chi tiết dùng cùng danh sách sản phẩm trong `home.js`, hiển thị ảnh, giá, đánh giá, số đã bán và mô tả minh họa. Link trực tiếp và tải lại trang đều giữ đúng sản phẩm; mã thiếu/sai hiện thông báo kèm link về trang chủ.

Mốc 4 đã bổ sung nút **Quên mật khẩu** trên trang đăng nhập; nút mở thông báo **Đang nâng cấp tính năng**, chưa gửi email đặt lại mật khẩu. Các form đăng nhập/đăng ký/xác minh hiện `alert()` khi bỏ trống trường bắt buộc; đăng ký cũng cảnh báo khi mật khẩu yếu hoặc nhập lại không khớp. Mỗi lần gửi chỉ hiện một cảnh báo, đưa focus về trường cần sửa và không gửi yêu cầu API khi thông tin không hợp lệ. Quy định Gmail, username, độ dài và mã 6 số vẫn được kiểm tra bằng các ràng buộc HTML. Thông báo lỗi nằm trong thẻ form để dễ nhìn thấy.

Khi máy chủ xác nhận đăng nhập thành công, trang hiện `alert()` thành công rồi chuyển về `index.html`. Sai thông tin đăng nhập hiện lỗi tại form và giữ người dùng ở trang đăng nhập. Không có chế độ đăng nhập giả trong Mốc 4.

Mốc 5 đã kết nối Live Server với máy chủ tài khoản qua proxy `/api`. Đăng ký, xác minh Gmail, đăng nhập username/Gmail và cookie phiên vẫn dùng Python/SQLite, kể cả khi chuyển sang trang sản phẩm. Trang tài khoản yêu cầu đăng nhập; người đã đăng nhập mở trang đăng nhập/đăng ký sẽ được chuyển về trang tài khoản. Nếu máy chủ tài khoản chưa chạy, giao diện hướng dẫn mở `server.bat`; lỗi Gmail do máy chủ trả về vẫn giữ nguyên nội dung để dễ xử lý.

Giỏ hàng được lưu riêng theo từng tài khoản trong `data/accounts.sqlite3`, tự đồng bộ khi thêm/xóa sản phẩm và được khôi phục khi đăng nhập lại, kể cả sau khi đăng xuất hoặc khởi động lại máy chủ.

Component Header/Footer có khung `<body>` riêng để Live Server chèn mã reload ở cuối file, tránh chèn vào từng SVG và làm cắt nội dung phản hồi. `main.js` lấy nội dung body bằng `DOMParser`, bỏ script trong component rồi nhúng bố cục. Script reload của trang chính vẫn hoạt động bình thường.

## Chạy website

### VS Code + Live Server (Mốc 5)

1. Trong VS Code, chọn **File → Open Folder** và mở toàn bộ thư mục `CONG_NGHE_PM` (thư mục có `app.py`, `public` và `.vscode`).
2. Mở `server.bat` và giữ cửa sổ máy chủ chạy. Hoặc trong VS Code nhấn **Ctrl+Shift+P → Tasks: Run Task → Nvidia: chạy máy chủ tài khoản (8002)**; giữ terminal đó mở.
3. Mở `public/index.html`, nhấp phải và chọn **Open with Live Server** hoặc nhấn **Go Live** ở thanh trạng thái.
4. Dùng **http://127.0.0.1:5500/index.html** để kiểm thử. Khi lưu HTML/CSS/JS, Live Server cập nhật giao diện. Dùng nhất quán địa chỉ này để giữ cookie của lần đăng nhập.

Cài extension **Live Server – Ritwick Dey** (`ritwickdey.LiveServer`) từ tab Extensions; `.vscode/extensions.json` có sẵn đề xuất extension này. Cấu hình trong `.vscode/settings.json` đặt root là `public`, cổng 5500 và chuyển `/api` tới `http://127.0.0.1:8002/api`, theo [tài liệu cấu hình Live Server](https://github.com/ritwickdey/vscode-live-server/blob/master/docs/settings.md). `.vscode/tasks.json` cung cấp task chạy Python.

Live Server phục vụ giao diện; máy chủ Python xử lý email xác minh, mật khẩu và database. Cả hai cần chạy khi kiểm thử đăng ký/đăng nhập. Không cần đổi `config.json` hoặc tạo database riêng cho Live Server. Thư mục `public` là nơi phục vụ file nên `config.json`, `data/` và mã máy chủ nằm ngoài root này.

Giữ cổng Live Server là **5500**, vì máy chủ chỉ cho phép các nguồn phát triển `http://127.0.0.1:5500` và `http://localhost:5500`. Nếu chạy Python ở cổng khác, cập nhật `proxyUri` trong `.vscode/settings.json` cho khớp. Khi dùng `tunel.bat` để gửi cho bạn bè, tiếp tục chia sẻ máy chủ Python (mặc định cổng 8002), không dùng cổng 5500.

### Mở nhanh bằng file BAT

1. Mở `server.bat` bằng nhấp đúp. Website mặc định: **http://localhost:8002**. Giữ cửa sổ này mở.
2. Mở `tunel.bat` bằng nhấp đúp để tạo link HTTPS kiểm thử. Script tự nhận link `https://…trycloudflare.com`, hiển thị riêng bằng màu nổi bật và sao chép vào clipboard; nhấn Ctrl+V để gửi cho bạn bè.
3. Giữ cả hai cửa sổ mở; nhấn Ctrl+C trong cửa sổ tunnel để ngừng chia sẻ. Link thay đổi mỗi lần mở tunnel. Máy của bạn phải có Internet.

Nếu có Windows Terminal (`wt.exe`), `tunel.bat` tự mở trong Terminal để bạn giữ Ctrl và click link mở trình duyệt. Nếu chạy bằng CMD truyền thống, có thể dán link đã sao chép vào trình duyệt. Windows Terminal cần bật nhận diện URL (mặc định đã bật): https://learn.microsoft.com/en-us/windows/terminal/customize-settings/interaction.

Nếu có máy chủ cũ đang chạy trên cổng 8002, đóng cửa sổ đó (Ctrl+C) trước khi mở `server.bat`. Script sẽ báo rõ nếu cổng đang dùng bản cũ. Hoặc dùng cổng riêng: `server.bat 8003`, sau đó `tunel.bat 8003`.

Để dùng tunnel, cài `cloudflared` bằng `winget install --id Cloudflare.cloudflared --exact`, hoặc tải từ trang chính thức và đặt `cloudflared.exe` cạnh `tunel.bat`. Script không tự tải hoặc cài chương trình.

Cloudflare Quick Tunnel dùng cho kiểm thử; ai có link đều có thể truy cập. Chỉ gửi link cho bạn bè, giữ `config.json` và database trên máy của bạn. Đăng ký qua link vẫn gửi mã Gmail và đăng nhập dùng cookie Secure trên HTTPS. Hướng dẫn Cloudflare: https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/.

Mở PowerShell tại thư mục dự án:

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

Truy cập http://localhost:8002. Giữ cửa sổ máy chủ mở trong khi sử dụng. Không mở trực tiếp file HTML. Nhấn Ctrl+C để dừng.

Chỉ chạy một máy chủ trên mỗi cổng. Nếu cổng 8000 đang được sử dụng, có thể chạy ở cổng khác:

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1 -Port 8003
```

Khi đó truy cập http://localhost:8003. Thông báo `WinError 10048` nghĩa là cổng đã có máy chủ, cần dừng bản trước hoặc đổi cổng. Chạy từ PowerShell thông thường để tiến trình có quyền kết nối Internet gửi Gmail.

## Cấu hình Gmail gửi mã xác minh

1. Dùng Gmail của bạn làm tài khoản gửi thư; bật xác minh hai bước trong tài khoản Google.
2. Tạo **Mật khẩu ứng dụng** tại https://myaccount.google.com/apppasswords. Nếu Google không cho phép tùy chọn này, cần tài khoản có hỗ trợ hoặc chuyển sang dịch vụ gửi email khác.
3. Sao chép `config.example.json` thành `config.json` trong cùng thư mục.
4. Điền địa chỉ Gmail gửi thư vào `gmail`, và mật khẩu ứng dụng vào `app_password`. Không dùng mật khẩu đăng nhập Google thông thường. Không gửi file này cho người khác hoặc đưa lên Git.

```json
{
  "gmail": "gmail-gui-thu@gmail.com",
  "app_password": "mat-khau-ung-dung-google"
}
```

Có thể dùng biến môi trường SMTP_USER và SMTP_PASSWORD thay cho file. Kết nối SMTP qua TLS tới smtp.gmail.com:465. Thông tin chính thức: https://support.google.com/mail/answer/185833 và https://developers.google.com/workspace/gmail/imap/imap-smtp.

Website chưa cấu hình Gmail vẫn mở được; đăng ký sẽ báo cần cấu hình. Không có chế độ giả xác minh hoặc hiển thị mã trên trình duyệt. Chưa kiểm tra gửi email thật khi chưa có cấu hình.

## Sử dụng

- Mở website sẽ thấy trang chủ theo mẫu xanh lá/navy, có logo, điều hướng, danh mục, banner, tìm kiếm, giỏ hàng và sản phẩm minh họa. Nút **Đăng nhập / Đăng ký** ở góc trên bên phải mở biểu mẫu; nhấn logo hoặc **Trang chủ** để quay lại.
- Thanh tài khoản trên trang chủ hiển thị họ tên, username và Gmail sau khi đăng nhập. Bấm **Xem tài khoản** để mở thông tin chi tiết và đăng xuất; phiên vẫn được giữ khi tải lại trang.
- Bấm ảnh hoặc tên sản phẩm để xem trang chi tiết; giá, đánh giá và số đã bán khớp với trang chủ.
- Nút **Thêm vào giỏ** trên thẻ sản phẩm và trang chi tiết thêm sản phẩm ngay vào giỏ; số lượng được lưu trên trình duyệt, cộng dồn khi thêm cùng sản phẩm và giữ lại khi tải lại trang. Bấm biểu tượng giỏ hàng để xem hoặc xóa sản phẩm trong giỏ. Tìm kiếm, menu, danh mục, yêu thích và nhận tin vẫn mở hộp thông báo **Đang nâng cấp tính năng**. Nút **Tài khoản** cũng mở hộp này và hiển thị thông tin người đang đăng nhập.
- Giỏ hàng có bốn phương thức thanh toán: ví, chuyển khoản, QR và COD. Ví chỉ trừ tiền khi số dư đủ; nếu thiếu, đơn chưa được tạo và cần nhờ quản trị viên nạp ví. Chuyển khoản/QR tạo đơn chờ thanh toán; COD tạo đơn chờ giao. Trạng thái chuyển khoản/QR cần quản trị viên đối soát thủ công, chưa có kết nối webhook ngân hàng.
- Trang **Tài khoản** hiển thị số dư và lịch sử đơn hàng. Trong mục **Quản trị số dư**, nhập khóa quản trị để tải danh sách; chọn người dùng rồi cộng hoặc trừ tiền kèm lý do. Điều chỉnh được ghi vào database. Tài khoản cũ có số dư ban đầu là 0.
- Giá, đánh giá, số đã bán, chương trình ưu đãi và đồng hồ flash sale là dữ liệu minh họa. Ảnh sản phẩm/banner dùng lại từ ảnh tham chiếu của dự án, được hiển thị bằng CSS từ `public/assets/`.
- Đăng ký: họ tên, username, Gmail @gmail.com, mật khẩu từ 8 đến 128 ký tự có đủ chữ hoa, chữ thường, số và ký tự đặc biệt (ví dụ `!`, `@`, `#`), nhập lại mật khẩu. Username có 3–30 ký tự gồm chữ không dấu, số, dấu chấm hoặc gạch dưới, bắt đầu bằng chữ hoặc số và không phân biệt hoa thường. Mỗi username chỉ dùng cho một tài khoản.
- Quy định mật khẩu mới chỉ áp dụng khi đăng ký tài khoản mới. Tài khoản đã tạo trước đó vẫn đăng nhập với mật khẩu hiện tại.
- Có ô **Hiện mật khẩu** ở phần đăng nhập và đăng ký. Ở phần đăng ký, bật ô này sẽ hiện cả mật khẩu và nhập lại mật khẩu. Khi đổi tab hoặc đăng nhập xong, các ô tự trở về chế độ ẩn.
- Nhập mã 6 số được gửi đến Gmail (kiểm tra mục Spam); mã hết hạn sau 10 phút. Có thể gửi lại sau 60 giây. Nhập sai tối đa 5 lần cho mỗi mã.
- Xác minh xong mới được đăng nhập bằng **username hoặc Gmail**. Trang tài khoản hiển thị họ tên, username và Gmail.
- Database cũ tự được bổ sung trường username khi khởi động bản mới. Tài khoản và phiên đăng nhập cũ được giữ lại; tài khoản cũ chưa có username tiếp tục dùng Gmail để đăng nhập.
- Phiên đăng nhập dùng cookie HttpOnly, tồn tại 30 ngày; F5 và khởi động lại máy chủ vẫn giữ phiên. Đăng xuất xóa phiên.
- Tài khoản và phiên lưu tại `data/accounts.sqlite3`. Đừng xóa file này nếu muốn giữ tài khoản. Mật khẩu được băm bằng scrypt, không lưu dạng đọc được.
- Kho Git không chứa database hoặc tài khoản. Khi chạy lần đầu, máy chủ tự tạo `data/accounts.sqlite3` rỗng; những lần khởi động sau giữ nguyên tài khoản đã đăng ký. `config.json`, database, log, file ZIP, cache và ảnh mockup ngoài thư mục `public/assets/` được loại khỏi Git bằng `.gitignore`.

### Cấu hình quản trị ví và thanh toán

Đặt khóa quản trị trước khi chạy máy chủ. Khóa chỉ được lưu trong biến môi trường của tiến trình máy chủ, không đặt trong JavaScript hoặc `config.json`:

```powershell
$env:NVIDIA_ADMIN_KEY = 'thay-bang-khoa-bi-mat-dai'
$env:NVIDIA_BANK_ID = '970415'
$env:NVIDIA_BANK_ACCOUNT = '0123456789'
$env:NVIDIA_BANK_NAME = 'Tên ngân hàng'
powershell -ExecutionPolicy Bypass -File .\start.ps1 -Port 8002
```

`NVIDIA_ADMIN_KEY` là bắt buộc để dùng chức năng quản trị. Thông tin ngân hàng dùng để tạo QR VietQR; nếu chưa khai báo, chuyển khoản/QR vẫn tạo đơn chờ nhưng trang sẽ báo chưa có thông tin thanh toán. Không chia sẻ khóa quản trị. Chỉ dùng thông tin tài khoản ngân hàng do cửa hàng kiểm soát.

## Kiểm tra

```powershell
python -m unittest -v
```

Tests dùng database tạm và bộ nhận email trong bộ nhớ, không gửi email thật. Kiểm tra đăng ký, mã sai/hết hạn, chặn tài khoản chưa xác minh, sai mật khẩu, trùng Gmail, lưu phiên sau khởi động lại, đăng xuất và lỗi gửi thư.

Máy chủ Python lắng nghe trên 127.0.0.1. Live Server dùng cho kiểm thử trong môi trường phát triển; extension có thể lắng nghe trên các địa chỉ mạng của máy. Trước khi triển khai chính thức cần dùng HTTPS, cấu hình nguồn truy cập và giới hạn yêu cầu phù hợp máy chủ thật. Thanh toán ví kiểm tra giá phía máy chủ; chuyển khoản/QR hiện cần đối soát thủ công.
