let currentProduct = null;

document.addEventListener('DOMContentLoaded', loadDetail);

async function loadDetail() {
    const id = new URLSearchParams(window.location.search).get('id');
    const box = document.getElementById('productDetailBox');
    if (!id) return;

    const res = await fetch(`/api/products/${id}`);
    if (!res.ok) {
        box.innerHTML = '<h4 class="text-center text-danger">Sản phẩm không tồn tại!</h4>';
        return;
    }

    currentProduct = await res.json();
    addViewedProductId(currentProduct.id);
    recordInterestKeyword(currentProduct.name);

    let specs = {};
    try { specs = JSON.parse(currentProduct.specs_json || '{}'); } catch {}
    const specsTableRows = Object.entries(specs).map(([k, v]) => `<tr><th class="w-50">${k}</th><td>${v}</td></tr>`).join('') || '<tr><td colspan="2">Bảo hành chính hãng 36 tháng</td></tr>';

    const hasImg = currentProduct.image_url && currentProduct.image_url.trim() !== '';
    const imgHtml = hasImg
        ? `<img src="${currentProduct.image_url}" class="detail-image" alt="${currentProduct.name}">`
        : `<div class="detail-image d-flex align-items-center justify-content-center fw-bold fs-4 text-nvidia">${currentProduct.name}</div>`;

    box.innerHTML = `
        <div class="row g-4 align-items-start mb-4">
            <div class="col-md-5">
                ${imgHtml}
            </div>
            <div class="col-md-7">
                <div class="d-flex gap-2 align-items-center mb-2">
                    <span class="badge bg-nvidia">NVIDIA MALL</span>
                    <span class="badge bg-secondary">${(currentProduct.category || 'gpu').toUpperCase()}</span>
                    <span class="text-warning fw-bold">★ ${Number(currentProduct.rating || 5).toFixed(1)}</span>
                </div>
                <h3 class="fw-bold mb-2">${currentProduct.name}</h3>
                <div class="p-2 border rounded mb-3 d-flex justify-content-between align-items-center">
                    <div>
                        <small class="text-muted d-block">Gian hàng phân phối:</small>
                        <strong><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-store"></use></svg> ${currentProduct.company_name || currentProduct.seller_name || 'NVIDIA Official Store'}</strong>
                    </div>
                    <div class="d-flex flex-wrap gap-2">
                        <a href="/services/home/index.html?seller_id=${currentProduct.seller_id || 1}" class="btn btn-outline-secondary btn-sm nv-btn"><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-store"></use></svg> Xem Gian Hàng</a>
                        <button class="btn btn-outline-warning btn-sm fw-bold nv-btn" onclick="openChatWithSeller(${currentProduct.seller_id || 1})"><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-chat"></use></svg> Chat Với Người Bán</button>
                    </div>
                </div>
                <div class="mb-3">
                    <span class="text-nvidia fw-bold fs-2">${formatVND(currentProduct.price)}</span>
                    ${currentProduct.old_price > currentProduct.price ? `<del class="text-muted ms-2">${formatVND(currentProduct.old_price)}</del>` : ''}
                </div>
                <p class="small mb-3" style="white-space: pre-line;">${currentProduct.description}</p>

                <div class="d-flex flex-wrap gap-2 mb-2">
                    <button class="btn btn-nvidia px-4 nv-btn" onclick="addDetailToCart()"><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-cart"></use></svg> Thêm Vào Giỏ Hàng</button>
                    <button class="btn btn-outline-info nv-btn" onclick="toggleCompareItem(${currentProduct.id}); notifyToast('Đã thêm vào danh sách so sánh!');"><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-compare"></use></svg> So Sánh Cấu Hình</button>
                </div>
            </div>
        </div>

        <div class="row g-4 border-top pt-3">
            <div class="col-md-5">
                <h5 class="fw-bold text-nvidia mb-2"><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-settings"></use></svg> Thông Số Kỹ Thuật</h5>
                <table class="table table-sm table-bordered small">${specsTableRows}</table>
            </div>
            <div class="col-md-7">
                <h5 class="fw-bold text-nvidia mb-2"><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-star"></use></svg> Đánh Giá Từ Khách Hàng (${(currentProduct.reviews || []).length})</h5>
                <form onsubmit="submitReview(event)" class="mb-3 d-flex gap-2">
                    <select id="revRating" class="form-select form-select-sm" style="width:110px;">
                        <option value="5">5 Sao ★★★★★</option>
                        <option value="4">4 Sao ★★★★</option>
                        <option value="3">3 Sao ★★★</option>
                    </select>
                    <input type="text" id="revComment" class="form-control form-control-sm" placeholder="Chia sẻ trải nghiệm thực tế của bạn..." required>
                    <button type="submit" class="btn btn-nvidia btn-sm nv-btn"><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-send"></use></svg> Gửi</button>
                </form>
                <div class="d-flex flex-column gap-2">
                    ${(currentProduct.reviews || []).map(r => `
                        <div class="p-2 border rounded small">
                            <div class="d-flex justify-content-between">
                                <strong>${r.user_name}</strong>
                                <span class="text-warning">${'★'.repeat(r.rating)}</span>
                            </div>
                            <div>${r.comment}</div>
                        </div>
                    `).join('') || '<p class="text-muted small">Chưa có đánh giá nào.</p>'}
                </div>
            </div>
        </div>
    `;
}

function addDetailToCart() {
    if (!currentProduct) return;
    addToCartGlobal(currentProduct);
}

async function submitReview(e) {
    e.preventDefault();
    const user = getAuthUser();
    const res = await fetch(`/api/products/${currentProduct.id}/reviews`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            user_name: user ? user.full_name : 'Khách mua hàng',
            rating: document.getElementById('revRating').value,
            comment: document.getElementById('revComment').value.trim()
        })
    });
    if (res.ok) loadDetail();
}