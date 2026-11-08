let sellerProductsCache = {};
let sellerSessionsList = [];
let selectedSellerSessionId = null;

window.formatVND = function(val) {
    return Number(val || 0).toLocaleString('vi-VN') + ' Xu';
};

document.addEventListener('DOMContentLoaded', () => {
    const user = getAuthUser();
    if (!user || (user.role !== 'seller' && user.role !== 'admin')) {
        notifyToast('Bạn cần tài khoản Người bán hoặc Admin để truy cập!', 'warning');
        window.location.href = '/services/auth/auth.html';
        return;
    }
    const badge = document.getElementById('sellerStoreBadge');
    if (badge) {
        loadStoreBranding(user.id);
        loadDashboardData(user.id, user.role);
        loadMarketTrendsRadar();
        loadSellerInboxSessions(user.id, user.role);
    }
    document.getElementById('createProductForm')?.addEventListener('submit', (e) => handleCreateProduct(e, user.id));
    document.getElementById('quickEditForm')?.addEventListener('submit', submitQuickEdit);
    document.getElementById('storeBrandingForm')?.addEventListener('submit', (e) => submitStoreBranding(e, user.id));
});

function previewDirectImageUrl(url, imgId, placeholderId) {
    const imgEl = document.getElementById(imgId);
    const phEl = document.getElementById(placeholderId);
    if (!imgEl) return;
    const clean = (url || '').trim();
    if (!clean) {
        imgEl.style.display = 'none';
        if (phEl) phEl.style.display = 'inline';
        return;
    }
    imgEl.onload = () => {
        imgEl.style.display = 'inline-block';
        if (phEl) phEl.style.display = 'none';
    };
    imgEl.onerror = () => {
        imgEl.style.display = 'none';
        if (phEl) phEl.style.display = 'inline';
    };
    imgEl.src = clean;
}

function previewCreateProductImage(fileInput) {
    const imgEl = document.getElementById('createImgPreview');
    const phEl = document.getElementById('createImgPlaceholder');
    if (!fileInput || !fileInput.files || !fileInput.files[0]) return;
    const file = fileInput.files[0];
    const reader = new FileReader();
    reader.onload = (e) => {
        if (imgEl) {
            imgEl.src = e.target.result;
            imgEl.style.display = 'inline-block';
        }
        if (phEl) phEl.style.display = 'none';
    };
    reader.readAsDataURL(file);
}

function previewEditProductImage(fileInput) {
    const imgEl = document.getElementById('qeImgPreview');
    const phEl = document.getElementById('qeImgPlaceholder');
    if (!fileInput || !fileInput.files || !fileInput.files[0]) return;
    const file = fileInput.files[0];
    const reader = new FileReader();
    reader.onload = (e) => {
        if (imgEl) {
            imgEl.src = e.target.result;
            imgEl.style.display = 'inline-block';
        }
        if (phEl) phEl.style.display = 'none';
    };
    reader.readAsDataURL(file);
}

function switchSellerSection(secName, btn) {
    document.querySelectorAll('.seller-sec').forEach(el => el.classList.add('d-none'));
    document.getElementById(`sec-${secName}`)?.classList.remove('d-none');
    document.querySelectorAll('.dashboard-sidebar .nav-link').forEach(b => b.classList.remove('active'));
    btn?.classList.add('active');
    if (secName === 'inbox') {
        const u = getAuthUser();
        loadSellerInboxSessions(u.id, u.role);
    }
}

function updateSellerBannerPreview(info) {
    const headerBox = document.getElementById('sellerLiveHeaderPreview');
    const storeBadge = document.getElementById('sellerStoreBadge');
    const tierBadge = document.getElementById('sellerTierPreviewBadge');
    const tickBadge = document.getElementById('sellerTickPreviewBadge');
    const sloganEl = document.getElementById('sellerSloganPreview');
    if (!headerBox || !info) return;

    const color = info.shop_theme_color || 'rgb(118, 185, 0)';
    headerBox.style.background = `linear-gradient(135deg, rgb(15, 23, 42) 0%, ${color} 100%)`;
    headerBox.style.borderColor = color;
    if (storeBadge) storeBadge.textContent = info.company_name || info.full_name || 'Gian hàng Nivida';
    if (sloganEl) sloganEl.textContent = info.shop_slogan || 'Cam kết sản phẩm chính hãng & bảo hành uy tín tại Shop';

    const tier = (info.shop_tier || 'normal').toLowerCase();
    if (tierBadge) {
        if (tier === 'mall') {
            tierBadge.className = 'badge bg-danger text-white';
            tierBadge.textContent = '🛡 SHOP MALL CHÍNH HÃNG';
        } else if (tier === 'favorite') {
            tierBadge.className = 'badge bg-warning text-dark';
            tierBadge.textContent = '⭐ SHOP YÊU THÍCH';
        } else {
            tierBadge.className = 'badge bg-secondary text-white';
            tierBadge.textContent = '🏪 SHOP THƯỜNG';
        }
    }
    if (tickBadge) {
        tickBadge.classList.toggle('d-none', Number(info.verified_tick || 0) !== 1);
    }
}

async function loadStoreBranding(sellerId) {
    try {
        const res = await fetch(`/api/seller/store-customization?seller_id=${sellerId}`);
        if (!res.ok) return;
        const info = await res.json();
        updateSellerBannerPreview(info);
        if (document.getElementById('brandStoreName')) {
            document.getElementById('brandStoreName').value = info.company_name || info.full_name || '';
            document.getElementById('brandShopTier').value = info.shop_tier || 'normal';
            document.getElementById('brandThemeColor').value = info.shop_theme_color || 'rgb(118, 185, 0)';
            document.getElementById('brandShopSlogan').value = info.shop_slogan || '';
            document.getElementById('brandVerifiedTick').checked = Number(info.verified_tick || 0) === 1;
        }
    } catch {}
}

async function submitStoreBranding(e, sellerId) {
    e.preventDefault();
    const payload = {
        seller_id: sellerId,
        company_name: document.getElementById('brandStoreName').value.trim(),
        shop_tier: document.getElementById('brandShopTier').value,
        shop_theme_color: document.getElementById('brandThemeColor').value,
        shop_slogan: document.getElementById('brandShopSlogan').value.trim(),
        verified_tick: document.getElementById('brandVerifiedTick').checked
    };
    const res = await fetch('/api/seller/store-customization', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (res.ok) {
        if (data.user) setAuthUser(data.user);
        updateSellerBannerPreview(data.user);
        showNividaXPopup(data.message, '🎨 Cá Nhân Hóa Gian Hàng Thành Công', '✨');
    }
}

async function loadMarketTrendsRadar() {
    const box = document.getElementById('sellerMarketTrendsBox');
    if (!box) return;
    try {
        const res = await fetch('/api/seller/market-trends');
        const data = await res.json();
        const trendsHtml = (data.hot_trends || []).slice(0, 3).map(t => `
            <div class="col-md-4">
                <div class="p-3 border rounded h-100" style="background: rgba(118,185,0,0.06);">
                    <div class="d-flex justify-content-between align-items-center mb-1">
                        <span class="badge bg-nvidia">ĐANG THỊNH HÀNH</span>
                        <small class="fw-bold text-warning">🔥 ${t.interactions} lượt quan tâm</small>
                    </div>
                    <h6 class="fw-bold mb-1">${t.label}</h6>
                    <p class="small text-muted mb-0">${t.recommendation_for_shop}</p>
                </div>
            </div>
        `).join('');

        const unitsHtml = (data.unit_breakdown || []).map(u =>
            `<span class="badge bg-dark border border-secondary me-1">Đơn vị "${u.unit}": ${u.product_count} SP (Đã bán ${u.total_sold})</span>`
        ).join('');

        box.innerHTML = trendsHtml + `
            <div class="col-12">
                <div class="p-2 border rounded small d-flex flex-wrap justify-content-between align-items-center gap-2">
                    <div><strong>📦 Thống kê phân bổ Đơn vị tính toàn sàn:</strong> ${unitsHtml}</div>
                </div>
            </div>
        `;
    } catch {
        box.innerHTML = '<div class="col-12 small text-muted">Không thể tải dữ liệu Radar Xu hướng.</div>';
    }
}

async function loadDashboardData(sellerId, role) {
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
    const revenue = orders.reduce((sum, o) => sum + (Number(o.unit_price) * Number(o.quantity)), 0);
    document.getElementById('statRevenue').textContent = formatVND(revenue);

    const aiSel = document.getElementById('aiAnalyzeProdSelect');
    if (aiSel) {
        aiSel.innerHTML = products.map(p => `<option value="${p.id}">SP-${p.id} - ${p.name} (${p.unit || 'Chiếc'})</option>`).join('');
    }

    const pBody = document.getElementById('sellerProductsBody');
    pBody.innerHTML = products.map(p => {
        const imgUrl = getProductImageUrl(p);
        const fbUrl = getProductImageUrl(p, true);
        return `
            <tr>
                <td>SP-${p.id}</td>
                <td>
                    <img src="${imgUrl}" alt="${p.name}" style="width:42px;height:42px;object-fit:contain;border-radius:6px;background:rgb(22,27,36);" onerror="this.onerror=null;this.src='${fbUrl}'">
                </td>
                <td class="fw-semibold">${p.name}</td>
                <td><span class="badge bg-secondary">${p.category}</span></td>
                <td><span class="badge bg-info text-dark fw-bold">${p.unit || 'Chiếc'}</span></td>
                <td><span class="badge bg-dark border">${p.warranty_policy || 'Bảo hành 12 tháng tại Shop'}</span></td>
                <td class="text-nvidia fw-bold">${formatVND(p.price)}</td>
                <td>${p.stock} / <span class="text-muted">Đã bán ${p.sold_count || 0} ${p.unit || 'Chiếc'}</span></td>
                <td><button class="btn btn-sm btn-outline-info py-0" onclick="quickAnalyzeItem(${p.id})">🤖 AI Phân tích</button></td>
                <td>
                    <button onclick="openQuickEditModal(${p.id})" class="btn btn-sm btn-warning fw-semibold py-0">✏️ Sửa &amp; Ảnh</button>
                    <button onclick="removeSellerProduct(${p.id})" class="btn btn-sm btn-outline-danger py-0">Xóa</button>
                </td>
            </tr>
        `;
    }).join('');

    const oBody = document.getElementById('sellerOrdersBody');
    oBody.innerHTML = orders.map(o => {
        const st = o.status || 'pending';
        const tCode = o.tracking_code || '';
        const carrier = o.carrier_name || 'Giao Hàng Nhanh (GHN)';
        const trackingBadge = tCode
            ? `<span class="badge bg-nvidia d-block mb-1">🏷️ ${tCode}</span><small class="text-muted">${carrier}</small>`
            : `<span class="badge bg-secondary">Chưa gắn mã VĐ</span>`;

        let actionBtns = '';
        if (st === 'pending') {
            actionBtns = `<button class="btn btn-warning btn-sm fw-bold text-dark py-0 mb-1" onclick="sellerConfirmOrderStep(${o.order_id})">1. Xác nhận nhận đơn</button>`;
        } else if (st === 'confirmed') {
            actionBtns = `<button class="btn btn-info btn-sm fw-bold text-dark py-0 mb-1" onclick="openTrackingCodeModal(${o.order_id}, '${tCode}', '${carrier}')">2. Gắn Mã VĐ &amp; Giao Hàng</button>`;
        } else if (st === 'shipping') {
            actionBtns = `<button class="btn btn-outline-info btn-sm py-0 mb-1" onclick="openTrackingCodeModal(${o.order_id}, '${tCode}', '${carrier}')">✏️ Sửa Mã VĐ</button>`;
        } else {
            actionBtns = `<span class="badge bg-success mb-1 d-inline-block">✅ Hoàn thành</span>`;
        }

        const extraTools = `
            <div class="d-flex gap-1 flex-wrap mt-1">
                <a href="/api/seller/orders/${o.order_id}/receipt" target="_blank" class="btn btn-outline-secondary btn-sm py-0 px-2" title="In phiếu gửi hàng">🖨️ In Phiếu</a>
                <button type="button" class="btn btn-outline-nvidia btn-sm py-0 px-2" onclick="pingShipperPartner(${o.order_id})" title="Báo Shipper đến lấy hàng">📡 Báo Shipper</button>
            </div>
        `;

        return `
            <tr>
                <td><strong>Đơn #${o.order_id}</strong></td>
                <td><strong>${o.customer_name}</strong><br><small class="text-muted">${o.phone} - ${o.shipping_address}</small></td>
                <td>${o.product_name} <span class="badge bg-secondary">x${o.quantity} ${o.unit || 'Chiếc'}</span></td>
                <td class="text-nvidia fw-bold">${formatVND(o.unit_price * o.quantity)}</td>
                <td>${trackingBadge}</td>
                <td><span class="badge ${o.escrow_status === 'released' ? 'bg-success' : 'bg-warning text-dark'}">${o.escrow_status === 'released' ? 'Đã giải ngân' : st.toUpperCase()}</span></td>
                <td>${actionBtns}${extraTools}</td>
            </tr>
        `;
    }).join('');
}

function openTrackingCodeModal(orderId, currentCode = '', currentCarrier = 'Giao Hàng Nhanh (GHN)') {
    document.getElementById('tcOrderId').value = orderId;
    const carrierSel = document.getElementById('tcCarrierName');
    if (carrierSel && currentCarrier) {
        carrierSel.value = currentCarrier;
    }
    const codeInput = document.getElementById('tcCodeInput');
    if (currentCode) {
        codeInput.value = currentCode;
    } else {
        autoGenerateTrackingCodePreview();
    }
    document.getElementById('trackingCodeModal').classList.remove('d-none');
}

function closeTrackingCodeModal() {
    document.getElementById('trackingCodeModal').classList.add('d-none');
}

function autoGenerateTrackingCodePreview() {
    const orderId = document.getElementById('tcOrderId').value || '1';
    const carrier = document.getElementById('tcCarrierName').value || 'GHN';
    let prefix = 'GHN';
    if (carrier.includes('Viettel')) prefix = 'VTP';
    else if (carrier.includes('Gtel')) prefix = 'GTP';
    else if (carrier.includes('J&T')) prefix = 'JNT';
    const randNum = Math.floor(1000 + Math.random() * 9000);
    document.getElementById('tcCodeInput').value = `${prefix}-NVD-${orderId}-${randNum}`;
}

async function submitTrackingCodeForm(e) {
    e.preventDefault();
    const orderId = document.getElementById('tcOrderId').value;
    const trackingCode = document.getElementById('tcCodeInput').value.trim().toUpperCase();
    const carrierName = document.getElementById('tcCarrierName').value;

    const res = await fetch(`/api/seller/orders/${orderId}/tracking-code`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tracking_code: trackingCode, carrier_name: carrierName })
    });
    const data = await res.json();
    if (res.ok) {
        closeTrackingCodeModal();
        showNividaXPopup(data.message, '🚚 Đã Gắn Mã Vận Chuyển & Giao Hàng', '🏷️');
        const u = getAuthUser();
        loadDashboardData(u.id, u.role);
        if (typeof refreshHeaderNotifications === 'function') refreshHeaderNotifications();
    } else {
        alert(data.error || 'Lỗi lưu mã vận chuyển');
    }
}

async function pingShipperPartner(orderId) {
    const res = await fetch(`/api/seller/orders/${orderId}/notify-shipper`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
    });
    const data = await res.json();
    if (res.ok) {
        notifyToast(data.message, 'success');
        const u = getAuthUser();
        loadDashboardData(u.id, u.role);
        if (typeof refreshHeaderNotifications === 'function') refreshHeaderNotifications();
    }
}

async function sellerConfirmOrderStep(orderId) {
    const res = await fetch(`/api/tracking/shop-confirm/${orderId}`, { method: 'POST' });
    const data = await res.json();
    if (res.ok) {
        notifyToast(data.message, 'success');
        const u = getAuthUser();
        loadDashboardData(u.id, u.role);
    }
}

async function sellerHandoverCarrierStep(orderId) {
    openTrackingCodeModal(orderId);
}

function quickAnalyzeItem(prodId) {
    const sel = document.getElementById('aiAnalyzeProdSelect');
    if (sel) sel.value = String(prodId);
    document.querySelector('.dashboard-sidebar .nav-link')?.click();
    runSellerAiAnalysis();
}

async function runSellerAiAnalysis() {
    const prodId = document.getElementById('aiAnalyzeProdSelect')?.value;
    const user = getAuthUser();
    const errBanner = document.getElementById('sellerAiErrorBanner');
    const metricsRow = document.getElementById('sellerAiMetricsRow');
    const reportBox = document.getElementById('sellerAiReportBox');
    errBanner.classList.add('d-none');
    reportBox.textContent = '🤖 Hệ thống đang phân tích dữ liệu tồn kho, đơn vị tính và xu hướng...';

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
                <div class="col-3"><div class="p-2 border rounded small">Đơn vị: <strong class="text-info">${data.metrics.unit || 'Chiếc'}</strong></div></div>
                <div class="col-3"><div class="p-2 border rounded small">Tồn kho: <strong>${data.metrics.stock}</strong></div></div>
                <div class="col-3"><div class="p-2 border rounded small">Đã bán: <strong>${data.metrics.sold_count}</strong></div></div>
                <div class="col-3"><div class="p-2 border rounded small">Chuyển đổi: <strong class="text-nvidia">${data.metrics.conversion_ratio}%</strong></div></div>
            `;
        }
        reportBox.textContent = data.report || 'Đã hoàn tất phân tích.';
    } catch (e) {
        errBanner.classList.remove('d-none');
        errBanner.textContent = `Lỗi khi gọi API phân tích: ${e.message}`;
    }
}

async function loadSellerInboxSessions(sellerId, role) {
    const res = await fetch(`/api/admin-dispute/store-chat/sessions?seller_id=${sellerId}&role=${role}`);
    sellerSessionsList = await res.json();
    const box = document.getElementById('sellerChatSessionsList');
    if (!box) return;
    if (!sellerSessionsList.length) {
        box.innerHTML = '<div class="small text-muted">Chưa có khách hàng nào nhắn tin.</div>';
        return;
    }
    box.innerHTML = sellerSessionsList.map(s => `
        <div class="p-2 border rounded ${s.id === selectedSellerSessionId ? 'border-nvidia' : ''}" style="cursor:pointer;" onclick="selectSellerSession(${s.id})">
            <div class="d-flex justify-content-between align-items-center">
                <strong class="small">👤 ${s.buyer_name}</strong>
                <span class="badge ${s.chat_mode === 'human' ? 'bg-warning text-dark' : 'bg-secondary'}" style="font-size:0.68rem;">
                    ${s.chat_mode === 'human' ? 'Người thật' : '🤖 AI'}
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
}

async function selectSellerSession(sessionId) {
    selectedSellerSessionId = sessionId;
    const res = await fetch(`/api/admin-dispute/store-chat/session/${sessionId}`);
    const data = await res.json();
    document.getElementById('sellerActiveBuyerTitle').textContent = `Hội thoại: ${data.session.buyer_name} (${data.session.seller_store_name})`;
    const badge = document.getElementById('sellerSessionModeBadge');
    const isHuman = data.session.chat_mode === 'human';
    badge.textContent = isHuman ? 'Chế độ: Người thật trực tiếp trả lời' : 'Chế độ: AI đang trả lời tự động';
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
    notifyToast(mode === 'human' ? 'Đã chuyển sang Người thật trả lời!' : 'Đã bật lại Trợ lý AI!');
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
    const fileInput = document.getElementById('qeImageFile');
    if (fileInput) fileInput.value = '';

    const imgPreview = document.getElementById('qeImgPreview');
    const phEl = document.getElementById('qeImgPlaceholder');
    if (imgPreview) {
        imgPreview.src = getProductImageUrl(p);
        imgPreview.style.display = 'inline-block';
    }
    if (phEl) phEl.style.display = 'none';

    document.getElementById('qeName').value = p.name;
    document.getElementById('qePrice').value = p.price;
    document.getElementById('qeOldPrice').value = p.old_price || 0;
    document.getElementById('qeStock').value = p.stock;
    document.getElementById('qeCategory').value = p.category || 'watch';
    document.getElementById('qeUnit').value = p.unit || 'Chiếc';
    document.getElementById('qeTargetGender').value = p.target_gender || 'all';
    document.getElementById('qeBadge').value = p.discount_badge || '';
    if (document.getElementById('qeWarranty')) {
        document.getElementById('qeWarranty').value = p.warranty_policy || 'Bảo hành 12 tháng tại Shop';
    }
    document.getElementById('qeFlash').checked = Number(p.is_flash_sale) === 1;
    document.getElementById('qeDesc').value = p.description || '';
    document.getElementById('quickEditModal').classList.remove('d-none');
}

function closeQuickEditModal() {
    document.getElementById('quickEditModal').classList.add('d-none');
}

async function submitQuickEdit(e) {
    e.preventDefault();
    const id = document.getElementById('qeId').value;
    const submitBtn = document.getElementById('qeSubmitBtn');
    if (submitBtn) submitBtn.disabled = true;

    try {
        let finalImageUrl = document.getElementById('qeImageUrl').value.trim();
        const fileInput = document.getElementById('qeImageFile');
        if (fileInput && fileInput.files && fileInput.files.length > 0) {
            const fd = new FormData();
            fd.append('file', fileInput.files[0]);
            const upRes = await fetch('/api/seller/upload-image', { method: 'POST', body: fd });
            if (upRes.ok) {
                const upData = await upRes.json();
                finalImageUrl = upData.image_url;
            }
        }

        const payload = {
            name: document.getElementById('qeName').value.trim(),
            price: Number(document.getElementById('qePrice').value),
            old_price: Number(document.getElementById('qeOldPrice').value),
            stock: Number(document.getElementById('qeStock').value),
            category: document.getElementById('qeCategory').value,
            unit: document.getElementById('qeUnit').value,
            target_gender: document.getElementById('qeTargetGender').value,
            discount_badge: document.getElementById('qeBadge').value.trim(),
            warranty_policy: document.getElementById('qeWarranty')?.value.trim() || 'Bảo hành 12 tháng tại Shop',
            is_flash_sale: document.getElementById('qeFlash').checked ? 1 : 0,
            description: document.getElementById('qeDesc').value.trim(),
            image_url: finalImageUrl
        };
        const res = await fetch(`/api/products/${id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (res.ok) {
            closeQuickEditModal();
            const u = getAuthUser();
            loadDashboardData(u.id, u.role);
            loadMarketTrendsRadar();
            notifyToast(data.message || 'Đã cập nhật sản phẩm thành công!');
            if (typeof refreshHeaderNotifications === 'function') refreshHeaderNotifications();
        }
    } finally {
        if (submitBtn) submitBtn.disabled = false;
    }
}

async function removeSellerProduct(id) {
    await fetch(`/api/seller/products/${id}`, { method: 'DELETE' });
    const u = getAuthUser();
    loadDashboardData(u.id, u.role);
    notifyToast('Đã xóa sản phẩm!');
}

async function changeOrderStatus(orderId, status) {
    await fetch(`/api/seller/orders/${orderId}/status`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status })
    });
    const u = getAuthUser();
    loadDashboardData(u.id, u.role);
    notifyToast('Đã cập nhật trạng thái đơn!');
}

async function handleCreateProduct(e, sellerId) {
    e.preventDefault();
    const btn = document.getElementById('submitProdBtn');
    btn.disabled = true;
    try {
        let imageUrl = document.getElementById('prodImageUrlDirect')?.value.trim() || '';
        const fileInput = document.getElementById('prodImage');
        if (fileInput && fileInput.files.length > 0) {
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
            brand: document.getElementById('prodBrand')?.value.trim() || 'NIVIDAX',
            category: document.getElementById('prodCategory').value,
            unit: document.getElementById('prodUnit')?.value || 'Chiếc',
            warranty_policy: document.getElementById('prodWarranty')?.value.trim() || 'Bảo hành 12 tháng tại Shop',
            target_gender: document.getElementById('prodTargetGender')?.value || 'all',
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
            window.location.href = '/services/seller/seller-dashboard.html';
        }
    } finally {
        btn.disabled = false;
    }
}
