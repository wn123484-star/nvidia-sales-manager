let __courtCasesCache = [];
let __courtSopCatalog = {};
let __courtRecentOrders = [];
let __activeCaseId = null;
let __activeCaseFilter = 'all';
let __currentPartyRole = 'ADMIN_JUDGE';

function setArbitrationPartyRole(roleKey) {
    __currentPartyRole = roleKey;
    ['ADMIN_JUDGE', 'BUYER', 'SELLER'].forEach(r => {
        const btn = document.getElementById('arbRoleBtn_' + r);
        if (!btn) return;
        if (r === roleKey) {
            btn.className = 'btn btn-nvidia fw-bold';
        } else {
            btn.className = 'btn btn-outline-secondary fw-bold';
        }
    });

    const roleTitles = {
        'ADMIN_JUDGE': '👑 Góc nhìn: Hội Đồng Trọng Tài (Toàn quyền Phán quyết & Đổi SOP)',
        'BUYER': '👤 Góc nhìn: Người Mua Hàng (Theo dõi tiến trình & Gửi bằng chứng đồng kiểm)',
        'SELLER': '🏪 Góc nhìn: Gian Hàng / Chủ Shop (Gửi đối chất & Chứng từ bàn giao NVX)'
    };
    const badge = document.getElementById('arbCurrentRoleBadge');
    if (badge) badge.textContent = roleTitles[roleKey] || roleKey;

    const formLbl = document.getElementById('arbEvidenceFormLabel');
    if (formLbl) {
        if (roleKey === 'BUYER') formLbl.textContent = '👤 [Người Mua] Gửi bổ sung Bằng chứng / Video mở hộp (Bắn thông báo cho Shop & Trọng tài):';
        else if (roleKey === 'SELLER') formLbl.textContent = '🏪 [Gian Hàng] Gửi Phản hồi đối chất / Biên bản xuất kho NVX (Bắn thông báo cho Khách & Trọng tài):';
        else formLbl.textContent = '👑 [Hội Đồng Trọng Tài] Gửi Yêu cầu xác minh / Kết luận trung gian cho 2 bên:';
    }

    const execCard = document.getElementById('arbJudgeExecutionCard');
    if (execCard) {
        execCard.style.opacity = roleKey === 'ADMIN_JUDGE' ? '1' : '0.88';
    }
}
window.setArbitrationPartyRole = setArbitrationPartyRole;

async function loadArbitrationCourtCases() {
    try {
        const res = await fetch('/api/admin-dispute/court/cases');
        if (!res.ok) return;
        const data = await res.json();
        __courtCasesCache = data.cases || [];
        __courtSopCatalog = data.sop_catalog || {};
        __courtRecentOrders = data.recent_orders || [];

        const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
        setTxt('arbStatTotalCases', `${data.total_cases || 0} hồ sơ`);
        setTxt('arbStatPendingCases', String(data.pending_cases || 0));
        setTxt('arbStatResolvedCases', String(data.resolved_cases || 0));
        setTxt('arbStatFrozenEscrow', Number(data.total_escrow_frozen || 0).toLocaleString('vi-VN') + ' ₫');

        populateOrdersInCreateModal();
        renderCourtCasesSidebar();

        const urlCaseId = new URLSearchParams(window.location.search).get('case_id');
        if (urlCaseId && !__activeCaseId) {
            selectArbitrationCase(Number(urlCaseId));
        } else if (__activeCaseId) {
            selectArbitrationCase(__activeCaseId);
        } else if (__courtCasesCache.length > 0) {
            selectArbitrationCase(__courtCasesCache[0].id);
        }
    } catch (e) {}
}

function filterCourtCases(mode, btnEl) {
    __activeCaseFilter = mode;
    if (btnEl && btnEl.parentElement) {
        btnEl.parentElement.querySelectorAll('button').forEach(b => { b.className = 'btn btn-outline-secondary'; });
        btnEl.className = 'btn btn-nvidia fw-bold';
    }
    renderCourtCasesSidebar();
}
window.filterCourtCases = filterCourtCases;

function renderCourtCasesSidebar() {
    const box = document.getElementById('arbCasesListContainer');
    if (!box) return;
    const filtered = __courtCasesCache.filter(c => {
        if (__activeCaseFilter === 'pending') return c.status !== 'resolved';
        if (__activeCaseFilter === 'resolved') return c.status === 'resolved';
        return true;
    });

    if (!filtered.length) {
        box.innerHTML = `<div class="text-center text-muted small py-4">Không có hồ sơ nào trong mục này.</div>`;
        return;
    }

    box.innerHTML = filtered.map(c => {
        const isSel = Number(c.id) === Number(__activeCaseId);
        const isResolved = c.status === 'resolved';
        return `
            <div class="nv-adaptive-card p-2 ${isSel ? 'border-success border-2' : ''}" style="cursor:pointer;" onclick="selectArbitrationCase(${c.id})">
                <div class="d-flex justify-content-between align-items-center mb-1">
                    <span class="badge bg-dark border border-secondary font-monospace">${c.case_code || ('ARB-' + c.id)}</span>
                    <span class="badge ${isResolved ? 'bg-success' : 'bg-warning text-dark'}">${isResolved ? '✓ Đã phán quyết' : ('Bước ' + (c.workflow_step || 2) + '/4')}</span>
                </div>
                <div class="fw-bold small text-nvidia text-truncate" title="${c.reason || ''}">${c.reason || 'Hồ sơ tranh chấp'}</div>
                <div class="d-flex justify-content-between align-items-center small text-muted mt-1" style="font-size:11px;">
                    <span>Đơn #NVD-${c.order_id} • <strong class="text-info">${c.sop_code || 'SOP-01'}</strong></span>
                    <strong class="text-warning">${Number(c.amount || 0).toLocaleString('vi-VN')} ₫</strong>
                </div>
            </div>
        `;
    }).join('');
}

async function selectArbitrationCase(disputeId) {
    __activeCaseId = disputeId;
    renderCourtCasesSidebar();
    try {
        const res = await fetch(`/api/admin-dispute/court/case/${encodeURIComponent(disputeId)}`);
        if (!res.ok) return;
        const data = await res.json();
        const c = data.case;
        if (!c) return;

        document.getElementById('arbHeaderCaseCode').textContent = c.case_code || `#ARB-2026-${c.id}`;
        document.getElementById('arbHeaderCaseTitle').textContent = `${c.reason} (Đơn #NVD-${c.order_id} • ${Number(c.amount || 0).toLocaleString('vi-VN')} ₫)`;
        document.getElementById('arbHeaderSlaBadge').textContent = `⏳ ${c.sla_deadline || 'Cam kết xử lý: 4 giờ'}`;
        document.getElementById('arbHeaderEscrowBadge').textContent = c.status === 'resolved'
            ? `✅ Escrow: Đã tất toán (${c.resolution_action || 'resolved'})`
            : `🛡️ Escrow đang phong tỏa: ${Number(c.amount || 0).toLocaleString('vi-VN')} ₫`;

        /* Cập nhật Thanh tiến trình 4 bước */
        const curStep = c.status === 'resolved' ? 4 : Number(c.workflow_step || 2);
        document.querySelectorAll('#arbWorkflow4StepsBar .arb-step-node').forEach(node => {
            const st = Number(node.getAttribute('data-wstep'));
            node.classList.remove('step-done', 'step-current');
            if (st < curStep || (c.status === 'resolved' && st <= 4)) node.classList.add('step-done');
            else if (st === curStep) node.classList.add('step-current');
        });

        /* Cập nhật Khung Quy trình SOP áp dụng */
        const sopMeta = c.sop_meta || {};
        const sopTitleEl = document.getElementById('arbMatchedSopTitle');
        if (sopTitleEl) sopTitleEl.textContent = `[${c.sop_code}] ${sopMeta.name || 'Quy trình Xử lý Tranh chấp Chuẩn'}`;
        const sopSel = document.getElementById('arbSopSelectorDropdown');
        if (sopSel && c.sop_code) sopSel.value = c.sop_code;

        const sopStepsEl = document.getElementById('arbSopStepsChecklist');
        if (sopStepsEl && Array.isArray(sopMeta.steps)) {
            sopStepsEl.innerHTML = sopMeta.steps.map(s => `<div class="mb-1">✔ ${s}</div>`).join('');
        }

        const verGrid = document.getElementById('arbSqliteVerificationGrid');
        if (verGrid && Array.isArray(c.sqlite_verification_checks)) {
            verGrid.innerHTML = c.sqlite_verification_checks.map(chk => `
                <div class="col-md-6">
                    <div class="p-2 rounded border h-100" style="background: rgba(118,185,0,0.06);">
                        <div class="fw-bold text-nvidia" style="font-size:11px;">☑️ ${chk.check}</div>
                        <div class="text-muted" style="font-size:11px;">${chk.value}</div>
                    </div>
                </div>
            `).join('');
        }

        /* Cập nhật Dòng thời gian Đối chất 3 bên */
        const timeline = c.timeline || [];
        document.getElementById('arbTimelineCountBadge').textContent = `${timeline.length} sự kiện`;
        const streamBox = document.getElementById('arbTimelineStreamBox');
        if (streamBox) {
            streamBox.innerHTML = timeline.map(t => {
                const roleCls = t.actor_role === 'BUYER' ? 'role-buyer' : (t.actor_role === 'SELLER' ? 'role-seller' : (t.actor_role === 'AI_ARBITRATOR' ? 'role-ai' : 'role-admin'));
                return `
                    <div class="arb-timeline-item ${roleCls} p-2 rounded border mb-2">
                        <div class="d-flex justify-content-between align-items-center mb-1">
                            <strong class="small text-nvidia">${t.actor_name}</strong>
                            <small class="text-muted font-monospace" style="font-size:10.5px;">🕒 ${t.created_at || ''}</small>
                        </div>
                        <div class="fw-bold small mb-1">${t.action_title}</div>
                        <div class="small text-muted" style="white-space: pre-line;">${t.content}</div>
                    </div>
                `;
            }).join('');
            streamBox.scrollTop = streamBox.scrollHeight;
        }

        /* Cập nhật Bản án đề xuất từ Trọng tài AI */
        const aiBox = document.getElementById('arbAiVerdictContentBox');
        const confBadge = document.getElementById('arbAiConfidenceBadge');
        if (confBadge) confBadge.textContent = `Độ tin cậy AI: ${c.confidence_score || 95}%`;
        if (aiBox) {
            aiBox.textContent = c.ai_suggestion || (
                `⚖️ Hồ sơ #${c.case_code} đang ở Bước ${curStep}/4.\n` +
                `• Quy trình khớp tự động: [${c.sop_code}] ${sopMeta.name || ''}\n` +
                `• Căn cứ pháp lý: ${sopMeta.legal_ref || 'DIEU-01 & DIEU-02'}\n` +
                `👉 Bấm nút "⚡ Yêu Cầu Trọng Tài AI Phân Tích Lại Theo SOP Này" bên dưới để AI trích xuất chứng cứ và lập bản án chi tiết.`
            );
        }
    } catch (e) {}
}
window.selectArbitrationCase = selectArbitrationCase;

async function changeCaseSopWorkflow(newSopCode) {
    if (!__activeCaseId) return;
    try {
        const res = await fetch(`/api/admin-dispute/court/case/${__activeCaseId}/evidence`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                actor_role: 'ADMIN_JUDGE',
                sop_code: newSopCode,
                message: `Hội đồng Trọng tài chuyển quy trình áp dụng sang [${newSopCode}].`
            })
        });
        if (res.ok) {
            if (typeof notifyToast === 'function') notifyToast(`⚖️ Đã áp dụng quy trình [${newSopCode}] cho hồ sơ!`, 'info');
            await triggerCurrentCaseAiAnalysis();
        }
    } catch (e) {}
}
window.changeCaseSopWorkflow = changeCaseSopWorkflow;

function fillSampleEvidenceText(kind) {
    const inp = document.getElementById('arbEvidenceMessageInput');
    if (!inp) return;
    if (kind === 'video') {
        inp.value = 'Đã tải lên Video mở hộp đồng kiểm nguyên seal (Mã chứng thực: VID-NVX-2026.mp4) đối chiếu trực tiếp.';
    } else {
        inp.value = 'Biên bản bàn giao kiện hàng NVX nguyên niêm phong tại bưu cục Long Biên kèm ảnh chụp cân nặng 650g.';
    }
    inp.focus();
}
window.fillSampleEvidenceText = fillSampleEvidenceText;

async function submitPartyEvidenceForm(e) {
    if (e && e.preventDefault) e.preventDefault();
    if (!__activeCaseId) return;
    const inp = document.getElementById('arbEvidenceMessageInput');
    const msg = (inp ? inp.value : '').trim();
    if (!msg) return;

    try {
        const res = await fetch(`/api/admin-dispute/court/case/${__activeCaseId}/evidence`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                actor_role: __currentPartyRole,
                message: msg
            })
        });
        const data = await res.json();
        if (res.ok) {
            if (inp) inp.value = '';
            if (typeof notifyToast === 'function') notifyToast(data.message, 'success');
            loadArbitrationCourtCases();
        }
    } catch (err) {}
}

async function triggerCurrentCaseAiAnalysis() {
    if (!__activeCaseId) return;
    const btn = document.getElementById('btnRunSingleAiAnalyze');
    const sopCode = document.getElementById('arbSopSelectorDropdown')?.value || '';
    if (btn) {
        btn.disabled = true;
        btn.textContent = '⏳ Trọng tài AI đang đối chiếu SOP & Lịch sử SQLite...';
    }
    try {
        const res = await fetch(`/api/admin-dispute/court/case/${__activeCaseId}/ai-analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ sop_code: sopCode })
        });
        const data = await res.json();
        if (res.ok && typeof notifyToast === 'function') {
            notifyToast(data.message, 'success');
        }
        await loadArbitrationCourtCases();
    } catch (e) {
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.textContent = '⚡ Yêu Cầu Trọng Tài AI Phân Tích Lại Theo SOP Này';
        }
    }
}
window.triggerCurrentCaseAiAnalysis = triggerCurrentCaseAiAnalysis;

async function runBatchAiTriageAllCases() {
    if (!__courtCasesCache.length) return;
    if (typeof notifyToast === 'function') notifyToast('🤖 Đang chạy Trọng tài AI phân tích hàng loạt hồ sơ...', 'info');
    for (const c of __courtCasesCache) {
        if (c.status !== 'resolved') {
            await fetch(`/api/admin-dispute/court/case/${c.id}/ai-analyze`, { method: 'POST' }).catch(() => {});
        }
    }
    if (typeof notifyToast === 'function') notifyToast('✅ Trọng tài AI đã hoàn tất chấm điểm & đề xuất SOP cho toàn bộ hồ sơ!', 'success');
    loadArbitrationCourtCases();
}
window.runBatchAiTriageAllCases = runBatchAiTriageAllCases;

async function executeCourtVerdict(decisionKey) {
    if (!__activeCaseId) return;
    const note = document.getElementById('arbJudgeFinalNoteInput')?.value.trim() || 'Phê duyệt bởi Hội đồng Trọng tài';
    try {
        const res = await fetch(`/api/admin-dispute/court/case/${__activeCaseId}/execute-verdict`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                decision: decisionKey,
                admin_note: note
            })
        });
        const data = await res.json();
        if (res.ok) {
            if (typeof notifyToast === 'function') notifyToast(data.message, 'success');
            loadArbitrationCourtCases();
        }
    } catch (e) {}
}
window.executeCourtVerdict = executeCourtVerdict;

function populateOrdersInCreateModal() {
    const sel = document.getElementById('newArbOrderIdSelect');
    if (!sel) return;
    const list = __courtRecentOrders.length ? __courtRecentOrders : [{ id: 1, customer_name: 'Nguyễn Văn Khách', total_amount: 16890000 }];
    sel.innerHTML = list.map(o => `<option value="${o.id}">Đơn #NVD-${o.id} — Khách: ${o.customer_name || 'Khách hàng'} (${Number(o.total_amount || 1590000).toLocaleString('vi-VN')} ₫)</option>`).join('');
}

function onSelectOrderForNewDispute(orderId) {
    const found = __courtRecentOrders.find(x => Number(x.id) === Number(orderId));
    if (!found) return;
    const bInp = document.getElementById('newArbBuyerName');
    const aInp = document.getElementById('newArbAmount');
    if (bInp && found.customer_name) bInp.value = found.customer_name;
    if (aInp && found.total_amount) aInp.value = found.total_amount;
}
window.onSelectOrderForNewDispute = onSelectOrderForNewDispute;

function openCreateDisputeModal() {
    document.getElementById('createArbitrationModal')?.classList.remove('d-none');
}
window.openCreateDisputeModal = openCreateDisputeModal;

async function submitNewArbitrationCase(e) {
    if (e && e.preventDefault) e.preventDefault();
    const payload = {
        order_id: Number(document.getElementById('newArbOrderIdSelect')?.value || 1),
        sop_code: document.getElementById('newArbSopSelect')?.value || 'SOP-01',
        buyer_name: document.getElementById('newArbBuyerName')?.value.trim() || 'Nguyễn Văn Khách',
        seller_name: document.getElementById('newArbSellerName')?.value.trim() || 'ASUS ROG Official Mall',
        amount: Number(document.getElementById('newArbAmount')?.value || 16890000),
        reason: document.getElementById('newArbReason')?.value.trim() || '',
        description: document.getElementById('newArbDesc')?.value.trim() || '',
        buyer_evidence: document.getElementById('newArbDesc')?.value.trim() || ''
    };
    try {
        const res = await fetch('/api/admin-dispute/court/create', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (res.ok) {
            document.getElementById('createArbitrationModal')?.classList.add('d-none');
            if (typeof notifyToast === 'function') notifyToast(data.message, 'success');
            __activeCaseId = data.dispute_id;
            loadArbitrationCourtCases();
        }
    } catch (err) {}
}
window.submitNewArbitrationCase = submitNewArbitrationCase;

document.addEventListener('DOMContentLoaded', loadArbitrationCourtCases);

async function submitCourtEvidence() {
    if (!__activeCaseId) return;
    const roleEl = document.getElementById('evSenderRole');
    const typeEl = document.getElementById('evTypeSelect');
    const urlEl = document.getElementById('evFileUrlInput');
    const descEl = document.getElementById('evStatementInput');

    const payload = {
        sender_role: roleEl ? roleEl.value : 'buyer',
        evidence_type: typeEl ? typeEl.value : 'video_unbox',
        file_url: urlEl ? urlEl.value.trim() : '',
        statement: descEl ? descEl.value.trim() : ''
    };
    if (!payload.statement) {
        if (typeof notifyToast === 'function') notifyToast('Vui lòng nhập nội dung giải trình / mô tả bằng chứng!', 'warning');
        return;
    }

    try {
        const res = await fetch(`/api/admin-dispute/court/case/${__activeCaseId}/evidence`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
        const data = await res.json();
        if (res.ok) {
            if (descEl) descEl.value = '';
            if (urlEl) urlEl.value = '';
            if (typeof notifyToast === 'function') notifyToast(data.message || 'Đã nộp chứng cứ lên Tòa án Trọng tài!', 'success');
            await selectCourtCase(__activeCaseId);
        }
    } catch (e) {}
}
window.submitCourtEvidence = submitCourtEvidence;
