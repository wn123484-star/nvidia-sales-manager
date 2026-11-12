let __chkCartItems = [];
let __chkUserWallet = { bank_balance: 25000000, coins: 25000 };
let __chkAvailableVouchers = [];
let __chkAppliedVoucher = null;
let __chkComputedTotals = { subtotal: 0, shipping: 30000, voucherDiscount: 0, coinsDiscount: 0, finalTotal: 0 };
let __chkActiveQrToken = '';
let __chkIsCurrentQrPaid = false;
let __chkPaidReceiptData = null;

function getCheckoutUserId() {
    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    if (user && user.id) return user.id;
    return typeof getLoggedInUserIdForStreak === 'function' ? getLoggedInUserIdForStreak() : 13;
}

function generateSessionQrToken() {
    const uid = getCheckoutUserId();
    const savedTok = sessionStorage.getItem('nvx_active_checkout_qr_token');
    if (savedTok) return savedTok;
    const newTok = `QR-NVD-${uid}-${Date.now().toString().slice(-6)}`;
    sessionStorage.setItem('nvx_active_checkout_qr_token', newTok);
    return newTok;
}

async function initCheckoutPage() {
    const u = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const uid = getCheckoutUserId();

    if (u) {
        const nameInp = document.getElementById('chkCustomerName');
        const phoneInp = document.getElementById('chkCustomerPhone');
        if (nameInp && (u.full_name || u.username)) nameInp.value = u.full_name || u.username;
        if (phoneInp && u.phone) phoneInp.value = u.phone;
    }

    __chkCartItems = typeof getCart === 'function' ? getCart() : [];
    if (!__chkCartItems.length) {
        try {
            const pRes = await fetch('/api/home/products?sort_by=popular');
            const pData = await pRes.json();
            if (pData.products && pData.products.length) {
                const sample = pData.products[0];
                __chkCartItems = [{
                    id: sample.id,
                    product_id: sample.id,
                    name: sample.name,
                    price: Number(sample.price || 1590000),
                    quantity: 1,
                    unit: sample.unit || 'Chiếc',
                    warranty: sample.warranty || '36 tháng',
                    image_url: sample.image_url || '/assets/icons/icon.png'
                }];
            }
        } catch (e) {}
    }

    __chkActiveQrToken = generateSessionQrToken();
    const tokEl = document.getElementById('chkQrTokenText');
    if (tokEl) tokEl.textContent = `Mã QR: ${__chkActiveQrToken}`;

    try {
        const [wRes, vRes] = await Promise.all([
            fetch(`/api/settings/bank-wallet?user_id=${uid}`),
            fetch(`/api/vouchers/list?user_id=${uid}&active_only=1`)
        ]);
        if (wRes.ok) {
            __chkUserWallet = await wRes.json();
        }
        if (vRes.ok) {
            const vData = await vRes.json();
            __chkAvailableVouchers = vData.vouchers || vData.home_vouchers || [];
        }
    } catch (e) {}

    renderCheckoutCartItems();
    populateCheckoutVouchersDropdown();
    recalculateCheckoutTotals();
    await checkIfCurrentQrTokenAlreadyPaid();
}

function renderCheckoutCartItems() {
    const box = document.getElementById('chkCartItemsList');
    const badge = document.getElementById('chkItemsCountBadge');
    if (!box) return;

    const totalQty = __chkCartItems.reduce((s, i) => s + Math.max(1, parseInt(i.quantity || i.qty || 1, 10)), 0);
    if (badge) badge.textContent = `${totalQty} sản phẩm`;

    box.innerHTML = __chkCartItems.map((item, idx) => {
        const qty = Math.max(1, parseInt(item.quantity || item.qty || 1, 10));
        const price = Number(item.price || 0);
        const imgUrl = typeof getProductImageUrl === 'function' ? getProductImageUrl(item) : (item.image_url || '/assets/icons/icon.png');
        return `
            <div class="d-flex align-items-center justify-content-between p-2 rounded-3 border mb-2">
                <div class="d-flex align-items-center gap-2 text-truncate pe-2">
                    <img src="${imgUrl}" style="width:48px;height:48px;object-fit:cover;" class="rounded border flex-shrink-0">
                    <div class="text-truncate">
                        <div class="fw-bold small text-truncate">${item.name}</div>
                        <small class="text-muted">ĐVT: ${item.unit || 'Chiếc'} • BH: ${item.warranty || '36 tháng'} • SL: <strong>x${qty}</strong></small>
                    </div>
                </div>
                <div class="text-end flex-shrink-0">
                    <div class="fw-bold text-nvidia small">${formatVND(price * qty)}</div>
                    <small class="text-muted" style="font-size:10.5px;">${formatVND(price)} / ${item.unit || 'Chiếc'}</small>
                </div>
            </div>
        `;
    }).join('');
}

function populateCheckoutVouchersDropdown() {
    const sel = document.getElementById('chkVoucherSelect');
    if (!sel) return;
    sel.innerHTML = `<option value="">-- Chọn mã giảm giá trong Ví (${__chkAvailableVouchers.length} mã) --</option>` +
        __chkAvailableVouchers.map(v => `<option value="${v.code}">${v.code} — Giảm ${formatVND(v.discount_value || 50000)}${v.product_id ? ' cho sản phẩm được chọn' : ''} (Đơn từ ${formatVND(v.min_order_value || 0)})</option>`).join('');
}

function onSelectCheckoutVoucher(code) {
    const inp = document.getElementById('chkVoucherCodeInput');
    if (inp) inp.value = code || '';
    if (code) applyCheckoutVoucherCode();
    else {
        __chkAppliedVoucher = null;
        document.getElementById('chkVoucherAppliedMsg')?.classList.add('d-none');
        recalculateCheckoutTotals();
    }
}

async function applyCheckoutVoucherCode() {
    const code = (document.getElementById('chkVoucherCodeInput')?.value || '').trim().toUpperCase();
    const msgEl = document.getElementById('chkVoucherAppliedMsg');
    if (!code) return;

    const subtotal = __chkCartItems.reduce((s, i) => s + Number(i.price || 0) * Math.max(1, parseInt(i.quantity || i.qty || 1, 10)), 0);
    try {
        const res = await fetch('/api/vouchers/apply', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                code,
                user_id: getCheckoutUserId(),
                items: __chkCartItems,
                order_total: subtotal,
                subtotal
            })
        });
        const data = await res.json();
        if (res.ok && (data.valid || data.discount_amount !== undefined)) {
            __chkAppliedVoucher = {
                code: code,
                discount_amount: Number(data.discount_amount || data.discount_value || 50000)
            };
            if (msgEl) {
                msgEl.className = 'small text-nvidia fw-bold mt-2';
                msgEl.textContent = `✔ Đã áp dụng mã [${code}]: Giảm trực tiếp ${formatVND(__chkAppliedVoucher.discount_amount)}${data.product_id ? ' cho sản phẩm được chọn' : ''}!`;
                msgEl.classList.remove('d-none');
            }
        } else {
            __chkAppliedVoucher = null;
            if (msgEl) {
                msgEl.className = 'small text-warning fw-bold mt-2';
                msgEl.textContent = data.error || `⚠️ Mã [${code}] chưa đủ điều kiện hoặc đã hết lượt!`;
                msgEl.classList.remove('d-none');
            }
        }
    } catch (e) {
        __chkAppliedVoucher = null;
        if (msgEl) {
            msgEl.className = 'small text-warning fw-bold mt-2';
            msgEl.textContent = 'Không thể xác thực mã giảm giá lúc này. Vui lòng thử lại.';
            msgEl.classList.remove('d-none');
        }
    }
    recalculateCheckoutTotals();
}

function recalculateCheckoutTotals() {
    const subtotal = __chkCartItems.reduce((s, i) => s + Number(i.price || 0) * Math.max(1, parseInt(i.quantity || i.qty || 1, 10)), 0);
    const shipping = Number(document.getElementById('chkShippingCarrier')?.value || 30000);
    const voucherDiscount = __chkAppliedVoucher ? Number(__chkAppliedVoucher.discount_amount || 0) : 0;

    const availCoins = Number(__chkUserWallet.coins ?? 25000);
    const useCoins = Boolean(document.getElementById('chkUseCoinsToggle')?.checked);
    const coinsDiscount = useCoins ? Math.min(availCoins, Math.round(subtotal * 0.1)) : 0;

    const finalTotal = Math.max(0, subtotal + shipping - voucherDiscount - coinsDiscount);
    __chkComputedTotals = { subtotal, shipping, voucherDiscount, coinsDiscount, finalTotal };

    const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
    setTxt('chkBankBalanceText', formatVND(__chkUserWallet.bank_balance ?? 25000000));
    setTxt('chkAvailableCoinsText', availCoins.toLocaleString('vi-VN'));
    setTxt('chkSubtotalAmount', formatVND(subtotal));
    setTxt('chkShippingFeeAmount', formatVND(shipping));
    setTxt('chkVoucherDiscountAmount', '-' + formatVND(voucherDiscount));
    setTxt('chkCoinsDiscountAmount', '-' + formatVND(coinsDiscount));
    setTxt('chkFinalTotalAmount', formatVND(finalTotal));

    renderCheckoutQrCanvas();
}

function renderCheckoutQrCanvas() {
    const qrBox = document.getElementById('checkoutQrCanvasBox');
    if (!qrBox || typeof QRCode === 'undefined') return;
    qrBox.innerHTML = '';
    const qrPayload = `NVX_PAY|TOKEN:${__chkActiveQrToken}|AMT:${__chkComputedTotals.finalTotal}|ACC:888899992026`;
    new QRCode(qrBox, {
        text: qrPayload,
        width: 156,
        height: 156,
        colorDark: '#090d16',
        colorLight: '#ffffff',
        correctLevel: QRCode.CorrectLevel.M
    });
}

function onChangePaymentMethod(methodVal) {
    const btn = document.getElementById('btnMainCheckoutAction');
    if (! btn) return;
    if (methodVal === 'COD_ESCROW') {
        btn.innerHTML = '📦 Đặt Hàng COD Đồng Kiểm &amp; Khởi Tạo Vận Đơn Ngay';
    } else {
        btn.innerHTML = '🔍 Quét &amp; Kiểm Tra Hóa Đơn Chuyển Khoản (Bước 1)';
    }
}
window.onChangePaymentMethod = onChangePaymentMethod;

/* ==========================================================================
   QUY TRÌNH QUÉT MÃ QR 3 BƯỚC CHUẨN NGÂN HÀNG & CHỐNG TRỪ TIỀN LẶP LẠI
   - Bước 1: Quét tia Laser nhận diện mã QR & kiểm tra trạng thái PAID trên SQLite
   - Bước 2: Mở Phiếu Xác Nhận Chuyển Khoản (Kiểm tra số dư + Nhập PIN 6 số)
   - Bước 3: Bấm Xác Nhận -> Trừ tiền 1 lần duy nhất -> Tự động báo ĐÃ THANH TOÁN
   ========================================================================== */

async function checkIfCurrentQrTokenAlreadyPaid() {
    if (!__chkActiveQrToken) return false;
    try {
        const res = await fetch(`/api/settings/bank-wallet/qr-status?qr_token=${encodeURIComponent(__chkActiveQrToken)}`);
        if (!res.ok) return false;
        const data = await res.json();
        if (data.is_paid || data.status === 'PAID') {
            markQrAsPaidUI(data);
            return true;
        }
    } catch (e) {}
    return false;
}

function markQrAsPaidUI(paidInfo) {
    __chkIsCurrentQrPaid = true;
    __chkPaidReceiptData = paidInfo;

    const overlay = document.getElementById('chkQrPaidOverlay');
    const overlaySub = document.getElementById('chkQrPaidOverlaySub');
    const statusBadge = document.getElementById('chkQrStatusBadge');
    const stepHint = document.getElementById('chkQrScanStepHint');
    const btnScan = document.getElementById('btnSimulateScanQr');
    const btnMain = document.getElementById('btnMainCheckoutAction');

    if (overlay) overlay.classList.remove('d-none');
    if (overlaySub) {
        overlaySub.innerHTML = `Mã GD: <strong>${paidInfo.tx_code || 'NVX-PAID'}</strong> • Đơn <strong>#NVD-${paidInfo.order_id || 1}</strong> đã thanh toán xong.<br>Hệ thống khóa mã QR này để không trừ tiền lần 2!`;
    }
    if (statusBadge) {
        statusBadge.className = 'badge bg-success font-monospace';
        statusBadge.textContent = '✅ ĐÃ THANH TOÁN (KHÓA QR)';
    }
    if (stepHint) {
        stepHint.innerHTML = `<span class="text-nvidia fw-bold">🛡️ Hóa đơn QR này đã thanh toán hoàn tất! Nếu bạn bấm quét lại, hệ thống sẽ báo đã thanh toán và không trừ tiền nữa.</span>`;
    }
    if (btnScan) {
        btnScan.className = 'btn btn-success btn-sm fw-bold px-3 py-2';
        btnScan.innerHTML = '✅ Đã Thanh Toán (Bấm thử quét lại kiểm tra chống trừ lặp)';
    }
    if (btnMain) {
        btnMain.className = 'btn btn-outline-success w-100 fw-bold py-2 fs-6';
        btnMain.innerHTML = '🔄 Tạo Phiên Đơn Hàng Mới (Mở Khóa QR Mới)';
        btnMain.onclick = resetNewQrPaymentSession;
    }

    const receiptSec = document.getElementById('orderSuccessReceiptSection');
    if (receiptSec) {
        receiptSec.classList.remove('d-none');
        const oid = paidInfo.order_id || 1;
        const tCode = paidInfo.tracking_code || `NVX-${String(oid).padStart(4, '0')}`;
        const txEl = document.getElementById('receiptTxCodeBadge');
        if (txEl) txEl.textContent = `Mã GD: ${paidInfo.tx_code || 'NVX-PAID'} • Vận đơn: ${tCode}`;
        const titleEl = document.getElementById('receiptOrderTitle');
        if (titleEl) titleEl.textContent = `🎉 Đơn hàng #NVD-2611-${String(oid).padStart(4, '0')} đã thanh toán thành công!`;
        const trackBtn = document.getElementById('receiptTrackOrderBtn');
        if (trackBtn) trackBtn.href = `/services/order_tracking/tracking.html?code=${encodeURIComponent(tCode)}`;
        const wbBtn = document.getElementById('receiptQrWaybillBtn');
        if (wbBtn) wbBtn.href = `/services/seller/order-detail.html?id=${encodeURIComponent(oid)}`;
    }
}

function resetNewQrPaymentSession() {
    sessionStorage.removeItem('nvx_active_checkout_qr_token');
    __chkIsCurrentQrPaid = false;
    __chkPaidReceiptData = null;
    window.location.reload();
}
window.resetNewQrPaymentSession = resetNewQrPaymentSession;

async function startStep1ScanQrCode(triggerSource = 'simulate', fileInputEl = null) {
    const payMethod = document.getElementById('chkPaymentMethod')?.value || 'NVIDIA_PAY_QR';
    if (payMethod === 'COD_ESCROW' && triggerSource === 'direct_btn') {
        await submitCodOrderDirectly();
        return;
    }

    const laser = document.getElementById('chkLaserBeam');
    const hint = document.getElementById('chkQrScanStepHint');
    const statusBadge = document.getElementById('chkQrStatusBadge');

    if (laser) laser.classList.remove('d-none');
    if (statusBadge) {
        statusBadge.className = 'badge bg-info text-dark font-monospace';
        statusBadge.textContent = '🔍 Đang quét tia Laser QR...';
    }
    if (hint) {
        hint.innerHTML = `<span class="text-info fw-bold">⏳ Camera AI đang giải mã thông tin hóa đơn [${__chkActiveQrToken}] và kiểm tra lịch sử thanh toán...</span>`;
    }

    await new Promise(r => setTimeout(r, 950));
    if (laser) laser.classList.add('d-none');
    if (fileInputEl) fileInputEl.value = '';

    const uid = getCheckoutUserId();

    try {
        const res = await fetch('/api/settings/bank-wallet/qr-inspect', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: uid,
                qr_token: __chkActiveQrToken,
                amount: __chkComputedTotals.finalTotal,
                description: `Thanh toán đơn hàng Nivida (${__chkCartItems.length} sản phẩm)`
            })
        });
        const data = await res.json();

        /* NẾU MÃ QR ĐÃ ĐƯỢC THANH TOÁN TRƯỚC ĐÓ -> CHẶN NGAY, KHÔNG MỞ FORM TRỪ TIỀN LẦN 2 */
        if (data.already_paid || data.status === 'PAID') {
            markQrAsPaidUI(data);
            if (typeof notifyToast === 'function') {
                notifyToast(data.message || '🛡️ Mã QR này đã được thanh toán rồi! Không trừ tiền lần 2.', 'warning');
            }
            document.getElementById('orderSuccessReceiptSection')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
            return;
        }

        /* NẾU CHƯA THANH TOÁN -> MỞ MODAL BƯỚC 2 ĐỂ NGƯỜI DÙNG KIỂM TRA & BẤM XÁC NHẬN CHUYỂN */
        if (statusBadge) {
            statusBadge.className = 'badge bg-warning text-dark font-monospace';
            statusBadge.textContent = '📋 Chờ xác nhận chuyển (Bước 2)';
        }
        if (hint) {
            hint.innerHTML = `<span class="text-warning fw-bold">✔ Đã nhận diện hóa đơn ${formatVND(data.amount)}! Vui lòng bấm [Xác Nhận Chuyển Tiền] trên hộp thoại.</span>`;
        }

        const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
        setTxt('modalQrTokenText', data.qr_token || __chkActiveQrToken);
        setTxt('modalCurrentBalanceText', formatVND(data.current_balance ?? 25000000));
        setTxt('modalTransferAmountText', formatVND(data.amount ?? __chkComputedTotals.finalTotal));
        setTxt('modalBalanceAfterText', formatVND(data.balance_after ?? 0));

        document.getElementById('modalTransferErrorAlert')?.classList.add('d-none');
        document.getElementById('step2ConfirmTransferModal')?.classList.remove('d-none');
    } catch (err) {
        if (typeof notifyToast === 'function') notifyToast('Lỗi khi kiểm tra mã QR!', 'warning');
    }
}
window.startStep1ScanQrCode = startStep1ScanQrCode;

function closeStep2ConfirmModal() {
    document.getElementById('step2ConfirmTransferModal')?.classList.add('d-none');
}
window.closeStep2ConfirmModal = closeStep2ConfirmModal;

async function submitStep3ConfirmTransfer(e) {
    if (e && e.preventDefault) e.preventDefault();
    const btn = document.getElementById('btnStep3FinalPay');
    const errBox = document.getElementById('modalTransferErrorAlert');
    const pinVal = (document.getElementById('modalPurchasePinInput')?.value || '').trim();

    if (btn) {
        btn.disabled = true;
        btn.textContent = '⏳ Đang xử lý giao dịch nguyên tử...';
    }
    if (errBox) errBox.classList.add('d-none');

    const uid = getCheckoutUserId();

    const payload = {
        user_id: uid,
        qr_token: __chkActiveQrToken,
        amount: __chkComputedTotals.finalTotal,
        purchase_pin: pinVal,
        customer_name: document.getElementById('chkCustomerName')?.value.trim() || 'Nguyễn Văn Khách',
        phone: document.getElementById('chkCustomerPhone')?.value.trim() || '0988777666',
        shipping_address: document.getElementById('chkShippingAddress')?.value.trim() || 'Hà Nội',
        voucher_code: __chkAppliedVoucher ? __chkAppliedVoucher.code : '',
        voucher_discount: __chkComputedTotals.voucherDiscount,
        shipping_fee: __chkComputedTotals.shipping,
        coins_used: __chkComputedTotals.coinsDiscount,
        items: __chkCartItems
    };

    try {
        const res = await fetch('/api/settings/bank-wallet/qr-confirm-pay', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();

        if (!res.ok || data.ok === false) {
            if (data.already_paid) {
                closeStep2ConfirmModal();
                markQrAsPaidUI(data);
                if (typeof notifyToast === 'function') notifyToast(data.error, 'warning');
                return;
            }
            if (errBox) {
                errBox.textContent = data.error || 'Không thể thực hiện giao dịch!';
                errBox.classList.remove('d-none');
            }
            return;
        }

        /* Thành công: Cập nhật số dư Ví, xóa giỏ hàng tạm, đóng Modal và khóa mã QR sang trạng thái ĐÃ THANH TOÁN */
        __chkUserWallet.bank_balance = data.bank_balance;
        __chkUserWallet.coins = data.coins;
        const balEl = document.getElementById('chkBankBalanceText');
        if (balEl) balEl.textContent = formatVND(data.bank_balance);
        const hdrCoins = document.getElementById('headerUserCoinsBadge');
        if (hdrCoins && data.coins !== undefined) hdrCoins.textContent = `🪙 ${Number(data.coins).toLocaleString('vi-VN')} Xu`;

        if (typeof saveCart === 'function') saveCart([]);
        closeStep2ConfirmModal();
        markQrAsPaidUI(data);

        if (typeof notifyToast === 'function') {
            notifyToast(data.message, 'success');
        }
        document.getElementById('orderSuccessReceiptSection')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (err) {
        if (errBox) {
            errBox.textContent = 'Lỗi kết nối khi xác nhận thanh toán!';
            errBox.classList.remove('d-none');
        }
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.textContent = '💸 Xác Nhận Chuyển Tiền Ngay (Bước 3)';
        }
    }
}
window.submitStep3ConfirmTransfer = submitStep3ConfirmTransfer;

async function submitCodOrderDirectly() {
    const uid = getCheckoutUserId();
    try {
        const res = await fetch('/api/settings/bank-wallet/qr-confirm-pay', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: uid,
                qr_token: __chkActiveQrToken,
                amount: 0,
                purchase_pin: '123456',
                customer_name: document.getElementById('chkCustomerName')?.value.trim() || 'Nguyễn Văn Khách',
                phone: document.getElementById('chkCustomerPhone')?.value.trim() || '0988777666',
                shipping_address: document.getElementById('chkShippingAddress')?.value.trim() || 'Hà Nội',
                voucher_code: __chkAppliedVoucher ? __chkAppliedVoucher.code : '',
                voucher_discount: __chkComputedTotals.voucherDiscount,
                shipping_fee: __chkComputedTotals.shipping,
                items: __chkCartItems
            })
        });
        const data = await res.json();
        if (typeof saveCart === 'function') saveCart([]);
        markQrAsPaidUI(data);
        if (typeof notifyToast === 'function') {
            notifyToast('📦 Đã khởi tạo đơn hàng COD Đồng kiểm thành công!', 'success');
        }
        document.getElementById('orderSuccessReceiptSection')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (e) {}
}

document.addEventListener('DOMContentLoaded', initCheckoutPage);