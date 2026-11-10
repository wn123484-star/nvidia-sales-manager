let allCompareProducts = [];
let benchChartInstance = null;

document.addEventListener('DOMContentLoaded', async () => {
    const res = await fetch('/api/compare/list');
    allCompareProducts = await res.json();

    const savedIds = JSON.parse(localStorage.getItem('compare_ids') || '[]');
    const selects = ['cmpSelect1', 'cmpSelect2', 'cmpSelect3'];

    selects.forEach((selId, idx) => {
        const el = document.getElementById(selId);
        el.innerHTML = `<option value="">-- Chọn sản phẩm ${idx + 1} --</option>` +
            allCompareProducts.map(p => `<option value="${p.id}">${p.name} (${formatVND(p.price)})</option>`).join('');
        if (savedIds[idx]) {
            el.value = savedIds[idx];
        } else if (allCompareProducts[idx]) {
            el.value = allCompareProducts[idx].id;
        }
    });

    renderComparison();
});

function renderComparison() {
    const ids = ['cmpSelect1', 'cmpSelect2', 'cmpSelect3']
        .map(id => document.getElementById(id).value)
        .filter(Boolean);

    const chosen = ids.map(id => allCompareProducts.find(p => String(p.id) === String(id))).filter(Boolean);
    const wrap = document.getElementById('compareTableWrapper');

    if (!chosen.length) {
        wrap.innerHTML = '<p class="text-muted small">Hãy chọn ít nhất 1 sản phẩm để so sánh.</p>';
        return;
    }

    wrap.innerHTML = `
        <table class="table table-bordered small align-middle mb-0">
            <thead>
                <tr>
                    <th>Tiêu chí</th>
                    ${chosen.map(p => `<th class="cmp-col-head text-nvidia">${p.name}</th>`).join('')}
                </tr>
            </thead>
            <tbody>
                <tr>
                    <th>Giá bán</th>
                    ${chosen.map(p => `<td class="fw-bold fs-6">${formatVND(p.price)}</td>`).join('')}
                </tr>
                <tr>
                    <th>Thương hiệu</th>
                    ${chosen.map(p => `<td>${p.brand || 'NVIDIA'}</td>`).join('')}
                </tr>
                <tr>
                    <th>Đánh giá</th>
                    ${chosen.map(p => `<td class="text-warning fw-bold">★ ${p.rating} (${p.sold_count} đã bán)</td>`).join('')}
                </tr>
                <tr>
                    <th>Thông số kỹ thuật</th>
                    ${chosen.map(p => `<td><code>${p.specs_json || '{}'}</code></td>`).join('')}
                </tr>
                <tr>
                    <th>Mua nhanh</th>
                    ${chosen.map(p => `<td><button class="btn btn-nvidia btn-sm w-100 nv-btn" onclick='addToCartGlobal(${JSON.stringify(p)}); alert("Đã thêm vào giỏ!");'><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-cart"></use></svg> Thêm vào giỏ</button></td>`).join('')}
                </tr>
            </tbody>
        </table>
    `;

    const datasets = chosen.map((p, idx) => {
        let specs = {};
        try { specs = JSON.parse(p.specs_json || '{}'); } catch {}
        const colors = ['#76b900', '#0dcaf0', '#f97316'];
        return {
            label: p.name.substring(0, 22),
            data: [
                specs.FPS_Cyberpunk || Math.round(p.price / 500000),
                specs.FPS_Wukong || Math.round(p.price / 550000),
                specs.FPS_Valorant || Math.round(p.price / 120000)
            ],
            backgroundColor: colors[idx % colors.length]
        };
    });

    if (benchChartInstance) benchChartInstance.destroy();
    benchChartInstance = new Chart(document.getElementById('benchmarkChart'), {
        type: 'bar',
        data: {
            labels: ['Cyberpunk 2077 (2K)', 'Black Myth: Wukong', 'Valorant (FHD)'],
            datasets
        }
    });
}