let __homeAllProductsCache = [];
let __homeFeaturedStoresCache = [];
let __browseSecondsElapsed = 0;
let __browseMissionTimer = null;

async function ensureNvidiaBrandLogoVisible() {
    document.querySelectorAll('a[href*="pc-builder"] .badge').forEach(b => b.remove());
    document.querySelectorAll('.nv-fallback-logo-badge').forEach(b => b.remove());

    let customLogoUrl = '/assets/icons/icon.png';
    try {
        const res = await fetch('/api/home/site-assets');
        if (res.ok) {
            const data = await res.json();
            const assets = data.assets || data || {};
            if (assets.brand_logo || assets.logo) {
                customLogoUrl = assets.brand_logo || assets.logo;
            }
        }
    } catch (e) {}

    const brandLinks = document.querySelectorAll('#header-placeholder a[href*="index.html"], header a.navbar-brand');
    brandLinks.forEach(link => {
        const children = Array.from(link.children);
        const imgEl = link.querySelector('img');
        const textBox = children.find(el => el.tagName !== 'IMG' && (el.textContent.trim() === 'N' || el.classList.contains('bg-nvidia') || el.style.width === '38px' || el.style.width === '40px'));

        if (imgEl) {
            imgEl.src = customLogoUrl + '?v=' + Date.now();
            imgEl.className = 'brand-logo-img me-2';
            imgEl.style.display = 'inline-block';
            imgEl.classList.remove('d-none');
            if (textBox) {
                textBox.style.display = 'none';
            }
            imgEl.onerror = function() {
                imgEl.style.display = 'none';
                if (textBox) textBox.style.display = 'inline-flex';
            };
        }
    });

    document.querySelectorAll('#cat-speech-bubble, .cat-speech-bubble, .nv-cat-bubble').forEach(el => {
        if ((el.textContent || '').length > 55) {
            el.textContent = 'Meow~ Bấm Mèo để tìm đồ & gắp vào Giỏ nha! 🐾';
        }
    });
}

function syncUrlParamsToFilters() {
    const params = new URLSearchParams(window.location.search);
    const ordRedirect = params.get('ord');
    if (ordRedirect) {
        window.location.href = `/services/seller/order-detail.html?id=${encodeURIComponent(ordRedirect)}`;
        return;
    }
    const prodRedirect = params.get('p');
    if (prodRedirect) {
        window.location.href = `/services/product/product-detail.html?id=${encodeURIComponent(prodRedirect)}`;
        return;
    }

    const cat = params.get('cat') || params.get('category') || '';
    const q = params.get('q') || '';
    const shopTier = params.get('shop_tier') || '';
    const sortBy = params.get('sort_by') || '';
    const catEl = document.getElementById('homeFilterCategory');
    if (catEl && cat) catEl.value = cat;
    const tierEl = document.getElementById('homeFilterShopTier');
    if (tierEl && shopTier) tierEl.value = shopTier;
    const sortEl = document.getElementById('homeFilterSortBy');
    if (sortEl && sortBy) sortEl.value = sortBy;

    const applySearchAndLogo = () => {
        const searchInput = document.getElementById('globalSearchInput');
        if (searchInput && q) {
            searchInput.value = q;
        }
        ensureNvidiaBrandLogoVisible();
    };
    applySearchAndLogo();
    setTimeout(applySearchAndLogo, 180);
    setTimeout(applySearchAndLogo, 550);
}

async function loadActiveEventsBanner() {
    document.querySelectorAll('a[href*="pc-builder"] .badge').forEach(b => b.remove());
    const bannerSec = document.getElementById('activeEventHeroBanner');
    const codeEl = document.getElementById('bannerCampaignCode');
    const titleEl = document.getElementById('bannerCampaignTitle');
    const descEl = document.getElementById('bannerCampaignDesc');
    if (bannerSec) bannerSec.classList.remove('d-none');
    try {
        const res = await fetch('/api/settings/events');
        if (!res.ok) return;
        const data = await res.json();
        const events = data.events || [];
        const activeEv = events.find(e => Number(e.is_active) === 1);
        if (activeEv) {
            if (codeEl) codeEl.textContent = `🔥 CHIẾN DỊCH ${activeEv.event_code}: ĐANG DIỄN RA`;
            if (titleEl) titleEl.textContent = activeEv.event_name || activeEv.title || 'Siêu Hội Mua Sắm Công Nghệ Nvidia Store';
            if (descEl) descEl.textContent = activeEv.description || activeEv.slogan || 'Săn siêu voucher, tích lũy Xu đổi quà công nghệ & bảo vệ người mua 100%.';
        }
    } catch (e) {}
}

async function loadHomeVouchersStrip() {
    const stripBox = document.getElementById('homeVoucherStrip');
    if (!stripBox) return;
    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const uid = user ? user.id : '';
    try {
        const res = await fetch(`/api/vouchers/list?user_id=${uid}&active_only=1`);
        const data = await res.json();
        const rawList = data.home_vouchers || data.vouchers || [];
        const validList = rawList.filter(v => !v.is_expired && !v.is_out_of_stock && (v.remaining_uses === undefined || v.remaining_uses > 0)).slice(0, 6);
        if (!validList.length) {
            stripBox.innerHTML = `<div class="col-12 text-muted small">Hiện chưa có mã voucher khả dụng.</div>`;
            return;
        }
        stripBox.innerHTML = validList.map(v => {
            const claimed = Boolean(v.is_claimed);
            const used = Boolean(v.is_used);
            const canClick = !claimed && !used && v.can_claim !== false;
            const btnText = used ? 'Đã Dùng' : (claimed ? 'Đã Lưu Ví' : 'Lưu Mã');
            return `
                <div class="col-md-4 col-lg-2">
                    <div class="nv-adaptive-card p-2 h-100 shadow-sm d-flex flex-column justify-content-between">
                        <div>
                            <div class="d-flex justify-content-between align-items-center mb-1">
                                <span class="badge bg-danger font-monospace">${v.code}</span>
                                <small class="text-nvidia fw-bold" style="font-size:10px;">Còn ${v.remaining_uses ?? 20} lượt</small>
                            </div>
                            <div class="fw-bold small text-truncate">${v.title || ('Giảm ' + formatVND(v.discount_value))}</div>
                            <small class="text-muted d-block">Đơn từ: ${formatVND(v.min_order_value || 0)}</small>
                        </div>
                        <button type="button" class="btn btn-sm mt-2 fw-bold ${canClick ? 'btn-nvidia' : 'btn-outline-secondary'}" ${canClick ? '' : 'disabled'} onclick="claimHomeStarterVoucher('${v.code}')">
                            ${btnText}
                        </button>
                    </div>
                </div>
            `;
        }).join('');
    } catch (e) {}
}

async function claimHomeStarterVoucher(code) {
    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    if (!user || !user.id) {
        if (typeof notifyToast === 'function') notifyToast('Vui lòng đăng nhập để lưu Voucher!', 'warning');
        window.location.href = '/services/auth/auth.html';
        return;
    }
    try {
        const res = await fetch('/api/vouchers/claim', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: user.id, code: code, voucher_code: code })
        });
        const data = await res.json();
        if (!res.ok) {
            if (typeof notifyToast === 'function') notifyToast(data.message || data.error || `Mã ${code} đã có trong ví của bạn!`, 'info');
            loadHomeVouchersStrip();
            return;
        }
        if (typeof notifyToast === 'function') notifyToast(data.message || `Đã lưu mã ${code} vào ví Voucher!`, 'success');
        loadHomeVouchersStrip();
    } catch (e) {}
}

function getShopBadgeHtml(p) {
    const tier = (p.shop_tier || 'standard').toLowerCase();
    const tick = Number(p.verified_tick || 0) === 1 ? ' <span title="Gian hàng xác thực tích xanh">☑️</span>' : '';
    if (tier === 'mall') {
        return `<span class="badge bg-danger">👑 Shop Mall</span>${tick}`;
    }
    if (tier === 'favorite') {
        return `<span class="badge bg-warning text-dark">⭐ Yêu Thích</span>${tick}`;
    }
    return `<span class="badge bg-secondary">🏪 Gian Hàng</span>${tick}`;
}

function renderSingleProductCard(p, isRecommended = false) {
    const imgUrl = typeof getProductImageUrl === 'function' ? getProductImageUrl(p) : (p.image_url || '/assets/icons/package.svg');
    const favActive = typeof isProductFavorited === 'function' && isProductFavorited(p.id);
    const hasWarranty = Boolean(p.warranty && String(p.warranty).trim());
    const hasUnit = Boolean(p.unit && String(p.unit).trim());
    const transparencyScore = (hasWarranty ? 35 : 15) + (hasUnit ? 25 : 10) + (Number(p.price) > 0 ? 20 : 0) + (p.shop_tier === 'mall' ? 20 : 15);
    return `
        <div class="col-6 col-md-4 col-lg-3">
            <div class="card h-100 border-0 shadow-sm rounded-4 overflow-hidden nv-product-card" data-product-id="${p.id}" data-product-name="${(p.name || '').replace(/"/g, '&quot;')}">
                <div class="position-relative">
                    <a href="/services/product/product-detail.html?id=${p.id}">
                        <img src="${imgUrl}" alt="${p.name}" class="w-100" style="height: 185px; object-fit: cover;">
                    </a>
                    <div class="position-absolute top-0 start-0 p-2 d-flex flex-wrap gap-1">
                        ${getShopBadgeHtml(p)}
                        ${isRecommended ? '<span class="badge bg-success">✨ Đề xuất</span>' : ''}
                    </div>
                    <button type="button" class="btn btn-sm btn-light position-absolute top-0 end-0 m-2 rounded-circle shadow-sm" onclick="toggleFavoriteGlobal(${p.id}, this)">
                        ${favActive ? '❤️' : '🤍'}
                    </button>
                </div>
                <div class="card-body d-flex flex-column justify-content-between p-3">
                    <div>
                        <div class="d-flex justify-content-between align-items-center mb-1">
                            <small class="text-muted text-truncate">${p.store_name || p.brand || 'Nivida Official'}</small>
                            <span class="badge bg-light text-success border border-success" title="Chỉ số minh bạch thông tin & chính sách">🛡️ Minh bạch ${transparencyScore}%</span>
                        </div>
                        <a href="/services/product/product-detail.html?id=${p.id}" class="fw-bold text-decoration-none d-block text-truncate mb-1" title="${p.name}">${p.name}</a>
                        <div class="small text-muted mb-2">
                            ĐVT: <strong>${p.unit || 'Chiếc'}</strong> • BH: <strong>${p.warranty || '12 tháng'}</strong>
                        </div>
                    </div>
                    <div>
                        <div class="d-flex justify-content-between align-items-baseline mb-2">
                            <span class="fw-bold fs-6 text-nvidia">${formatVND(p.price)}</span>
                            <small class="text-muted">⭐ ${Number(p.rating || 4.9).toFixed(1)} | Đã bán ${p.sold_count || p.sold || 12}</small>
                        </div>
                        <div class="d-flex gap-1">
                            <button type="button" class="btn btn-nvidia btn-sm flex-fill" onclick='addToCartGlobal(${JSON.stringify({id: p.id, name: p.name, price: p.price, image_url: imgUrl, unit: p.unit || "Chiếc", warranty: p.warranty || "12 tháng", category: p.category || ""}).replace(/'/g, "&#39;")})'>+ Giỏ hàng</button>
                            <a href="/services/product/product-detail.html?id=${p.id}" class="btn btn-outline-secondary btn-sm">Chi tiết</a>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
}

function filterHomeByShopTier(tierKey) {
    const tierEl = document.getElementById('homeFilterShopTier');
    if (tierEl) tierEl.value = tierKey;
    loadProducts();
    document.getElementById('allProductsSection')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}
window.filterHomeByShopTier = filterHomeByShopTier;

function renderFeaturedStoresStrip() {
    const box = document.getElementById('homeStoresStrip');
    if (!box) return;

    const brandCatalog = [
        { title: "ASUS ROG Official Mall", tier: "mall", badge: "👑 Flagship Mall", voucher: "Giảm 150K", rating: 4.9, followers: "86.5k", specialty: "Card đồ họa RTX & Mainboard Z790", icon: "🎮" },
        { title: "MSI Gaming Flagship Store", tier: "mall", badge: "👑 Shop Mall", voucher: "Giảm 100K", rating: 4.9, followers: "64.2k", specialty: "Laptop Gaming, VGA & Màn hình 240Hz", icon: "⚡" },
        { title: "Logitech G & Gear Official", tier: "mall", badge: "👑 Shop Mall", voucher: "Freeship NVX", rating: 5.0, followers: "92.1k", specialty: "Chuột Pro X Superlight & Phím cơ", icon: "🎧" },
        { title: "Corsair & Elgato Vietnam", tier: "mall", badge: "👑 Shop Mall", voucher: "Giảm 80K", rating: 4.8, followers: "45.8k", specialty: "RAM DDR5, Nguồn ATX 3.0 & Tản nhiệt", icon: "🖥️" },
        { title: "Samsung Semiconductor Mall", tier: "mall", badge: "👑 Shop Mall", voucher: "Giảm 50K", rating: 4.9, followers: "71.0k", specialty: "Ổ cứng SSD NVMe 990 PRO & Màn hình", icon: "💾" },
        { title: "Razer Zone & Audio Store", tier: "favorite", badge: "⭐ Yêu Thích+", voucher: "Tặng Xu 20K", rating: 4.8, followers: "38.4k", specialty: "Tai nghe Gaming & Phụ kiện Streamer", icon: "⌨️" },
        { title: "NZXT & Lian Li Custom PC", tier: "favorite", badge: "⭐ Yêu Thích+", voucher: "Giảm 5%", rating: 4.9, followers: "29.6k", specialty: "Vỏ Case Panoramic & Tản nước AIO", icon: "🛡️" },
        { title: "Smart Home & Sức Khỏe 247", tier: "favorite", badge: "⭐ Yêu Thích", voucher: "Giảm 30K", rating: 4.8, followers: "51.3k", specialty: "Đèn Decor, Máy Massage & Balo chống sốc", icon: "🌟" }
    ];

    if (!__homeFeaturedStoresCache.length) {
        fetch('/api/seller/list-stores')
            .then(r => r.json())
            .then(d => {
                const list = Array.isArray(d) ? d : (d.stores || []);
                if (list.length) {
                    __homeFeaturedStoresCache = list;
                    renderFeaturedStoresStrip();
                }
            })
            .catch(() => {});
    }

    const baseList = __homeFeaturedStoresCache.length ? __homeFeaturedStoresCache.slice(0, 8) : brandCatalog.map((m, i) => ({ id: i + 1, product_count: 24 + i * 5 }));

    box.innerHTML = baseList.map((s, idx) => {
        const meta = brandCatalog[idx % brandCatalog.length];
        const rawName = (s.store_name || s.company_name || s.full_name || '').trim();
        const displayName = (!rawName || rawName.toLowerCase().includes('nivida official') || rawName.toLowerCase().includes('quản trị')) ? meta.title : rawName;
        const tierKey = s.shop_tier || meta.tier;
        const isMall = tierKey === 'mall';
        const badgeCls = isMall ? 'bg-danger' : 'bg-warning text-dark';
        const badgeTxt = s.tier_badge || meta.badge;
        const vTag = s.voucher_tag || meta.voucher;
        const rating = s.rating || meta.rating;
        const followers = s.followers || meta.followers;
        const specialty = s.specialty || meta.specialty;

        return `
            <div class="col-12 col-sm-6 col-lg-3">
                <div class="nv-adaptive-card p-3 h-100 shadow-sm d-flex flex-column justify-content-between">
                    <div>
                        <div class="d-flex align-items-center gap-2 mb-2">
                            <div class="rounded-3 d-flex align-items-center justify-content-center fw-bold fs-5 flex-shrink-0"
                                 style="width:42px;height:42px;background:rgba(118,185,0,0.15);border:1.5px solid #76b900;">
                                ${meta.icon}
                            </div>
                            <div class="text-truncate">
                                <a href="/services/seller/store.html?seller_id=${s.id || (idx + 1)}" class="fw-bold small text-decoration-none d-block text-truncate" title="${displayName}">
                                    ${displayName} <span title="Gian hàng tích xanh xác thực">☑️</span>
                                </a>
                                <span class="badge ${badgeCls}" style="font-size:10px;">${badgeTxt}</span>
                                <span class="badge bg-success ms-1" style="font-size:10px;">🎟️ ${vTag}</span>
                            </div>
                        </div>
                        <div class="small text-muted text-truncate mb-2" title="${specialty}">📌 ${specialty}</div>
                        <div class="d-flex justify-content-between small border-top pt-2 mb-2">
                            <span>⭐ <strong>${rating}</strong> <small class="text-muted">(${followers} FL)</small></span>
                            <span>📦 <strong>${s.product_count || 28}</strong> SP</span>
                        </div>
                    </div>
                    <div class="d-flex gap-1">
                        <a href="/services/seller/store.html?seller_id=${s.id || (idx + 1)}" class="btn btn-nvidia btn-sm flex-fill py-1 fw-bold">🏪 Vào Gian Hàng</a>
                        <button type="button" class="btn btn-outline-info btn-sm py-1" onclick="filterHomeByShopTier('${tierKey}')" title="Lọc sản phẩm thuộc phân hạng Shop này">🔍 Lọc SP</button>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

async function loadProducts() {
    const mainGrid = document.getElementById('mainProductGrid');
    const recGrid = document.getElementById('recommendedProductGrid');
    const histSec = document.getElementById('personalHistorySection');
    const histGrid = document.getElementById('personalHistoryGrid');
    const flashGrid = document.getElementById('flashSaleGrid');
    const countBadge = document.getElementById('homeTotalProductsBadge');
    const recReasonEl = document.getElementById('recommendationReasonText');
    const params = new URLSearchParams(window.location.search);
    const cat = document.getElementById('homeFilterCategory')?.value || params.get('cat') || params.get('category') || '';
    const shopTier = document.getElementById('homeFilterShopTier')?.value || params.get('shop_tier') || '';
    const priceRange = document.getElementById('filterPriceRange')?.value || '';
    const minRating = document.getElementById('filterRating')?.value || '';
    const sortBy = document.getElementById('homeFilterSortBy')?.value || params.get('sort_by') || 'popular';
    const flashOnly = document.getElementById('homeFilterFlashOnly')?.checked ? '1' : '';
    const q = document.getElementById('globalSearchInput')?.value?.trim() || params.get('q') || '';
    let minPrice = params.get('min_price') || '';
    let maxPrice = params.get('max_price') || '';
    if (priceRange && priceRange.includes('-')) {
        const parts = priceRange.split('-');
        minPrice = parts[0];
        maxPrice = parts[1];
    }
    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const viewedIds = typeof getViewedProductIds === 'function' ? getViewedProductIds().join(',') : '';
    const queryObj = new URLSearchParams();
    if (q) queryObj.set('q', q);
    if (cat) queryObj.set('category', cat);
    if (shopTier) queryObj.set('shop_tier', shopTier);
    if (minPrice) queryObj.set('min_price', minPrice);
    if (maxPrice) queryObj.set('max_price', maxPrice);
    if (minRating) queryObj.set('min_rating', minRating);
    if (sortBy) queryObj.set('sort_by', sortBy);
    if (flashOnly) queryObj.set('flash_sale', '1');
    if (user && user.id) queryObj.set('user_id', user.id);
    if (viewedIds) queryObj.set('viewed_ids', viewedIds);
    try {
        const res = await fetch('/api/home/products?' + queryObj.toString());
        const data = await res.json();
        const products = data.products || [];
        const recommended = data.recommended || products.slice(0, 8);
        __homeAllProductsCache = products;
        if (data.stores && Array.isArray(data.stores) && data.stores.length) {
            __homeFeaturedStoresCache = data.stores;
        }
        renderFeaturedStoresStrip();
        if (countBadge) countBadge.textContent = `${products.length} sản phẩm`;
        if (recReasonEl && data.recommendation_reason) {
            recReasonEl.textContent = data.recommendation_reason;
        }
        if (recGrid) {
            recGrid.innerHTML = recommended.slice(0, 8).map(p => renderSingleProductCard(p, true)).join('');
        }
        if (flashGrid) {
            const flashList = products.filter(p => Number(p.is_flash_sale) === 1 || Number(p.old_price) > Number(p.price)).slice(0, 4);
            flashGrid.innerHTML = (flashList.length ? flashList : products.slice(0, 4)).map(p => renderSingleProductCard(p, false)).join('');
        }
        if (histGrid && histSec) {
            const vList = typeof getViewedProductIds === 'function' ? getViewedProductIds() : [];
            const viewedProds = products.filter(p => vList.includes(Number(p.id))).slice(0, 4);
            if (viewedProds.length) {
                histSec.classList.remove('d-none');
                histGrid.innerHTML = viewedProds.map(p => renderSingleProductCard(p, false)).join('');
            }
        }
        if (mainGrid) {
            if (!products.length) {
                mainGrid.innerHTML = `<div class="col-12 text-center py-5 text-muted">Không tìm thấy sản phẩm phù hợp với bộ lọc hiện tại.</div>`;
            } else {
                mainGrid.innerHTML = products.map(p => renderSingleProductCard(p, false)).join('');
            }
        }
    } catch (e) {}
}

function applyHomeFilters(e) {
    if (e && e.preventDefault) e.preventDefault();
    loadProducts();
}

function resetHomeFilters() {
    const ids = ['homeFilterCategory', 'homeFilterShopTier', 'filterPriceRange', 'filterRating'];
    ids.forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = '';
    });
    const sortEl = document.getElementById('homeFilterSortBy');
    if (sortEl) sortEl.value = 'popular';
    const flashEl = document.getElementById('homeFilterFlashOnly');
    if (flashEl) flashEl.checked = false;
    const searchEl = document.getElementById('globalSearchInput');
    if (searchEl) searchEl.value = '';
    loadProducts();
}

function initBrowse30sMissionTracker() {
    const timerBadge = document.getElementById('homeBrowseTimerBadge');
    const progText = document.getElementById('homeBrowseMissionText');
    if (__browseMissionTimer) clearInterval(__browseMissionTimer);
    __browseMissionTimer = setInterval(async () => {
        if (document.hidden) return;
        __browseSecondsElapsed = Math.min(30, __browseSecondsElapsed + 1);
        if (timerBadge) timerBadge.textContent = `⏱️ ${__browseSecondsElapsed}/30s`;
        if (__browseSecondsElapsed === 30) {
            clearInterval(__browseMissionTimer);
            if (progText) progText.textContent = '🎉 Đã hoàn thành 30s xem sản phẩm! Đang cộng thưởng Lượt quay...';
            const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
            if (user && user.id) {
                try {
                    await fetch('/api/minigame/missions/progress', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ user_id: user.id, mission_code: 'browse_30s', progress_delta: 30 })
                    });
                } catch (e) {}
            }
        }
    }, 1000);
}

function renderFloatingCompareBar() {
    const drawer = document.getElementById('floatingCompareDrawer');
    if (!drawer) return;
    const favIds = typeof getFavoriteIds === 'function' ? getFavoriteIds() : [];
    const cartItems = typeof getCart === 'function' ? getCart() : [];
    if (!favIds.length && !cartItems.length) {
        drawer.innerHTML = '';
        return;
    }
    drawer.innerHTML = `
        <div class="d-flex flex-wrap justify-content-between align-items-center p-3 rounded-4 bg-dark text-white shadow">
            <div class="small">
                ⚖️ <strong>Khay So Sánh 2 Luồng:</strong> Đang có <strong>${favIds.length}</strong> SP Yêu thích & <strong>${cartItems.length}</strong> SP trong Giỏ hàng sẵn sàng đối chiếu.
            </div>
            <a href="/services/compare/compare.html" class="btn btn-nvidia btn-sm">Mở Bảng So Sánh Ngay →</a>
        </div>
    `;
}

document.addEventListener('DOMContentLoaded', () => {
    syncUrlParamsToFilters();
    loadActiveEventsBanner();
    loadHomeVouchersStrip();
    loadProducts();
    initBrowse30sMissionTracker();
    renderFloatingCompareBar();
});

function triggerAiCatCatchVisibleProduct(preferredKeyword = '') {
    const cards = Array.from(document.querySelectorAll('.nv-product-card'));
    if (!cards.length) {
        if (typeof notifyToast === 'function') notifyToast('Chưa có sản phẩm nào trên màn hình!', 'warning');
        return;
    }

    let targetCard = null;
    if (preferredKeyword) {
        const kw = preferredKeyword.toLowerCase();
        targetCard = cards.find(c => (c.getAttribute('data-product-name') || '').toLowerCase().includes(kw));
    }
    if (!targetCard) {
        const visibleCards = cards.filter(c => {
            const rect = c.getBoundingClientRect();
            return rect.top >= 60 && rect.bottom <= (window.innerHeight || 900) + 180;
        });
        targetCard = visibleCards.length ? visibleCards[Math.floor(Math.random() * visibleCards.length)] : cards[0];
    }

    const prodId = Number(targetCard.getAttribute('data-product-id') || 1);
    const prodObj = (__homeAllProductsCache || []).find(p => Number(p.id) === prodId) || {
        id: prodId,
        name: targetCard.getAttribute('data-product-name') || ('Sản phẩm #' + prodId),
        price: 1590000,
        unit: 'Chiếc',
        warranty: '24 tháng',
        image_url: targetCard.querySelector('img')?.src || '/assets/icons/icon.png'
    };
    const shortName = (prodObj.name || 'Món hàng').slice(0, 20);

    const searchInput = document.getElementById('globalSearchInput') || document.querySelector('header input[type="search"], header input[type="text"]');
    const searchRect = searchInput ? searchInput.getBoundingClientRect() : { left: window.innerWidth / 2 - 80, top: 22, width: 200, height: 36 };
    const cartAnchor = document.querySelector('#headerCartCount, [href*="cart.html"], [href*="checkout.html"]') || document.body;
    const cartRect = cartAnchor.getBoundingClientRect();

    document.getElementById('nvAiCatHunterSprite')?.remove();
    const catSprite = document.createElement('div');
    catSprite.id = 'nvAiCatHunterSprite';
    catSprite.innerHTML = `🐱💨 <span style="font-size:11.5px;background:#0f172a;color:#76b900;padding:3px 8px;border-radius:99px;border:1px solid #76b900;font-weight:bold;">Lao vào thanh tìm kiếm...</span>`;
    Object.assign(catSprite.style, {
        position: 'fixed',
        left: '28px',
        bottom: '28px',
        zIndex: '99999',
        fontSize: '30px',
        pointerEvents: 'none',
        transition: 'all 0.48s cubic-bezier(0.22, 1, 0.36, 1)'
    });
    document.body.appendChild(catSprite);

    /* Bước 1: Mèo chạy vọt vào Thanh Tìm Kiếm trên Header */
    setTimeout(() => {
        catSprite.style.left = Math.max(20, searchRect.left + searchRect.width / 2 - 50) + 'px';
        catSprite.style.top = Math.max(10, searchRect.top + 2) + 'px';
        catSprite.style.bottom = 'auto';
        if (searchInput) {
            searchInput.focus();
            searchInput.value = shortName;
            searchInput.style.boxShadow = '0 0 0 3px #76b900';
        }
    }, 40);

    /* Bước 2: Mèo chui vào trong Thanh Tìm Kiếm và biến mất để lùng món hàng */
    setTimeout(() => {
        catSprite.innerHTML = `🔍✨ <span style="font-size:11px;background:#76b900;color:#0f172a;padding:2px 7px;border-radius:99px;font-weight:bold;">Đang lùng: ${shortName}...</span>`;
        catSprite.style.transform = 'scale(0.08)';
        catSprite.style.opacity = '0';
        targetCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }, 520);

    /* Bước 3: Mèo bật xuất hiện trở lại ngay tại thẻ món hàng vừa tìm thấy */
    setTimeout(() => {
        if (searchInput) searchInput.style.boxShadow = '';
        const cardRect = targetCard.getBoundingClientRect();
        targetCard.style.transition = 'transform 0.25s ease, box-shadow 0.25s ease';
        targetCard.style.boxShadow = '0 0 0 4px #76b900, 0 12px 28px rgba(118,185,0,0.45)';
        targetCard.style.transform = 'scale(1.03)';

        catSprite.style.left = Math.max(20, cardRect.left + cardRect.width / 2 - 45) + 'px';
        catSprite.style.top = Math.max(20, cardRect.top + cardRect.height / 2 - 20) + 'px';
        catSprite.style.transform = 'scale(1.05)';
        catSprite.style.opacity = '1';
        catSprite.innerHTML = `🐱🎁 <span style="font-size:11.5px;background:#76b900;color:#0f172a;padding:3px 8px;border-radius:99px;font-weight:bold;">Tìm thấy rồi: ${shortName}!</span>`;
    }, 1050);

    /* Bước 4: Mèo tha món hàng bay về thả vào Giỏ hàng */
    setTimeout(() => {
        catSprite.innerHTML = `🐱🛒 <span style="font-size:11.5px;background:#0f172a;color:#76b900;padding:3px 8px;border-radius:99px;border:1px solid #76b900;font-weight:bold;">Bỏ vào Giỏ!</span>`;
        catSprite.style.left = Math.max(20, (cartRect.left || window.innerWidth - 130)) + 'px';
        catSprite.style.top = Math.max(12, (cartRect.top || 18)) + 'px';
        catSprite.style.transform = 'scale(0.8)';
    }, 1620);

    setTimeout(() => {
        targetCard.style.boxShadow = '';
        targetCard.style.transform = '';
        catSprite.remove();
        if (typeof addToCartGlobal === 'function') {
            addToCartGlobal({
                id: prodObj.id,
                name: prodObj.name,
                price: prodObj.price,
                unit: prodObj.unit || 'Chiếc',
                warranty: prodObj.warranty || '24 tháng',
                category: prodObj.category || '',
                image_url: prodObj.image_url || '/assets/icons/icon.png'
            });
        }
        if (typeof notifyToast === 'function') {
            notifyToast(`🐾 Mèo AI đã tìm thấy "${shortName}" & bỏ vào Giỏ!`, 'success');
        }
    }, 2120);
}
window.triggerAiCatCatchVisibleProduct = triggerAiCatCatchVisibleProduct;
window.triggerAiCatCatchVisibleProduct = triggerAiCatCatchVisibleProduct;
