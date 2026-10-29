window.formatVND = function(val) {
    return Number(val || 0).toLocaleString('vi-VN') + ' Xu';
};

document.addEventListener('DOMContentLoaded', loadVouchersPage);

async function loadVouchersPage() {
    const user = getAuthUser();
    const res = await fetch(`/api/vouchers/list?user_id=${user ? user.id : ''}`);
    const data = await res.json();
    const savedSet = new Set((data.saved_codes || []).map(c => String(c).toUpperCase()));
    const claimedCnt = Number(data.user_claimed_count || 0);
    const maxClaims = Number(data.max_user_claims || 3);
    const quotaReached = claimedCnt >= maxClaims;

    const grid = document.getElementById('voucherListGrid');
    if (!grid) return;

    const headerBanner = `
        <div class="col-12">
            <div class="p-3 border rounded-3 bg-surface d-flex flex-wrap justify-content-between align-items-center gap-2">
                <div>
                    <span class="badge bg-nvidia me-2">ƯU ĐÃI MÃ GIẢM GIÁ</span>
                    <span class="small">Bạn được chọn lưu nhanh <strong>${maxClaims} mã khởi đầu</strong> tại đây. Nếu cần thêm mã hoặc lỡ hết lượt, hãy vào <strong>Trồng Cây Voucher</strong> hoặc <strong>Vòng Quay</strong> để lấy thêm không giới hạn!</span>
                </div>
                <div class="d-flex gap-2 align-items-center">
                    <a href="/services/minigame/farm.html" class="btn btn-outline-nvidia btn-sm py-0">🌱 Trồng Cây Lấy Thêm Mã</a>
                    <a href="/services/minigame/minigame.html" class="btn btn-warning btn-sm py-0 fw-bold text-dark">🎡 Quay Săn Voucher</a>
                </div>
            </div>
        </div>
    `;

    const cardsHtml = (data.vouchers || []).map(v => {
        const used = Number(v.used_count || 0);
        const limit = Math.max(1, Number(v.total_limit || 100));
        const pct = Math.min(100, Math.round((used / limit) * 100));
        const isSaved = savedSet.has(String(v.code).toUpperCase());
        const isOut = used >= limit;

        let btnHtml = '';
        if (isSaved) {
            btnHtml = `<button type="button" class="btn btn-secondary btn-sm px-3 fw-bold text-nowrap" disabled>✔ Đã lưu</button>`;
        } else if (isOut || quotaReached) {
            btnHtml = `<a href="/services/minigame/farm.html" class="btn btn-outline-warning btn-sm px-3 fw-bold text-nowrap">🌱 Săn thêm ở Game</a>`;
        } else {
            btnHtml = `<button type="button" class="btn btn-nvidia btn-sm px-3 fw-bold text-nowrap" onclick="claimVoucher('${v.code}', this)">Lưu mã</button>`;
        }

        return `
            <div class="col-md-6">
                <div class="bg-surface border p-3 voucher-card d-flex justify-content-between align-items-center gap-3">
                    <div class="flex-fill">
                        <div class="d-flex align-items-center gap-2 mb-1">
                            <span class="badge bg-nvidia">${v.code}</span>
                            <small class="text-warning fw-bold">Còn lại: ${Math.max(0, limit - used)}/${limit} mã</small>
                        </div>
                        <h6 class="fw-bold mb-1">${v.title}</h6>
                        <div class="small text-muted mb-2">Giảm trực tiếp <strong>${formatVND(v.discount_value)}</strong> cho đơn tối thiểu ${formatVND(v.min_order_value)}</div>
                        <div class="progress mb-1" style="height: 6px;">
                            <div class="progress-bar bg-nvidia" style="width: ${pct}%"></div>
                        </div>
                        <small class="text-muted" style="font-size:0.72rem;">Đã phát hành: ${used}/${limit} | HSD: ${v.expires_at}</small>
                    </div>
                    ${btnHtml}
                </div>
            </div>
        `;
    }).join('');

    grid.innerHTML = headerBanner + cardsHtml;
}

async function claimVoucher(code, btnEl) {
    const user = getAuthUser();
    if (!user) {
        showNividaXPopup('Vui lòng đăng nhập tài khoản để lưu Voucher!', 'Cần Đăng Nhập', '🎟', () => {
            window.location.href = '/services/auth/auth.html';
        });
        return;
    }
    if (btnEl) btnEl.disabled = true;
    const res = await fetch('/api/vouchers/claim', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: user.id, voucher_code: code })
    });
    const data = await res.json();
    if (res.ok) {
        notifyToast(data.message, 'success');
    } else {
        showNividaXPopup(data.error || 'Hãy tham gia Trồng Cây hoặc Vòng Quay để săn thêm mã giảm giá!', 'Săn Thêm Voucher', '🌱');
    }
    await loadVouchersPage();
}
