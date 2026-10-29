let currentProduct = null;

window.formatVND = function(val) {
    return Number(val || 0).toLocaleString('vi-VN') + ' Xu';
};

document.addEventListener('DOMContentLoaded', () => {
    loadDetail();
});

async function loadDetail() {
    const id = new URLSearchParams(window.location.search).get('id');
    const box = document.getElementById('productDetailBox');
    if (!box) return;
    if (!id) {
        box.innerHTML = '<div class="text-center text-danger py-4">Thiếu mã sản phẩm cần xem! <a href="/services/home/index.html">Quay về trang chủ</a></div>';
        return;
    }

    try {
        const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
        const uidParam = user && user.id ? `?user_id=${user.id}` : '';
        const res = await fetch(`/api/products/${encodeURIComponent(id)}${uidParam}`);
        if (!res.ok) {
            box.innerHTML = '<h5 class="text-center text-danger py-4">Sản phẩm không tồn tại hoặc đã bị xóa!</h5>';
            return;
        }
        currentProduct = await res.json();
        if (typeof addViewedProductId === 'function') addViewedProductId(currentProduct.id);
        if (typeof recordInterestKeyword === 'function') recordInterestKeyword(currentProduct.name);

        const unitLabel = currentProduct.unit || 'Chiếc';
        const warrantyLabel = currentProduct.warranty_policy || 'Bảo hành 12 tháng tại Shop';
        const shopColor = currentProduct.shop_theme_color || 'rgb(118, 185, 0)';
        const tier = (currentProduct.shop_tier || 'normal').toLowerCase();
        const tierBadge = tier === 'mall'
            ? '<span class="badge bg-danger">🛡 SHOP MALL CHÍNH HÃNG</span>'
            : (tier === 'favorite' ? '<span class="badge bg-warning text-dark">⭐ SHOP YÊU THÍCH</span>' : '<span class="badge bg-secondary">🏪 SHOP THƯỜNG</span>');
        const tickHtml = Number(currentProduct.verified_tick || 0) === 1
            ? '<span class="badge rounded-pill ms-1" style="background:rgb(2, 132, 199);color:rgb(255,255,255);">✔ Tích Xanh Chính Chủ</span>'
            : '';

        let specs = {};
        try {
            specs = JSON.parse(currentProduct.specs_json || '{}');
        } catch {
            specs = {};
        }

        const specEntries = Object.entries(specs);
        const specsRowsHtml = `
            <tr><th class="w-50">Mã sản phẩm</th><td>SP-${currentProduct.id}</td></tr>
            <tr><th>Thương hiệu</th><td><strong>${currentProduct.brand || 'Nivida'}</strong></td></tr>
            <tr><th>Danh mục</th><td class="text-uppercase">${currentProduct.category || 'gpu'}</td></tr>
            <tr><th>Đơn vị định lượng</th><td><strong class="text-nvidia">${unitLabel}</strong></td></tr>
            <tr><th>Chính sách bảo hành của Shop</th><td><strong class="text-info">🛡 ${warrantyLabel}</strong></td></tr>
            <tr><th>Tồn kho sẵn có</th><td>${currentProduct.stock || 0} ${unitLabel} (Đã bán: ${currentProduct.sold_count || 0})</td></tr>
        ` + specEntries.map(([k, v]) => `<tr><th>${k}</th><td>${v}</td></tr>`).join('');

        const imageUrl = getProductImageUrl(currentProduct);
        const fallbackImageUrl = getProductImageUrl(currentProduct, true);
        const sellerId = currentProduct.seller_id || 1;
        const storePageUrl = `/services/seller/store.html?seller_id=${sellerId}`;
        const isFav = typeof isProductFavorited === 'function' && isProductFavorited(currentProduct.id);

        box.innerHTML = `
            <div class="row g-4 align-items-start mb-4">
                <div class="col-md-5 text-center">
                    <img src="${imageUrl}" class="detail-image" alt="${currentProduct.name}" onerror="this.onerror=null;this.src='${fallbackImageUrl}'">
                </div>
                <div class="col-md-7">
                    <div class="d-flex gap-2 align-items-center flex-wrap mb-2">
                        ${tierBadge}
                        ${tickHtml}
                        <span class="badge bg-secondary">${(currentProduct.category || 'gpu').toUpperCase()}</span>
                        <span class="badge bg-info text-dark">Đơn vị tính: ${unitLabel}</span>
                        <span class="badge bg-dark border border-info">🛡 ${warrantyLabel}</span>
                        <span class="text-warning fw-bold">★ ${Number(currentProduct.rating || 5).toFixed(1)}</span>
                    </div>
                    <h3 class="fw-bold mb-3">${currentProduct.name}</h3>

                    <div class="p-3 rounded-3 mb-3 d-flex flex-wrap justify-content-between align-items-center gap-3"
                         style="border: 2px solid ${shopColor}; background: rgba(118,185,0,0.06);">
                        <div>
                            <small class="text-muted d-block">Gian hàng phân phối:</small>
                            <a href="${storePageUrl}" class="text-decoration-none">
                                <strong style="color:${shopColor}; font-size:1.1rem;">🏪 ${currentProduct.company_name || currentProduct.seller_name}</strong>
                            </a>
                            <div class="small text-muted mt-1">Chế độ bảo hành do Shop cung cấp: <strong class="text-info">${warrantyLabel}</strong></div>
                        </div>
                        <div class="d-flex gap-2 flex-wrap">
                            <a href="${storePageUrl}" class="btn btn-nvidia btn-sm fw-bold">🏪 Xem Gian Hàng</a>
                            <button type="button" class="btn btn-outline-warning btn-sm fw-bold" onclick="openChatWithSeller(${sellerId})">💬 Chat Với Shop</button>
                        </div>
                    </div>

                    <div class="p-3 rounded-3 border mb-3 bg-surface">
                        <div class="d-flex align-items-baseline gap-2">
                            <span class="text-nvidia fw-bold fs-2">${formatVND(currentProduct.price)}</span>
                            <span class="text-muted">/ ${unitLabel}</span>
                            ${Number(currentProduct.old_price || 0) > Number(currentProduct.price || 0)
                                ? `<del class="text-muted ms-2">${formatVND(currentProduct.old_price)}</del>`
                                : ''}
                        </div>
                        <small class="text-muted d-block mt-1">💡 Có thể áp dụng đồng thời Mã Giảm Giá Voucher + Số dư Ví Xu khi thanh toán.</small>
                    </div>

                    <p class="small mb-4" style="white-space: pre-line; line-height: 1.6;">${currentProduct.description || 'Sản phẩm chính hãng phân phối trên sàn Nivida.'}</p>

                    <div class="d-flex flex-wrap gap-2">
                        <button type="button" class="btn btn-nvidia px-4 py-2 fw-bold" onclick="addDetailToCart()">🛒 Thêm Vào Giỏ Hàng (${unitLabel})</button>
                        <button type="button" class="btn ${isFav ? 'btn-danger' : 'btn-outline-danger'} px-3 py-2 fw-bold" onclick="toggleFavoriteGlobal(${currentProduct.id}, this)">❤️ Đánh Dấu Ưa Thích</button>
                        <a href="/services/compare/compare.html" class="btn btn-outline-info px-3 py-2 fw-semibold">📊 Tới Trang So Sánh</a>
                    </div>
                </div>
            </div>

            <div class="row g-4 border-top pt-4">
                <div class="col-md-5">
                    <h5 class="fw-bold text-nvidia mb-3">📋 Thông Số &amp; Bảo Hành Tại Shop</h5>
                    <table class="table table-sm table-bordered small mb-0">${specsRowsHtml}</table>
                </div>
                <div class="col-md-7">
                    <h5 class="fw-bold text-nvidia mb-3">⭐ Đánh Giá Khách Hàng (${(currentProduct.reviews || []).length})</h5>
                    <form onsubmit="submitReview(event)" class="mb-3 d-flex gap-2">
                        <select id="revRating" class="form-select form-select-sm" style="width:115px;">
                            <option value="5">5 Sao ★</option>
                            <option value="4">4 Sao ★</option>
                            <option value="3">3 Sao ★</option>
                            <option value="2">2 Sao ★</option>
                            <option value="1">1 Sao ★</option>
                        </select>
                        <input type="text" id="revComment" class="form-control form-control-sm" placeholder="Chia sẻ nhận xét thực tế của bạn về sản phẩm..." required>
                        <button type="submit" class="btn btn-nvidia btn-sm px-3">Gửi</button>
                    </form>
                    <div class="d-flex flex-column gap-2" style="max-height: 260px; overflow-y: auto;">
                        ${(currentProduct.reviews || []).map(r => `
                            <div class="p-2 border rounded small">
                                <div class="d-flex justify-content-between">
                                    <strong>👤 ${r.user_name}</strong>
                                    <span class="text-warning">${'★'.repeat(Number(r.rating || 5))}</span>
                                </div>
                                <div class="mt-1">${r.comment}</div>
                            </div>
                        `).join('') || '<p class="text-muted small">Chưa có đánh giá nào cho sản phẩm này.</p>'}
                    </div>
                </div>
            </div>
        `;

        renderRelatedShopProducts(currentProduct.related_shop_products || [], storePageUrl);
    } catch (err) {
        box.innerHTML = `<div class="text-danger text-center py-4">Không thể tải thông tin sản phẩm: ${err.message}</div>`;
    }
}

function renderRelatedShopProducts(items, storePageUrl) {
    const sec = document.getElementById('sameShopProductsSection');
    const grid = document.getElementById('sameShopProductsGrid');
    const moreBtn = document.getElementById('viewMoreShopBtn');
    if (!sec || !grid) return;
    if (moreBtn) moreBtn.href = storePageUrl;
    if (!items.length) {
        sec.classList.add('d-none');
        return;
    }
    sec.classList.remove('d-none');
    grid.innerHTML = items.map(p => {
        const imgUrl = getProductImageUrl(p);
        const fbUrl = getProductImageUrl(p, true);
        return `
            <div class="col-6 col-md-3">
                <div class="bg-surface border rounded-3 p-2 h-100 d-flex flex-column justify-content-between">
                    <a href="/services/product/product-detail.html?id=${p.id}" class="text-decoration-none text-reset">
                        <div class="text-center p-2" style="height:130px;">
                            <img src="${imgUrl}" alt="${p.name}" style="max-height:110px; max-width:100%; object-fit:contain;" onerror="this.onerror=null;this.src='${fbUrl}'">
                        </div>
                        <h6 class="small fw-bold mb-1">${p.name}</h6>
                    </a>
                    <div>
                        <div class="text-nvidia fw-bold small">${formatVND(p.price)} <small class="text-muted">/${p.unit || 'Chiếc'}</small></div>
                        <a href="/services/product/product-detail.html?id=${p.id}" class="btn btn-outline-nvidia btn-sm w-100 mt-2 py-0">Xem chi tiết</a>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

function addDetailToCart() {
    if (!currentProduct) return;
    addToCartGlobal(currentProduct);
}

async function submitReview(e) {
    e.preventDefault();
    if (!currentProduct) return;
    const user = getAuthUser();
    const res = await fetch(`/api/products/${currentProduct.id}/reviews`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            user_name: user ? (user.full_name || user.username) : 'Khách mua hàng',
            rating: document.getElementById('revRating').value,
            comment: document.getElementById('revComment').value.trim()
        })
    });
    if (res.ok) {
        notifyToast('Đã gửi đánh giá sản phẩm thành công!', 'success');
        loadDetail();
    }
}
