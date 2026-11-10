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
    const setTxt = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = String(val ?? 0); };
    setTxt('statTotalUsers', stats.total_users ?? 0);
    setTxt('statTotalProducts', stats.total_products ?? 0);
    setTxt('statTotalOrders', stats.total_orders ?? 0);
    setTxt('statTotalDisputes', (data.disputes || __adminDisputesCache || []).length);

    const voucherList = Array.isArray(data.voucher_stats) ? data.voucher_stats : [];
    const farmList = Array.isArray(data.farm_stats) ? data.farm_stats : [];
    const catList = Array.isArray(data.category_demand) ? data.category_demand : [];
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

    /* Dựng Bảng Biểu Đồ Trực Quan Toàn Diện (Canvas Chart + Farm Analytics + Escrow Flow) */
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
            <!-- Biểu đồ 1: Canvas Bar & Trend Line cho Voucher -->
            <div class="col-lg-6">
                <div class="p-3 rounded-3 border h-100 d-flex flex-column justify-content-between">
                    <div class="d-flex justify-content-between align-items-center mb-2">
                        <strong class="small text-nvidia">🎟️ 1. Biểu Đồ Lượt Lưu &amp; Tỷ Lệ Hấp Thụ Mã Voucher</strong>
                        <span class="badge bg-dark border border-secondary">${voucherList.length} Mã đang mở</span>
                    </div>
                    <canvas id="adminVoucherBarCanvas" width="520" height="210" style="width:100%;height:210px;"></canvas>
                </div>
            </div>

            <!-- Biểu đồ 2: Thống kê Cây Voucher & Dự báo xu hướng mua sắm -->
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

    /* Đường lưới ngang */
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

        /* Cột tổng hạn mức (Mờ) */
        ctx.fillStyle = 'rgba(56, 189, 248, 0.20)';
        ctx.fillRect(cx - barW * 0.5, padTop + chartH - limitH, barW, limitH);

        /* Cột số lượt đã lưu/dùng (Xanh Nvidia) */
        const grad = ctx.createLinearGradient(0, padTop + chartH - usedH, 0, padTop + chartH);
        grad.addColorStop(0, '#a3e635');
        grad.addColorStop(1, '#4d7c0f');
        ctx.fillStyle = grad;
        ctx.fillRect(cx - barW * 0.5, padTop + chartH - usedH, barW, Math.max(4, usedH));

        /* Nhãn mã Voucher */
        ctx.fillStyle = '#cbd5e1';
        ctx.font = 'bold 10px monospace';
        ctx.textAlign = 'center';
        ctx.fillText(String(v.code || '').slice(0, 9), cx, h - 12);

        points.push({ x: cx, y: padTop + chartH - usedH, val: v.used_count || 0 });
    });

    /* Đường nối xu hướng (Trend Line) */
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
    /* Bổ sung thanh mở Tab riêng Cổng Phân Xử & Tòa Án Trọng Tài 3 Bên ngay trên đầu khu vực tranh chấp */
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
                <span class="badge bg-nvidia mb-1">TRUNG TÂM ĐIỀU HÀNH AN NINH MẠNG (SOC V6.6) • 25 CỐT LÕI BẢO MẬT • TƯỜNG LỬA IP &amp; SAO LƯU NÓNG DB</span>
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

        <!-- TAB 1: TRUNG TÂM AN NINH MẠNG & 25 CỐT LÕI BẢO MẬT DỮ LIỆU (SOC V6.6) -->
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

            <!-- Thanh công cụ Kiểm toán, Sao lưu nóng DB & Khóa IP Tấn công -->
            <div class="p-3 rounded-3 border mb-3" style="background: rgba(15, 23, 42, 0.55);">
                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                    <div>
                        <span class="badge bg-danger me-1">LIVE WAF &amp; VPS DOCKER GUARD</span>
                        <strong class="small" id="socActionStatusBanner">Bảo vệ 25 lớp: Chống DDoS theo IP thực (X-Forwarded-For), Chống SQLi/XSS, Chống sập 500 &amp; Sao lưu nóng SQLite.</strong>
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

                <!-- Quản lý Chặn IP Tấn công (IP Firewall Blocklist) -->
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

        <!-- TAB 2: MULTI-KEY AI (.ENV PRIMARY), QUÉT MODEL KHẢ THI, RESEND MAIL & SMTP FALLBACK -->
        <div id="hubTab_ai_email" class="admin-hub-pane d-none">
            <div class="p-2 rounded border mb-3 small d-flex flex-wrap justify-content-between align-items-center gap-2" style="background: rgba(118, 185, 0, 0.08);">
                <div>
                    🛡️ <strong>Cơ chế Ưu tiên Lõi:</strong> Hệ thống luôn đọc Key từ tệp <code>.env</code> trước (<strong>Round-Robin luân phiên</strong>). Cấu hình dưới đây đóng vai trò <strong>Dự phòng (Fallback)</strong> khi <code>.env</code> trống/lỗi, hoặc bấm <strong>"Ghi đè vào .env"</strong>.
                </div>
                <span id="hubEnvPoolStatusBadge" class="badge bg-success">Đang kiểm tra Pool Key .env...</span>
            </div>

            <div class="row g-3 mb-3">
                <div class="col-md-4">
                    <label class="form-label small fw-bold text-nvidia">Danh Sách Nhiều Key Gemini (Cách nhau dấu phẩy)</label>
                    <input type="text" id="hubGeminiKey" class="form-control form-control-sm font-monospace" placeholder="AIzaKey1, AIzaKey2, AIzaKey3...">
                </div>
                <div class="col-md-4">
                    <label class="form-label small fw-bold text-info">Danh Sách Nhiều Key Groq (Cách nhau dấu phẩy)</label>
                    <input type="text" id="hubGroqMultiKeys" class="form-control form-control-sm font-monospace" placeholder="gsk_Key1, gsk_Key2, gsk_Key3...">
                </div>
                <div class="col-md-4">
                    <div class="d-flex justify-content-between align-items-center">
                        <label class="form-label small fw-bold mb-1">Model AI Khả Thi (Gemini &amp; Groq)</label>
                        <button type="button" class="btn btn-outline-warning btn-sm py-0 px-2 fw-bold" style="font-size:10.5px;" onclick="scanViableAiModelsFromKeys()">🔍 Quét Model Khả Thi</button>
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

            <div class="row g-3 pt-2 border-top mb-3">
                <div class="col-md-4">
                    <label class="form-label small fw-bold text-nvidia">📧 [CHÍNH] Resend API Key (https://resend.com)</label>
                    <input type="password" id="hubResendApiKey" class="form-control form-control-sm font-monospace" placeholder="re_xxxxxxxxx (Chống Spam 100%)">
                </div>
                <div class="col-md-4">
                    <label class="form-label small fw-bold text-nvidia">Địa chỉ Gửi Chính (Tên miền riêng trên Resend)</label>
                    <input type="text" id="hubResendFromEmail" class="form-control form-control-sm font-monospace" value="NVIDIA Store CSKH <noreply@nvidia.castle-tech.cloud>">
                </div>
                <div class="col-md-4">
                    <label class="form-label small fw-bold text-info">🌐 Khóa Google OAuth 2.0 (GOOGLE_CLIENT_ID)</label>
                    <input type="text" id="hubGoogleClientId" class="form-control form-control-sm font-monospace" placeholder="xxxx.apps.googleusercontent.com">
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
                        <span class="badge bg-warning text-dark fw-bold">👑 FULL ADMIN PRIVILEGE BOT V6.6</span>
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
        if (typeof notifyToast === 'function') notifyToast('🛡️ Đã kích hoạt tối đa 22/22 Lớp Lá Chắn Bảo Mật toàn hệ thống!', 'success');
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
            statusBox.innerHTML = `🔍 <strong>Kết quả quét Model từ Key:</strong> ${data.gemini_status} | ${data.groq_status}`;
        }
        if (sel) {
            const gemOpts = (data.gemini_models || []).map(m => `<option value="${m}">[Gemini Khả Thi] ${m}</option>`).join('');
            const grqOpts = (data.groq_models || []).map(m => `<option value="${m}">[Groq Khả Thi] ${m}</option>`).join('');
            sel.innerHTML = gemOpts + grqOpts;
        }
        const fromInp = document.getElementById('hubResendFromEmail');
        if (fromInp && data.resend_from_email) fromInp.value = data.resend_from_email;
        const cidInp = document.getElementById('hubGoogleClientId');
        if (cidInp && data.google_client_id) cidInp.value = data.google_client_id;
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

const ADMIN_FULL_DEMO_JSON_BUNDLE = {
    shops: [
        { username: "asus_rog_mall", store_name: "ASUS ROG Official Mall", shop_tier: "mall" },
        { username: "msi_flagship", store_name: "MSI Gaming Flagship Store", shop_tier: "mall" },
        { username: "logitech_gear", store_name: "Logitech G & Gear Official", shop_tier: "mall" },
        { username: "smarthome_247", store_name: "Smart Home & Sức Khỏe 247", shop_tier: "favorite" }
    ],
    products: [
        { seller_id: 1, name: "Card Đồ Họa ASUS ROG Strix GeForce RTX 4080 Super 16GB OC", category: "gpu", price: 28990000, old_price: 32500000, stock: 25, unit: "Chiếc", warranty: "36 tháng Chính hãng", brand: "ASUS ROG", image_url: "" },
        { seller_id: 1, name: "Vi Xử Lý Intel Core i7-14700K (20 Nhân 28 Luồng, Turbo 5.6GHz)", category: "cpu", price: 9890000, old_price: 11200000, stock: 40, unit: "Hộp Box", warranty: "36 tháng Chính hãng", brand: "INTEL", image_url: "" },
        { seller_id: 2, name: "Bo Mạch Chủ MSI MAG Z790 TOMAHAWK WIFI DDR5", category: "mainboard", price: 6490000, old_price: 7290000, stock: 30, unit: "Chiếc", warranty: "36 tháng Chính hãng", brand: "MSI", image_url: "" },
        { seller_id: 2, name: "Bộ Nhớ RAM Corsair Dominator Titanium RGB 32GB (2x16GB) DDR5 6400MHz", category: "ram", price: 4290000, old_price: 4990000, stock: 50, unit: "Bộ Kit", warranty: "36 tháng 1 đổi 1", brand: "CORSAIR", image_url: "" },
        { seller_id: 3, name: "Màn Hình Gaming LG UltraGear OLED 27GR95QE 27 inch 2K 240Hz", category: "monitor", price: 17990000, old_price: 20990000, stock: 18, unit: "Chiếc", warranty: "24 tháng Chính hãng", brand: "LG ULTRAGEAR", image_url: "" },
        { seller_id: 3, name: "Bàn Phím Cơ Không Dây Logitech G PRO X TKL Lightspeed", category: "keyboard", price: 3790000, old_price: 4390000, stock: 45, unit: "Chiếc", warranty: "24 tháng Chính hãng", brand: "LOGITECH G", image_url: "" },
        { seller_id: 4, name: "Balo Laptop Gaming Chống Sốc & Chống Nước ROG Ranger BP2701", category: "fashion", price: 1890000, old_price: 2390000, stock: 60, unit: "Chiếc", warranty: "12 tháng Đường may & Khóa", brand: "ASUS ROG", image_url: "" },
        { seller_id: 4, name: "Đèn LED Ambilight RGB Đồng Bộ Màn Hình PC Thông Minh", category: "home_living", price: 790000, old_price: 990000, stock: 85, unit: "Bộ", warranty: "12 tháng Đổi mới", brand: "SMART HOME", image_url: "" }
    ],
    vouchers: [
        { code: "NVIDIADEMO200K", title: "Siêu Voucher Demo Giảm 200.000đ Toàn Sàn", discount_type: "fixed", discount_value: 200000, min_order_value: 2000000, usage_limit: 100, expiry_date: "2027-12-31" },
        { code: "ROGMALL100K", title: "Voucher Gian Hàng Flagship Giảm 100.000đ", discount_type: "fixed", discount_value: 100000, min_order_value: 1000000, usage_limit: 80, expiry_date: "2027-12-31" }
    ],
    events: [
        { event_code: "EVENT_TET_2027", event_name: "Đại Tiệc Công Nghệ Đón Xuân & Lì Xì Voucher 200K", date_label: "Tết", theme_color: "rgb(220, 38, 38)", is_active: 1 }
    ]
};

async function executeAdminSeedJsonBundle(jsonTextRaw) {
    let parsed = ADMIN_FULL_DEMO_JSON_BUNDLE;
    if (jsonTextRaw && jsonTextRaw.trim()) {
        try {
            const candidate = JSON.parse(jsonTextRaw);
            if (Array.isArray(candidate)) {
                parsed = { products: candidate };
            } else if (typeof candidate === 'object') {
                parsed = candidate;
            }
        } catch (err) {
            if (typeof notifyToast === 'function') notifyToast('⚠️ Cú pháp JSON không hợp lệ: ' + err.message, 'warning');
            return;
        }
    }
    try {
        const res = await fetch('/api/admin-dispute/seed-json-bundle', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(parsed)
        });
        const data = await res.json();
        if (typeof notifyToast === 'function') {
            notifyToast(data.message || '🎉 Đã nạp bộ dữ liệu JSON Demo vào SQLite thành công!', 'success');
        }
        loadOverviewAndConfig();
    } catch (e) {}
}
window.executeAdminSeedJsonBundle = executeAdminSeedJsonBundle;

const ADMIN_FULL_DEMO_JSON_BUNDLE = {
    shops: [
        { username: "asus_rog_mall", store_name: "ASUS ROG Official Mall", shop_tier: "mall" },
        { username: "msi_flagship", store_name: "MSI Gaming Flagship Store", shop_tier: "mall" },
        { username: "logitech_gear", store_name: "Logitech G & Gear Official", shop_tier: "mall" },
        { username: "smarthome_247", store_name: "Smart Home & Sức Khỏe 247", shop_tier: "favorite" }
    ],
    products: [
        { seller_id: 1, name: "Card Đồ Họa ASUS ROG Strix GeForce RTX 4080 Super 16GB OC", category: "gpu", price: 28990000, old_price: 32500000, stock: 25, unit: "Chiếc", warranty: "36 tháng Chính hãng", brand: "ASUS ROG", image_url: "" },
        { seller_id: 1, name: "Vi Xử Lý Intel Core i7-14700K (20 Nhân 28 Luồng, Turbo 5.6GHz)", category: "cpu", price: 9890000, old_price: 11200000, stock: 40, unit: "Hộp Box", warranty: "36 tháng Chính hãng", brand: "INTEL", image_url: "" },
        { seller_id: 2, name: "Bo Mạch Chủ MSI MAG Z790 TOMAHAWK WIFI DDR5", category: "mainboard", price: 6490000, old_price: 7290000, stock: 30, unit: "Chiếc", warranty: "36 tháng Chính hãng", brand: "MSI", image_url: "" },
        { seller_id: 2, name: "Bộ Nhớ RAM Corsair Dominator Titanium RGB 32GB (2x16GB) DDR5 6400MHz", category: "ram", price: 4290000, old_price: 4990000, stock: 50, unit: "Bộ Kit", warranty: "36 tháng 1 đổi 1", brand: "CORSAIR", image_url: "" },
        { seller_id: 3, name: "Màn Hình Gaming LG UltraGear OLED 27GR95QE 27 inch 2K 240Hz", category: "monitor", price: 17990000, old_price: 20990000, stock: 18, unit: "Chiếc", warranty: "24 tháng Chính hãng", brand: "LG ULTRAGEAR", image_url: "" },
        { seller_id: 3, name: "Bàn Phím Cơ Không Dây Logitech G PRO X TKL Lightspeed", category: "keyboard", price: 3790000, old_price: 4390000, stock: 45, unit: "Chiếc", warranty: "24 tháng Chính hãng", brand: "LOGITECH G", image_url: "" },
        { seller_id: 4, name: "Balo Laptop Gaming Chống Sốc & Chống Nước ROG Ranger BP2701", category: "fashion", price: 1890000, old_price: 2390000, stock: 60, unit: "Chiếc", warranty: "12 tháng Đường may & Khóa", brand: "ASUS ROG", image_url: "" },
        { seller_id: 4, name: "Đèn LED Ambilight RGB Đồng Bộ Màn Hình PC Thông Minh", category: "home_living", price: 790000, old_price: 990000, stock: 85, unit: "Bộ", warranty: "12 tháng Đổi mới", brand: "SMART HOME", image_url: "" }
    ],
    vouchers: [
        { code: "NVIDIADEMO200K", title: "Siêu Voucher Demo Giảm 200.000đ Toàn Sàn", discount_type: "fixed", discount_value: 200000, min_order_value: 2000000, usage_limit: 100, expiry_date: "2027-12-31" },
        { code: "ROGMALL100K", title: "Voucher Gian Hàng Flagship Giảm 100.000đ", discount_type: "fixed", discount_value: 100000, min_order_value: 1000000, usage_limit: 80, expiry_date: "2027-12-31" }
    ],
    events: [
        { event_code: "EVENT_TET_2027", event_name: "Đại Tiệc Công Nghệ Đón Xuân & Lì Xì Voucher 200K", date_label: "Tết", theme_color: "rgb(220, 38, 38)", is_active: 1 }
    ]
};

async function executeAdminSeedJsonBundle(jsonTextRaw) {
    let parsed = ADMIN_FULL_DEMO_JSON_BUNDLE;
    if (jsonTextRaw && jsonTextRaw.trim()) {
        try {
            const candidate = JSON.parse(jsonTextRaw);
            if (Array.isArray(candidate)) {
                parsed = { products: candidate };
            } else if (typeof candidate === 'object') {
                parsed = candidate;
            }
        } catch (err) {
            if (typeof notifyToast === 'function') notifyToast('⚠️ Cú pháp JSON không hợp lệ: ' + err.message, 'warning');
            return;
        }
    }
    try {
        const res = await fetch('/api/admin-dispute/seed-json-bundle', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(parsed)
        });
        const data = await res.json();
        if (typeof notifyToast === 'function') {
            notifyToast(data.message || '🎉 Đã nạp bộ dữ liệu JSON vào SQLite thành công!', 'success');
        }
        loadOverviewAndConfig();
        loadAdminEventsManager();
    } catch (e) {}
}
window.executeAdminSeedJsonBundle = executeAdminSeedJsonBundle;

function bindAdminJsonToolsAndEventForms() {
    window.__adminDefaultJsonBundle = ADMIN_FULL_DEMO_JSON_BUNDLE;
    const allBtns = Array.from(document.querySelectorAll('button'));

    allBtns.forEach(btn => {
        const txt = (btn.textContent || '').trim();
        if ((txt.includes('Đọc File data_json') || txt.includes('Nạp JSON')) && !btn.dataset.nvRealJsonBound) {
            btn.dataset.nvRealJsonBound = '1';
            btn.addEventListener('click', async () => {
                let targetFile = '3_danh_sach_su_kien.json';
                if (txt.includes('1_') || txt.toLowerCase().includes('shop')) targetFile = '1_danh_sach_gian_hang.json';
                else if (txt.includes('2_') || txt.toLowerCase().includes('sp')) targetFile = '2_danh_sach_san_pham.json';

                try {
                    const res = await fetch(`/api/admin-dispute/json-files?file=${encodeURIComponent(targetFile)}`);
                    const d = await res.json();
                    const card = btn.closest('div.p-3, div.p-4, .card, section') || document;
                    const ta = card.querySelector('textarea') || document.querySelector('textarea');
                    if (ta && d.data !== undefined) {
                        ta.value = JSON.stringify(d.data, null, 2);
                    }
                    if (typeof notifyToast === 'function') {
                        notifyToast(`📂 Đã đọc trực tiếp tệp thực [data_json/${d.filename || targetFile}]!`, 'success');
                    }
                } catch (e) {}
            });
        }
    });

    const allTextareas = Array.from(document.querySelectorAll('textarea'));
    allTextareas.forEach((ta, idx) => {
        if (!ta.value.trim() && idx === 0) {
            ta.value = JSON.stringify(ADMIN_FULL_DEMO_JSON_BUNDLE, null, 2);
        }
        const parentCard = ta.closest('.card, .bg-surface, section, div.p-3, div.p-4');
        if (parentCard && !parentCard.querySelector('.nv-json-demo-toolbar')) {
            const bar = document.createElement('div');
            bar.className = 'nv-json-demo-toolbar d-flex flex-wrap gap-2 mb-2 mt-1';
            bar.innerHTML = `
                <button type="button" class="btn btn-outline-info btn-sm py-0 fw-bold" onclick="this.closest('.card, .bg-surface, section, div.p-3, div.p-4').querySelector('textarea').value = JSON.stringify(window.__adminDefaultJsonBundle, null, 2); if(typeof notifyToast==='function') notifyToast('📂 Đã điền bộ JSON Demo Đa Ngành!','info');">
                    📂 1. Điền Mẫu JSON Demo Đa Ngành
                </button>
                <button type="button" class="btn btn-nvidia btn-sm py-0 fw-bold" onclick="executeAdminSeedJsonBundle(this.closest('.card, .bg-surface, section, div.p-3, div.p-4').querySelector('textarea').value)">
                    🚀 2. Nạp Ngay Gói JSON Vào SQLite
                </button>
            `;
            ta.parentElement.insertBefore(bar, ta);
        }
    });
}

async function deployQaBotSquadScan() {
    const btn = document.getElementById('btnDeployQaBotSquad');
    const banner = document.getElementById('qaBotSquadStatusBanner');
    const box = document.getElementById('qaBotSquadResultBox');
    const tbody = document.getElementById('qaBotSquadTableBody');

    if (btn) btn.disabled = true;
    if (banner) {
        banner.className = 'small text-warning fw-bold';
        banner.innerHTML = '⏳ Đội Bot Admin đang phát lệnh tuần tra trực tiếp qua cổng HTTP (Bạn hãy nhìn cửa sổ CMD nhảy log thời gian thực)...';
    }

    try {
        /* 1. Bắn kết nối HTTP thật từ trình duyệt tới các đường dẫn chính để CMD Werkzeug nhảy log trực tiếp */
        const liveProbeUrls = [
            '/services/home/index.html',
            '/services/product/product-detail.html?id=1',
            '/services/cart_checkout/checkout.html',
            '/services/cart_checkout/bank.html',
            '/services/vouchers_deals/vouchers.html',
            '/services/minigame/minigame.html',
            '/services/minigame/farm.html',
            '/services/pc_builder/pc-builder.html',
            '/services/compare/compare.html',
            '/services/order_tracking/tracking.html',
            '/services/auth/auth.html',
            '/services/auth/seller-auth.html',
            '/services/legal/terms.html'
        ];
        for (let i = 0; i < liveProbeUrls.length; i++) {
            const u = liveProbeUrls[i];
            if (banner) {
                banner.innerHTML = `🤖 <strong>[Tiến độ ${Math.round(((i + 1) / liveProbeUrls.length) * 100)}%]</strong> Bot Admin đang truy cập kiểm tra: <code>${u}</code> (Đang ghi log lên CMD)...`;
            }
            await fetch(u, { headers: { 'X-QA-TC-ID': `BOT-STEP-${i + 1}` }, cache: 'no-store' }).catch(() => {});
        }

        /* 2. Gọi API tổng kiểm tra 19 Trang + 12 API và in báo cáo tổng hợp ra CMD */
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
