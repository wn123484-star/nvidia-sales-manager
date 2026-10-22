document.addEventListener('DOMContentLoaded', loadCheckoutPage);

function formatPrice(price) {
    return Number(price).toLocaleString('vi-VN') + ' đ';
}

let cartData = [];
let totalAmount = 0;

function loadCheckoutPage() {
    // 1. Kiểm tra đăng nhập
    const token = localStorage.getItem('token');
    if (!token) {
        alert('Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại!');
        window.location.href = '../home_auth/auth.html';
        return;
    }

    // 2. Lấy dữ liệu giỏ hàng
    try {
        cartData = JSON.parse(localStorage.getItem('shopping_cart')) || [];
    } catch (e) {
        cartData = [];
    }

    if (cartData.length === 0) {
        alert('Giỏ hàng trống!');
        window.location.href = '../../index.html';
        return;
    }

    // 3. Render danh sách sản phẩm ở cột tóm tắt
    const orderItemsContainer = document.getElementById('orderItems');
    orderItemsContainer.innerHTML = '';
    totalAmount = 0;

    cartData.forEach(item => {
        const quantity = Number(item.quantity) || 1;
        const price = Number(item.price);
        totalAmount += price * quantity;

        orderItemsContainer.innerHTML += `
            <div class="order-item-row">
                <div class="order-item-info">
                    <p><strong>${item.name}</strong></p>
                    <p style="font-size: 14px; color: #666;">Số lượng: x${quantity}</p>
                </div>
                <div class="order-item-price">${formatPrice(price * quantity)}</div>
            </div>
        `;
    });

    document.getElementById('orderTotal').textContent = formatPrice(totalAmount);
    
    // Tự động điền tên người dùng từ LocalStorage nếu có
    const fullName = localStorage.getItem('full_name');
    if (fullName) {
        document.getElementById('cusName').value = fullName;
    }
}

// 4. Xử lý khi bấm nút "Xác nhận đặt hàng"
document.getElementById('checkoutForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = document.getElementById('confirmBtn');
    btn.disabled = true;
    btn.textContent = 'Đang xử lý đơn hàng...';

    const token = localStorage.getItem('token');
    
    // Đóng gói dữ liệu gửi xuống Backend
    const orderData = {
        customer_name: document.getElementById('cusName').value,
        phone: document.getElementById('cusPhone').value,
        address: document.getElementById('cusAddress').value,
        payment_method: document.getElementById('paymentMethod').value,
        total_amount: totalAmount,
        items: cartData.map(item => ({
            product_id: item.id,
            quantity: item.quantity || 1,
            price: item.price
        }))
    };

    try {
        const response = await fetch('/api/orders/checkout', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer ' + token
            },
            body: JSON.stringify(orderData)
        });

        if (response.ok) {
            alert('🎉 Đặt hàng thành công! Cảm ơn bạn đã mua sắm tại NVIDIA Store.');
            // Xóa giỏ hàng sau khi đặt thành công
            localStorage.removeItem('shopping_cart');
            window.dispatchEvent(new Event('cartUpdated')); 
            
            // Đưa về trang chủ
            window.location.href = '../../index.html';
        } else {
            const err = await response.json();
            alert('Lỗi: ' + (err.detail || 'Không thể đặt hàng.'));
        }
    } catch (error) {
        alert('Lỗi kết nối đến máy chủ! Vui lòng thử lại sau.');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Xác nhận đặt hàng';
    }
});