let allDisputes = [];
let allPlatformEvents = [];
let selectedDisputeId = null;
let chartStatusInstance = null;
let chartShopTierInstance = null;
let chartBehaviorInstance = null;
let chartRoleInstance = null;

window.formatVND = function(val) {
    return Number(val || 0).toLocaleString('vi-VN') + ' Xu';
};

document.addEventListener('DOMContentLoaded', () => {
    loadOverviewAndConfig();
    loadDisputesList();
    loadPlatformEventsAdmin();

    document.getElementById('disputeChatForm')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (!selectedDisputeId) return;
        const role = document.getElementById('chatSenderRole').value;
        const roleNames = { admin: 'Trọng tài Admin', buyer: 'Khách mua', seller: 'Chủ Shop', shipper: 'ĐV Vận chuyển' };
        const msg = document.getElementById('chatMsgInput').value.trim();
        if (!msg) return;
        await fetch(`/api/admin-dispute/disputes/${selectedDisputeId}/message`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ sender_role: role, sender_name: roleNames[role], message: msg })
        });
        document.getElementById('chatMsgInput').value = '';
        await loadDisputesList(selectedDisputeId);
    });

    document.getElementById('adminEventEditorForm')?.addEventListener('submit', submitSingleEventForm);
});

function switchAdminTab(tabId, btn) {
    document.querySelectorAll('.admin-tab-section').forEach(s => s.classList.add('d-none'));
    document.getElementById(tabId)?.classList.remove('d-none');
    if (tabId === 'tab-analytics' || tabId === 'tab-workflows') {
        loadOverviewAndConfig();
    } else if (tabId === 'tab-events') {
        loadPlatformEventsAdmin();
    }
}

function toggleConfigModal(id, show) {
    document.getElementById(id)?.classList.toggle('d-none', !show);
}

async function loadPlatformEventsAdmin() {
    try {
        const res = await fetch('/api/settings/events');
        if (!res.ok) return;
        const data = await res.json();
        allPlatformEvents = data.events || [];
        renderAdminEventsCards(allPlatformEvents);
        const evTextarea = document.getElementById('adminEventsJsonTextarea');
        if (evTextarea && !evTextarea.value.trim()) {
            evTextarea.value = JSON.stringify({ events: allPlatformEvents }, null, 2);
        }
    } catch {}
}

function renderAdminEventsCards(events) {
    const box = document.getElementById('adminEventsCardsContainer');
    if (!box) return;
    if (!events.length) {
        box.innerHTML = '<div class="col-12 text-muted small">Chưa có sự kiện nào.</div>';
        return;
    }
    box.innerHTML = events.map(ev => {
        const active = Number(ev.is_active || 0) === 1;
        const color = ev.theme_color || 'rgb(118, 185, 0)';
        return `
            <div class="col-md-4">
                <div class="p-3 border rounded-3 h-100 d-flex flex-column justify-content-between"
                     style="border-left: 5px solid ${color} !important; background: ${active ? 'rgba(118,185,0,0.08)' : 'var(--bg-surface)'};">
                    <div>
                        <div class="d-flex justify-content-between align-items-center mb-2">
                            <span class="badge" style="background:${color}; color:rgb(255,255,255);">SỰ KIỆN ${ev.date_label}</span>
                            <span class="badge ${active ? 'bg-success' : 'bg-secondary'}">${active ? '● ĐANG BẬT HIỂN THỊ' : '○ ĐANG TẮT'}</span>
                        </div>
                        <h6 class="fw-bold mb-1">${ev.title}</h6>
                        <div class="small text-muted mb-1">🗓 Lịch: <strong>${ev.start_date || '--'}</strong> đến <strong>${ev.end_date || '--'}</strong></div>
                        <div class="small text-muted mb-1">🪙 Quỹ: <strong class="text-nvidia">${formatVND(ev.budget_xu)}</strong> | Nhân thưởng: <strong>x${ev.bonus_multiplier}</strong></div>
                        <div class="small text-muted mb-2">🎟 Voucher: <code>${ev.voucher_code}</code> (-${formatVND(ev.voucher_discount)})</div>
                        <p class="small text-secondary mb-3">${ev.banner_slogan || ''}</p>
                    </div>
                    <div class="d-flex gap-2">
                        <button type="button" class="btn btn-sm ${active ? 'btn-danger' : 'btn-nvidia'} flex-fill fw-bold"
                                onclick="togglePlatformEventStatus('${ev.event_code}', ${active ? 'false' : 'true'})">
                            ${active ? '⏹ Tắt Sự Kiện Này' : '▶ Bật Sự Kiện Này'}
                        </button>
                        <button type="button" class="btn btn-sm btn-outline-info" onclick="prefillEventEditor('${ev.event_code}')">
                            ✏️ Sửa Lịch &amp; Tham Số
                        </button>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

async function togglePlatformEventStatus(eventCode, newActiveState) {
    const res = await fetch('/api/settings/admin/events/toggle', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ event_code: eventCode, is_active: newActiveState })
    });
    const data = await res.json();
    if (res.ok) {
        allPlatformEvents = data.events || [];
        renderAdminEventsCards(allPlatformEvents);
        document.getElementById('adminEventsJsonTextarea').value = JSON.stringify({ events: allPlatformEvents }, null, 2);
        showNividaXPopup(data.message, '🎉 Cập Nhật Trạng Thái Sự Kiện', '✨');
    } else {
        alert(data.error || 'Lỗi bật/tắt sự kiện');
    }
}

function prefillEventEditor(eventCode) {
    const ev = allPlatformEvents.find(x => x.event_code === eventCode);
    if (!ev) return;
    document.getElementById('evCode').value = ev.event_code || '';
    document.getElementById('evDateLabel').value = ev.date_label || '';
    document.getElementById('evTitle').value = ev.title || '';
    document.getElementById('evStartDate').value = ev.start_date || '';
    document.getElementById('evEndDate').value = ev.end_date || '';
    document.getElementById('evMultiplier').value = ev.bonus_multiplier || 1.5;
    document.getElementById('evBudgetXu').value = ev.budget_xu || 10000000000;
    document.getElementById('evVoucherCode').value = ev.voucher_code || '';
    document.getElementById('evVoucherDiscount').value = ev.voucher_discount || 40000;
    document.getElementById('evSlogan').value = ev.banner_slogan || '';
    document.getElementById('evIsActive').checked = Number(ev.is_active || 0) === 1;
    document.getElementById('evThemeColor').value = ev.theme_color || 'rgb(118, 185, 0)';
}

async function submitSingleEventForm(e) {
    e.preventDefault();
    const payload = {
        event_code: document.getElementById('evCode').value.trim(),
        date_label: document.getElementById('evDateLabel').value.trim(),
        theme_color: document.getElementById('evThemeColor').value.trim(),
        title: document.getElementById('evTitle').value.trim(),
        start_date: document.getElementById('evStartDate').value,
        end_date: document.getElementById('evEndDate').value,
        bonus_multiplier: Number(document.getElementById('evMultiplier').value || 1.5),
        budget_xu: Number(document.getElementById('evBudgetXu').value || 10000000000),
        voucher_code: document.getElementById('evVoucherCode').value.trim(),
        voucher_discount: Number(document.getElementById('evVoucherDiscount').value || 40000),
        banner_slogan: document.getElementById('evSlogan').value.trim(),
        is_active: document.getElementById('evIsActive').checked
    };
    const res = await fetch('/api/settings/admin/events/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (res.ok) {
        allPlatformEvents = data.events || [];
        renderAdminEventsCards(allPlatformEvents);
        document.getElementById('adminEventsJsonTextarea').value = JSON.stringify({ events: allPlatformEvents }, null, 2);
        showNividaXPopup(data.message, '🗓 Đã Lưu Lịch & Tham Số Sự Kiện', '🎉');
    } else {
        alert(data.error || 'Lỗi lưu sự kiện');
    }
}

async function submitAdminEventsJson() {
    const raw = document.getElementById('adminEventsJsonTextarea').value.trim();
    const statusEl = document.getElementById('adminEventsSeedStatus');
    let parsed;
    try {
        parsed = JSON.parse(raw);
    } catch {
        statusEl.className = 'small fw-bold mt-2 text-danger';
        statusEl.textContent = 'Lỗi cú pháp JSON sự kiện!';
        return;
    }
    const events = Array.isArray(parsed) ? parsed : (parsed.events || []);
    const res = await fetch('/api/settings/admin/seed-events-json', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ events })
    });
    const data = await res.json();
    if (res.ok) {
        allPlatformEvents = data.events || [];
        renderAdminEventsCards(allPlatformEvents);
        statusEl.className = 'small fw-bold mt-2 text-nvidia';
        statusEl.textContent = data.message;
        showNividaXPopup(data.message, '🎉 Nạp JSON Sự Kiện Thành Công', '✨');
    } else {
        statusEl.className = 'small fw-bold mt-2 text-danger';
        statusEl.textContent = data.error || 'Lỗi nạp JSON sự kiện';
    }
}

async function loadServerDiskJson(fileKey, targetTextareaId) {
    try {
        const res = await fetch(`/api/settings/json-file/${fileKey}`);
        const data = await res.json();
        if (!res.ok) {
            alert(data.error || 'Không đọc được file JSON');
            return;
        }
        document.getElementById(targetTextareaId).value = JSON.stringify(data.data, null, 2);
        notifyToast(`Đã đọc tệp ${data.filename} lên khung soạn thảo!`, 'info');
    } catch {
        alert('Lỗi kết nối khi đọc tệp JSON từ máy chủ.');
    }
}

async function loadOverviewAndConfig() {
    const res = await fetch('/api/admin-dispute/overview');
    const data = await res.json();

    document.getElementById('ovTotalRevenue').textContent = formatVND(data.total_revenue);
    document.getElementById('ovTotalGmvSub').textContent = `GMV gốc: ${formatVND(data.total_gmv)}`;
    document.getElementById('ovTotalOrders').textContent = `${data.total_orders} đơn`;
    document.getElementById('ovEscrowBreakdownSub').textContent = `Giữ: ${data.escrow_holding_count} | Giải ngân: ${data.escrow_released_count} | Hoàn: ${data.escrow_refunded_count}`;
    document.getElementById('ovXuUsedTotal').textContent = `Trừ Ví: ${formatVND(data.total_xu_used)}`;
    document.getElementById('ovVoucherDiscountSub').textContent = `Voucher: ${formatVND(data.total_voucher_discount)} (${data.total_claimed_vouchers} mã đã lưu)`;
    document.getElementById('ovTotalProducts').textContent = `${data.total_products} mặt hàng`;
    document.getElementById('ovStockAndSoldSub').textContent = `Tồn kho: ${data.total_stock} | Đã bán: ${data.total_sold_units}`;
    document.getElementById('ovTotalUsers').textContent = `${data.total_users} tài khoản`;
    document.getElementById('ovWalletCirculationSub').textContent = `Xu lưu hành: ${formatVND(data.total_xu_in_wallets)}`;

    const totalDisp = (data.disputes_by_status || []).reduce((s, x) => s + x.cnt, 0);
    document.getElementById('ovTotalDisputes').textContent = `${totalDisp} hồ sơ`;

    const cfg = data.ai_settings || {};
    const killActive = Number(cfg.kill_switch || 0) === 1;
    const statusEl = document.getElementById('ovAiStatus');
    statusEl.textContent = killActive ? 'AI: Đang Khóa (Kill-Switch)' : 'AI: Đang Hoạt Động';
    statusEl.className = killActive ? 'small fw-bold text-danger' : 'small fw-bold text-nvidia';

    document.getElementById('aiKillSwitchToggle').checked = killActive;
    document.getElementById('cfgModelName').value = cfg.model_name || 'llama-3.3-70b-versatile';
    document.getElementById('cfgSystemPrompt').value = cfg.system_prompt || '';
    document.getElementById('modalKeyMain').value = cfg.key_main || '';
    document.getElementById('modalKeyBackup1').value = cfg.key_backup1 || '';
    document.getElementById('modalKeyBackup2').value = cfg.key_backup2 || '';

    renderVoucherAndTreeIntelligence(data);
    renderAdminTables(data);
    renderAdminCharts(data);
    renderOversightLogs(data.ai_logs || []);
    renderSopWorkflows(data.workflows || []);
}

function renderVoucherAndTreeIntelligence(data) {
    const forecastBox = document.getElementById('adminTrendForecastContainer');
    if (forecastBox) {
        const trends = (data.trend_forecast || []).slice(0, 3);
        if (!trends.length) {
            forecastBox.innerHTML = '<div class="col-12 text-muted small">Chưa có dữ liệu dự báo.</div>';
        } else {
            forecastBox.innerHTML = trends.map((t, idx) => `
                <div class="col-md-4">
                    <div class="p-3 border rounded-3 h-100" style="background: rgba(118,185,0,0.06); border-left: 4px solid rgb(118, 185, 0) !important;">
                        <div class="d-flex justify-content-between align-items-center mb-1">
                            <span class="badge ${t.badge_class}">TOP ${idx + 1}: ${t.demand_level}</span>
                            <strong class="text-nvidia small">Điểm xu hướng: ${t.total_trend_score}</strong>
                        </div>
                        <h6 class="fw-bold mb-1">${t.category_label}</h6>
                        <div class="small text-warning mb-1">
                            🎟 Điểm Voucher: <strong>${t.voucher_points}</strong> | 🌱 Điểm Trồng cây: <strong>${t.tree_points}</strong> | 🛒 Đã bán: <strong>${t.sold_units}</strong>
                        </div>
                        <p class="small text-muted mb-0">${t.prediction_summary}</p>
                    </div>
                </div>
            `).join('');
        }
    }

    const vBody = document.getElementById('adminVoucherAnalyticsBody');
    if (vBody) {
        const vList = data.voucher_analytics || [];
        if (!vList.length) {
            vBody.innerHTML = '<tr><td colspan="6" class="text-center text-muted">Chưa có mã Voucher nào.</td></tr>';
        } else {
            vBody.innerHTML = vList.map(v => `
                <tr>
                    <td><span class="badge bg-nvidia">${v.code}</span></td>
                    <td class="small fw-semibold">${v.category_label}</td>
                    <td class="text-warning fw-bold">-${formatVND(v.discount_value)}</td>
                    <td>
                        <strong>${v.used_count} / ${v.total_limit}</strong>
                        <div class="progress mt-1" style="height:5px;">
                            <div class="progress-bar bg-nvidia" style="width:${v.usage_rate_pct}%;"></div>
                        </div>
                    </td>
                    <td><span class="badge bg-info text-dark">${v.wallet_holders} Ví đã lưu</span></td>
                    <td><strong class="text-nvidia">${v.orders_applied} đơn</strong></td>
                </tr>
            `).join('');
        }
    }

    const tBody = document.getElementById('adminTreeAnalyticsBody');
    if (tBody) {
        const tList = data.tree_analytics || [];
        if (!tList.length) {
            tBody.innerHTML = '<tr><td colspan="6" class="text-center text-muted">Chưa có dữ liệu trồng cây.</td></tr>';
        } else {
            tBody.innerHTML = tList.map(t => `
                <tr>
                    <td class="fw-bold">${t.emoji} ${t.name}</td>
                    <td>${t.seed_price === 0 ? '<span class="badge bg-success">0 Xu (Miễn phí)</span>' : formatVND(t.seed_price)}</td>
                    <td><code>${t.voucher_code}</code> (-${formatVND(t.voucher_discount)})</td>
                    <td>
                        <span class="badge bg-warning text-dark">${t.active_plots} ô đang trồng</span>
                        <small class="text-muted d-block">Kho hạt: ${t.seed_stock}</small>
                    </td>
                    <td>
                        <strong>Gieo: ${t.planted_count}</strong> | <span class="text-nvidia fw-bold">Thu: ${t.harvested_count}</span>
                    </td>
                    <td class="small fw-semibold text-info">${t.category_label}</td>
                </tr>
            `).join('');
        }
    }
}

function renderAdminTables(data) {
    const catBody = document.getElementById('adminCategoryMetricsBody');
    if (catBody) {
        const list = data.category_metrics || [];
        if (!list.length) {
            catBody.innerHTML = '<tr><td colspan="6" class="text-center text-muted">Chưa có sản phẩm nào. Hãy sang Tab 2 để nạp JSON thủ công!</td></tr>';
        } else {
            catBody.innerHTML = list.map(c => `
                <tr>
                    <td class="fw-bold text-uppercase">${c.category}</td>
                    <td>${c.product_count}</td>
                    <td>${c.stock_sum}</td>
                    <td class="text-nvidia fw-bold">${c.sold_sum}</td>
                    <td>${formatVND(c.avg_price)}</td>
                    <td><span class="badge bg-info text-dark">${c.behavior_signals} tín hiệu</span></td>
                </tr>
            `).join('');
        }
    }

    const storeBody = document.getElementById('adminStoresMetricsBody');
    if (storeBody) {
        const stores = data.stores_metrics || [];
        if (!stores.length) {
            storeBody.innerHTML = '<tr><td colspan="6" class="text-center text-muted">Chưa có gian hàng nào.</td></tr>';
        } else {
            storeBody.innerHTML = stores.map(s => {
                const tier = (s.shop_tier || 'normal').toLowerCase();
                const tierBadge = tier === 'mall'
                    ? '<span class="badge bg-danger">SHOP MALL</span>'
                    : (tier === 'favorite' ? '<span class="badge bg-warning text-dark">YÊU THÍCH</span>' : '<span class="badge bg-secondary">SHOP THƯỜNG</span>');
                const tick = Number(s.verified_tick || 0) === 1
                    ? '<span class="badge bg-info text-dark">✔ Có</span>'
                    : '<span class="text-muted">Không</span>';
                return `
                    <tr>
                        <td>ID-${s.id}</td>
                        <td><a href="/services/seller/store.html?seller_id=${s.id}" class="text-decoration-none"><strong style="color:${s.shop_theme_color || 'rgb(118,185,0)'};">🏪 ${s.company_name || s.full_name}</strong></a></td>
                        <td><code>${s.email || ''}</code></td>
                        <td>${tierBadge}</td>
                        <td>${tick}</td>
                        <td><strong>${s.product_count} SP</strong> / Đã bán ${s.total_sold}</td>
                    </tr>
                `;
            }).join('');
        }
    }
}

function renderSopWorkflows(workflows) {
    const box = document.getElementById('sopWorkflowsContainer');
    if (!box) return;
    box.innerHTML = workflows.map(w => `
        <div class="col-md-6">
            <div class="p-3 border rounded h-100" style="background: rgba(118,185,0,0.05); border-left: 4px solid rgb(118,185,0) !important;">
                <div class="d-flex justify-content-between align-items-center mb-2">
                    <span class="badge bg-warning text-dark fw-bold">${w.workflow_code}</span>
                    <span class="badge bg-dark">Cam kết xử lý: ${w.sla_hours} giờ</span>
                </div>
                <h6 class="fw-bold text-nvidia mb-2">${w.title}</h6>
                <div class="small mb-2"><strong>1. Dấu hiệu kích hoạt:</strong> ${w.trigger_condition}</div>
                <div class="small mb-2"><strong>2. Cơ chế đóng băng/giải ngân Escrow:</strong> <span class="text-info">${w.escrow_rule}</span></div>
                <div class="small mb-2"><strong>3. Các bước xử lý chuẩn:</strong> ${w.resolution_steps}</div>
                <div class="small text-muted border-top pt-2"><strong>Căn cứ Điều khoản &amp; Đạo đức AI:</strong> ${w.legal_ref}</div>
            </div>
        </div>
    `).join('');
}

function renderAdminCharts(data) {
    const vList = data.voucher_analytics || [];
    const vLabels = vList.map(v => v.code);
    const vValues = vList.map(v => Math.max(Number(v.wallet_holders || 0), Number(v.used_count || 0)));

    const tList = data.tree_analytics || [];
    const tLabels = tList.map(t => t.voucher_code);
    const tValues = tList.map(t => Number(t.planted_count || 0) + Number(t.active_plots || 0) + Number(t.harvested_count || 0));

    const behLabels = (data.behavior_by_action || []).map(x => x.action_type);
    const behValues = (data.behavior_by_action || []).map(x => x.cnt);

    const rlLabels = (data.users_by_role || []).map(x => x.role.toUpperCase());
    const rlValues = (data.users_by_role || []).map(x => x.cnt);

    if (chartStatusInstance) chartStatusInstance.destroy();
    chartStatusInstance = new Chart(document.getElementById('disputeStatusChart'), {
        type: 'bar',
        data: {
            labels: vLabels.length ? vLabels : ['Chưa có'],
            datasets: [{
                label: 'Số lượt nhận Voucher',
                data: vValues.length ? vValues : [0],
                backgroundColor: ['rgb(118, 185, 0)', 'rgb(14, 165, 233)', 'rgb(245, 158, 11)', 'rgb(236, 72, 153)', 'rgb(139, 92, 246)']
            }]
        }
    });

    if (chartShopTierInstance) chartShopTierInstance.destroy();
    chartShopTierInstance = new Chart(document.getElementById('shopTierChart'), {
        type: 'doughnut',
        data: {
            labels: tLabels.length ? tLabels : ['Chưa trồng'],
            datasets: [{
                data: tValues.length ? tValues : [1],
                backgroundColor: ['rgb(16, 185, 129)', 'rgb(236, 72, 153)', 'rgb(245, 158, 11)', 'rgb(118, 185, 0)']
            }]
        }
    });

    if (chartBehaviorInstance) chartBehaviorInstance.destroy();
    chartBehaviorInstance = new Chart(document.getElementById('behaviorActionChart'), {
        type: 'bar',
        data: {
            labels: behLabels.length ? behLabels : ['Chưa có log'],
            datasets: [{ label: 'Lượt thực tế', data: behValues.length ? behValues : [0], backgroundColor: 'rgb(14, 165, 233)' }]
        }
    });

    if (chartRoleInstance) chartRoleInstance.destroy();
    chartRoleInstance = new Chart(document.getElementById('userRoleChart'), {
        type: 'doughnut',
        data: {
            labels: rlLabels.length ? rlLabels : ['USER'],
            datasets: [{ data: rlValues.length ? rlValues : [0], backgroundColor: ['rgb(118, 185, 0)', 'rgb(14, 165, 233)', 'rgb(220, 38, 38)'] }]
        }
    });
}

function loadJsonFileIntoTextarea(event, textareaId) {
    const file = event.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
        document.getElementById(textareaId).value = e.target.result;
    };
    reader.readAsText(file, 'UTF-8');
}

async function submitAdminShopsJson() {
    const raw = document.getElementById('adminShopsJsonTextarea').value.trim();
    const statusEl = document.getElementById('adminShopsSeedStatus');
    let parsed;
    try {
        parsed = JSON.parse(raw);
    } catch {
        statusEl.className = 'small fw-bold mt-2 text-danger';
        statusEl.textContent = 'Lỗi cú pháp JSON! Vui lòng bấm đọc file hoặc kiểm tra lại.';
        return;
    }
    const u = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const shops = Array.isArray(parsed) ? parsed : (parsed.shops || []);
    const res = await fetch('/api/settings/admin/seed-shops-json', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: u ? u.id : null, shops })
    });
    const data = await res.json();
    if (res.ok) {
        statusEl.className = 'small fw-bold mt-2 text-nvidia';
        statusEl.textContent = data.message;
        showNividaXPopup(data.message, '🏪 Nạp JSON Gian Hàng Thành Công', '🎉');
        loadOverviewAndConfig();
    } else {
        statusEl.className = 'small fw-bold mt-2 text-danger';
        statusEl.textContent = data.error || 'Nạp JSON thất bại';
    }
}

async function submitAdminProductsJson() {
    const raw = document.getElementById('adminProductsJsonTextarea').value.trim();
    const statusEl = document.getElementById('adminProductsSeedStatus');
    let parsed;
    try {
        parsed = JSON.parse(raw);
    } catch {
        statusEl.className = 'small fw-bold mt-2 text-danger';
        statusEl.textContent = 'Lỗi cú pháp JSON! Vui lòng bấm đọc file hoặc kiểm tra lại.';
        return;
    }
    const u = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const products = Array.isArray(parsed) ? parsed : (parsed.products || []);
    const clearExisting = document.getElementById('adminClearOldProductsCheck').checked;
    const res = await fetch('/api/settings/admin/seed-json', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: u ? u.id : null, clear_existing: clearExisting, products })
    });
    const data = await res.json();
    if (res.ok) {
        statusEl.className = 'small fw-bold mt-2 text-nvidia';
        statusEl.textContent = data.message;
        showNividaXPopup(data.message, '📦 Nạp JSON Sản Phẩm Thành Công', '🎉');
        loadOverviewAndConfig();
    } else {
        statusEl.className = 'small fw-bold mt-2 text-danger';
        statusEl.textContent = data.error || 'Nạp JSON thất bại';
    }
}

function renderOversightLogs(logs) {
    const tbody = document.getElementById('aiOversightLogsBody');
    if (!logs.length) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">Chưa có nhật ký tương tác AI.</td></tr>';
        return;
    }
    tbody.innerHTML = logs.map(l => `
        <tr>
            <td class="fw-semibold">${l.user_name}</td>
            <td><span class="badge bg-secondary">${l.context_type}</span></td>
            <td>${(l.prompt_text || '').substring(0, 60)}</td>
            <td>${(l.response_text || '').substring(0, 90)}...</td>
            <td>
                <span class="badge ${l.oversight_status === 'rejected' ? 'bg-danger' : 'bg-success'}">${l.oversight_status}</span>
                <button class="btn btn-sm btn-outline-danger py-0 px-1 ms-1" onclick="markLogOversight(${l.id}, 'rejected')">Bác bỏ</button>
            </td>
        </tr>
    `).join('');
}

async function markLogOversight(id, status) {
    await fetch(`/api/admin-dispute/ai-logs/${id}/oversight`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ oversight_status: status })
    });
    loadOverviewAndConfig();
}

async function saveAiControlSettings(closeModalAfter = false) {
    const payload = {
        key_main: document.getElementById('modalKeyMain').value.trim(),
        key_backup1: document.getElementById('modalKeyBackup1').value.trim(),
        key_backup2: document.getElementById('modalKeyBackup2').value.trim(),
        model_name: document.getElementById('cfgModelName').value.trim(),
        system_prompt: document.getElementById('cfgSystemPrompt').value.trim(),
        kill_switch: document.getElementById('aiKillSwitchToggle').checked
    };
    const res = await fetch('/api/admin-dispute/ai-config', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });
    if (res.ok) {
        if (closeModalAfter) toggleConfigModal('apiKeyModal', false);
        loadOverviewAndConfig();
        alert('Đã lưu cấu hình Hệ thống AI!');
    }
}

async function loadDisputesList(keepSelectedId = null) {
    const res = await fetch('/api/admin-dispute/disputes');
    allDisputes = await res.json();
    const listEl = document.getElementById('disputeListContainer');
    if (!allDisputes.length) {
        listEl.innerHTML = '<div class="text-center text-muted small py-4">Chưa có vụ tranh chấp nào. Hãy bấm "+ Nạp 4 Kịch Bản Mẫu" để kiểm thử!</div>';
        return;
    }
    listEl.innerHTML = allDisputes.map(d => {
        const scoreBadge = d.ai_score !== null && d.ai_score !== undefined
            ? `<span class="badge ${d.ai_score >= 70 ? 'bg-danger' : d.ai_score >= 30 ? 'bg-warning text-dark' : 'bg-success'}">${d.ai_score}%</span>`
            : `<span class="badge bg-secondary">Chưa chấm</span>`;
        return `
            <div class="dispute-case-item ${d.id === selectedDisputeId ? 'active' : ''}" onclick="selectDisputeCase(${d.id})">
                <div class="d-flex justify-content-between align-items-center mb-1">
                    <div>
                        <input type="checkbox" class="cb-dispute-item me-1" value="${d.id}" onclick="event.stopPropagation()" checked>
                        <strong>Đơn số ${d.order_id}</strong>
                        <span class="badge bg-dark ms-1" style="font-size:0.65rem;">${d.workflow_code || 'SOP'}</span>
                    </div>
                    ${scoreBadge}
                </div>
                <div class="small fw-semibold text-truncate">${d.reason}</div>
                <div class="d-flex justify-content-between small text-muted mt-1">
                    <span>Tranh chấp: ${formatVND(d.refund_amount)}</span>
                    <span>${d.status.toUpperCase()}</span>
                </div>
            </div>
        `;
    }).join('');

    if (keepSelectedId) {
        selectDisputeCase(keepSelectedId);
    } else if (selectedDisputeId) {
        selectDisputeCase(selectedDisputeId);
    } else if (allDisputes[0]) {
        selectDisputeCase(allDisputes[0].id);
    }
}

function selectDisputeCase(id) {
    selectedDisputeId = id;
    const d = allDisputes.find(x => x.id === id);
    if (!d) return;

    document.getElementById('disputeCenterPlaceholder').classList.add('d-none');
    document.getElementById('disputeRightPlaceholder').classList.add('d-none');
    document.getElementById('disputeCenterBody').classList.remove('d-none');
    document.getElementById('disputeRightBody').classList.remove('d-none');

    document.getElementById('dStatusBadge').textContent = d.status.toUpperCase();
    document.getElementById('dWorkflowBadge').textContent = `QUY TRÌNH ÁP DỤNG: ${d.workflow_code || 'SOP_SAI_MAU'}`;
    document.getElementById('dReasonTitle').textContent = `Vụ số ${d.id} (Đơn số ${d.order_id}): ${d.reason}`;
    document.getElementById('dMetaSub').textContent = `Bên bị khiếu nại: ${d.accused_party.toUpperCase()} | Mô tả: ${d.description}`;
    document.getElementById('dRefundAmount').textContent = formatVND(d.refund_amount);
    document.getElementById('dDamageRate').textContent = `${d.damage_rate}%`;
    document.getElementById('dDelayHours').textContent = `${d.shipper_delay_hours} giờ`;
    document.getElementById('dSellerHistory').textContent = `${d.seller_Defect_history} lần`;

    document.getElementById('dBuyerEvidence').textContent = d.buyer_evidence;
    document.getElementById('dSellerResponse').textContent = d.seller_response;
    document.getElementById('dShipperLog').textContent = d.shipper_log;

    const chatBox = document.getElementById('disputeChatBox');
    chatBox.innerHTML = (d.messages || []).map(m => `
        <div class="mb-2">
            <strong class="text-nvidia">${m.sender_name}:</strong>
            <span>${m.message}</span>
        </div>
    `).join('');
    chatBox.scrollTop = chatBox.scrollHeight;

    for (let i = 1; i <= 5; i++) {
        document.getElementById(`erule${i}`)?.classList.remove('active');
    }

    if (d.ai_score !== null && d.ai_score !== undefined) {
        document.getElementById('aiDisputeScore').textContent = `${d.ai_score}%`;
        document.getElementById('aiDisputeLevelBadge').textContent = d.ai_level || 'Đã chấm';
        document.getElementById('aiDisputeLevelBadge').className = `badge ${d.ai_score >= 70 ? 'bg-danger' : d.ai_score >= 30 ? 'bg-warning text-dark' : 'bg-success'}`;
        document.getElementById('aiDisputeRationale').textContent = d.ai_rationale;
        document.getElementById('aiDisputeActionPlan').textContent = `Đề xuất Phán quyết: ${d.ai_action_plan}`;
        try {
            const rules = JSON.parse(d.ai_violated_rules || '[]');
            rules.forEach(r => document.getElementById(`erule${r}`)?.classList.add('active'));
        } catch {}
    } else {
        document.getElementById('aiDisputeScore').textContent = '--';
        document.getElementById('aiDisputeLevelBadge').textContent = 'Chưa chấm';
        document.getElementById('aiDisputeLevelBadge').className = 'badge bg-secondary';
        document.getElementById('aiDisputeRationale').textContent = 'Bấm nút "Chạy AI Đối Chiếu Điều Khoản & SOP" để phân tích tự động.';
        document.getElementById('aiDisputeActionPlan').textContent = '';
    }
}

async function seedDemoDisputes() {
    await fetch('/api/admin-dispute/disputes/seed-demo', { method: 'POST' });
    await loadDisputesList();
    loadOverviewAndConfig();
}

async function evaluateSingleDispute() {
    if (!selectedDisputeId) return;
    const btn = document.getElementById('btnRunGroqDispute');
    btn.disabled = true;
    btn.textContent = '🤖 AI đang đối chiếu Điều khoản & 4 Quy trình SOP...';
    try {
        await fetch(`/api/admin-dispute/disputes/${selectedDisputeId}/evaluate-ai`, { method: 'POST' });
        await loadDisputesList(selectedDisputeId);
    } finally {
        btn.disabled = false;
        btn.textContent = '🤖 Chạy AI Đối Chiếu Điều Khoản & SOP';
    }
}

async function evaluateBatchDisputes() {
    const checked = document.querySelectorAll('.cb-dispute-item:checked');
    if (!checked.length) {
        alert('Hãy tích chọn ít nhất 1 vụ bên trái!');
        return;
    }
    for (const cb of checked) {
        await fetch(`/api/admin-dispute/disputes/${cb.value}/evaluate-ai`, { method: 'POST' });
    }
    await loadDisputesList(selectedDisputeId);
    alert('Đã chấm điểm AI & đối chiếu SOP xong cho toàn bộ kịch bản!');
}

async function issueFinalVerdict(verdictType) {
    if (!selectedDisputeId) return;
    const res = await fetch(`/api/admin-dispute/disputes/${selectedDisputeId}/verdict`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ verdict: verdictType })
    });
    const data = await res.json();
    if (res.ok) {
        alert(data.message);
        await loadDisputesList(selectedDisputeId);
        loadOverviewAndConfig();
    }
}
