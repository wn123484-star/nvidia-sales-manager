let __allLegalClausesCache = [];
let __currentAudienceFilter = 'all';
let __isAdminViewActive = false;

function initLegalRolePerspective() {
    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const isRealAdmin = Boolean(user && user.role === 'admin');
    const savedPerspective = sessionStorage.getItem('nvx_legal_view_mode');
    if (savedPerspective) {
        __isAdminViewActive = (savedPerspective === 'admin');
    } else {
        __isAdminViewActive = isRealAdmin;
    }
    applyLegalRoleVisibilityUI();
}

function setLegalViewPerspective(mode) {
    __isAdminViewActive = (mode === 'admin');
    sessionStorage.setItem('nvx_legal_view_mode', mode);
    applyLegalRoleVisibilityUI();
    renderLegalClausesList();
    if (__isAdminViewActive) {
        loadAdminLegalEmailLogs();
    }
}

function applyLegalRoleVisibilityUI() {
    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const roleBadge = document.getElementById('legalCurrentRoleBadge');
    const adminPanel = document.getElementById('adminExclusiveLegalPanel');
    const pubNotice = document.getElementById('publicOnlyNoticeBar');
    const btnAdm = document.getElementById('btnSwitchViewAdmin');
    const btnPub = document.getElementById('btnSwitchViewPublic');

    if (__isAdminViewActive) {
        if (roleBadge) {
            roleBadge.className = 'badge bg-warning text-dark fw-bold px-3 py-1';
            roleBadge.textContent = `👑 QUYỀN HIỆN TẠI: QUẢN TRỊ VIÊN ADMIN (${user ? (user.full_name || user.username) : 'Admin Demo'})`;
        }
        adminPanel?.classList.remove('d-none');
        pubNotice?.classList.add('d-none');
        if (btnAdm) btnAdm.className = 'btn btn-warning btn-sm fw-bold text-dark';
        if (btnPub) btnPub.className = 'btn btn-outline-secondary btn-sm';
    } else {
        const uRole = user ? (user.role || 'buyer').toUpperCase() : 'KHÁCH XEM TRANG';
        if (roleBadge) {
            roleBadge.className = 'badge bg-info text-dark fw-bold px-3 py-1';
            roleBadge.textContent = `👤 GÓC NHÌN CÔNG KHAI: ${uRole} (Ẩn công cụ Admin)`;
        }
        adminPanel?.classList.add('d-none');
        pubNotice?.classList.remove('d-none');
        if (btnAdm) btnAdm.className = 'btn btn-outline-warning btn-sm';
        if (btnPub) btnPub.className = 'btn btn-info text-dark btn-sm fw-bold';
    }
}

async function loadLegalClauses(audience = 'all') {
    __currentAudienceFilter = audience;
    try {
        const res = await fetch(`/api/legal/clauses?audience=${encodeURIComponent(audience)}`);
        const data = await res.json();
        __allLegalClausesCache = data.clauses || (Array.isArray(data) ? data : []);
        renderLegalClausesList();
    } catch (e) {}
}

function filterLegalClauses(audience, btnEl) {
    document.querySelectorAll('#legalAudienceFilterBtns button').forEach(b => {
        b.className = 'btn btn-outline-secondary btn-sm';
    });
    if (btnEl) btnEl.className = 'btn btn-nvidia btn-sm fw-bold';
    loadLegalClauses(audience);
}

function renderLegalClausesList() {
    const box = document.getElementById('legalClausesContainer');
    if (!box) return;
    if (!__allLegalClausesCache.length) {
        box.innerHTML = `<div class="col-12 text-center py-4 text-muted">Chưa có điều khoản nào trong danh mục này.</div>`;
        return;
    }

    const audBadgeMap = {
        'buyer': '<span class="badge bg-info text-dark">👤 Áp dụng: Người Mua</span>',
        'seller': '<span class="badge bg-warning text-dark">🏪 Áp dụng: Người Bán (Shop)</span>',
        'ai_ethics': '<span class="badge bg-danger">🤖 Áp dụng: Đạo đức AI &amp; 10 SOP</span>',
        'all': '<span class="badge bg-nvidia">🌐 Áp dụng: Toàn sàn</span>'
    };

    box.innerHTML = __allLegalClausesCache.map(c => {
        const audTag = audBadgeMap[c.audience] || audBadgeMap['all'];
        const ver = c.version || 1;
        const effDate = c.effective_date || (c.updated_at || '2026-11-10').slice(0, 10);
        const adminEditBtn = __isAdminViewActive
            ? `<button type="button" class="btn btn-warning btn-sm py-0 text-dark fw-bold" onclick="prefillEditLegalClause(${c.id})">✏️ Admin Sửa &amp; Nâng v${Number(ver) + 1}</button>`
            : `<span class="badge bg-dark border border-secondary">☑️ Đã xác thực pháp lý</span>`;

        return `
            <div class="col-md-6">
                <div class="nv-adaptive-card p-3 h-100 d-flex flex-column justify-content-between">
                    <div>
                        <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2 border-bottom pb-2">
                            <div class="d-flex align-items-center gap-2">
                                <span class="badge bg-dark font-monospace fs-6">${c.article_code || ('DIEU-' + c.id)}</span>
                                ${audTag}
                                <span class="badge bg-secondary">Phiên bản v${ver}</span>
                            </div>
                            ${adminEditBtn}
                        </div>
                        <h6 class="fw-bold text-nvidia mb-2">${c.title}</h6>
                        <p class="small mb-2" style="white-space: pre-line; line-height: 1.55;">${c.content || c.description || ''}</p>
                    </div>
                    <div class="pt-2 border-top small d-flex flex-wrap justify-content-between align-items-center text-muted">
                        <span>📅 Hiệu lực từ: <strong>${effDate}</strong></span>
                        <span>📝 Ghi chú: <em>${c.change_note || 'Ban hành quy chuẩn minh bạch'}</em></span>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

function prefillEditLegalClause(clauseId) {
    const c = __allLegalClausesCache.find(x => Number(x.id) === Number(clauseId));
    if (!c) return;
    document.getElementById('legEditId').value = c.id;
    document.getElementById('legArticleCode').value = c.article_code || '';
    document.getElementById('legAudience').value = c.audience || 'all';
    document.getElementById('legEffectiveDate').value = (c.effective_date || '2026-11-15').slice(0, 10);
    document.getElementById('legTitle').value = c.title || '';
    document.getElementById('legContent').value = c.content || c.description || '';
    document.getElementById('legChangeNote').value = `Cập nhật phiên bản v${Number(c.version || 1) + 1}: `;
    document.getElementById('adminExclusiveLegalPanel')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    document.getElementById('legChangeNote')?.focus();
}

function resetAdminLegalForm() {
    document.getElementById('legEditId').value = '';
    document.getElementById('legArticleCode').value = 'DIEU-' + Math.floor(10 + Math.random() * 89);
    document.getElementById('legTitle').value = '';
    document.getElementById('legContent').value = '';
    document.getElementById('legChangeNote').value = '';
}

async function submitAdminLegalClause(e) {
    if (e && e.preventDefault) e.preventDefault();
    const editId = document.getElementById('legEditId').value.trim();
    const payload = {
        id: editId ? Number(editId) : undefined,
        article_code: document.getElementById('legArticleCode').value.trim().toUpperCase(),
        audience: document.getElementById('legAudience').value,
        effective_date: document.getElementById('legEffectiveDate').value,
        title: document.getElementById('legTitle').value.trim(),
        content: document.getElementById('legContent').value.trim(),
        change_note: document.getElementById('legChangeNote').value.trim()
    };

    const url = editId ? `/api/legal/clauses/${editId}` : '/api/legal/clauses';
    const method = editId ? 'PUT' : 'POST';

    try {
        let res = await fetch(url, {
            method: method,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (!res.ok && editId) {
            res = await fetch('/api/legal/clauses', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
        }
        const data = await res.json();
        if (typeof notifyToast === 'function') {
            notifyToast(data.message || `⚖️ Đã ban hành Điều khoản [${payload.article_code}] & gửi thông báo Email toàn sàn!`, 'success');
        }
        resetAdminLegalForm();
        loadLegalClauses(__currentAudienceFilter);
        loadAdminLegalEmailLogs();
    } catch (err) {}
}

async function loadAdminLegalEmailLogs() {
    const tbody = document.getElementById('adminLegalEmailLogsBody');
    const badge = document.getElementById('legalTotalNotifBadge');
    if (!tbody) return;
    try {
        const res = await fetch('/api/legal/email-logs');
        if (!res.ok) return;
        const data = await res.json();
        if (badge) badge.textContent = `${data.total_broadcast_notifications || 0} chuông TB`;
        const logs = data.email_logs || [];
        if (!logs.length) {
            tbody.innerHTML = `<tr><td colspan="4" class="text-center text-muted py-3">Chưa có lịch sử phát tán Email. Hãy bấm Lưu Điều Khoản bên trái để test!</td></tr>`;
            return;
        }
        tbody.innerHTML = logs.map(l => `
            <tr>
                <td class="fw-bold font-monospace">${l.article_code || 'DIEU'}</td>
                <td>${l.recipient_email}</td>
                <td><span class="badge bg-dark border border-secondary">${l.delivery_mode}</span></td>
                <td><span class="badge bg-success">${l.status}</span></td>
            </tr>
        `).join('');
    } catch (e) {}
}

document.addEventListener('DOMContentLoaded', () => {
    initLegalRolePerspective();
    loadLegalClauses('all');
    loadAdminLegalEmailLogs();
});
