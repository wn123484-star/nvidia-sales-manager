window.formatVND = function(val) {
    return Number(val || 0).toLocaleString('vi-VN') + ' Xu';
};

document.addEventListener('DOMContentLoaded', () => {
    const urlQ = new URLSearchParams(window.location.search).get('q') || '';
    const inp = document.getElementById('trackQueryInput');
    if (inp && urlQ) inp.value = urlQ;
    fetchTracking(urlQ);
});

function searchTracking(e) {
    e.preventDefault();
    fetchTracking(document.getElementById('trackQueryInput').value.trim());
}

function getStatusBadgeInfo(st, isDelayed) {
    if (st === 'completed') {
        return { text: 'ĐÃ NHẬN HÀNG', cls: 'bg-success text-white' };
    }
    if (st === 'refunded') {
        return { text: 'ĐÃ HOÀN TIỀN', cls: 'bg-danger text-white' };
    }
    if (st === 'shipping') {
        if (isDelayed) {
            return { text: '⚠️ ĐANG GIAO (CHẬM HƠN DỰ KIẾN)', cls: 'bg-danger text-white' };
        }
        return { text: '🚚 ĐANG VẬN CHUYỂN', cls: 'bg-info text-dark' };
    }
    if (st === 'confirmed') {
        return { text: '📦 SHOP ĐÃ NHẬN ĐƠN & ĐANG ĐÓNG GÓI', cls: 'bg-warning text-dark' };
    }
    return { text: '⏳ CHỜ SHOP XÁC NHẬN ĐƠN', cls: 'bg-secondary text-white' };
}

async function fetchTracking(q) {
    const res = await fetch(`/api/tracking/lookup?q=${encodeURIComponent(q)}`);
    const data = await res.json();
    const box = document.getElementById('trackingResultsContainer');
    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const isAdminOrSeller = Boolean(user && (user.role === 'admin' || user.role === 'seller'));

    if (!data.orders || !data.orders.length) {
        box.innerHTML = '<div class="bg-surface border p-4 text-center text-muted">Chưa có đơn hàng hoặc mã vận chuyển nào khớp tra cứu.</div>';
        return;
    }

    box.innerHTML = data.orders.map(o => {
        const st = o.status || 'pending';
        const isDelayed = Boolean(o.is_delayed);
        const badgeInfo = getStatusBadgeInfo(st, isDelayed);
        const payLabel = o.payment_method === 'bank_transfer' ? 'Chuyển khoản trước' : 'Thanh toán khi nhận hàng (COD)';
        const remHours = Number(o.remaining_hours || 0);
        const tCode = o.tracking_code || '';
        const carrier = o.carrier_name || 'Giao Hàng Nhanh (GHN)';

        const trackingCodeHtml = tCode
            ? `<span class="badge bg-dark border border-nvidia text-nvidia px-2 py-1">🏷️ Mã vận đơn: <strong>${tCode}</strong> (${carrier})</span>
               <a href="/api/seller/orders/${o.id}/receipt" target="_blank" class="btn btn-outline-info btn-sm py-0 px-2">🖨️ Phiếu vận đơn</a>`
            : `<span class="badge bg-secondary">🏷️ Chưa cấp mã vận chuyển</span>`;

        let etaBoxHtml = '';
        if (st === 'shipping') {
            if (remHours >= 0) {
                etaBoxHtml = `
                    <div class="p-2 px-3 rounded mb-2 small d-flex flex-wrap justify-content-between align-items-center gap-2"
                         style="background: rgba(14, 165, 233, 0.12); border: 1px solid rgb(14, 165, 233);">
                        <div>
                            <strong>⏱ Thời gian dự kiến nhận hàng:</strong> Còn khoảng <strong class="text-info">${remHours} giờ nữa</strong> (Dự kiến trước: <strong>${o.eta_formatted}</strong>)
                        </div>
                        <span class="badge bg-info text-dark">Đang giao đúng tiến độ</span>
                    </div>
                `;
            } else {
                etaBoxHtml = `
                    <div class="p-3 rounded mb-2 small"
                         style="background: rgba(220, 38, 38, 0.12); border: 1.5px solid rgb(220, 38, 38);">
                        <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-1">
                            <strong class="text-danger">⚠️ CẢNH BÁO GIAO CHẬM: Đơn hàng đã trễ ${Math.abs(remHours)} giờ so với dự kiến (${o.eta_formatted})!</strong>
                            <span class="badge bg-danger">Thời gian dự kiến: ${remHours} giờ</span>
                        </div>
                        <div class="mb-2">
                            <strong>📋 Chính sách hỗ trợ giao chậm của Sàn:</strong> Khi đơn hàng giao trễ hạn dự kiến, Sàn tiến hành điều tra nguyên nhân với đơn vị vận chuyển và <strong>tặng ngay Voucher Ship Hỏa Tốc &amp; Giảm 50.000 Xu (Mã <code>HOATOC50K</code>) + 15.000 Xu</strong> cho lần mua tiếp theo!
                        </div>
                        ${o.delay_investigated ? `
                            <div class="p-2 rounded bg-surface border border-success text-nvidia fw-semibold">
                                ✅ ${o.compensation_note || ('Lý do trễ: ' + o.delay_reason)}
                            </div>
                        ` : `
                            <div class="d-flex flex-wrap gap-2 align-items-center mt-2">
                                <select id="delayReasonSelect_${o.id}" class="form-select form-select-sm" style="max-width: 340px;">
                                    <option value="Quá tải tại trạm trung chuyển khu vực khiến bưu tá giao trễ hẹn">Lý do: Quá tải tại trạm trung chuyển khu vực</option>
                                    <option value="Shop đóng gói và bàn giao cho bưu cục trễ hơn cam kết">Lý do: Shop bàn giao cho bưu cục muộn</option>
                                    <option value="Thời tiết xấu / Mưa lớn ảnh hưởng tuyến đường giao hàng">Lý do: Thời tiết xấu ảnh hưởng tuyến đường</option>
                                </select>
                                <button type="button" class="btn btn-warning btn-sm fw-bold text-dark" onclick="investigateAndCompensateDelay(${o.id})">
                                    🔍 Điều Tra Lý Do &amp; Tặng Voucher Ship Hỏa Tốc (HOATOC50K)
                                </button>
                            </div>
                        `}
                    </div>
                `;
            }
        } else if (st === 'completed' && o.late_compensated) {
            etaBoxHtml = `
                <div class="p-2 px-3 rounded mb-2 small bg-surface border border-success text-nvidia">
                    🎁 <strong>Hỗ trợ giao chậm đã áp dụng:</strong> ${o.compensation_note}
                </div>
            `;
        }

        let workflowActionButtons = '';
        if (st === 'pending') {
            workflowActionButtons = `
                <button type="button" class="btn btn-warning btn-sm fw-bold text-dark" onclick="shopConfirmOrder(${o.id})">
                    🏪 Bước tiếp: Shop Xác Nhận Nhận Đơn
                </button>
            `;
        } else if (st === 'confirmed') {
            workflowActionButtons = `
                <button type="button" class="btn btn-info btn-sm fw-bold text-dark" onclick="shopHandoverCarrier(${o.id})">
                    🚚 Bước tiếp: Gắn Mã Vận Đơn &amp; Giao ĐV Vận Chuyển
                </button>
            `;
        } else if (st === 'shipping') {
            workflowActionButtons = `
                <button type="button" class="btn btn-nvidia btn-sm fw-bold px-3" onclick="confirmReceivedOrder(${o.id})">
                    ✅ Đã Nhận Được Hàng
                </button>
            `;
        }

        const adminSimulationPanel = (st === 'shipping' || isAdminOrSeller) && st !== 'completed' ? `
            <div class="mt-2 pt-2 border-top d-flex flex-wrap justify-content-between align-items-center gap-2 small">
                <div class="d-flex align-items-center gap-1 flex-wrap">
                    <span class="text-muted fw-semibold">🏷️ Cấp/Sửa Mã vận chuyển:</span>
                    <input type="text" id="inlineTrackCode_${o.id}" class="form-control form-control-sm" style="width:165px;" value="${tCode || (`GHN-NVD-${o.id}-8899`)}" placeholder="Nhập mã vận đơn...">
                    <select id="inlineCarrier_${o.id}" class="form-select form-select-sm" style="width:170px;">
                        <option value="Giao Hàng Nhanh (GHN)" ${carrier.includes('GHN') ? 'selected' : ''}>Giao Hàng Nhanh (GHN)</option>
                        <option value="ViettelPost" ${carrier.includes('Viettel') ? 'selected' : ''}>ViettelPost</option>
                        <option value="GtelPost Express" ${carrier.includes('Gtel') ? 'selected' : ''}>GtelPost Express</option>
                    </select>
                    <button type="button" class="btn btn-outline-nvidia btn-sm py-0" onclick="saveInlineTrackingCode(${o.id})">Lưu mã VĐ</button>
                </div>
                <div class="d-flex flex-wrap gap-1">
                    <button type="button" class="btn btn-outline-danger btn-sm py-0" onclick="adminSetEtaOffset(${o.id}, -6)">⏱ Chỉnh âm -6h</button>
                    <button type="button" class="btn btn-danger btn-sm py-0" onclick="adminSetEtaOffset(${o.id}, -24)">⏱ Chỉnh âm -24h (Giao chậm)</button>
                    <button type="button" class="btn btn-outline-secondary btn-sm py-0" onclick="adminSetEtaOffset(${o.id}, 24)">🔄 Đúng hẹn (+24h)</button>
                </div>
            </div>
        ` : '';

        return `
            <div class="bg-surface border p-3 rounded-3 shadow-sm">
                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 border-bottom pb-2">
                    <div>
                        <strong class="fs-5 text-nvidia">Đơn hàng số ${o.id}</strong>
                        <span class="ms-2 small text-muted">Người nhận: <strong>${o.customer_name}</strong> (${o.phone})</span>
                        <div class="small text-info">📍 Địa chỉ nhận hàng: ${o.shipping_address} | ${payLabel}</div>
                    </div>
                    <div class="d-flex gap-2 align-items-center flex-wrap">
                        ${trackingCodeHtml}
                        <span class="badge ${badgeInfo.cls} px-3 py-2">${badgeInfo.text}</span>
                    </div>
                </div>

                <div class="timeline-steps">
                    <div class="timeline-step done">1. Đặt hàng thành công</div>
                    <div class="timeline-step ${['confirmed', 'shipping', 'completed'].includes(st) ? 'done' : ''}">
                        2. Shop xác nhận nhận đơn
                        ${o.confirmed_at ? `<div class="text-muted" style="font-size:0.68rem;">${o.confirmed_at}</div>` : ''}
                    </div>
                    <div class="timeline-step ${['shipping', 'completed'].includes(st) ? 'done' : ''}">
                        3. Đã giao ĐV vận chuyển ${tCode ? `(${tCode})` : ''}
                        ${o.shipped_at ? `<div class="text-muted" style="font-size:0.68rem;">${o.shipped_at}</div>` : ''}
                    </div>
                    <div class="timeline-step ${st === 'completed' ? 'done' : ''}">4. Đã nhận được hàng</div>
                </div>

                ${etaBoxHtml}

                <div class="small mb-2">
                    <strong>Sản phẩm trong đơn &amp; Chính sách bảo hành của Shop:</strong>
                    <ul class="mb-2 mt-1">
                        ${(o.items || []).map(it => `
                            <li class="mb-1">
                                <strong>${it.product_name || 'Sản phẩm đã đặt'}</strong> (x${it.quantity} ${it.unit || 'Chiếc'}) -
                                <span class="text-nvidia fw-bold">${formatVND(it.unit_price)}</span> |
                                Gian hàng: <a href="/services/seller/store.html?seller_id=${it.shop_id}" class="text-info text-decoration-none fw-semibold">${it.shop_name}</a> |
                                <span class="badge bg-dark border border-secondary">🛡 ${it.warranty_policy || 'Bảo hành tại Shop'}</span>
                            </li>
                        `).join('')}
                    </ul>
                </div>

                <div class="d-flex flex-wrap justify-content-between align-items-center pt-2 border-top gap-2">
                    <div class="small">
                        <span>Giảm Voucher: <strong class="text-info">-${formatVND(o.voucher_discount || 0)}</strong></span> |
                        <span>Đã dùng Xu: <strong class="text-warning">-${formatVND(o.xu_used || 0)}</strong></span> |
                        <span class="fw-bold">Tổng thanh toán: <strong class="text-nvidia fs-6">${formatVND(o.total_amount)}</strong></span>
                    </div>
                    <div class="d-flex flex-wrap gap-2">
                        ${workflowActionButtons}
                        <a href="/services/settings/settings.html" class="btn btn-outline-secondary btn-sm">💬 Yêu cầu hỗ trợ / Đổi trả</a>
                    </div>
                </div>

                ${adminSimulationPanel}
            </div>
        `;
    }).join('');
}

async function saveInlineTrackingCode(orderId) {
    const codeEl = document.getElementById(`inlineTrackCode_${orderId}`);
    const carrierEl = document.getElementById(`inlineCarrier_${orderId}`);
    const trackingCode = codeEl ? codeEl.value.trim().toUpperCase() : '';
    const carrierName = carrierEl ? carrierEl.value : 'Giao Hàng Nhanh (GHN)';
    const res = await fetch(`/api/seller/orders/${orderId}/tracking-code`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tracking_code: trackingCode, carrier_name: carrierName })
    });
    const data = await res.json();
    if (res.ok) {
        notifyToast(data.message, 'success');
        if (typeof refreshHeaderNotifications === 'function') refreshHeaderNotifications();
        fetchTracking(document.getElementById('trackQueryInput').value.trim());
    }
}

async function shopConfirmOrder(orderId) {
    const res = await fetch(`/api/tracking/shop-confirm/${orderId}`, { method: 'POST' });
    const data = await res.json();
    if (res.ok) {
        notifyToast(data.message, 'success');
    } else {
        alert(data.error || 'Lỗi xác nhận đơn');
    }
    fetchTracking(document.getElementById('trackQueryInput').value.trim());
}

async function shopHandoverCarrier(orderId) {
    const codeEl = document.getElementById(`inlineTrackCode_${orderId}`);
    const carrierEl = document.getElementById(`inlineCarrier_${orderId}`);
    const res = await fetch(`/api/tracking/handover-carrier/${orderId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            estimated_hours: 24,
            tracking_code: codeEl ? codeEl.value.trim() : '',
            carrier_name: carrierEl ? carrierEl.value : 'Giao Hàng Nhanh (GHN)'
        })
    });
    const data = await res.json();
    if (res.ok) {
        showNividaXPopup(data.message, '🚚 Đã Cấp Mã Vận Đơn & Giao Vận Chuyển', '📦');
        if (typeof refreshHeaderNotifications === 'function') refreshHeaderNotifications();
    } else {
        alert(data.error || 'Lỗi bàn giao vận chuyển');
    }
    fetchTracking(document.getElementById('trackQueryInput').value.trim());
}

async function adminSetEtaOffset(orderId, targetHours) {
    const res = await fetch(`/api/tracking/admin-adjust-eta/${orderId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target_remaining_hours: targetHours })
    });
    const data = await res.json();
    if (res.ok) {
        notifyToast(data.message, targetHours < 0 ? 'warning' : 'info');
    } else {
        alert(data.error || 'Lỗi chỉnh thời gian');
    }
    fetchTracking(document.getElementById('trackQueryInput').value.trim());
}

async function investigateAndCompensateDelay(orderId) {
    const sel = document.getElementById(`delayReasonSelect_${orderId}`);
    const reason = sel ? sel.value : 'Quá tải tại trạm trung chuyển khiến đơn giao trễ hẹn';
    const res = await fetch(`/api/tracking/investigate-delay/${orderId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ delay_reason: reason, issue_compensation: true })
    });
    const data = await res.json();
    if (res.ok) {
        showNividaXPopup(data.message, '🎁 Đã Điều Tra & Tặng Voucher Ship Hỏa Tốc', '🎉');
        if (typeof setupHeaderState === 'function') setupHeaderState();
    } else {
        alert(data.error || 'Lỗi xử lý giao chậm');
    }
    fetchTracking(document.getElementById('trackQueryInput').value.trim());
}

async function confirmReceivedOrder(orderId) {
    const res = await fetch(`/api/tracking/confirm-escrow/${orderId}`, { method: 'POST' });
    const data = await res.json();
    if (res.ok) {
        showNividaXPopup(data.message, '✅ Đã Nhận Hàng Thành Công', '🎉');
    } else {
        alert(data.error || 'Không thể xác nhận');
    }
    fetchTracking(document.getElementById('trackQueryInput').value.trim());
}
