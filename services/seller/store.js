let __currentStoreSellerId = 1;
let __storeProductsCache = [];

const STORE_BRAND_NAMES_MAP = {
    1: "ASUS ROG Official Mall",
    2: "MSI Gaming Flagship Store",
    3: "Logitech G & Gear Official",
    4: "Corsair & Elgato Vietnam",
    5: "Samsung Semiconductor Mall",
    6: "Razer Zone & Audio Store",
    7: "NZXT & Lian Li Custom PC",
    8: "Smart Home & Sức Khỏe 247"
};

async function initSellerStorefront() {
    const params = new URLSearchParams(window.location.search);
    __currentStoreSellerId = Number(params.get('seller_id') || params.get('id') || 1);
    renderStoreVouchersStrip();
    await reloadStorefrontProducts();

    const currentUser = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const editLink = document.getElementById('editStoreCustomLink');
    if (editLink && currentUser && (Number(currentUser.id) === Number(__currentStoreSellerId) || currentUser.role === 'admin')) {
        editLink.classList.remove('d-none');
        editLink.href = `/services/seller/store-customization.html?seller_id=${__currentStoreSellerId}`;
    }
}

function renderStoreVouchersStrip() {
    const box = document.getElementById('storeVouchersStrip');
    if (!box) return;
    const shopVouchers = [
        { code: 'NVIDIAMALL100K', title: 'Giảm 100.000đ Đơn Gian Hàng Chính Hãng', min: 1500000 },
        { code: 'HOATOC50K', title: 'Trợ Giá 50.000đ Giao Nhanh NVX 2H', min: 300000 },
        { code: 'STARTER30K', title: 'Giảm 30.000đ Cho Khách Theo Dõi Shop', min: 150000 }
    ];
    box.innerHTML = shopVouchers.map(v => `
        <div class="col-md-4">
            <div class="p-2 rounded-3 border d-flex justify-content-between align-items-center" style="background: rgba(118,185,0,0.06);">
                <div>
                    <span class="badge bg-danger font-monospace">${v.code}</span>
                    <div class="small fw-bold mt-1">${v.title}</div>
                    <small class="text-muted">Đơn tối thiểu: ${formatVND(v.min)}</small>
                </div>
                <button type="button" class="btn btn-nvidia btn-sm fw-bold text-nowrap" onclick="claimShopVoucherQuick('${v.code}')">Lưu Mã</button>
            </div>
        </div>
    `).join('');
}

async function claimShopVoucherQuick(code) {
    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    if (!user || !user.id) {
        if (typeof notifyToast === 'function') notifyToast('Vui lòng đăng nhập để lưu Voucher Shop!', 'warning');
        window.location.href = '/services/auth/auth.html';
        return;
    }
    try {
        const res = await fetch('/api/vouchers/claim-shop', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: user.id, code: code })
        });
        const data = await res.json();
        if (typeof notifyToast === 'function') {
            notifyToast(data.message || data.error || `Đã lưu mã ${code}!`, res.ok ? 'success' : 'info');
        }
    } catch (e) {}
}

async function reloadStorefrontProducts() {
    const q = (document.getElementById('storeSearchInput')?.value || '').trim();
    const cat = (document.getElementById('storeCategoryFilter')?.value || '').trim();
    const sortBy = (document.getElementById('storeSortSelect')?.value || 'bestseller').trim();
    const grid = document.getElementById('storeProductsGrid');
    const countBadge = document.getElementById('storeProductCountBadge');
    const heroBanner = document.getElementById('storeDynamicHeroBanner');

    try {
        const res = await fetch(`/api/seller/storefront/${__currentStoreSellerId}?category=${encodeURIComponent(cat)}&q=${encodeURIComponent(q)}&sort_by=${encodeURIComponent(sortBy)}`);
        let products = [];
        let storeInfo = {};
        if (res.ok) {
            const data = await res.json();
            products = data.products || [];
            storeInfo = data.store || data.seller || {};
        }
        if (!products.length) {
            const fallbackRes = await fetch(`/api/home/products?category=${encodeURIComponent(cat)}&q=${encodeURIComponent(q)}`);
            const fbData = await fallbackRes.json();
            products = (fbData.products || []).slice(0, 12);
        }

        __storeProductsCache = products;
        const brandTitle = storeInfo.store_name || storeInfo.company_name || 'ASUS ROG Official Mall';
        const brandSlogan = storeInfo.slogan || 'Gian hàng chính hãng phân phối linh kiện phần cứng cao cấp.';
        const brandTheme = storeInfo.theme_color || 'linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #15803d 100%)';

        const titleEl = document.getElementById('storeBannerTitle');
        if (titleEl) titleEl.textContent = brandTitle;
        const sloganEl = document.getElementById('storeBannerSlogan');
        if (sloganEl) sloganEl.textContent = brandSlogan;
        if (heroBanner) heroBanner.style.background = brandTheme;
        if (countBadge) countBadge.textContent = `${products.length} sản phẩm`;

        if (!grid) return;
        grid.innerHTML = products.map(p => {
            const imgUrl = typeof getProductImageUrl === 'function' ? getProductImageUrl(p) : (p.image_url || '/assets/icons/icon.png');
            return `
                <div class="col-6 col-md-4 col-lg-3">
                    <div class="nv-adaptive-card h-100 overflow-hidden d-flex flex-column justify-content-between nv-product-card" data-product-id="${p.id}" data-product-name="${(p.name || '').replace(/"/g, '&quot;')}">
                        <div>
                            <a href="/services/product/product-detail.html?id=${p.id}">
                                <img src="${imgUrl}" alt="${p.name}" class="w-100" style="height: 180px; object-fit: cover;">
                            </a>
                            <div class="p-3 pb-0">
                                <div class="d-flex justify-content-between align-items-center mb-1">
                                    <span class="badge bg-danger" style="font-size:10px;">👑 ${brandTitle.slice(0, 18)}</span>
                                    <span class="badge bg-success" style="font-size:10px;">🛡️ Minh bạch 100%</span>
                                </div>
                                <a href="/services/product/product-detail.html?id=${p.id}" class="fw-bold text-decoration-none d-block text-truncate mb-1" title="${p.name}">${p.name}</a>
                                <div class="small text-muted mb-2">ĐVT: <strong>${p.unit || 'Chiếc'}</strong> • BH: <strong>${p.warranty || '36 tháng'}</strong></div>
                            </div>
                        </div>
                        <div class="p-3 pt-0">
                            <div class="d-flex justify-content-between align-items-baseline mb-2">
                                <span class="fw-bold fs-6 text-nvidia">${formatVND(p.price)}</span>
                                <small class="text-muted">⭐ ${Number(p.rating || 4.9).toFixed(1)}</small>
                            </div>
                            <div class="d-flex gap-1">
                                <button type="button" class="btn btn-nvidia btn-sm flex-fill fw-bold" onclick="addStoreItemToCart(${p.id})">+ Giỏ hàng</button>
                                <a href="/services/product/product-detail.html?id=${p.id}" class="btn btn-outline-secondary btn-sm">Chi tiết</a>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        }).join('');
    } catch (e) {}
}

function addStoreItemToCart(prodId) {
    const p = __storeProductsCache.find(x => Number(x.id) === Number(prodId));
    if (!p) return;
    if (typeof addToCartGlobal === 'function') {
        addToCartGlobal({
            id: p.id,
            name: p.name,
            price: p.price,
            unit: p.unit || 'Chiếc',
            warranty: p.warranty || '36 tháng',
            category: p.category || '',
            image_url: p.image_url || '/assets/icons/icon.png'
        });
    }
}

document.addEventListener('DOMContentLoaded', initSellerStorefront);
