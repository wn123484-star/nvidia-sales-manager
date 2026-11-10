let __currentDetailProduct = null;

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

        const bcEl = document.getElementById('breadcrumbProdName');
        if (bcEl) bcEl.textContent = p.name || ('Sản phẩm #' + p.id);

        const imgUrl = typeof getProductImageUrl === 'function' ? getProductImageUrl(p) : (p.image_url || '/assets/icons/icon.png');
        const favActive = typeof isProductFavorited === 'function' && isProductFavorited(p.id);
        const criteria = p.transparency_criteria || [];
        const history = p.policy_history || [];
        const recItems = p.transparent_recommendations || [];
        const sameShopItems = p.same_shop_products || [];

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
                <div class="small text-muted mt-1">📝 Nội dung: ${h.new_description || p.description || ''}</div>
            </div>
        `).join('');

        const adminQuickPolicyEditorHtml = isAdminOrSeller ? `
            <div class="nv-adaptive-card p-3 mb-4 border-warning" style="border: 1.5px dashed #f59e0b !important;">
                <div class="d-flex justify-content-between align-items-center mb-2">
                    <div>
                        <span class="badge bg-warning text-dark fw-bold">🔒 QUYỀN ADMIN / CHỦ SHOP (${currentUser.role.toUpperCase()})</span>
                        <strong class="small ms-2">Cập Nhật Nhanh Giá, ĐVT &amp; Chính Sách Bảo Hành (Tự Động Lưu Vết Phiên Bản Mới &amp; Báo Giảm Giá Wishlist)</strong>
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
                    <!-- Cột ảnh & QR sản phẩm -->
                    <div class="col-lg-5 text-center d-flex flex-column justify-content-between">
                        <div>
                            <div class="position-relative d-inline-block w-100">
                                <img src="${imgUrl}" alt="${p.name}" class="img-fluid rounded-4 border shadow-sm" style="max-height: 360px; width: 100%; object-fit: cover;">
                                <button type="button" class="btn btn-light position-absolute top-0 end-0 m-3 rounded-circle shadow" onclick="toggleFavoriteGlobal(${p.id}, this)" title="Lưu vào Yêu thích để nhận thông báo khi giảm giá">
                                    ${favActive ? '❤️' : '🤍'}
                                </button>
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

                    <!-- Cột thông tin & 6 tiêu chí minh bạch -->
                    <div class="col-lg-7">
                        <div class="d-flex flex-wrap gap-2 mb-2">
                            <span class="badge bg-danger">👑 ${(p.shop_tier || 'MALL').toUpperCase()}</span>
                            <span class="badge bg-nvidia">🛡️ Đạt 6/6 Tiêu Chí Minh Bạch (100%)</span>
                            <span class="badge bg-dark border border-secondary">Đơn vị tính: ${p.unit || 'Chiếc'}</span>
                            <span class="badge bg-info text-dark">Bảo hành: ${p.warranty || '36 tháng'}</span>
                        </div>

                        <h3 class="fw-bold mb-2">${p.name}</h3>
                        <div class="small text-muted mb-3">
                            Gian hàng phân phối: <strong class="text-nvidia">${p.store_name || 'Nvidia Flagship Official Store'} ☑️</strong> •
                            Đánh giá: <strong class="text-warning">⭐ ${Number(p.rating || 4.9).toFixed(1)}</strong> (${(p.reviews || []).length} nhận xét) •
                            Tồn kho: <strong>${p.stock ?? 25} ${p.unit || 'Chiếc'}</strong>
                        </div>

                        <div class="p-3 rounded-4 border mb-3" style="background: rgba(118,185,0,0.08);">
                            <div class="d-flex flex-wrap align-items-baseline gap-3">
                                <span class="fs-2 fw-bold text-nvidia">${formatVND(p.price)}</span>
                                ${Number(p.old_price) > Number(p.price) ? `<del class="text-muted fs-6">${formatVND(p.old_price)}</del><span class="badge bg-danger">Tiết kiệm ${formatVND(Number(p.old_price) - Number(p.price))}</span>` : ''}
                                <span class="small text-muted">/ ${p.unit || 'Chiếc'} (Đã gồm thuế VAT)</span>
                            </div>
                        </div>

                        <p class="small mb-3">${p.description || 'Sản phẩm chính hãng được kiểm định nghiêm ngặt, công khai minh bạch đơn vị định lượng, cam kết bảo hành điện tử và hỗ trợ đồng kiểm NVIDIA XPRESS.'}</p>

                        <!-- Khung 6 Tiêu chí minh bạch & Lịch sử chính sách -->
                        <div class="p-3 rounded-4 border mb-3">
                            <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                                <h6 class="fw-bold m-0 text-nvidia">🔍 Hồ Sơ 6 Tiêu Chí Minh Bạch &amp; Bảo Vệ Người Mua</h6>
                                <button type="button" class="btn btn-outline-info btn-sm py-0 fw-bold" onclick="document.getElementById('policyHistoryCollapse').classList.toggle('d-none')">
                                    📜 Lịch Sử Sửa Đổi Giá &amp; Chính Sách (${history.length} phiên bản)
                                </button>
                            </div>
                            <div class="row g-2">${criteriaHtml}</div>

                            <div id="policyHistoryCollapse" class="mt-3 pt-3 border-top">
                                <h6 class="fw-bold small mb-2 text-nvidia">📜 Nhật Ký Lưu Vết Thay Đổi Giá, ĐVT &amp; Bảo Hành (Chống Tăng Giá Ảo):</h6>
                                ${historyRowsHtml}
                            </div>
                        </div>

                        <!-- Cụm nút mua hàng & kiểm tra -->
                        <div class="d-flex flex-wrap align-items-center gap-2 pt-2">
                            <div class="input-group" style="width: 130px;">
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

            <!-- KỆ 1: SẢN PHẨM ĐỀ XUẤT CÙNG TIÊU CHUẨN MINH BẠCH -->
            <div id="transparentRecsBox" class="nv-adaptive-card p-4 shadow-sm mb-4">
                <div class="d-flex justify-content-between align-items-center mb-1">
                    <h5 class="fw-bold m-0">✨ Sản Phẩm Đề Xuất Cùng Tiêu Chuẩn Minh Bạch 100%</h5>
                    <span class="badge bg-nvidia">Cùng ngành: ${(p.category || 'Công nghệ').toUpperCase()}</span>
                </div>
                <small class="text-muted d-block mb-3">Được thuật toán gợi ý dựa trên độ rõ ràng về Cam kết bảo hành (${p.warranty || '24 tháng'}), Đơn vị tính (${p.unit || 'Chiếc'}) và uy tín Gian hàng.</small>
                <div class="row g-3">
                    ${recItems.map(rp => `
                        <div class="col-6 col-md-3">
                            <div class="nv-adaptive-card p-3 h-100 d-flex flex-column justify-content-between">
                                <div>
                                    <a href="/services/product/product-detail.html?id=${rp.id}" class="fw-bold small text-decoration-none d-block text-truncate mb-1">${rp.name}</a>
                                    <div class="text-nvidia fw-bold">${formatVND(rp.price)} <small class="text-muted">/ ${rp.unit || 'Chiếc'}</small></div>
                                    <small class="text-muted d-block mt-1">🛡️ BH: ${rp.warranty || '24 tháng'}</small>
                                </div>
                                <a href="/services/product/product-detail.html?id=${rp.id}" class="btn btn-outline-info btn-sm w-100 mt-2 py-0">Xem chi tiết</a>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>

            <!-- KỆ 2: SẢN PHẨM CÙNG GIAN HÀNG -->
            <div class="nv-adaptive-card p-4 shadow-sm mb-4">
                <div class="d-flex justify-content-between align-items-center mb-3">
                    <h5 class="fw-bold m-0">🏪 Sản Phẩm Khác Cùng Gian Hàng (${p.store_name || 'Nvidia Official'})</h5>
                    <a href="/services/seller/store.html?seller_id=${p.seller_id || 1}" class="btn btn-outline-secondary btn-sm">Xem toàn bộ Gian hàng ➔</a>
                </div>
                <div id="relatedProductsGrid" class="row g-3"></div>
            </div>

            <!-- KỆ 3: ĐÁNH GIÁ THỰC TẾ TỪ KHÁCH HÀNG -->
            <div id="productReviewsWrapper" class="nv-adaptive-card p-4 shadow-sm mb-4">
                <h5 class="fw-bold mb-3">⭐ Đánh Giá &amp; Nhận Xét Thực Tế Từ Khách Hàng Đã Mua</h5>
                <div id="productReviewsContainer" class="mb-3"></div>
                <form onsubmit="submitProductReview(event)" class="row g-2 border-top pt-3">
                    <div class="col-md-3">
                        <input type="text" id="revName" class="form-control form-control-sm" placeholder="Họ tên của bạn" required>
                    </div>
                    <div class="col-md-3">
                        <select id="revRating" class="form-select form-select-sm">
                            <option value="5">5 Sao ⭐⭐⭐⭐⭐ (Tuyệt vời)</option>
                            <option value="4">4 Sao ⭐⭐⭐⭐ (Hài lòng)</option>
                            <option value="3">3 Sao ⭐⭐⭐ (Bình thường)</option>
                        </select>
                    </div>
                    <div class="col-md-6 d-flex gap-2">
                        <input type="text" id="revComment" class="form-control form-control-sm" placeholder="Chia sẻ trải nghiệm thực tế về sản phẩm & chế độ bảo hành..." required>
                        <button type="submit" class="btn btn-nvidia btn-sm text-nowrap fw-bold px-3">Gửi Đánh Giá</button>
                    </div>
                </form>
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

        renderProductReviewsSection();
        renderRelatedShopProducts(sameShopItems, `/services/seller/store.html?seller_id=${p.seller_id || 1}`);
    } catch (e) {}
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
                notifyToast(`✅ Đã cập nhật chính sách v${data.policy_version}! (Đã gửi ${data.wishlist_notified_count || 0} thông báo giảm giá Wishlist)`, 'success');
            }
            loadDetail();
        }
    } catch (err) {}
}

function renderProductReviewsSection() {
    const wrap = document.getElementById('productReviewsContainer');
    if (!wrap) return;
    const p = __currentDetailProduct || {};
    const reviews = p.reviews || [];
    if (!reviews.length) {
        wrap.innerHTML = `<div class="text-muted small py-2">Chưa có nhận xét nào. Hãy là người đầu tiên đánh giá sản phẩm minh bạch này!</div>`;
        return;
    }
    wrap.innerHTML = reviews.map(r => `
        <div class="border-bottom py-2 small">
            <div class="d-flex justify-content-between align-items-center">
                <strong>👤 ${r.user_name || 'Khách hàng xác thực'} <span class="badge bg-success ms-1" style="font-size:10px;">Đã mua hàng</span></strong>
                <span class="text-warning">${'⭐'.repeat(Math.max(1, Number(r.rating || 5)))}</span>
            </div>
            <div class="mt-1">${r.comment || ''}</div>
        </div>
    `).join('');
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
                <a href="/services/product/product-detail.html?id=${item.id}" class="btn btn-outline-secondary btn-sm w-100 mt-2 py-0">Xem SP</a>
            </div>
        </div>
    `).join('');
}

function addDetailToCart(goToCheckoutNow = false) {
    const p = __currentDetailProduct;
    if (!p) return;
    const qty = Math.max(1, Number(document.getElementById('buyQty')?.value || 1));
    if (typeof addToCartGlobal === 'function') {
        addToCartGlobal({
            id: p.id,
            name: p.name,
            price: p.price,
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
    const payload = {
        user_name: document.getElementById('revName')?.value || 'Khách hàng',
        rating: Number(document.getElementById('revRating')?.value || 5),
        comment: document.getElementById('revComment')?.value || ''
    };
    try {
        await fetch(`/api/products/${p.id}/reviews`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (typeof notifyToast === 'function') notifyToast('🎉 Cảm ơn bạn đã gửi đánh giá sản phẩm!', 'success');
        loadDetail();
    } catch (err) {}
}

document.addEventListener('DOMContentLoaded', loadDetail);
