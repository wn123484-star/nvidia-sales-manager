let currentProduct = null;

document.addEventListener('DOMContentLoaded', loadDetail);

async function loadDetail() {
    const id = new URLSearchParams(window.location.search).get('id');
    const box = document.getElementById('productDetailBox');
    if (!id) {
        box.innerHTML = '<h4 class="text-center text-danger">Thiếu mã sản phẩm!</h4>';
        return;
    }

    const res = await fetch(`/api/products/${id}`);
    if (!res.ok) {
        box.innerHTML = '<h4 class="text-center text-danger">Sản phẩm không tồn tại!</h4>';
        return;
    }

    currentProduct = await res.json();
    addViewedProductId(currentProduct.id);
    recordInterestKeyword(currentProduct.name);

    const user = getAuthUser();
    const isOwner = user && (user.role === 'admin' || (user.role === 'seller' && Number(user.id) === Number(currentProduct.seller_id)));

    const hasImg = currentProduct.image_url && currentProduct.image_url.trim() !== '';
    const imgHtml = hasImg
        ? `<img src="${currentProduct.image_url}" class="detail-image" alt="${currentProduct.name}">`
        : `<div class="detail-image d-flex align-items-center justify-content-center fw-bold fs-4 text-nvidia">${currentProduct.name}</div>`;

    box.innerHTML = `
        <div class="row g-4 align-items-start">
            <div class="col-md-5">
                ${imgHtml}
            </div>
            <div class="col-md-7" id="viewSection">
                <div class="d-flex gap-2 align-items-center mb-2">
                    <span class="badge bg-secondary">${(currentProduct.category || 'gpu').toUpperCase()}</span>
                    ${currentProduct.is_flash_sale ? '<span class="badge bg-danger">⚡ FLASH SALE</span>' : ''}
                    ${currentProduct.discount_badge ? `<span class="badge bg-warning text-dark">${currentProduct.discount_badge}</span>` : ''}
                </div>
                <h2 class="fw-bold mb-2">${currentProduct.name}</h2>
                <p class="text-muted small mb-3">Gian hàng: <strong>${currentProduct.company_name || currentProduct.seller_name || 'NVIDIA Official Store'}</strong> | Tồn kho: ${currentProduct.stock} | Đã bán: ${currentProduct.sold_count || 0}</p>
                <div class="mb-4">
                    <span class="text-nvidia fw-bold fs-2">${formatVND(currentProduct.price)}</span>
                    ${currentProduct.old_price > currentProduct.price ? `<del class="text-muted ms-2 fs-5">${formatVND(currentProduct.old_price)}</del>` : ''}
                </div>
                <p class="mb-4" style="white-space: pre-line;">${currentProduct.description}</p>
                <div class="d-flex gap-2">
                    <button class="btn btn-nvidia btn-lg px-4" onclick="addDetailToCart()">🛒 Thêm Vào Giỏ Hàng</button>
                    ${isOwner ? `<button class="btn btn-warning btn-lg" onclick="toggleEdit(true)">✏️ Chỉnh Sửa Chi Tiết</button>` : ''}
                </div>
            </div>

            ${isOwner ? `
            <div class="col-md-7 d-none" id="editSection">
                <h4 class="text-nvidia fw-bold mb-3">Chỉnh Sửa Chi Tiết Sản Phẩm</h4>
                <div class="mb-2">
                    <label class="form-label fw-semibold">Tên sản phẩm</label>
                    <input type="text" id="editName" class="form-control" value="${currentProduct.name}">
                </div>
                <div class="row g-2 mb-2">
                    <div class="col-md-4">
                        <label class="form-label fw-semibold">Giá bán (VNĐ)</label>
                        <input type="number" id="editPrice" class="form-control" value="${currentProduct.price}">
                    </div>
                    <div class="col-md-4">
                        <label class="form-label fw-semibold">Giá gốc (VNĐ)</label>
                        <input type="number" id="editOldPrice" class="form-control" value="${currentProduct.old_price || 0}">
                    </div>
                    <div class="col-md-4">
                        <label class="form-label fw-semibold">Tồn kho</label>
                        <input type="number" id="editStock" class="form-control" value="${currentProduct.stock}">
                    </div>
                </div>
                <div class="row g-2 mb-2">
                    <div class="col-md-6">
                        <label class="form-label fw-semibold">Danh mục</label>
                        <select id="editCategory" class="form-select">
                            <option value="gpu" ${currentProduct.category === 'gpu' ? 'selected' : ''}>Card đồ họa (GPU)</option>
                            <option value="headphones" ${currentProduct.category === 'headphones' ? 'selected' : ''}>Tai nghe</option>
                            <option value="keyboard" ${currentProduct.category === 'keyboard' ? 'selected' : ''}>Bàn phím</option>
                            <option value="mouse" ${currentProduct.category === 'mouse' ? 'selected' : ''}>Chuột</option>
                            <option value="speaker" ${currentProduct.category === 'speaker' ? 'selected' : ''}>Loa</option>
                            <option value="watch" ${currentProduct.category === 'watch' ? 'selected' : ''}>Đồng hồ</option>
                            <option value="bag" ${currentProduct.category === 'bag' ? 'selected' : ''}>Balo</option>
                        </select>
                    </div>
                    <div class="col-md-6">
                        <label class="form-label fw-semibold">Nhãn giảm giá (VD: -25%)</label>
                        <input type="text" id="editBadge" class="form-control" value="${currentProduct.discount_badge || ''}">
                    </div>
                </div>
                <div class="form-check my-2">
                    <input type="checkbox" id="editFlashSale" class="form-check-input" ${currentProduct.is_flash_sale ? 'checked' : ''}>
                    <label class="form-check-label fw-semibold" for="editFlashSale">Hiển thị trong khung Flash Sale</label>
                </div>
                <div class="mb-2">
                    <label class="form-label fw-semibold">Tải ảnh mới (Hoặc giữ nguyên ảnh hiện tại)</label>
                    <input type="file" id="editImage" class="form-control" accept="image/*">
                </div>
                <div class="mb-3">
                    <label class="form-label fw-semibold">Mô tả chi tiết</label>
                    <textarea id="editDesc" class="form-control" rows="4">${currentProduct.description}</textarea>
                </div>
                <div class="d-flex gap-2">
                    <button class="btn btn-nvidia px-4" onclick="saveProductChanges()">Lưu Thay Đổi</button>
                    <button class="btn btn-outline-secondary" onclick="toggleEdit(false)">Hủy</button>
                </div>
            </div>
            ` : ''}
        </div>
    `;
}

function addDetailToCart() {
    if (!currentProduct) return;
    addToCartGlobal(currentProduct);
    alert('Đã thêm vào giỏ hàng!');
}

function toggleEdit(showEdit) {
    document.getElementById('viewSection').classList.toggle('d-none', showEdit);
    document.getElementById('editSection').classList.toggle('d-none', !showEdit);
}

async function saveProductChanges() {
    let imageUrl = currentProduct.image_url;
    const fileInput = document.getElementById('editImage');

    if (fileInput.files.length > 0) {
        const fd = new FormData();
        fd.append('file', fileInput.files[0]);
        const upRes = await fetch('/api/seller/upload-image', { method: 'POST', body: fd });
        if (upRes.ok) {
            const upData = await upRes.json();
            imageUrl = upData.image_url;
        }
    }

    const payload = {
        name: document.getElementById('editName').value.trim(),
        price: Number(document.getElementById('editPrice').value),
        old_price: Number(document.getElementById('editOldPrice').value),
        discount_badge: document.getElementById('editBadge').value.trim(),
        stock: Number(document.getElementById('editStock').value),
        category: document.getElementById('editCategory').value,
        is_flash_sale: document.getElementById('editFlashSale').checked ? 1 : 0,
        description: document.getElementById('editDesc').value.trim(),
        image_url: imageUrl
    };

    const res = await fetch(`/api/products/${currentProduct.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });

    if (res.ok) {
        loadDetail();
    } else {
        alert('Lỗi khi lưu sản phẩm');
    }
}