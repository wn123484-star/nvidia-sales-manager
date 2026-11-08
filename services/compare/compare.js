let favStreamProducts = [];
let cartStreamProducts = [];
let fullCatalogProducts = [];
let eligibleCompareMap = {};
let benchChartInstance = null;

window.formatVND = function(val) {
    return Number(val || 0).toLocaleString('vi-VN') + ' Xu';
};

document.addEventListener('DOMContentLoaded', () => {
    const savedPct = localStorage.getItem('wishlist_target_pct') || '10';
    const sel = document.getElementById('compareWishlistPctSelect');
    if (sel) sel.value = savedPct;
    loadStreamsAndInitCompare(true);
});

async function loadStreamsAndInitCompare(preserveCurrentSelection = true) {
    const prevSel = preserveCurrentSelection
        ? ['cmpSelect1', 'cmpSelect2', 'cmpSelect3'].map(id => document.getElementById(id)?.value || '')
        : ['', '', ''];

    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const uid = user && user.id ? user.id : '';
    const localFavs = typeof getFavoriteIds === 'function' ? getFavoriteIds() : [];
    const localCart = typeof getCart === 'function' ? getCart().map(i => i.id) : [];

    const url = `/api/compare/list?user_id=${encodeURIComponent(uid)}&fav_ids=${encodeURIComponent(localFavs.join(','))}&cart_ids=${encodeURIComponent(localCart.join(','))}`;
    const res = await fetch(url);
    const data = await res.json();

    favStreamProducts = data.favorite_products || [];
    cartStreamProducts = data.cart_products || [];
    fullCatalogProducts = data.all_catalog || [];

    eligibleCompareMap = {};
    favStreamProducts.forEach(p => { eligibleCompareMap[p.id] = p; });
    cartStreamProducts.forEach(p => { eligibleCompareMap[p.id] = p; });

    renderTwoStreamPills();
    populateStreamDropdowns(prevSel);
    renderComparison();
}

function renderTwoStreamPills() {
    const favCountEl = document.getElementById('favStreamCount');
    const cartCountEl = document.getElementById('cartStreamCount');
    const favBox = document.getElementById('favStreamList');
    const cartBox = document.getElementById('cartStreamList');

    if (favCountEl) favCountEl.textContent = favStreamProducts.length;
    if (cartCountEl) cartCountEl.textContent = cartStreamProducts.length;

    if (favBox) {
        if (!favStreamProducts.length) {
            favBox.innerHTML = `<span class="small text-muted">Bạn chưa đánh dấu ❤️ Yêu thích (Wishlist) sản phẩm nào. Hãy bấm nút ❤️ trên sản phẩm ở Trang chủ để đưa vào đây và nhận thông báo khi giảm giá!</span>`;
        } else {
            favBox.innerHTML = favStreamProducts.map(p => `
                <div class="d-inline-flex align-items-center gap-1 border rounded p-1 bg-surface">
                    <button type="button" class="btn btn-sm btn-outline-nvidia py-0 px-2"
                            onclick="assignProductToEmptySlot(${p.id})" title="Bấm để đưa vào ô so sánh trống">
                        ❤️ ${p.name.substring(0, 24)}... (${formatVND(p.price)})
                    </button>
                    <button type="button" class="btn btn-sm btn-warning py-0 px-2 fw-bold text-dark"
                            onclick="simulateHeaderWishlistDrop(${p.id})" title="Mô phỏng giảm giá món này & bắn thông báo về Chuông">
                        🔔 Test giảm giá
                    </button>
                </div>
            `).join('');
        }
    }

    if (cartBox) {
        if (!cartStreamProducts.length) {
            cartBox.innerHTML = `<span class="small text-muted">Giỏ hàng của bạn đang trống. Hãy thêm sản phẩm vào 🛒 Giỏ hàng để đưa vào so sánh!</span>`;
        } else {
            cartBox.innerHTML = cartStreamProducts.map(p => `
                <button type="button" class="btn btn-sm btn-outline-info py-1 px-2 d-inline-flex align-items-center gap-1"
                        onclick="assignProductToEmptySlot(${p.id})" title="Bấm để đưa vào ô so sánh trống">
                    <span>🛒 ${p.name.substring(0, 26)}...</span>
                    <span class="badge bg-info text-dark">+ Đưa vào so sánh</span>
                </button>
            `).join('');
        }
    }
}

function populateStreamDropdowns(prevSelectedIds = ['', '', '']) {
    const selects = ['cmpSelect1', 'cmpSelect2', 'cmpSelect3'];
    const favGroupHtml = favStreamProducts.length
        ? `<optgroup label="❤️ Luồng 1: Sản phẩm trong Wishlist">${favStreamProducts.map(p => `<option value="${p.id}">❤️ ${p.name} (${formatVND(p.price)})</option>`).join('')}</optgroup>`
        : '';
    const cartGroupHtml = cartStreamProducts.length
        ? `<optgroup label="🛒 Luồng 2: Sản phẩm trong Giỏ hàng">${cartStreamProducts.map(p => `<option value="${p.id}">🛒 ${p.name} (${formatVND(p.price)})</option>`).join('')}</optgroup>`
        : '';

    selects.forEach((selId, idx) => {
        const el = document.getElementById(selId);
        if (!el) return;
        el.innerHTML = `<option value="">-- Tự chọn sản phẩm ${idx + 1} (Từ Wishlist / Giỏ hàng) --</option>` + favGroupHtml + cartGroupHtml;
        const wanted = String(prevSelectedIds[idx] || '');
        if (wanted && eligibleCompareMap[Number(wanted)]) {
            el.value = wanted;
        } else {
            el.value = '';
        }
    });
}

function assignProductToEmptySlot(prodId) {
    const selects = ['cmpSelect1', 'cmpSelect2', 'cmpSelect3'].map(id => document.getElementById(id)).filter(Boolean);
    const strId = String(prodId);
    if (selects.some(s => s.value === strId)) {
        notifyToast('Sản phẩm này đã có trong ô so sánh bên dưới!', 'info');
        return;
    }
    const emptySlot = selects.find(s => !s.value);
    if (emptySlot) {
        emptySlot.value = strId;
    } else if (selects[2]) {
        selects[2].value = strId;
    }
    renderComparison();
}

function clearCompareSlots() {
    ['cmpSelect1', 'cmpSelect2', 'cmpSelect3'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = '';
    });
    renderComparison();
}

function computeProductIndicators(p, maxPriceInGroup, maxSoldInGroup) {
    const price = Number(p.price || 0);
    const oldPrice = Number(p.old_price || 0);
    const savingXu = oldPrice > price ? (oldPrice - price) : 0;
    const discountPct = oldPrice > price ? Math.round((savingXu / oldPrice) * 100) : 0;

    const tier = (p.shop_tier || (p.is_mall ? 'mall' : 'normal')).toLowerCase();
    const verified = Number(p.verified_tick || 0) === 1;
    let reputationScore = tier === 'mall' ? 92 : (tier === 'favorite' ? 82 : 70);
    if (verified) reputationScore += 6;
    reputationScore = Math.min(100, reputationScore);

    const tierLabel = tier === 'mall'
        ? '<span class="badge bg-danger">🛡 Shop Mall</span>'
        : (tier === 'favorite' ? '<span class="badge bg-warning text-dark">⭐ Shop Yêu Thích</span>' : '<span class="badge bg-secondary">🏪 Shop Thường</span>');
    const tickLabel = verified
        ? '<span class="badge bg-info text-dark ms-1">✔ Tích xanh</span>'
        : '';

    const ratingVal = Number(p.rating || 4.8);
    const ratingScore = Math.min(100, Math.round(ratingVal * 20));

    const sold = Number(p.sold_count || 0);
    const stock = Number(p.stock || 0);
    const popularityScore = maxSoldInGroup > 0
        ? Math.min(100, Math.max(35, Math.round((sold / maxSoldInGroup) * 95)))
        : 60;

    let priceValueScore = 75;
    if (maxPriceInGroup > 0) {
        const relativeAffordability = Math.round((1 - (price / (maxPriceInGroup * 1.15))) * 55);
        priceValueScore = Math.min(100, Math.max(45, 45 + relativeAffordability + discountPct));
    }

    const overallScore = Math.round(
        reputationScore * 0.30 +
        ratingScore * 0.25 +
        priceValueScore * 0.25 +
        popularityScore * 0.20
    );

    return {
        price,
        oldPrice,
        savingXu,
        discountPct,
        reputationScore,
        tierLabel,
        tickLabel,
        ratingVal,
        ratingScore,
        sold,
        stock,
        popularityScore,
        priceValueScore,
        overallScore
    };
}

function renderComparison() {
    const ids = ['cmpSelect1', 'cmpSelect2', 'cmpSelect3']
        .map(id => document.getElementById(id)?.value)
        .filter(Boolean);
    const chosen = ids.map(id => eligibleCompareMap[Number(id)]).filter(Boolean);
    const wrap = document.getElementById('compareTableWrapper');
    const verdictBox = document.getElementById('compareVerdictBanner');
    const similarSec = document.getElementById('similarProductsSection');

    if (!chosen.length) {
        if (benchChartInstance) {
            benchChartInstance.destroy();
            benchChartInstance = null;
        }
        if (verdictBox) verdictBox.innerHTML = '';
        if (similarSec) similarSec.classList.add('d-none');
        wrap.innerHTML = `
            <div class="p-4 text-center text-muted">
                <div class="fs-2 mb-2">📊</div>
                <h6 class="fw-bold mb-1">Chưa có sản phẩm nào được chọn để so sánh</h6>
                <p class="small mb-0">Vui lòng bấm chọn sản phẩm từ <strong>Luồng 1 (❤️ Wishlist)</strong> hoặc <strong>Luồng 2 (🛒 Giỏ hàng)</strong> ở phía trên để bắt đầu đối chiếu các chỉ số!</p>
            </div>
        `;
        return;
    }

    const maxPrice = Math.max(...chosen.map(p => Number(p.price || 0)), 1);
    const maxSold = Math.max(...chosen.map(p => Number(p.sold_count || 0)), 1);
    const enriched = chosen.map(p => ({
        product: p,
        metrics: computeProductIndicators(p, maxPrice, maxSold)
    }));

    const bestChoice = [...enriched].sort((a, b) => b.metrics.overallScore - a.metrics.overallScore)[0];
    const lowestPriceChoice = [...enriched].sort((a, b) => a.metrics.price - b.metrics.price)[0];

    if (verdictBox && bestChoice) {
        verdictBox.innerHTML = `
            <div class="p-3 rounded-3 bg-surface border border-nvidia d-flex flex-wrap justify-content-between align-items-center gap-2 shadow-sm">
                <div>
                    <span class="badge bg-nvidia me-2">🏆 KẾT LUẬN ĐỐI CHIẾU CHỈ SỐ</span>
                    <strong class="text-nvidia">${bestChoice.product.name}</strong> đạt <strong>Điểm Đáng Mua Cao Nhất (${bestChoice.metrics.overallScore}/100 điểm)</strong> nhờ độ uy tín Gian hàng (${bestChoice.metrics.reputationScore}/100) và đánh giá (${bestChoice.metrics.ratingVal}★).
                    ${lowestPriceChoice && lowestPriceChoice.product.id !== bestChoice.product.id
                        ? `<span class="small text-muted d-block mt-1">💡 Nếu ưu tiên tiết kiệm ngân sách: <strong>${lowestPriceChoice.product.name}</strong> có mức giá tốt nhất (${formatVND(lowestPriceChoice.metrics.price)}).</span>`
                        : ''}
                </div>
            </div>
        `;
    }

    const favIdSet = new Set(favStreamProducts.map(x => Number(x.id)));
    const cartIdSet = new Set(cartStreamProducts.map(x => Number(x.id)));

    wrap.innerHTML = `
        <table class="table table-bordered small align-middle mb-0">
            <thead>
                <tr>
                    <th style="min-width: 145px;">Chỉ số so sánh</th>
                    ${enriched.map(e => {
                        const inFav = favIdSet.has(Number(e.product.id));
                        const inCart = cartIdSet.has(Number(e.product.id));
                        return `
                            <th class="cmp-col-head">
                                <div class="mb-1">
                                    ${inFav ? '<span class="badge bg-danger me-1">❤️ Từ Wishlist</span>' : ''}
                                    ${inCart ? '<span class="badge bg-info text-dark">🛒 Từ Giỏ hàng</span>' : ''}
                                </div>
                                <a href="/services/product/product-detail.html?id=${e.product.id}" class="text-nvidia text-decoration-none fw-bold">${e.product.name}</a>
                            </th>
                        `;
                    }).join('')}
                </tr>
            </thead>
            <tbody>
                <tr>
                    <th>💰 Giá bán &amp; Tiết kiệm</th>
                    ${enriched.map(e => `
                        <td>
                            <div class="fw-bold fs-6 text-nvidia">${formatVND(e.metrics.price)} <small class="text-muted">/${e.product.unit || 'Chiếc'}</small></div>
                            ${e.metrics.savingXu > 0
                                ? `<small class="text-success fw-semibold">Tiết kiệm: ${formatVND(e.metrics.savingXu)} (-${e.metrics.discountPct}%)</small>`
                                : `<small class="text-muted">Giá niêm yết chuẩn</small>`}
                        </td>
                    `).join('')}
                </tr>
                <tr>
                    <th>🏪 Gian hàng &amp; Độ uy tín</th>
                    ${enriched.map(e => `
                        <td>
                            <div class="fw-bold mb-1">${e.product.company_name || 'Nivida Store'}</div>
                            <div class="mb-1">${e.metrics.tierLabel} ${e.metrics.tickLabel}</div>
                            <div class="small text-info fw-semibold">Điểm uy tín Shop: ${e.metrics.reputationScore}/100</div>
                        </td>
                    `).join('')}
                </tr>
                <tr>
                    <th>⭐ Điểm đánh giá &amp; Sức mua</th>
                    ${enriched.map(e => `
                        <td>
                            <div class="text-warning fw-bold">★ ${e.metrics.ratingVal.toFixed(1)} / 5.0 (${e.metrics.ratingScore}/100 điểm)</div>
                            <div class="small text-muted">Đã bán: <strong>${e.metrics.sold} ${e.product.unit || 'Chiếc'}</strong> | Kho còn: ${e.metrics.stock}</div>
                        </td>
                    `).join('')}
                </tr>
                <tr>
                    <th>📦 Thương hiệu &amp; Đơn vị</th>
                    ${enriched.map(e => `
                        <td>
                            <span class="badge bg-secondary">${e.product.brand || 'NIVIDAX'}</span>
                            <span class="badge bg-dark border border-secondary ms-1">Đơn vị: ${e.product.unit || 'Chiếc'}</span>
                        </td>
                    `).join('')}
                </tr>
                <tr>
                    <th>🛡 Chính sách Bảo hành Shop</th>
                    ${enriched.map(e => `
                        <td><span class="text-info fw-semibold">${e.product.warranty_policy || 'Bảo hành 12 tháng tại Shop'}</span></td>
                    `).join('')}
                </tr>
                <tr>
                    <th>🏆 Điểm Đáng Mua Tổng Hợp</th>
                    ${enriched.map(e => `
                        <td>
                            <div class="d-flex align-items-center gap-2">
                                <strong class="fs-6 ${e.metrics.overallScore >= 85 ? 'text-nvidia' : 'text-warning'}">${e.metrics.overallScore}/100</strong>
                                <div class="progress flex-fill" style="height: 7px;">
                                    <div class="progress-bar bg-nvidia" style="width: ${e.metrics.overallScore}%;"></div>
                                </div>
                            </div>
                        </td>
                    `).join('')}
                </tr>
                <tr>
                    <th>🛒 Chọn mua nhanh</th>
                    ${enriched.map(e => `
                        <td>
                            <button class="btn btn-nvidia btn-sm w-100 fw-bold" onclick="addCompareItemToCart(${e.product.id})">
                                + Thêm vào giỏ (${e.product.unit || 'Chiếc'})
                            </button>
                        </td>
                    `).join('')}
                </tr>
            </tbody>
        </table>
    `;

    const palette = ['rgb(118, 185, 0)', 'rgb(14, 165, 233)', 'rgb(249, 115, 22)'];
    const datasets = enriched.map((e, idx) => ({
        label: e.product.name.substring(0, 24),
        data: [
            e.metrics.priceValueScore,
            e.metrics.reputationScore,
            e.metrics.ratingScore,
            e.metrics.popularityScore
        ],
        backgroundColor: palette[idx % palette.length]
    }));

    if (benchChartInstance) benchChartInstance.destroy();
    benchChartInstance = new Chart(document.getElementById('benchmarkChart'), {
        type: 'bar',
        data: {
            labels: ['Tối ưu Giá (0-100)', 'Uy tín Shop (0-100)', 'Đánh giá KH (0-100)', 'Sức mua (0-100)'],
            datasets
        },
        options: {
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100
                }
            }
        }
    });

    renderSimilarProductsForComparison(chosen);
}

function renderSimilarProductsForComparison(chosenList) {
    const sec = document.getElementById('similarProductsSection');
    const grid = document.getElementById('similarProductsGrid');
    if (!sec || !grid) return;

    const chosenIds = new Set(chosenList.map(p => Number(p.id)));
    const targetCategories = new Set(chosenList.map(p => p.category));
    const avgPrice = chosenList.reduce((s, p) => s + Number(p.price || 0), 0) / Math.max(1, chosenList.length);

    let similar = fullCatalogProducts.filter(p => !chosenIds.has(Number(p.id)) && targetCategories.has(p.category));
    if (similar.length < 4) {
        const priceSimilar = fullCatalogProducts.filter(p =>
            !chosenIds.has(Number(p.id)) &&
            !similar.some(s => s.id === p.id) &&
            Math.abs(Number(p.price || 0) - avgPrice) <= avgPrice * 0.65
        );
        similar = similar.concat(priceSimilar);
    }

    similar = similar.slice(0, 4);
    if (!similar.length) {
        sec.classList.add('d-none');
        return;
    }

    sec.classList.remove('d-none');
    grid.innerHTML = similar.map(p => {
        const imgUrl = getProductImageUrl(p);
        const fbUrl = getProductImageUrl(p, true);
        const isFav = typeof isProductFavorited === 'function' && isProductFavorited(p.id);
        return `
            <div class="col-6 col-md-3">
                <div class="bg-surface border rounded-3 p-3 h-100 d-flex flex-column justify-content-between">
                    <div>
                        <div class="d-flex justify-content-between align-items-center mb-1">
                            <span class="badge bg-secondary">${(p.category || 'gpu').toUpperCase()}</span>
                            <small class="text-warning fw-bold">★ ${Number(p.rating || 4.9).toFixed(1)}</small>
                        </div>
                        <a href="/services/product/product-detail.html?id=${p.id}" class="text-decoration-none text-reset">
                            <div class="text-center p-2" style="height:120px;">
                                <img src="${imgUrl}" alt="${p.name}" style="max-height:105px; max-width:100%; object-fit:contain;" onerror="this.onerror=null;this.src='${fbUrl}'">
                            </div>
                            <h6 class="small fw-bold mb-1">${p.name}</h6>
                        </a>
                        <div class="text-nvidia fw-bold small mb-1">${formatVND(p.price)} <small class="text-muted">/${p.unit || 'Chiếc'}</small></div>
                        <small class="text-muted d-block mb-2" style="font-size:0.7rem;">🏪 ${p.company_name || 'Nivida Store'}</small>
                    </div>
                    <div class="d-flex gap-1">
                        <button type="button" class="btn ${isFav ? 'btn-danger' : 'btn-outline-danger'} btn-sm py-1 px-2"
                                onclick="markFavoriteAndPutCompare(${p.id})">
                            ❤️ Wishlist
                        </button>
                        <button type="button" class="btn btn-nvidia btn-sm py-1 flex-fill"
                                onclick="addCartAndPutCompare(${p.id})">
                            🛒 + Giỏ &amp; So sánh
                        </button>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

async function markFavoriteAndPutCompare(prodId) {
    const found = fullCatalogProducts.find(p => Number(p.id) === Number(prodId));
    if (!found) return;
    if (typeof toggleFavoriteGlobal === 'function') {
        await toggleFavoriteGlobal(found);
    }
    await loadStreamsAndInitCompare(true);
    assignProductToEmptySlot(prodId);
}

async function addCartAndPutCompare(prodId) {
    const found = fullCatalogProducts.find(p => Number(p.id) === Number(prodId));
    if (!found) return;
    addToCartGlobal(found);
    await loadStreamsAndInitCompare(true);
    assignProductToEmptySlot(prodId);
}

function addCompareItemToCart(prodId) {
    const found = fullCatalogProducts.find(p => Number(p.id) === Number(prodId)) || eligibleCompareMap[Number(prodId)];
    if (found) addToCartGlobal(found);
}
