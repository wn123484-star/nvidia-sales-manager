let checkoutState = {
    subtotal: 0,
    walletBalance: 100000,
    vouchers: [],
    addresses: [],
    transferConfirmed: false
};

window.formatVND = function(val) {
    return Number(val || 0).toLocaleString('vi-VN') + ' Xu';
};

document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('cartListContainer')) {
        renderCartPage();
    }
    if (document.getElementById('checkoutOrderForm')) {
        initCheckoutPage();
    }
});

function renderCartPage() {
    const cart = getCart();
    const container = document.getElementById('cartListContainer');
    const footer = document.getElementById('cartSummaryFooter');
    if (!cart.length) {
        container.innerHTML = '<p class="text-center text-muted py-4">Giỏ hàng của bạn đang trống. Hãy thêm sản phẩm từ Trang chủ!</p>';
        footer.classList.add('d-none');
        return;
    }
    footer.classList.remove('d-none');
    let total = 0;
    container.innerHTML = cart.map((item, idx) => {
        const sub = Number(item.price) * Number(item.quantity);
        total += sub;
        const unitLabel = item.unit || 'Chiếc';
        const warrantyLabel = item.warranty_policy || 'Bảo hành tại Shop';
        const imageUrl = getProductImageUrl(item);
        const fallbackImageUrl = getProductImageUrl(item, true);
        return `
            <div class="d-flex align-items-center justify-content-between border-bottom py-3 gap-3 flex-wrap">
                <div class="d-flex align-items-center gap-3">
                    <img src="${imageUrl}" class="cart-item-img" alt="${item.name}" onerror="this.onerror=null;this.src='${fallbackImageUrl}'">
                    <div>
                        <h6 class="fw-bold mb-1">${item.name} <span class="badge bg-secondary">${unitLabel}</span></h6>
                        <span class="text-nvidia fw-semibold">${formatVND(item.price)} / ${unitLabel}</span>
                        <small class="text-info d-block">🛡 ${warrantyLabel}</small>
                    </div>
                </div>
                <div class="d-flex align-items-center gap-2">
                    <input type="number" min="1" value="${item.quantity}" class="form-control form-control-sm" style="width:75px;" onchange="updateCartQty(${idx}, this.value)">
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

function updatePreviewFullAddress() {
    const street = document.getElementById('chkStreet')?.value.trim() || '';
    const ward = document.getElementById('chkWard')?.value.trim() || '';
    const province = document.getElementById('chkProvince')?.value.trim() || '';
    const parts = [street, ward, province].filter(Boolean);
    const previewEl = document.getElementById('fullAddressPreviewText');
    if (previewEl) {
        previewEl.textContent = parts.length ? parts.join(', ') : 'Chưa nhập đủ Số nhà/Đường, Phường/Xã, Tỉnh/Thành phố';
    }
}

function toggleNewAddressFields(clearValues = false) {
    if (clearValues) {
        document.getElementById('chkStreet').value = '';
        document.getElementById('chkWard').value = '';
        document.getElementById('chkStreet').focus();
        updatePreviewFullAddress();
    }
}

function selectSavedAddress(addrId) {
    const found = checkoutState.addresses.find(a => a.id === addrId);
    if (!found) return;
    document.getElementById('chkName').value = found.recipient_name || '';
    document.getElementById('chkPhone').value = found.phone || '';
    document.getElementById('chkStreet').value = found.street_address || '';
    document.getElementById('chkWard').value = found.ward_commune || '';
    document.getElementById('chkProvince').value = found.province_city || 'Thành phố Hà Nội';
    updatePreviewFullAddress();
}

function handlePaymentMethodChange() {
    const method = document.querySelector('input[name="chkPaymentMethodRadio"]:checked')?.value || 'cod';
    const simBox = document.getElementById('bankTransferSimBox');
    if (!simBox) return;
    if (method === 'bank_transfer') {
        simBox.classList.remove('d-none');
    } else {
        simBox.classList.add('d-none');
    }
}

function confirmSimulatedBankTransfer() {
    checkoutState.transferConfirmed = true;
    const badge = document.getElementById('transferConfirmBadge');
    const btn = document.getElementById('btnSimulateBankTransfer');
    if (badge) {
        badge.className = 'badge bg-success';
        badge.textContent = 'Đã xác nhận chuyển khoản';
    }
    if (btn) {
        btn.className = 'btn btn-success btn-sm fw-bold w-100';
        btn.textContent = '✅ Đã Xác Nhận Chuyển Khoản Thành Công!';
    }
}

function recalculateCheckoutTotals() {
    const subtotal = checkoutState.subtotal;
    const shipSpeed = document.querySelector('input[name="chkShippingSpeedRadio"]:checked')?.value || 'standard';
    const vSelect = document.getElementById('chkVoucherSelect');
    const selectedCode = vSelect?.value || '';

    let shipFee = shipSpeed === 'express' ? 30000 : 0;
    let vDiscount = 0;

    if (selectedCode) {
        const vObj = checkoutState.vouchers.find(v => v.code === selectedCode);
        if (vObj && subtotal >= Number(vObj.min_order_value || 0)) {
            vDiscount = Number(vObj.discount_value || 0);
            if (selectedCode.toUpperCase() === 'HOATOC50K' && shipFee > 0) {
                shipFee = 0;
            }
        }
    }

    const shipTextEl = document.getElementById('chkShippingFeeText');
    if (shipTextEl) {
        if (shipSpeed === 'express' && shipFee === 0) {
            shipTextEl.textContent = '0 Xu (Miễn phí Hỏa Tốc từ mã HOATOC50K)';
        } else if (shipFee > 0) {
            shipTextEl.textContent = formatVND(shipFee);
        } else {
            shipTextEl.textContent = '0 Xu (Miễn phí)';
        }
    }

    const totalBeforeXu = Math.max(0, subtotal + shipFee - vDiscount);
    const useXu = document.getElementById('chkUseXuToggle')?.checked;
    const xuDeducted = useXu ? Math.min(checkoutState.walletBalance, totalBeforeXu) : 0;
    const finalTotal = Math.max(0, totalBeforeXu - xuDeducted);

    document.getElementById('chkSubtotalAmount').textContent = formatVND(subtotal);
    document.getElementById('chkVoucherDiscountAmount').textContent = `-${formatVND(vDiscount)}`;
    document.getElementById('chkXuDeductedAmount').textContent = `-${formatVND(xuDeducted)}`;
    document.getElementById('checkoutTotalAmount').textContent = formatVND(finalTotal);
    const transAmtEl = document.getElementById('transferAmountText');
    if (transAmtEl) transAmtEl.textContent = formatVND(finalTotal);
}

async function initCheckoutPage() {
    const cart = getCart();
    if (!cart.length) {
        window.location.href = '/services/home/index.html';
        return;
    }

    const user = getAuthUser();
    const guestBanner = document.getElementById('guestAutoRegBanner');
    const guestEmailRow = document.getElementById('guestEmailRow');

    if (!user) {
        guestBanner?.classList.remove('d-none');
        guestEmailRow?.classList.remove('d-none');
        checkoutState.walletBalance = 100000;
    } else {
        document.getElementById('chkName').value = user.full_name || '';
        document.getElementById('chkPhone').value = user.phone || '';
        if (user.address && user.address !== 'MANUAL_JSON') {
            const parts = user.address.split(',').map(s => s.trim());
            document.getElementById('chkStreet').value = parts[0] || user.address;
            document.getElementById('chkWard').value = parts[1] || 'Phường Dịch Vọng Hậu';
            if (parts[2]) document.getElementById('chkProvince').value = parts[2];
        }
    }

    let total = 0;
    document.getElementById('checkoutItemsPreview').innerHTML = cart.map(i => {
        const sub = Number(i.price) * Number(i.quantity);
        total += sub;
        const unitLabel = i.unit || 'Chiếc';
        return `
            <div class="d-flex justify-content-between mb-2 small">
                <span>${i.name} <span class="badge bg-secondary">x${i.quantity} ${unitLabel}</span></span>
                <strong>${formatVND(sub)}</strong>
            </div>
        `;
    }).join('');
    checkoutState.subtotal = total;

    try {
        const res = await fetch(`/api/orders/checkout-init?user_id=${user ? user.id : ''}`);
        const initData = await res.json();
        if (user) {
            checkoutState.walletBalance = Number(initData.wallet_balance || 0);
        }
        checkoutState.vouchers = initData.vouchers || [];
        checkoutState.addresses = initData.addresses || [];

        document.getElementById('chkAvailableXuText').textContent = formatVND(checkoutState.walletBalance);

        const vSelect = document.getElementById('chkVoucherSelect');
        vSelect.innerHTML = `<option value="">-- Chọn Voucher giảm giá --</option>` +
            checkoutState.vouchers.map(v => {
                const eligible = total >= Number(v.min_order_value || 0);
                const savedTag = v.is_saved ? '★ Đã có trong Ví của bạn' : 'Mã Toàn Sàn';
                return `<option value="${v.code}" ${!eligible ? 'disabled' : ''} ${v.is_saved && eligible ? 'selected' : ''}>
                    [${v.code}] Giảm ${formatVND(v.discount_value)} (Đơn từ ${formatVND(v.min_order_value)}) - ${savedTag}
                </option>`;
            }).join('');

        if (checkoutState.addresses.length > 0) {
            const addrSec = document.getElementById('savedAddressesSection');
            const addrList = document.getElementById('savedAddressesList');
            addrSec.classList.remove('d-none');
            addrList.innerHTML = checkoutState.addresses.map(a => `
                <div class="p-2 border rounded small d-flex justify-content-between align-items-center" style="cursor:pointer;" onclick="selectSavedAddress(${a.id})">
                    <div>
                        <strong>${a.recipient_name} (${a.phone})</strong>
                        ${a.is_default ? '<span class="badge bg-nvidia ms-1">Mặc định</span>' : ''}
                        <div class="text-muted">${a.full_address}</div>
                    </div>
                    <button type="button" class="btn btn-outline-nvidia btn-sm py-0">Chọn</button>
                </div>
            `).join('');
            selectSavedAddress(checkoutState.addresses[0].id);
        }
    } catch {}

    updatePreviewFullAddress();
    recalculateCheckoutTotals();

    document.getElementById('checkoutOrderForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const method = document.querySelector('input[name="chkPaymentMethodRadio"]:checked')?.value || 'cod';
        if (method === 'bank_transfer' && !checkoutState.transferConfirmed) {
            alert('Vui lòng bấm nút "✅ Bấm Xác Nhận Đã Chuyển Khoản" trước khi hoàn tất đặt hàng!');
            return;
        }

        const currentUser = getAuthUser();
        const payload = {
            buyer_id: currentUser ? currentUser.id : null,
            customer_name: document.getElementById('chkName').value.trim(),
            phone: document.getElementById('chkPhone').value.trim(),
            email: document.getElementById('chkGuestEmail')?.value.trim() || '',
            gender: document.getElementById('chkGuestGender')?.value || 'other',
            street_address: document.getElementById('chkStreet').value.trim(),
            ward_commune: document.getElementById('chkWard').value.trim(),
            province_city: document.getElementById('chkProvince').value,
            set_default_address: document.getElementById('chkSetDefaultAddr').checked,
            payment_method: method,
            transfer_confirmed: checkoutState.transferConfirmed,
            voucher_code: document.getElementById('chkVoucherSelect').value,
            use_xu: document.getElementById('chkUseXuToggle').checked,
            items: cart.map(i => ({ product_id: i.id, name: i.name, quantity: i.quantity, price: i.price }))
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
            showNividaXPopup(
                `${data.message}\n- Đã giảm Voucher: ${formatVND(data.voucher_discount)}\n- Đã trừ Ví Xu: ${formatVND(data.xu_used)}\n- Tổng cần thanh toán: ${formatVND(data.final_amount)}`,
                '🎉 Đặt Hàng Thành Công',
                '🚚',
                () => {
                    window.location.href = '/services/order_tracking/tracking.html';
                }
            );
        } else {
            alert(data.error || 'Đặt hàng thất bại');
        }
    });
}
