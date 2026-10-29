let currentStoreProductsMap = {};
let initializedCategories = false;
let currentShopInfo = null;

window.formatVND = function(val) {
    return Number(val || 0).toLocaleString('vi-VN') + ' Xu';
};

document.addEventListener('DOMContentLoaded', () => {
    loadStorefrontData();
});

async function loadStorefrontData() {
    const params = new URLSearchParams(window.location.search);
    const sellerId = params.get('seller_id') || '1';
    const q = document.getElementById('storeSearchInput')?.value.trim() || '';
    const category = document.getElementById('storeCategoryFilter')?.value || '';
    const sortBy = document.getElementById('storeSortSelect')?.value || 'bestseller';

    const heroBox = document.getElementById('storefrontHeroBox');
    const grid = document.getElementById('storeProductsGrid');

    try {
        const res = await fetch(`/api/seller/storefront/${encodeURIComponent(sellerId)}?category=${encodeURIComponent(category)}&q=${encodeURIComponent(q)}&sort_by=${encodeURIComponent(sortBy)}`);
        if (!res.ok) {
            heroBox.innerHTML = '<div class="alert alert-danger">Không tìm thấy Gian hàng này!</div>';
            return;
        }
        const data = await res.json();
        const shop = data.shop;
        currentShopInfo = shop;
        const stats = data.stats || {};
        const products = data.products || [];

        document.title = `${shop.company_name || shop.full_name} - Gian Hàng Nivida`;
        renderStoreHero(shop, stats);
        renderStoreExclusiveVouchers(shop);
        renderOtherStoresBar(data.other_stores || []);

        if (!initializedCategories && stats.categories) {
            const catSel = document.getElementById('storeCategoryFilter');
            if (catSel) {
                catSel.innerHTML = `<option value="">Tất cả danh mục (${stats.total_products} SP)</option>` +
                    stats.categories.map(c => `<option value="${c}">${c.toUpperCase()}</option>`).join('');
            }
            initializedCategories = true;
        }

        document.getElementById('storeProductsHeading').textContent = `🛍 Sản Phẩm Của ${shop.company_name || shop.full_name}`;
        document.getElementById('storeProductsCountBadge').textContent = `${products.length} mặt hàng`;

        currentStoreProductsMap = {};
        products.forEach(p => { currentStoreProductsMap[p.id] = p; });

        if (!products.length) {
            grid.innerHTML = '<div class="col-12"><div class="bg-surface border p-4 text-center text-muted">Gian hàng chưa có sản phẩm nào khớp bộ lọc.</div></div>';
            return;
        }

        const shopColor = shop.shop_theme_color || 'rgb(118, 185, 0)';
        grid.innerHTML = products.map(p => {
            const imgUrl = getProductImageUrl(p);
            const fbUrl = getProductImageUrl(p, true);
            const unitLabel = p.unit || 'Chiếc';
            const warrantyLabel = p.warranty_policy || 'Bảo hành 12 tháng tại Shop';
            return `
                <div class="col-6 col-md-4 col-lg-3">
                    <div class="card product-card bg-surface" style="border-top: 3px solid ${shopColor};">
                        ${p.discount_badge ? `<span class="discount-ribbon">${p.discount_badge}</span>` : ''}
                        <a href="/services/product/product-detail.html?id=${p.id}" class="product-thumb-wrapper text-decoration-none">
                            <img src="${imgUrl}" class="primary-img" alt="${p.name}" onerror="this.onerror=null;this.src='${fbUrl}'">
                            <div class="product-hover-specs-overlay">
                                <div class="badge mb-1" style="background:${shopColor};color:rgb(255,255,255);">Đơn vị: ${unitLabel}</div>
                                <div class="small fw-bold">${shop.company_name || shop.full_name}</div>
                                <small class="mt-1 text-info">🛡 ${warrantyLabel}</small>
                            </div>
                        </a>
                        <div class="card-body p-3 d-flex flex-column justify-content-between">
                            <div>
                                <div class="d-flex justify-content-between align-items-center mb-1">
                                    <span class="badge bg-dark border border-secondary" style="font-size:0.65rem;">${unitLabel}</span>
                                    <small class="text-warning fw-bold">★ ${Number(p.rating || 5).toFixed(1)}</small>
                                </div>
                                <h6 class="card-title fw-bold mb-1 small">
                                    <a href="/services/product/product-detail.html?id=${p.id}" class="text-decoration-none text-reset">${p.name}</a>
                                </h6>
                                <div class="mb-1">
                                    <span class="text-nvidia fw-bold">${formatVND(p.price)}</span>
                                    <small class="text-muted">/${unitLabel}</small>
                                </div>
                                <small class="text-info d-block mb-1" style="font-size:0.7rem;">🛡 ${warrantyLabel}</small>
                                <small class="text-muted d-block mb-2" style="font-size:0.74rem;">Kho: ${p.stock || 0} | Đã bán: ${p.sold_count || 0}</small>
                            </div>
                            <div class="d-flex gap-1">
                                <a href="/services/product/product-detail.html?id=${p.id}" class="btn btn-outline-secondary btn-sm py-1 px-2">Chi tiết</a>
                                <button type="button" onclick="addStoreProductToCart(${p.id})" class="btn btn-nvidia btn-sm py-1 flex-fill">+ Giỏ hàng</button>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        }).join('');
    } catch (err) {
        heroBox.innerHTML = `<div class="alert alert-danger">Lỗi tải Gian hàng: ${err.message}</div>`;
    }
}

function renderStoreExclusiveVouchers(shop) {
    const box = document.getElementById('storeExclusiveVouchersBox');
    if (!box || !shop) return;
    const shopName = shop.company_name || shop.full_name || 'Gian hàng';
    const color = shop.shop_theme_color || 'rgb(118, 185, 0)';
    const offers = [
        { discount: 25000, minOrder: 80000, label: `Mã ${shopName} Giảm 25.000 Xu` },
        { discount: 60000, minOrder: 200000, label: `Mã Ưu Đãi Đặc Biệt ${shopName} Giảm 60.000 Xu` }
    ];

    box.innerHTML = `
        <div class="bg-surface border p-3 rounded-3 shadow-sm">
            <div class="d-flex justify-content-between align-items-center mb-2 flex-wrap gap-2">
                <div>
                    <span class="badge" style="background:${color};color:rgb(255,255,255);">ƯU ĐÃI RIÊNG CỦA GIAN HÀNG</span>
                    <strong class="small ms-1">🎟 Lưu thêm Mã Giảm Giá độc quyền từ ${shopName} (Không giới hạn bởi 3 mã khởi đầu trang chủ):</strong>
                </div>
            </div>
            <div class="row g-2">
                ${offers.map(of => `
                    <div class="col-md-6">
                        <div class="voucher-mini-ticket">
                            <div>
                                <strong class="text-nvidia small d-block">SHOP${shop.id}V${of.discount / 1000}K - ${of.label}</strong>
                                <span class="small text-muted" style="font-size:0.72rem;">Đơn tối thiểu ${formatVND(of.minOrder)}</span>
                            </div>
                            <button type="button" class="btn btn-nvidia btn-sm py-1 px-3 fw-bold"
                                    onclick="claimShopExclusiveVoucher(${shop.id}, ${of.discount}, ${of.minOrder}, this)">
                                Lưu Mã Shop
                            </button>
                        </div>
                    </div>
                `).join('')}
            </div>
        </div>
    `;
}

async function claimShopExclusiveVoucher(sellerId, discountVal, minOrderVal, btnEl) {
    const user = getAuthUser();
    if (!user) {
        showNividaXPopup('Vui lòng đăng nhập tài khoản để lưu mã giảm giá của Gian hàng!', 'Cần Đăng Nhập', '🎟', () => {
            window.location.href = '/services/auth/auth.html';
        });
        return;
    }
    if (btnEl) btnEl.disabled = true;
    const shopName = currentShopInfo ? (currentShopInfo.company_name || currentShopInfo.full_name) : 'Gian hàng';
    const res = await fetch('/api/vouchers/claim-shop', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            user_id: user.id,
            seller_id: sellerId,
            discount_value: discountVal,
            min_order_value: minOrderVal,
            shop_name: shopName
        })
    });
    const data = await res.json();
    if (res.ok) {
        if (btnEl) {
            btnEl.textContent = '✔ Đã lưu';
            btnEl.className = 'btn btn-secondary btn-sm py-1 px-3 fw-bold';
        }
        notifyToast(data.message, 'success');
    } else {
        if (btnEl) {
            btnEl.textContent = '✔ Đã lưu';
            btnEl.className = 'btn btn-secondary btn-sm py-1 px-3 fw-bold';
        }
        notifyToast(data.error || 'Đã lưu mã', 'info');
    }
}

function renderStoreHero(shop, stats) {
    const heroBox = document.getElementById('storefrontHeroBox');
    const color = shop.shop_theme_color || 'rgb(118, 185, 0)';
    const tier = (shop.shop_tier || 'normal').toLowerCase();
    const tierBadge = tier === 'mall'
        ? '<span class="badge bg-danger text-white">🛡 SHOP MALL CHÍNH HÃNG</span>'
        : (tier === 'favorite' ? '<span class="badge bg-warning text-dark">⭐ SHOP YÊU THÍCH</span>' : '<span class="badge bg-secondary">🏪 SHOP THƯỜNG</span>');
    const tickBadge = Number(shop.verified_tick || 0) === 1
        ? '<span class="badge rounded-pill" style="background:rgb(2, 132, 199);color:rgb(255,255,255);">✔ Tích Xanh Chính Chủ</span>'
        : '';

    heroBox.innerHTML = `
        <div class="p-4 rounded-3 text-white shadow-sm"
             style="background: linear-gradient(135deg, rgb(15, 23, 42) 0%, ${color} 100%); border: 2px solid ${color};">
            <div class="row g-3 align-items-center">
                <div class="col-lg-7">
                    <div class="d-flex align-items-center gap-2 flex-wrap mb-2">
                        ${tierBadge}
                        ${tickBadge}
                        <span class="badge bg-dark">MÃ GIAN HÀNG: SHOP-${shop.id}</span>
                    </div>
                    <h2 class="fw-bold m-0">${shop.company_name || shop.full_name}</h2>
                    <p class="small mt-2 mb-3 opacity-90">${shop.shop_slogan || 'Gian hàng cam kết sản phẩm chính hãng & bảo hành uy tín tại Shop'}</p>
                    <div class="d-flex gap-2 flex-wrap">
                        <button type="button" class="btn btn-light btn-sm fw-bold" onclick="openChatWithSeller(${shop.id})">💬 Chat Trực Tiếp Với Chủ Shop</button>
                        <a href="/services/minigame/farm.html" class="btn btn-outline-light btn-sm">🌱 Trồng Cây Săn Thêm Voucher</a>
                    </div>
                </div>
                <div class="col-lg-5">
                    <div class="row g-2 text-center">
                        <div class="col-4">
                            <div class="p-2 rounded bg-dark bg-opacity-50 border border-light border-opacity-25">
                                <div class="small opacity-75">Sản phẩm</div>
                                <strong class="fs-5">${stats.total_products || 0}</strong>
                            </div>
                        </div>
                        <div class="col-4">
                            <div class="p-2 rounded bg-dark bg-opacity-50 border border-light border-opacity-25">
                                <div class="small opacity-75">Đã bán</div>
                                <strong class="fs-5 text-warning">${stats.total_sold || 0}</strong>
                            </div>
                        </div>
                        <div class="col-4">
                            <div class="p-2 rounded bg-dark bg-opacity-50 border border-light border-opacity-25">
                                <div class="small opacity-75">Đánh giá</div>
                                <strong class="fs-5 text-info">★ ${stats.avg_rating || '5.0'}</strong>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
}

function renderOtherStoresBar(stores) {
    const bar = document.getElementById('otherStoresQuickBar');
    if (!bar) return;
    bar.innerHTML = stores.map(s => `
        <a href="/services/seller/store.html?seller_id=${s.id}" class="btn btn-outline-secondary btn-sm py-0" style="font-size:0.75rem;">
            🏪 ${s.company_name || s.full_name} ${Number(s.verified_tick || 0) === 1 ? '✔' : ''}
        </a>
    `).join('');
}

function addStoreProductToCart(pid) {
    const p = currentStoreProductsMap[pid];
    if (!p) return;
    addToCartGlobal(p);
}
