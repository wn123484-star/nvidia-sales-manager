let homeAllProducts = [];
let homeRecommendedProducts = [];
let homeRelatedProducts = [];
let homeBannerTimer = null;
let homeBrowseSeconds = 0;
let homeBrowseMissionDone = false;

window.formatVND = function(val) {
    return Number(val || 0).toLocaleString('vi-VN') + ' Xu';
};

document.addEventListener('DOMContentLoaded', () => {
    syncUrlParamsToFilters();
    loadActiveEventsBanner();
    loadHomeVouchersStrip();
    loadProducts();
    initBrowse30sMissionTracker();
    renderFloatingCompareBar();
});

function syncUrlParamsToFilters() {
    const params = new URLSearchParams(window.location.search);
    const cat = params.get('category') || '';
    const q = params.get('q') || '';
    const tier = params.get('shop_tier') || '';
    const sort = params.get('sort_by') || 'popular';

    const catEl = document.getElementById('filterCategory');
    if (catEl && cat) catEl.value = cat;

    const tierEl = document.getElementById('filterShopTier');
    if (tierEl && tier) tierEl.value = tier;

    const sortEl = document.getElementById('filterSortBy');
    if (sortEl && sort) sortEl.value = sort;

    const searchInp = document.getElementById('globalSearchInput');
    if (searchInp && q) searchInp.value = q;
}

async function loadActiveEventsBanner() {
    const bannerBox = document.getElementById('activeEventTopBanner');
    if (!bannerBox) return;
    try {
        const res = await fetch('/api/settings/events');
        if (!res.ok) return;
        const data = await res.json();
        const activeList = data.active_events || [];
        if (!activeList.length) {
            bannerBox.classList.add('d-none');
            return;
        }
        const ev = activeList[0];
        bannerBox.classList.remove('d-none');

        let voucherBtnHtml = '';
        if (ev.voucher_code) {
            const discount = Number(ev.voucher_discount || 0).toLocaleString('vi-VN');
            voucherBtnHtml = `<button type="button" class="btn btn-light btn-sm fw-bold" onclick="claimHomeStarterVoucher('${ev.voucher_code}')">🎟 Lưu Mã ${ev.voucher_code} (-${discount} Xu)</button>`;
        }

        bannerBox.innerHTML = `
            <div class="p-2 px-3 rounded-3 mb-3 text-white d-flex flex-wrap justify-content-between align-items-center gap-2 shadow-sm"
                 style="background: linear-gradient(90deg, rgb(15, 23, 42) 0%, ${ev.theme_color || 'rgb(118, 185, 0)'} 100%); border: 1.5px solid ${ev.theme_color || 'rgb(118, 185, 0)'};">
                <div>
                    <span class="badge bg-warning text-dark fw-bold me-2">🎉 SỰ KIỆN ${ev.date_label} ĐANG BẬT</span>
                    <strong>${ev.title}</strong>
                    <div class="small opacity-90">${ev.banner_slogan || ''} (Lịch: ${ev.start_date || 'Hôm nay'} đến ${ev.end_date || '31/12/2026'} | Quỹ: ${Number(ev.budget_xu || 0).toLocaleString('vi-VN')} Xu)</div>
                </div>
                <div class="d-flex gap-2">
                    ${voucherBtnHtml}
                    <a href="/services/minigame/minigame.html" class="btn btn-warning btn-sm fw-bold text-dark">🎡 Quay Thưởng x${ev.bonus_multiplier || 1.5}</a>
                </div>
            </div>
        `;
    } catch (err) {}
}

async function loadHomeVouchersStrip() {
    const stripBox = document.getElementById('homeVouchersStrip');
    if (!stripBox) return;
    try {
        const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
        const uid = user && user.id ? user.id : '';
        const res = await fetch(`/api/vouchers/list?user_id=${uid}`);
        if (!res.ok) return;
        const data = await res.json();
        const vouchers = (data.vouchers || []).slice(0, 4);
        const savedCodes = new Set(data.saved_codes || []);
        const claimedCount = Number(data.user_claimed_count || 0);
        const maxClaims = Number(data.max_user_claims || 3);

        stripBox.innerHTML = vouchers.map((v) => {
            const isSaved = savedCodes.has(v.code);
            const limitReached = !isSaved && claimedCount >= maxClaims;
            let btnHtml = '';
            if (isSaved) {
                btnHtml = `<button class="btn btn-secondary btn-sm py-0 px-2 disabled">✔ Đã lưu</button>`;
            } else if (limitReached) {
                btnHtml = `<a href="/services/minigame/farm.html" class="btn btn-outline-warning btn-sm py-0 px-2 fw-bold">🌱 Săn thêm</a>`;
            } else {
                btnHtml = `<button class="btn btn-nvidia btn-sm py-0 px-2" onclick="claimHomeStarterVoucher('${v.code}')">Lưu mã (${claimedCount}/${maxClaims})</button>`;
            }
            return `
                <div class="col-6 col-md-3">
                    <div class="p-2 border rounded bg-surface d-flex justify-content-between align-items-center gap-2 h-100">
                        <div class="text-truncate">
                            <span class="badge bg-nvidia mb-1">${v.code}</span>
                            <div class="small fw-bold text-truncate">${v.title}</div>
                            <small class="text-muted" style="font-size:0.7rem;">Đơn tối thiểu: ${formatVND(v.min_order_value)}</small>
                        </div>
                        <div class="flex-shrink-0">${btnHtml}</div>
                    </div>
                </div>
            `;
        }).join('');
    } catch (err) {}
}

async function claimHomeStarterVoucher(code) {
    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    if (!user || !user.id) {
        showNividaXPopup('Vui lòng đăng nhập tài khoản để lưu Mã giảm giá vào Ví!', 'Cần Đăng Nhập', '🎟', () => {
            window.location.href = '/services/auth/auth.html';
        });
        return;
    }
    try {
        const res = await fetch('/api/vouchers/claim', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: user.id, voucher_code: code })
        });
        const data = await res.json();
        if (res.ok) {
            notifyToast(data.message || `Đã lưu mã ${code} thành công!`, 'success');
            loadHomeVouchersStrip();
        } else if (data.redirect_game) {
            showNividaXPopup(data.error, '🌱 Đã Nhận Đủ 3 Mã Khởi Đầu', '🎁', () => {
                window.location.href = '/services/minigame/farm.html';
            });
            loadHomeVouchersStrip();
        } else {
            notifyToast(data.error || 'Không thể lưu mã', 'warning');
        }
    } catch (err) {}
}

async function loadProducts() {
    const grid = document.getElementById('productGrid');
    const recGrid = document.getElementById('recommendedGrid');
    const relatedSec = document.getElementById('relatedProductsSection');
    const relatedGrid = document.getElementById('relatedProductsGrid');
    const countBadge = document.getElementById('productCountBadge');
    const recReasonEl = document.getElementById('recAlgorithmReason');

    const params = new URLSearchParams(window.location.search);
    const q = (document.getElementById('globalSearchInput')?.value || params.get('q') || '').trim();
    const cat = document.getElementById('filterCategory')?.value ?? (params.get('category') || '');
    const brand = document.getElementById('filterBrand')?.value || '';
    const shopTier = document.getElementById('filterShopTier')?.value || '';
    const minPrice = document.getElementById('filterMinPrice')?.value || '';
    const maxPrice = document.getElementById('filterMaxPrice')?.value || '';
    const minRating = document.getElementById('filterMinRating')?.value || '';
    const sortBy = document.getElementById('filterSortBy')?.value || 'popular';
    const flashOnly = document.getElementById('filterFlashSale')?.checked ? '1' : '';

    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const uid = user && user.id ? user.id : '';
    const viewedIds = typeof getViewedProductIds === 'function' ? getViewedProductIds().join(',') : '';
    const cartCats = typeof getCart === 'function'
        ? [...new Set(getCart().map(i => i.category).filter(Boolean))].join(',')
        : '';

    const queryObj = new URLSearchParams({
        q,
        category: cat,
        brand,
        shop_tier: shopTier,
        min_price: minPrice,
        max_price: maxPrice,
        min_rating: minRating,
        sort_by: sortBy,
        flash_sale: flashOnly,
        user_id: uid,
        viewed_ids: viewedIds,
        cart_categories: cartCats
    });

    try {
        const res = await fetch(`/api/home/products?${queryObj.toString()}`);
        const data = await res.json();
        homeAllProducts = data.products || [];
        homeRecommendedProducts = data.recommended_products || [];
        homeRelatedProducts = data.related_products || [];

        if (countBadge) {
            countBadge.textContent = `${homeAllProducts.length} sản phẩm`;
        }
        if (recReasonEl && data.algorithm_metadata && data.algorithm_metadata.reason_summary) {
            recReasonEl.textContent = data.algorithm_metadata.reason_summary;
        }

        if (recGrid) {
            recGrid.innerHTML = homeRecommendedProducts.slice(0, 8).map(p => renderSingleProductCard(p, true)).join('');
        }

        if (grid) {
            if (!homeAllProducts.length) {
                const isGarb = data.search_meta && data.search_meta.is_garbage;
                const icon = isGarb ? '🚫' : '🔍';
                const mainText = isGarb ? 'Từ khóa tìm kiếm không hợp lệ (0 kết quả)' : 'Không tìm thấy sản phẩm khớp chính xác';
                grid.innerHTML = `
                    <div class="col-12">
                        <div class="p-4 text-center bg-surface border rounded-3">
                            <div class="fs-2 mb-2">${icon}</div>
                            <h6 class="fw-bold text-nvidia">${mainText}</h6>
                            <p class="small text-muted mb-2">Không có sản phẩm nào khớp với từ khóa <strong>"${q}"</strong>. Hãy thử từ khóa khác hoặc bấm nút Làm mới bộ lọc!</p>
                            <button class="btn btn-outline-nvidia btn-sm" onclick="resetHomeFilters()">🔄 Xem toàn bộ sản phẩm</button>
                        </div>
                    </div>
                `;
            } else {
                grid.innerHTML = homeAllProducts.map(p => renderSingleProductCard(p, false)).join('');
            }
        }

        if (relatedSec && relatedGrid) {
            if (homeRelatedProducts.length > 0) {
                relatedSec.classList.remove('d-none');
                relatedGrid.innerHTML = homeRelatedProducts.map(p => renderSingleProductCard(p, false)).join('');
            } else {
                relatedSec.classList.add('d-none');
            }
        }

        renderFeaturedStoresStrip();
    } catch (err) {}
}

function getShopBadgeHtml(p) {
    const tier = String(p.shop_tier || (p.is_mall ? 'mall' : 'normal')).toLowerCase();
    const tick = Number(p.verified_tick || 0) === 1
        ? `<span class="text-info ms-1" title="Tích Xanh Chính Chủ">✔</span>`
        : '';
    if (tier === 'mall') {
        return `<span class="badge bg-danger me-1" style="font-size:0.62rem;">MALL</span>${tick}`;
    }
    if (tier === 'favorite') {
        return `<span class="badge bg-warning text-dark me-1" style="font-size:0.62rem;">YÊU THÍCH</span>${tick}`;
    }
    return `<span class="badge bg-secondary me-1" style="font-size:0.62rem;">SHOP</span>${tick}`;
}

function renderSingleProductCard(p, isRecommended = false) {
    const imgUrl = getProductImageUrl(p);
    const fbUrl = getProductImageUrl(p, true);
    const isFav = typeof isProductFavorited === 'function' && isProductFavorited(p.id);
    const unitTxt = p.unit || 'Chiếc';
    const shopName = p.company_name || p.seller_name || 'Nivida Store';
    const sellerId = p.seller_id || 1;
    const safeProdJson = JSON.stringify({
        id: p.id,
        name: p.name,
        price: p.price,
        image_url: p.image_url || '',
        category: p.category || 'gpu',
        unit: unitTxt,
        warranty_policy: p.warranty_policy || 'Bảo hành 12 tháng tại Shop'
    }).replace(/"/g, '&quot;');

    const badgeClass = isRecommended ? 'bg-nvidia' : 'bg-secondary';
    const badgeText = isRecommended ? '✨ ĐỀ XUẤT' : (p.discount_badge || p.category.toUpperCase());
    const ratingValue = Number(p.rating || 4.9).toFixed(1);

    let oldPriceHtml = '';
    if (Number(p.old_price || 0) > Number(p.price || 0)) {
        oldPriceHtml = `<small class="text-muted text-decoration-line-through d-block" style="font-size:0.72rem;">${formatVND(p.old_price)}</small>`;
    }

    return `
        <div class="col-6 col-md-4 col-lg-3">
            <div class="bg-surface border rounded-3 p-3 h-100 d-flex flex-column justify-content-between product-card position-relative">
                <div>
                    <div class="d-flex justify-content-between align-items-center mb-1">
                        <span class="badge ${badgeClass}" style="font-size:0.65rem;">${badgeText}</span>
                        <small class="text-warning fw-bold">★ ${ratingValue}</small>
                    </div>
                    <a href="/services/product/product-detail.html?id=${p.id}" onclick="addViewedProductId(${p.id})" class="text-decoration-none text-reset">
                        <div class="text-center p-2 mb-2" style="height: 135px; display:flex; align-items:center; justify-content:center;">
                            <img src="${imgUrl}" alt="${p.name}" style="max-height: 120px; max-width: 100%; object-fit: contain;" onerror="this.onerror=null;this.src='${fbUrl}'">
                        </div>
                        <h6 class="small fw-bold mb-1" style="line-height:1.35; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden;">${p.name}</h6>
                    </a>
                    <div class="mb-1">
                        <strong class="text-nvidia fs-6">${formatVND(p.price)}</strong>
                        <small class="text-muted">/${unitTxt}</small>
                        ${oldPriceHtml}
                    </div>
                    <div class="small mb-2 text-truncate">
                        ${getShopBadgeHtml(p)}
                        <a href="/services/seller/store.html?seller_id=${sellerId}" class="text-decoration-none text-muted fw-semibold" style="font-size:0.73rem;">${shopName}</a>
                    </div>
                    <div class="d-flex justify-content-between align-items-center small text-muted mb-2" style="font-size:0.7rem;">
                        <span>Đã bán: ${p.sold_count || 0} ${unitTxt}</span>
                        <span>Kho: ${p.stock || 0}</span>
                    </div>
                </div>
                <div class="d-flex gap-1 pt-2 border-top">
                    <button type="button" class="btn ${isFav ? 'btn-danger' : 'btn-outline-danger'} btn-sm py-1 px-2"
                            title="Thêm vào Yêu thích (Wishlist) & Nhận thông báo khi giảm giá"
                            onclick="toggleFavoriteGlobal(${safeProdJson}, this)">
                        ❤️
                    </button>
                    <button type="button" class="btn btn-nvidia btn-sm py-1 flex-fill fw-semibold"
                            onclick="addToCartGlobal(${safeProdJson})">
                        🛒 + Giỏ hàng
                    </button>
                </div>
            </div>
        </div>
    `;
}

async function renderFeaturedStoresStrip() {
    const box = document.getElementById('featuredStoresStrip');
    if (!box) return;
    try {
        const res = await fetch('/api/seller/list-stores');
        if (!res.ok) return;
        const stores = (await res.json()).slice(0, 8);
        box.innerHTML = stores.map(s => {
            const tier = String(s.shop_tier || 'normal').toLowerCase();
            const badge = tier === 'mall'
                ? '<span class="badge bg-danger me-1">MALL</span>'
                : (tier === 'favorite' ? '<span class="badge bg-warning text-dark me-1">YÊU THÍCH</span>' : '<span class="badge bg-secondary me-1">SHOP</span>');
            const tick = Number(s.verified_tick || 0) === 1 ? '<span class="text-info ms-1">✔</span>' : '';
            return `
                <a href="/services/seller/store.html?seller_id=${s.id}"
                   class="btn btn-sm btn-outline-secondary text-reset text-decoration-none d-inline-flex align-items-center"
                   style="border-color:${s.shop_theme_color || 'rgb(118,185,0)'};">
                    ${badge}
                    <strong class="small">${s.company_name || s.full_name}</strong>
                    ${tick}
                </a>
            `;
        }).join('');
    } catch (err) {}
}

function applyHomeFilters(e) {
    if (e) e.preventDefault();
    loadProducts();
}

function resetHomeFilters() {
    ['filterCategory', 'filterBrand', 'filterShopTier', 'filterMinPrice', 'filterMaxPrice', 'filterMinRating'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = '';
    });
    const sortEl = document.getElementById('filterSortBy');
    if (sortEl) sortEl.value = 'popular';
    const flashEl = document.getElementById('filterFlashSale');
    if (flashEl) flashEl.checked = false;
    const sInp = document.getElementById('globalSearchInput');
    if (sInp) sInp.value = '';
    window.history.replaceState({}, '', '/services/home/index.html');
    loadProducts();
}

function initBrowse30sMissionTracker() {
    const timerBadge = document.getElementById('missionBrowseTimer');
    const progText = document.getElementById('missionBrowseStatusText');
    setInterval(async () => {
        if (document.hidden || homeBrowseMissionDone) return;
        homeBrowseSeconds = Math.min(30, homeBrowseSeconds + 5);
        if (timerBadge) timerBadge.textContent = `⏱ ${homeBrowseSeconds}/30s`;

        const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
        if (!user || !user.id) return;

        try {
            await fetch('/api/minigame/missions/progress', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ user_id: user.id, mission_code: 'browse_30s', add_progress: 5 })
            });
            if (homeBrowseSeconds >= 30 && !homeBrowseMissionDone) {
                homeBrowseMissionDone = true;
                const claimRes = await fetch('/api/minigame/missions/claim', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ user_id: user.id, mission_code: 'browse_30s' })
                });
                if (claimRes.ok) {
                    if (progText) progText.textContent = '🎉 Đã hoàn thành 30s lướt web! Cộng +2 Lượt quay & +5.000 Xu!';
                    if (typeof setupHeaderState === 'function') setupHeaderState();
                }
            }
        } catch (err) {}
    }, 5000);
}

function renderFloatingCompareBar() {
    const bar = document.getElementById('floatingCompareBar');
    if (bar) {
        bar.classList.add('d-none');
        bar.style.display = 'none';
    }
}
