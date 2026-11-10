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
            alert('Đã lưu thông tin hồ sơ!');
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
            alert('Đã gửi hồ sơ tranh chấp! Chuyển đến Phòng Phân Xử Trọng Tài.');
            window.location.href = '/services/admin_dispute/admin-center.html';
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

async function loadUserSettings(userId) {
    const res = await fetch(`/api/settings/profile/${userId}`);
    const data = await res.json();
    const u = data.user;
    setAuthUser(u);

    document.getElementById('profName').value = u.full_name || '';
    document.getElementById('profEmail').value = u.email || '';
    document.getElementById('profPhone').value = u.phone || '';
    document.getElementById('profAddress').value = u.address || '';
    document.getElementById('profCompany').value = u.company_name || '';
    document.getElementById('profRoleBadge').textContent = (u.role || 'user').toUpperCase();
    document.getElementById('walletDisplay').textContent = formatVND(u.wallet_balance);

    if (u.role === 'user') {
        document.getElementById('upgradeSellerBox').classList.remove('d-none');
    }

    if (u.role === 'admin') {
        document.getElementById('jsonSeedCard').classList.remove('d-none');
    }

    const ordBox = document.getElementById('buyerOrdersList');
    if (!data.orders.length) {
        ordBox.innerHTML = '<p class="text-muted small">Bạn chưa có đơn hàng nào.</p>';
    } else {
        ordBox.innerHTML = data.orders.map(o => `
            <div class="border-bottom py-2 d-flex justify-content-between align-items-center">
                <div>
                    <strong>Đơn #${o.id}</strong> - <span class="text-nvidia fw-bold">${formatVND(o.total_amount)}</span>
                    <div class="small text-muted">${o.payment_method.toUpperCase()} | ${o.shipping_address}</div>
                </div>
                <div class="d-flex align-items-center gap-2">
                    <span class="badge bg-secondary">${o.status}</span>
                    <button class="btn btn-outline-danger btn-sm py-0 px-2 nv-btn" onclick="prefillDisputeOrder(${o.id}, ${o.total_amount})"><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-scale"></use></svg> Khiếu nại</button>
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

function fillSampleJson() {
    const sample = [
        {
            name: "NVIDIA GeForce RTX 5090 Founders Edition 32GB",
            category: "gpu",
            price: 64990000,
            old_price: 69990000,
            discount_badge: "-7%",
            stock: 15,
            sold_count: 42,
            rating: 5.0,
            is_flash_sale: 1,
            description: "Card đồ họa flagship kiến trúc Blackwell thế hệ mới nhất, 32GB GDDR7."
        },
        {
            name: "NVIDIA GeForce RTX 4070 Super Gaming OC 12GB",
            category: "gpu",
            price: 16890000,
            old_price: 18990000,
            discount_badge: "-11%",
            stock: 35,
            sold_count: 128,
            rating: 4.9,
            is_flash_sale: 1,
            description: "Hiệu năng chiến mượt mọi tựa game AAA ở độ phân giải 2K Max Settings."
        },
        {
            name: "Bàn Phím Cơ Không Dây Custom Gasket RGB",
            category: "keyboard",
            price: 1290000,
            old_price: 1690000,
            discount_badge: "-24%",
            stock: 80,
            sold_count: 310,
            rating: 4.8,
            is_flash_sale: 1,
            description: "Bàn phím cơ 3 mode kết nối, hotswap 5 pin, mạch xuôi có sẵn foam tiêu âm."
        },
        {
            name: "Chuột Gaming Siêu Nhẹ Wireless 8K Polling Rate",
            category: "mouse",
            price: 890000,
            old_price: 1190000,
            discount_badge: "-25%",
            stock: 60,
            sold_count: 275,
            rating: 4.9,
            is_flash_sale: 1,
            description: "Trọng lượng siêu nhẹ 49g, mắt đọc PixArt 3395 cực chuẩn cho Esports."
        },
        {
            name: "Tai Nghe Gaming Không Dây Giả Lập Âm Thanh Vòm 7.1",
            category: "headphones",
            price: 1450000,
            old_price: 1850000,
            discount_badge: "-22%",
            stock: 45,
            sold_count: 190,
            rating: 4.8,
            is_flash_sale: 0,
            description: "Micro khử ồn AI, thời lượng pin liên tục 50 giờ."
        },
        {
            name: "Loa Bluetooth Soundbar RGB Cho Góc Setup PC",
            category: "speaker",
            price: 650000,
            old_price: 890000,
            discount_badge: "-27%",
            stock: 90,
            sold_count: 150,
            rating: 4.7,
            is_flash_sale: 0,
            description: "Âm bass trầm ấm, dải LED đồng bộ theo nhịp nhạc."
        },
        {
            name: "Đồng Hồ Thông Minh Theo Dõi Sức Khỏe AMOLED",
            category: "watch",
            price: 1990000,
            old_price: 2490000,
            discount_badge: "-20%",
            stock: 50,
            sold_count: 95,
            rating: 4.9,
            is_flash_sale: 0,
            description: "Màn hình AMOLED 60Hz, GPS độc lập, chống nước 5ATM."
        },
        {
            name: "Balo Laptop Chống Sốc Chống Nước 17.3 Inch",
            category: "bag",
            price: 490000,
            old_price: 690000,
            discount_badge: "-29%",
            stock: 120,
            sold_count: 410,
            rating: 4.8,
            is_flash_sale: 0,
            description: "Thiết kế công thái học bảo vệ cột sống, tích hợp cổng sạc USB."
        }
    ];
    document.getElementById('adminJsonInput').value = JSON.stringify(sample, null, 2);
}

async function pushJsonToSql() {
    const user = getAuthUser();
    const raw = document.getElementById('adminJsonInput').value.trim();
    const statusEl = document.getElementById('seedStatusMsg');

    let parsed;
    try {
        parsed = JSON.parse(raw);
    } catch {
        statusEl.className = 'small mt-1 fw-semibold text-danger';
        statusEl.textContent = 'Lỗi cú pháp JSON!';
        return;
    }

    const products = Array.isArray(parsed) ? parsed : (parsed.products || []);
    const clearExisting = document.getElementById('clearOldAdminProducts').checked;

    const res = await fetch('/api/settings/admin/seed-json', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            user_id: user.id,
            clear_existing: clearExisting,
            products
        })
    });
    const data = await res.json();
    if (res.ok) {
        statusEl.className = 'small mt-1 fw-semibold text-nvidia';
        statusEl.textContent = data.message;
    } else {
        statusEl.className = 'small mt-1 fw-semibold text-danger';
        statusEl.textContent = data.error || 'Nạp JSON thất bại';
    }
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

async function adminResetAllCarts() {
    const user = getAuthUser();
    if (!user || user.role !== 'admin') return;
    const res = await fetch('/api/settings/admin/clear-all-carts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: user.id })
    });
    const data = await res.json();
    if (res.ok) {
        saveCart([]);
        localStorage.setItem('cart_reset_version', String(data.cart_reset_version));
        notifyToast(data.message, 'success');
    } else {
        notifyToast(data.error || 'Lỗi xóa giỏ hàng', 'error');
    }
}