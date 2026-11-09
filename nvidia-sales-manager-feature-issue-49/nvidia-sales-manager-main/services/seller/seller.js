let sellerProductsCache = {};
let sellerSessionsList = [];
let selectedSellerSessionId = null;

document.addEventListener('DOMContentLoaded', () => {
    const user = getAuthUser();
    if (!user || (user.role !== 'seller' && user.role !== 'admin')) {
        if (typeof notifyToast === 'function') notifyToast('Bạn cần tài khoản Người bán hoặc Admin để truy cập!', 'warning');
        window.location.href = '/services/auth/auth.html';
        return;
    }

    const badge = document.getElementById('sellerStoreBadge');
    if (badge) {
        badge.textContent = `Shop: ${user.company_name || user.full_name} (${user.role.toUpperCase()})`;
        if (user.role === 'admin') {
            document.getElementById('sellerJsonSeedBtn')?.classList.remove('d-none');
        }
        loadDashboardData(user.id, user.role);
        loadSellerInboxSessions(user.id, user.role);
    }

    document.getElementById('createProductForm')?.addEventListener('submit', (e) => handleCreateProduct(e, user.id));
    document.getElementById('quickEditForm')?.addEventListener('submit', submitQuickEdit);
});

function switchSellerSection(secName, btn) {
    document.querySelectorAll('.seller-sec').forEach(el => el.classList.add('d-none'));
    document.getElementById(`sec-${secName}`)?.classList.remove('d-none');
    document.querySelectorAll('.dashboard-sidebar .nav-link').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    if (secName === 'inbox') {
        const u = getAuthUser();
        loadSellerInboxSessions(u.id, u.role);
    }
}

async function loadDashboardData(sellerId, role) {
    try {
        const [prodRes, ordRes] = await Promise.all([
            fetch(`/api/seller/products?seller_id=${sellerId}&role=${role}`),
            fetch(`/api/seller/orders?seller_id=${sellerId}&role=${role}`)
        ]);

        const products = await prodRes.json();
        const orders = await ordRes.json();

        sellerProductsCache = {};
        products.forEach(p => { sellerProductsCache[p.id] = p; });

        document.getElementById('statProducts').textContent = products.length;
        document.getElementById('statOrders').textContent = orders.length;

        const revenue = orders.reduce((sum, o) => sum + (Number(o.unit_price || 0) * Number(o.quantity || 0)), 0);
        document.getElementById('statRevenue').textContent = formatVND(revenue);

        const aiSel = document.getElementById('aiAnalyzeProdSelect');
        if (aiSel) {
            aiSel.innerHTML = products.map(p => `<option value="${p.id}">#${p.id} - ${p.name}</option>`).join('');
        }

        const pBody = document.getElementById('sellerProductsBody');
        if (pBody) {
            pBody.innerHTML = products.map(p => `
                <tr>
                    <td>#${p.id}</td>
                    <td class="fw-semibold">
                        <img src="${p.image_url || '/assets/icons/icon.png'}" style="width:32px; height:32px; object-fit:cover;" class="rounded me-1 border">
                        ${p.name}
                    </td>
                    <td><span class="badge bg-secondary">${p.category}</span></td>
                    <td class="text-nvidia fw-bold">${formatVND(p.price)}</td>
                    <td>${p.stock} / <span class="text-muted">Đã bán ${p.sold_count || 0}</span></td>
                    <td><button class="btn btn-sm btn-outline-info py-0" onclick="quickAnalyzeItem(${p.id})">🤖 AI Phân tích</button></td>
                    <td>
                        <div class="d-flex gap-1">
                            <button onclick="showProductQrModal(${p.id})" class="btn btn-sm btn-outline-dark fw-semibold py-0" title="Tạo mã QR Tra cứu Sản phẩm">📱 Mã QR</button>
                            <button onclick="openQuickEditModal(${p.id})" class="btn btn-sm btn-warning fw-semibold py-0">Sửa</button>
                            <button onclick="removeSellerProduct(${p.id})" class="btn btn-sm btn-outline-danger py-0">Xóa</button>
                        </div>
                    </td>
                </tr>
            `).join('');
        }

        const oBody = document.getElementById('sellerOrdersBody');
        if (oBody) {
            oBody.innerHTML = orders.map(o => `
                <tr>
                    <td>#${o.order_id}</td>
                    <td><strong>${o.customer_name}</strong><br><small class="text-muted">${o.phone} - ${o.shipping_address}</small></td>
                    <td>${o.product_name} (x${o.quantity})</td>
                    <td class="text-nvidia fw-bold">${formatVND((o.unit_price || 0) * (o.quantity || 0))}</td>
                    <td><span class="badge ${o.escrow_status === 'released' ? 'bg-success' : 'bg-warning text-dark'}">${o.escrow_status === 'released' ? 'Đã giải ngân' : 'Escrow Tạm giữ'}</span></td>
                    <td>
                        <select class="form-select form-select-sm" onchange="changeOrderStatus(${o.order_id}, this.value)">
                            <option value="pending" ${o.status === 'pending' ? 'selected' : ''}>Chờ xử lý</option>
                            <option value="shipping" ${o.status === 'shipping' ? 'selected' : ''}>Đang giao</option>
                            <option value="completed" ${o.status === 'completed' ? 'selected' : ''}>Hoàn thành</option>
                            <option value="confirmed" ${o.status === 'confirmed' ? 'selected' : ''}>Đã xác nhận</option>
                        </select>
                    </td>
                    <td>
                        <div class="d-flex gap-1">
                            <!-- NÚT MỚI: Mở giao diện Thông tin đơn hàng & Mã QR Tra cứu -->
                            <a href="/services/seller/order-detail.html?order_id=${o.order_id}" target="_blank" class="btn btn-sm btn-outline-info py-0 fw-semibold" title="Xem phiếu giao hàng & Mã QR">👁️ Chi Tiết</a>
                            <button onclick="showOrderQrModal(${o.order_id})" class="btn btn-sm btn-outline-dark py-0 fw-semibold" title="Xem mã QR Hóa đơn">📱 QR</button>
                            <button onclick="printOrderReceipt(${o.order_id})" class="btn btn-sm btn-outline-success py-0 fw-semibold" title="In biên lai máy nhiệt 80mm">🖨️ In Biên Lai</button>
                            <button onclick="notifyShipperPartner(${o.order_id})" class="btn btn-sm btn-outline-primary py-0 fw-semibold" title="Phát tín hiệu Webhook tới Shipper">🚚 Shipper</button>
                        </div>
                    </td>
                </tr>
            `).join('');
        }
    } catch (err) {
        console.error('Lỗi tải dữ liệu Dashboard:', err);
    }
}

// MODAL VÀ HÀM HIỂN THỊ MÃ QR SẢN PHẨM / HÓA ĐƠN
function showProductQrModal(productId) {
    const p = sellerProductsCache[productId];
    if (!p) return;

    const modal = document.getElementById('productQrModal');
    const title = document.getElementById('qrModalProdTitle');
    const qrContainer = document.getElementById('productQrContainer');
    const linkInput = document.getElementById('productQrUrlInput');

    if (!modal || !qrContainer) return;

    const qrUrl = `${window.location.origin}/api/seller/products/${productId}/status`;
    title.textContent = `Mã QR Sản phẩm: #${p.id} - ${p.name}`;
    linkInput.value = qrUrl;

    qrContainer.innerHTML = '';
    new QRCode(qrContainer, {
        text: qrUrl,
        width: 180,
        height: 180,
        colorDark: "#000000",
        colorLight: "#ffffff",
        correctLevel: QRCode.CorrectLevel.H
    });

    modal.classList.remove('d-none');
}

function closeProductQrModal() {
    document.getElementById('productQrModal')?.classList.add('d-none');
}

function showOrderQrModal(orderId) {
    const modal = document.getElementById('orderQrModal');
    const title = document.getElementById('qrModalOrderTitle');
    const qrContainer = document.getElementById('orderQrContainer');
    const linkInput = document.getElementById('orderQrUrlInput');

    if (!modal || !qrContainer) return;

    const qrUrl = `${window.location.origin}/api/seller/orders/${orderId}/receipt`;
    title.textContent = `Mã QR Hóa Đơn & Tra Cứu: Đơn #${orderId}`;
    linkInput.value = qrUrl;

    qrContainer.innerHTML = '';
    new QRCode(qrContainer, {
        text: qrUrl,
        width: 180,
        height: 180,
        colorDark: "#000000",
        colorLight: "#ffffff",
        correctLevel: QRCode.CorrectLevel.H
    });

    modal.classList.remove('d-none');
}

function closeOrderQrModal() {
    document.getElementById('orderQrModal')?.classList.add('d-none');
}

async function printOrderReceipt(orderId) {
    await notifyShipperPartner(orderId, true);
    const printWin = window.open(`/api/seller/orders/${orderId}/receipt`, '_blank', 'width=420,height=650');
    if (printWin) {
        printWin.focus();
    }
}

async function notifyShipperPartner(orderId, silent = false) {
    try {
        const res = await fetch(`/api/seller/orders/${orderId}/notify-shipper`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await res.json();
        if (res.ok && data.success) {
            if (!silent && typeof notifyToast === 'function') {
                notifyToast(`🚚 [Shipper Webhook] ${data.message}`, 'success');
            } else if (!silent) {
                alert(`🚚 [Shipper Webhook] ${data.message}`);
            }
            const u = getAuthUser();
            if (u) loadDashboardData(u.id, u.role);
        }
    } catch (e) {
        console.error('Lỗi thông báo Shipper:', e);
    }
}

function quickAnalyzeItem(prodId) {
    const sel = document.getElementById('aiAnalyzeProdSelect');
    if (sel) sel.value = String(prodId);
    document.querySelector('.dashboard-sidebar .nav-link')?.click();
    runSellerAiAnalysis();
}

async function runSellerAiAnalysis() {
    const sel = document.getElementById('aiAnalyzeProdSelect');
    const prodId = sel ? sel.value : null;
    const user = getAuthUser();
    const errBanner = document.getElementById('sellerAiErrorBanner');
    const metricsRow = document.getElementById('sellerAiMetricsRow');
    const reportBox = document.getElementById('sellerAiReportBox');

    if (errBanner) errBanner.classList.add('d-none');
    if (reportBox) reportBox.textContent = '⏳ Trợ lý AI đang đọc dữ liệu tồn kho, số lượng đã bán và giá bán từ DB để phân tích...';

    try {
        const res = await fetch('/api/seller/ai-product-analytics', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ product_id: prodId, seller_id: user.id })
        });
        const data = await res.json();

        if (data.metrics && data.metrics.name) {
            metricsRow.classList.remove('d-none');
            metricsRow.innerHTML = `
                <div class="col-3"><div class="p-2 border rounded small bg-body-tertiary">Tồn kho: <strong>${data.metrics.stock}</strong></div></div>
                <div class="col-3"><div class="p-2 border rounded small bg-body-tertiary">Đã bán: <strong>${data.metrics.sold_count}</strong></div></div>
                <div class="col-3"><div class="p-2 border rounded small bg-body-tertiary">Chuyển đổi: <strong class="text-nvidia">${data.metrics.conversion_ratio}%</strong></div></div>
                <div class="col-3"><div class="p-2 border rounded small bg-body-tertiary">Tranh chấp: <strong class="text-danger">${data.metrics.shop_disputes} vụ</strong></div></div>
            `;
        }

        if (data.report) {
            reportBox.textContent = data.report;
        }
    } catch (e) {
        if (errBanner) {
            errBanner.classList.remove('d-none');
            errBanner.textContent = `⚠️ Lỗi mạng khi gọi API AI: ${e.message}`;
        }
    }
}

async function loadSellerInboxSessions(sellerId, role) {
    try {
        const res = await fetch(`/api/admin-dispute/store-chat/sessions?seller_id=${sellerId}&role=${role}`);
        sellerSessionsList = await res.json();
        const box = document.getElementById('sellerChatSessionsList');
        if (!box) return;

        if (!sellerSessionsList || !sellerSessionsList.length) {
            box.innerHTML = '<div class="small text-muted">Chưa có khách hàng nào nhắn tin.</div>';
            return;
        }

        box.innerHTML = sellerSessionsList.map(s => `
            <div class="p-2 border rounded ${s.id === selectedSellerSessionId ? 'border-nvidia' : ''}" style="cursor:pointer;" onclick="selectSellerSession(${s.id})">
                <div class="d-flex justify-content-between align-items-center">
                    <strong class="small">🧑 ${s.buyer_name}</strong>
                    <span class="badge ${s.chat_mode === 'human' ? 'bg-warning text-dark' : 'bg-secondary'}" style="font-size:0.68rem;">
                        ${s.chat_mode === 'human' ? '👤 Người thật' : '🤖 AI'}
                    </span>
                </div>
                <div class="small text-muted">${s.seller_store_name}</div>
            </div>
        `).join('');

        if (selectedSellerSessionId) {
            selectSellerSession(selectedSellerSessionId);
        } else if (sellerSessionsList[0]) {
            selectSellerSession(sellerSessionsList[0].id);
        }
    } catch (e) {
        console.error('Lỗi tải danh sách chat:', e);
    }
}

async function selectSellerSession(sessionId) {
    selectedSellerSessionId = sessionId;
    const res = await fetch(`/api/admin-dispute/store-chat/session/${sessionId}`);
    const data = await res.json();

    document.getElementById('sellerActiveBuyerTitle').textContent = `Hội thoại với: ${data.session.buyer_name} (${data.session.seller_store_name})`;
    const badge = document.getElementById('sellerSessionModeBadge');
    const isHuman = data.session.chat_mode === 'human';
    badge.textContent = isHuman ? '👤 Chế độ: Người thật trực tiếp trả lời' : '🤖 Chế độ: AI đang trả lời tự động';
    badge.className = `badge ${isHuman ? 'bg-warning text-dark' : 'bg-info text-dark'}`;

    const msgBox = document.getElementById('sellerInboxMessages');
    msgBox.innerHTML = (data.messages || []).map(m => `
        <div class="mb-2 small">
            <strong class="${m.sender_role === 'buyer' ? 'text-info' : 'text-nvidia'}">${m.sender_name}:</strong>
            <span class="${m.is_error ? 'text-danger fw-bold' : ''}">${m.message}</span>
        </div>
    `).join('');
    msgBox.scrollTop = msgBox.scrollHeight;
}

async function toggleSessionHumanMode(mode) {
    if (!selectedSellerSessionId) return;
    await fetch(`/api/admin-dispute/store-chat/session/${selectedSellerSessionId}/mode`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ chat_mode: mode })
    });
    if (typeof notifyToast === 'function') notifyToast(mode === 'human' ? 'Đã chuyển quyền sang Người thật trả lời!' : 'Đã bật lại Trợ lý AI!');
    const u = getAuthUser();
    loadSellerInboxSessions(u.id, u.role);
}

async function sendSellerHumanReply(e) {
    e.preventDefault();
    if (!selectedSellerSessionId) return;
    const input = document.getElementById('sellerReplyInput');
    const msg = input.value.trim();
    if (!msg) return;
    input.value = '';

    const u = getAuthUser();
    await fetch('/api/admin-dispute/store-chat/seller-reply', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            session_id: selectedSellerSessionId,
            seller_name: u.company_name || u.full_name,
            message: msg
        })
    });
    selectSellerSession(selectedSellerSessionId);
}

function openQuickEditModal(id) {
    const p = sellerProductsCache[id];
    if (!p) return;
    document.getElementById('qeId').value = p.id;
    document.getElementById('qeImageUrl').value = p.image_url || '';

    const preview = document.getElementById('qeImgPreview');
    if (preview) preview.src = p.image_url || '/assets/icons/icon.png';
    const fileInp = document.getElementById('qeImageFile');
    if (fileInp) fileInp.value = '';

    document.getElementById('qeName').value = p.name || '';
    document.getElementById('qePrice').value = p.price || 0;
    document.getElementById('qeOldPrice').value = p.old_price || 0;
    document.getElementById('qeStock').value = p.stock || 0;
    document.getElementById('qeCategory').value = p.category || 'gpu';
    document.getElementById('qeBadge').value = p.discount_badge || '';
    document.getElementById('qeFlash').checked = Number(p.is_flash_sale) === 1;
    document.getElementById('qeDesc').value = p.description || '';
    document.getElementById('quickEditModal')?.classList.remove('d-none');
}

function closeQuickEditModal() {
    document.getElementById('quickEditModal')?.classList.add('d-none');
}

async function submitQuickEdit(e) {
    e.preventDefault();
    const id = document.getElementById('qeId').value;
    let imageUrl = document.getElementById('qeImageUrl').value;

    const fileInp = document.getElementById('qeImageFile');
    if (fileInp && fileInp.files && fileInp.files.length > 0) {
        const fd = new FormData();
        fd.append('file', fileInp.files[0]);
        try {
            const upRes = await fetch('/api/seller/upload-image', { method: 'POST', body: fd });
            if (upRes.ok) {
                const upData = await upRes.json();
                imageUrl = upData.image_url;
            }
        } catch (err) {
            console.error('Lỗi upload ảnh khi sửa nhanh:', err);
        }
    }

    const payload = {
        name: document.getElementById('qeName').value.trim(),
        price: Number(document.getElementById('qePrice').value),
        old_price: Number(document.getElementById('qeOldPrice').value),
        stock: Number(document.getElementById('qeStock').value),
        category: document.getElementById('qeCategory').value,
        discount_badge: document.getElementById('qeBadge').value.trim(),
        is_flash_sale: document.getElementById('qeFlash').checked ? 1 : 0,
        description: document.getElementById('qeDesc').value.trim(),
        image_url: imageUrl
    };

    const res = await fetch(`/api/seller/products/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });

    if (res.ok) {
        closeQuickEditModal();
        const u = getAuthUser();
        await loadDashboardData(u.id, u.role);
        if (typeof notifyToast === 'function') notifyToast('Đã cập nhật sản phẩm thành công!');
    }
}

async function removeSellerProduct(id) {
    if (!confirm('Bạn có chắc muốn xóa sản phẩm này?')) return;
    await fetch(`/api/seller/products/${id}`, { method: 'DELETE' });
    const u = getAuthUser();
    loadDashboardData(u.id, u.role);
    if (typeof notifyToast === 'function') notifyToast('Đã xóa sản phẩm!');
}

async function changeOrderStatus(orderId, status) {
    try {
        const res = await fetch(`/api/seller/orders/${orderId}/status`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status })
        });
        if (res.ok) {
            const u = getAuthUser();
            await loadDashboardData(u.id, u.role);
            if (typeof notifyToast === 'function') notifyToast('Đã cập nhật trạng thái đơn hàng!');
        }
    } catch (e) {
        console.error('Lỗi cập nhật trạng thái đơn:', e);
    }
}

async function handleCreateProduct(e, sellerId) {
    e.preventDefault();
    const btn = document.getElementById('submitProdBtn');
    if (btn) btn.disabled = true;

    try {
        let imageUrl = '';
        const fileInput = document.getElementById('prodImage');
        if (fileInput && fileInput.files && fileInput.files.length > 0) {
            const fd = new FormData();
            fd.append('file', fileInput.files[0]);
            const upRes = await fetch('/api/seller/upload-image', { method: 'POST', body: fd });
            if (upRes.ok) {
                const upData = await upRes.json();
                imageUrl = upData.image_url;
            }
        }

        const payload = {
            seller_id: sellerId,
            name: document.getElementById('prodName').value.trim(),
            category: document.getElementById('prodCategory').value,
            price: Number(document.getElementById('prodPrice').value),
            old_price: Number(document.getElementById('prodOldPrice').value),
            discount_badge: document.getElementById('prodBadge').value.trim(),
            stock: Number(document.getElementById('prodStock').value),
            is_flash_sale: document.getElementById('prodFlashSale').checked ? 1 : 0,
            description: document.getElementById('prodDesc').value.trim(),
            image_url: imageUrl
        };

        const res = await fetch('/api/seller/products', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (res.ok) {
            if (typeof notifyToast === 'function') notifyToast('Đã đăng bán sản phẩm thành công!');
            window.location.href = '/services/seller/seller-dashboard.html';
        }
    } catch (err) {
        console.error('Lỗi khi tạo sản phẩm:', err);
    } finally {
        if (btn) btn.disabled = false;
    }
}