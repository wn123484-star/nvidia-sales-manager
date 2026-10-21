# NVIDIA Farm phiên bản đầu tiên

Bản chơi thử local độc lập cho ý tưởng nông trại của nhóm. Giữ xanh NVIDIA `#76b900`, header đen, nền `#f8f9fa` và giao diện tiếng Việt. Tiền ví, voucher, đơn hàng và quảng cáo là mô phỏng. Chưa nhận tiền thật, chưa kết nối main.

## Chạy

Trong PowerShell, từ thư mục này:

```powershell
./start.ps1
```

Hoặc Python 3.10 trở lên, không cần cài package:

```powershell
python server.py --port 8016
```

Mở `http://127.0.0.1:8016`. Server chỉ nghe trên máy local. Nhấn Ctrl+C để dừng. Không mở trực tiếp `index.html` vì các thao tác cần API.

## Luật và bảng giá v1

Mỗi tài khoản demo bắt đầu với 250.000 đ ví mô phỏng, 12.500 xu và 6 hạt quà tặng: 2 cà rốt xu, 1 dưa hấu tiền, 1 hướng dương voucher, 1 nho xu, 1 dâu tây voucher. Có 16 ô đất theo lưới isometric 4 × 4; ô 1–7 mở sẵn. Mở thêm bất kỳ ô khóa nào bằng xu: 500, 750, 1.000, 1.250, 1.500, 1.750, 2.000, 2.250, 2.500 xu theo số lần mở, không theo vị trí.

| Cây | Thời gian phát triển | Giá hạt xu | Thưởng xu | Giá hạt tiền | Giá bán nông sản |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dưa hấu | 12 giờ | 900 xu | 1.080 xu | 18.000 đ | 18.540 đ |
| Cà rốt | 2 giờ | 300 xu | 420 xu | 5.000 đ | 5.100 đ |
| Dâu tây | 8 giờ | 650 xu | 810 xu | 12.000 đ | 12.360 đ |
| Hoa hướng dương | 24 giờ | 1.200 xu | 1.440 xu | 13.350 đ | 13.617 đ |
| Nho tím | 48 giờ | 2.000 xu | 2.400 xu | 25.000 đ | 26.000 đ |

Giá bán là **tổng số tiền nhận về**, đã bao gồm khoản mua hạt ban đầu, không phải số tiền lời. Các giá này chỉ để kiểm tra luồng game, không phải kế hoạch lợi nhuận hay cam kết đầu tư thật. Giá thưởng được chốt và lưu khi trồng.

Hạt tiền có chung hạn mức 300 hạt/ngày toàn server cho cả 5 cây; tối đa 16 hạt/tài khoản/ngày. Mỗi lần mua tối đa 16 hạt. Hạn mức reset 00:00 giờ Việt Nam, không bị thay đổi bởi tăng tốc game. Hạt xu không chiếm hạn mức hạt tiền.

| Hạt voucher | Phần thưởng | Nhóm hàng | Đơn tối thiểu | Giảm tối đa |
| --- | --- | --- | ---: | ---: |
| Dưa hấu | Giảm 5% | Màn hình | 500.000 đ | 50.000 đ |
| Cà rốt | Giảm 20.000 đ | Phụ kiện | 200.000 đ | 20.000 đ |
| Dâu tây | Giảm 5% | Tản nhiệt | 300.000 đ | 30.000 đ |
| Hoa hướng dương | Giảm 30.000 đ | Card đồ họa | 1.000.000 đ | 30.000 đ |
| Nho tím | Giảm 7% | Card đồ họa | 2.000.000 đ | 100.000 đ |

Hạt voucher không bán trong cửa hàng. Demo tặng sẵn 2 loại và cho nhận thêm hạt hướng dương qua nhiệm vụ đơn hàng. Cửa hàng hiển thị đủ 5 loại để thấy khung mở rộng; quy tắc tặng từng loại theo đơn hàng main sẽ nối sau. Voucher được cấp ngay khi thu hoạch, hạn 30 ngày tính theo thời gian thật. Chưa có chức năng áp dụng voucher vào checkout.

## Vòng đời cây

**Kéo gieo hàng loạt từ vòng hạt:** bấm một ô đất trống để mở vòng chọn, nhấn giữ hạt ngay trong vòng, kéo quét qua các ô muốn trồng rồi thả. Vòng chọn ẩn đi khi cầm hạt; các ô được chọn sáng lên và hiện mầm xem trước, mỗi ô dùng một hạt. Hệ thống lấy ô theo thứ tự quét, bỏ qua ô khóa/có cây/ô quét lặp và dừng khi hết hạt. Có cuộn trang khi kéo sát mép trên/dưới màn hình. Esc, nút Hủy hoặc mất thao tác chạm sẽ hủy trước khi gieo và không trừ hạt. Không còn thanh kéo hạt riêng hay nút kéo trong kho.

Bấm và thả hạt trong vòng mà không kéo sẽ trồng một cây vào ô vừa chọn. Với bàn phím, Shift+Enter trên hạt trong vòng bật chế độ chọn nhiều ô, sau đó chọn các ô và bấm **Trồng các ô đã chọn**. API `plant_many` nhận `seed` và danh sách `plots` (tối đa 16 phần tử), xử lý cả lượt trong một transaction và hỗ trợ `request_id`. Không trừ thêm tiền/xu khi trồng hạt đã có trong kho. Cây mới gieo vẫn cần tưới.

Ô đất trống có vòng chọn 5 cây: nhấn giữ ô đất, kéo về cây muốn trồng rồi thả. Hoặc bấm ô đất để mở vòng rồi bấm loại hạt. Chuyển giữa hạt xu, hạt tiền và hạt voucher bằng các nút dưới vòng; chỉ hạt có trong kho mới trồng được. Thả ở giữa vòng/ngoài vòng để hủy khi kéo; bấm Hủy, Esc hoặc ngoài vòng để đóng. Có thể dùng Enter/Space trên ô đất, phím mũi tên để chọn hạt và Enter để trồng.

Bấm trực tiếp cây đang khát nước để tưới ngay; nút tưới trong thông tin ô vẫn có thể dùng. **Thu hoạch tất cả** thu toàn bộ cây đã trưởng thành trong một transaction, bỏ qua cây non và đất trống. Xu/voucher được cộng đúng loại; nông sản hạt tiền vào kho, chưa tự động bán. Nút hiển thị số cây sẵn sàng và bị vô hiệu khi chưa có cây trưởng thành.

**Bình tưới kéo thả:** giữ nút Bình tưới cạnh nút thu hoạch, kéo qua các cây cần nước rồi thả để tưới hàng loạt. Cây được chọn sáng xanh nước, bình đi theo con trỏ và có hiệu ứng giọt nước khi server xác nhận. Bỏ qua cây đủ nước, cây trưởng thành, ô trống/khóa và lượt quét lặp. Có thể bấm Bình tưới, chọn cây rồi bấm **Tưới cây đã chọn**. Esc/Hủy hủy thao tác trước khi gửi. API `water_many` nhận `plots`, kiểm tra toàn bộ danh sách trước khi tưới trong một transaction; nhiệm vụ tưới chỉ tăng theo số cây thực sự được tưới. Không tiêu hao tiền, xu hay hạt.

Bấm trực tiếp cây trưởng thành để thu hoạch. Khi server xác nhận thành công, cây bật lên và biến mất, có tia sáng cùng dòng thưởng nổi trên ô đất. Cả nút thu hoạch từng cây và thu hoạch tất cả dùng chung hiệu ứng; thu hoạch nhiều cây có độ trễ nhẹ giữa các ô. Hiệu ứng không chặn bấm vào khu vườn và không chạy nếu thao tác thất bại. Hỗ trợ tùy chọn giảm chuyển động của thiết bị.

1. Gieo hạt: cây ở giai đoạn mầm, chờ tưới.
2. Tưới lần đầu: bắt đầu đếm nửa thời gian phát triển.
3. Sang cây non: tạm dừng, chờ tưới lần thứ hai.
4. Tưới lần hai: đếm nửa thời gian còn lại.
5. Trưởng thành: chờ thu hoạch, không héo/chết.

Thời gian chờ tưới không tính vào thời gian phát triển. Đóng trang không dừng một giai đoạn đã tưới; server cập nhật khi mở lại. Xu/voucher được cấp ngay khi thu hoạch và nông sản được ghi vào lịch sử kho. Nông sản hạt tiền phải bán từ kho, chỉ bán được một lần.

Mặc định dùng thời gian thực. Có nút chuyển sang tốc độ 3.600×: 1 giây thật bằng 1 giờ tăng trưởng. Tốc độ này vẫn cần tưới đủ hai lần. Chuyển tốc độ không làm mất tiến trình đã chạy. Nhiệm vụ, quảng cáo, hạn dùng voucher và giới hạn ngày luôn dùng đồng hồ thật.

## Menu điều khiển test

Bấm **Menu test** cạnh phần chọn thời gian để:

- Thêm tiền ví mô phỏng theo số nhập, mặc định 100.000 đ.
- Thêm xu theo số nhập, mặc định 5.000 xu.
- Cho cây ở ô đang chọn hoặc toàn bộ cây đang trồng trưởng thành ngay, bỏ qua tưới nước và thời gian chờ.

Mỗi lần cộng từ 1 đến 1.000.000.000, chỉ nhận số nguyên dương. Trưởng thành nhanh không tự thu hoạch, không tự cấp thưởng hay tăng nhiệm vụ tưới; bạn vẫn bấm thu hoạch và bán như bình thường. Công cụ chỉ tác động tài khoản demo hiện tại; dữ liệu được lưu ở server. API tương ứng là `demo_add` (`currency`: `wallet` hoặc `coins`, `amount`) và `demo_grow` (có `plot` để chọn một ô, bỏ `plot` để áp dụng toàn vườn). Phải gỡ các action và menu này trước khi nối ví thật.

## Nhiệm vụ mỗi ngày

| Nhiệm vụ | Điều kiện | Phần thưởng |
| --- | --- | --- |
| Chăm chút khu vườn | Tưới hợp lệ 3 lần | 150 xu |
| Mùa thu hoạch đầu tiên | Thu hoạch 2 cây | 250 xu |
| Một phút cùng đối tác | Xem quảng cáo mô phỏng 5 giây | 100 xu |
| Mua sắm, nhận hạt mới | Tạo đơn mô phỏng 20.000 đ | 1 hạt hướng dương voucher |

Đơn mô phỏng trừ 20.000 đ khỏi ví demo. Mỗi ngày tạo một đơn nhiệm vụ. Nhiệm vụ là thưởng thêm, không chặn thu hoạch/bán cây. Phải bấm nhận thưởng; mỗi nhiệm vụ nhận một lần/ngày. Quảng cáo có kiểm tra thời gian server nhưng không xác minh nhà cung cấp thật.

## Cấu trúc và điểm nối main

- `game.py`: danh mục, luật cây, tiền/xu mô phỏng, nhiệm vụ, hạn mức và transaction.
- `server.py`: server Python stdlib, API, cookie tài khoản demo và CSRF.
- `public/`: HTML/CSS/JS, asset cây minh họa 2,5D 3 giai đoạn, hoạt ảnh CSS; không có dependency frontend.
- `public/assets/`: 15 ảnh cây, nền đảo, ô đất, cây cảnh, nhà kho, hàng rào, bảng gỗ, cầu và bình tưới; có thông tin căn gốc ảnh.
- `art-source/`: prompt tạo ảnh, script xử lý/phát hành và báo cáo kiểm tra asset; xem `art-source/README.md`.
- `data/farm.db`: dữ liệu SQLite local, không commit vào Git.
- `tests/`: test luật game, kiểm tra API và kiểm tra render mã giao diện không dùng browser.

API đọc: `GET /api/state`. API thao tác: `POST /api/action`, JSON chứa `action` và các trường tương ứng, header `X-CSRF-Token` lấy từ state. Các action: `buy`, `plant`, `water`, `harvest`, `sell`, `unlock`, `claim`, `demo_order`, `ad_start`, `ad_complete`, `speed`. Mỗi thao tác hỗ trợ `request_id`; demo giữ 500 ID gần nhất của tài khoản, không phải ledger idempotency vĩnh viễn.

Khi nối main: thay cookie demo bằng tài khoản được xác thực; thay các phép cộng/trừ ví bằng module ví của nhóm; nối sự kiện đơn hàng đã thanh toán và bằng chứng quảng cáo đã xác nhận; cấp voucher vào tài khoản main. Bỏ các action `demo_order`, `speed` và số dư tặng demo. Cần ledger giao dịch bền vững và cơ chế xử lý lỗi giữa ví với game trước khi dùng tiền thật. Prototype hiện lưu state JSON trong SQLite transaction để đơn giản, có thể tách thành bảng chuẩn khi tích hợp. Chưa tạo PR hay chỉnh sửa source main.

## Kiểm tra

```powershell
python -m unittest discover -s tests -v
python tests/check_http.py http://127.0.0.1:8016
node tests/check_render.cjs "DUONG_DAN_PYTHON"
node --check public/app.js
```

Kiểm tra API tạo một tài khoản demo riêng bằng cookie, không thay đổi tài khoản đang chơi nhưng mua một hạt tiền nên giảm hạn mức server trong ngày. Kiểm tra unittest dùng database tạm riêng, có thử mua đồng thời không vượt 300 hạt. Kiểm tra render dùng DOM adapter trong bộ nhớ; không thay thế kiểm tra hình ảnh/luồng trên trình duyệt thật.
