const slotDefinitions = [
    { key: 'gpu', label: '1. Card Đồ Họa (GPU)' },
    { key: 'cpu', label: '2. Vi Xử Lý (CPU)' },
    { key: 'mainboard', label: '3. Bo Mạch Chủ (Mainboard)' },
    { key: 'ram', label: '4. Bộ Nhớ Trong (RAM)' },
    { key: 'psu', label: '5. Nguồn Máy Tính (PSU)' },
    { key: 'keyboard', label: '6. Bàn Phím' },
    { key: 'mouse', label: '7. Chuột Máy Tính' },
    { key: 'headphones', label: '8. Tai Nghe' }
];
let partsCatalog = {};
let selectedBuild = {};

window.formatVND = function(val) {
    return Number(val || 0).toLocaleString('vi-VN') + ' Xu';
};

document.addEventListener('DOMContentLoaded', async () => {
    const res = await fetch('/api/pc-builder/parts');
    partsCatalog = await res.json();
    renderSlots();
});

function renderSlots() {
    const container = document.getElementById('pcSlotsContainer');
    container.innerHTML = slotDefinitions.map(slot => {
        const options = partsCatalog[slot.key] || [];
        const chosen = selectedBuild[slot.key];
        return `
            <div class="pc-slot-row border rounded p-2 mb-2 d-flex flex-wrap justify-content-between align-items-center gap-2">
                <div class="fw-bold small" style="min-width: 190px;">${slot.label}</div>
                <select class="form-select form-select-sm flex-fill" onchange="selectSlotPart('${slot.key}', this.value)">
                    <option value="">-- Chọn ${slot.label} --</option>
                    ${options.map(p => `<option value="${p.id}" ${chosen && chosen.id === p.id ? 'selected' : ''}>${p.name} - ${formatVND(p.price)}</option>`).join('')}
                </select>
            </div>
        `;
    }).join('');
    updateTotalCost();
}

function selectSlotPart(slotKey, prodId) {
    if (!prodId) {
        delete selectedBuild[slotKey];
    } else {
        const found = (partsCatalog[slotKey] || []).find(p => String(p.id) === String(prodId));
        if (found) selectedBuild[slotKey] = found;
    }
    updateTotalCost();
}

function updateTotalCost() {
    const total = Object.values(selectedBuild).reduce((sum, p) => sum + Number(p.price || 0), 0);
    document.getElementById('buildTotalAmount').textContent = formatVND(total);
}

async function runAiCompatibilityCheck() {
    const parts = Object.values(selectedBuild);
    if (!parts.length) return alert('Hãy chọn ít nhất 1 linh kiện!');
    const box = document.getElementById('aiBuildResultBox');
    box.textContent = '🤖 Hệ thống AI đang tính toán công suất nguồn và kiểm tra nghẽn cổ chai...';
    const res = await fetch('/api/pc-builder/ai-check', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ parts })
    });
    const data = await res.json();
    box.textContent = data.analysis || data.error;
}

function addAllBuildToCart() {
    const parts = Object.values(selectedBuild);
    if (!parts.length) return alert('Chưa chọn linh kiện nào!');
    parts.forEach(p => addToCartGlobal(p));
    alert(`Đã thêm ${parts.length} linh kiện vào Giỏ hàng!`);
    window.location.href = '/services/cart_checkout/cart.html';
}

function exportBuildQuote() {
    const parts = Object.values(selectedBuild);
    if (!parts.length) return alert('Chưa chọn linh kiện nào!');
    const lines = parts.map((p, i) => `${i + 1}. [${p.category.toUpperCase()}] ${p.name}: ${formatVND(p.price)}`);
    const total = parts.reduce((s, p) => s + Number(p.price), 0);
    const content = `BẢNG BÁO GIÁ CẤU HÌNH PC - NIVIDAX\n----------------------------------------\n${lines.join('\n')}\n----------------------------------------\nTỔNG CỘNG: ${formatVND(total)}`;
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'Bao_Gia_PC_Nivida.txt';
    a.click();
}
