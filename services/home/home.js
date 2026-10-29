let loadedProductsMap = {};

document.addEventListener('DOMContentLoaded', () => {
    const user = getAuthUser();
    const guestBanner = document.getElementById('guestWelcomePromoBanner');
    if (guestBanner) {
        if (!user || !user.id) {
            guestBanner.classList.remove('d-none');
        } else if (Number(user.is_verified || 0) === 0 && user.role !== 'admin') {
            guestBanner.classList.remove('d-none');
            guestBanner.innerHTML = `
                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2">
                    <div>
                        <span class="badge bg-warning text-dark fw-bold me-2">NHẬN THƯỞNG ĐỊNH DANH</span>
                        <strong>Bạn chưa xác minh định danh! Xác minh nhanh (Demo: nhập mã như CCCD09090) để nhận ngay 100.000 Xu &amp; Voucher 100K.</strong>
                    </div>
                    <a href="/services/settings/settings.html" class="btn btn-warning btn-sm fw-bold text-dark px-3">🪪 Xác Minh Nhận 100K Xu</a>
                </div>
            `;
        } else {
            guestBanner.classList.add('d-none');
        }
    }

    renderSkeletonGrid();
    loadActiveEventsBanner();
    fetchHomeProducts();
    startCountdownTimer();
    renderFloatingCompareBar();
    initHomeBrowseMissionTimer();
});

async function loadActiveEventsBanner() {
    try {
        const res = await fetch('/api/settings/events');
        if (!res.ok) return;
        const data = await res.json();
        const activeList = data.active_events || [];
        const bannerSec = document.getElementById('activeEventHeroBanner');
        if (!bannerSec) return;

        if (!activeList.length) {
            bannerSec.classList.add('d-none');
            return;
        }

        const primaryEv = activeList[0];
        const badgeEl = document.getElementById('heroEventBadge');
        const titleEl = document.getElementById('heroEventTitle');
        const sloganEl = document.getElementById('heroEventSlogan');
        if (badgeEl) badgeEl.textContent = `ĐANG DIỄN RA: SỰ KIỆN ${primaryEv.date_label} (${primaryEv.start_date} → ${primaryEv.end_date}) • NHÂN x${primaryEv.bonus_multiplier} XU`;
        if (titleEl) titleEl.textContent = primaryEv.title;
        if (sloganEl) sloganEl.textContent = primaryEv.banner_slogan;

        bannerSec.classList.remove('d-none');
        bannerSec.innerHTML = activeList.map(ev => {
            const color = ev.theme_color || 'rgb(118, 185, 0)';
            return `
                <div class="p-3 rounded-3 mb-2 text-white d-flex flex-wrap justify-content-between align-items-center gap-2 shadow-sm"
                     style="background: linear-gradient(90deg, rgb(15, 23, 42) 0%, ${color} 100%); border: 1.5px solid ${color};">
                    <div>
                        <span class="badge bg-warning text-dark fw-bold me-2">🎉 SỰ KIỆN ${ev.date_label} ĐANG BẬT</span>
                        <strong>${ev.title}</strong>
                        <span class="small d-block opacity-90">${ev.banner_slogan} (Lịch: ${ev.start_date} đến ${ev.end_date} | Quỹ: ${formatVND(ev.budget_xu)})</span>
                    </div>
                    <div class="d-flex gap-2">
                        ${ev.voucher_code ? `<button type="button" class="btn btn-light btn-sm fw-bold" onclick="saveVoucherQuick('${ev.voucher_code}', this)">🎟 Lưu Mã ${ev.voucher_code} (-${formatVND(ev.voucher_discount)})</button>` : ''}
                        <a href="/services/minigame/minigame.html" class="btn btn-warning btn-sm fw-bold text-dark">🎡 Quay Thưởng x${ev.bonus_multiplier}</a>
                    </div>
                </div>
            `;
        }).join('');
    } catch {}
}

function renderSkeletonGrid() {
    const mainGrid = document.getElementById('mainProductGrid');
    if (!mainGrid) return;
    mainGrid.innerHTML = Array.from({ length: 8 }).map(() => `
        <div class="col-6 col-md-4 col-lg-3">
            <div class="card bg-surface p-2">
                <div class="skeleton-box mb-2" style="height: 160px;"></div>
                <div class="skeleton-box mb-2" style="height: 18px; width: 75%;"></div>
                <div class="skeleton-box mb-2" style="height: 22px; width: 50%;"></div>
                <div class="skeleton-box" style="height: 30px;"></div>
            </div>
        </div>
    `).join('');
}

function startCountdownTimer() {
    let totalSeconds = 2 * 3600 + 45 * 60 + 19;
    setInterval(() => {
        if (totalSeconds <= 0) totalSeconds = 3 * 3600;
        totalSeconds--;
        const h = String(Math.floor(totalSeconds / 3600)).padStart(2, '0');
        const m = String(Math.floor((totalSeconds % 3600) / 60)).padStart(2, '0');
        const s = String(totalSeconds % 60).padStart(2, '0');
        const elH = document.getElementById('cdHours');
        const elM = document.getElementById('cdMins');
        const elS = document.getElementById('cdSecs');
        if (elH) elH.textContent = h;
        if (elM) elM.textContent = m;
        if (elS) elS.textContent = s;
    }, 1000);
}

function quickCategoryFilter(cat) {
    const url = cat ? `/services/home/index.html?category=${encodeURIComponent(cat)}` : '/services/home/index.html';
    window.history.replaceState({}, '', url);
    fetchHomeProducts();
}

function filterByStoreId(sellerId) {
    if (!sellerId) {
        window.location.href = '/services/home/index.html';
        return;
    }
    window.location.href = `/services/seller/store.html?seller_id=${encodeURIComponent(sellerId)}`;
}

function resetHomeFilters() {
    if (document.getElementById('filterShopTier')) document.getElementById('filterShopTier').value = '';
    document.getElementById('filterBrand').value = '';
    document.getElementById('filterPriceRange').value = '';
    document.getElementById('filterRating').value = '';
    document.getElementById('filterSortBy').value = 'newest';
    const searchInput = document.getElementById('globalSearchInput');
    if (searchInput) searchInput.value = '';
    window.history.replaceState({}, '', '/services/home/index.html');
    fetchHomeProducts();
}

function getShopTierBadgeHtml(p) {
    const tier = (p.shop_tier || (p.is_mall ? 'mall' : 'normal')).toLowerCase();
    const tick = Number(p.verified_tick || 0) === 1
        ? `<span class="badge rounded-pill ms-1" style="background:rgb(2, 132, 199);color:rgb(255,255,255);font-size:0.6rem;" title="Tích xanh chính chủ">✔</span>`
        : '';
    if (tier === 'mall') {
        return `<span class="badge bg-danger text-white" style="font-size:0.62rem;">🛡 SHOP MALL</span>${tick}`;
    }
    if (tier === 'favorite') {
        return `<span class="badge bg-warning text-dark" style="font-size:0.62rem;">⭐ YÊU THÍCH</span>${tick}`;
    }
    return `<span class="badge bg-secondary" style="font-size:0.62rem;">🏪 SHOP THƯỜNG</span>${tick}`;
}

function renderCustomSellerBanner(profile) {
    const box = document.getElementById('customSellerBannerBox');
    if (!box) return;
    if (!profile) {
        box.classList.add('d-none');
        box.innerHTML = '';
        return;
    }
    const color = profile.shop_theme_color || 'rgb(118, 185, 0)';
    const badgeHtml = getShopTierBadgeHtml(profile);
    box.classList.remove('d-none');
    box.innerHTML = `
        <div class="p-4 rounded-3 text-white shadow-sm d-flex flex-wrap justify-content-between align-items-center gap-3"
             style="background: linear-gradient(135deg, rgb(15, 23, 42) 0%, ${color} 100%); border: 2px solid ${color};">
            <div>
                <div class="d-flex align-items-center gap-2 mb-1">
                    ${badgeHtml}
                    <span class="badge bg-dark">GIAN HÀNG ĐỐI TÁC</span>
                </div>
                <h3 class="fw-bold m-0">${profile.company_name || profile.full_name}</h3>
                <p class="small mb-0 mt-1 opacity-90">${profile.shop_slogan || 'Gian hàng phân phối sản phẩm chính hãng'}</p>
            </div>
            <div class="d-flex gap-2">
                <a href="/services/seller/store.html?seller_id=${profile.id}" class="btn btn-warning btn-sm fw-bold text-dark">🏪 Mở Trang Gian Hàng Riêng</a>
                <button type="button" class="btn btn-light btn-sm fw-bold" onclick="openChatWithSeller(${profile.id})">💬 Chat Trực Tiếp Với Shop</button>
                <button type="button" class="btn btn-outline-light btn-sm" onclick="resetHomeFilters()">← Quay lại Toàn Sàn</button>
            </div>
        </div>
    `;
}

function renderStoresStrip(stores) {
    const strip = document.getElementById('homeStoresStrip');
    if (!strip || !stores) return;
    strip.innerHTML = stores.map(s => {
        const color = s.shop_theme_color || 'rgb(118, 185, 0)';
        const tick = Number(s.verified_tick || 0) === 1 ? '✔' : '';
        const tierLabel = s.shop_tier === 'mall' ? 'MALL' : (s.shop_tier === 'favorite' ? 'YÊU THÍCH' : 'THƯỜNG');
        return `
            <a href="/services/seller/store.html?seller_id=${s.id}"
               class="btn btn-sm d-inline-flex align-items-center gap-1 text-decoration-none"
               style="border: 1.5px solid ${color}; background: transparent; color: var(--text-main); font-weight:600;">
                <span class="badge" style="background:${color};color:rgb(255,255,255);font-size:0.6rem;">${tierLabel}</span>
                <span>${s.company_name || s.full_name}</span>
                ${tick ? `<span class="text-info fw-bold">${tick}</span>` : ''}
            </a>
        `;
    }).join('');
}

function renderHomeVouchersStrip(vouchers, savedCodes, claimedCnt, maxClaims) {
    const vStrip = document.getElementById('homeVoucherStrip');
    if (!vStrip || !vouchers) return;
    const savedSet = new Set((savedCodes || []).map(c => String(c).toUpperCase()));
    const maxAllowed = Number(maxClaims || 3);
    const quotaReached = claimedCnt >= maxAllowed;

    const headerHtml = `
        <div class="col-12 mb-1">
            <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 px-1">
                <span class="small fw-bold text-nvidia">🎟 MÃ GIẢM GIÁ NHANH (Nhận tối đa ${maxAllowed} mã khởi đầu • Săn thêm tại Trồng Cây, Vòng Quay &amp; Gian hàng):</span>
                <div class="d-flex align-items-center gap-2">
                    <span class="badge bg-dark border border-nvidia">
                        Đã chọn: ${Math.min(claimedCnt, maxAllowed)}/${maxAllowed} mã khởi đầu
                    </span>
                    ${quotaReached ? `<a href="/services/minigame/farm.html" class="badge bg-warning text-dark text-decoration-none">🌱 Vào Trồng Cây &amp; Vòng Quay lấy thêm mã →</a>` : ''}
                </div>
            </div>
        </div>
    `;

    const itemsHtml = vouchers.map(v => {
        const isSaved = savedSet.has(String(v.code).toUpperCase());
        const used = Number(v.used_count || 0);
        const limit = Math.max(1, Number(v.total_limit || 100));
        const isOut = used >= limit;

        let actionBtnHtml = '';
        if (isSaved) {
            actionBtnHtml = `<button type="button" class="btn btn-secondary btn-sm py-1 px-2 fw-bold text-nowrap" disabled>✔ Đã lưu</button>`;
        } else if (isOut || quotaReached) {
            actionBtnHtml = `<a href="/services/minigame/farm.html" class="btn btn-outline-warning btn-sm py-1 px-2 fw-bold text-nowrap" title="Săn thêm Voucher qua Trồng cây, Vòng quay hoặc tại Shop">🌱 Săn thêm</a>`;
        } else {
            actionBtnHtml = `<button type="button" class="btn btn-nvidia btn-sm py-1 px-2 fw-bold text-nowrap" onclick="saveVoucherQuick('${v.code}', this)">Lưu mã</button>`;
        }

        return `
            <div class="col-6 col-md-4 col-lg">
                <div class="voucher-mini-ticket h-100">
                    <div>
                        <strong class="text-nvidia small d-block">${v.code}</strong>
                        <span class="small text-muted d-block" style="font-size:0.7rem;">Giảm ${formatVND(v.discount_value)}</span>
                        <small class="text-warning" style="font-size:0.65rem;">Còn: ${Math.max(0, limit - used)}/${limit}</small>
                    </div>
                    ${actionBtnHtml}
                </div>
            </div>
        `;
    }).join('');

    vStrip.innerHTML = headerHtml + itemsHtml;
}

async function fetchHomeProducts() {
    const params = new URLSearchParams(window.location.search);
    const category = params.get('category') || '';
    const sellerId = params.get('seller_id') || '';
    const q = params.get('q') || '';
    const shopTier = document.getElementById('filterShopTier')?.value || '';
    const brand = document.getElementById('filterBrand')?.value || '';
    const priceRange = document.getElementById('filterPriceRange')?.value || '';
    const minRating = document.getElementById('filterRating')?.value || '';
    const sortBy = document.getElementById('filterSortBy')?.value || 'newest';

    let minPrice = '', maxPrice = '';
    if (priceRange.includes('-')) [minPrice, maxPrice] = priceRange.split('-');

    const user = getAuthUser();
    const userId = user ? user.id : '';
    const viewedIds = getViewedProductIds().join(',');
    const cartItems = typeof getCart === 'function' ? getCart() : [];
    const cartCategories = cartItems.map(i => i.category || '').filter(Boolean).join(',');

    const queryUrl = `/api/home/products?category=${encodeURIComponent(category)}&seller_id=${encodeURIComponent(sellerId)}&shop_tier=${encodeURIComponent(shopTier)}&brand=${encodeURIComponent(brand)}&q=${encodeURIComponent(q)}&min_price=${minPrice}&max_price=${maxPrice}&min_rating=${minRating}&sort_by=${sortBy}&user_id=${userId}&viewed_ids=${viewedIds}&cart_categories=${encodeURIComponent(cartCategories)}`;
    const res = await fetch(queryUrl);
    const data = await res.json();

    (data.products || []).forEach(p => { loadedProductsMap[p.id] = p; });
    (data.related_products || []).forEach(p => { loadedProductsMap[p.id] = p; });
    (data.recommended_products || []).forEach(p => { loadedProductsMap[p.id] = p; });
    (data.bought_products || []).forEach(p => { loadedProductsMap[p.id] = p; });
    (data.viewed_products || []).forEach(p => { loadedProductsMap[p.id] = p; });

    renderCustomSellerBanner(data.seller_profile);
    renderStoresStrip(data.stores || []);
    renderHomeVouchersStrip(
        data.vouchers || [],
        data.saved_voucher_codes || [],
        Number(data.user_voucher_claimed_count || 0),
        Number(data.max_voucher_claims || 3)
    );

    const recGrid = document.getElementById('recommendedProductGrid');
    const recReason = document.getElementById('recommendationReasonText');
    if (recReason && data.recommendation_reason) {
        recReason.textContent = data.recommendation_reason;
    }
    if (recGrid) {
        if (data.recommended_products && data.recommended_products.length) {
            recGrid.innerHTML = data.recommended_products.slice(0, 4).map(p => renderProductCard(p, 'ĐỀ XUẤT')).join('');
        } else {
            recGrid.innerHTML = '<div class="col-12"><div class="p-3 text-center text-muted small">Chưa có dữ liệu sản phẩm. Quản trị viên có thể vào Trung tâm Admin -> Tab 2 để nạp tệp JSON thủ công.</div></div>';
        }
    }

    const combinedPersonal = [];
    const seenIds = new Set();
    (data.bought_products || []).forEach(p => {
        if (!seenIds.has(p.id)) { seenIds.add(p.id); combinedPersonal.push({ ...p, historyTag: 'Đã mua' }); }
    });
    (data.viewed_products || []).forEach(p => {
        if (!seenIds.has(p.id)) { seenIds.add(p.id); combinedPersonal.push({ ...p, historyTag: 'Vừa xem' }); }
    });

    const personalSection = document.getElementById('personalHistorySection');
    if (combinedPersonal.length > 0 && !category && !q && !sellerId) {
        personalSection.classList.remove('d-none');
        document.getElementById('personalHistoryGrid').innerHTML = combinedPersonal.slice(0, 4).map(p => renderProductCard(p, p.historyTag)).join('');
    } else if (personalSection) {
        personalSection.classList.add('d-none');
    }

    const flashSection = document.getElementById('flashSaleSection');
    if (data.flash_sale && data.flash_sale.length > 0 && !category && !q && !sellerId) {
        flashSection.classList.remove('d-none');
        document.getElementById('flashSaleGrid').innerHTML = data.flash_sale.slice(0, 4).map(p => renderProductCard(p, 'FLASH SALE')).join('');
    } else if (flashSection) {
        flashSection.classList.add('d-none');
    }

    const secTitle = document.getElementById('productSectionTitle');
    const mainGrid = document.getElementById('mainProductGrid');
    const exactList = data.products || [];
    const relatedList = data.related_products || [];

    if (q) {
        if (!exactList.length && !relatedList.length) {
            if (secTitle) secTitle.innerHTML = `🔎 Kết quả tìm kiếm cho "${q}": <span class="text-danger">0 kết quả</span>`;
            mainGrid.innerHTML = `
                <div class="col-12">
                    <div class="p-4 text-center bg-surface border rounded-3">
                        <div class="fs-2 mb-2">🔍</div>
                        <h6 class="fw-bold text-danger mb-1">Tìm thấy 0 kết quả cho từ khóa "${q}"</h6>
                        <p class="small text-muted mb-3">Từ khóa bạn nhập không khớp với sản phẩm nào hoặc chứa ký tự không hợp lệ. Vui lòng thử lại với từ khóa khác!</p>
                        <button type="button" class="btn btn-nvidia btn-sm px-4" onclick="resetHomeFilters()">Xem Tất Cả Sản Phẩm</button>
                    </div>
                </div>
            `;
            return;
        }

        if (!exactList.length && relatedList.length > 0) {
            if (secTitle) secTitle.innerHTML = `🔎 Tìm thấy <span class="text-warning">0 kết quả trùng khớp chính xác</span> cho "${q}" • Hiển thị <span class="text-nvidia">${relatedList.length} sản phẩm liên quan</span>:`;
            mainGrid.innerHTML = relatedList.map(p => renderProductCard(p, 'SP LIÊN QUAN')).join('');
            return;
        }

        if (secTitle) {
            secTitle.innerHTML = `🔎 Kết quả tìm kiếm cho "${q}": <span class="text-nvidia">${exactList.length} sản phẩm</span>`;
        }
        let htmlOut = exactList.map(p => renderProductCard(p)).join('');
        if (relatedList.length > 0) {
            htmlOut += `
                <div class="col-12 mt-4">
                    <h6 class="fw-bold text-info border-bottom pb-2">💡 Sản Phẩm Liên Quan Gợi Ý Thêm Cho "${q}" (${relatedList.length} sản phẩm):</h6>
                </div>
            ` + relatedList.slice(0, 4).map(p => renderProductCard(p, 'LIÊN QUAN')).join('');
        }
        mainGrid.innerHTML = htmlOut;
        return;
    }

    if (secTitle) secTitle.textContent = '🛍 Danh Sách Sản Phẩm Toàn Sàn';
    if (!exactList.length) {
        mainGrid.innerHTML = '<div class="col-12"><div class="p-4 text-center bg-surface border text-muted">Tìm thấy 0 kết quả khớp bộ lọc.</div></div>';
        return;
    }
    mainGrid.innerHTML = exactList.map(p => renderProductCard(p)).join('');
}

function renderProductCard(p, customRibbon = '') {
    const badgeText = customRibbon || p.discount_badge || (p.is_flash_sale ? 'SALE' : '');
    const imageUrl = getProductImageUrl(p);
    const fallbackImageUrl = getProductImageUrl(p, true);
    const thumbHtml = `<img src="${imageUrl}" class="primary-img" alt="${p.name}" onerror="this.onerror=null;this.src='${fallbackImageUrl}'">`;
    const unitLabel = p.unit || 'Chiếc';
    const warrantyLabel = p.warranty_policy || 'Bảo hành 12 tháng tại Shop';
    const tierBadge = getShopTierBadgeHtml(p);
    const shopColor = p.shop_theme_color || 'rgb(118, 185, 0)';
    const storeUrl = `/services/seller/store.html?seller_id=${p.seller_id || 1}`;
    const isFav = typeof isProductFavorited === 'function' && isProductFavorited(p.id);

    return `
        <div class="col-6 col-md-4 col-lg-3">
            <div class="card product-card bg-surface" style="border-top: 3px solid ${shopColor};">
                ${badgeText ? `<span class="discount-ribbon">${badgeText}</span>` : ''}
                <a href="/services/product/product-detail.html?id=${p.id}" class="product-thumb-wrapper text-decoration-none">
                    ${thumbHtml}
                    <div class="product-hover-specs-overlay">
                        <div class="badge mb-1" style="background:${shopColor};color:rgb(255,255,255);">Đơn vị tính: ${unitLabel}</div>
                        <div class="small fw-bold">${p.company_name || 'Nivida Store'}</div>
                        <small class="mt-1 text-info">🛡 ${warrantyLabel}</small>
                    </div>
                </a>
                <div class="card-body p-2 p-md-3 d-flex flex-column justify-content-between">
                    <div>
                        <div class="d-flex justify-content-between align-items-center mb-1">
                            <div class="d-flex gap-1 align-items-center flex-wrap">
                                ${tierBadge}
                                <span class="badge bg-dark border border-secondary" style="font-size:0.62rem;">${unitLabel}</span>
                            </div>
                            <small class="text-warning fw-bold">★ ${Number(p.rating || 5).toFixed(1)}</small>
                        </div>
                        <h6 class="card-title fw-bold mb-1 small">
                            <a href="/services/product/product-detail.html?id=${p.id}" class="text-decoration-none text-reset">${p.name}</a>
                        </h6>
                        <div class="mb-1">
                            <span class="text-nvidia fw-bold">${formatVND(p.price)}</span>
                            <small class="text-muted">/${unitLabel}</small>
                        </div>
                        <a href="${storeUrl}" class="small text-muted d-block mb-2 text-decoration-none" style="font-size:0.73rem;">
                            🏪 <strong style="color:${shopColor};">${p.company_name || 'Nivida Store'}</strong> • Đã bán ${p.sold_count || 0}
                        </a>
                    </div>
                    <div class="d-flex gap-1">
                        <button onclick="openQuickView(${p.id})" class="btn btn-outline-secondary btn-sm py-1 px-2" title="Xem nhanh">👁</button>
                        <button onclick="toggleFavoriteGlobal(${p.id}, this)" class="btn ${isFav ? 'btn-danger' : 'btn-outline-danger'} btn-sm py-1 px-2" title="Đánh dấu Ưa thích để đưa vào So sánh">❤️</button>
                        <button onclick="quickAdd(${p.id})" class="btn btn-nvidia btn-sm py-1 flex-fill">+ Giỏ hàng</button>
                    </div>
                </div>
            </div>
        </div>
    `;
}

function openQuickView(id) {
    const p = loadedProductsMap[id];
    if (!p) return;
    const unitLabel = p.unit || 'Chiếc';
    document.getElementById('qvName').textContent = `${p.name} (${unitLabel})`;
    document.getElementById('qvBody').innerHTML = `
        <div class="mb-2">${getShopTierBadgeHtml(p)} <a href="/services/seller/store.html?seller_id=${p.seller_id || 1}" class="fw-bold ms-1 text-nvidia text-decoration-none">🏪 ${p.company_name || 'Nivida Store'}</a></div>
        <p class="text-nvidia fw-bold fs-4 mb-2">${formatVND(p.price)} <small class="text-muted fs-6">/ ${unitLabel}</small></p>
        <p class="small text-muted mb-3">${p.description}</p>
        <div class="d-flex gap-2">
            <button class="btn btn-nvidia flex-fill" onclick="quickAdd(${p.id}); closeQuickView();">+ Thêm Vào Giỏ Hàng</button>
            <button class="btn btn-outline-danger" onclick="toggleFavoriteGlobal(${p.id}); closeQuickView();">❤️ Ưa Thích</button>
            <a href="/services/product/product-detail.html?id=${p.id}" class="btn btn-outline-secondary">Chi Tiết</a>
        </div>
    `;
    document.getElementById('quickViewModal').classList.remove('d-none');
}

function closeQuickView() {
    document.getElementById('quickViewModal').classList.add('d-none');
}

function clearCompareSelection() {
    localStorage.removeItem('favorite_ids');
    localStorage.removeItem('compare_ids');
    renderFloatingCompareBar();
    fetchHomeProducts();
}

function renderFloatingCompareBar() {
    const favs = typeof getFavoriteIds === 'function' ? getFavoriteIds() : [];
    const carts = typeof getCart === 'function' ? getCart().map(i => i.id) : [];
    const bar = document.getElementById('floatingCompareBar');
    if (!bar) return;
    if (!favs.length && !carts.length) {
        bar.classList.add('d-none');
        return;
    }
    bar.classList.remove('d-none');
    document.getElementById('compareBarItems').innerHTML = `
        <span class="small fw-bold text-nvidia">Sẵn sàng so sánh:</span>
        <span class="badge bg-danger">❤️ ${favs.length} SP Ưa thích</span>
        <span class="badge bg-info text-dark">🛒 ${carts.length} SP Giỏ hàng</span>
    `;
}

async function saveVoucherQuick(code, btnEl) {
    const user = getAuthUser();
    if (!user) {
        showNividaXPopup('Vui lòng đăng nhập tài khoản để lưu mã Voucher!', 'Cần Đăng Nhập', '🎟', () => {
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
        showNividaXPopup(
            data.error || 'Bạn có thể tham gia Trồng Cây Voucher, Vòng Quay hoặc vào Gian hàng của Shop để lấy thêm mã!',
            '🌱 Săn Thêm Voucher Tại Game & Shop',
            '🎟'
        );
    }
    await fetchHomeProducts();
}

function quickAdd(id) {
    const p = loadedProductsMap[id];
    if (!p) return;
    addToCartGlobal(p);
    fetchHomeProducts();
}

function clearViewedHistory() {
    localStorage.removeItem('viewed_products');
    fetchHomeProducts();
}

function initHomeBrowseMissionTimer() {
    const user = getAuthUser();
    const isLoggedIn = Boolean(user && user.id);
    let browseSec = Number(sessionStorage.getItem('home_browse_sec') || 0);
    const timerBadge = document.getElementById('homeBrowseTimerBadge');
    const timerText = document.getElementById('homeBrowseMissionText');

    setInterval(async () => {
        browseSec = Math.min(30, browseSec + 5);
        sessionStorage.setItem('home_browse_sec', String(browseSec));
        if (timerBadge) timerBadge.textContent = `⏱ ${browseSec}/30s`;

        if (isLoggedIn && browseSec <= 30 && browseSec % 10 === 0) {
            const res = await fetch('/api/minigame/missions/progress', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'X-User-Id': String(user.id) },
                body: JSON.stringify({ mission_code: 'browse_30s', add_progress: 10, user_id: user.id })
            });
            if (res.ok && browseSec === 30) {
                const claimRes = await fetch('/api/minigame/missions/claim', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-User-Id': String(user.id) },
                    body: JSON.stringify({ mission_code: 'browse_30s', user_id: user.id })
                });
                if (claimRes.ok) {
                    if (timerText) timerText.innerHTML = `<strong class="text-nvidia">🎉 Đã hoàn thành 30s lướt web! Cộng +2 Lượt quay &amp; +5.000 Xu!</strong>`;
                    if (typeof setupHeaderState === 'function') setupHeaderState();
                } else if (timerText) {
                    timerText.innerHTML = `<strong class="text-nvidia">✅ Đã hoàn thành nhiệm vụ lướt web hôm nay!</strong>`;
                }
            }
        }
    }, 5000);
}
