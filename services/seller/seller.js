let sellerProductsCache = {};

document.addEventListener('DOMContentLoaded', () => {
    const user = getAuthUser();
    if (!user || (user.role !== 'seller' && user.role !== 'admin')) {
        alert('Bạn cần tài khoản Người bán hoặc Admin để truy cập khu vực này!');
        window.location.href = '/services/auth/auth.html';
        return;
    }

    const badge = document.getElementById('sellerStoreBadge');
    if (badge) {
        badge.textContent = `Shop: ${user.company_name || user.full_name} (${user.role.toUpperCase()})`;
        if (user.role === 'admin') {
            document.getElementById('sellerJsonSeedBtn')?.classList.remove('d-none');
        }
        loadDashboardData(user.id, user.role);
    }

    const createForm = document.getElementById('createProductForm');
    if (createForm) {
        createForm.addEventListener('submit', (e) => handleCreateProduct(e, user.id));
    }

    const qeForm = document.getElementById('quickEditForm');
    if (qeForm) {
        qeForm.addEventListener('submit', submitQuickEdit);
    }
});

function switchSellerSection(secName, btn) {
    document.querySelectorAll('.seller-sec').forEach(el => el.classList.add('d-none'));
    document.getElementById(`sec-${secName}`).classList.remove('d-none');
    document.querySelectorAll('.dashboard-sidebar .nav-link').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
}

async function loadDashboardData(sellerId, role) {
    const [prodRes, ordRes] = await Promise.all([
        fetch(`/api/seller/products?seller_id=${sellerId}&role=${role}`),
        fetch(`/api/seller/orders?seller_id=${sellerId}&role=${role}`)
    ]);

    const products = await prodRes.json();
    const orders = await ordRes.json();

    sellerProductsCache = {};
    products.forEach(p => { sellerProductsCache[p.id] = p; });

    document.getElementById('statProducts').textContent = products.length;
    document.getElementById('statOrders').textContent = orders.length;

    const revenue = orders.reduce((sum, o) => sum + (Number(o.unit_price) * Number(o.quantity)), 0);
    document.getElementById('statRevenue').textContent = formatVND(revenue);

    const pBody = document.getElementById('sellerProductsBody');
    pBody.innerHTML = products.map(p => `
        <tr>
            <td>#${p.id}</td>
            <td class="fw-semibold">${p.name}</td>
            <td><span class="badge bg-secondary">${p.category}</span></td>
            <td class="text-nvidia fw-bold">${formatVND(p.price)}</td>
            <td>${p.stock} / <span class="text-muted">Đã bán ${p.sold_count || 0}</span></td>
            <td>${p.is_flash_sale ? '<span class="badge bg-danger">Flash Sale</span>' : '-'}</td>
            <td>
                <button onclick="openQuickEditModal(${p.id})" class="btn btn-sm btn-warning fw-semibold">Sửa nhanh</button>
                <a href="/services/product/product-detail.html?id=${p.id}" class="btn btn-sm btn-outline-info">Xem</a>
                <button onclick="removeSellerProduct(${p.id})" class="btn btn-sm btn-outline-danger">Xóa</button>
            </td>
        </tr>
    `).join('');

    const oBody = document.getElementById('sellerOrdersBody');
    oBody.innerHTML = orders.map(o => `
        <tr>
            <td>#${o.order_id}</td>
            <td><strong>${o.customer_name}</strong><br><small class="text-muted">${o.phone} - ${o.shipping_address}</small></td>
            <td>${o.product_name} (x${o.quantity})</td>
            <td class="text-nvidia fw-bold">${formatVND(o.unit_price * o.quantity)}</td>
            <td><span class="badge bg-info text-dark">${o.status}</span></td>
            <td>
                <select class="form-select form-select-sm" onchange="changeOrderStatus(${o.order_id}, this.value)">
                    <option value="pending" ${o.status === 'pending' ? 'selected' : ''}>Chờ xử lý</option>
                    <option value="confirmed" ${o.status === 'confirmed' ? 'selected' : ''}>Đã xác nhận</option>
                    <option value="shipping" ${o.status === 'shipping' ? 'selected' : ''}>Đang giao</option>
                    <option value="completed" ${o.status === 'completed' ? 'selected' : ''}>Hoàn thành</option>
                </select>
            </td>
        </tr>
    `).join('');
}

function openQuickEditModal(id) {
    const p = sellerProductsCache[id];
    if (!p) return;
    document.getElementById('qeId').value = p.id;
    document.getElementById('qeImageUrl').value = p.image_url || '';
    document.getElementById('qeName').value = p.name;
    document.getElementById('qePrice').value = p.price;
    document.getElementById('qeOldPrice').value = p.old_price || 0;
    document.getElementById('qeStock').value = p.stock;
    document.getElementById('qeCategory').value = p.category || 'gpu';
    document.getElementById('qeBadge').value = p.discount_badge || '';
    document.getElementById('qeFlash').checked = Number(p.is_flash_sale) === 1;
    document.getElementById('qeDesc').value = p.description || '';
    document.getElementById('quickEditModal').classList.remove('d-none');
}

function closeQuickEditModal() {
    document.getElementById('quickEditModal').classList.add('d-none');
}

async function submitQuickEdit(e) {
    e.preventDefault();
    const id = document.getElementById('qeId').value;
    const payload = {
        name: document.getElementById('qeName').value.trim(),
        price: Number(document.getElementById('qePrice').value),
        old_price: Number(document.getElementById('qeOldPrice').value),
        stock: Number(document.getElementById('qeStock').value),
        category: document.getElementById('qeCategory').value,
        discount_badge: document.getElementById('qeBadge').value.trim(),
        is_flash_sale: document.getElementById('qeFlash').checked ? 1 : 0,
        description: document.getElementById('qeDesc').value.trim(),
        image_url: document.getElementById('qeImageUrl').value
    };

    const res = await fetch(`/api/products/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });

    if (res.ok) {
        closeQuickEditModal();
        const u = getAuthUser();
        loadDashboardData(u.id, u.role);
    } else {
        alert('Lỗi khi cập nhật sản phẩm');
    }
}

async function removeSellerProduct(id) {
    if (!confirm('Xác nhận xóa sản phẩm này?')) return;
    await fetch(`/api/seller/products/${id}`, { method: 'DELETE' });
    const u = getAuthUser();
    loadDashboardData(u.id, u.role);
}

async function changeOrderStatus(orderId, status) {
    await fetch(`/api/seller/orders/${orderId}/status`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status })
    });
    const u = getAuthUser();
    loadDashboardData(u.id, u.role);
}

async function handleCreateProduct(e, sellerId) {
    e.preventDefault();
    const btn = document.getElementById('submitProdBtn');
    btn.disabled = true;

    try {
        let imageUrl = '';
        const fileInput = document.getElementById('prodImage');
        if (fileInput && fileInput.files.length > 0) {
            const fd = new FormData();
            fd.append('file', fileInput.files[0]);
            const upRes = await fetch('/api/seller/upload-image', { method: 'POST', body: fd });
            if (upRes.ok) {
                const upData = await upRes.json();
                imageUrl = upData.image_url;
            }
        }

        const payload = {
            seller_id: sellerId,
            name: document.getElementById('prodName').value.trim(),
            category: document.getElementById('prodCategory').value,
            price: Number(document.getElementById('prodPrice').value),
            old_price: Number(document.getElementById('prodOldPrice').value),
            discount_badge: document.getElementById('prodBadge').value.trim(),
            stock: Number(document.getElementById('prodStock').value),
            is_flash_sale: document.getElementById('prodFlashSale').checked ? 1 : 0,
            description: document.getElementById('prodDesc').value.trim(),
            image_url: imageUrl
        };

        const res = await fetch('/api/seller/products', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (res.ok) {
            window.location.href = '/services/seller/seller-dashboard.html';
        } else {
            alert('Lỗi đăng sản phẩm');
        }
    } finally {
        btn.disabled = false;
    }
}