let __currentTrackedOrder = null;

async function lookupOrder(e) {
    if (e && e.preventDefault) e.preventDefault();
    const input = document.getElementById('tcCodeInput');
    let rawCode = (input ? input.value : '').trim() || '1';
    const cleanNumeric = rawCode.replace(/^(NVX-|NVD-ORD-|NVD-2611-|NVD-|ORD-|SPXVN026)/i, '').replace(/B$/i, '');
    const queryCode = cleanNumeric && !isNaN(Number(cleanNumeric)) ? String(Number(cleanNumeric)) : rawCode;
    try {
        const res = await fetch(`/api/tracking/lookup?order_code=${encodeURIComponent(queryCode)}`);
        const data = await res.json();
        __currentTrackedOrder = data.order || data;
        renderOrderTrackingResult(__currentTrackedOrder);
    } catch (err) {}
}

function renderOrderTrackingResult(order) {
    const box = document.getElementById('trackingResultsContainer');
    if (!box || !order) return;
    box.classList.remove('d-none');
    const oid = order.id || order.order_id || 1;
    const rawTrack = String(order.tracking_code || '');
    const trackCode = (!rawTrack || rawTrack.startsWith('SPX')) ? `NVX-${String(oid).padStart(4, '0')}` : rawTrack;
    const isLate = Boolean(order.is_late_sla || order.status === 'delayed');
    const uniqueUrl = `/services/seller/order-detail.html?id=${encodeURIComponent(oid)}`;

    box.innerHTML = `
        <div class="card border-0 shadow-sm rounded-4 p-4 mt-2">
            <div class="d-flex flex-wrap justify-content-between align-items-center border-bottom pb-3 mb-3 gap-2">
                <div>
                    <span class="badge bg-nvidia me-2">MÃ ĐƠN: #NVD-${oid}</span>
                    <span class="badge bg-dark border border-secondary font-monospace me-2">VẬN ĐƠN: ${trackCode}</span>
                    <strong class="fs-5">Trạng thái: ${(order.status || 'shipping').toUpperCase()}</strong>
                </div>
                <span class="badge ${isLate ? 'bg-danger' : 'bg-success'} p-2">
                    ${isLate ? '⚠️ Giao trễ SLA - Đã tự động tặng Voucher HOATOC50K' : '✅ Đúng cam kết giao hàng NVIDIA XPRESS'}
                </span>
            </div>
            <div class="row g-3 mb-3 small">
                <div class="col-md-6">
                    <div class="nv-adaptive-card p-3 h-100">
                        <div class="fw-bold text-nvidia mb-1">📍 BÊN GỬI (KHO GIAN HÀNG NVIDIA)</div>
                        <div><strong>Nvidia Flagship Official Store</strong></div>
                        <div class="text-muted">Kho Trung Tâm Nvidia Partner, Quận Long Biên, Hà Nội</div>
                    </div>
                </div>
                <div class="col-md-6">
                    <div class="nv-adaptive-card p-3 h-100">
                        <div class="fw-bold text-info mb-1">👤 BÊN NHẬN (ĐỊA CHỈ KHÁCH HÀNG)</div>
                        <div><strong>${order.customer_name || 'Khách hàng'}</strong> (${order.phone || '0988.xxx.xxx'})</div>
                        <div class="text-muted">${order.shipping_address || 'Hà Nội'}</div>
                    </div>
                </div>
            </div>
            <div class="d-flex flex-wrap gap-2">
                <a href="${uniqueUrl}" target="_blank" class="btn btn-nvidia fw-bold btn-sm">🧾 Mở Phiếu Vận Đơn NVIDIA XPRESS (URL Riêng)</a>
                <button type="button" class="btn btn-outline-success btn-sm" onclick="confirmOrderReceived('${oid}')">✅ Xác Nhận Đã Nhận Hàng</button>
                <a href="/services/order_tracking/shipper.html" class="btn btn-outline-secondary btn-sm">🚚 Cổng Shipper</a>
            </div>
        </div>
    `;
}

async function confirmOrderReceived(orderCode) {
    try {
        await fetch(`/api/tracking/lookup?order_code=${encodeURIComponent(orderCode)}&action=confirm_received`);
        if (typeof notifyToast === 'function') {
            notifyToast('🎉 Đã xác nhận nhận hàng thành công & giải ngân Escrow cho Shop!', 'success');
        }
        lookupOrder();
    } catch (e) {}
}

document.addEventListener('DOMContentLoaded', () => {
    const params = new URLSearchParams(window.location.search);
    const code = params.get('code') || params.get('order_code') || params.get('id') || '1';
    const inp = document.getElementById('tcCodeInput');
    if (inp) inp.value = code;
    lookupOrder();
});
