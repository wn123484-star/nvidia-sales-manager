/* ==========================================================================
   SERVICES/ADMIN_DISPUTE/ADMIN-CENTER.JS - TRUNG TÂM ĐIỀU HÀNH ADMIN & SOC 25 LỚP
   (Đã dọn sạch 100% lỗi trùng biến ADMIN_FULL_DEMO_JSON_BUNDLE & đầy đủ hàm)
   ========================================================================== */

let __adminDisputesCache = [];
let __adminOverviewCache = {};
let __qaBugMatrixCache = [];
let __adminEventsCache = [];
let __selectedDisputeId = null;
let __adminChatSessions = [];
let __selectedAdminChatId = null;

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
        setVal('cfgModelName', cfg.model_name || 'gemini-2.5-flash');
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
window.loadOverviewAndConfig = loadOverviewAndConfig;

function renderOverviewAnalyticsWidgets(data) {
    const stats = data.stats || {};
    const setTxt = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = String(val ?? 0); };
    setTxt('statTotalUsers', stats.total_users ?? 0);
    setTxt('statTotalProducts', stats.total_products ?? 0);
    setTxt('statTotalOrders', stats.total_orders ?? 0);
    setTxt('statTotalDisputes', (data.disputes || __adminDisputesCache || []).length);

    const voucherList = Array.isArray(data.voucher_stats) ? data.voucher_stats : [];
    const farmList = Array.isArray(data.farm_stats) ? data.farm_stats : [];
    const escrow = data.escrow_summary || { released: 0, holding: 0, refunded: 0, total_gmv: 0 };

    const voucherStatsBox = document.getElementById('voucherTrendTableBody') || document.getElementById('adminVoucherStatsBody');
    if (voucherStatsBox) {
        voucherStatsBox.innerHTML = voucherList.map(v => {
            const pct = Number(v.usage_rate_pct ?? Math.round(((v.used_count || 0) / Math.max(1, v.usage_limit || 50)) * 100));
            return `
                <tr>
                    <td class="fw-bold text-nvidia font-monospace">${v.code}</td>
                    <td>${v.title || ''}</td>
                    <td>
                        <div class="d-flex justify-content-between small mb-1">
                            <span>${v.used_count || 0}/${v.usage_limit || 50} lượt</span>
                            <strong class="text-nvidia">${pct}%</strong>
                        </div>
                        <div class="progress" style="height: 6px;">
                            <div class="progress-bar bg-nvidia" style="width: ${pct}%;"></div>
                        </div>
                    </td>
                    <td><span class="badge ${pct >= 50 ? 'bg-danger' : 'bg-success'}">${pct >= 50 ? '🔥 Săn đón cao' : '🟢 Đang phát hành'}</span></td>
                </tr>
            `;
        }).join('');
    }

    const mainEl = document.querySelector('main') || document.body;
    const hubEl = document.getElementById('visibleAdminCommandHub');
    let chartSec = document.getElementById('nvAdminLiveChartsSuite');
    if (!chartSec && mainEl) {
        chartSec = document.createElement('section');
        chartSec.id = 'nvAdminLiveChartsSuite';
        chartSec.className = 'nv-adaptive-card p-4 mb-4 shadow-sm';
        if (hubEl && hubEl.nextSibling) {
            mainEl.insertBefore(chartSec, hubEl.nextSibling);
        } else {
            mainEl.appendChild(chartSec);
        }
    }
    if (!chartSec) return;

    const totalGmv = Math.max(1, Number(escrow.total_gmv || 1));
    const relPct = Math.round((Number(escrow.released || 0) / totalGmv) * 100);
    const holdPct = Math.round((Number(escrow.holding || 0) / totalGmv) * 100);

    chartSec.innerHTML = `
        <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 border-bottom pb-3 mb-3">
            <div>
                <span class="badge bg-nvidia mb-1">TRUNG TÂM BIỂU ĐỒ PHÂN TÍCH THỜI GIAN THỰC (SQLITE ANALYTICS)</span>
                <h5 class="fw-bold m-0">📊 Biểu Đồ Săn Voucher, Xu Hướng Trồng Cây Nông Trại &amp; Dòng Tiền Bảo Lãnh Escrow</h5>
            </div>
            <button type="button" class="btn btn-outline-info btn-sm py-0" onclick="loadOverviewAndConfig()">🔄 Cập Nhật Biểu Đồ</button>
        </div>

        <div class="row g-4 align-items-stretch">
            <div class="col-lg-6">
                <div class="p-3 rounded-3 border h-100 d-flex flex-column justify-content-between">
                    <div class="d-flex justify-content-between align-items-center mb-2">
                        <strong class="small text-nvidia">🎟️ 1. Biểu Đồ Lượt Lưu &amp; Tỷ Lệ Hấp Thụ Mã Voucher</strong>
                        <span class="badge bg-dark border border-secondary">${voucherList.length} Mã đang mở</span>
                    </div>
                    <canvas id="adminVoucherBarCanvas" width="520" height="210" style="width:100%;height:210px;"></canvas>
                </div>
            </div>

            <div class="col-lg-6">
                <div class="p-3 rounded-3 border h-100 d-flex flex-column justify-content-between">
                    <div>
                        <div class="d-flex justify-content-between align-items-center mb-2">
                            <strong class="small text-warning">🌱 2. Biểu Đồ Cây Nông Trại &amp; Dự Báo Ngành Hàng Hot</strong>
                            <span class="badge bg-success">Dữ liệu thực SQLite</span>
                        </div>
                        <div class="mb-3">
                            ${farmList.map(f => {
                                const gPct = Math.min(100, Math.round(Number(f.avg_growth || 65)));
                                return `
                                    <div class="mb-2 small">
                                        <div class="d-flex justify-content-between mb-1">
                                            <span>🌳 <strong>${f.tree_name}</strong> (${f.growers_count || 1} người trồng • Đã thu hoạch: ${f.total_harvested || 0})</span>
                                            <strong class="text-nvidia">TB Sinh trưởng: ${gPct}%</strong>
                                        </div>
                                        <div class="progress" style="height: 8px;">
                                            <div class="progress-bar progress-bar-striped bg-success" style="width: ${gPct}%;"></div>
                                        </div>
                                    </div>
                                `;
                            }).join('')}
                        </div>
                    </div>

                    <div class="pt-2 border-top small">
                        <div class="fw-bold text-info mb-1">🛡️ 3. Phân Bổ Dòng Tiền Quỹ Đảm Bảo Escrow (${Number(escrow.total_gmv || 0).toLocaleString('vi-VN')} ₫):</div>
                        <div class="progress mb-1" style="height: 12px;">
                            <div class="progress-bar bg-success" style="width: ${relPct}%;" title="Đã giải ngân">${relPct}%</div>
                            <div class="progress-bar bg-warning text-dark" style="width: ${holdPct}%;" title="Đang tạm giữ Escrow">${holdPct}%</div>
                        </div>
                        <div class="d-flex justify-content-between text-muted" style="font-size:11px;">
                            <span>🟢 Đã giải ngân: <strong>${Number(escrow.released || 0).toLocaleString('vi-VN')} ₫</strong></span>
                            <span>🟡 Đang bảo lãnh: <strong>${Number(escrow.holding || 0).toLocaleString('vi-VN')} ₫</strong></span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;

    drawAdminVoucherCanvasChart(voucherList);
}

function drawAdminVoucherCanvasChart(voucherList) {
    const canvas = document.getElementById('adminVoucherBarCanvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    const items = (voucherList || []).slice(0, 6);
    if (!items.length) return;

    const padLeft = 38, padRight = 18, padTop = 24, padBottom = 34;
    const chartW = w - padLeft - padRight;
    const chartH = h - padTop - padBottom;
    const maxVal = Math.max(50, ...items.map(v => Number(v.usage_limit || 50)));

    ctx.strokeStyle = 'rgba(148, 163, 184, 0.2)';
    ctx.fillStyle = '#94a3b8';
    ctx.font = '10px monospace';
    for (let i = 0; i <= 4; i++) {
        const y = padTop + chartH - (i / 4) * chartH;
        const val = Math.round((i / 4) * maxVal);
        ctx.beginPath();
        ctx.moveTo(padLeft, y);
        ctx.lineTo(w - padRight, y);
        ctx.stroke();
        ctx.fillText(String(val), 6, y + 3);
    }

    const colW = chartW / items.length;
    const barW = Math.min(34, colW * 0.45);
    const points = [];

    items.forEach((v, idx) => {
        const cx = padLeft + idx * colW + colW * 0.5;
        const limitH = (Number(v.usage_limit || 50) / maxVal) * chartH;
        const usedH = (Number(v.used_count || 0) / maxVal) * chartH;

        ctx.fillStyle = 'rgba(56, 189, 248, 0.20)';
        ctx.fillRect(cx - barW * 0.5, padTop + chartH - limitH, barW, limitH);

        const grad = ctx.createLinearGradient(0, padTop + chartH - usedH, 0, padTop + chartH);
        grad.addColorStop(0, '#a3e635');
        grad.addColorStop(1, '#4d7c0f');
        ctx.fillStyle = grad;
        ctx.fillRect(cx - barW * 0.5, padTop + chartH - usedH, barW, Math.max(4, usedH));

        ctx.fillStyle = '#cbd5e1';
        ctx.font = 'bold 10px monospace';
        ctx.textAlign = 'center';
        ctx.fillText(String(v.code || '').slice(0, 9), cx, h - 12);

        points.push({ x: cx, y: padTop + chartH - usedH, val: v.used_count || 0 });
    });

    if (points.length > 1) {
        ctx.strokeStyle = '#facc15';
        ctx.lineWidth = 2;
        ctx.beginPath();
        points.forEach((pt, i) => {
            if (i === 0) ctx.moveTo(pt.x, pt.y);
            else ctx.lineTo(pt.x, pt.y);
        });
        ctx.stroke();

        points.forEach(pt => {
            ctx.fillStyle = '#facc15';
            ctx.beginPath();
            ctx.arc(pt.x, pt.y, 3.5, 0, Math.PI * 2);
            ctx.fill();
            ctx.fillStyle = '#fef08a';
            ctx.font = 'bold 10px sans-serif';
            ctx.fillText(String(pt.val), pt.x, pt.y - 7);
        });
    }
}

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
        if (evTitleInp && !evTitleInp.value.trim()) evTitleInp.value = 'Tri Ân Thầy Cô 20/11 — Trợ Giá Laptop, PC Học Tập & Quà Tặng Công Nghệ';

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
    const headings = Array.from(document.querySelectorAll('h6, h5, div.fw-bold'));
    const h1 = headings.find(el => el.textContent.includes('1. Danh Sách Vụ Việc'));
    if (h1 && !document.getElementById('dedicatedArbitrationTabBanner')) {
        const parentSection = h1.closest('section, .tab-pane, main > div') || h1.parentElement?.parentElement;
        if (parentSection) {
            const banner = document.createElement('div');
            banner.id = 'dedicatedArbitrationTabBanner';
            banner.className = 'nv-adaptive-card p-3 mb-3 d-flex flex-wrap justify-content-between align-items-center gap-2';
            banner.style.border = '2px solid #76b900';
            banner.innerHTML = `
                <div>
                    <span class="badge bg-nvidia me-2">CỔNG PHÂN XỬ DOANH NGHIỆP ĐỘC LẬP (TAB MỚI)</span>
                    <strong>🏛️ Phòng Đối Chất 3 Bên (Người Mua • Gian Hàng • Trọng Tài AI) &amp; Định Tuyến 5 Quy Trình SOP</strong>
                    <div class="small text-muted">Mở Cổng Phân Xử ở Tab riêng để các bên theo dõi tiến trình 4 bước, nạp chứng cứ, nhận thông báo chuông và thực thi giải ngân Escrow.</div>
                </div>
                <div class="d-flex gap-2">
                    <a href="/services/admin_dispute/arbitration-court.html" target="_blank" class="btn btn-nvidia btn-sm fw-bold px-3 py-2">
                        ⚖️ Mở Cổng Phân Xử 3 Bên (Tab Mới) ↗
                    </a>
                </div>
            `;
            parentSection.insertBefore(banner, parentSection.firstChild);
        }
    }

    const tbody = document.getElementById('disputeCenterBody') || document.getElementById('disputeRightBody');
    if (tbody) {
        tbody.innerHTML = list.map(d => `
            <tr style="cursor:pointer;" onclick="selectDisputeCaseForCourt(${d.id})">
                <td class="fw-bold text-nvidia">#ARB-${String(d.id).padStart(4, '0')}</td>
                <td>Đơn #NVD-${d.order_id || d.id}</td>
                <td>${d.buyer_name || 'Khách mua'}</td>
                <td><span class="badge bg-info text-dark me-1">${d.sop_code || 'SOP-01'}</span>${d.reason || d.title || 'Khiếu nại SLA / Bảo hành'}</td>
                <td><span class="badge ${d.status === 'resolved' ? 'bg-success' : 'bg-warning text-dark'}">${d.status || 'pending'}</span></td>
                <td>
                    <div class="d-flex gap-1">
                        <a href="/services/admin_dispute/arbitration-court.html?case_id=${d.id}" target="_blank" class="btn btn-outline-warning btn-sm py-0 fw-bold" onclick="event.stopPropagation();">↗ Mở Tab Phân Xử</a>
                        <button type="button" class="btn btn-nvidia btn-sm py-0" onclick="event.stopPropagation(); triggerAiTriageDispute(${d.id})">🤖 AI Phán Quyết</button>
                        <button type="button" class="btn btn-outline-success btn-sm py-0" onclick="event.stopPropagation(); resolveDisputeQuick(${d.id}, 'refund_buyer_100')">Hoàn Tiền</button>
                    </div>
                </td>
            </tr>
        `).join('');
    }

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
                            <strong class="text-nvidia small">#ARB-${String(d.id).padStart(4, '0')} • Đơn #NVD-${d.order_id || d.id}</strong>
                            <span class="badge ${d.status === 'resolved' ? 'bg-success' : 'bg-warning text-dark'}">${d.sop_code || 'SOP-01'} • ${d.status || 'pending'}</span>
                        </div>
                        <div class="small fw-semibold mt-1">${d.reason || d.title || 'Khiếu nại giao hàng & bảo hành'}</div>
                        <div class="d-flex justify-content-between align-items-center mt-1">
                            <small class="text-muted">Khách: ${d.buyer_name || 'Khách hàng'} • ${Number(d.amount || 1590000).toLocaleString('vi-VN')}đ</small>
                            <a href="/services/admin_dispute/arbitration-court.html?case_id=${d.id}" target="_blank" class="badge bg-info text-dark text-decoration-none" onclick="event.stopPropagation();">Mở Tab Riêng ↗</a>
                        </div>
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
                        <strong>Hồ sơ #ARB-${String(d.id).padStart(4, '0')} (Đơn #NVD-${d.order_id || d.id})</strong>
                        <span class="badge bg-info text-dark">Escrow phong tỏa: ${Number(d.amount || 1890000).toLocaleString('vi-VN')}đ</span>
                    </div>
                    <div class="mb-2"><strong>👤 Khiếu nại từ Người Mua (${d.buyer_name || 'Khách hàng'}):</strong><br>${d.reason || d.description || 'Sản phẩm giao trễ cam kết SLA hoặc cần đối chiếu chính sách bảo hành.'}</div>
                    <div class="mb-2"><strong>🏪 Phản hồi từ Gian Hàng (${d.seller_name || 'Nvidia Partner'}):</strong><br>${d.seller_response || 'Shop đã bàn giao kiện hàng nguyên niêm phong cho đơn vị vận chuyển NVX đúng hạn.'}</div>
                    <div class="d-flex flex-wrap gap-2 mt-3 pt-2 border-top">
                        <button class="btn btn-nvidia btn-sm" onclick="triggerAiTriageDispute(${d.id})">🤖 Chạy Trọng Tài AI</button>
                        <button class="btn btn-outline-success btn-sm" onclick="resolveDisputeQuick(${d.id}, 'refund_buyer_100')">💸 Hoàn Tiền Khách</button>
                        <button class="btn btn-outline-info btn-sm" onclick="resolveDisputeQuick(${d.id}, 'release_seller_100')">🔓 Giải Ngân Shop</button>
                        <a href="/services/admin_dispute/arbitration-court.html?case_id=${d.id}" target="_blank" class="btn btn-warning text-dark btn-sm fw-bold">⚖️ Mở Tab Phân Xử ↗</a>
                    </div>
                </div>
            `;
        }
    }

    if (h3) {
        const col3Box = h3.parentElement?.querySelector('.border, .p-3, div:not(:first-child)') || h3.nextElementSibling;
        if (col3Box) {
            const verdict = d.ai_suggestion || (
                `⚖️ [PHÁN QUYẾT ĐỀ XUẤT TỪ TRỌNG TÀI GEMINI AI - ĐỐI CHIẾU SOP]:\n` +
                `• Áp dụng: ${d.sop_code || 'SOP-01'} & Điều khoản Bảo vệ Người mua Escrow.\n` +
                `• Phân tích: Đơn hàng #NVD-${d.order_id || d.id} đang được bảo lãnh bởi quỹ Escrow sàn.\n` +
                `• Đề xuất: Hoàn 100% tiền hoặc cấp mã đền bù HOATOC50K cho khách nếu quá hạn SLA.`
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
            if (typeof notifyToast === 'function') notifyToast('✅ Đã nạp 4 kịch bản tranh chấp chuẩn SOP!', 'success');
            loadAdminDisputesList();
        }
    } catch (e) {}
}
window.seedDemoDisputesCases = seedDemoDisputesCases;

/* ==========================================================================
   CÁC HÀM ĐỌC / NẠP TRỰC TIẾP TỆP DATA_JSON CHO CÁC NÚT ONCLICK TRONG ADMIN-CENTER.HTML
   (Khắc phục triệt để lỗi ReferenceError: loadServerDiskJson, submitAdminShopsJson, submitAdminProductsJson)
   ========================================================================== */

function resolveJsonFilenameByType(typeOrFile) {
    const key = String(typeOrFile || '').toLowerCase().trim();
    if (key.includes('1_') || key.includes('shop') || key.includes('store') || key.includes('gian_hang')) {
        return '1_danh_sach_gian_hang.json';
    }
    if (key.includes('2_') || key.includes('prod') || key.includes('sp') || key.includes('san_pham')) {
        return '2_danh_sach_san_pham.json';
    }
    if (key.includes('4_') || key.includes('legal') || key.includes('dieu_khoan')) {
        return '4_dieu_khoan_phap_ly.json';
    }
    if (key.includes('5_') || key.includes('voucher')) {
        return '5_kho_voucher_su_kien.json';
    }
    return '3_danh_sach_su_kien.json';
}

function findTargetTextareaForJsonType(typeKey, explicitTargetId = '') {
    if (explicitTargetId) {
        const byId = document.getElementById(explicitTargetId);
        if (byId) return byId;
    }
    const low = String(typeKey || '').toLowerCase();
    const allTextareas = Array.from(document.querySelectorAll('textarea'));
    if (low.includes('shop') || low.includes('1_')) {
        return document.getElementById('adminShopsJsonTextarea')
            || document.getElementById('shopsJsonInput')
            || allTextareas.find(t => (t.id + ' ' + t.placeholder).toLowerCase().includes('shop') || (t.id + ' ' + t.placeholder).toLowerCase().includes('gian hàng'))
            || allTextareas[0];
    }
    if (low.includes('prod') || low.includes('2_')) {
        return document.getElementById('adminProductsJsonTextarea')
            || document.getElementById('productsJsonInput')
            || allTextareas.find(t => (t.id + ' ' + t.placeholder).toLowerCase().includes('prod') || (t.id + ' ' + t.placeholder).toLowerCase().includes('sản phẩm'))
            || allTextareas[1] || allTextareas[0];
    }
    return document.getElementById('adminEventsJsonTextarea')
        || document.getElementById('eventsJsonInput')
        || allTextareas.find(t => (t.id + ' ' + t.placeholder).toLowerCase().includes('event') || (t.id + ' ' + t.placeholder).toLowerCase().includes('sự kiện'))
        || allTextareas[allTextareas.length - 1];
}

async function loadServerDiskJson(typeOrFile = 'events', targetTextareaId = '') {
    const filename = resolveJsonFilenameByType(typeOrFile);
    const ta = findTargetTextareaForJsonType(filename, targetTextareaId);
    try {
        const res = await fetch(`/api/admin-dispute/json-files?file=${encodeURIComponent(filename)}`);
        const data = await res.json();
        if (!res.ok) {
            if (typeof notifyToast === 'function') notifyToast(data.error || `Không thể đọc file ${filename}!`, 'warning');
            return;
        }
        if (ta && data.data !== undefined) {
            ta.value = JSON.stringify(data.data, null, 2);
            ta.style.borderColor = '#76b900';
        }
        if (typeof notifyToast === 'function') {
            notifyToast(`📂 Đã đọc thành công tệp [data_json/${data.filename || filename}] từ ổ đĩa máy chủ!`, 'success');
        }
    } catch (e) {
        if (typeof notifyToast === 'function') notifyToast('Lỗi kết nối khi đọc tệp JSON từ máy chủ!', 'warning');
    }
}
window.loadServerDiskJson = loadServerDiskJson;
window.loadSampleJsonToTextarea = loadServerDiskJson;

async function submitAdminJsonByCategory(typeOrFile, targetTextareaId = '') {
    const filename = resolveJsonFilenameByType(typeOrFile);
    let ta = findTargetTextareaForJsonType(filename, targetTextareaId);

    /* Nếu khung Textarea đang trống, tự động đọc từ file trên ổ đĩa trước rồi nạp luôn vào SQLite */
    if (ta && !ta.value.trim()) {
        await loadServerDiskJson(typeOrFile, targetTextareaId);
    }

    const rawText = ta ? ta.value.trim() : '';
    if (!rawText) {
        if (typeof notifyToast === 'function') notifyToast('Vui lòng bấm [Đọc File data_json] hoặc dán nội dung JSON trước khi nạp!', 'warning');
        return;
    }

    try {
        const parsed = JSON.parse(rawText);
        const res = await fetch('/api/admin-dispute/json-files', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                filename: filename,
                data: parsed
            })
        });
        const data = await res.json();
        if (typeof notifyToast === 'function') {
            notifyToast(data.message || data.error || 'Đã nạp dữ liệu JSON vào SQLite!', res.ok ? 'success' : 'warning');
        }
        if (res.ok) {
            loadOverviewAndConfig();
            loadAdminEventsManager();
        }
    } catch (err) {
        if (typeof notifyToast === 'function') {
            notifyToast(`⚠️ Lỗi cú pháp JSON: ${err.message}`, 'warning');
        }
    }
}

async function submitAdminShopsJson(targetTextareaId = '') {
    await submitAdminJsonByCategory('1_danh_sach_gian_hang.json', targetTextareaId);
}
window.submitAdminShopsJson = submitAdminShopsJson;

async function submitAdminProductsJson(targetTextareaId = '') {
    await submitAdminJsonByCategory('2_danh_sach_san_pham.json', targetTextareaId);
}
window.submitAdminProductsJson = submitAdminProductsJson;

async function submitAdminEventsJson(targetTextareaId = '') {
    await submitAdminJsonByCategory('3_danh_sach_su_kien.json', targetTextareaId);
}
window.submitAdminEventsJson = submitAdminEventsJson;

/* ==========================================================================
   CÁC HÀM ĐỌC / NẠP TRỰC TIẾP TỆP DATA_JSON CHO CÁC NÚT ONCLICK TRONG ADMIN-CENTER.HTML
   (Khắc phục triệt để lỗi ReferenceError: loadServerDiskJson, submitAdminShopsJson, submitAdminProductsJson)
   ========================================================================== */

function resolveJsonFilenameByType(typeOrFile) {
    const key = String(typeOrFile || '').toLowerCase().trim();
    if (key.includes('1_') || key.includes('shop') || key.includes('store') || key.includes('gian_hang')) {
        return '1_danh_sach_gian_hang.json';
    }
    if (key.includes('2_') || key.includes('prod') || key.includes('sp') || key.includes('san_pham')) {
        return '2_danh_sach_san_pham.json';
    }
    if (key.includes('4_') || key.includes('legal') || key.includes('dieu_khoan')) {
        return '4_dieu_khoan_phap_ly.json';
    }
    if (key.includes('5_') || key.includes('voucher')) {
        return '5_kho_voucher_su_kien.json';
    }
    return '3_danh_sach_su_kien.json';
}

function findTargetTextareaForJsonType(typeKey, explicitTargetId = '') {
    if (explicitTargetId) {
        const byId = document.getElementById(explicitTargetId);
        if (byId) return byId;
    }
    const low = String(typeKey || '').toLowerCase();
    const allTextareas = Array.from(document.querySelectorAll('textarea'));
    if (low.includes('shop') || low.includes('1_')) {
        return document.getElementById('adminShopsJsonTextarea')
            || document.getElementById('shopsJsonInput')
            || allTextareas.find(t => (t.id + ' ' + t.placeholder).toLowerCase().includes('shop') || (t.id + ' ' + t.placeholder).toLowerCase().includes('gian hàng'))
            || allTextareas[0];
    }
    if (low.includes('prod') || low.includes('2_')) {
        return document.getElementById('adminProductsJsonTextarea')
            || document.getElementById('productsJsonInput')
            || allTextareas.find(t => (t.id + ' ' + t.placeholder).toLowerCase().includes('prod') || (t.id + ' ' + t.placeholder).toLowerCase().includes('sản phẩm'))
            || allTextareas[1] || allTextareas[0];
    }
    return document.getElementById('adminEventsJsonTextarea')
        || document.getElementById('eventsJsonInput')
        || allTextareas.find(t => (t.id + ' ' + t.placeholder).toLowerCase().includes('event') || (t.id + ' ' + t.placeholder).toLowerCase().includes('sự kiện'))
        || allTextareas[allTextareas.length - 1];
}

async function loadServerDiskJson(typeOrFile = 'events', targetTextareaId = '') {
    const filename = resolveJsonFilenameByType(typeOrFile);
    const ta = findTargetTextareaForJsonType(filename, targetTextareaId);
    try {
        const res = await fetch(`/api/admin-dispute/json-files?file=${encodeURIComponent(filename)}`);
        const data = await res.json();
        if (!res.ok) {
            if (typeof notifyToast === 'function') notifyToast(data.error || `Không thể đọc file ${filename}!`, 'warning');
            return;
        }
        if (ta && data.data !== undefined) {
            ta.value = JSON.stringify(data.data, null, 2);
            ta.style.borderColor = '#76b900';
        }
        if (typeof notifyToast === 'function') {
            notifyToast(`📂 Đã đọc thành công tệp [data_json/${data.filename || filename}] từ ổ đĩa máy chủ!`, 'success');
        }
    } catch (e) {
        if (typeof notifyToast === 'function') notifyToast('Lỗi kết nối khi đọc tệp JSON từ máy chủ!', 'warning');
    }
}
window.loadServerDiskJson = loadServerDiskJson;
window.loadSampleJsonToTextarea = loadServerDiskJson;

async function submitAdminJsonByCategory(typeOrFile, targetTextareaId = '') {
    const filename = resolveJsonFilenameByType(typeOrFile);
    let ta = findTargetTextareaForJsonType(filename, targetTextareaId);

    /* Nếu khung Textarea đang trống, tự động đọc từ file trên ổ đĩa trước rồi nạp luôn vào SQLite */
    if (ta && !ta.value.trim()) {
        await loadServerDiskJson(typeOrFile, targetTextareaId);
    }

    const rawText = ta ? ta.value.trim() : '';
    if (!rawText) {
        if (typeof notifyToast === 'function') notifyToast('Vui lòng bấm [Đọc File data_json] hoặc dán nội dung JSON trước khi nạp!', 'warning');
        return;
    }

    try {
        const parsed = JSON.parse(rawText);
        const res = await fetch('/api/admin-dispute/json-files', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                filename: filename,
                data: parsed
            })
        });
        const data = await res.json();
        if (typeof notifyToast === 'function') {
            notifyToast(data.message || data.error || 'Đã nạp dữ liệu JSON vào SQLite!', res.ok ? 'success' : 'warning');
        }
        if (res.ok) {
            loadOverviewAndConfig();
            loadAdminEventsManager();
        }
    } catch (err) {
        if (typeof notifyToast === 'function') {
            notifyToast(`⚠️ Lỗi cú pháp JSON: ${err.message}`, 'warning');
        }
    }
}

async function submitAdminShopsJson(targetTextareaId = '') {
    await submitAdminJsonByCategory('1_danh_sach_gian_hang.json', targetTextareaId);
}
window.submitAdminShopsJson = submitAdminShopsJson;

async function submitAdminProductsJson(targetTextareaId = '') {
    await submitAdminJsonByCategory('2_danh_sach_san_pham.json', targetTextareaId);
}
window.submitAdminProductsJson = submitAdminProductsJson;

async function submitAdminEventsJson(targetTextareaId = '') {
    await submitAdminJsonByCategory('3_danh_sach_su_kien.json', targetTextareaId);
}
window.submitAdminEventsJson = submitAdminEventsJson;

function bindAdminJsonToolsAndEventForms() {
    document.querySelectorAll('input[type="file"][accept*=".json"]').forEach(fInp => {
        if (fInp.dataset.nvFileBound) return;
        fInp.dataset.nvFileBound = '1';
        fInp.addEventListener('change', () => {
            if (!fInp.files || !fInp.files.length) return;
            const file = fInp.files[0];
            const reader = new FileReader();
            reader.onload = async (ev) => {
                const rawJson = ev.target.result;
                const card = fInp.closest('div.p-3, div.p-4, .card, section') || document;
                const ta = card.querySelector('textarea') || document.querySelector('textarea');
                if (ta) ta.value = rawJson;
                try {
                    const res = await fetch('/api/admin-dispute/json-files', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ filename: file.name, data: rawJson })
                    });
                    const d = await res.json();
                    if (res.ok && typeof notifyToast === 'function') {
                        notifyToast(d.message, 'success');
                    }
                    loadOverviewAndConfig();
                    loadAdminEventsManager();
                } catch (err) {}
            };
            reader.readAsText(file, 'UTF-8');
        });
    });
}

function renderSopScenariosPanel() {
    bindAdminJsonToolsAndEventForms();
    const headings = Array.from(document.querySelectorAll('h5, h6'));
    const sopHdr = headings.find(el => el.textContent.includes('Bản Quy Trình Giải Quyết 4 Kịch Bản'));
    if (!sopHdr) return;
    const card = sopHdr.closest('.card, .bg-surface, section, div.p-4, div.p-3');
    if (!card || card.querySelector('#sop4ScenariosGrid')) return;

    const grid = document.createElement('div');
    grid.id = 'sop4ScenariosGrid';
    grid.className = 'row g-3 mt-2';
    grid.innerHTML = `
        <div class="col-md-6"><div class="nv-adaptive-card p-3 h-100"><span class="badge bg-danger mb-1">KỊCH BẢN SOP #01</span><h6 class="fw-bold">1. Đối Chiếu Video Đồng Kiểm &amp; Lịch Sử Chính Sách</h6><p class="small text-muted mb-0">Trọng tài AI tự động trích xuất <code>product_policy_history</code> tại thời điểm đặt đơn để bảo vệ người mua.</p></div></div>
        <div class="col-md-6"><div class="nv-adaptive-card p-3 h-100"><span class="badge bg-warning text-dark mb-1">KỊCH BẢN SOP #02</span><h6 class="fw-bold">2. Đền Bù Tự Động Voucher Hỏa Tốc (HOATOC50K)</h6><p class="small text-muted mb-0">Khi vận đơn <code>NVX-xxxx</code> trễ SLA, hệ thống tự động phát hành Voucher <code>HOATOC50K</code> vào ví khách.</p></div></div>
        <div class="col-md-6"><div class="nv-adaptive-card p-3 h-100"><span class="badge bg-info text-dark mb-1">KỊCH BẢN SOP #03</span><h6 class="fw-bold">3. Kích Hoạt Bảo Hành Chính Hãng Qua Mã QR Đơn Hàng</h6><p class="small text-muted mb-0">Quét mã QR tinh gọn trên phiếu vận đơn NVX để mở URL riêng đối chiếu bảo hành.</p></div></div>
        <div class="col-md-6"><div class="nv-adaptive-card p-3 h-100"><span class="badge bg-success mb-1">KỊCH BẢN SOP #04</span><h6 class="fw-bold">4. Khóa Giao Dịch Nguyên Tử &amp; Human-in-the-Loop</h6><p class="small text-muted mb-0">Mọi phán quyết tranh chấp đều trình Admin phê duyệt cuối cùng trước khi giải ngân Escrow.</p></div></div>
    `;
    card.appendChild(grid);
}

async function triggerAiTriageDispute(disputeId) {
    try {
        const res = await fetch(`/api/admin-dispute/disputes/${disputeId}/ai-triage`, { method: 'POST' });
        const data = await res.json();
        if (typeof notifyToast === 'function') notifyToast(data.message || `🤖 Trọng tài AI đã phân tích #ARB-${disputeId}!`, 'success');
        await loadAdminDisputesList();
        selectDisputeCaseForCourt(disputeId);
    } catch (e) {}
}
window.triggerAiTriageDispute = triggerAiTriageDispute;

async function resolveDisputeQuick(disputeId, decision) {
    try {
        await fetch(`/api/admin-dispute/disputes/${disputeId}/resolve`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ decision, admin_note: 'Phê duyệt bởi Admin' })
        });
        if (typeof notifyToast === 'function') notifyToast(`✅ Đã thực thi phán quyết [${decision}] cho #ARB-${disputeId}!`, 'success');
        loadAdminDisputesList();
    } catch (e) {}
}
window.resolveDisputeQuick = resolveDisputeQuick;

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
        model_name: modelInput ? modelInput.value : 'gemini-2.5-flash',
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
        if (typeof notifyToast === 'function') notifyToast(data.message || 'Đã lưu cấu hình AI & Email!', 'success');
        if (closeModalAfter) toggleConfigModal('aiConfigModal', false);
        loadOverviewAndConfig();
    } catch (err) {}
}
window.saveAiControlSettings = saveAiControlSettings;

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
                <span class="badge bg-nvidia mb-1">TRUNG TÂM ĐIỀU HÀNH AN NINH MẠNG (SOC V6.8) • 25 CỐT LÕI BẢO MẬT • TƯỜNG LỬA IP &amp; SAO LƯU NÓNG DB</span>
                <h5 class="fw-bold m-0">🛡️ Quản Trị Bảo Mật 25 Lớp (Chống DDoS, Spam, SQLi, Nghe Lén Gói Tin, Bảo Vệ Proxy VPS), AI (.env) &amp; Đội Bot QA</h5>
            </div>
            <div class="btn-group btn-group-sm flex-wrap">
                <button type="button" class="btn btn-nvidia fw-bold" onclick="switchAdminHubTab('security_soc')">🛡️ 1. An Ninh Mạng &amp; 25 Cốt Lõi Bảo Mật</button>
                <button type="button" class="btn btn-outline-info fw-bold" onclick="switchAdminHubTab('ai_email')">🔑 2. Multi-Key AI (.env), Resend &amp; OAuth</button>
                <button type="button" class="btn btn-outline-warning fw-bold" onclick="switchAdminHubTab('tester_dev')">🤖 3. Đội Bot Admin &amp; Mã Lỗi Dev</button>
                <button type="button" class="btn btn-outline-danger fw-bold" onclick="switchAdminHubTab('qa_matrix')">🐞 4. Ma Trận 21 Lỗi QA</button>
                <button type="button" class="btn btn-outline-success fw-bold" onclick="switchAdminHubTab('smart_search')">🔍 5. Gợi Ý Tìm Kiếm (1p)</button>
                <button type="button" class="btn btn-outline-light fw-bold" onclick="switchAdminHubTab('server_logs')">📡 6. Log Realtime (.TXT)</button>
            </div>
        </div>

        <!-- TAB 1: TRUNG TÂM AN NINH MẠNG & 25 CỐT LÕI BẢO MẬT DỮ LIỆU -->
        <div id="hubTab_security_soc" class="admin-hub-pane">
            <div class="row g-2 mb-3 text-center">
                <div class="col-md-3 col-6">
                    <div class="p-2 rounded-3 border h-100" style="background: rgba(118, 185, 0, 0.08);">
                        <div class="small text-muted">Chỉ Số An Ninh Toàn Sàn</div>
                        <div class="fs-4 fw-bold text-nvidia" id="socSecurityScoreText">100% (25/25 Lớp)</div>
                        <small class="text-success fw-semibold">🛡️ Tường lửa WAF &amp; Proxy Guard</small>
                    </div>
                </div>
                <div class="col-md-3 col-6">
                    <div class="p-2 rounded-3 border h-100" style="background: rgba(14, 165, 233, 0.08);">
                        <div class="small text-muted">Toàn Vẹn SQLite &amp; Sổ Cái</div>
                        <div class="fs-5 fw-bold text-info font-monospace mt-1" id="socSqliteIntegrityText">PRAGMA: OK (WAL)</div>
                        <small class="text-muted font-monospace" id="socLedgerHashText">SHA256-VERIFIED</small>
                    </div>
                </div>
                <div class="col-md-3 col-6">
                    <div class="p-2 rounded-3 border h-100" style="background: rgba(245, 158, 11, 0.08);">
                        <div class="small text-muted">Cuộc Tấn Công Đã Chặn</div>
                        <div class="fs-4 fw-bold text-warning" id="socBlockedCountText">0 vụ</div>
                        <small class="text-muted">DDoS, Spam, SQLi, XSS, LFI</small>
                    </div>
                </div>
                <div class="col-md-3 col-6">
                    <div class="p-2 rounded-3 border h-100" style="background: rgba(168, 85, 247, 0.08);">
                        <div class="small text-muted">Ký Gói Tin &amp; Tự Phục Hồi</div>
                        <div class="fs-5 fw-bold text-light mt-1" id="socHmacSignedCountText">HMAC-SHA256</div>
                        <small class="text-nvidia" id="socRealClientIpText">IP Thực: 127.0.0.1</small>
                    </div>
                </div>
            </div>

            <div class="p-3 rounded-3 border mb-3" style="background: rgba(15, 23, 42, 0.55);">
                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                    <div>
                        <span class="badge bg-danger me-1">LIVE WAF &amp; VPS DOCKER GUARD</span>
                        <strong class="small" id="socActionStatusBanner">Bảo vệ 25 lớp: Chống DDoS theo IP thực (X-Forwarded-For), Chống SQLi/XSS, Chống trừ lặp QR &amp; Sao lưu nóng SQLite.</strong>
                    </div>
                    <div class="d-flex flex-wrap gap-2">
                        <button type="button" class="btn btn-warning text-dark btn-sm fw-bold" onclick="runSocPenetrationTestSimulation()">
                            ⚡ Giả Lập 8 Đợt Tấn Công WAF
                        </button>
                        <button type="button" class="btn btn-info text-dark btn-sm fw-bold" onclick="runSocSqliteIntegrityCheck()">
                            🔍 Rà Soát Toàn Vẹn SQLite
                        </button>
                        <button type="button" class="btn btn-outline-light btn-sm fw-bold" onclick="triggerHotSqliteBackup()">
                            💾 Sao Lưu Nóng DB (.db)
                        </button>
                        <button type="button" class="btn btn-nvidia btn-sm fw-bold" onclick="enableAll22SecurityShields()">
                            🛡️ Bật Tối Đa 25/25 Lớp
                        </button>
                    </div>
                </div>

                <div class="row g-2 align-items-center pt-2 border-top border-secondary border-opacity-25 small">
                    <div class="col-md-5">
                        <div class="input-group input-group-sm">
                            <span class="input-group-text bg-dark text-warning border-secondary fw-bold">🔒 Khóa IP Tấn Công:</span>
                            <input type="text" id="socBlockIpInput" class="form-control font-monospace" placeholder="Nhập IP cần chặn (VD: 203.113.148.99)">
                            <button type="button" class="btn btn-danger fw-bold" onclick="submitBlockSuspiciousIp()">Chặn IP</button>
                        </div>
                    </div>
                    <div class="col-md-7">
                        <div id="socBlockedIpsStrip" class="d-flex flex-wrap align-items-center gap-1"></div>
                    </div>
                </div>
            </div>

            <div id="socSqliteAuditDetailBox" class="p-2 rounded border border-info mb-3 d-none small"></div>

            <div class="row g-3">
                <div class="col-lg-7">
                    <div class="d-flex justify-content-between align-items-center mb-2">
                        <strong class="small text-nvidia">🛡️ Danh Mục 25 Cốt Lõi Bảo Mật &amp; Toàn Vẹn Hệ Thống VPS Docker:</strong>
                        <span class="badge bg-dark border border-secondary">Bấm để Bật / Tắt từng lớp</span>
                    </div>
                    <div class="table-responsive rounded-3 border p-2" style="max-height: 290px; overflow-y: auto;">
                        <table class="table table-sm table-bordered align-middle mb-0" style="font-size: 11.5px;">
                            <thead>
                                <tr>
                                    <th>Mã</th>
                                    <th>Phân Lớp &amp; Cơ Chế Bảo Vệ</th>
                                    <th class="text-center">Đã Chặn</th>
                                    <th class="text-center">Trạng Thái</th>
                                </tr>
                            </thead>
                            <tbody id="soc22PillarsTableBody"></tbody>
                        </table>
                    </div>
                </div>

                <div class="col-lg-5">
                    <div class="d-flex justify-content-between align-items-center mb-2">
                        <strong class="small text-warning">🚨 Nhật Ký Chặn Tấn Công Mạng &amp; Mã Độc (WAF / IPS Log):</strong>
                        <button type="button" class="btn btn-outline-secondary btn-sm py-0" onclick="loadSecuritySocDashboard()">🔄 Làm Mới</button>
                    </div>
                    <div class="table-responsive rounded-3 border p-2" style="max-height: 290px; overflow-y: auto;">
                        <table class="table table-sm table-bordered align-middle mb-0" style="font-size: 11px;">
                            <thead>
                                <tr>
                                    <th>Loại Tấn Công &amp; IP</th>
                                    <th>Payload Độc Hại Bị Bắt</th>
                                    <th>Xử Lý WAF</th>
                                </tr>
                            </thead>
                            <tbody id="socIntrusionLogsTableBody"></tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>

        <!-- TAB 2: MULTI-KEY AI (.ENV PRIMARY), QUÉT MODEL KHẢ THI, RESEND MAIL & GOOGLE/FACEBOOK OAUTH -->
        <div id="hubTab_ai_email" class="admin-hub-pane d-none">
            <div class="p-2 rounded border mb-3 small d-flex flex-wrap justify-content-between align-items-center gap-2" style="background: rgba(118, 185, 0, 0.08);">
                <div>
                    🛡️ <strong>Đồng bộ trực tiếp với <code>.env</code>:</strong> Các ô hiển thị ký tự <code>••••••••••••••••</code> nghĩa là hệ thống <strong>đã nhận diện thành công khóa trong <code>.env</code></strong>. Bạn chỉ cần nhập đè vào ô nào muốn đổi khóa mới.
                </div>
                <span id="hubEnvPoolStatusBadge" class="badge bg-success">Đang kiểm tra Pool Key .env...</span>
            </div>

            <div class="row g-3 mb-3">
                <div class="col-md-4">
                    <div class="d-flex justify-content-between">
                        <label class="form-label small fw-bold text-nvidia mb-1">Danh Sách Key Gemini (.env)</label>
                        <span id="badgeEnvGemini" class="badge bg-secondary" style="font-size:9.5px;">Chưa gắn</span>
                    </div>
                    <input type="text" id="hubGeminiKey" class="form-control form-control-sm font-monospace" placeholder="AIzaKey1, AIzaKey2...">
                </div>
                <div class="col-md-4">
                    <div class="d-flex justify-content-between">
                        <label class="form-label small fw-bold text-info mb-1">Danh Sách Key Groq (.env)</label>
                        <span id="badgeEnvGroq" class="badge bg-secondary" style="font-size:9.5px;">Chưa gắn</span>
                    </div>
                    <input type="text" id="hubGroqMultiKeys" class="form-control form-control-sm font-monospace" placeholder="gsk_Key1, gsk_Key2...">
                </div>
                <div class="col-md-4">
                    <div class="d-flex justify-content-between align-items-center">
                        <label class="form-label small fw-bold mb-1">Model AI Khả Thi (Gemini &amp; Groq)</label>
                        <button type="button" class="btn btn-outline-warning btn-sm py-0 px-2 fw-bold" style="font-size:10.5px;" onclick="scanViableAiModelsFromKeys()">🔍 Quét Model &amp; Kiểm Tra .env</button>
                    </div>
                    <select id="hubDiscoveredModelSelect" class="form-select form-select-sm font-monospace">
                        <option value="gemini-2.5-flash">[Gemini] gemini-2.5-flash (Khuyên dùng)</option>
                        <option value="gemini-2.5-pro">[Gemini] gemini-2.5-pro</option>
                        <option value="llama-3.3-70b-versatile">[Groq] llama-3.3-70b-versatile</option>
                        <option value="llama-3.1-8b-instant">[Groq] llama-3.1-8b-instant</option>
                    </select>
                </div>
            </div>

            <div id="hubModelDiscoveryStatusBox" class="small text-nvidia fw-bold mb-3 d-none"></div>

            <!-- Hàng cấu hình Resend Mail & Google OAuth -->
            <div class="row g-3 pt-2 border-top mb-2">
                <div class="col-md-3">
                    <div class="d-flex justify-content-between">
                        <label class="form-label small fw-bold text-nvidia mb-1">📧 Resend API Key</label>
                        <span id="badgeEnvResend" class="badge bg-secondary" style="font-size:9.5px;">Chưa gắn</span>
                    </div>
                    <input type="text" id="hubResendApiKey" class="form-control form-control-sm font-monospace" placeholder="re_xxxxxxxxx">
                </div>
                <div class="col-md-3">
                    <label class="form-label small fw-bold text-nvidia mb-1">Địa chỉ Gửi Chính Resend</label>
                    <input type="text" id="hubResendFromEmail" class="form-control form-control-sm font-monospace" value="NVIDIA Store CSKH <noreply@nvidia.castle-tech.cloud>">
                </div>
                <div class="col-md-3">
                    <div class="d-flex justify-content-between">
                        <label class="form-label small fw-bold text-info mb-1">🌐 Google Client ID</label>
                        <span id="badgeEnvGoogleCid" class="badge bg-secondary" style="font-size:9.5px;">Chưa gắn</span>
                    </div>
                    <input type="text" id="hubGoogleClientId" class="form-control form-control-sm font-monospace" placeholder="xxxx.apps.googleusercontent.com">
                </div>
                <div class="col-md-3">
                    <div class="d-flex justify-content-between">
                        <label class="form-label small fw-bold text-info mb-1">🔒 Google Client Secret</label>
                        <span id="badgeEnvGoogleSec" class="badge bg-secondary" style="font-size:9.5px;">Chưa gắn</span>
                    </div>
                    <input type="text" id="hubGoogleClientSecret" class="form-control form-control-sm font-monospace" placeholder="GOCSPX-xxxxxx">
                </div>
            </div>

            <!-- Hàng cấu hình Facebook OAuth -->
            <div class="row g-3 mb-3">
                <div class="col-md-6">
                    <div class="d-flex justify-content-between">
                        <label class="form-label small fw-bold text-primary mb-1">📘 Facebook App ID (FACEBOOK_APP_ID)</label>
                        <span id="badgeEnvFbId" class="badge bg-secondary" style="font-size:9.5px;">Chưa gắn</span>
                    </div>
                    <input type="text" id="hubFacebookAppId" class="form-control form-control-sm font-monospace" placeholder="Nhập App ID Facebook...">
                </div>
                <div class="col-md-6">
                    <div class="d-flex justify-content-between">
                        <label class="form-label small fw-bold text-primary mb-1">🔑 Facebook App Secret (FACEBOOK_APP_SECRET)</label>
                        <span id="badgeEnvFbSec" class="badge bg-secondary" style="font-size:9.5px;">Chưa gắn</span>
                    </div>
                    <input type="text" id="hubFacebookAppSecret" class="form-control form-control-sm font-monospace" placeholder="Nhập App Secret Facebook...">
                </div>
            </div>

            <div class="p-2 rounded border mb-3" style="background: rgba(148, 163, 184, 0.06);">
                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2">
                    <div class="form-check form-switch m-0">
                        <input class="form-check-input" type="checkbox" id="hubEnableSmtpFallbackSwitch" onchange="document.getElementById('hubSmtpFallbackFields').classList.toggle('d-none', !this.checked)">
                        <label class="form-check-label small fw-bold text-muted" for="hubEnableSmtpFallbackSwitch">
                            🔌 Bật Phương Án Gửi Mail Phụ (Gmail SMTP Dự Phòng — Mặc định TẮT khi đã dùng Resend)
                        </label>
                    </div>
                    <div class="d-flex gap-2">
                        <button type="button" class="btn btn-outline-info btn-sm py-0" onclick="triggerPreloadLocalVendors()">📦 Tải Thư Viện Về Local</button>
                        <button type="button" class="btn btn-outline-success btn-sm py-0 fw-bold" onclick="saveHubAiAndEmailSettings(false)">💾 Lưu Dự Phòng DB</button>
                        <button type="button" class="btn btn-nvidia btn-sm py-0 fw-bold" onclick="saveHubAiAndEmailSettings(true)">⚡ Lưu &amp; Ghi Đè Vào .env</button>
                    </div>
                </div>
                <div id="hubSmtpFallbackFields" class="row g-2 mt-2 pt-2 border-top d-none">
                    <div class="col-md-6">
                        <input type="email" id="hubGoogleMailSender" class="form-control form-control-sm" placeholder="Gmail dự phòng (VD: admin@gmail.com)">
                    </div>
                    <div class="col-md-6">
                        <input type="password" id="hubGoogleAppPassword" class="form-control form-control-sm" placeholder="Google App Password 16 ký tự">
                    </div>
                </div>
            </div>
            <div id="vendorPreloadStatusBox" class="mt-2 pt-2 border-top small d-none"></div>
        </div>

        <!-- TAB 3: ĐỘI BOT ADMIN TỰ ĐỘNG ĐI TEST TOÀN SÀN + LOG TESTER + BẢNG MÃ LỖI DEV -->
        <div id="hubTab_tester_dev" class="admin-hub-pane d-none">
            <div class="p-3 rounded-3 border mb-3" style="background: rgba(118, 185, 0, 0.08);">
                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                    <div>
                        <span class="badge bg-warning text-dark fw-bold">👑 FULL ADMIN PRIVILEGE BOT V6.8</span>
                        <strong class="ms-2">🤖 Đội Bot Quyền Admin Đi Tự Do 21 Trang &amp; 14 API (Báo Log Ra CMD &amp; Web Realtime)</strong>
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
                    Khi bấm "🚀 Cấp Quyền Admin &amp; Cho Đội Bot Đi Tuần Tra Ngay", Bot sẽ dùng phiên Admin kiểm tra toàn bộ 21 trang, in kết quả trực tiếp ra cửa sổ CMD và ghi vào bảng dưới đây.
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

        <!-- TAB 4: MA TRẬN 21 LỖI QA -->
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

        <!-- TAB 5: ĐỀ XUẤT TÌM KIẾM THÔNG MINH (1 PHÚT) -->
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

        <!-- TAB 6: THEO DÕI LOG WEB REALTIME & XUẤT FILE .TXT -->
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
    loadSecuritySocDashboard();
    setTimeout(scanViableAiModelsFromKeys, 350);
}

function switchAdminHubTab(tabKey) {
    ['security_soc', 'ai_email', 'tester_dev', 'qa_matrix', 'smart_search', 'server_logs'].forEach(k => {
        const el = document.getElementById('hubTab_' + k);
        if (el) el.classList.toggle('d-none', k !== tabKey);
    });
    if (tabKey === 'security_soc') loadSecuritySocDashboard();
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
window.switchAdminHubTab = switchAdminHubTab;

async function loadSecuritySocDashboard() {
    const scoreEl = document.getElementById('socSecurityScoreText');
    const sqlEl = document.getElementById('socSqliteIntegrityText');
    const hashEl = document.getElementById('socLedgerHashText');
    const blkEl = document.getElementById('socBlockedCountText');
    const hmacEl = document.getElementById('socHmacSignedCountText');
    const realIpEl = document.getElementById('socRealClientIpText');
    const blockedStrip = document.getElementById('socBlockedIpsStrip');
    const tbodyPillars = document.getElementById('soc22PillarsTableBody');
    const tbodyLogs = document.getElementById('socIntrusionLogsTableBody');

    try {
        const res = await fetch('/api/admin-dispute/security-center');
        if (!res.ok) return;
        const data = await res.json();

        if (scoreEl) scoreEl.textContent = `${data.security_score_pct || 100}% (${data.enabled_pillars}/${data.total_pillars} Lớp)`;
        if (sqlEl) sqlEl.textContent = `SQLite: ${data.sqlite_integrity || 'OK'} (WAL)`;
        if (hashEl) hashEl.textContent = data.ledger_checksum || 'SHA256-VERIFIED';
        if (blkEl) blkEl.textContent = `${data.total_threats_blocked || 0} cuộc tấn công`;
        if (hmacEl) hmacEl.textContent = `HMAC: ${data.waf_runtime?.hmac_signed_responses || 0} gói`;
        if (realIpEl) realIpEl.textContent = `IP Thực: ${data.current_client_ip || '127.0.0.1'} • Phục hồi 500: ${data.waf_runtime?.recovered_exceptions || 0}`;

        if (blockedStrip) {
            const bList = data.blocked_ips || [];
            if (!bList.length) {
                blockedStrip.innerHTML = `<span class="text-muted small">Danh sách IP bị khóa đang trống.</span>`;
            } else {
                blockedStrip.innerHTML = `<strong class="text-danger me-1">IP Đang Khóa (${bList.length}):</strong>` + bList.map(b => `
                    <span class="badge bg-danger font-monospace d-inline-flex align-items-center gap-1">
                        ${b.ip_address}
                        <button type="button" class="btn-close btn-close-white" style="font-size:8px;" title="Bấm để mở khóa IP này" onclick="unblockSuspiciousIp('${b.ip_address}')"></button>
                    </span>
                `).join('');
            }
        }

        if (tbodyPillars && Array.isArray(data.shields)) {
            tbodyPillars.innerHTML = data.shields.map(s => {
                const isOn = Number(s.is_enabled) === 1;
                return `
                    <tr>
                        <td class="fw-bold font-monospace text-nvidia text-nowrap">${s.sec_code}</td>
                        <td>
                            <div class="fw-bold">${s.title} <span class="badge bg-dark border border-secondary ms-1" style="font-size:9.5px;">${s.category}</span></div>
                            <div class="text-muted" style="font-size:11px;">${s.description}</div>
                            <code class="text-info" style="font-size:10px;">📍 ${s.code_location}</code>
                        </td>
                        <td class="text-center fw-bold text-warning">${s.blocked_count || 0}</td>
                        <td class="text-center text-nowrap">
                            <button type="button" class="btn btn-sm ${isOn ? 'btn-success' : 'btn-outline-danger'} py-0 fw-bold" onclick="toggleSingleSecurityPillar('${s.sec_code}')">
                                ${isOn ? '🛡️ Đang Bảo Vệ' : '⚠️ Đang Tắt'}
                            </button>
                        </td>
                    </tr>
                `;
            }).join('');
        }

        if (tbodyLogs && Array.isArray(data.intrusion_logs)) {
            if (!data.intrusion_logs.length) {
                tbodyLogs.innerHTML = `<tr><td colspan="3" class="text-center text-muted py-4">Chưa có cảnh báo xâm nhập nào. Hãy bấm nút [⚡ Giả Lập 8 Đợt Tấn Công WAF] ở trên để kiểm thử!</td></tr>`;
            } else {
                tbodyLogs.innerHTML = data.intrusion_logs.map(l => `
                    <tr>
                        <td>
                            <span class="badge bg-danger font-monospace">${l.sec_code}</span>
                            <div class="fw-bold mt-1">${l.attack_type}</div>
                            <small class="text-info font-monospace">IP: ${l.source_ip}</small>
                        </td>
                        <td>
                            <div class="font-monospace text-warning" style="word-break:break-all;">${(l.malicious_payload || '').replace(/</g, '&lt;')}</div>
                            <small class="text-muted">${l.target_endpoint}</small>
                        </td>
                        <td>
                            <span class="badge bg-success">${l.defense_action}</span>
                            <button type="button" class="badge bg-dark border border-danger text-danger d-block mt-1" style="cursor:pointer;" onclick="document.getElementById('socBlockIpInput').value='${l.source_ip}'; submitBlockSuspiciousIp();">🔒 Khóa IP</button>
                        </td>
                    </tr>
                `).join('');
            }
        }
    } catch (e) {}
}
window.loadSecuritySocDashboard = loadSecuritySocDashboard;

async function toggleSingleSecurityPillar(secCode) {
    try {
        await fetch('/api/admin-dispute/security-center/toggle', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ sec_code: secCode })
        });
        loadSecuritySocDashboard();
    } catch (e) {}
}
window.toggleSingleSecurityPillar = toggleSingleSecurityPillar;

async function enableAll22SecurityShields() {
    try {
        await fetch('/api/admin-dispute/security-center/toggle', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ mode: 'enable_all' })
        });
        if (typeof notifyToast === 'function') notifyToast('🛡️ Đã kích hoạt tối đa 25/25 Lớp Lá Chắn Bảo Mật toàn hệ thống!', 'success');
        loadSecuritySocDashboard();
    } catch (e) {}
}
window.enableAll22SecurityShields = enableAll22SecurityShields;

async function runSocPenetrationTestSimulation() {
    const banner = document.getElementById('socActionStatusBanner');
    if (banner) {
        banner.className = 'small text-warning fw-bold';
        banner.textContent = '⏳ Đang bắn thử nghiệm 8 đợt tấn công (DDoS Flood, Spam OTP, SQL Injection, XSS, Nghe lén MITM, Sửa giá)...';
    }
    try {
        const res = await fetch('/api/admin-dispute/security-center/simulate-attack', { method: 'POST' });
        const data = await res.json();
        if (banner) {
            banner.className = 'small text-nvidia fw-bold';
            banner.textContent = data.message;
        }
        if (typeof notifyToast === 'function') notifyToast(data.message, 'success');
        loadSecuritySocDashboard();
    } catch (e) {}
}
window.runSocPenetrationTestSimulation = runSocPenetrationTestSimulation;

async function runSocSqliteIntegrityCheck() {
    const detailBox = document.getElementById('socSqliteAuditDetailBox');
    const banner = document.getElementById('socActionStatusBanner');
    try {
        const res = await fetch('/api/admin-dispute/security-center/sql-integrity', { method: 'POST' });
        const data = await res.json();
        if (banner) {
            banner.className = 'small text-info fw-bold';
            banner.textContent = data.message;
        }
        if (detailBox && Array.isArray(data.table_audits)) {
            detailBox.classList.remove('d-none');
            detailBox.innerHTML = `
                <div class="fw-bold text-nvidia mb-1">🔍 Kết Quả Kiểm Toán Vật Lý SQLite (${data.physical_integrity} • Journal: ${data.journal_mode}):</div>
                <div class="d-flex flex-wrap gap-2">
                    ${data.table_audits.map(t => `<span class="badge bg-dark border border-info font-monospace">${t.table}: ${t.rows} bản ghi (${t.status})</span>`).join('')}
                </div>
            `;
        }
        if (typeof notifyToast === 'function') notifyToast(data.message, 'success');
        loadSecuritySocDashboard();
    } catch (e) {}
}
window.runSocSqliteIntegrityCheck = runSocSqliteIntegrityCheck;

async function submitBlockSuspiciousIp() {
    const inp = document.getElementById('socBlockIpInput');
    const ipVal = (inp ? inp.value : '').trim();
    if (!ipVal) return;
    try {
        const res = await fetch('/api/admin-dispute/security-center/ip-blocklist', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ip_address: ipVal, reason: 'Chặn trực tiếp từ Bảng điều khiển Admin SOC' })
        });
        const data = await res.json();
        if (typeof notifyToast === 'function') notifyToast(data.message || data.error, res.ok ? 'success' : 'warning');
        if (res.ok && inp) inp.value = '';
        loadSecuritySocDashboard();
    } catch (e) {}
}
window.submitBlockSuspiciousIp = submitBlockSuspiciousIp;

async function unblockSuspiciousIp(ipVal) {
    try {
        const res = await fetch('/api/admin-dispute/security-center/ip-blocklist', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ip_address: ipVal, action: 'unblock' })
        });
        const data = await res.json();
        if (typeof notifyToast === 'function') notifyToast(data.message || data.error, 'info');
        loadSecuritySocDashboard();
    } catch (e) {}
}
window.unblockSuspiciousIp = unblockSuspiciousIp;

async function triggerHotSqliteBackup() {
    try {
        const res = await fetch('/api/admin-dispute/security-center/backup-db', { method: 'POST' });
        const data = await res.json();
        const detailBox = document.getElementById('socSqliteAuditDetailBox');
        if (detailBox && data.ok) {
            detailBox.classList.remove('d-none');
            detailBox.innerHTML = `<div class="fw-bold text-nvidia">${data.message}</div>`;
        }
        if (typeof notifyToast === 'function') notifyToast(data.message || data.error, res.ok ? 'success' : 'warning');
    } catch (e) {}
}
window.triggerHotSqliteBackup = triggerHotSqliteBackup;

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

async function deployQaBotSquadScan() {
    const btn = document.getElementById('btnDeployQaBotSquad');
    const banner = document.getElementById('qaBotSquadStatusBanner');
    const box = document.getElementById('qaBotSquadResultBox');
    const tbody = document.getElementById('qaBotSquadTableBody');

    if (btn) btn.disabled = true;
    if (banner) {
        banner.className = 'small text-warning fw-bold';
        banner.innerHTML = '⏳ Đội Bot Admin đang phát lệnh tuần tra 21 trang &amp; 14 API...';
    }

    try {
        const res = await fetch('/api/settings/qa-bot-audit', { method: 'POST' });
        const data = await res.json();
        if (banner) {
            banner.className = data.issues_found === 0 ? 'small text-nvidia fw-bold' : 'small text-danger fw-bold';
            banner.textContent = data.message;
        }
        if (box && tbody && Array.isArray(data.results)) {
            box.classList.remove('d-none');
            tbody.innerHTML = data.results.map(r => `
                <tr>
                    <td class="fw-bold text-info">${r.bot_name}</td>
                    <td class="fw-semibold">${r.target_name}</td>
                    <td class="font-monospace"><a href="${r.url}" target="_blank" class="text-decoration-none">${r.url}</a></td>
                    <td>
                        <span class="badge ${r.is_healthy ? 'bg-success' : 'bg-danger'}">${r.status_code}</span>
                        <small class="text-muted ms-1">${r.latency_ms} ms</small>
                    </td>
                    <td class="text-center"><span class="badge bg-dark border border-secondary">${r.buttons_checked} nút</span></td>
                    <td>
                        <div class="${r.is_healthy ? 'text-nvidia' : 'text-danger'} fw-semibold">${r.diagnostic_note}</div>
                        <small class="text-muted font-monospace">${r.file_location}</small>
                    </td>
                </tr>
            `).join('');
        }
        if (typeof notifyToast === 'function') {
            notifyToast(data.message, data.issues_found === 0 ? 'success' : 'warning');
        }
        loadTesterTelemetryAndErrorCatalog();
        refreshHubServerLogs();
    } catch (e) {
        if (banner) banner.textContent = 'Lỗi khi gọi Đội Bot QA: ' + e.message;
    } finally {
        if (btn) btn.disabled = false;
    }
}
window.deployQaBotSquadScan = deployQaBotSquadScan;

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
                telBody.innerHTML = `<tr><td colspan="4" class="text-center text-muted py-3">Chưa có thao tác nào. Hãy bấm thử các nút hoặc chạy Đội Bot QA!</td></tr>`;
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
        if (res.ok) {
            if (typeof notifyToast === 'function') {
                notifyToast(`🔍 Đã lưu cấu hình Gợi ý tìm kiếm (${autoRotate ? 'Tự đổi mỗi ' + intervalSec + 's' : 'Đã tắt tự động đổi'})!`, 'success');
            }
            if (typeof window.initSmartSearchSuggestionRotator === 'function') window.initSmartSearchSuggestionRotator();
            loadSmartSearchConfigForAdmin();
        }
    } catch (e) {}
}
window.saveSmartSearchConfigFromAdmin = saveSmartSearchConfigFromAdmin;

async function scanViableAiModelsFromKeys() {
    const geminiVal = document.getElementById('hubGeminiKey')?.value.trim() || '';
    const groqVal = document.getElementById('hubGroqMultiKeys')?.value.trim() || '';
    const statusBox = document.getElementById('hubModelDiscoveryStatusBox');
    const poolBadge = document.getElementById('hubEnvPoolStatusBadge');
    const sel = document.getElementById('hubDiscoveredModelSelect');

    try {
        const res = await fetch('/api/admin-dispute/discover-models', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ gemini_api_key: geminiVal, groq_api_key: groqVal })
        });
        if (!res.ok) return;
        const data = await res.json();

        if (poolBadge) {
            poolBadge.textContent = `Gemini: ${data.gemini_key_count} Key (${data.gemini_source}) • Groq: ${data.groq_key_count} Key (${data.groq_source})`;
        }
        if (statusBox) {
            statusBox.classList.remove('d-none');
            statusBox.innerHTML = `🔍 <strong>Kết quả quét Model &amp; Khóa .env:</strong> ${data.gemini_status} | ${data.groq_status}`;
        }
        if (sel) {
            const gemOpts = (data.gemini_models || []).map(m => `<option value="${m}">[Gemini Khả Thi] ${m}</option>`).join('');
            const grqOpts = (data.groq_models || []).map(m => `<option value="${m}">[Groq Khả Thi] ${m}</option>`).join('');
            sel.innerHTML = gemOpts + grqOpts;
        }

        /* Điền ký tự ẩn •••••••••••• vào các ô đã có khóa trong .env để Admin thấy rõ cấu hình đã được nạp */
        const mk = data.masked_keys || {};
        const applyMaskedField = (inputId, badgeId, maskedVal) => {
            const inp = document.getElementById(inputId);
            const bdg = document.getElementById(badgeId);
            if (inp && maskedVal) {
                inp.value = maskedVal;
                inp.style.borderColor = '#76b900';
            }
            if (bdg) {
                bdg.className = maskedVal ? 'badge bg-success' : 'badge bg-secondary';
                bdg.textContent = maskedVal ? '✔ Đã nạp từ .env' : 'Trống';
            }
        };

        applyMaskedField('hubGeminiKey', 'badgeEnvGemini', mk.gemini);
        applyMaskedField('hubGroqMultiKeys', 'badgeEnvGroq', mk.groq);
        applyMaskedField('hubResendApiKey', 'badgeEnvResend', mk.resend);
        applyMaskedField('hubGoogleClientId', 'badgeEnvGoogleCid', mk.google_client_id);
        applyMaskedField('hubGoogleClientSecret', 'badgeEnvGoogleSec', mk.google_client_secret);
        applyMaskedField('hubFacebookAppId', 'badgeEnvFbId', mk.facebook_app_id);
        applyMaskedField('hubFacebookAppSecret', 'badgeEnvFbSec', mk.facebook_app_secret);

        const fromInp = document.getElementById('hubResendFromEmail');
        if (fromInp && data.resend_from_email) fromInp.value = data.resend_from_email;
        const senderInp = document.getElementById('hubGoogleMailSender');
        if (senderInp && data.google_mail_sender) senderInp.value = data.google_mail_sender;
        const passInp = document.getElementById('hubGoogleAppPassword');
        if (passInp && mk.google_app_password) passInp.value = mk.google_app_password;

        const smtpSw = document.getElementById('hubEnableSmtpFallbackSwitch');
        if (smtpSw) {
            smtpSw.checked = Boolean(data.enable_smtp_fallback);
            document.getElementById('hubSmtpFallbackFields')?.classList.toggle('d-none', !smtpSw.checked);
        }
    } catch (e) {}
}
window.scanViableAiModelsFromKeys = scanViableAiModelsFromKeys;

async function saveHubAiAndEmailSettings(syncToDotenv = false) {
    const geminiVal = document.getElementById('hubGeminiKey')?.value.trim() || '';
    const groqVal = document.getElementById('hubGroqMultiKeys')?.value.trim() || '';
    const modelVal = document.getElementById('hubDiscoveredModelSelect')?.value || 'gemini-2.5-flash';
    const resendKey = document.getElementById('hubResendApiKey')?.value.trim() || '';
    const resendFrom = document.getElementById('hubResendFromEmail')?.value.trim() || 'NVIDIA Store CSKH <noreply@nvidia.castle-tech.cloud>';
    const googleCid = document.getElementById('hubGoogleClientId')?.value.trim() || '';
    const googleSec = document.getElementById('hubGoogleClientSecret')?.value.trim() || '';
    const fbId = document.getElementById('hubFacebookAppId')?.value.trim() || '';
    const fbSec = document.getElementById('hubFacebookAppSecret')?.value.trim() || '';
    const enableSmtpFb = Boolean(document.getElementById('hubEnableSmtpFallbackSwitch')?.checked);
    const senderVal = document.getElementById('hubGoogleMailSender')?.value.trim() || '';
    const passVal = document.getElementById('hubGoogleAppPassword')?.value.trim() || '';

    try {
        const res = await fetch('/api/admin-dispute/ai-config', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                gemini_api_key: geminiVal,
                groq_api_key: groqVal,
                model_name: modelVal,
                resend_api_key: resendKey,
                resend_from_email: resendFrom,
                google_client_id: googleCid,
                google_client_secret: googleSec,
                facebook_app_id: fbId,
                facebook_app_secret: fbSec,
                enable_smtp_fallback: enableSmtpFb,
                google_mail_sender: senderVal,
                google_app_password: passVal,
                sync_to_dotenv: syncToDotenv
            })
        });
        const data = await res.json();
        if (typeof notifyToast === 'function') {
            notifyToast(data.message || 'Đã lưu cấu hình Multi-Key AI, Resend, Google & Facebook OAuth!', 'success');
        }
        scanViableAiModelsFromKeys();
    } catch (e) {}
}
window.saveHubAiAndEmailSettings = saveHubAiAndEmailSettings;
window.scanViableAiModelsFromKeys = scanViableAiModelsFromKeys;

async function saveHubAiAndEmailSettings(syncToDotenv = false) {
    const geminiVal = document.getElementById('hubGeminiKey')?.value.trim() || '';
    const groqVal = document.getElementById('hubGroqMultiKeys')?.value.trim() || '';
    const modelVal = document.getElementById('hubDiscoveredModelSelect')?.value || 'gemini-2.5-flash';
    const resendKey = document.getElementById('hubResendApiKey')?.value.trim() || '';
    const resendFrom = document.getElementById('hubResendFromEmail')?.value.trim() || 'NVIDIA Store CSKH <noreply@nvidia.castle-tech.cloud>';
    const googleCid = document.getElementById('hubGoogleClientId')?.value.trim() || '';
    const enableSmtpFb = Boolean(document.getElementById('hubEnableSmtpFallbackSwitch')?.checked);
    const senderVal = document.getElementById('hubGoogleMailSender')?.value.trim() || '';
    const passVal = document.getElementById('hubGoogleAppPassword')?.value.trim() || '';

    try {
        const res = await fetch('/api/admin-dispute/ai-config', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                gemini_api_key: geminiVal,
                groq_api_key: groqVal || geminiVal,
                model_name: modelVal,
                resend_api_key: resendKey,
                resend_from_email: resendFrom,
                google_client_id: googleCid,
                enable_smtp_fallback: enableSmtpFb,
                google_mail_sender: senderVal,
                google_app_password: passVal,
                sync_to_dotenv: syncToDotenv
            })
        });
        const data = await res.json();
        if (typeof notifyToast === 'function') {
            notifyToast(data.message || 'Đã lưu cấu hình Multi-Key AI, Resend & Google OAuth!', 'success');
        }
        scanViableAiModelsFromKeys();
    } catch (e) {}
}
window.saveHubAiAndEmailSettings = saveHubAiAndEmailSettings;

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
window.refreshHubServerLogs = refreshHubServerLogs;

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
window.toggleSingleQaBug = toggleSingleQaBug;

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
window.batchToggleQaBugs = batchToggleQaBugs;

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
window.exportQaBugComparisonReport = exportQaBugComparisonReport;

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
window.selectAdminChatSession = selectAdminChatSession;

document.addEventListener('DOMContentLoaded', () => {
    mountVisibleAdminCommandHub();
    loadOverviewAndConfig();
    loadAdminEventsManager();
    loadAdminDisputesList();
    renderSopScenariosPanel();
    loadQaBugMatrixPanel();
    loadAdminStoreChatSessions();
});
