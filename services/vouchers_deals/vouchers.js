document.addEventListener('DOMContentLoaded', loadVouchersPage);

async function loadVouchersPage() {
    const user = getAuthUser();
    const params = new URLSearchParams(window.location.search);
    const walletView = params.get('view') === 'wallet';
    const heading = document.querySelector('main h4');
    const description = document.querySelector('main .bg-surface small');
    const viewActions = document.getElementById('voucherViewActions');
    const voucherGrid = document.getElementById('voucherListGrid');

    if (heading) heading.textContent = walletView ? 'Ví Voucher của tôi' : '🎟️ TRUNG TÂM MÃ GIẢM GIÁ & VOUCHER TOÀN SÀN';
    if (description) description.textContent = walletView
        ? 'Các voucher còn hạn đã lưu trong tài khoản này.'
        : 'Lưu mã về Ví Voucher của bạn để sử dụng giảm giá trực tiếp khi thanh toán';
    if (viewActions) {
        viewActions.innerHTML = walletView
            ? '<a href="/services/vouchers_deals/vouchers.html" class="btn btn-outline-secondary btn-sm">Xem tất cả voucher</a>'
            : user ? '<a href="/services/vouchers_deals/vouchers.html?view=wallet" class="btn btn-outline-secondary btn-sm">Ví Voucher của tôi</a>' : '';
    }

    if (walletView && !user) {
        const returnPath = `${window.location.pathname}${window.location.search}`;
        voucherGrid.innerHTML = `<div class="col-12"><div class="alert alert-warning">Vui lòng <a href="/services/auth/auth.html?next=${encodeURIComponent(returnPath)}">đăng nhập</a> để xem voucher đã lưu trong tài khoản.</div></div>`;
        return;
    }

    const listParams = new URLSearchParams({ user_id: user ? user.id : '' });
    if (walletView) listParams.set('view', 'wallet');
    const res = await fetch(`/api/vouchers/list?${listParams}`);
    const data = await res.json();
    if (!res.ok) {
        voucherGrid.innerHTML = `<div class="col-12"><div class="alert alert-warning">${escapeVoucherHtml(data.error || 'Không thể tải Ví Voucher.')}</div></div>`;
        return;
    }
    const savedSet = new Set(data.saved_codes || []);

    voucherGrid.innerHTML = (data.vouchers || []).map(v => {
        const pct = v.total_limit > 0
            ? Math.min(100, Math.round((v.used_count / v.total_limit) * 100))
            : 100;
        const isSaved = savedSet.has(v.code);
        const isActive = v.status === 'active';
        const statusText = isActive ? 'Đang áp dụng' : v.status === 'expired' ? 'Đã hết hạn' : 'Đã hết lượt';
        return `
            <div class="col-md-6">
                <div class="bg-surface border p-3 voucher-card d-flex justify-content-between align-items-center gap-3">
                    <div class="flex-fill">
                        <span class="badge ${isActive ? 'bg-nvidia' : 'bg-secondary'} mb-1">${escapeVoucherHtml(v.code)}</span>
                        <span class="badge ${isActive ? 'bg-success' : 'bg-secondary'} mb-1">${statusText}</span>
                        <h6 class="fw-bold mb-1">${escapeVoucherHtml(v.title)}</h6>
                        <div class="small text-muted mb-2">Giảm <strong>${formatVND(v.discount_value)}</strong> cho đơn tối thiểu ${formatVND(v.min_order_value)}</div>
                        <div class="progress" style="height: 6px;">
                            <div class="progress-bar bg-nvidia" style="width: ${pct}%"></div>
                        </div>
                        <small class="text-muted" style="font-size:0.72rem;">Đã lưu ${v.used_count}/${v.total_limit} mã | HSD: ${escapeVoucherHtml(v.expires_at)}</small>
                    </div>
                    <button class="btn ${isSaved || !isActive ? 'btn-secondary' : 'btn-nvidia'} btn-sm px-3"
                            data-voucher-code="${escapeVoucherHtml(v.code)}" ${isSaved || !isActive ? 'disabled' : ''}>
                        ${isSaved ? 'Đã Lưu' : isActive ? 'Lưu Mã' : statusText}
                    </button>
                </div>
            </div>
        `;
    }).join('');

    if (!voucherGrid.dataset.voucherHandlerBound) {
        voucherGrid.addEventListener('click', event => {
            const button = event.target.closest('[data-voucher-code]');
            if (button && !button.disabled) claimVoucher(button.dataset.voucherCode);
        });
        voucherGrid.dataset.voucherHandlerBound = 'true';
    }

    if (walletView && !(data.vouchers || []).length) {
        voucherGrid.innerHTML = '<div class="col-12"><div class="alert alert-info">Tài khoản chưa có voucher nào còn hạn sử dụng.</div></div>';
    }
}

function escapeVoucherHtml(value) {
    return String(value ?? '').replace(/[&<>"']/g, character => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
    })[character]);
}

async function claimVoucher(code) {
    const user = getAuthUser();
    if (!user) {
        alert('Vui lòng đăng nhập để lưu Voucher!');
        window.location.href = '/services/auth/auth.html';
        return;
    }
    const res = await fetch('/api/vouchers/claim', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: user.id, voucher_code: code })
    });
    const data = await res.json();
    alert(data.message || data.error);
    if (res.ok) loadVouchersPage();
}