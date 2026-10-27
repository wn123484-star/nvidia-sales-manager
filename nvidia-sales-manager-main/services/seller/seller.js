document.addEventListener('DOMContentLoaded', () => {

    // 1. Chuyển trạng thái đơn hàng
    document.querySelectorAll('.btn-update-status').forEach(button => {
        button.addEventListener('click', async (e) => {
            const orderId = e.target.dataset.orderId;
            const newStatus = e.target.dataset.status; // 'Chờ xử lý', 'Đang giao', 'Hoàn thành'

            const res = await fetch(`/api/seller/orders/${orderId}/status`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ status: newStatus })
            });

            const result = await res.json();
            if (result.success) {
                document.getElementById(`order-status-${orderId}`).innerText = newStatus;
                alert('Đã chuyển trạng thái thành thành công!');
            }
        });
    });

    // 2. Chạy AI Phân Tích Hàng Hóa (Groq AI)
    const btnAi = document.getElementById('btn-run-ai-analysis');
    if (btnAi) {
        btnAi.addEventListener('click', async () => {
            const resultBox = document.getElementById('ai-result-box');
            const contentBox = document.getElementById('ai-content');
            
            resultBox.classList.remove('d-none');
            contentBox.innerText = 'Đang phân tích dữ liệu kho hàng... Vui lòng chờ...';

            try {
                const res = await fetch('/api/seller/ai-analysis', { method: 'POST' });
                const data = await res.json();
                if (data.success) {
                    contentBox.innerText = data.analysis;
                } else {
                    contentBox.innerText = data.error || data.analysis;
                }
            } catch (err) {
                contentBox.innerText = 'Đã có lỗi xảy ra khi kết nối tới AI.';
            }
        });
    }

    // 3. Mở Modal Quick Edit
    document.querySelectorAll('.btn-quick-edit').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const id = btn.dataset.id;
            const name = btn.dataset.name;
            const price = btn.dataset.price;
            const stock = btn.dataset.stock;
            const category = btn.dataset.category;

            document.getElementById('edit-product-id').value = id;
            document.getElementById('edit-name').value = name;
            document.getElementById('edit-price').value = price;
            document.getElementById('edit-stock').value = stock;
            document.getElementById('edit-category').value = category;

            const modal = new bootstrap.Modal(document.getElementById('quickEditModal'));
            modal.show();
        });
    });

    // 4. Lưu Quick Edit mượt mà không reload trang (AJAX)
    const quickEditForm = document.getElementById('quick-edit-form');
    if (quickEditForm) {
        quickEditForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const id = document.getElementById('edit-product-id').value;
            const updatedData = {
                name: document.getElementById('edit-name').value,
                price: document.getElementById('edit-price').value,
                stock: document.getElementById('edit-stock').value,
                category: document.getElementById('edit-category').value
            };

            const res = await fetch(`/api/seller/products/${id}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(updatedData)
            });

            const result = await res.json();
            if (result.success) {
                // Cập nhật DOM trực tiếp tại bảng danh sách sản phẩm không reload trang
                const row = document.getElementById(`product-row-${id}`);
                if (row) {
                    row.querySelector('.product-name').innerText = updatedData.name;
                    row.querySelector('.product-price').innerText = `${updatedData.price} VNĐ`;
                    row.querySelector('.product-stock').innerText = updatedData.stock;
                    row.querySelector('.product-category').innerText = updatedData.category;
                }

                bootstrap.Modal.getInstance(document.getElementById('quickEditModal')).hide();
                alert('Đã cập nhật thông tin sản phẩm!');
            }
        });
    }
});