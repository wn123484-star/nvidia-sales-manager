let __chkUserCoins = 0;
let __chkBankBalance = 25000000;
let __chkVoucherDiscount = 0;
let __chkAppliedVoucherCode = '';
let __chkSubtotalAmount = 0;
let __chkFinalPayable = 0;
let __chkTempRefCode = 'NVXPAY-' + Math.floor(100000 + Math.random() * 900000);

function switchCheckoutMainTab(tabKey) {
    const btnForm = document.getElementById('checkoutTabBtn_form');
    const btnBank = document.getElementById('checkoutTabBtn_bank');
    const btnEscrow = document.getElementById('checkoutTabBtn_escrow');

    const paneForm = document.getElementById('tabPaneCheckoutForm');
    const paneBank = document.getElementById('bankTransferSimBox');
    const paneEscrow = document.getElementById('tabPaneEscrowHistory');

    if (btnForm) btnForm.className = tabKey === 'form' ? 'btn btn-nvidia fw-bold px-3 py-2' : 'btn btn-outline-secondary fw-bold px-3 py-2';
    if (btnBank) btnBank.className = tabKey === 'bank' ? 'btn btn-nvidia fw-bold px-3 py-2' : 'btn btn-outline-info fw-bold px-3 py-2';
    if (btnEscrow) btnEscrow.className = tabKey === 'escrow' ? 'btn btn-nvidia fw-bold px-3 py-2' : 'btn btn-outline-warning fw-bold px-3 py-2';

    if (tabKey === 'bank') {
        if (paneForm) paneForm.classList.add('d-none');
        if (paneBank) {
            paneBank.classList.remove('d-none');
            paneBank.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
        if (paneEscrow) paneEscrow.classList.add('d-none');
        renderNvidiaPayDynamicQr();
    } else if (tabKey === 'escrow') {
        if (paneForm) paneForm.classList.add('d-none');
        if (paneBank) paneBank.classList.remove('d-none');
        if (paneEscrow) paneEscrow.classList.remove('d-none');
    } else {
        if (paneForm) paneForm.classList.remove('d-none');
        if (paneBank) paneBank.classList.remove('d-none');
        if (paneEscrow) paneEscrow.classList.add('d-none');
    }
}
window.switchCheckoutMainTab = switchCheckoutMainTab;

function onPaymentMethodChange(methodVal) {
    const bankBox = document.getElementById('bankTransferSimBox');
    if (!bankBox) return;
    if (methodVal === 'nvidia_qr') {
        bankBox.classList.remove('d-none');
        renderNvidiaPayDynamicQr();
    }
}

function renderCartPage() {
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get('mode') === 'mobile_app') {
        document.body.classList.add('mobile-app-sim-active');
    }
    const container = document.getElementById('cartListContainer');
    const cart = typeof getCart === 'function' ? getCart() : JSON.parse(localStorage.getItem('nvidia_cart') || '[]');
    const totalCountEl = document.getElementById('cartTotalItemsCount');
    const catCountEl = document.getElementById('cartCatSuggestedCount');
    const subtotalEl = document.getElementById('cartSubtotal');
    const checkoutBtn = document.getElementById('proceedCheckoutBtn');

    let totalQty = 0;
    let totalAmount = 0;
    const catSet = new Set();

    cart.forEach(item => {
        const qty = Math.max(1, parseInt(item.quantity || item.qty || 1, 10));
        const price = Number(item.price || 0);
        totalQty += qty;
        totalAmount += price * qty;
        if (item.category) catSet.add(item.category);
    });

    if (totalCountEl) totalCountEl.textContent = String(totalQty);
    if (catCountEl) catCountEl.textContent = String(catSet.size);
    if (subtotalEl) subtotalEl.textContent = formatVND(totalAmount);

    if (!container) return;
    if (!cart.length) {
        container.innerHTML = `
            <div class="text-center py-5">
                <div class="fs-1 mb-2">🛒</div>
                <h6 class="fw-bold">Giỏ hàng của bạn đang trống</h6>
                <p class="text-muted small mb-3">Hãy khám phá thêm các sản phẩm công nghệ &amp; đời sống trên trang chủ nhé!</p>
                <a href="/services/home/index.html" class="btn btn-nvidia btn-sm">Tiếp Tục Mua Sắm</a>
            </div>
        `;
        if (checkoutBtn) checkoutBtn.classList.add('disabled');
        return;
    }

    if (checkoutBtn) checkoutBtn.classList.remove('disabled');
    container.innerHTML = cart.map((item, idx) => {
        const qty = Math.max(1, parseInt(item.quantity || item.qty || 1, 10));
        const price = Number(item.price || 0);
        const lineTotal = price * qty;
        const imgUrl = typeof getProductImageUrl === 'function' ? getProductImageUrl(item) : (item.image_url || '/assets/icons/icon.png');
        return `
            <div class="d-flex flex-wrap justify-content-between align-items-center border-bottom py-3 gap-3">
                <div class="d-flex align-items-center gap-3" style="min-width: 240px; flex: 1;">
                    <img src="${imgUrl}" alt="${item.name}" style="width: 64px; height: 64px; object-fit: cover; border-radius: 10px; border: 1px solid rgba(148,163,184,0.3);">
                    <div>
                        <a href="/services/product/product-detail.html?id=${item.id}" class="fw-bold text-decoration-none d-block">${item.name}</a>
                        <small class="text-muted">Đơn vị: ${item.unit || 'Chiếc'} • Bảo hành: ${item.warranty || '24 tháng'}</small>
                        <div class="text-nvidia fw-bold mt-1">${formatVND(price)}</div>
                    </div>
                </div>
                <div class="d-flex align-items-center gap-2">
                    <button type="button" class="btn btn-outline-secondary btn-sm" onclick="updateCartQty(${idx}, ${qty - 1})">-</button>
                    <input type="number" class="form-control form-control-sm text-center" style="width: 58px;" value="${qty}" min="1" onchange="updateCartQty(${idx}, this.value)">
                    <button type="button" class="btn btn-outline-secondary btn-sm" onclick="updateCartQty(${idx}, ${qty + 1})">+</button>
                </div>
                <div class="text-end" style="min-width: 125px;">
                    <div class="fw-bold">${formatVND(lineTotal)}</div>
                    <button type="button" class="btn btn-link text-danger btn-sm p-0 text-decoration-none" onclick="removeCartItem(${idx})">Xóa</button>
                </div>
            </div>
        `;
    }).join('');
}

async function syncLiveBankBalanceOnCheckout() {
    const user = typeof getAuthUser === 'function' ? getAuthUser() : JSON.parse(localStorage.getItem('nvidia_user') || 'null');
    const uid = user && user.id ? user.id : 1;
    try {
        const res = await fetch(`/api/settings/bank-wallet?user_id=${uid}`);
        if (!res.ok) return;
        const data = await res.json();
        __chkBankBalance = Number(data.bank_balance || 0);
        const balEl = document.getElementById('chkLiveBankBalanceText');
        if (balEl) balEl.textContent = __chkBankBalance.toLocaleString('vi-VN') + ' ₫';
    } catch (e) {}
}

async function quickTopupFromCheckout() {
    const user = typeof getAuthUser === 'function' ? getAuthUser() : JSON.parse(localStorage.getItem('nvidia_user') || 'null');
    const uid = user && user.id ? user.id : 1;
    const amt = Number(document.getElementById('chkQuickTopupAmount')?.value || 10000000);
    try {
        const res = await fetch('/api/settings/bank-wallet/topup', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: uid, amount: amt, note: 'Nạp tiền tự do tại Cổng Thanh Toán' })
        });
        const data = await res.json();
        if (res.ok) {
            __chkBankBalance = Number(data.bank_balance || 0);
            const balEl = document.getElementById('chkLiveBankBalanceText');
            if (balEl) balEl.textContent = __chkBankBalance.toLocaleString('vi-VN') + ' ₫';
            if (typeof notifyToast === 'function') notifyToast(data.message, 'success');
        }
    } catch (e) {}
}
window.quickTopupFromCheckout = quickTopupFromCheckout;

function generateCheckoutPurchaseOtp() {
    const pinInp = document.getElementById('chkPurchaseSecurityPin');
    if (pinInp) {
        pinInp.type = 'text';
        pinInp.value = '123456';
    }
    if (typeof notifyToast === 'function') {
        notifyToast('📲 Đã cấp Smart OTP Bảo mật Mua hàng (Mã xác thực: 123456)!', 'info');
    }
}
window.generateCheckoutPurchaseOtp = generateCheckoutPurchaseOtp;

async function initCheckoutPage() {
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get('mode') === 'mobile_app') {
        document.body.classList.add('mobile-app-sim-active');
    }
    if (urlParams.get('tab') === 'bank') {
        switchCheckoutMainTab('bank');
    }

    renderCartPage();
    syncLiveBankBalanceOnCheckout();

    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    if (user) {
        const nameInp = document.getElementById('chkCustomerName');
        if (nameInp && user.full_name) nameInp.value = user.full_name;
    }

    const uid = user ? user.id : 1;
    try {
        const [initRes, vRes] = await Promise.all([
            fetch(`/api/orders/checkout-init?user_id=${uid}`),
            fetch(`/api/vouchers/list?user_id=${uid}&active_only=1`)
        ]);
        if (initRes.ok) {
            const initData = await initRes.json();
            __chkUserCoins = Number(initData.coins ?? initData.user?.coins ?? 15000);
            const coinBadge = document.getElementById('chkAvailableCoinsBadge');
            if (coinBadge) coinBadge.textContent = __chkUserCoins.toLocaleString('vi-VN') + ' Xu';
        }
        if (vRes.ok) {
            const vData = await vRes.json();
            const list = (vData.home_vouchers || vData.vouchers || []).filter(v => !v.is_expired && !v.is_out_of_stock && !v.is_used);
            const sel = document.getElementById('chkVoucherSelect');
            if (sel) {
                sel.innerHTML = `<option value="">-- Chọn Voucher khả dụng (${list.length} mã) --</option>` + list.map(v => `
                    <option value="${v.code}">${v.code} — ${v.title || ('Giảm ' + formatVND(v.discount_value))} (Đơn từ ${formatVND(v.min_order_value || 0)})</option>
                `).join('');
            }
        }
    } catch (e) {}

    recalculateCheckoutTotals();
}

function onSelectSavedVoucher(code) {
    const inp = document.getElementById('chkVoucherCodeInput');
    if (inp) inp.value = code || '';
    if (code) {
        applyVoucherOnCheckout();
    } else {
        __chkVoucherDiscount = 0;
        __chkAppliedVoucherCode = '';
        recalculateCheckoutTotals();
    }
}

async function applyVoucherOnCheckout() {
    const inp = document.getElementById('chkVoucherCodeInput');
    const code = (inp ? inp.value : '').trim().toUpperCase();
    const msgEl = document.getElementById('chkVoucherStatusMsg');
    if (!code) {
        __chkVoucherDiscount = 0;
        __chkAppliedVoucherCode = '';
        recalculateCheckoutTotals();
        return;
    }

    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const cart = typeof getCart === 'function' ? getCart() : JSON.parse(localStorage.getItem('nvidia_cart') || '[]');

    try {
        const res = await fetch('/api/vouchers/apply', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: user ? user.id : 1,
                code: code,
                items: cart,
                subtotal: __chkSubtotalAmount,
                consume: false
            })
        });
        const data = await res.json();
        if (!res.ok) {
            __chkVoucherDiscount = 0;
            __chkAppliedVoucherCode = '';
            if (msgEl) {
                msgEl.className = 'small text-danger fw-bold mb-2';
                msgEl.textContent = '⚠️ ' + (data.error || 'Không thể áp dụng mã này!');
            }
            if (typeof notifyToast === 'function') notifyToast(data.error || 'Mã không hợp lệ!', 'warning');
            recalculateCheckoutTotals();
            return;
        }

        __chkVoucherDiscount = Number(data.discount_amount || 0);
        __chkAppliedVoucherCode = data.code || code;
        if (msgEl) {
            msgEl.className = 'small text-nvidia fw-bold mb-2';
            msgEl.textContent = '✅ ' + (data.message || `Đã áp dụng mã ${code}: Giảm ${formatVND(__chkVoucherDiscount)}!`);
        }
        if (typeof notifyToast === 'function') notifyToast(data.message || 'Đã áp dụng Voucher!', 'success');
        recalculateCheckoutTotals();
    } catch (e) {}
}

function recalculateCheckoutTotals() {
    let cart = typeof getCart === 'function' ? getCart() : JSON.parse(localStorage.getItem('nvidia_cart') || '[]');
    if (!cart.length) {
        cart = [{ id: 1, name: 'Card Đồ Họa NVIDIA GeForce RTX 4070 Super 12GB', price: 16890000, quantity: 1, unit: 'Chiếc', warranty: '36 tháng Chính hãng' }];
    }

    const listEl = document.getElementById('chkItemsSummaryList');
    let subtotal = 0;
    if (listEl) {
        listEl.innerHTML = cart.map(it => {
            const q = Math.max(1, parseInt(it.quantity || it.qty || 1, 10));
            const p = Number(it.price || 0);
            const line = q * p;
            subtotal += line;
            return `
                <div class="d-flex justify-content-between align-items-center border-bottom py-2 small">
                    <div class="pe-2">
                        <div class="fw-bold">${it.name} <span class="badge bg-dark">x${q}</span></div>
                        <small class="text-muted">ĐVT: ${it.unit || 'Chiếc'} • BH: ${it.warranty || '24 tháng'}</small>
                    </div>
                    <strong class="text-nvidia text-nowrap">${formatVND(line)}</strong>
                </div>
            `;
        }).join('');
    } else {
        cart.forEach(it => { subtotal += Number(it.price || 0) * Math.max(1, parseInt(it.quantity || it.qty || 1, 10)); });
    }

    __chkSubtotalAmount = subtotal;
    const afterVoucher = Math.max(0, subtotal - __chkVoucherDiscount);
    const useCoins = document.getElementById('chkUseCoinsSwitch')?.checked;
    const coinsDiscount = useCoins ? Math.min(__chkUserCoins, Math.floor(afterVoucher * 0.5)) : 0;
    __chkFinalPayable = Math.max(0, afterVoucher - coinsDiscount);

    const setTxt = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    setTxt('chkSubtotalText', formatVND(subtotal));
    setTxt('chkAppliedVoucherCodeLabel', __chkAppliedVoucherCode || 'Chưa chọn');
    setTxt('chkVoucherDiscountText', '-' + formatVND(__chkVoucherDiscount));
    setTxt('chkCoinsDiscountText', '-' + formatVND(coinsDiscount));
    setTxt('chkFinalTotalText', formatVND(__chkFinalPayable));
    setTxt('transferAmountText', formatVND(__chkFinalPayable));
    setTxt('nvxBankRefCode', __chkTempRefCode);

    renderNvidiaPayDynamicQr();
}

function renderNvidiaPayDynamicQr() {
    const qrBox = document.getElementById('vietQrDynamicBox');
    if (!qrBox || typeof QRCode === 'undefined') return;
    const qrPayload = `NVXPAY|888899992026|${Math.round(__chkFinalPayable)}|${__chkTempRefCode}`;
    qrBox.innerHTML = '';
    try {
        new QRCode(qrBox, {
            text: qrPayload,
            width: 148,
            height: 148,
            colorDark: "#000000",
            colorLight: "#ffffff",
            correctLevel: QRCode.CorrectLevel.L
        });
    } catch (e) {}
}

let __chkCamStream = null;
let __chkCamTimer = null;

async function startCheckoutCameraQr() {
    const box = document.getElementById('checkoutCameraQrBox');
    const video = document.getElementById('checkoutQrVideoEl');
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        if (typeof notifyToast === 'function') notifyToast('Trình duyệt không hỗ trợ mở Camera trực tiếp, đang chạy quét xác thực QR!', 'info');
        await confirmSimulatedBankTransfer();
        return;
    }
    try {
        __chkCamStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
        video.srcObject = __chkCamStream;
        await video.play();
        box?.classList.remove('d-none');
        if (typeof notifyToast === 'function') notifyToast('🎥 Đã mở Camera! Đưa mã QR vào khung hình để thanh toán...', 'info');

        const canvas = document.getElementById('checkoutQrCanvasEl');
        const ctx = canvas.getContext('2d');
        __chkCamTimer = setInterval(async () => {
            if (video.readyState !== video.HAVE_ENOUGH_DATA) return;
            canvas.width = video.videoWidth || 320;
            canvas.height = video.videoHeight || 220;
            ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
            if (typeof jsQR === 'function') {
                const imgData = ctx.getImageData(0, 0, canvas.width, canvas.height);
                const code = jsQR(imgData.data, imgData.width, imgData.height);
                if (code && code.data) {
                    stopCheckoutCameraQr();
                    await confirmSimulatedBankTransfer(code.data);
                }
            }
        }, 300);
    } catch (err) {
        if (typeof notifyToast === 'function') {
            notifyToast('⚠️ Quyền Camera bị từ chối hoặc thiết bị không có Camera (' + err.message + '). Vui lòng tải ảnh QR hoặc bấm nút Quét QR bên cạnh!', 'warning');
        }
    }
}
window.startCheckoutCameraQr = startCheckoutCameraQr;

function stopCheckoutCameraQr() {
    if (__chkCamTimer) {
        clearInterval(__chkCamTimer);
        __chkCamTimer = null;
    }
    if (__chkCamStream) {
        __chkCamStream.getTracks().forEach(t => t.stop());
        __chkCamStream = null;
    }
    document.getElementById('checkoutCameraQrBox')?.classList.add('d-none');
}
window.stopCheckoutCameraQr = stopCheckoutCameraQr;

async function confirmSimulatedBankTransfer(scannedQrPayload = '') {
    const user = typeof getAuthUser === 'function' ? getAuthUser() : JSON.parse(localStorage.getItem('nvidia_user') || 'null');
    const uid = user && user.id ? user.id : 13;
    const pinVal = document.getElementById('chkPurchaseSecurityPin')?.value.trim() || '123456';
    const escrowChecked = document.getElementById('chkEscrowProtectionCheck');
    if (escrowChecked && !escrowChecked.checked) {
        if (typeof notifyToast === 'function') notifyToast('⚠️ Vui lòng tích chọn Bảo lãnh Escrow để bảo vệ giao dịch!', 'warning');
        return false;
    }

    let cart = typeof getCart === 'function' ? getCart() : JSON.parse(localStorage.getItem('nvidia_cart') || '[]');
    if (!cart.length) {
        cart = [{ id: 1, name: 'Card Đồ Họa NVIDIA GeForce RTX 4070 Super 12GB', price: 16890000, quantity: 1 }];
    }
    const useCoins = document.getElementById('chkUseCoinsSwitch')?.checked;
    const afterVoucher = Math.max(0, __chkSubtotalAmount - __chkVoucherDiscount);
    const coinsDiscount = useCoins ? Math.min(__chkUserCoins, Math.floor(afterVoucher * 0.5)) : 0;

    try {
        const res = await fetch('/api/settings/bank-wallet/pay-order', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: uid,
                amount: __chkFinalPayable,
                items: cart,
                voucher_discount: __chkVoucherDiscount,
                coins_discount: coinsDiscount,
                security_pin: pinVal,
                qr_payload: scannedQrPayload || `NVXPAY|888899992026|${Math.round(__chkFinalPayable)}|${__chkTempRefCode}`,
                order_ref: __chkTempRefCode
            })
        });
        const data = await res.json();
        const statusEl = document.getElementById('qrScanStatusText');
        const badge = document.getElementById('transferConfirmBadge');
        const codeEl = document.getElementById('qrScannedInvoiceCode');
        const autoAmtEl = document.getElementById('qrScannedAmountAuto');

        if (!res.ok || !data.ok) {
            window.__bankTransferConfirmed = false;
            if (badge) {
                badge.className = 'badge bg-danger p-2';
                badge.textContent = '❌ Chuyển khoản thất bại (' + (data.transfer_status || 'REJECTED') + ')';
            }
            if (codeEl) codeEl.textContent = 'BỊ TỪ CHỐI';
            if (autoAmtEl) autoAmtEl.textContent = 'Không thành công';
            if (statusEl) {
                statusEl.className = 'small text-danger fw-bold';
                statusEl.textContent = data.error || 'Chuyển khoản không thành công!';
            }
            if (typeof notifyToast === 'function') notifyToast(data.error || 'Chuyển khoản thất bại!', 'warning');
            return false;
        }

        window.__bankTransferConfirmed = true;
        __chkBankBalance = Number(data.bank_balance || 0);
        const balEl = document.getElementById('chkLiveBankBalanceText');
        if (balEl) balEl.textContent = __chkBankBalance.toLocaleString('vi-VN') + ' ₫';
        const hdrBtn = document.getElementById('headerBankBalanceBtn');
        if (hdrBtn) hdrBtn.innerHTML = `🏦 ${(__chkBankBalance / 1000000).toFixed(1)}Tr ₫`;

        const paidFormatted = formatVND(data.paid_amount || __chkFinalPayable);
        const invCode = data.tx_code || 'NVX-QR-OK';
        if (badge) {
            badge.className = 'badge bg-success p-2';
            badge.textContent = '✅ Chuyển khoản QR Thành Công & Đã Trừ Số Dư';
        }
        if (codeEl) codeEl.textContent = invCode;
        if (autoAmtEl) autoAmtEl.textContent = `Thành công (${paidFormatted})`;
        if (statusEl) {
            statusEl.className = 'small text-nvidia fw-bold';
            statusEl.textContent = data.message;
        }
        if (typeof notifyToast === 'function') {
            notifyToast(data.message, 'success');
        }
        return true;
    } catch (e) {
        return false;
    }
}

function scanUploadedBillReceipt(fileInput) {
    if (!fileInput || !fileInput.files || !fileInput.files.length) return;
    confirmSimulatedBankTransfer();
}

function toggleMobileShoppingAppMode() {
    if (typeof window.toggleMobileShoppingAppMode === 'function' && window.toggleMobileShoppingAppMode !== toggleMobileShoppingAppMode) {
        window.toggleMobileShoppingAppMode();
        return;
    }
    const isNowMob = document.body.classList.toggle('mobile-app-sim-active');
    sessionStorage.setItem('nvx_mobile_app_mode', isNowMob ? '1' : '0');
    if (typeof window.renderContextAwareMobileShell === 'function') {
        window.renderContextAwareMobileShell();
    }
}

async function submitCheckoutOrder(e) {
    if (e && e.preventDefault) e.preventDefault();
    const payMethod = document.getElementById('chkPaymentMethod')?.value || 'nvidia_qr';
    if (payMethod === 'nvidia_qr' && !window.__bankTransferConfirmed) {
        const paidOk = await confirmSimulatedBankTransfer();
        if (!paidOk) return;
    }

    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    let cart = typeof getCart === 'function' ? getCart() : JSON.parse(localStorage.getItem('nvidia_cart') || '[]');
    if (!cart.length) {
        cart = [{ id: 1, name: 'Card Đồ Họa NVIDIA GeForce RTX 4070 Super 12GB', price: 16890000, quantity: 1 }];
    }

    if (__chkAppliedVoucherCode) {
        try {
            await fetch('/api/vouchers/apply', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    user_id: user ? user.id : 1,
                    code: __chkAppliedVoucherCode,
                    items: cart,
                    subtotal: __chkSubtotalAmount,
                    consume: true
                })
            });
        } catch (err) {}
    }

    const payload = {
        user_id: user ? user.id : 1,
        customer_name: document.getElementById('chkCustomerName')?.value.trim() || 'Nguyễn Văn Khách',
        phone: document.getElementById('chkCustomerPhone')?.value.trim() || '0988777666',
        shipping_address: document.getElementById('chkShippingAddress')?.value.trim() || 'Hà Nội',
        payment_method: payMethod,
        voucher_code: __chkAppliedVoucherCode,
        use_coins: Boolean(document.getElementById('chkUseCoinsSwitch')?.checked),
        total_amount: __chkFinalPayable,
        items: cart
    };

    try {
        const res = await fetch('/api/orders/checkout', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        const newOrderId = data.order_id || data.id || 1;
        const nvxCode = `NVX-${String(newOrderId).padStart(4, '0')}`;

        localStorage.setItem('nvidia_cart', '[]');
        if (typeof updateCartBadge === 'function') updateCartBadge();

        const banner = document.getElementById('checkoutSuccessBanner');
        if (banner) {
            banner.classList.remove('d-none');
            banner.innerHTML = `
                <div class="fw-bold text-nvidia mb-1">🎉 ĐẶT HÀNG BẢO MẬT THÀNH CÔNG — MÃ VẬN ĐƠN ${nvxCode}!</div>
                <div class="small mb-2">Đơn hàng <strong>#NVD-2611-${String(newOrderId).padStart(4, '0')}</strong> đã được khấu trừ và bảo lãnh bởi Quỹ Nvidia Escrow.</div>
                <div class="d-flex flex-wrap gap-2">
                    <a href="/services/seller/order-detail.html?id=${newOrderId}" class="btn btn-nvidia btn-sm fw-bold">🧾 Mở Phiếu Vận Đơn QR (URL Riêng)</a>
                    <a href="/services/order_tracking/tracking.html?id=${newOrderId}" class="btn btn-outline-info btn-sm">🚚 Theo Dõi Hành Trình NVX</a>
                </div>
            `;
        }
        if (typeof notifyToast === 'function') {
            notifyToast(`🎉 Đặt hàng thành công! Mã vận đơn: ${nvxCode}`, 'success');
        }
    } catch (err) {}
}

document.addEventListener('DOMContentLoaded', initCheckoutPage);
