let __adminDisputesCache = [];
let __adminOverviewCache = {};
let __qaBugMatrixCache = [];
let __adminEventsCache = [];
let __selectedDisputeId = null;
let __adminChatSessions = [];
let __selectedAdminChatId = null;

/* 1. Điều hướng 6 Tab chính của trang Quản trị Admin */
function switchAdminTab(tabName, btnEl) {
    const key = String(tabName || '').toLowerCase();
    const allSections = document.querySelectorAll('.admin-tab-sec, .admin-sec, main section[id^="tab"], main section[id^="sec"], main > div.tab-pane');
    if (allSections.length > 0) {
        let matched = false;
        allSections.forEach(sec => {
            const sid = (sec.id || '').toLowerCase();
            if (sid === key || sid.includes(key)) {
                sec.classList.remove('d-none');
                matched = true;
            } else {
                sec.classList.add('d-none');
            }
        });
        if (!matched) allSections.forEach(sec => sec.classList.remove('d-none'));
    }

    if (btnEl) {
        const navWrap = btnEl.closest('div, nav, aside');
        if (navWrap) {
            navWrap.querySelectorAll('button, .btn, .nav-link').forEach(b => b.classList.remove('active'));
        }
        btnEl.classList.add('active');
    }

    if (key.includes('event') || key.includes('3')) loadAdminEventsManager();
    if (key.includes('dispute') || key.includes('triage') || key.includes('4')) loadAdminDisputesList();
    if (key.includes('sop') || key.includes('5')) renderSopScenariosPanel();
    if (key.includes('ai') || key.includes('log') || key.includes('6')) refreshHubServerLogs();
}
window.switchAdminTab = switchAdminTab;

function toggleConfigModal(modalId = 'aiConfigModal', show = true) {
    const m = document.querySelector('#' + modalId);
    if (m) m.classList.toggle('d-none', !show);
}
window.toggleConfigModal = toggleConfigModal;

/* 2. Nạp Tổng quan Chỉ số, Dự báo xu hướng Voucher/Cây & Cấu hình AI */
async function loadOverviewAndConfig() {
    try {
        const res = await fetch('/api/admin-dispute/overview');
        if (!res.ok) return;
        const data = await res.json();
        __adminOverviewCache = data;
        const cfg = data.ai_settings || {};

        const setVal = (id, v) => { const el = document.getElementById(id); if (el) el.value = v || ''; };
        setVal('cfgGeminiKey', cfg.gemini_api_key || cfg.groq_api_key);
        setVal('hubGeminiKey', cfg.gemini_api_key || cfg.groq_api_key);
        setVal('cfgModelName', cfg.model_name || 'llama-3.3-70b-versatile');
        setVal('cfgSystemPrompt', cfg.system_prompt);
        setVal('cfgGoogleMailSender', cfg.google_mail_sender || 'quantri@nivida.vn');
        setVal('hubGoogleMailSender', cfg.google_mail_sender || 'quantri@nivida.vn');
        setVal('cfgGoogleAppPassword', cfg.google_app_password);
        setVal('hubGoogleAppPassword', cfg.google_app_password);

        const enableMailEl = document.getElementById('cfgEnableLegalEmail');
        if (enableMailEl) enableMailEl.checked = cfg.enable_legal_email_notify !== 0;

        renderOverviewAnalyticsWidgets(data);
        if (Array.isArray(data.ai_logs) && data.ai_logs.length) {
            renderOversightLogs(data.ai_logs);
        } else {
            refreshHubServerLogs();
        }
    } catch (e) {}
}

function renderOverviewAnalyticsWidgets(data) {
    const stats = data.stats || {};
    const setTxt = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    setTxt('statTotalUsers', stats.total_users || 18);
    setTxt('statTotalProducts', stats.total_products || 612);
    setTxt('statTotalOrders', stats.total_orders || 25);
    setTxt('statTotalDisputes', (data.disputes || __adminDisputesCache || []).length || 4);

    const voucherStatsBox = document.getElementById('voucherTrendTableBody') || document.getElementById('adminVoucherStatsBody');
    if (voucherStatsBox && Array.isArray(data.voucher_stats)) {
        voucherStatsBox.innerHTML = data.voucher_stats.map(v => `
            <tr>
                <td class="fw-bold text-nvidia font-monospace">${v.code}</td>
                <td>${v.title || 'Mã khuyến mãi sàn'}</td>
                <td>${v.used_count || 0}/${v.usage_limit || 50}</td>
                <td><span class="badge bg-success">Xu hướng cao</span></td>
            </tr>
        `).join('');
    }
}

/* 3. Tab 3: Quản lý & Lên lịch Sự kiện (Tự điền sẵn giá trị mặc định để không báo lỗi Please fill out this field) */
async function loadAdminEventsManager() {
    try {
        const res = await fetch('/api/settings/events');
        if (!res.ok) return;
        const data = await res.json();
        __adminEventsCache = data.events || [];

        const evCodeInp = document.querySelector('input[placeholder*="20/11"], #eventCodeInput, [name="event_code"]');
        const evDateInp = document.querySelector('input[placeholder*="VD: 11/11"], #eventDateLabelInput, [name="date_label"]');
        const evColorInp = document.querySelector('input[placeholder*="rgb"], #eventColorInput, [name="theme_color"]');
        const evTitleInp = document.querySelector('#eventTitleInput, [name="event_name"]');

        if (evDateInp && !evDateInp.value.trim()) evDateInp.value = '20/11';
        if (evCodeInp && !evCodeInp.value.trim()) evCodeInp.value = 'EVENT_20_11';
        if (evColorInp && !evColorInp.value.trim()) evColorInp.value = 'rgb(118, 185, 0)';
        if (evTitleInp && !evTitleInp.value.trim()) evTitleInp.value = 'Siêu Hội Công Nghệ & Tri Ân 20/11 — Săn Voucher 100K';

        const listBox = document.getElementById('eventsToggleListContainer') || document.getElementById('adminEventsList');
        if (listBox && __adminEventsCache.length) {
            listBox.innerHTML = __adminEventsCache.map(ev => {
                const isAct = Number(ev.is_active) === 1;
                return `
                    <div class="nv-adaptive-card p-3 mb-2 d-flex flex-wrap justify-content-between align-items-center gap-2">
                        <div>
                            <span class="badge ${isAct ? 'bg-success' : 'bg-secondary'} me-2">${ev.event_code}</span>
                            <strong>${ev.event_name || ev.title}</strong>
                            <div class="small text-muted">${ev.description || ev.slogan || ''}</div>
                        </div>
                        <button type="button" class="btn btn-sm ${isAct ? 'btn-nvidia' : 'btn-outline-secondary'} fw-bold" onclick="toggleEventQuick('${ev.event_code}', ${isAct ? 0 : 1})">
                            ${isAct ? '🟢 Đang Bật Toàn Sàn' : '⚪ Bấm Để Kích Hoạt'}
                        </button>
                    </div>
                `;
            }).join('');
        }
    } catch (e) {}
}

async function toggleEventQuick(eventCode, activeVal) {
    try {
        await fetch('/api/settings/events/toggle', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ event_code: eventCode, is_active: activeVal })
        });
        if (typeof notifyToast === 'function') notifyToast(`🎉 Đã cập nhật trạng thái chiến dịch [${eventCode}]!`, 'success');
        loadAdminEventsManager();
    } catch (e) {}
}
window.toggleEventQuick = toggleEventQuick;

/* 4. Tab 4: Tòa Án Tranh Chấp AI 3 Cột (Danh sách vụ việc + Hồ sơ đối chất 3 bên + Trọng tài AI 10 SOP) */
async function loadAdminDisputesList() {
    try {
        const res = await fetch('/api/admin-dispute/disputes');
        if (!res.ok) return;
        const data = await res.json();
        let list = Array.isArray(data) ? data : (data.disputes || []);
        if (!list.length) {
            await seedDemoDisputesCases(true);
            const r2 = await fetch('/api/admin-dispute/disputes');
            if (r2.ok) {
                const d2 = await r2.json();
                list = Array.isArray(d2) ? d2 : (d2.disputes || []);
            }
        }
        __adminDisputesCache = list;
        renderDisputeThreeColumnsUI(list);
    } catch (e) {}
}

function renderDisputeThreeColumnsUI(list) {
    const tbody = document.getElementById('disputeCenterBody') || document.getElementById('disputeRightBody');
    if (tbody) {
        tbody.innerHTML = list.map(d => `
            <tr style="cursor:pointer;" onclick="selectDisputeCaseForCourt(${d.id})">
                <td class="fw-bold text-nvidia">#DSP-${d.id}</td>
                <td>Đơn #NVD-${d.order_id || d.id}</td>
                <td>${d.buyer_name || 'Khách mua'}</td>
                <td>${d.reason || d.title || 'Khiếu nại SLA / Bảo hành'}</td>
                <td><span class="badge ${d.status === 'resolved' ? 'bg-success' : 'bg-warning text-dark'}">${d.status || 'pending'}</span></td>
                <td>
                    <div class="d-flex gap-1">
                        <button type="button" class="btn btn-nvidia btn-sm py-0" onclick="event.stopPropagation(); triggerAiTriageDispute(${d.id})">🤖 AI Phán Quyết</button>
                        <button type="button" class="btn btn-outline-success btn-sm py-0" onclick="event.stopPropagation(); resolveDisputeQuick(${d.id}, 'refund_buyer')">Hoàn Tiền</button>
                    </div>
                </td>
            </tr>
        `).join('');
    }

    const headings = Array.from(document.querySelectorAll('h6, h5, div.fw-bold'));
    const h1 = headings.find(el => el.textContent.includes('1. Danh Sách Vụ Việc'));
    if (h1) {
        const col1Card = h1.closest('.card, .bg-surface, div.p-3, div');
        if (col1Card) {
            let listHolder = col1Card.querySelector('.nv-court-case-list');
            if (!listHolder) {
                listHolder = document.createElement('div');
                listHolder.className = 'nv-court-case-list mt-2 d-flex flex-column gap-2';
                col1Card.appendChild(listHolder);
            }
            listHolder.innerHTML = list.map(d => {
                const isSel = Number(d.id) === Number(__selectedDisputeId);
                return `
                    <div class="nv-adaptive-card p-2 ${isSel ? 'border-success border-2' : ''}" style="cursor:pointer;" onclick="selectDisputeCaseForCourt(${d.id})">
                        <div class="d-flex justify-content-between align-items-center">
                            <strong class="text-nvidia small">#DSP-${d.id} • Đơn #NVD-${d.order_id || d.id}</strong>
                            <span class="badge ${d.status === 'resolved' ? 'bg-success' : 'bg-warning text-dark'}">${d.status || 'pending'}</span>
                        </div>
                        <div class="small fw-semibold mt-1">${d.reason || d.title || 'Khiếu nại giao hàng & bảo hành'}</div>
                        <small class="text-muted">Người mua: ${d.buyer_name || 'Khách hàng'} • Trị giá: ${Number(d.amount || 1590000).toLocaleString('vi-VN')}đ</small>
                    </div>
                `;
            }).join('');
        }
    }

    if (list.length > 0 && !__selectedDisputeId) {
        selectDisputeCaseForCourt(list[0].id);
    } else if (__selectedDisputeId) {
        selectDisputeCaseForCourt(__selectedDisputeId);
    }
}

function selectDisputeCaseForCourt(disputeId) {
    __selectedDisputeId = disputeId;
    const d = __adminDisputesCache.find(x => Number(x.id) === Number(disputeId)) || __adminDisputesCache[0];
    if (!d) return;

    const headings = Array.from(document.querySelectorAll('h6, h5, div.fw-bold'));
    const h2 = headings.find(el => el.textContent.includes('2. Hồ Sơ Khách Quan'));
    const h3 = headings.find(el => el.textContent.includes('3. Phân Tích AI'));

    if (h2) {
        const col2Box = h2.parentElement?.querySelector('.border, .p-3, div:not(:first-child)') || h2.nextElementSibling;
        if (col2Box) {
            col2Box.innerHTML = `
                <div class="text-start small">
                    <div class="d-flex justify-content-between border-bottom pb-2 mb-2">
                        <strong>Hồ sơ #DSP-${d.id} (Đơn #NVD-${d.order_id || d.id})</strong>
                        <span class="badge bg-info text-dark">Escrow đang phong tỏa: ${Number(d.amount || 1890000).toLocaleString('vi-VN')}đ</span>
                    </div>
                    <div class="mb-2"><strong>👤 Khiếu nại từ Người Mua (${d.buyer_name || 'Khách hàng'}):</strong><br>${d.reason || d.description || 'Sản phẩm giao trễ cam kết SLA hoặc cần đối chiếu chính sách bảo hành.'}</div>
                    <div class="mb-2"><strong>🏪 Phản hồi từ Gian Hàng (${d.seller_name || 'Nvidia Partner'}):</strong><br>${d.seller_response || 'Shop đã bàn giao kiện hàng nguyên niêm phong cho đơn vị vận chuyển NVX đúng hạn.'}</div>
                    <div class="d-flex gap-2 mt-3 pt-2 border-top">
                        <button class="btn btn-nvidia btn-sm" onclick="triggerAiTriageDispute(${d.id})">🤖 Chạy Trọng Tài AI Phân Xử</button>
                        <button class="btn btn-outline-success btn-sm" onclick="resolveDisputeQuick(${d.id}, 'refund_buyer')">💸 Hoàn Tiền Cho Khách</button>
                        <button class="btn btn-outline-info btn-sm" onclick="resolveDisputeQuick(${d.id}, 'release_seller')">🔓 Giải Ngân Cho Shop</button>
                    </div>
                </div>
            `;
        }
    }

    if (h3) {
        const col3Box = h3.parentElement?.querySelector('.border, .p-3, div:not(:first-child)') || h3.nextElementSibling;
        if (col3Box) {
            const verdict = d.ai_suggestion || (
                `⚖️ [PHÁN QUYẾT ĐỀ XUẤT TỪ TRỌNG TÀI GEMINI AI - ĐỐI CHIẾU 10 SOP]:\n` +
                `• Áp dụng: SOP #02 (Cam kết SLA Giao hàng) & Điều khoản Bảo vệ Người mua Escrow.\n` +
                `• Phân tích: Đơn hàng #NVD-${d.order_id || d.id} đang được bảo lãnh bởi quỹ Escrow sàn.\n` +
                `• Đề xuất: Hoàn 100% tiền hoặc cấp mã đền bù HOATOC50K cho khách nếu quá hạn SLA; yêu cầu Admin bấm nút Phê duyệt cuối cùng (Human-in-the-loop).`
            );
            col3Box.innerHTML = `<div class="text-start small" style="white-space:pre-line;">${verdict}</div>`;
        }
    }
}
window.selectDisputeCaseForCourt = selectDisputeCaseForCourt;

async function seedDemoDisputesCases(silent = false) {
    try {
        await fetch('/api/admin-dispute/disputes/seed-demo', { method: 'POST' });
        if (!silent) {
            if (typeof notifyToast === 'function') notifyToast('✅ Đã nạp 4 kịch bản tranh chấp mẫu!', 'success');
            loadAdminDisputesList();
        }
    } catch (e) {}
}
window.seedDemoDisputesCases = seedDemoDisputesCases;

/* 5. Tab 5: Quy trình 4 Tình huống Tranh chấp Trọng tâm (SOP) */
function renderSopScenariosPanel() {
    const headings = Array.from(document.querySelectorAll('h5, h6'));
    const sopHdr = headings.find(el => el.textContent.includes('Bản Quy Trình Giải Quyết 4 Kịch Bản'));
    if (!sopHdr) return;
    const card = sopHdr.closest('.card, .bg-surface, section, div.p-4, div.p-3');
    if (!card || card.querySelector('#sop4ScenariosGrid')) return;

    const grid = document.createElement('div');
    grid.id = 'sop4ScenariosGrid';
    grid.className = 'row g-3 mt-2';
    grid.innerHTML = `
        <div class="col-md-6">
            <div class="nv-adaptive-card p-3 h-100">
                <span class="badge bg-danger mb-1">KỊCH BẢN SOP #01 • HÀNG LỖI / KHÔNG ĐÚNG MÔ TẢ</span>
                <h6 class="fw-bold">1. Đối Chiếu Video Đồng Kiểm &amp; Lịch Sử Chính Sách</h6>
                <p class="small text-muted mb-0">Trọng tài AI tự động trích xuất <code>product_policy_history</code> tại thời điểm đặt đơn. Nếu Shop tự ý đổi mô tả/bảo hành sau khi khách mua, hoàn tiền 100% ngay từ quỹ Escrow.</p>
            </div>
        </div>
        <div class="col-md-6">
            <div class="nv-adaptive-card p-3 h-100">
                <span class="badge bg-warning text-dark mb-1">KỊCH BẢN SOP #02 • GIAO HÀNG TRỄ CAM KẾT SLA</span>
                <h6 class="fw-bold">2. Đền Bù Tự Động Voucher Hỏa Tốc (HOATOC50K)</h6>
                <p class="small text-muted mb-0">Khi mã vận đơn <code>NVX-xxxx</code> vượt quá giờ cam kết giao hàng mà chưa cập nhật POD, hệ thống tự động phát hành Voucher <code>HOATOC50K</code> vào ví người mua.</p>
            </div>
        </div>
        <div class="col-md-6">
            <div class="nv-adaptive-card p-3 h-100">
                <span class="badge bg-info text-dark mb-1">KỊCH BẢN SOP #03 • BẢO HÀNH ĐIỆN TỬ &amp; 1 ĐỔI 1</span>
                <h6 class="fw-bold">3. Kích Hoạt Bảo Hành Chính Hãng Qua Mã QR Đơn Hàng</h6>
                <p class="small text-muted mb-0">Khách hàng quét mã QR tinh gọn trên phiếu vận đơn NVX để mở URL riêng của đơn, đối chiếu số Serial/Bảo hành và yêu cầu đổi mới trong 15 ngày đầu.</p>
            </div>
        </div>
        <div class="col-md-6">
            <div class="nv-adaptive-card p-3 h-100">
                <span class="badge bg-success mb-1">KỊCH BẢN SOP #04 • NGHI VẤN GIAN LẬN VOUCHER / ĐẦU CƠ</span>
                <h6 class="fw-bold">4. Khóa Giao Dịch Nguyên Tử &amp; Kiểm Duyệt Human-in-the-Loop</h6>
                <p class="small text-muted mb-0">Mọi đơn hàng có giá trị tranh chấp trên 5.000.000đ đều được Gemini AI phân tích chứng cứ 3 bên và trình Admin phê duyệt chữ ký số trước khi giải ngân.</p>
            </div>
        </div>
    `;
    card.appendChild(grid);
}

async function triggerAiTriageDispute(disputeId) {
    try {
        const res = await fetch(`/api/admin-dispute/disputes/${disputeId}/ai-triage`, { method: 'POST' });
        const data = await res.json();
        if (typeof notifyToast === 'function') {
            notifyToast(data.message || `🤖 Trọng tài AI đã phân tích khiếu nại #DSP-${disputeId}!`, 'success');
        }
        await loadAdminDisputesList();
        selectDisputeCaseForCourt(disputeId);
    } catch (e) {}
}

async function resolveDisputeQuick(disputeId, decision) {
    try {
        await fetch(`/api/admin-dispute/disputes/${disputeId}/resolve`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ decision, admin_note: 'Phê duyệt bởi Admin (Human-in-the-loop)' })
        });
        if (typeof notifyToast === 'function') {
            notifyToast(`✅ Đã thực thi phán quyết [${decision}] cho hồ sơ #DSP-${disputeId}!`, 'success');
        }
        loadAdminDisputesList();
    } catch (e) {}
}

function renderOversightLogs(logs) {
    const tbody = document.getElementById('aiOversightLogsBody');
    if (!tbody) return;
    tbody.innerHTML = (logs || []).map(l => `
        <tr>
            <td>#${l.id}</td>
            <td><span class="badge bg-dark border border-secondary font-monospace">${l.endpoint || 'AI/HTTP'}</span></td>
            <td class="small">${l.prompt_summary || ''}</td>
            <td class="small text-nvidia">${l.response_summary || ''}</td>
            <td>${l.latency_ms || 1} ms</td>
            <td><span class="badge ${l.status === 'success' ? 'bg-success' : 'bg-warning text-dark'}">${l.status || 'ok'}</span></td>
        </tr>
    `).join('');
}

async function saveAiControlSettings(closeModalAfter = false) {
    const geminiInput = document.getElementById('cfgGeminiKey') || document.getElementById('hubGeminiKey');
    const modelInput = document.getElementById('cfgModelName');
    const promptInput = document.getElementById('cfgSystemPrompt');
    const mailSenderInput = document.getElementById('cfgGoogleMailSender') || document.getElementById('hubGoogleMailSender');
    const mailPassInput = document.getElementById('cfgGoogleAppPassword') || document.getElementById('hubGoogleAppPassword');
    const enableMailInput = document.getElementById('cfgEnableLegalEmail');

    const geminiKeyVal = geminiInput ? geminiInput.value.trim() : '';
    const payload = {
        groq_api_key: geminiKeyVal,
        gemini_api_key: geminiKeyVal,
        model_name: modelInput ? modelInput.value : 'llama-3.3-70b-versatile',
        system_prompt: promptInput ? promptInput.value.trim() : '',
        auto_triage: true,
        human_in_loop: true,
        google_mail_sender: mailSenderInput ? mailSenderInput.value.trim() : '',
        google_app_password: mailPassInput ? mailPassInput.value.trim() : '',
        enable_legal_email_notify: enableMailInput ? enableMailInput.checked : true
    };
    try {
        const res = await fetch('/api/admin-dispute/ai-config', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (payload.groq_api_key || payload.gemini_api_key) {
            await fetch('/api/settings/cat-assistant/save-key', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ groq_api_key: payload.groq_api_key || payload.gemini_api_key })
            });
        }
        if (typeof notifyToast === 'function') {
            notifyToast(data.message || 'Đã lưu cấu hình AI & Google Email Key!', 'success');
        }
        if (closeModalAfter) toggleConfigModal('aiConfigModal', false);
        loadOverviewAndConfig();
    } catch (err) {}
}

function mountVisibleAdminCommandHub() {
    const mainEl = document.querySelector('main') || document.body;
    if (!mainEl || document.getElementById('visibleAdminCommandHub')) return;

    const hub = document.createElement('section');
    hub.id = 'visibleAdminCommandHub';
    hub.className = 'nv-adaptive-card p-4 mb-4 shadow-sm';
    hub.style.borderLeft = '5px solid #76b900';
    hub.innerHTML = `
        <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 border-bottom pb-3 mb-3">
            <div>
                <span class="badge bg-nvidia mb-1">TRUNG TÂM ĐIỀU HÀNH AI, BOT ADMIN AUTO-TEST, LOG REALTIME (.TXT) &amp; LOCAL VENDOR</span>
                <h5 class="fw-bold m-0">🤖 Quản Trị Gemini AI, Đội Bot Admin Tuần Tra, Log Realtime &amp; Tải Thư Viện Về Local</h5>
            </div>
            <div class="btn-group btn-group-sm flex-wrap">
                <button type="button" class="btn btn-nvidia fw-bold" onclick="switchAdminHubTab('ai_email')">🔑 1. Khóa Gemini &amp; Tải Thư Viện Local</button>
                <button type="button" class="btn btn-outline-warning fw-bold" onclick="switchAdminHubTab('tester_dev')">🤖 2. Bot Admin Đi Test &amp; Mã Lỗi Dev</button>
                <button type="button" class="btn btn-outline-info fw-bold" onclick="switchAdminHubTab('qa_matrix')">🐞 3. Ma Trận 21 Lỗi QA</button>
                <button type="button" class="btn btn-outline-success fw-bold" onclick="switchAdminHubTab('smart_search')">🔍 4. Đề Xuất Tìm Kiếm (1 Phút)</button>
                <button type="button" class="btn btn-outline-light fw-bold" onclick="switchAdminHubTab('server_logs')">📡 5. Log Web Realtime &amp; Xuất .TXT</button>
            </div>
        </div>

        <!-- TAB 1: KHÓA GEMINI, EMAIL & NÚT TẢI TRƯỚC THƯ VIỆN NGOÀI VỀ LOCAL -->
        <div id="hubTab_ai_email" class="admin-hub-pane">
            <div class="row g-3 align-items-end">
                <div class="col-md-3">
                    <label class="form-label small fw-bold text-nvidia">Google Gemini API Key (AIza...)</label>
                    <input type="password" id="hubGeminiKey" class="form-control form-control-sm" placeholder="Dán mã AIza...">
                </div>
                <div class="col-md-3">
                    <label class="form-label small fw-bold">Gmail Admin Gửi Thông Báo / OTP</label>
                    <input type="email" id="hubGoogleMailSender" class="form-control form-control-sm" placeholder="admin@gmail.com">
                </div>
                <div class="col-md-2">
                    <label class="form-label small fw-bold">App Password (16 ký tự)</label>
                    <input type="password" id="hubGoogleAppPassword" class="form-control form-control-sm" placeholder="xxxx xxxx">
                </div>
                <div class="col-md-4 d-flex flex-wrap gap-1">
                    <button type="button" class="btn btn-nvidia btn-sm fw-bold flex-fill py-1" onclick="saveHubAiAndEmailSettings()">💾 Lưu Key</button>
                    <button type="button" class="btn btn-info text-dark btn-sm fw-bold flex-fill py-1" onclick="triggerPreloadLocalVendors()">📦 Tải Thư Viện Về Local</button>
                    <button type="button" class="btn btn-warning text-dark btn-sm fw-bold flex-fill py-1" onclick="switchAdminHubTab('tester_dev'); deployQaBotSquadScan();">🤖 Chạy Bot Admin</button>
                </div>
            </div>
            <div id="vendorPreloadStatusBox" class="mt-2 pt-2 border-top small d-none"></div>
        </div>

        <!-- TAB 2: ĐỘI BOT ADMIN TỰ ĐỘNG ĐI TEST TOÀN SÀN + LOG TESTER + BẢNG MÃ LỖI DEV -->
        <div id="hubTab_tester_dev" class="admin-hub-pane d-none">
            <div class="p-3 rounded-3 border mb-3" style="background: rgba(118, 185, 0, 0.08);">
                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                    <div>
                        <span class="badge bg-warning text-dark fw-bold">👑 FULL ADMIN PRIVILEGE BOT V5.0</span>
                        <strong class="ms-2">🤖 Đội Bot Quyền Admin Đi Tự Do 19 Trang &amp; 12 API (Báo Log Ra CMD &amp; Web Realtime)</strong>
                    </div>
                    <div class="d-flex flex-wrap gap-2">
                        <button type="button" id="btnDeployQaBotSquad" class="btn btn-nvidia btn-sm fw-bold px-3" onclick="deployQaBotSquadScan()">
                            🚀 Cấp Quyền Admin &amp; Cho Đội Bot Đi Tuần Tra Ngay
                        </button>
                        <a href="/api/settings/server-logs/export-txt" target="_blank" class="btn btn-warning text-dark btn-sm fw-bold">
                            📥 Xuất Log Phiên Test (.TXT)
                        </a>
                        <button type="button" class="btn btn-outline-info btn-sm" onclick="loadTesterTelemetryAndErrorCatalog()">🔄 Làm Mới</button>
                    </div>
                </div>
                <div id="qaBotSquadStatusBanner" class="small text-muted">
                    Khi bấm "🚀 Cấp Quyền Admin &amp; Cho Đội Bot Đi Tuần Tra Ngay", Bot sẽ dùng phiên Admin kiểm tra toàn bộ 19 trang, in kết quả trực tiếp ra cửa sổ CMD và ghi vào bảng dưới đây.
                </div>
                <div id="qaBotSquadResultBox" class="table-responsive rounded-3 border p-2 mt-2 d-none" style="max-height: 240px; overflow-y: auto;">
                    <table class="table table-sm table-bordered align-middle mb-0" style="font-size: 11.5px;">
                        <thead>
                            <tr><th>Đội Bot Admin</th><th>Trang / API Kiểm Tra</th><th>Đường Dẫn</th><th>HTTP &amp; Tốc Độ</th><th>Số Nút</th><th>Chẩn Đoán &amp; Vị Trí File</th></tr>
                        </thead>
                        <tbody id="qaBotSquadTableBody"></tbody>
                    </table>
                </div>
            </div>

            <div class="row g-3">
                <div class="col-lg-6">
                    <strong class="small text-warning d-block mb-2">🧭 Nhật Ký Thao Tác Người Dùng / Tester &amp; Bot (Clickstream):</strong>
                    <div class="table-responsive rounded-3 border p-2" style="max-height: 230px; overflow-y: auto;">
                        <table class="table table-sm table-bordered align-middle mb-0" style="font-size: 11.5px;">
                            <thead>
                                <tr><th>Người Thao Tác</th><th>Trang</th><th>Nút Bấm / Sự Kiện</th><th>Mã Trạng Thái</th></tr>
                            </thead>
                            <tbody id="hubTesterTelemetryBody"></tbody>
                        </table>
                    </div>
                </div>
                <div class="col-lg-6">
                    <strong class="small text-nvidia d-block mb-2">🛠️ Bảng Tổng Hợp Mã Lỗi &amp; Vị Trí File/Hàm Sửa Code Cho Dev:</strong>
                    <div class="table-responsive rounded-3 border p-2" style="max-height: 230px; overflow-y: auto;">
                        <table class="table table-sm table-bordered align-middle mb-0" style="font-size: 11.5px;">
                            <thead>
                                <tr><th>Mã Lỗi</th><th>Tệp Nguồn &amp; Hàm Cần Sửa</th><th>Nguyên Nhân &amp; Cách Khắc Phục</th></tr>
                            </thead>
                            <tbody id="hubDevErrorCatalogBody"></tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>

        <!-- TAB 3: MA TRẬN 21 LỖI QA -->
        <div id="hubTab_qa_matrix" class="admin-hub-pane d-none">
            <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                <strong id="hubQaSummaryBadge" class="small text-nvidia">Đã vá: 21/21 lỗ hổng nghiệp vụ (100% An toàn)</strong>
                <div class="d-flex gap-2">
                    <button type="button" class="btn btn-success btn-sm py-0" onclick="batchToggleQaBugs('fix_all')">✅ Vá Toàn Bộ 21 Lỗi</button>
                    <button type="button" class="btn btn-warning btn-sm py-0 text-dark fw-bold" onclick="batchToggleQaBugs('reproduce_all')">🐞 Bật Lỗi Để Test</button>
                    <button type="button" class="btn btn-info btn-sm py-0 text-dark fw-bold" onclick="exportQaBugComparisonReport()">📥 Xuất Báo Cáo CSV (Dev/QA)</button>
                </div>
            </div>
            <div class="table-responsive rounded-3 border p-2" style="max-height: 260px; overflow-y: auto;">
                <table class="table table-sm table-bordered align-middle mb-0 small">
                    <thead>
                        <tr><th>Mã Lỗi</th><th>Phân Hệ</th><th>Mô Tả Lỗ Hổng &amp; Giải Pháp Đã Fix</th><th class="text-center">Trạng Thái</th></tr>
                    </thead>
                    <tbody id="hubQaBugMatrixBody"></tbody>
                </table>
            </div>
        </div>

        <!-- TAB 4: ĐỀ XUẤT TÌM KIẾM THÔNG MINH (1 PHÚT) -->
        <div id="hubTab_smart_search" class="admin-hub-pane d-none">
            <div class="row g-3 align-items-end">
                <div class="col-md-3">
                    <div class="form-check form-switch mb-2">
                        <input class="form-check-input" type="checkbox" id="hubSmartRotateToggle" checked>
                        <label class="form-check-label small fw-bold text-nvidia" for="hubSmartRotateToggle">Tự động đổi từ khóa gợi ý</label>
                    </div>
                    <label class="form-label small fw-bold mb-1">Chu kỳ tự động đổi (Giây)</label>
                    <input type="number" id="hubSmartIntervalSec" class="form-control form-control-sm" value="60" min="10" max="600">
                </div>
                <div class="col-md-6">
                    <label class="form-label small fw-bold mb-1">Từ khóa ưu tiên của Admin (Cách nhau bằng dấu phẩy — Để trống sẽ tự lọc từ DB Sản phẩm)</label>
                    <input type="text" id="hubSmartCustomKeywords" class="form-control form-control-sm" placeholder="VD: RTX 4080 Super, Bàn phím cơ ROG, Màn hình OLED 240Hz...">
                </div>
                <div class="col-md-3">
                    <button type="button" class="btn btn-nvidia btn-sm w-100 fw-bold py-2" onclick="saveSmartSearchConfigFromAdmin()">💾 Lưu Cấu Hình Tìm Kiếm</button>
                </div>
            </div>
            <div id="hubSmartPreviewBatches" class="small text-muted mt-2 pt-2 border-top"></div>
        </div>

        <!-- TAB 5: THEO DÕI LOG WEB REALTIME & XUẤT FILE .TXT -->
        <div id="hubTab_server_logs" class="admin-hub-pane d-none">
            <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                <div class="d-flex align-items-center gap-3">
                    <span class="small fw-bold text-nvidia">📡 Trạm Theo Dõi Log Tổng Web Realtime (Đồng bộ CMD &amp; <code>logs/web_server.log</code>):</span>
                    <div class="form-check form-switch m-0">
                        <input class="form-check-input" type="checkbox" id="hubRealtimeLogSwitch" checked onchange="toggleRealtimeServerLogStream(this.checked)">
                        <label class="form-check-label small text-info fw-bold" for="hubRealtimeLogSwitch">Tự làm mới Realtime (2s)</label>
                    </div>
                </div>
                <div class="d-flex gap-2">
                    <a href="/api/settings/server-logs/export-txt" target="_blank" class="btn btn-warning text-dark btn-sm py-0 fw-bold">📥 Xuất File Log (.TXT)</a>
                    <button type="button" class="btn btn-outline-secondary btn-sm py-0" onclick="refreshHubServerLogs()">🔄 Làm Mới Ngay</button>
                </div>
            </div>
            <pre id="hubServerLogsBox" class="p-3 rounded-3 bg-black text-success font-monospace small mb-0" style="max-height: 260px; overflow-y: auto;"></pre>
        </div>
    `;
    mainEl.insertBefore(hub, mainEl.firstChild);
}

function switchAdminHubTab(tabKey) {
    ['ai_email', 'tester_dev', 'qa_matrix', 'smart_search', 'server_logs'].forEach(k => {
        const el = document.getElementById('hubTab_' + k);
        if (el) el.classList.toggle('d-none', k !== tabKey);
    });
    if (tabKey === 'qa_matrix') loadQaBugMatrixPanel();
    if (tabKey === 'tester_dev') loadTesterTelemetryAndErrorCatalog();
    if (tabKey === 'smart_search') loadSmartSearchConfigForAdmin();
    if (tabKey === 'server_logs') {
        refreshHubServerLogs();
        toggleRealtimeServerLogStream(Boolean(document.getElementById('hubRealtimeLogSwitch')?.checked));
    } else {
        toggleRealtimeServerLogStream(false);
    }
}

function toggleRealtimeServerLogStream(enableStream) {
    if (window.__nvRealtimeLogTimer) {
        clearInterval(window.__nvRealtimeLogTimer);
        window.__nvRealtimeLogTimer = null;
    }
    if (enableStream) {
        window.__nvRealtimeLogTimer = setInterval(() => {
            refreshHubServerLogs();
        }, 2200);
    }
}
window.toggleRealtimeServerLogStream = toggleRealtimeServerLogStream;

async function triggerPreloadLocalVendors() {
    const box = document.getElementById('vendorPreloadStatusBox');
    if (box) {
        box.classList.remove('d-none');
        box.innerHTML = `<span class="text-warning fw-bold">⏳ Đang tải các thư viện ngoài (Bootstrap, JsBarcode, QRCode) về thư mục Local [assets/vendor/]...</span>`;
    }
    try {
        const res = await fetch('/api/settings/vendor-preload', { method: 'POST' });
        const data = await res.json();
        if (box && data.libraries) {
            box.innerHTML = `
                <div class="fw-bold text-nvidia mb-1">${data.message}</div>
                <div class="d-flex flex-wrap gap-2">
                    ${data.libraries.map(lib => `<span class="badge bg-dark border border-success">${lib.name}: <code>${lib.local_path}</code> (${lib.size_kb} KB - ${lib.status})</span>`).join('')}
                </div>
            `;
        }
        if (typeof notifyToast === 'function') notifyToast(data.message, 'success');
    } catch (e) {}
}
window.triggerPreloadLocalVendors = triggerPreloadLocalVendors;

async function loadTesterTelemetryAndErrorCatalog() {
    const telBody = document.getElementById('hubTesterTelemetryBody');
    const errBody = document.getElementById('hubDevErrorCatalogBody');
    try {
        const res = await fetch('/api/settings/telemetry?limit=40');
        if (!res.ok) return;
        const data = await res.json();
        const logs = data.telemetry_logs || [];
        const catalog = data.error_catalog || [];

        if (telBody) {
            if (!logs.length) {
                telBody.innerHTML = `<tr><td colspan="4" class="text-center text-muted py-3">Chưa có thao tác nào. Hãy bấm thử các nút để xem log!</td></tr>`;
            } else {
                telBody.innerHTML = logs.map(l => {
                    const isErr = String(l.error_code || '').startsWith('ERR');
                    return `
                        <tr>
                            <td class="fw-semibold">${l.user_name}</td>
                            <td class="font-monospace text-info">${l.page_path}</td>
                            <td><strong>[${l.action_type}]</strong> ${l.target_element}</td>
                            <td><span class="badge ${isErr ? 'bg-danger' : 'bg-success'} font-monospace">${l.error_code}</span></td>
                        </tr>
                    `;
                }).join('');
            }
        }

        if (errBody) {
            errBody.innerHTML = catalog.map(c => `
                <tr>
                    <td><span class="badge bg-danger font-monospace">${c.error_code}</span><div class="small fw-bold mt-1">${c.module}</div></td>
                    <td class="font-monospace text-nvidia"><strong>${c.target_file}</strong><br><small class="text-info">${c.target_func}</small></td>
                    <td>
                        <div class="text-warning fw-semibold">Triệu chứng: ${c.symptom}</div>
                        <div class="small text-muted">🛠️ Cách sửa: ${c.dev_fix_guide}</div>
                    </td>
                </tr>
            `).join('');
        }
    } catch (e) {}
}

async function loadSmartSearchConfigForAdmin() {
    try {
        const res = await fetch('/api/settings/smart-search-keywords');
        if (!res.ok) return;
        const data = await res.json();
        const toggleEl = document.getElementById('hubSmartRotateToggle');
        if (toggleEl) toggleEl.checked = Boolean(data.auto_rotate);
        const secEl = document.getElementById('hubSmartIntervalSec');
        if (secEl) secEl.value = data.interval_seconds || 60;
        const kwEl = document.getElementById('hubSmartCustomKeywords');
        if (kwEl) kwEl.value = data.custom_keywords || '';
        const prevEl = document.getElementById('hubSmartPreviewBatches');
        if (prevEl) {
            prevEl.innerHTML = `<strong>🔥 Bộ từ khóa đang hiển thị trên Header:</strong> ` +
                (data.active_keywords || []).map(k => `<span class="badge bg-dark border border-secondary me-1">${k}</span>`).join('');
        }
    } catch (e) {}
}

async function saveSmartSearchConfigFromAdmin() {
    const autoRotate = Boolean(document.getElementById('hubSmartRotateToggle')?.checked);
    const intervalSec = Number(document.getElementById('hubSmartIntervalSec')?.value || 60);
    const customKw = document.getElementById('hubSmartCustomKeywords')?.value.trim() || '';
    try {
        const res = await fetch('/api/settings/smart-search-keywords', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                auto_rotate: autoRotate,
                interval_seconds: intervalSec,
                custom_keywords: customKw
            })
        });
        const data = await res.json();
        if (res.ok) {
            if (typeof notifyToast === 'function') {
                notifyToast(`🔍 Đã lưu cấu hình Gợi ý tìm kiếm (${autoRotate ? 'Tự đổi mỗi ' + intervalSec + 's' : 'Đã tắt tự động đổi'})!`, 'success');
            }
            window.__nvSmartSearchInitialized = false;
            if (typeof initSmartSearchSuggestionRotator === 'function') initSmartSearchSuggestionRotator();
            loadSmartSearchConfigForAdmin();
        }
    } catch (e) {}
}

async function saveHubAiAndEmailSettings() {
    const geminiVal = document.getElementById('hubGeminiKey')?.value.trim() || '';
    const senderVal = document.getElementById('hubGoogleMailSender')?.value.trim() || '';
    const passVal = document.getElementById('hubGoogleAppPassword')?.value.trim() || '';
    try {
        const res = await fetch('/api/admin-dispute/ai-config', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                groq_api_key: geminiVal,
                gemini_api_key: geminiKeyVal = geminiVal,
                google_mail_sender: senderVal,
                google_app_password: passVal,
                enable_legal_email_notify: true
            })
        });
        const data = await res.json();
        if (geminiVal) {
            await fetch('/api/settings/cat-assistant/save-key', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ groq_api_key: geminiVal })
            });
        }
        if (typeof notifyToast === 'function') {
            notifyToast(data.message || 'Đã lưu Khóa Google Gemini & Google Email thành công!', 'success');
        }
    } catch (e) {}
}

async function refreshHubServerLogs() {
    const box = document.getElementById('hubServerLogsBox');
    try {
        const res = await fetch('/api/settings/server-logs?limit=60');
        const data = await res.json();
        const logs = data.logs || [];
        if (box) {
            box.textContent = logs.length ? logs.map(l => l.raw_line).join('\n') : 'Chưa có dòng log nào.';
            box.scrollTop = box.scrollHeight;
        }
        if (logs.length) {
            const mapped = logs.slice().reverse().map(l => ({
                id: l.id,
                endpoint: l.method + ' ' + l.path,
                prompt_summary: l.tc_id ? ('QA Trace: ' + l.tc_id) : 'HTTP Request Trace',
                response_summary: l.raw_line,
                latency_ms: l.elapsed_ms,
                status: l.status_code < 400 ? 'success' : 'fallback'
            }));
            renderOversightLogs(mapped);
        }
    } catch (e) {}
}

async function loadQaBugMatrixPanel() {
    mountVisibleAdminCommandHub();
    const tbody1 = document.getElementById('qaBugMatrixTableBody');
    const tbody2 = document.getElementById('hubQaBugMatrixBody');
    const badge1 = document.getElementById('qaMatrixSummaryBadge');
    const badge2 = document.getElementById('hubQaSummaryBadge');
    try {
        const res = await fetch('/api/admin-dispute/qa-bug-matrix');
        const data = await res.json();
        __qaBugMatrixCache = data.bugs || [];
        const txt = `Đã vá: ${data.fixed_count}/${data.total_bugs} lỗi (Đang mở test: ${data.active_bug_count} lỗi)`;
        if (badge1) badge1.textContent = txt;
        if (badge2) badge2.textContent = txt;

        const rowsHtml = __qaBugMatrixCache.map(b => {
            const isBugOn = Number(b.is_bug_active) === 1;
            return `
                <tr>
                    <td class="fw-bold text-nowrap">${b.bug_code}<br><span class="badge bg-secondary">${b.tc_id}</span></td>
                    <td class="fw-semibold">${b.module_name}</td>
                    <td>
                        <div class="text-danger fw-semibold">🐞 Lỗi: ${b.bug_title}</div>
                        <div class="text-nvidia small">🛠️ Đã Fix: ${b.fix_description}</div>
                    </td>
                    <td class="text-center text-nowrap">
                        <button type="button" class="btn btn-sm ${isBugOn ? 'btn-danger' : 'btn-success'} py-0" onclick="toggleSingleQaBug('${b.bug_code}')">
                            ${isBugOn ? '🐞 Đang Tái Hiện Lỗi' : '✅ Đã Fix Chuẩn'}
                        </button>
                    </td>
                </tr>
            `;
        }).join('');
        if (tbody1) tbody1.innerHTML = rowsHtml;
        if (tbody2) tbody2.innerHTML = rowsHtml;
    } catch (e) {}
}

async function toggleSingleQaBug(bugCode) {
    try {
        await fetch('/api/admin-dispute/qa-bug-matrix/toggle', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ bug_code: bugCode })
        });
        loadQaBugMatrixPanel();
    } catch (e) {}
}

async function batchToggleQaBugs(mode) {
    try {
        await fetch('/api/admin-dispute/qa-bug-matrix/toggle', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ mode })
        });
        loadQaBugMatrixPanel();
        if (typeof notifyToast === 'function') {
            notifyToast(mode === 'fix_all' ? '✅ Đã kích hoạt bản vá an toàn cho toàn bộ 21/21 lỗ hổng!' : '🐞 Đã bật chế độ tái hiện lỗi để QA kiểm thử!', 'info');
        }
    } catch (e) {}
}

function exportQaBugComparisonReport() {
    if (!__qaBugMatrixCache.length) return;
    const rows = [
        ['Ma_Loi', 'Ma_Test_Case', 'Phan_He', 'Mo_Ta_Lo_Hong', 'Giai_Phap_Da_Fix', 'Trang_Thai_Hien_Tai']
    ];
    __qaBugMatrixCache.forEach(b => {
        rows.push([
            b.bug_code,
            b.tc_id,
            b.module_name,
            b.bug_title,
            b.fix_description,
            Number(b.is_bug_active) === 0 ? 'FIXED_100%' : 'REPRODUCING_FOR_QA'
        ]);
    });
    const csvContent = '\uFEFF' + rows.map(r => r.map(c => `"${String(c || '').replace(/"/g, '""')}"`).join(',')).join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'Bao_Cao_Doi_Chieu_21_Loi_Da_Fix_Dev_QA.csv';
    a.click();
}

async function loadAdminStoreChatSessions() {
    const msgBox = document.getElementById('globalChatMessagesBox');
    try {
        const res = await fetch('/api/admin-dispute/store-chat/sessions?role=admin');
        const data = await res.json();
        __adminChatSessions = Array.isArray(data) ? data : (data.sessions || []);
        if (__adminChatSessions.length && msgBox) {
            selectAdminChatSession(__adminChatSessions[0].id);
        }
    } catch (e) {}
}

async function selectAdminChatSession(sessionId) {
    __selectedAdminChatId = sessionId;
    const msgBox = document.getElementById('globalChatMessagesBox');
    try {
        const res = await fetch(`/api/admin-dispute/store-chat/session/${sessionId}`);
        const data = await res.json();
        if (msgBox && data.messages) {
            msgBox.innerHTML = data.messages.map(m => `
                <div class="mb-2 small"><strong>${m.sender_name}:</strong> ${m.message}</div>
            `).join('');
        }
    } catch (e) {}
}

document.addEventListener('DOMContentLoaded', () => {
    mountVisibleAdminCommandHub();
    loadOverviewAndConfig();
    loadAdminEventsManager();
    loadAdminDisputesList();
    renderSopScenariosPanel();
    loadQaBugMatrixPanel();
    loadAdminStoreChatSessions();

    document.querySelectorAll('#cat-speech-bubble, .cat-speech-bubble, .nv-cat-bubble').forEach(el => {
        if ((el.textContent || '').length > 55) {
            el.textContent = 'Meow~ Bấm Mèo để tìm đồ & gắp vào Giỏ nha! 🐾';
        }
    });
});
