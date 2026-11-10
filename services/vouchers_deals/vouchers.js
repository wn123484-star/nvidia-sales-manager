document.addEventListener('DOMContentLoaded', loadVouchersPage);

async function loadVouchersPage() {
    const user = getAuthUser();
    const res = await fetch(`/api/vouchers/list?user_id=${user ? user.id : ''}`);
    const data = await res.json();
    const savedSet = new Set(data.saved_codes || []);

    document.getElementById('voucherListGrid').innerHTML = (data.vouchers || []).map(v => {
        const pct = Math.round((v.used_count / v.total_limit) * 100);
        const isSaved = savedSet.has(v.code);
        return `
            <div class="col-md-6">
                <div class="bg-surface border p-3 voucher-card d-flex justify-content-between align-items-center gap-3">
                    <div class="flex-fill">
                        <span class="badge bg-nvidia mb-1">${v.code}</span>
                        <h6 class="fw-bold mb-1">${v.title}</h6>
                        <div class="small text-muted mb-2">Giảm <strong>${formatVND(v.discount_value)}</strong> cho đơn tối thiểu ${formatVND(v.min_order_value)}</div>
                        <div class="progress" style="height: 6px;">
                            <div class="progress-bar bg-nvidia" style="width: ${pct}%"></div>
                        </div>
                        <small class="text-muted" style="font-size:0.72rem;">Đã dùng ${v.used_count}/${v.total_limit} mã | HSD: ${v.expires_at}</small>
                    </div>
                    <button class="btn ${isSaved ? 'btn-secondary' : 'btn-nvidia'} btn-sm px-3 nv-btn" ${isSaved ? 'disabled' : ''} onclick="claimVoucher('${v.code}')"><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-save"></use></svg> ${isSaved ? 'Đã Lưu' : 'Lưu Mã'}</button>
                </div>
            </div>
        `;
    }).join('');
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
    loadVouchersPage();
}