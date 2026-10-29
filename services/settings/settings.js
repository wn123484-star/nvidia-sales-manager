window.formatVND = function(val) {
    return Number(val || 0).toLocaleString('vi-VN') + ' Xu';
};

document.addEventListener('DOMContentLoaded', () => {
    const user = getAuthUser();
    if (!user) {
        window.location.href = '/services/auth/auth.html';
        return;
    }
    const darkSwitch = document.getElementById('darkModeSwitch');
    darkSwitch.checked = (localStorage.getItem('theme') || 'dark') === 'dark';
    darkSwitch.addEventListener('change', (e) => {
        localStorage.setItem('theme', e.target.checked ? 'dark' : 'light');
        applySavedTheme();
    });
    highlightActiveStyleBtn();
    loadUserSettings(user.id);

    document.getElementById('profileForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const payload = {
            full_name: document.getElementById('profName').value.trim(),
            phone: document.getElementById('profPhone').value.trim(),
            address: document.getElementById('profAddress').value.trim(),
            company_name: document.getElementById('profCompany').value.trim()
        };
        const res = await fetch(`/api/settings/profile/${user.id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (res.ok) {
            setAuthUser(data.user);
            setupHeaderState();
            showNividaXPopup('Đã lưu thông tin hồ sơ thành công!', 'Cập Nhật Hồ Sơ', '✅');
        }
    });

    document.getElementById('userDisputeForm')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const payload = {
            order_id: Number(document.getElementById('dpOrderId').value),
            buyer_id: user.id,
            buyer_name: user.full_name,
            seller_id: 1,
            accused_party: document.getElementById('dpParty').value,
            refund_amount: Number(document.getElementById('dpRefund').value),
            reason: document.getElementById('dpReason').value.trim(),
            description: document.getElementById('dpDesc').value.trim(),
            buyer_evidence: document.getElementById('dpDesc').value.trim(),
            damage_rate: 65
        };
        const res = await fetch('/api/admin-dispute/disputes', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (res.ok) {
            showNividaXPopup('Đã gửi yêu cầu hỗ trợ / đổi trả thành công!', 'Đã Gửi Yêu Cầu', '💬');
        }
    });
});

function selectBootstrapStyle(styleName) {
    localStorage.setItem('bs_style', styleName);
    applySavedTheme();
    highlightActiveStyleBtn();
}

function highlightActiveStyleBtn() {
    const current = localStorage.getItem('bs_style') || 'nvidia';
    document.querySelectorAll('.style-preset-btn').forEach(btn => {
        btn.classList.toggle('active', btn.getAttribute('data-style') === current);
    });
}

async function submitSettingsIdentityVerify() {
    const user = getAuthUser();
    const code = document.getElementById('settingsIdentityInput')?.value.trim() || '';
    if (!code) {
        alert('Vui lòng nhập mã định danh (VD: CCCD09090)!');
        return;
    }
    const res = await fetch('/api/auth/verify-identity', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: user.id, identity_code: code })
    });
    const data = await res.json();
    if (res.ok) {
        setAuthUser(data.user);
        setupHeaderState();
        showNividaXPopup(data.message, '🎉 Xác Minh Nhận 100.000 Xu Thành Công!', '🎁');
        loadUserSettings(user.id);
    } else {
        alert(data.error || 'Xác minh thất bại');
    }
}

async function loadUserSettings(userId) {
    const res = await fetch(`/api/settings/profile/${userId}`);
    const data = await res.json();
    const u = data.user;
    setAuthUser(u);
    document.getElementById('profName').value = u.full_name || '';
    document.getElementById('profEmail').value = u.email || '';
    document.getElementById('profPhone').value = u.phone || '';
    document.getElementById('profAddress').value = (u.address && u.address !== 'MANUAL_JSON') ? u.address : '';
    document.getElementById('profCompany').value = u.company_name || '';
    document.getElementById('profRoleBadge').textContent = (u.role || 'user').toUpperCase();
    document.getElementById('walletDisplay').textContent = formatVND(u.wallet_balance);

    const verifyBadge = document.getElementById('profVerifyStatusBadge');
    const verifyBox = document.getElementById('settingsVerifyIdentityBox');
    if (Number(u.is_verified || 0) === 1 || u.role === 'admin') {
        if (verifyBadge) {
            verifyBadge.className = 'badge bg-success';
            verifyBadge.textContent = `✔ Đã xác thực (${u.identity_code || 'CCCD'})`;
        }
        if (verifyBox) verifyBox.classList.add('d-none');
    } else {
        if (verifyBadge) {
            verifyBadge.className = 'badge bg-warning text-dark';
            verifyBadge.textContent = 'Chưa xác thực (+100K Xu)';
        }
        if (verifyBox) verifyBox.classList.remove('d-none');
    }

    if (u.role === 'user') {
        document.getElementById('upgradeSellerBox').classList.remove('d-none');
    }

    const ordBox = document.getElementById('buyerOrdersList');
    if (!data.orders.length) {
        ordBox.innerHTML = '<p class="text-muted small">Bạn chưa có đơn hàng nào.</p>';
    } else {
        ordBox.innerHTML = data.orders.map(o => `
            <div class="border-bottom py-2 d-flex justify-content-between align-items-center">
                <div>
                    <strong>Đơn số ${o.id}</strong> - <span class="text-nvidia fw-bold">${formatVND(o.total_amount)}</span>
                    <div class="small text-muted">${o.payment_method.toUpperCase()} | ${o.shipping_address}</div>
                </div>
                <div class="d-flex align-items-center gap-2">
                    <span class="badge bg-secondary">${o.status}</span>
                    <button class="btn btn-outline-danger btn-sm py-0 px-2" onclick="prefillDisputeOrder(${o.id}, ${o.total_amount})">Hỗ trợ</button>
                </div>
            </div>
        `).join('');
    }
}

function prefillDisputeOrder(orderId, amount) {
    document.getElementById('dpOrderId').value = orderId;
    document.getElementById('dpRefund').value = amount;
    document.getElementById('dpReason').focus();
}

async function topupWallet(amount) {
    const user = getAuthUser();
    const res = await fetch('/api/settings/wallet/topup', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: user.id, amount })
    });
    const data = await res.json();
    if (res.ok) {
        setAuthUser(data.user);
        document.getElementById('walletDisplay').textContent = formatVND(data.user.wallet_balance);
        setupHeaderState();
        showNividaXPopup(data.message, '🪙 Nạp Xu Thành Công', '🎉');
    }
}

async function upgradeAccountToSeller() {
    const user = getAuthUser();
    const company_name = document.getElementById('upgradeCompanyName').value.trim() || user.full_name;
    const res = await fetch('/api/settings/upgrade-seller', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: user.id, company_name })
    });
    const data = await res.json();
    if (res.ok) {
        setAuthUser(data.user);
        window.location.href = '/services/seller/seller-dashboard.html';
    }
}

function applyCustomColorMaker(hexColor) {
    localStorage.setItem('bs_style', 'custom');
    localStorage.setItem('custom_accent_color', hexColor);
    applySavedTheme();
    highlightActiveStyleBtn();
}

function applyCustomRadiusMaker(radiusPx) {
    document.getElementById('radiusValLabel').textContent = radiusPx;
    localStorage.setItem('custom_card_radius', radiusPx);
    applySavedTheme();
}
