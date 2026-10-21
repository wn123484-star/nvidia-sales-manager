# Asset minh họa 2,5D · phiên bản 2

Ảnh được tạo bằng ImageGen tích hợp trong Codex, dùng ảnh demo NVIDIA Farm đã duyệt làm tham chiếu phong cách. Không dùng API/CLI trả phí bên ngoài. Prompt chính xác của từng hình được lưu trong `prompts/`.

## Asset dùng trong game

- `../public/assets/crops/`: 5 cây × 3 giai đoạn, mỗi PNG 256 × 256 có alpha. Hậu tố `0` là mầm, `1` là cây non, `2` là trưởng thành.
- `../public/assets/scenery/`: ô đất, cây cảnh, nhà kho, hàng rào, bảng gỗ, cầu và bình tưới PNG có alpha; `ground.png` là lớp nền đảo, bờ đá và nước.
- `../public/assets/manifest.js`: đường dẫn, khung hình có nội dung và gốc chung của cây, được nạp trước `app.js`.
- `qc.json`: kiểm tra 22 hình cắt nền: không rỗng, không chạm mép ảnh nguồn/ảnh xuất, không bị ép dịch ảnh vào khung; kèm kích thước nền đảo.

Gốc cây nằm ở `(128, 231)` trong ảnh 256 × 256. Tất cả giai đoạn dùng chung tỷ lệ xử lý; không phóng mầm thành kích thước cây trưởng thành. Game hiển thị mỗi khung với chiều rộng 160 đơn vị SVG, căn theo gốc trong manifest. Chuyển động rung nhẹ áp dụng cho cả cây. Một vùng bấm hình elip theo nội dung ảnh cho phép bấm lá để tưới/thu hoạch; lề trong suốt không che ô bên cạnh.

Ô đất có ảnh riêng; đường diamond giữ vai trò nhận bấm và viền chọn. Ô chưa mở dùng cùng ảnh đất với màu xám. Tọa độ 16 ô, 7 ô mở ban đầu, menu hạt, kéo gieo/tưới và phần thưởng giữ nguyên. Nền đảo là một ảnh chỉ chứa địa hình. Hàng rào, cầu, bảng, cây cảnh, nhà kho, ô đất và cây trồng là các lớp ảnh riêng. Chữ NVIDIA FARM đặt trên bảng gỗ bằng SVG để đúng chính tả và giữ nét sơn mờ. Bình tưới trong nút và hình theo con trỏ dùng chung asset.

## Nguồn ảnh và tái xử lý

Các file nguồn lớn và sản phẩm xử lý trung gian nằm trong `raw/`, `processed/` và được bỏ qua khi commit. Ảnh runtime, prompt, script và báo cáo QC được giữ trong source. Để tái tạo từ đầu, tạo lại ảnh bằng prompt và bố trí đã lưu, kiểm tra trực quan rồi điều chỉnh đường cắt nếu mô hình thay đổi khoảng cách giữa các đối tượng.

Nguồn ImageGen của phiên bản này, trong thư mục `generated_images/01a13afb-68cb-77c1-b2d4-cd231e8fee52` của Codex:

| Nguồn | Tệp |
| --- | --- |
| Cây trồng | `exec-5f557323-12f1-40a7-bbb7-b94a0e77bbbf.png` |
| Ô đất | `exec-21d10a91-bc6d-4586-be2a-2844d292b907.png` |
| Cây cảnh | `exec-185607c0-66a3-44ce-821d-d811d910e262.png` |
| Nhà kho | `exec-133f7451-4932-4167-b8d8-c17ff789c059.png` |
| Nền đảo | `exec-080d5fae-6e39-4e51-9d7e-5144947dc439.png` |
| Hàng rào | `exec-93ee279d-4f54-4cec-8569-9a2c9ed1bb84.png` |
| Bình tưới | `exec-6c19df16-8dbd-4847-935f-f92a9e3b0914.png` |
| Bảng gỗ | `exec-541e00a1-dd1d-40c0-b548-460487644f85.png` |
| Cầu gỗ | `exec-6a3afc2b-c683-408c-9d19-e0648cd58d31.png` |
| Cảnh tham chiếu ghép lớp | `exec-fc68db8a-e6d1-4f6c-98ee-eba9fdb97689.png` |

Các file đó đã được chép vào `raw/` tại workspace; game chỉ dùng ảnh trong `public/assets/` và không phụ thuộc thư mục Codex.

Hậu xử lý dùng Pillow và script `generate2dsprite.py` của skill Generate2DSprite, chỉ tách nền magenta, cắt/căn và nén PNG. `prepare_crops.py` chuyển những hàng không đều của ảnh nguồn sang lưới 5 × 3 trước khi xử lý, không vẽ lại hình. Lệnh xử lý cây:

```powershell
python art-source/prepare_crops.py
python PATH_TO_SKILL/scripts/generate2dsprite.py process --input art-source/raw/crops-grid.png --target asset --mode growth --rows 3 --cols 5 --cell-size 256 --output-dir art-source/processed/crops-final --scale-strategy preserve --fit-scale 0.80 --align bottom --component-mode all --edge-clean-depth 2 --strict-qc --prompt-file art-source/prompts/crops.txt
```

Bảy vật cảnh dùng lưới 1 × 1, `--cell-size 512`, `--component-mode all --strict-qc`; đất dùng `--fit-scale 0.9 --align bottom`, sáu vật khác dùng `--fit-scale 0.88 --align center`. Cây cảnh thêm `--threshold 120 --edge-threshold 180` để làm sạch viền nền. Thư mục kết quả nằm trong `processed/` với tên trùng tên vật; đặt `--mode` trùng tên. Nền đảo được tạo riêng theo `make_ground_guide.py` và `prompts/ground.txt`, giữ nguyên tỷ lệ 3:2 để đặt vào `viewBox` của game. Ảnh tham chiếu thêm hàng rào và bảng được lưu trong `raw/dressed-reference.png`; nó chỉ dùng để định phong cách và vị trí, không dùng làm lớp nền game.

Chạy `python art-source/publish_assets.py` để nén/copy các kết quả đã được duyệt vào thư mục runtime và cập nhật manifest/QC. Script từ chối phát hành nếu có hình bị cắt mép hoặc ép vào khung.

## Xem trước và kiểm tra

`preview.cjs` ghép 15 hình cây với cảnh SVG hiện tại và chuyển thành `preview/garden.png` bằng Sharp, không dùng browser hay mạng. Cần môi trường Node có Sharp và truyền đường dẫn Python làm đối số đầu tiên. Ảnh xem trước mở đủ ô để trưng bày cả 15 giai đoạn; không thay dữ liệu tài khoản hoặc thiết lập mặc định của game.

Kiểm tra render trong `tests/check_render.cjs` xác nhận cả 15 ảnh được tham chiếu, tồn tại và có đúng kích thước; đồng thời chạy lại các tương tác kéo hạt, kéo tưới và thu hoạch. Đây không thay thế kiểm tra trên trình duyệt thật.
