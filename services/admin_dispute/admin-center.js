let allDisputes = [];
let selectedDisputeId = null;
let chartStatusInstance = null;
let chartPartyInstance = null;
let chartRoleInstance = null;

document.addEventListener('DOMContentLoaded', () => {
    loadOverviewAndConfig();
    loadDisputesList();

    document.getElementById('disputeChatForm')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (!selectedDisputeId) return;
        const role = document.getElementById('chatSenderRole').value;
        const roleNames = { admin: '⚖️ Trọng tài Admin', buyer: '🧑 Khách mua', seller: '🏪 Chủ Shop', shipper: '🚚 Bưu tá' };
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
});

function switchAdminTab(tabId, btn) {
    document.querySelectorAll('.admin-tab-section').forEach(s => s.classList.add('d-none'));
    document.getElementById(tabId).classList.remove('d-none');
    if (tabId === 'tab-analytics') {
        loadOverviewAndConfig();
    }
}

function toggleConfigModal(id, show) {
    document.getElementById(id).classList.toggle('d-none', !show);
}

async function loadOverviewAndConfig() {
    const res = await fetch('/api/admin-dispute/overview');
    const data = await res.json();

    document.getElementById('ovTotalRevenue').textContent = formatVND(data.total_revenue);
    document.getElementById('ovTotalOrders').textContent = data.total_orders;

    const totalDisp = (data.disputes_by_status || []).reduce((s, x) => s + x.cnt, 0);
    document.getElementById('ovTotalDisputes').textContent = totalDisp;

    const cfg = data.ai_settings || {};
    const killActive = Number(cfg.kill_switch || 0) === 1;
    const statusEl = document.getElementById('ovAiStatus');
    statusEl.textContent = killActive ? 'Đang Khóa (Kill-Switch)' : 'Đang Hoạt Động';
    statusEl.className = killActive ? 'fs-5 fw-bold text-danger' : 'fs-5 fw-bold text-nvidia';

    document.getElementById('aiKillSwitchToggle').checked = killActive;
    document.getElementById('cfgModelName').value = cfg.model_name || 'llama-3.3-70b-versatile';
    document.getElementById('cfgSystemPrompt').value = cfg.system_prompt || '';
    document.getElementById('modalKeyMain').value = cfg.key_main || '';
    document.getElementById('modalKeyBackup1').value = cfg.key_backup1 || '';
    document.getElementById('modalKeyBackup2').value = cfg.key_backup2 || '';

    renderAdminCharts(data);
    renderOversightLogs(data.ai_logs || []);
}

function renderAdminCharts(data) {
    const stLabels = (data.disputes_by_status || []).map(x => x.status.toUpperCase());
    const stValues = (data.disputes_by_status || []).map(x => x.cnt);

    const ptLabels = (data.disputes_by_party || []).map(x => x.accused_party.toUpperCase());
    const ptValues = (data.disputes_by_party || []).map(x => x.cnt);

    const rlLabels = (data.users_by_role || []).map(x => x.role.toUpperCase());
    const rlValues = (data.users_by_role || []).map(x => x.cnt);

    if (chartStatusInstance) chartStatusInstance.destroy();
    chartStatusInstance = new Chart(document.getElementById('disputeStatusChart'), {
        type: 'doughnut',
        data: {
            labels: stLabels.length ? stLabels : ['Chưa có vụ việc'],
            datasets: [{ data: stValues.length ? stValues : [1], backgroundColor: ['#f59e0b', '#10b981', '#ef4444', '#3b82f6'] }]
        }
    });

    if (chartPartyInstance) chartPartyInstance.destroy();
    chartPartyInstance = new Chart(document.getElementById('disputePartyChart'), {
        type: 'bar',
        data: {
            labels: ptLabels.length ? ptLabels : ['SELLER', 'SHIPPER', 'BUYER'],
            datasets: [{ label: 'Số vụ', data: ptValues.length ? ptValues : [0, 0, 0], backgroundColor: '#76b900' }]
        }
    });

    if (chartRoleInstance) chartRoleInstance.destroy();
    chartRoleInstance = new Chart(document.getElementById('userRoleChart'), {
        type: 'pie',
        data: {
            labels: rlLabels.length ? rlLabels : ['USER'],
            datasets: [{ data: rlValues.length ? rlValues : [1], backgroundColor: ['#76b900', '#f97316', '#dc2626'] }]
        }
    });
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
            <td>${l.prompt_text.substring(0, 60)}</td>
            <td>${l.response_text.substring(0, 90)}...</td>
            <td>
                <span class="badge ${l.oversight_status === 'rejected' ? 'bg-danger' : 'bg-success'}">${l.oversight_status}</span>
                <button class="btn btn-sm btn-outline-danger py-0 px-1 ms-1 nv-btn" onclick="markLogOversight(${l.id}, 'rejected')"><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-scale"></use></svg> Bác bỏ</button>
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
        alert('Đã lưu cấu hình Groq AI!');
    }
}

async function loadDisputesList(keepSelectedId = null) {
    const res = await fetch('/api/admin-dispute/disputes');
    allDisputes = await res.json();

    const listEl = document.getElementById('disputeListContainer');
    if (!allDisputes.length) {
        listEl.innerHTML = '<div class="text-center text-muted small py-4">Chưa có vụ tranh chấp nào. Bấm "+ Nạp 3 Vụ Mẫu" để chạy thử nghiệm.</div>';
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
                        <input type="checkbox" class="cb-dispute-item me-1" value="${d.id}" onclick="event.stopPropagation()">
                        <strong>#Đơn ${d.order_id}</strong>
                    </div>
                    ${scoreBadge}
                </div>
                <div class="small fw-semibold text-truncate">${d.reason}</div>
                <div class="d-flex justify-content-between small text-muted mt-1">
                    <span>Khiếu nại: ${d.accused_party.toUpperCase()}</span>
                    <span>${d.status.toUpperCase()}</span>
                </div>
            </div>
        `;
    }).join('');

    if (keepSelectedId) {
        selectDisputeCase(keepSelectedId);
    } else if (selectedDisputeId) {
        selectDisputeCase(selectedDisputeId);
    }
}

function selectDisputeCase(id) {
    selectedDisputeId = id;
    const d = allDisputes.find(x => x.id === id);
    if (!d) return;

    document.querySelectorAll('.dispute-case-item').forEach(el => el.classList.remove('active'));
    document.getElementById('disputeCenterPlaceholder').classList.add('d-none');
    document.getElementById('disputeRightPlaceholder').classList.add('d-none');
    document.getElementById('disputeCenterBody').classList.remove('d-none');
    document.getElementById('disputeRightBody').classList.remove('d-none');

    document.getElementById('dStatusBadge').textContent = d.status.toUpperCase();
    document.getElementById('dReasonTitle').textContent = `Vụ #${d.id} (Đơn #${d.order_id}): ${d.reason}`;
    document.getElementById('dMetaSub').textContent = `Đối tượng bị khiếu nại: ${d.accused_party.toUpperCase()} | Mô tả: ${d.description}`;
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
        document.getElementById(`erule${i}`).classList.remove('active');
    }

    if (d.ai_score !== null && d.ai_score !== undefined) {
        document.getElementById('aiDisputeScore').textContent = `${d.ai_score}%`;
        document.getElementById('aiDisputeLevelBadge').textContent = d.ai_level || 'Đã chấm';
        document.getElementById('aiDisputeLevelBadge').className = `badge ${d.ai_score >= 70 ? 'bg-danger' : d.ai_score >= 30 ? 'bg-warning text-dark' : 'bg-success'}`;
        document.getElementById('aiDisputeRationale').textContent = d.ai_rationale;
        document.getElementById('aiDisputeActionPlan').textContent = `Đề xuất AI: ${d.ai_action_plan}`;

        try {
            const rules = JSON.parse(d.ai_violated_rules || '[]');
            rules.forEach(r => document.getElementById(`erule${r}`)?.classList.add('active'));
        } catch {}
    } else {
        document.getElementById('aiDisputeScore').textContent = '--';
        document.getElementById('aiDisputeLevelBadge').textContent = 'Chưa chấm';
        document.getElementById('aiDisputeLevelBadge').className = 'badge bg-secondary';
        document.getElementById('aiDisputeRationale').textContent = 'Bấm nút Yêu Cầu Groq AI Phân Xử để chấm điểm rủi ro.';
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
    nvSetBusy(btn, true, 'Groq AI đang phân tích chứng cứ 3 bên…');
    try {
        await fetch(`/api/admin-dispute/disputes/${selectedDisputeId}/evaluate-ai`, { method: 'POST' });
        await loadDisputesList(selectedDisputeId);
    } finally {
        nvSetBusy(btn, false);
    }
}

async function evaluateBatchDisputes() {
    const checked = document.querySelectorAll('.cb-dispute-item:checked');
    if (!checked.length) {
        alert('Hãy tích chọn ít nhất 1 vụ việc ở cột bên trái!');
        return;
    }
    for (const cb of checked) {
        await fetch(`/api/admin-dispute/disputes/${cb.value}/evaluate-ai`, { method: 'POST' });
    }
    await loadDisputesList(selectedDisputeId);
    alert('Đã chấm điểm AI xong toàn bộ vụ việc được chọn!');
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
