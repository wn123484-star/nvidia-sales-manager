document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('cartListContainer')) {
        renderCartPage();
    }
    if (document.getElementById('checkoutOrderForm')) {
        initCheckoutPage();
    }
});

let checkoutVoucherCode = '';
let checkoutSubtotalAmount = 0;

function renderCartPage() {
    const cart = getCart();
    const container = document.getElementById('cartListContainer');
    const footer = document.getElementById('cartSummaryFooter');

    if (!cart.length) {
        container.innerHTML = '<p class="text-center text-muted py-4">Giỏ hàng của bạn đang trống.</p>';
        footer.classList.add('d-none');
        return;
    }

    footer.classList.remove('d-none');
    let total = 0;

    container.innerHTML = cart.map((item, idx) => {
        const sub = Number(item.price) * Number(item.quantity);
        total += sub;
        return `
            <div class="d-flex align-items-center justify-content-between border-bottom py-3 gap-3">
                <div class="d-flex align-items-center gap-3">
                    <img src="${item.image_url || 'https://via.placeholder.com/80'}" class="cart-item-img">
                    <div>
                        <h6 class="fw-bold mb-1">${item.name}</h6>
                        <span class="text-nvidia fw-semibold">${formatVND(item.price)}</span>
                    </div>
                </div>
                <div class="d-flex align-items-center gap-2">
                    <input type="number" min="1" value="${item.quantity}" class="form-control form-control-sm" style="width:70px;" onchange="updateCartQty(${idx}, this.value)">
                    <button class="btn btn-sm btn-outline-danger" onclick="removeCartItem(${idx})">Xóa</button>
                </div>
            </div>
        `;
    }).join('');

    document.getElementById('cartTotalValue').textContent = formatVND(total);
}

function updateCartQty(idx, val) {
    const cart = getCart();
    cart[idx].quantity = Math.max(1, parseInt(val) || 1);
    saveCart(cart);
    renderCartPage();
}

function removeCartItem(idx) {
    const cart = getCart();
    cart.splice(idx, 1);
    saveCart(cart);
    renderCartPage();
}

function clearAllCart() {
    saveCart([]);
    renderCartPage();
}

function initCheckoutPage() {
    const user = getAuthUser();
    if (!user) {
        alert('Vui lòng đăng nhập để thanh toán!');
        window.location.href = '/services/auth/auth.html';
        return;
    }

    const cart = getCart();
    if (!cart.length) {
        window.location.href = '/services/home/index.html';
        return;
    }

    document.getElementById('chkName').value = user.full_name || '';
    document.getElementById('chkPhone').value = user.phone || '';
    document.getElementById('chkAddress').value = user.address || '';

    let total = 0;
    document.getElementById('checkoutItemsPreview').innerHTML = cart.map(i => {
        const sub = Number(i.price) * Number(i.quantity);
        total += sub;
        return `
            <div class="d-flex justify-content-between mb-2">
                <span>${i.name} (x${i.quantity})</span>
                <strong>${formatVND(sub)}</strong>
            </div>
        `;
    }).join('');
    checkoutSubtotalAmount = total;
    document.getElementById('checkoutSubtotalAmount').textContent = formatVND(total);
    document.getElementById('checkoutTotalAmount').textContent = formatVND(total);
    document.getElementById('checkoutDiscountAmount').textContent = formatVND(0);

    document.getElementById('btnApplyVoucher').addEventListener('click', applyCheckoutVoucher);
    document.getElementById('checkoutVoucherCode').addEventListener('input', () => {
        checkoutVoucherCode = '';
        document.getElementById('checkoutVoucherMessage').textContent = '';
        document.getElementById('checkoutVoucherMessage').className = 'small mb-2';
        document.getElementById('checkoutDiscountAmount').textContent = formatVND(0);
        document.getElementById('checkoutTotalAmount').textContent = formatVND(checkoutSubtotalAmount);
    });

    document.getElementById('checkoutOrderForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const payload = {
            buyer_id: user.id,
            customer_name: document.getElementById('chkName').value.trim(),
            phone: document.getElementById('chkPhone').value.trim(),
            shipping_address: document.getElementById('chkAddress').value.trim(),
            payment_method: document.getElementById('chkMethod').value,
            voucher_code: checkoutVoucherCode,
            items: cart.map(i => ({ product_id: i.id, quantity: i.quantity }))
        };

        const res = await fetch('/api/orders/checkout', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (res.ok) {
            setAuthUser(data.user);
            saveCart([]);
            alert('Đặt hàng thành công!');
            window.location.href = '/services/settings/settings.html';
        } else {
            alert(data.error || 'Đặt hàng thất bại');
        }
    });
}

async function applyCheckoutVoucher() {
    const user = getAuthUser();
    const code = document.getElementById('checkoutVoucherCode').value.trim();
    const message = document.getElementById('checkoutVoucherMessage');
    const cart = getCart();
    if (!code) {
        message.textContent = 'Vui lòng nhập mã voucher.';
        message.className = 'small mb-2 text-danger';
        return;
    }

    const res = await fetch('/api/orders/voucher-preview', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            buyer_id: user.id,
            voucher_code: code,
            items: cart.map(item => ({ product_id: item.id, quantity: item.quantity }))
        })
    });
    const data = await res.json();
    if (!res.ok) {
        checkoutVoucherCode = '';
        document.getElementById('checkoutDiscountAmount').textContent = formatVND(0);
        document.getElementById('checkoutTotalAmount').textContent = formatVND(checkoutSubtotalAmount);
        message.textContent = data.error || 'Không thể áp dụng voucher.';
        message.className = 'small mb-2 text-danger';
        return;
    }

    checkoutVoucherCode = data.voucher_code;
    checkoutSubtotalAmount = data.subtotal;
    document.getElementById('checkoutSubtotalAmount').textContent = formatVND(data.subtotal);
    document.getElementById('checkoutDiscountAmount').textContent = `-${formatVND(data.discount_amount)}`;
    document.getElementById('checkoutTotalAmount').textContent = formatVND(data.total_amount);
    message.textContent = `Đã áp dụng mã ${data.voucher_code}.`;
    message.className = 'small mb-2 text-success';
}