let __currentDetailProduct = null;
let __activeReviewStarFilter = 'all';
let __pendingReviewImages = [];
let __selectedVariantLabel = '';
let __selectedVariantPriceDelta = 0;
let __selectedWarrantyOption = '';

function getVariantsForCategory(p) {
    const cat = String(p.category || 'gpu').toLowerCase();
    if (cat === 'gpu' || cat === 'cpu' || cat === 'mainboard') {
        return [
            { label: 'Bản Tiêu Chuẩn (Standard Box)', delta: 0 },
            { label: 'Bản Ép Xung (OC Gaming Edition)', delta: 450000 },
            { label: 'Combo Kèm Keo Tản Nhiệt & Giá Đỡ VGA', delta: 290000 }
        ];
    }
    if (cat === 'keyboard' || cat === 'mouse' || cat === 'headphones') {
        return [
            { label: 'Màu Đen Carbon (Switch Linear / Tiêu chuẩn)', delta: 0 },
            { label: 'Màu Trắng Moonlight (Bản RGB Pro)', delta: 150000 },
            { label: 'Full Combo Kèm Kê Tay & Túi Chống Sốc', delta: 250000 }
        ];
    }
    return [
        { label: 'Phiên Bản Tiêu Chuẩn Chính Hãng', delta: 0 },
        { label: 'Phiên Bản Cao Cấp (Full Phụ Kiện)', delta: 190000 },
        { label: 'Bộ Quà Tặng Đặc Biệt Kèm Bảo Hành Mở Rộng', delta: 320000 }
    ];
}

function selectProductVariantOption(idx, btnEl) {
    const p = __currentDetailProduct;
    if (!p) return;
    const variants = getVariantsForCategory(p);
    const chosen = variants[idx] || variants[0];
    __selectedVariantLabel = chosen.label;
    __selectedVariantPriceDelta = Number(chosen.delta || 0);

    document.querySelectorAll('.nv-variant-choice-btn').forEach(b => {
        b.className = 'btn btn-outline-secondary btn-sm nv-variant-choice-btn';
    });
    if (btnEl) {
        btnEl.className = 'btn btn-nvidia btn-sm fw-bold nv-variant-choice-btn';
    }

    const basePrice = Number(p.price || 0) + __selectedVariantPriceDelta;
    const rawOld = Number(p.old_price || 0);
    const oldPrice = (rawOld > Number(p.price || 0) ? rawOld : Math.round((Number(p.price || 0) * 1.18) / 10000) * 10000) + __selectedVariantPriceDelta;

    const priceEl = document.getElementById('detailLivePriceText');
    if (priceEl) priceEl.textContent = formatVND(basePrice);
    const oldEl = document.getElementById('detailLiveOldPriceText');
    if (oldEl) oldEl.textContent = formatVND(oldPrice);
    const statusEl = document.getElementById('selectedVariantStatusText');
    if (statusEl) {
        statusEl.className = 'small text-nvidia fw-bold mt-1';
        statusEl.textContent = `✔ Đã chọn phân loại: ${__selectedVariantLabel}`;
    }
}
window.selectProductVariantOption = selectProductVariantOption;

async function claimDetailPromoVoucher(code) {
    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    try {
        const res = await fetch('/api/vouchers/claim', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: user && user.id ? user.id : 13, code: code })
        });
        const data = await res.json();
        if (typeof notifyToast === 'function') {
            notifyToast(data.message || data.error || `🎟️ Đã lưu mã khuyến mãi ${code} vào Ví!`, res.ok ? 'success' : 'info');
        }
    } catch (e) {}
}
window.claimDetailPromoVoucher = claimDetailPromoVoucher;

async function loadDetail() {
    const box = document.getElementById('productDetailBox');
    if (!box) return;
    const params = new URLSearchParams(window.location.search);
    const id = params.get('id') || '1';
    if (typeof addViewedProductId === 'function') addViewedProductId(id);

    const currentUser = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const isAdminOrSeller = Boolean(currentUser && (currentUser.role === 'admin' || currentUser.role === 'seller'));

    try {
        const res = await fetch(`/api/products/${encodeURIComponent(id)}`);
        if (!res.ok) {
            box.innerHTML = `<div class="alert alert-danger rounded-4">Không tìm thấy sản phẩm #${id}! <a href="/services/home/index.html" class="fw-bold">Quay về Trang chủ</a></div>`;
            return;
        }
        const p = await res.json();
        __currentDetailProduct = p;
        window.__currentDetailProduct = p;
        __selectedVariantLabel = '';
        __selectedVariantPriceDelta = 0;

        const bcEl = document.getElementById('breadcrumbProdName');
        if (bcEl) bcEl.textContent = p.name || ('Sản phẩm #' + p.id);

        const imgUrl = typeof getProductImageUrl === 'function' ? getProductImageUrl(p) : (p.image_url || '/assets/icons/icon.png');
        const favActive = typeof isProductFavorited === 'function' && isProductFavorited(p.id);
        const criteria = p.transparency_criteria || [];
        const history = p.policy_history || [];
        const recItems = p.transparent_recommendations || [];
        const sameShopItems = p.same_shop_products || [];
        const viewCount = Number(p.views || 128);
        const liveViewers = Math.max(3, (Number(p.id || 1) % 9) + 4);

        const price = Number(p.price || 0);
        const oldPrice = Number(p.old_price) > price ? Number(p.old_price) : Math.round((price * 1.18) / 10000) * 10000;
        const discountPct = oldPrice > price && price > 0 ? Math.max(5, Math.round(((oldPrice - price) / oldPrice) * 100)) : 15;
        const variants = getVariantsForCategory(p);

        const criteriaHtml = criteria.map(c => `
            <div class="col-md-6">
                <div class="p-2 rounded-3 border d-flex align-items-start gap-2 h-100" style="background: rgba(118,185,0,0.06);">
                    <span class="text-nvidia fw-bold">✔</span>
                    <div class="small">
                        <div class="fw-bold">${c.label}</div>
                        <div class="text-muted">${c.value}</div>
                    </div>
                </div>
            </div>
        `).join('');

        const historyRowsHtml = history.map(h => `
            <div class="border-start border-4 border-success ps-3 py-2 mb-2 rounded-end" style="background: rgba(148,163,184,0.08);">
                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2">
                    <span class="badge bg-nvidia">Phiên bản Chính sách v${h.version || 1} • Bởi: ${h.edited_by || 'Chủ Gian Hàng'}</span>
                    <small class="text-muted font-monospace">🕒 ${h.updated_at || ''}</small>
                </div>
                <div class="fw-bold small text-nvidia mt-1">📌 ${h.change_summary || 'Cập nhật thông tin minh bạch sản phẩm'}</div>
                <div class="small mt-1 d-flex flex-wrap gap-3">
                    <span>💰 Giá: <del class="text-muted">${formatVND(h.old_price || p.price)}</del> ➔ <strong class="text-warning">${formatVND(h.new_price || p.price)}</strong></span>
                    <span>📦 ĐVT: <strong>${h.new_unit || p.unit || 'Chiếc'}</strong></span>
                    <span>🛡️ Bảo hành: <del class="text-muted">${h.old_warranty || ''}</del> ➔ <strong class="text-info">${h.new_warranty || p.warranty || '24 tháng'}</strong></span>
                </div>
            </div>
        `).join('');

        const adminQuickPolicyEditorHtml = isAdminOrSeller ? `
            <div class="nv-adaptive-card p-3 mb-4 border-warning" style="border: 1.5px dashed #f59e0b !important;">
                <div class="d-flex justify-content-between align-items-center mb-2">
                    <div>
                        <span class="badge bg-warning text-dark fw-bold">🔒 QUYỀN ADMIN / CHỦ SHOP (${currentUser.role.toUpperCase()})</span>
                        <strong class="small ms-2">Cập Nhật Nhanh Giá, ĐVT &amp; Chính Sách Bảo Hành (Tự Động Lưu Vết Phiên Bản Mới)</strong>
                    </div>
                </div>
                <form onsubmit="submitQuickDetailPolicyUpdate(event)" class="row g-2 align-items-end small">
                    <div class="col-md-3">
                        <label class="fw-bold">Giá bán mới (VNĐ)</label>
                        <input type="number" id="qdEditPrice" class="form-control form-control-sm" value="${p.price || 0}" required>
                    </div>
                    <div class="col-md-2">
                        <label class="fw-bold">Đơn vị tính</label>
                        <input type="text" id="qdEditUnit" class="form-control form-control-sm" value="${p.unit || 'Chiếc'}" required>
                    </div>
                    <div class="col-md-3">
                        <label class="fw-bold">Cam kết Bảo hành</label>
                        <input type="text" id="qdEditWarranty" class="form-control form-control-sm" value="${p.warranty || '36 tháng Chính hãng'}" required>
                    </div>
                    <div class="col-md-4 d-flex gap-2">
                        <input type="text" id="qdEditDesc" class="form-control form-control-sm" value="${(p.description || '').replace(/"/g, '&quot;')}" placeholder="Ghi chú chính sách...">
                        <button type="submit" class="btn btn-warning btn-sm fw-bold text-dark text-nowrap">💾 Lưu &amp; Tạo v${history.length + 1}</button>
                    </div>
                </form>
            </div>
        ` : '';

        box.innerHTML = `
            ${adminQuickPolicyEditorHtml}
            <div class="nv-adaptive-card p-4 shadow-sm mb-4 nv-product-card" data-product-id="${p.id}" data-product-name="${(p.name || '').replace(/"/g, '&quot;')}">
                <div class="row g-4">
                    <div class="col-lg-5 text-center d-flex flex-column justify-content-between">
                        <div>
                            <div class="position-relative d-inline-block w-100 overflow-hidden rounded-4 border">
                                <img id="mainProductHeroImg" src="${imgUrl}" alt="${p.name}" class="img-fluid shadow-sm" style="max-height: 360px; width: 100%; object-fit: cover; cursor: zoom-in;" onclick="openImageLightboxModal(this.src)">
                                <span class="badge bg-warning text-dark fw-bold position-absolute top-0 start-0 m-3 px-3 py-2 fs-6 shadow">🔥 GIẢM ${discountPct}%</span>
                                <button type="button" class="btn btn-light position-absolute top-0 end-0 m-3 rounded-circle shadow" onclick="toggleFavoriteGlobal(${p.id}, this)">
                                    ${favActive ? '❤️' : '🤍'}
                                </button>
                                <div class="position-absolute bottom-0 start-0 m-2 px-2 py-1 rounded bg-dark bg-opacity-75 text-white small">
                                    👁️ <strong>${viewCount.toLocaleString('vi-VN')}</strong> lượt xem • 🔥 <strong>${liveViewers}</strong> người đang xem
                                </div>
                            </div>
                        </div>
                        <div class="p-3 rounded-3 border mt-3 d-flex align-items-center justify-content-between gap-3 text-start">
                            <div>
                                <span class="badge bg-nvidia mb-1">MÃ ĐỊNH DANH QR SẢN PHẨM</span>
                                <div class="small fw-bold">Mã SP: #NVD-${p.id} • ĐVT: ${p.unit || 'Chiếc'}</div>
                                <small class="text-muted">Quét mã QR để kiểm tra nguồn gốc &amp; hạn bảo hành điện tử</small>
                            </div>
                            <div class="qr-clean-box p-2 bg-white rounded border"><div id="prodDetailQrBox"></div></div>
                        </div>
                    </div>

                    <div class="col-lg-7">
                        <div class="d-flex flex-wrap gap-2 mb-2">
                            <span class="badge bg-danger">👑 ${(p.shop_tier || 'MALL').toUpperCase()}</span>
                            <span class="badge bg-nvidia">🛡️ Đạt 6/6 Tiêu Chí Minh Bạch (100%)</span>
                            <span class="badge bg-dark border border-secondary">Đơn vị tính: ${p.unit || 'Chiếc'}</span>
                            <span class="badge bg-info text-dark">Bảo hành: ${p.warranty || '36 tháng'}</span>
                        </div>

                        <h3 class="fw-bold mb-2">${p.name}</h3>
                        <div class="small text-muted mb-3">
                            Gian hàng phân phối: <a href="/services/seller/store.html?seller_id=${p.seller_id || 1}" class="fw-bold text-nvidia text-decoration-none">${p.store_name || 'Nvidia Flagship Official Store'} ☑️</a> •
                            Đánh giá: <strong class="text-warning">⭐ ${Number(p.rating || 4.9).toFixed(1)}</strong> (${(p.reviews || []).length} nhận xét) •
                            Đã bán: <strong>${p.sold_count || 18}</strong> •
                            Tồn kho: <strong>${p.stock ?? 25} ${p.unit || 'Chiếc'}</strong>
                        </div>

                        <!-- KHỐI GIÁ BÁN, MỨC GIẢM GIÁ & KHUYẾN MÃI ĐỘC QUYỀN CỦA SHOP -->
                        <div class="p-3 rounded-4 border mb-3" style="background: rgba(118,185,0,0.08);">
                            <div class="d-flex flex-wrap align-items-baseline gap-3 mb-2">
                                <span class="fs-2 fw-bold text-nvidia" id="detailLivePriceText">${formatVND(price)}</span>
                                <del class="text-muted fs-6" id="detailLiveOldPriceText">${formatVND(oldPrice)}</del>
                                <span class="badge bg-danger">Tiết kiệm ${formatVND(oldPrice - price)} (-${discountPct}%)</span>
                                <span class="small text-muted">/ ${p.unit || 'Chiếc'} (Đã gồm VAT)</span>
                            </div>
                            <div class="pt-2 border-top d-flex flex-wrap align-items-center justify-content-between gap-2 small">
                                <div>
                                    <strong class="text-warning">🎁 Khuyến mãi của Gian hàng:</strong>
                                    <span class="ms-1">Giảm thẳng 100K (Đơn từ 1.5Tr) • Trợ giá Ship NVX 50K • Đổi mới 15 ngày</span>
                                </div>
                                <div class="d-flex gap-1">
                                    <button type="button" class="badge bg-danger border-0 py-1 px-2" onclick="claimDetailPromoVoucher('NVIDIAMALL100K')">🎟️ Lưu Mã 100K</button>
                                    <button type="button" class="badge bg-info text-dark border-0 py-1 px-2" onclick="claimDetailPromoVoucher('HOATOC50K')">🚚 Lưu Ship 50K</button>
                                </div>
                            </div>
                        </div>

                        <!-- KHỐI BẮT BUỘC XEM XÉT & CHỌN PHÂN LOẠI TRƯỚC KHI BỎ VÀO GIỎ -->
                        <div id="variantSelectionCard" class="p-3 rounded-4 border mb-3" style="border-color: #76b900 !important;">
                            <div class="d-flex justify-content-between align-items-center mb-2">
                                <strong class="small text-nvidia">🎛️ Bước 1: Chọn Phân Loại / Phiên Bản Sản Phẩm (Bắt buộc trước khi thêm vào Giỏ) *</strong>
                                <span class="badge bg-dark border border-secondary">Còn hàng</span>
                            </div>
                            <div class="d-flex flex-wrap gap-2 mb-2">
                                ${variants.map((v, idx) => `
                                    <button type="button" class="btn btn-outline-secondary btn-sm nv-variant-choice-btn" onclick="selectProductVariantOption(${idx}, this)">
                                        ${v.label} ${v.delta > 0 ? `(+$${formatVND(v.delta).replace('$','')})` : ''}
                                    </button>
                                `).join('')}
                            </div>
                            <div id="selectedVariantStatusText" class="small text-warning fw-semibold mt-1">
                                👉 Vui lòng bấm chọn 1 phân loại sản phẩm phía trên trước khi Thêm vào Giỏ hàng.
                            </div>
                        </div>

                        <!-- KHỐI 6 TIÊU CHÍ MINH BẠCH -->
                        <div class="p-3 rounded-4 border mb-3">
                            <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                                <h6 class="fw-bold m-0 text-nvidia">🔍 Hồ Sơ 6 Tiêu Chí Minh Bạch &amp; Bảo Vệ Người Mua</h6>
                                <button type="button" class="btn btn-outline-info btn-sm py-0 fw-bold" onclick="document.getElementById('policyHistoryCollapse').classList.toggle('d-none')">
                                    📜 Lịch Sử Sửa Đổi Giá &amp; Chính Sách (${history.length} phiên bản)
                                </button>
                            </div>
                            <div class="row g-2">${criteriaHtml}</div>

                            <div id="policyHistoryCollapse" class="mt-3 pt-3 border-top d-none">
                                <h6 class="fw-bold small mb-2 text-nvidia">📜 Nhật Ký Lưu Vết Thay Đổi Giá, ĐVT &amp; Bảo Hành:</h6>
                                ${historyRowsHtml}
                            </div>
                        </div>

                        <!-- CỤM NÚT ĐẶT MUA SAU KHI ĐÃ XEM XÉT & CHỌN PHÂN LOẠI -->
                        <div class="d-flex flex-wrap align-items-center gap-2 pt-2">
                            <div class="input-group" style="width: 125px;">
                                <button type="button" class="btn btn-outline-secondary btn-sm" onclick="const el=document.getElementById('buyQty'); el.value=Math.max(1, Number(el.value)-1);">-</button>
                                <input type="number" id="buyQty" class="form-control form-control-sm text-center fw-bold" value="1" min="1">
                                <button type="button" class="btn btn-outline-secondary btn-sm" onclick="const el=document.getElementById('buyQty'); el.value=Number(el.value)+1;">+</button>
                            </div>
                            <button type="button" class="btn btn-nvidia px-4 py-2 fw-bold" onclick="addDetailToCart(false)">🛒 Thêm Vào Giỏ Hàng</button>
                            <button type="button" class="btn btn-warning text-dark px-3 py-2 fw-bold" onclick="addDetailToCart(true)">⚡ Mua Ngay (Quét QR)</button>
                            <button type="button" class="btn btn-outline-info py-2" onclick="openSampleWarrantyModal()">🛡️ Phiếu Bảo Hành</button>
                            <a href="/services/seller/store.html?seller_id=${p.seller_id || 1}" class="btn btn-outline-secondary py-2">🏪 Xem Shop</a>
                        </div>
                    </div>
                </div>
            </div>

            <!-- THƯ VIỆN VIEW GÓC MÁY THỰC TẾ -->
            <div class="nv-adaptive-card p-4 shadow-sm mb-4">
                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 border-bottom pb-3 mb-3">
                    <div>
                        <span class="badge bg-nvidia mb-1">TRẢI NGHIỆM GÓC NHÌN THỰC TẾ &amp; SHOWCASE</span>
                        <h5 class="fw-bold m-0">📸 Thư Viện Ảnh Thực Tế, Góc Máy &amp; Tải Ảnh Trải Nghiệm (${viewCount.toLocaleString('vi-VN')} Lượt Xem)</h5>
                    </div>
                    <form onsubmit="submitProductGalleryUpload(event)" class="d-flex flex-wrap gap-2 align-items-center">
                        <input type="file" id="galleryUploadFileInput" class="form-control form-control-sm" style="width: 210px;" accept="image/*" onchange="handleGalleryFileSelect(this)">
                        <input type="text" id="galleryUploadCaptionInput" class="form-control form-control-sm" style="width: 190px;" placeholder="Ghi chú góc chụp...">
                        <button type="submit" class="btn btn-nvidia btn-sm fw-bold text-nowrap">📤 Đăng Ảnh Thực Tế</button>
                    </form>
                </div>
                <div id="productMediaGalleryStrip" class="row g-3"></div>
            </div>

            <div id="transparentRecsBox" class="nv-adaptive-card p-4 shadow-sm mb-4">
                <div class="d-flex justify-content-between align-items-center mb-1">
                    <h5 class="fw-bold m-0">✨ Sản Phẩm Đề Xuất Cùng Tiêu Chuẩn Minh Bạch 100%</h5>
                    <span class="badge bg-nvidia">Cùng ngành: ${(p.category || 'Công nghệ').toUpperCase()}</span>
                </div>
                <small class="text-muted d-block mb-3">Bấm vào từng sản phẩm để xem khuyến mãi của Shop và chọn phân loại.</small>
                <div class="row g-3">
                    ${recItems.map(rp => `
                        <div class="col-6 col-md-3">
                            <div class="nv-adaptive-card p-3 h-100 d-flex flex-column justify-content-between">
                                <div>
                                    <a href="/services/product/product-detail.html?id=${rp.id}" class="fw-bold small text-decoration-none d-block text-truncate mb-1">${rp.name}</a>
                                    <div class="text-nvidia fw-bold">${formatVND(rp.price)} <small class="text-muted">/ ${rp.unit || 'Chiếc'}</small></div>
                                    <small class="text-muted d-block mt-1">🛡️ BH: ${rp.warranty || '24 tháng'}</small>
                                </div>
                                <a href="/services/product/product-detail.html?id=${rp.id}" class="btn btn-outline-info btn-sm w-100 mt-2 py-1 fw-bold">🔍 Xem &amp; Chọn Loại</a>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>

            <div class="nv-adaptive-card p-4 shadow-sm mb-4">
                <div class="d-flex justify-content-between align-items-center mb-3">
                    <h5 class="fw-bold m-0">🏪 Sản Phẩm Khác Cùng Gian Hàng (${p.store_name || 'Nvidia Official'})</h5>
                    <a href="/services/seller/store.html?seller_id=${p.seller_id || 1}" class="btn btn-outline-secondary btn-sm">Xem toàn bộ Gian hàng ➔</a>
                </div>
                <div id="relatedProductsGrid" class="row g-3"></div>
            </div>

            <!-- KỆ ĐÁNH GIÁ 4 TIÊU CHÍ -->
            <div id="productReviewsWrapper" class="nv-adaptive-card p-4 shadow-sm mb-4">
                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 border-bottom pb-3 mb-3">
                    <div>
                        <span class="badge bg-nvidia mb-1">ĐÁNH GIÁ ĐA TIÊU CHÍ CHUYÊN SÂU</span>
                        <h5 class="fw-bold m-0">⭐ Phân Tích Đánh Giá Theo 4 Tiêu Chí &amp; Hình Ảnh Thực Tế Từ Người Mua</h5>
                    </div>
                    <div class="btn-group btn-group-sm flex-wrap" id="reviewFilterBtnsGroup">
                        <button type="button" class="btn btn-nvidia fw-bold" onclick="filterProductReviews('all', this)">Tất cả (${(p.reviews || []).length})</button>
                        <button type="button" class="btn btn-outline-secondary" onclick="filterProductReviews('5', this)">5 Sao ⭐⭐⭐⭐⭐</button>
                        <button type="button" class="btn btn-outline-secondary" onclick="filterProductReviews('4', this)">4 Sao ⭐⭐⭐⭐</button>
                        <button type="button" class="btn btn-outline-secondary" onclick="filterProductReviews('with_images', this)">📸 Có Hình Ảnh</button>
                    </div>
                </div>

                <div id="reviewCriteriaSummaryBox" class="mb-4"></div>
                <div id="productReviewsContainer" class="mb-4"></div>

                <div class="p-3 rounded-4 border" style="background: rgba(118,185,0,0.05);">
                    <h6 class="fw-bold text-nvidia mb-3">✍️ Gửi Đánh Giá Chi Tiết Theo 4 Tiêu Chí &amp; Đính Kèm Ảnh Sản Phẩm</h6>
                    <form onsubmit="submitProductReview(event)" class="row g-2 small">
                        <div class="col-md-3">
                            <label class="fw-bold mb-1">1. Chất lượng SP</label>
                            <select id="revQualityRating" class="form-select form-select-sm">
                                <option value="5">5 Sao ⭐⭐⭐⭐⭐ (Xuất sắc)</option>
                                <option value="4">4 Sao ⭐⭐⭐⭐ (Tốt)</option>
                                <option value="3">3 Sao ⭐⭐⭐ (Khá)</option>
                            </select>
                        </div>
                        <div class="col-md-3">
                            <label class="fw-bold mb-1">2. Minh bạch Bảo hành</label>
                            <select id="revWarrantyRating" class="form-select form-select-sm">
                                <option value="5">5 Sao ⭐⭐⭐⭐⭐ (Đúng cam kết)</option>
                                <option value="4">4 Sao ⭐⭐⭐⭐ (Rõ ràng)</option>
                                <option value="3">3 Sao ⭐⭐⭐ (Tạm ổn)</option>
                            </select>
                        </div>
                        <div class="col-md-3">
                            <label class="fw-bold mb-1">3. Tốc độ Giao NVX</label>
                            <select id="revShippingRating" class="form-select form-select-sm">
                                <option value="5">5 Sao ⭐⭐⭐⭐⭐ (Giao siêu tốc)</option>
                                <option value="4">4 Sao ⭐⭐⭐⭐ (Đúng hẹn)</option>
                                <option value="3">3 Sao ⭐⭐⭐ (Bình thường)</option>
                            </select>
                        </div>
                        <div class="col-md-3">
                            <label class="fw-bold mb-1">4. Thái độ Phục vụ Shop</label>
                            <select id="revServiceRating" class="form-select form-select-sm">
                                <option value="5">5 Sao ⭐⭐⭐⭐⭐ (Tận tâm)</option>
                                <option value="4">4 Sao ⭐⭐⭐⭐ (Nhiệt tình)</option>
                                <option value="3">3 Sao ⭐⭐⭐ (Bình thường)</option>
                            </select>
                        </div>

                        <div class="col-md-3">
                            <label class="fw-bold mb-1">Họ tên người mua *</label>
                            <input type="text" id="revName" class="form-control form-control-sm" value="${currentUser ? (currentUser.full_name || currentUser.username) : 'Nguyễn Văn Khách'}" required>
                        </div>
                        <div class="col-md-4">
                            <label class="fw-bold mb-1">📸 Đính kèm ảnh thực tế</label>
                            <input type="file" id="revPhotoInput" class="form-control form-control-sm" accept="image/*" multiple onchange="handleReviewPhotosUpload(this)">
                        </div>
                        <div class="col-md-5">
                            <label class="fw-bold mb-1">Nhận xét chi tiết *</label>
                            <div class="d-flex gap-2">
                                <select id="revRating" class="d-none"><option value="5">5</option></select>
                                <input type="text" id="revComment" class="form-control form-control-sm" placeholder="Chia sẻ cảm nhận về hiệu năng, đóng gói & bảo hành..." required>
                                <button type="submit" class="btn btn-nvidia btn-sm text-nowrap fw-bold px-3">Gửi Đánh Giá</button>
                            </div>
                        </div>
                    </form>
                </div>
            </div>
        `;

        const qrEl = document.getElementById('prodDetailQrBox');
        if (qrEl && typeof QRCode !== 'undefined') {
            new QRCode(qrEl, {
                text: `${window.location.origin}/?p=${p.id}`,
                width: 72,
                height: 72,
                colorDark: "#000000",
                colorLight: "#ffffff",
                correctLevel: QRCode.CorrectLevel.L
            });
        }

        renderProductMediaGalleryStrip();
        renderMultiCriteriaReviewSummary();
        renderProductReviewsSection();
        renderRelatedShopProducts(sameShopItems, `/services/seller/store.html?seller_id=${p.seller_id || 1}`);
    } catch (e) {}
}

function openImageLightboxModal(srcUrl) {
    const hero = document.getElementById('mainProductHeroImg');
    if (hero) hero.src = srcUrl;
    window.scrollTo({ top: 120, behavior: 'smooth' });
}

let __uploadedGalleryUrlTemp = '';

async function handleGalleryFileSelect(fileInput) {
    if (!fileInput.files || !fileInput.files.length) return;
    const fd = new FormData();
    fd.append('file', fileInput.files[0]);
    try {
        const res = await fetch('/api/seller/upload-image', { method: 'POST', body: fd });
        if (res.ok) {
            const data = await res.json();
            __uploadedGalleryUrlTemp = data.image_url || '';
        }
    } catch (e) {}
}

async function submitProductGalleryUpload(e) {
    if (e && e.preventDefault) e.preventDefault();
    const p = __currentDetailProduct;
    if (!p) return;
    const u = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const imgUrl = __uploadedGalleryUrlTemp || p.image_url || '/assets/icons/icon.png';
    const caption = document.getElementById('galleryUploadCaptionInput')?.value.trim() || 'Ảnh thực tế góc máy khách hàng';
    try {
        const res = await fetch(`/api/products/${p.id}/media`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                image_url: imgUrl,
                caption: caption,
                uploaded_by: u ? (u.full_name || u.username) : 'Khách hàng xác thực'
            })
        });
        const data = await res.json();
        if (res.ok) {
            __uploadedGalleryUrlTemp = '';
            if (typeof notifyToast === 'function') notifyToast(data.message, 'success');
            loadDetail();
        }
    } catch (err) {}
}

function renderProductMediaGalleryStrip() {
    const strip = document.getElementById('productMediaGalleryStrip');
    if (!strip || !__currentDetailProduct) return;
    const p = __currentDetailProduct;
    const mainImg = typeof getProductImageUrl === 'function' ? getProductImageUrl(p) : (p.image_url || '/assets/icons/icon.png');
    const dbMedia = Array.isArray(p.gallery_media) ? p.gallery_media : [];

    const defaultAngles = [
        { image_url: mainImg, caption: 'Góc chính diện tiêu chuẩn NSX', uploaded_by: p.store_name || 'Gian hàng Official' },
        { image_url: mainImg, caption: 'Tem niêm phong & Serial bảo hành', uploaded_by: 'Hệ thống Kiểm định Escrow' }
    ];
    const allMedia = [...dbMedia, ...defaultAngles].slice(0, 8);

    strip.innerHTML = allMedia.map(m => `
        <div class="col-6 col-md-3">
            <div class="nv-adaptive-card p-2 h-100" style="cursor:pointer;" onclick="openImageLightboxModal('${m.image_url}')">
                <img src="${m.image_url}" alt="View" class="w-100 rounded-3 border mb-2" style="height: 125px; object-fit: cover;">
                <div class="small fw-bold text-truncate">${m.caption || 'Ảnh thực tế'}</div>
                <small class="text-muted">📸 ${m.uploaded_by || 'Khách hàng'}</small>
            </div>
        </div>
    `).join('');
}

function renderMultiCriteriaReviewSummary() {
    const box = document.getElementById('reviewCriteriaSummaryBox');
    if (!box || !__currentDetailProduct) return;
    const reviews = __currentDetailProduct.reviews || [];
    const count = reviews.length || 1;

    let sumQ = 0, sumW = 0, sumS = 0, sumV = 0;
    if (reviews.length > 0) {
        reviews.forEach(r => {
            sumQ += Number(r.quality_rating || r.rating || 5);
            sumW += Number(r.warranty_rating || r.rating || 5);
            sumS += Number(r.shipping_rating || r.rating || 5);
            sumV += Number(r.service_rating || r.rating || 5);
        });
    } else {
        sumQ = 4.9; sumW = 5.0; sumS = 4.9; sumV = 4.9;
    }

    const avgQ = (sumQ / count).toFixed(1);
    const avgW = (sumW / count).toFixed(1);
    const avgS = (sumS / count).toFixed(1);
    const avgV = (sumV / count).toFixed(1);
    const totalAvg = ((Number(avgQ) + Number(avgW) + Number(avgS) + Number(avgV)) / 4).toFixed(1);

    const bars = [
        { label: '1. Chất lượng phần cứng / Sản phẩm', score: avgQ, pct: Math.round(Number(avgQ) * 20) },
        { label: '2. Minh bạch Bảo hành & Đúng mô tả', score: avgW, pct: Math.round(Number(avgW) * 20) },
        { label: '3. Đóng gói & Tốc độ giao hàng NVX', score: avgS, pct: Math.round(Number(avgS) * 20) },
        { label: '4. Thái độ hỗ trợ của Gian hàng', score: avgV, pct: Math.round(Number(avgV) * 20) }
    ];

    box.innerHTML = `
        <div class="row g-3 align-items-center p-3 rounded-4 border" style="background: rgba(148,163,184,0.06);">
            <div class="col-md-4 text-center border-end">
                <div class="display-5 fw-bold text-warning">${totalAvg} <span class="fs-4">/ 5.0</span></div>
                <div class="text-warning mb-1">⭐⭐⭐⭐⭐</div>
                <small class="text-muted">Dựa trên <strong>${reviews.length}</strong> đánh giá xác thực</small>
            </div>
            <div class="col-md-8">
                <div class="row g-2 small">
                    ${bars.map(b => `
                        <div class="col-md-6">
                            <div class="d-flex justify-content-between mb-1">
                                <span class="fw-semibold">${b.label}</span>
                                <strong class="text-nvidia">${b.score} ⭐</strong>
                            </div>
                            <div class="progress" style="height: 7px;">
                                <div class="progress-bar bg-nvidia" style="width: ${b.pct}%;"></div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        </div>
    `;
}

function filterProductReviews(filterKey, btnEl) {
    __activeReviewStarFilter = filterKey;
    document.querySelectorAll('#reviewFilterBtnsGroup button').forEach(b => {
        b.className = 'btn btn-outline-secondary';
    });
    if (btnEl) btnEl.className = 'btn btn-nvidia fw-bold';
    renderProductReviewsSection();
}

function renderProductReviewsSection() {
    const wrap = document.getElementById('productReviewsContainer');
    if (!wrap) return;
    const p = __currentDetailProduct || {};
    let reviews = p.reviews || [];

    if (__activeReviewStarFilter === '5') {
        reviews = reviews.filter(r => Math.round(Number(r.rating || 5)) === 5);
    } else if (__activeReviewStarFilter === '4') {
        reviews = reviews.filter(r => Math.round(Number(r.rating || 5)) === 4);
    } else if (__activeReviewStarFilter === 'with_images') {
        reviews = reviews.filter(r => {
            try {
                const imgs = JSON.parse(r.images_json || '[]');
                return Array.isArray(imgs) && imgs.length > 0;
            } catch (e) { return false; }
        });
    }

    if (!reviews.length) {
        wrap.innerHTML = `<div class="text-muted small py-3 text-center">Chưa có nhận xét nào trong bộ lọc này. Hãy gửi đánh giá đầu tiên bên dưới!</div>`;
        return;
    }

    wrap.innerHTML = reviews.map(r => {
        let imgs = [];
        try { imgs = JSON.parse(r.images_json || '[]'); } catch (e) {}
        const qScore = r.quality_rating || r.rating || 5;
        const wScore = r.warranty_rating || r.rating || 5;
        const sScore = r.shipping_rating || r.rating || 5;
        const vScore = r.service_rating || r.rating || 5;

        const imgsHtml = Array.isArray(imgs) && imgs.length ? `
            <div class="d-flex flex-wrap gap-2 mt-2">
                ${imgs.map(u => `<img src="${u}" style="width:68px;height:68px;object-fit:cover;cursor:pointer;" class="rounded border" onclick="openImageLightboxModal('${u}')">`).join('')}
            </div>
        ` : '';

        return `
            <div class="border-bottom py-3 small">
                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-1">
                    <div>
                        <strong>👤 ${r.user_name || 'Khách hàng xác thực'}</strong>
                        <span class="badge bg-success ms-1" style="font-size:10px;">☑️ Đã mua qua Escrow</span>
                    </div>
                    <span class="text-warning fw-bold">${'⭐'.repeat(Math.max(1, Number(r.rating || 5)))} <small class="text-muted font-monospace ms-1">${r.created_at || ''}</small></span>
                </div>
                <div class="d-flex flex-wrap gap-2 my-1">
                    <span class="badge bg-dark border border-secondary">Chất lượng: ${qScore}⭐</span>
                    <span class="badge bg-dark border border-secondary">Bảo hành: ${wScore}⭐</span>
                    <span class="badge bg-dark border border-secondary">Giao vận NVX: ${sScore}⭐</span>
                    <span class="badge bg-dark border border-secondary">Phục vụ Shop: ${vScore}⭐</span>
                </div>
                <div class="mt-1">${r.comment || ''}</div>
                ${imgsHtml}
            </div>
        `;
    }).join('');
}

async function handleReviewPhotosUpload(fileInput) {
    __pendingReviewImages = [];
    if (!fileInput.files || !fileInput.files.length) return;
    for (const file of Array.from(fileInput.files).slice(0, 3)) {
        const fd = new FormData();
        fd.append('file', file);
        try {
            const res = await fetch('/api/seller/upload-image', { method: 'POST', body: fd });
            if (res.ok) {
                const d = await res.json();
                if (d.image_url) __pendingReviewImages.push(d.image_url);
            }
        } catch (e) {}
    }
}

async function submitQuickDetailPolicyUpdate(e) {
    if (e && e.preventDefault) e.preventDefault();
    const p = __currentDetailProduct;
    if (!p) return;
    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const payload = {
        name: p.name,
        category: p.category,
        stock: p.stock ?? 25,
        image_url: p.image_url,
        price: Number(document.getElementById('qdEditPrice')?.value || p.price),
        unit: document.getElementById('qdEditUnit')?.value.trim() || 'Chiếc',
        warranty: document.getElementById('qdEditWarranty')?.value.trim() || '36 tháng',
        description: document.getElementById('qdEditDesc')?.value.trim() || p.description,
        edited_by: user ? (user.full_name || user.username || 'Admin/Seller') : 'Quản Trị Viên'
    };
    try {
        const res = await fetch(`/api/products/${p.id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (res.ok) {
            if (typeof notifyToast === 'function') {
                notifyToast(`✅ Đã cập nhật chính sách v${data.policy_version}!`, 'success');
            }
            loadDetail();
        }
    } catch (err) {}
}

function renderRelatedShopProducts(list, storeUrl) {
    const relGrid = document.getElementById('relatedProductsGrid');
    if (!relGrid) return;
    if (!list || !list.length) {
        relGrid.innerHTML = `<div class="col-12 small text-muted">Gian hàng đang cập nhật thêm sản phẩm cùng danh mục.</div>`;
        return;
    }
    relGrid.innerHTML = list.map(item => `
        <div class="col-6 col-md-3">
            <div class="nv-adaptive-card p-3 h-100 d-flex flex-column justify-content-between">
                <div>
                    <a href="/services/product/product-detail.html?id=${item.id}" class="fw-bold small text-decoration-none d-block text-truncate mb-1">${item.name}</a>
                    <div class="text-nvidia fw-bold">${formatVND(item.price)}</div>
                    <small class="text-muted">ĐVT: ${item.unit || 'Chiếc'} • BH: ${item.warranty || '24 tháng'}</small>
                </div>
                <a href="/services/product/product-detail.html?id=${item.id}" class="btn btn-outline-secondary btn-sm w-100 mt-2 py-1 fw-bold">🔍 Xem &amp; Chọn Loại</a>
            </div>
        </div>
    `).join('');
}

function addDetailToCart(goToCheckoutNow = false) {
    const p = __currentDetailProduct;
    if (!p) return;
    if (!__selectedVariantLabel) {
        const varCard = document.getElementById('variantSelectionCard');
        if (varCard) {
            varCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
            varCard.style.boxShadow = '0 0 0 4px #facc15';
            setTimeout(() => { varCard.style.boxShadow = ''; }, 1400);
        }
        if (typeof notifyToast === 'function') {
            notifyToast('🎛️ Vui lòng chọn Phân loại / Phiên bản sản phẩm trước khi thêm vào Giỏ hàng!', 'warning');
        }
        return;
    }

    const qty = Math.max(1, Number(document.getElementById('buyQty')?.value || 1));
    const finalPrice = Number(p.price || 0) + __selectedVariantPriceDelta;
    const fullNameWithVariant = `${p.name} [${__selectedVariantLabel}]`;

    if (typeof addToCartGlobal === 'function') {
        addToCartGlobal({
            id: p.id,
            name: fullNameWithVariant,
            price: finalPrice,
            quantity: qty,
            unit: p.unit || 'Chiếc',
            warranty: p.warranty || '36 tháng',
            category: p.category || '',
            image_url: p.image_url || '/assets/icons/icon.png'
        });
    }
    if (goToCheckoutNow) {
        window.location.href = '/services/cart_checkout/checkout.html';
    }
}

function openSampleWarrantyModal() {
    const p = __currentDetailProduct || {};
    const modal = document.getElementById('warrantyCertificateModal');
    const body = document.getElementById('warrantyCertificateBody');
    if (!modal || !body) return;
    body.innerHTML = `
        <div class="p-3 rounded-3 border">
            <div class="d-flex justify-content-between border-bottom pb-2 mb-2">
                <strong>Mã Chứng Nhận: #NVD-WARRANTY-${p.id || 1}</strong>
                <span class="badge bg-success">Hiệu lực 100%</span>
            </div>
            <div class="mb-1"><strong>Tên sản phẩm:</strong> ${p.name || ''}</div>
            <div class="mb-1"><strong>Đơn vị định lượng:</strong> ${p.unit || 'Chiếc'}</div>
            <div class="mb-1"><strong>Thời hạn bảo hành:</strong> <span class="text-nvidia fw-bold">${p.warranty || '36 tháng Chính hãng'}</span></div>
            <div class="mb-1"><strong>Gian hàng chịu trách nhiệm:</strong> ${p.store_name || 'Nvidia Flagship Official Store'}</div>
            <div class="mb-1"><strong>Chính sách đổi trả:</strong> ${p.return_policy || '1 đổi 1 miễn phí trong 15 ngày đầu nếu phát sinh lỗi nhà sản xuất; đền bù Voucher HOATOC50K nếu giao trễ SLA.'}</div>
            <div class="mt-2 pt-2 border-top text-muted">
                Mọi lịch sử thay đổi giá và chính sách của sản phẩm này đều được ghi vết bất biến trên hệ thống kiểm toán Nvidia Store.
            </div>
        </div>
    `;
    modal.classList.remove('d-none');
}

async function submitProductReview(e) {
    if (e && e.preventDefault) e.preventDefault();
    const p = __currentDetailProduct;
    if (!p) return;
    const qVal = Number(document.getElementById('revQualityRating')?.value || 5);
    const wVal = Number(document.getElementById('revWarrantyRating')?.value || 5);
    const sVal = Number(document.getElementById('revShippingRating')?.value || 5);
    const vVal = Number(document.getElementById('revServiceRating')?.value || 5);

    const payload = {
        user_name: document.getElementById('revName')?.value || 'Khách hàng',
        quality_rating: qVal,
        warranty_rating: wVal,
        shipping_rating: sVal,
        service_rating: vVal,
        rating: Math.round((qVal + wVal + sVal + vVal) / 4),
        comment: document.getElementById('revComment')?.value || '',
        images: __pendingReviewImages
    };
    try {
        await fetch(`/api/products/${p.id}/reviews`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        __pendingReviewImages = [];
        if (typeof notifyToast === 'function') notifyToast('🎉 Cảm ơn bạn đã gửi đánh giá 4 tiêu chí & hình ảnh thực tế!', 'success');
        loadDetail();
    } catch (err) {}
}

document.addEventListener('DOMContentLoaded', loadDetail);
