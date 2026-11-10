document.addEventListener('DOMContentLoaded', () => {
    fetchTracking('');
});

function searchTracking(e) {
    e.preventDefault();
    fetchTracking(document.getElementById('trackQueryInput').value.trim());
}

async function fetchTracking(q) {
    const res = await fetch(`/api/tracking/lookup?q=${encodeURIComponent(q)}`);
    const data = await res.json();
    const box = document.getElementById('trackingResultsContainer');

    if (!data.orders || !data.orders.length) {
        box.innerHTML = '<div class="bg-surface border p-4 text-center text-muted">Chưa có đơn hàng nào khớp tra cứu.</div>';
        return;
    }

    box.innerHTML = data.orders.map(o => {
        const st = o.status || 'confirmed';
        const escrow = o.escrow_status || 'holding';
        return `
            <div class="bg-surface border p-3 shadow-sm">
                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 border-bottom pb-2">
                    <div>
                        <strong class="fs-5 text-nvidia">Đơn hàng #${o.id}</strong>
                        <span class="ms-2 small text-muted">Người nhận: ${o.customer_name} (${o.phone})</span>
                    </div>
                    <div class="d-flex gap-2 align-items-center">
                        <span class="badge ${escrow === 'released' ? 'bg-success' : 'bg-warning text-dark'}">
                            Dòng tiền Escrow: ${escrow === 'released' ? 'ĐÃ GIẢI NGÂN CHO SHOP' : 'ĐANG TẠM GIỮ AN TOÀN (ĐIỀU 13)'}
                        </span>
                        <span class="badge bg-info text-dark">${st.toUpperCase()}</span>
                    </div>
                </div>

                <div class="timeline-steps">
                    <div class="timeline-step done">1. Đã xác nhận & Tạm giữ tiền Escrow</div>
                    <div class="timeline-step ${['confirmed','shipping','completed'].includes(st) ? 'done' : ''}">2. Shop đóng gói (Camera niêm phong)</div>
                    <div class="timeline-step ${['shipping','completed'].includes(st) ? 'done' : ''}">3. Đang vận chuyển (GtelPost)</div>
                    <div class="timeline-step ${st === 'completed' ? 'done' : ''}">4. Đồng kiểm & Giải ngân</div>
                </div>

                <div class="small mb-2">
                    <strong>Sản phẩm & Bảo hành Điện tử (36 tháng):</strong>
                    <ul class="mb-2 mt-1">
                        ${(o.items || []).map(it => `<li>${it.product_name} (x${it.quantity}) - <strong>${formatVND(it.unit_price)}</strong> | Mã Bảo Hành: <code>NV-SN-${o.id}0${it.product_id}</code> (Hạn: 36 tháng)</li>`).join('')}
                    </ul>
                </div>

                <div class="d-flex justify-content-between align-items-center pt-2 border-top">
                    <span class="fw-bold">Tổng thanh toán: <strong class="text-nvidia">${formatVND(o.total_amount)}</strong></span>
                    <div class="d-flex flex-wrap gap-2">
                        ${escrow !== 'released' ? `<button class="btn btn-nvidia btn-sm nv-btn" onclick="confirmReceivedEscrow(${o.id})"><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-check"></use></svg> Đã Nhận Hàng & Mở Khóa Tiền Cho Shop</button>` : ''}
                        <a href="/services/settings/settings.html#disputeCreateCard" class="btn btn-outline-danger btn-sm nv-btn"><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-shield"></use></svg> Khiếu Nại / Đóng Băng Tiền</a>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

async function confirmReceivedEscrow(orderId) {
    const res = await fetch(`/api/tracking/confirm-escrow/${orderId}`, { method: 'POST' });
    const data = await res.json();
    alert(data.message || data.error);
    fetchTracking(document.getElementById('trackQueryInput').value.trim());
}