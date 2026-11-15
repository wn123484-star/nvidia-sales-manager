if (typeof CanvasRenderingContext2D !== 'undefined' && !CanvasRenderingContext2D.prototype.roundRect) {
    CanvasRenderingContext2D.prototype.roundRect = function(x, y, w, h, r) {
        let radius = Array.isArray(r) ? r[0] : (r || 0);
        if (w < 2 * radius) radius = w / 2;
        if (h < 2 * radius) radius = h / 2;
        this.beginPath();
        this.moveTo(x + radius, y);
        this.arcTo(x + w, y, x + w, y + h, radius);
        this.arcTo(x + w, y + h, x, y + h, radius);
        this.arcTo(x, y + h, x, y, radius);
        this.arcTo(x, y, x + w, y, radius);
        this.closePath();
        return this;
    };
}

const NX_THEMES = [
    { id: 'emerald_fintech_light', name: '1. Lục Bảo Công Nghệ Nexora (Emerald Fintech Light - Mặc định)', swatch: 'linear-gradient(135deg,#064e3b,#10b981,#76b900)' },
    { id: 'executive_pearl_light', name: '2. Sáng Thanh Lịch (Executive Pearl Light)', swatch: 'linear-gradient(135deg,#1d4ed8,#0ea5e9)' },
    { id: 'momo_lotus_pink', name: '3. Hồng Sen MoMo (MoMo Lotus Pink & White)', swatch: 'linear-gradient(135deg,#a50064,#d82d8b)' },
    { id: 'swiss_banking_slate', name: '4. Tài Chính Thụy Sĩ (Swiss Banking Slate)', swatch: 'linear-gradient(135deg,#0f172a,#0284c7)' },
    { id: 'obsidian_gold_dark', name: '5. Đen Thượng Lưu (Obsidian Gold Dark)', swatch: 'linear-gradient(135deg,#111827,#f59e0b)' },
    { id: 'bloomberg_dark', name: '6. Chứng Khoán Chuyên Nghiệp (Bloomberg Dark)', swatch: 'linear-gradient(135deg,#050811,#ff6b00)' }
];

const NX_CVD_MODES = [
    { id: 'standard', name: '1. Chuẩn (Standard Vision)', buyColor: '#059669', sellColor: '#ef4444', buyLabel: 'MUA / TĂNG', sellLabel: 'BÁN / GIẢM' },
    { id: 'protanopia_deuteranopia', name: '2. Mù Đỏ-Lục (Protanopia / Deuteranopia)', buyColor: '#0072b2', sellColor: '#d55e00', buyLabel: 'MUA / TĂNG', sellLabel: 'BÁN / GIẢM' },
    { id: 'tritanopia', name: '3. Mù Xanh-Vàng (Tritanopia)', buyColor: '#009e73', sellColor: '#cc79a7', buyLabel: 'MUA / TĂNG', sellLabel: 'BÁN / GIẢM' },
    { id: 'symbol_labels', name: '4. Nhãn Ký Hiệu [▲/▼] (Symbol Assisted)', buyColor: '#059669', sellColor: '#ef4444', buyLabel: '[▲] MUA / TĂNG +', sellLabel: '[▼] BÁN / GIẢM -' },
    { id: 'high_contrast_aaa', name: '5. Tương Phản Cao AAA (High Contrast)', buyColor: '#22c55e', sellColor: '#facc15', buyLabel: '[▲] XÁC NHẬN', sellLabel: '[▼] CẢNH BÁO' }
];

const NX_WEB_PORTAL_ITEMS = [
    { title: 'Toàn Sàn Nexora Mall', desc: 'Siêu thị linh kiện AI & GPU chính ngạch', url: '/services/home/index.html', icon: 'web_portal_globe', badge: 'MALL' },
    { title: 'Vòng Quay & Mini-Game Săn Xu (Web Thật)', desc: 'Vòng quay may mắn & Bắn tâm phản xạ Esport trên Web', url: '/services/minigame/lucky-wheel.html', icon: 'nav_minigame', badge: 'GAME' },
    { title: 'Nông Trại Cây Tiền Nexora Farm (Web Thật)', desc: 'Tưới nước, chăm cây & thu hoạch Xu thật trên Web', url: '/services/farm/farm.html', icon: 'daily_fire', badge: 'FARM' },
    { title: 'Kho Siêu Voucher & Săn Mã Giảm Giá', desc: 'Lưu mã giảm giá phần cứng & miễn phí bảo lãnh Escrow', url: '/services/voucher/voucher.html', icon: 'receive_qr', badge: 'DEAL' },
    { title: 'Sàn Đấu Giá Kép (Ký Quỹ 10% & Đấu Giá Ngược)', desc: 'Đấu giá truyền thống Anti-Sniping & Đấu giá ngược giảm giá', url: '/services/auction/auction.html', icon: 'dual_auction', badge: 'HOT' },
    { title: 'Biểu Đồ Nến Giá Linh Kiện VN-Tech', desc: 'Phân tích nến 30 phiên & Đặt báo động canh giá', url: '/services/market_tracker/price-tracker.html', icon: 'market_chart', badge: 'LIVE' },
    { title: 'Đấu Thầu Ngược Doanh Nghiệp (RFQ B2B)', desc: 'Doanh nghiệp đăng yêu cầu - Gian hàng chào giá cạnh tranh', url: '/services/rfq/rfq.html', icon: 'reverse_rfq', badge: 'B2B' },
    { title: 'Tra Cứu Vận Đơn Radar GPS & Đồng Kiểm 24H', desc: 'Hành trình GPS thời gian thực & Bảo lãnh Escrow SOP-01', url: '/services/order_tracking/tracking.html', icon: 'radar_truck', badge: 'GPS' },
    { title: 'Trạm Build PC AI & Kiểm Tra Xung Đột', desc: 'Tự động kiểm tra tương thích socket, RAM & công suất PSU', url: '/services/build_pc/build-pc.html', icon: 'hardware_garage', badge: 'AI' },
        { title: 'Tra Cứu Hộ Chiếu Bảo Hành 4-Block SHA-256', desc: 'Kiểm tra Serial (S/N) & Chuỗi khối bảo hành chính ngạch', url: '/services/warranty/warranty-check.html', icon: 'blockchain_cube', badge: 'SHA256' },
        { title: 'Trung Tâm Quản Trị Thu Cũ Đổi Mới AI', desc: 'Bảng điều hành & duyệt hồ sơ định giá Gemini Vision', url: '/services/admin_dispute/trade-in-manager.html', icon: 'ai_trade_in', badge: 'AI' },
        { title: 'Cổng Ví & Ngân Hàng Liên Kết', desc: 'Cổng thanh toán QR 2 bước, chuyển khoản hộ & đối soát', url: '/services/cart_checkout/bank.html', icon: 'utility_wallet', badge: 'PAY' },
        { title: 'Điều Khoản & Chính Sách Bảo Lãnh SOP-01', desc: 'Hợp đồng thông minh Escrow & Quy chuẩn hoàn tiền 100%', url: '/services/legal/terms.html', icon: 'check_verified', badge: 'SOP' }
    ];

function loadSavedMobileAuthUser() {
    try {
        const raw = localStorage.getItem('nexora_mobile_auth_user') || localStorage.getItem('auth_user') || '';
        if (!raw) return null;
        const parsed = JSON.parse(raw);
        if (parsed && parsed.id && Number(parsed.id) > 0) return parsed;
    } catch (e) {}
    return null;
}

const __initUser = loadSavedMobileAuthUser();
let __nxState = {
    apiBase: localStorage.getItem('nexora_api_base') || window.location.origin,
    themeId: localStorage.getItem('nexora_active_theme') || 'emerald_fintech_light',
    cvdMode: localStorage.getItem('nexora_cvd_mode') || 'standard',
    brandLogoUrl: localStorage.getItem('nvx_custom_brand_logo') || '/assets/icons/default/brand_logo.png',
    hideBalance: localStorage.getItem('nexora_hide_balance') === '1',
    privacyTiltLocked: false,
    soundboxEnabled: localStorage.getItem('nexora_soundbox_enabled') !== '0',
    authUser: __initUser,
    isLoggedIn: Boolean(__initUser),
    userRole: (__initUser && (__initUser.role === 'admin' || __initUser.is_admin)) ? 'admin' : (__initUser ? 'user' : 'guest'),
    isAdmin: Boolean(__initUser && (__initUser.role === 'admin' || __initUser.is_admin)),
    previewAsNormalUser: false,
    emailVerified: false,
    otpSendLocked: false,
    bridgeData: null,
    selectedQrInvoice: null,
    payerMode: 'self',
    camStream: null,
    camTimer: null,
    camFacing: 'environment',
    camZoom: 1,
    camTorchOn: false,
    confirmInFlight: false,
    marketOverview: null,
    smartOtpLen: 6,
    smartOtpCode: '------',
    smartOtpRemain: 30,
    smartOtpTimer: null,
    activeNotifTab: 'deal',
    lastReceiptData: null,
    cardFlipped: false,
    cardCvvUnlocked: false,
    cardTiltX: 0,
    cardTiltY: 0,
    garageList: [],
    selectedGarageIdx: 0,
    chainAnimTick: 0,
    chainAnimTimer: null,
    biometricMode: 'pin',
    biometricCallback: null,
    deviceCaps: {
        hasPlatformBiometric: false,
        hasWalletPin: true,
        checked: false
    },
    googleClientId: '',
    shakeMode: 'reward',
    lastShakeTs: 0,
    activeSpaView: 'home',
    qrPage: 1,
    qrPageSize: 4,
    qrFilterStatus: 'ALL',
    txPage: 1,
    txPageSize: 4,
    webGatewayUrl: '/services/home/index.html',
    webGatewayTitle: 'Toàn Sàn Nexora Mall',
    webGatewayFullscreen: false,
    lastKnownWalletBalance: null,
    lastSeenNotifId: Number(localStorage.getItem('nexora_last_seen_notif_id') || 0),
        tradeInImageBase64: '',
        lastTradeInResult: null,
        tradeInBusy: false,
        tradeInCamStream: null,
        lastBridgeRenderSig: '',
        realtimePollTimer: null
    };

function isCleanNexoraRecord(rawText) {
    const s = String(rawText || '').toLowerCase();
    return !s.includes('autotest') && !s.includes('nivida');
}

function nxApiUrl(path) {
    const base = (__nxState.apiBase || window.location.origin).replace(/\/+$/, '');
    if (path.startsWith('http://') || path.startsWith('https://')) return path;
    return base + (path.startsWith('/') ? path : '/' + path);
}

function nxAuthHeaders(extra = {}) {
    const h = { ...extra };
    if (__nxState.authUser && __nxState.authUser.id) {
        h['X-Nexora-User-Id'] = String(__nxState.authUser.id);
        h['X-Nexora-Username'] = String(__nxState.authUser.username || '');
    }
    return h;
}

function nxFormatVnd(amount) {
    if (!__nxState.isLoggedIn || amount === null || amount === undefined) {
        return 'Đăng nhập để xem';
    }
    if (__nxState.hideBalance || __nxState.privacyTiltLocked) return '•••••••• ₫';
    return Number(amount || 0).toLocaleString('vi-VN') + ' ₫';
}

function nxToast(msg) {
    let box = document.getElementById('nxToastBanner');
    if (!box) {
        box = document.createElement('div');
        box.id = 'nxToastBanner';
        box.style.cssText = 'position:fixed;top:14px;left:50%;transform:translateX(-50%);max-width:480px;width:92%;background:#052e16;color:#fff;padding:11px 16px;border-radius:14px;font-size:0.82rem;font-weight:700;z-index:2400;box-shadow:0 10px 28px rgba(0,0,0,0.35);border:1.5px solid #10b981;text-align:center;transition:opacity 0.2s;';
        document.body.appendChild(box);
    }
    box.textContent = msg;
    box.style.opacity = '1';
    clearTimeout(window.__nxToastTimer);
    window.__nxToastTimer = setTimeout(() => {
        if (box) box.style.opacity = '0';
    }, 3400);
}

function applyBrandLogoAcrossApp(logoUrl) {
    const cleanLogo = String(logoUrl || __nxState.brandLogoUrl || '/assets/icons/default/brand_logo.png').trim();
    __nxState.brandLogoUrl = cleanLogo;
    const headerImg = document.getElementById('brandLogoImg');
    if (headerImg) headerImg.src = cleanLogo;
    document.querySelectorAll('.nx-crest-avatar').forEach(imgEl => {
        if (imgEl.tagName === 'IMG') {
            imgEl.src = cleanLogo;
        }
    });
    if (typeof drawRealPersonalVietQrCanvas === 'function') {
        drawRealPersonalVietQrCanvas();
    }
}

async function syncSystemBrandLogo() {
    const localCustom = localStorage.getItem('nvx_custom_brand_logo');
    if (localCustom) {
        applyBrandLogoAcrossApp(localCustom);
    }
    try {
        const res = await fetch(nxApiUrl('/api/settings/icon-sets?_t=' + Date.now()), { cache: 'no-store' });
        const data = await res.json();
        const previewUrl = data && data.slots && data.slots.brand_logo && (data.slots.brand_logo.preview_url || data.slots.brand_logo.url);
        if (previewUrl) {
            applyBrandLogoAcrossApp(previewUrl);
        }
    } catch (e) {}
}

function buildIso18004QrMatrix(text) {
    const utf8 = Array.from(new TextEncoder().encode(String(text || 'NEXORA').slice(0, 76)));
    const size = 33;
    const dataTotal = 80;
    const ecTotal = 20;

    const bits = [];
    const pushBits = (val, len) => {
        for (let i = len - 1; i >= 0; i--) bits.push((val >> i) & 1);
    };
    pushBits(4, 4);
    pushBits(utf8.length, 8);
    utf8.forEach(b => pushBits(b, 8));
    pushBits(0, Math.min(4, dataTotal * 8 - bits.length));
    while (bits.length % 8 !== 0) bits.push(0);

    const dataBytes = new Uint8Array(dataTotal);
    for (let i = 0; i < bits.length / 8 && i < dataTotal; i++) {
        let b = 0;
        for (let j = 0; j < 8; j++) b = (b << 1) | bits[i * 8 + j];
        dataBytes[i] = b;
    }
    const padBytes = [0xec, 0x11];
    for (let i = Math.floor(bits.length / 8); i < dataTotal; i++) {
        dataBytes[i] = padBytes[(i - Math.floor(bits.length / 8)) % 2];
    }

    const exp = new Uint8Array(512);
    const log = new Uint8Array(256);
    let v = 1;
    for (let i = 0; i < 255; i++) {
        exp[i] = v;
        log[v] = i;
        v <<= 1;
        if (v & 256) v ^= 0x11d;
    }
    for (let i = 255; i < 512; i++) exp[i] = exp[i - 255];

    let gen = [1];
    for (let i = 0; i < ecTotal; i++) {
        const next = new Array(gen.length + 1).fill(0);
        for (let j = 0; j < gen.length; j++) {
            next[j] ^= gen[j];
            next[j + 1] ^= exp[log[gen[j]] + i];
        }
        gen = next;
    }

    const msg = new Uint8Array(dataTotal + ecTotal);
    msg.set(dataBytes);
    for (let i = 0; i < dataTotal; i++) {
        const coef = msg[i];
        if (coef !== 0) {
            for (let j = 1; j < gen.length; j++) {
                msg[i + j] ^= exp[log[gen[j]] + log[coef]];
            }
        }
    }

    const allBytes = new Uint8Array(dataTotal + ecTotal);
    allBytes.set(dataBytes, 0);
    allBytes.set(msg.slice(dataTotal), dataTotal);

    const mat = Array.from({ length: size }, () => new Int8Array(size).fill(-1));
    const isFunc = Array.from({ length: size }, () => new Uint8Array(size));

    const setFunc = (r, c, dark) => {
        if (r >= 0 && r < size && c >= 0 && c < size) {
            mat[r][c] = dark ? 1 : 0;
            isFunc[r][c] = 1;
        }
    };

    const placeFinder = (r0, c0) => {
        for (let r = -1; r <= 7; r++) {
            for (let c = -1; c <= 7; c++) {
                const isSep = (r === -1 || r === 7 || c === -1 || c === 7);
                const isBorder = (r === 0 || r === 6 || c === 0 || c === 6);
                const isCore = (r >= 2 && r <= 4 && c >= 2 && c <= 4);
                setFunc(r0 + r, c0 + c, !isSep && (isBorder || isCore));
            }
        }
    };

    placeFinder(0, 0);
    placeFinder(0, size - 7);
    placeFinder(size - 7, 0);

    for (let r = 24; r <= 28; r++) {
        for (let c = 24; c <= 28; c++) {
            const isBorder = (r === 24 || r === 28 || c === 24 || c === 28);
            const isCenter = (r === 26 && c === 26);
            setFunc(r, c, isBorder || isCenter);
        }
    }

    for (let i = 8; i < size - 8; i++) {
        setFunc(6, i, i % 2 === 0);
        setFunc(i, 6, i % 2 === 0);
    }

    for (let i = 0; i < 8; i++) {
        isFunc[8][i] = 1;
        isFunc[i][8] = 1;
        isFunc[8][size - 1 - i] = 1;
        isFunc[size - 1 - i][8] = 1;
    }
    isFunc[8][8] = 1;
    setFunc(size - 8, 8, true);

    let bitIdx = 0;
    const totalBits = allBytes.length * 8;
    for (let right = size - 1; right >= 1; right -= 2) {
        if (right === 6) right = 5;
        for (let vert = 0; vert < size; vert++) {
            for (let j = 0; j < 2; j++) {
                const c = right - j;
                const upward = ((right + 1) & 2) === 0;
                const r = upward ? size - 1 - vert : vert;
                if (!isFunc[r][c]) {
                    let dark = false;
                    if (bitIdx < totalBits) {
                        dark = ((allBytes[bitIdx >> 3] >> (7 - (bitIdx & 7))) & 1) !== 0;
                        bitIdx++;
                    }
                    if ((r + c) % 2 === 0) dark = !dark;
                    mat[r][c] = dark ? 1 : 0;
                }
            }
        }
    }

    const fmtData = (1 << 3) | 0;
    let rem = fmtData << 10;
    for (let i = 14; i >= 10; i--) {
        if ((rem >> i) & 1) rem ^= (0x537 << (i - 10));
    }
    const fmtBits = ((fmtData << 10) | rem) ^ 0x5412;

    for (let i = 0; i <= 5; i++) mat[8][i] = (fmtBits >> i) & 1;
    mat[8][7] = (fmtBits >> 6) & 1;
    mat[8][8] = (fmtBits >> 7) & 1;
    mat[7][8] = (fmtBits >> 8) & 1;
    for (let i = 9; i < 15; i++) mat[14 - i][8] = (fmtBits >> i) & 1;

    for (let i = 0; i < 8; i++) mat[8][size - 1 - i] = (fmtBits >> i) & 1;
    for (let i = 8; i < 15; i++) mat[size - 15 + i][8] = (fmtBits >> i) & 1;
    mat[size - 8][8] = 1;

    return mat;
}

function drawBrandEmblemAtCanvasCenter(ctx, w, h) {
    const boxSize = 36;
    const x0 = (w - boxSize) / 2;
    const y0 = (h - boxSize) / 2;

    ctx.save();
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.roundRect(x0 - 3, y0 - 3, boxSize + 6, boxSize + 6, 10);
    ctx.fill();

    ctx.fillStyle = '#052e16';
    ctx.beginPath();
    ctx.roundRect(x0, y0, boxSize, boxSize, 8);
    ctx.fill();
    ctx.strokeStyle = '#10b981';
    ctx.lineWidth = 2;
    ctx.stroke();

    const logoEl = document.getElementById('brandLogoImg');
    if (logoEl && logoEl.complete && logoEl.naturalWidth > 0) {
        try {
            ctx.drawImage(logoEl, x0 + 3, y0 + 3, boxSize - 6, boxSize - 6);
            ctx.restore();
            return;
        } catch (e) {}
    }

    ctx.strokeStyle = '#a3e635';
    ctx.lineWidth = 3.5;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.beginPath();
    ctx.moveTo(x0 + 11, y0 + boxSize - 9);
    ctx.lineTo(x0 + 11, y0 + 9);
    ctx.lineTo(x0 + boxSize - 11, y0 + boxSize - 9);
    ctx.lineTo(x0 + boxSize - 11, y0 + 9);
    ctx.stroke();
    ctx.restore();
}

function ensureReceiveQrCanvasDom() {
    const modal = document.getElementById('nxReceiveQrModal');
    if (!modal) return;
    if (document.getElementById('nxPersonalReceiveQrCanvas')) return;
    const sheet = modal.querySelector('.nx-modal-sheet');
    if (!sheet) return;
    sheet.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
            <strong style="font-size:0.98rem;">Mã VietQR / Nexora QR Nhận Tiền Cá Nhân</strong>
            <button class="nx-eye-btn" onclick="closeNxModal('nxReceiveQrModal')">Đóng</button>
        </div>
        <div style="background:#ffffff;padding:14px;border-radius:20px;display:inline-block;border:3px solid var(--nx-primary);margin-bottom:10px;box-shadow:0 8px 24px rgba(5,150,105,0.16);">
            <canvas id="nxPersonalReceiveQrCanvas" width="220" height="220" style="width:220px;height:220px;display:block;"></canvas>
        </div>
        <div style="font-weight:900;font-size:0.96rem;color:var(--nx-primary);margin-bottom:2px;" id="nxReceiveQrHolderName">CHƯA ĐĂNG NHẬP</div>
        <div style="font-size:0.8rem;font-weight:700;color:var(--nx-text);margin-bottom:4px;">Số TK Ví: <code id="nxReceiveQrAccountNo">888899990000</code></div>
        <div style="font-size:0.74rem;color:var(--nx-muted);margin-bottom:12px;">Mã QR chuẩn ISO/IEC 18004 thật 100% • Quét bằng Camera hoặc chọn ảnh từ thư viện để chuyển tiền ngay</div>
        <button type="button" style="width:100%;padding:11px;border:none;border-radius:14px;background:var(--nx-primary-grad);color:#fff;font-weight:800;cursor:pointer;" onclick="downloadPersonalReceiveQrPng()">
            Tải Ảnh Mã QR Nhận Tiền (.PNG)
        </button>
    `;
}

function drawRealPersonalVietQrCanvas() {
    ensureReceiveQrCanvasDom();
    const cv = document.getElementById('nxPersonalReceiveQrCanvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const w = cv.width || 220;
    const h = cv.height || 220;

    const prof = (__nxState.bridgeData && __nxState.bridgeData.user_profile) || __nxState.authUser || {};
    const uid = __nxState.isLoggedIn ? Number(prof.id || 0) : 0;
    const uname = __nxState.isLoggedIn ? String(prof.username || 'member') : 'guest';
    const fullName = __nxState.isLoggedIn ? String(prof.full_name || prof.username || 'THÀNH VIÊN NEXORA').toUpperCase() : 'KHÁCH VÃNG LAI (CHƯA ĐĂNG NHẬP)';
    const accNo = __nxState.isLoggedIn ? String(prof.account_no || `88889999${String(uid).padStart(4, '0')}`) : '888899990000';

    const nameEl = document.getElementById('nxReceiveQrHolderName');
    const accEl = document.getElementById('nxReceiveQrAccountNo');
    if (nameEl) nameEl.textContent = fullName;
    if (accEl) accEl.textContent = __nxState.isLoggedIn ? accNo : 'Đăng nhập để cấp số TK';

    const payload = `NEXORAPAY|UID:${uid}|USER:${uname}|ACC:${accNo}`;

    if (typeof window.QRCode === 'function') {
        try {
            const tempWrap = document.createElement('div');
            tempWrap.style.cssText = 'position:fixed;left:-9999px;top:-9999px;width:220px;height:220px;';
            document.body.appendChild(tempWrap);
            new window.QRCode(tempWrap, {
                text: payload,
                width: w - 20,
                height: h - 20,
                colorDark: '#052e16',
                colorLight: '#ffffff',
                correctLevel: window.QRCode.CorrectLevel ? window.QRCode.CorrectLevel.H : 2
            });
            const genCv = tempWrap.querySelector('canvas');
            if (genCv && genCv.width > 0) {
                ctx.fillStyle = '#ffffff';
                ctx.fillRect(0, 0, w, h);
                ctx.drawImage(genCv, 10, 10, w - 20, h - 20);
                drawBrandEmblemAtCanvasCenter(ctx, w, h);
                tempWrap.remove();
                return;
            }
            tempWrap.remove();
        } catch (e) {}
    }

    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, w, h);

    const mat = buildIso18004QrMatrix(payload);
    const n = mat.length;
    const pad = 12;
    const cell = (w - pad * 2) / n;

    for (let r = 0; r < n; r++) {
        for (let c = 0; c < n; c++) {
            if (mat[r][c] === 1) {
                ctx.fillStyle = '#052e16';
                ctx.fillRect(
                    Math.floor(pad + c * cell),
                    Math.floor(pad + r * cell),
                    Math.ceil(cell),
                    Math.ceil(cell)
                );
            }
        }
    }

    drawBrandEmblemAtCanvasCenter(ctx, w, h);
}

function downloadPersonalReceiveQrPng() {
    drawRealPersonalVietQrCanvas();
    const cv = document.getElementById('nxPersonalReceiveQrCanvas');
    if (!cv) return;
    const url = cv.toDataURL('image/png');
    const a = document.createElement('a');
    a.href = url;
    a.download = `NexoraPay_QR_${(__nxState.authUser && __nxState.authUser.username) || 'Member'}.png`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    nxToast('Đã tải ảnh Mã QR Nhận Tiền (.PNG) chuẩn ISO thật về máy!');
}

function speakBalanceChangeByAiSoundbox(speechText) {
    if (!__nxState.soundboxEnabled) return;
    try {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (AudioCtx) {
            const actx = new AudioCtx();
            const osc = actx.createOscillator();
            const gain = actx.createGain();
            osc.type = 'sine';
            osc.frequency.setValueAtTime(880, actx.currentTime);
            osc.frequency.setValueAtTime(1320, actx.currentTime + 0.12);
            gain.gain.setValueAtTime(0.16, actx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.001, actx.currentTime + 0.45);
            osc.connect(gain);
            gain.connect(actx.destination);
            osc.start();
            osc.stop(actx.currentTime + 0.45);
        }
    } catch (e) {}
    try {
        if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel();
            const utter = new SpeechSynthesisUtterance(speechText || 'Nexora Pay thông báo: Giao dịch thành công!');
            utter.lang = 'vi-VN';
            utter.rate = 1.05;
            window.speechSynthesis.speak(utter);
        }
    } catch (e) {}
}

function triggerNativeOrWebLockScreenNotification(title, message, targetUrl = '/services/mobile/mobile-app.html') {
    if (window.NexoraNativeBridge && typeof window.NexoraNativeBridge.pushLockScreenNotification === 'function') {
        try {
            window.NexoraNativeBridge.pushLockScreenNotification(String(title), String(message), String(targetUrl));
            return;
        } catch (e) {}
    }
    if ('Notification' in window) {
        const sendWebNotif = () => {
            if (navigator.serviceWorker && navigator.serviceWorker.ready) {
                navigator.serviceWorker.ready.then(reg => {
                    reg.showNotification(title, {
                        body: message,
                        icon: '/assets/icons/pwa/icon-192x192.png',
                        badge: '/assets/icons/pwa/icon-96x96.png',
                        vibrate: [200, 100, 200],
                        data: { url: targetUrl }
                    });
                }).catch(() => {
                    new Notification(title, { body: message, icon: '/assets/icons/pwa/icon-192x192.png' });
                });
            } else {
                new Notification(title, { body: message, icon: '/assets/icons/pwa/icon-192x192.png' });
            }
        };
        if (Notification.permission === 'granted') {
            sendWebNotif();
        } else if (Notification.permission !== 'denied') {
            Notification.requestPermission().then(p => {
                if (p === 'granted') sendWebNotif();
            });
        }
    }
}

function drawSingleNexoraCanvasIcon(canvas, iconName) {
    const ctx = canvas.getContext('2d');
    const w = canvas.width || 96;
    const h = canvas.height || 96;
    ctx.clearRect(0, 0, w, h);
    ctx.save();
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    const gBadgeBg = ctx.createLinearGradient(0, 0, w, h);
    gBadgeBg.addColorStop(0, 'rgba(16, 185, 129, 0.12)');
    gBadgeBg.addColorStop(1, 'rgba(6, 78, 59, 0.05)');
    ctx.fillStyle = gBadgeBg;
    ctx.beginPath();
    ctx.roundRect(6, 6, w - 12, h - 12, 22);
    ctx.fill();

    const gEmerald = ctx.createLinearGradient(0, 0, w, h);
    gEmerald.addColorStop(0, '#047857');
    gEmerald.addColorStop(0.55, '#10b981');
    gEmerald.addColorStop(1, '#76b900');

    const gGold = ctx.createLinearGradient(0, 0, w, h);
    gGold.addColorStop(0, '#fde047');
    gGold.addColorStop(0.5, '#f59e0b');
    gGold.addColorStop(1, '#d97706');

    const gPink = ctx.createLinearGradient(0, 0, w, h);
    gPink.addColorStop(0, '#f43f5e');
    gPink.addColorStop(1, '#d82d8b');

    if (iconName === 'google_g_logo') {
        ctx.lineWidth = 14;
        ctx.lineCap = 'butt';
        ctx.strokeStyle = '#EA4335';
        ctx.beginPath(); ctx.arc(48, 48, 28, Math.PI * 1.12, Math.PI * 1.78); ctx.stroke();
        ctx.strokeStyle = '#FBBC05';
        ctx.beginPath(); ctx.arc(48, 48, 28, Math.PI * 0.72, Math.PI * 1.14); ctx.stroke();
        ctx.strokeStyle = '#34A853';
        ctx.beginPath(); ctx.arc(48, 48, 28, Math.PI * 0.18, Math.PI * 0.74); ctx.stroke();
        ctx.strokeStyle = '#4285F4';
        ctx.beginPath(); ctx.arc(48, 48, 28, -0.05, Math.PI * 0.22); ctx.stroke();
        ctx.fillStyle = '#4285F4';
        ctx.fillRect(48, 41, 34, 13);
    } else if (iconName === 'ai_trade_in') {
        ctx.fillStyle = gEmerald;
        ctx.beginPath(); ctx.roundRect(16, 26, 64, 48, 12); ctx.fill();
        ctx.fillStyle = gGold;
        ctx.beginPath(); ctx.arc(48, 50, 14, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = '#052e16';
        ctx.font = 'bold 12px sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText('AI', 48, 51);
        ctx.strokeStyle = '#fde047';
        ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(32, 18); ctx.lineTo(64, 18); ctx.stroke();
    } else if (iconName === 'web_portal_globe') {
        ctx.strokeStyle = gEmerald;
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.arc(48, 48, 32, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath(); ctx.ellipse(48, 48, 15, 32, 0, 0, Math.PI * 2); ctx.stroke();
        ctx.strokeStyle = gGold;
        ctx.lineWidth = 4;
        ctx.beginPath();
        ctx.moveTo(18, 36); ctx.lineTo(78, 36);
        ctx.moveTo(18, 60); ctx.lineTo(78, 60);
        ctx.stroke();
    } else if (iconName === 'topup_withdraw') {
        ctx.fillStyle = gEmerald;
        ctx.beginPath(); ctx.roundRect(14, 24, 68, 52, 14); ctx.fill();
        ctx.fillStyle = '#064e3b';
        ctx.beginPath(); ctx.roundRect(54, 40, 28, 20, 8); ctx.fill();
        ctx.fillStyle = gGold;
        ctx.beginPath(); ctx.arc(64, 50, 5, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = gGold;
        ctx.lineWidth = 6;
        ctx.beginPath();
        ctx.moveTo(34, 42); ctx.lineTo(34, 14);
        ctx.moveTo(24, 24); ctx.lineTo(34, 14); ctx.lineTo(44, 24);
        ctx.stroke();
    } else if (iconName === 'receive_qr') {
        ctx.strokeStyle = gEmerald;
        ctx.lineWidth = 5;
        ctx.beginPath();
        ctx.moveTo(48, 10); ctx.lineTo(80, 22); ctx.lineTo(80, 52);
        ctx.quadraticCurveTo(80, 76, 48, 86);
        ctx.quadraticCurveTo(16, 76, 16, 52);
        ctx.lineTo(16, 22); ctx.closePath(); ctx.stroke();
        ctx.fillStyle = gGold;
        ctx.beginPath(); ctx.arc(48, 48, 16, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = '#052e16';
        ctx.font = 'bold 16px sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText('QR', 48, 49);
    } else if (iconName === 'qr_scanner') {
        ctx.strokeStyle = gEmerald;
        ctx.lineWidth = 6;
        const cLen = 18;
        ctx.beginPath();
        ctx.moveTo(16, 16 + cLen); ctx.lineTo(16, 16); ctx.lineTo(16 + cLen, 16);
        ctx.moveTo(80 - cLen, 16); ctx.lineTo(80, 16); ctx.lineTo(80, 16 + cLen);
        ctx.moveTo(16, 80 - cLen); ctx.lineTo(16, 80); ctx.lineTo(16 + cLen, 80);
        ctx.moveTo(80 - cLen, 80); ctx.lineTo(80, 80); ctx.lineTo(80, 80 - cLen);
        ctx.stroke();
        ctx.fillStyle = gEmerald;
        ctx.fillRect(28, 28, 14, 14);
        ctx.fillRect(54, 28, 14, 14);
        ctx.fillRect(28, 54, 14, 14);
        ctx.fillRect(54, 54, 14, 14);
        ctx.strokeStyle = '#ef4444';
        ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(12, 48); ctx.lineTo(84, 48); ctx.stroke();
    } else if (iconName === 'utility_wallet') {
        ctx.fillStyle = gEmerald;
        ctx.beginPath(); ctx.roundRect(14, 26, 68, 54, 14); ctx.fill();
        ctx.strokeStyle = gGold;
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.roundRect(34, 14, 28, 16, 6); ctx.stroke();
        ctx.fillStyle = gGold;
        ctx.beginPath(); ctx.arc(48, 52, 9, 0, Math.PI * 2); ctx.fill();
    } else if (iconName === 'fast_transfer') {
        ctx.fillStyle = gEmerald;
        ctx.beginPath(); ctx.arc(48, 48, 34, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = gGold;
        ctx.beginPath();
        ctx.moveTo(54, 16); ctx.lineTo(28, 52); ctx.lineTo(46, 52);
        ctx.lineTo(40, 80); ctx.lineTo(68, 44); ctx.lineTo(50, 44);
        ctx.closePath(); ctx.fill();
    } else if (iconName === 'pay_behalf') {
        ctx.fillStyle = gPink;
        ctx.beginPath(); ctx.arc(36, 44, 22, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = gEmerald;
        ctx.beginPath(); ctx.arc(60, 44, 22, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(36, 44); ctx.lineTo(46, 54); ctx.lineTo(62, 36); ctx.stroke();
    } else if (iconName === 'dual_auction') {
        ctx.fillStyle = gEmerald;
        ctx.beginPath(); ctx.roundRect(18, 68, 60, 12, 6); ctx.fill();
        ctx.save();
        ctx.translate(48, 42);
        ctx.rotate(-Math.PI / 4);
        ctx.fillStyle = gGold;
        ctx.beginPath(); ctx.roundRect(-22, -12, 44, 20, 6); ctx.fill();
        ctx.fillStyle = '#047857';
        ctx.fillRect(-5, 8, 10, 32);
        ctx.restore();
    } else if (iconName === 'market_chart') {
        ctx.strokeStyle = '#ef4444';
        ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(28, 22); ctx.lineTo(28, 72); ctx.stroke();
        ctx.fillStyle = '#ef4444';
        ctx.fillRect(21, 36, 14, 24);
        ctx.strokeStyle = '#10b981';
        ctx.beginPath(); ctx.moveTo(64, 16); ctx.lineTo(64, 68); ctx.stroke();
        ctx.fillStyle = '#10b981';
        ctx.fillRect(57, 26, 14, 28);
        ctx.strokeStyle = gGold;
        ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(14, 66); ctx.quadraticCurveTo(46, 58, 82, 20); ctx.stroke();
    } else if (iconName === 'reverse_rfq') {
        ctx.fillStyle = gEmerald;
        ctx.beginPath(); ctx.roundRect(20, 14, 56, 68, 10); ctx.fill();
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 4;
        ctx.beginPath();
        ctx.moveTo(32, 32); ctx.lineTo(64, 32);
        ctx.moveTo(32, 46); ctx.lineTo(64, 46);
        ctx.moveTo(32, 60); ctx.lineTo(50, 60);
        ctx.stroke();
        ctx.fillStyle = gGold;
        ctx.beginPath(); ctx.arc(64, 64, 14, 0, Math.PI * 2); ctx.fill();
    } else if (iconName === 'daily_fire') {
        const gFire = ctx.createLinearGradient(48, 10, 48, 84);
        gFire.addColorStop(0, '#fde047');
        gFire.addColorStop(0.5, '#f97316');
        gFire.addColorStop(1, '#dc2626');
        ctx.fillStyle = gFire;
        ctx.beginPath();
        ctx.moveTo(48, 12);
        ctx.bezierCurveTo(76, 34, 82, 62, 66, 78);
        ctx.quadraticCurveTo(48, 90, 30, 78);
        ctx.bezierCurveTo(14, 62, 22, 34, 48, 12);
        ctx.fill();
        ctx.fillStyle = '#fef08a';
        ctx.beginPath(); ctx.arc(48, 64, 12, 0, Math.PI * 2); ctx.fill();
    } else if (iconName === 'esport_aim') {
        ctx.strokeStyle = gEmerald;
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.arc(48, 48, 30, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(48, 8); ctx.lineTo(48, 28);
        ctx.moveTo(48, 68); ctx.lineTo(48, 88);
        ctx.moveTo(8, 48); ctx.lineTo(28, 48);
        ctx.moveTo(68, 48); ctx.lineTo(88, 48);
        ctx.stroke();
        ctx.fillStyle = '#ef4444';
        ctx.beginPath(); ctx.arc(48, 48, 7, 0, Math.PI * 2); ctx.fill();
    } else if (iconName === 'radar_truck') {
        ctx.strokeStyle = gEmerald;
        ctx.lineWidth = 4;
        ctx.beginPath(); ctx.arc(48, 48, 34, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath(); ctx.arc(48, 48, 18, 0, Math.PI * 2); ctx.stroke();
        ctx.fillStyle = gGold;
        ctx.beginPath();
        ctx.moveTo(48, 48); ctx.lineTo(76, 28);
        ctx.arc(48, 48, 34, -0.6, 0.1);
        ctx.closePath(); ctx.fill();
        ctx.fillStyle = '#10b981';
        ctx.beginPath(); ctx.arc(48, 48, 6, 0, Math.PI * 2); ctx.fill();
    } else if (iconName === 'ai_cat_mascot') {
        ctx.fillStyle = gEmerald;
        ctx.beginPath();
        ctx.moveTo(22, 38); ctx.lineTo(18, 14); ctx.lineTo(38, 26);
        ctx.moveTo(74, 38); ctx.lineTo(78, 14); ctx.lineTo(58, 26);
        ctx.fill();
        ctx.beginPath(); ctx.arc(48, 52, 28, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = '#ffffff';
        ctx.beginPath(); ctx.arc(38, 48, 5, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.arc(58, 48, 5, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = gGold;
        ctx.beginPath(); ctx.arc(48, 76, 7, 0, Math.PI * 2); ctx.fill();
    } else if (iconName === 'nav_home') {
        ctx.fillStyle = gEmerald;
        ctx.beginPath();
        ctx.moveTo(48, 14); ctx.lineTo(82, 44); ctx.lineTo(72, 44);
        ctx.lineTo(72, 80); ctx.lineTo(24, 80); ctx.lineTo(24, 44); ctx.lineTo(14, 44);
        ctx.closePath(); ctx.fill();
    } else if (iconName === 'nav_auction') {
        ctx.fillStyle = gGold;
        ctx.beginPath(); ctx.roundRect(24, 20, 48, 22, 8); ctx.fill();
        ctx.fillStyle = gEmerald;
        ctx.fillRect(43, 42, 10, 36);
    } else if (iconName === 'nav_minigame') {
        const cols = ['#10b981', '#f59e0b', '#0ea5e9', '#ec4899', '#8b5cf6', '#eab308'];
        for (let i = 0; i < 6; i++) {
            ctx.fillStyle = cols[i];
            ctx.beginPath();
            ctx.moveTo(48, 48);
            ctx.arc(48, 48, 34, (i * Math.PI) / 3, ((i + 1) * Math.PI) / 3);
            ctx.closePath();
            ctx.fill();
        }
        ctx.fillStyle = '#ffffff';
        ctx.beginPath(); ctx.arc(48, 48, 10, 0, Math.PI * 2); ctx.fill();
    } else if (iconName === 'smart_otp_key') {
        ctx.fillStyle = gGold;
        ctx.beginPath(); ctx.arc(34, 48, 18, 0, Math.PI * 2); ctx.fill();
        ctx.fillRect(48, 43, 34, 10);
        ctx.fillRect(64, 53, 7, 12);
        ctx.fillRect(75, 53, 7, 16);
        ctx.fillStyle = '#052e16';
        ctx.beginPath(); ctx.arc(34, 48, 6, 0, Math.PI * 2); ctx.fill();
    } else if (iconName === 'notif_bell') {
        ctx.fillStyle = gGold;
        ctx.beginPath();
        ctx.moveTo(48, 14);
        ctx.quadraticCurveTo(72, 18, 74, 58);
        ctx.lineTo(82, 68);
        ctx.lineTo(14, 68);
        ctx.lineTo(22, 58);
        ctx.quadraticCurveTo(24, 18, 48, 14);
        ctx.fill();
        ctx.fillStyle = '#ef4444';
        ctx.beginPath(); ctx.arc(48, 76, 9, 0, Math.PI * 2); ctx.fill();
    } else if (iconName === 'soundbox_speaker') {
        ctx.fillStyle = gEmerald;
        ctx.beginPath();
        ctx.moveTo(18, 36); ctx.lineTo(36, 36); ctx.lineTo(56, 18);
        ctx.lineTo(56, 78); ctx.lineTo(36, 60); ctx.lineTo(18, 60);
        ctx.closePath(); ctx.fill();
        ctx.strokeStyle = gGold;
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.arc(58, 48, 14, -0.7, 0.7); ctx.stroke();
        ctx.beginPath(); ctx.arc(58, 48, 24, -0.8, 0.8); ctx.stroke();
    } else if (iconName === 'admin_crown_shield') {
        ctx.fillStyle = gGold;
        ctx.beginPath();
        ctx.moveTo(48, 8); ctx.lineTo(82, 22); ctx.lineTo(82, 50);
        ctx.quadraticCurveTo(82, 78, 48, 88);
        ctx.quadraticCurveTo(14, 78, 14, 50);
        ctx.lineTo(14, 22); ctx.closePath(); ctx.fill();
        ctx.fillStyle = '#052e16';
        ctx.beginPath();
        ctx.moveTo(28, 58); ctx.lineTo(28, 36); ctx.lineTo(40, 46);
        ctx.lineTo(48, 30); ctx.lineTo(56, 46); ctx.lineTo(68, 36);
        ctx.lineTo(68, 58); ctx.closePath(); ctx.fill();
    } else if (iconName === 'hardware_garage') {
        ctx.fillStyle = gEmerald;
        ctx.beginPath(); ctx.roundRect(22, 22, 52, 52, 10); ctx.fill();
        ctx.strokeStyle = gGold;
        ctx.lineWidth = 4;
        for (let i = 28; i <= 68; i += 12) {
            ctx.beginPath();
            ctx.moveTo(i, 10); ctx.lineTo(i, 22);
            ctx.moveTo(i, 74); ctx.lineTo(i, 86);
            ctx.moveTo(10, i); ctx.lineTo(22, i);
            ctx.moveTo(74, i); ctx.lineTo(86, i);
            ctx.stroke();
        }
        ctx.fillStyle = '#052e16';
        ctx.beginPath(); ctx.roundRect(34, 34, 28, 28, 6); ctx.fill();
    } else if (iconName === 'metal_card_3d') {
        ctx.fillStyle = gEmerald;
        ctx.beginPath(); ctx.roundRect(10, 22, 76, 52, 12); ctx.fill();
        ctx.fillStyle = gGold;
        ctx.beginPath(); ctx.roundRect(20, 36, 18, 14, 4); ctx.fill();
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(20, 60); ctx.lineTo(66, 60); ctx.stroke();
    } else if (iconName === 'fingerprint_scan') {
        ctx.strokeStyle = gEmerald;
        ctx.lineWidth = 4;
        for (let r = 10; r <= 34; r += 8) {
            ctx.beginPath();
            ctx.arc(48, 50, r, Math.PI * 1.1, Math.PI * 1.9);
            ctx.stroke();
            ctx.beginPath();
            ctx.arc(48, 50, r, 0.2, Math.PI * 0.8);
            ctx.stroke();
        }
    } else if (iconName === 'face_mesh_id') {
        ctx.strokeStyle = gEmerald;
        ctx.lineWidth = 4;
        ctx.beginPath(); ctx.roundRect(16, 16, 64, 64, 16); ctx.stroke();
        ctx.fillStyle = gGold;
        ctx.beginPath(); ctx.arc(36, 40, 4, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.arc(60, 40, 4, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.arc(48, 50, 3, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = gGold;
        ctx.beginPath(); ctx.arc(48, 56, 12, 0.2, Math.PI - 0.2); ctx.stroke();
    } else if (iconName === 'shake_phone') {
        ctx.save();
        ctx.translate(48, 48);
        ctx.rotate(-0.22);
        ctx.fillStyle = gEmerald;
        ctx.beginPath(); ctx.roundRect(-18, -30, 36, 60, 8); ctx.fill();
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(-13, -22, 26, 42);
        ctx.restore();
        ctx.strokeStyle = gGold;
        ctx.lineWidth = 4;
        ctx.beginPath(); ctx.arc(48, 48, 38, -0.8, -0.2); ctx.stroke();
        ctx.beginPath(); ctx.arc(48, 48, 38, 2.2, 2.8); ctx.stroke();
    } else if (iconName === 'privacy_shield') {
        ctx.fillStyle = gEmerald;
        ctx.beginPath();
        ctx.moveTo(48, 10); ctx.lineTo(80, 22); ctx.lineTo(80, 50);
        ctx.quadraticCurveTo(80, 76, 48, 86);
        ctx.quadraticCurveTo(16, 76, 16, 50);
        ctx.lineTo(16, 22); ctx.closePath(); ctx.fill();
        ctx.strokeStyle = gGold;
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(28, 66); ctx.lineTo(68, 28); ctx.stroke();
    } else if (iconName === 'wrench_shield') {
        ctx.strokeStyle = gEmerald;
        ctx.lineWidth = 6;
        ctx.beginPath();
        ctx.moveTo(24, 72); ctx.lineTo(62, 34);
        ctx.stroke();
        ctx.fillStyle = gGold;
        ctx.beginPath(); ctx.arc(66, 30, 14, 0, Math.PI * 2); ctx.fill();
    } else if (iconName === 'blockchain_cube') {
        ctx.strokeStyle = gEmerald;
        ctx.lineWidth = 4;
        ctx.strokeRect(18, 28, 36, 36);
        ctx.strokeStyle = gGold;
        ctx.strokeRect(40, 18, 36, 36);
        ctx.beginPath();
        ctx.moveTo(18, 28); ctx.lineTo(40, 18);
        ctx.moveTo(54, 28); ctx.lineTo(76, 18);
        ctx.moveTo(54, 64); ctx.lineTo(76, 54);
        ctx.stroke();
    } else if (iconName === 'eye_open' || iconName === 'eye_closed') {
        ctx.strokeStyle = gEmerald;
        ctx.lineWidth = 5;
        ctx.beginPath();
        ctx.moveTo(12, 48);
        ctx.quadraticCurveTo(48, 20, 84, 48);
        ctx.quadraticCurveTo(48, 76, 12, 48);
        ctx.stroke();
        ctx.fillStyle = gGold;
        ctx.beginPath(); ctx.arc(48, 48, 10, 0, Math.PI * 2); ctx.fill();
        if (iconName === 'eye_closed') {
            ctx.strokeStyle = '#ef4444';
            ctx.lineWidth = 6;
            ctx.beginPath(); ctx.moveTo(20, 74); ctx.lineTo(76, 22); ctx.stroke();
        }
    } else if (iconName === 'user_lock') {
        ctx.fillStyle = gEmerald;
        ctx.beginPath(); ctx.roundRect(22, 42, 52, 40, 10); ctx.fill();
        ctx.strokeStyle = gGold;
        ctx.lineWidth = 6;
        ctx.beginPath(); ctx.arc(48, 42, 16, Math.PI, 0); ctx.stroke();
    } else if (iconName === 'search_lens') {
        ctx.strokeStyle = gEmerald;
        ctx.lineWidth = 6;
        ctx.beginPath(); ctx.arc(42, 42, 22, 0, Math.PI * 2); ctx.stroke();
        ctx.strokeStyle = gGold;
        ctx.beginPath(); ctx.moveTo(58, 58); ctx.lineTo(80, 80); ctx.stroke();
    } else if (iconName === 'sync_arrows') {
        ctx.strokeStyle = gEmerald;
        ctx.lineWidth = 6;
        ctx.beginPath(); ctx.arc(48, 48, 26, 0.3, Math.PI - 0.3); ctx.stroke();
        ctx.strokeStyle = gGold;
        ctx.beginPath(); ctx.arc(48, 48, 26, Math.PI + 0.3, Math.PI * 2 - 0.3); ctx.stroke();
    } else if (iconName === 'close_cross') {
        ctx.strokeStyle = '#ef4444';
        ctx.lineWidth = 7;
        ctx.beginPath();
        ctx.moveTo(24, 24); ctx.lineTo(72, 72);
        ctx.moveTo(72, 24); ctx.lineTo(24, 72);
        ctx.stroke();
    } else if (iconName === 'check_verified') {
        ctx.fillStyle = gEmerald;
        ctx.beginPath(); ctx.arc(48, 48, 36, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 7;
        ctx.beginPath();
        ctx.moveTo(28, 48); ctx.lineTo(42, 62); ctx.lineTo(68, 34);
        ctx.stroke();
    } else {
        ctx.strokeStyle = gEmerald;
        ctx.lineWidth = 8;
        ctx.beginPath(); ctx.arc(48, 48, 22, 0, Math.PI * 2); ctx.stroke();
        for (let i = 0; i < 8; i++) {
            const ang = (i * Math.PI) / 4;
            ctx.beginPath();
            ctx.moveTo(48 + Math.cos(ang) * 24, 48 + Math.sin(ang) * 24);
            ctx.lineTo(48 + Math.cos(ang) * 34, 48 + Math.sin(ang) * 34);
            ctx.stroke();
        }
        ctx.fillStyle = gGold;
        ctx.beginPath(); ctx.arc(48, 48, 9, 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();
}

function renderNexoraCanvasIcons() {
    document.querySelectorAll('canvas.nx-canvas-icon').forEach(cv => {
        const iconName = cv.getAttribute('data-nx-icon') || 'nav_settings';
        drawSingleNexoraCanvasIcon(cv, iconName);
    });
}

function applyRbacVisibilityAcrossUi() {
    const prof = (__nxState.bridgeData && __nxState.bridgeData.user_profile) || __nxState.authUser || {};
    const realIsAdmin = Boolean(__nxState.isLoggedIn && (prof.role === 'admin' || prof.is_admin === true || String(prof.username || '').toLowerCase() === 'admin'));
    __nxState.userRole = realIsAdmin ? 'admin' : (__nxState.isLoggedIn ? 'user' : 'guest');
    __nxState.isAdmin = Boolean(realIsAdmin && !__nxState.previewAsNormalUser);

    const cmdCenter = document.getElementById('nxAdminDefenseCommandCenter');
    if (cmdCenter) {
        cmdCenter.style.display = __nxState.isAdmin ? 'flex' : 'none';
    }
    document.querySelectorAll('[data-admin-only="true"]').forEach(el => {
        el.style.display = __nxState.isAdmin ? '' : 'none';
    });

    const admBadge = document.getElementById('nxAdminCommanderBadgeWrap');
    if (admBadge) {
        admBadge.style.display = __nxState.isAdmin ? 'inline-flex' : 'none';
    }

    const restoreBar = document.getElementById('nxAdminRestoreFloatingBar');
    if (restoreBar) {
        restoreBar.style.display = (realIsAdmin && __nxState.previewAsNormalUser) ? 'inline-flex' : 'none';
    }
    renderNexoraCanvasIcons();
}

function toggleAdminPreviewAsNormalUser(forcePreviewState) {
    __nxState.previewAsNormalUser = typeof forcePreviewState === 'boolean' ? forcePreviewState : !__nxState.previewAsNormalUser;
    applyRbacVisibilityAcrossUi();
    if (__nxState.previewAsNormalUser) {
        nxToast('Đã bật Chế Độ Xem Thử Giao Diện Khách Hàng Thường (Đã ẩn toàn bộ công cụ Admin)!');
    } else {
        nxToast('Đã khôi phục toàn bộ quyền Quản Trị Viên Cấp Cao (ADMIN COMMANDER)!');
    }
}

async function start3SecAdminLockscreenShow() {
    if (!__nxState.isAdmin) {
        nxToast('Chức năng này chỉ dành cho Quản trị viên (Admin)!');
        return;
    }
    const ringWrap = document.getElementById('nxAdmin3SecCountdownBox');
    const cv = document.getElementById('nxAdmin3SecCanvas');
    if (ringWrap) ringWrap.style.display = 'block';
    nxToast('Đang đếm ngược 3.0 giây! Admin hãy bấm nút Nguồn tắt màn hình điện thoại ngay bây giờ!');

    let remainMs = 3000;
    const stepMs = 100;
    const drawCountdown = (ms) => {
        if (!cv) return;
        const ctx = cv.getContext('2d');
        const w = cv.width;
        const h = cv.height;
        ctx.clearRect(0, 0, w, h);
        const pct = Math.max(0, ms) / 3000;
        ctx.lineWidth = 9;
        ctx.strokeStyle = 'rgba(245, 158, 11, 0.22)';
        ctx.beginPath(); ctx.arc(w / 2, h / 2, 42, 0, Math.PI * 2); ctx.stroke();
        ctx.strokeStyle = '#f59e0b';
        ctx.beginPath(); ctx.arc(w / 2, h / 2, 42, -Math.PI / 2, -Math.PI / 2 + pct * Math.PI * 2); ctx.stroke();
        ctx.fillStyle = '#052e16';
        ctx.font = 'bold 18px sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText((ms / 1000).toFixed(1) + 's', w / 2, h / 2);
    };
    drawCountdown(remainMs);

    const timer = setInterval(async () => {
        remainMs -= stepMs;
        drawCountdown(Math.max(0, remainMs));
        if (remainMs <= 0) {
            clearInterval(timer);
            try {
                const res = await fetch(nxApiUrl('/api/mobile/admin/defense-action'), {
                    method: 'POST',
                    headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
                    body: JSON.stringify({ sub_action: 'lockscreen_show_3s' })
                });
                const data = await res.json();
                if (res.ok && data.ok) {
                    const batch = data.notifications_batch || [];
                    batch.forEach((it, idx) => {
                        setTimeout(() => {
                            triggerNativeOrWebLockScreenNotification(it.title, it.message, it.target_url);
                        }, idx * 450);
                    });
                    speakBalanceChangeByAiSoundbox(data.soundbox_speech);
                    await syncMobileBridge();
                } else {
                    nxToast(data.error || 'Không thể thực thi lệnh Admin!');
                }
            } catch (e) {}
        }
    }, stepMs);
}

async function runAdminDefenseCommand(subAction) {
    if (!__nxState.isAdmin) {
        nxToast('Chức năng này chỉ dành cho Quản trị viên cấp cao (Admin)!');
        return;
    }
    try {
        const res = await fetch(nxApiUrl('/api/mobile/admin/defense-action'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({ sub_action: subAction })
        });
        const data = await res.json();
        if (res.ok && data.ok) {
            nxToast(data.message || 'Đã thực thi lệnh điều hành Admin!');
            if (data.title && data.notification_body) {
                triggerNativeOrWebLockScreenNotification(data.title, data.notification_body);
            }
            if (data.soundbox_speech) {
                speakBalanceChangeByAiSoundbox(data.soundbox_speech);
            }
            await syncMobileBridge();
        } else {
            nxToast(data.error || 'Từ chối truy cập!');
        }
    } catch (e) {
        nxToast('Lỗi kết nối khi thực thi lệnh Admin!');
    }
}

function render3DVirtualEmeraldCard() {
    const frontCv = document.getElementById('nxMetalCardFrontCanvas');
    const backCv = document.getElementById('nxMetalCardBackCanvas');
    if (!frontCv || !backCv) return;

    const prof = (__nxState.bridgeData && __nxState.bridgeData.user_profile) || __nxState.authUser || {};
    const vcard = (prof && prof.virtual_card) || {
        holder_name: __nxState.isLoggedIn ? String(prof.full_name || prof.username || 'NEXORA MEMBER').toUpperCase() : 'CHƯA ĐĂNG NHẬP TÀI KHOẢN',
        tier: __nxState.isAdmin ? 'ADMIN FOUNDER EDITION' : (__nxState.isLoggedIn ? 'SILVER MEMBER' : 'LOCKED CARD'),
        masked_number: __nxState.isLoggedIn ? '9704 8888 **** 0000' : '**** **** **** ****',
        full_number: __nxState.isLoggedIn ? '9704 8888 0000 0000' : '**** **** **** ****',
        expiry: __nxState.isLoggedIn ? '12/29' : '--/--',
        cvv: '***',
        cashback_earned: 0,
        cashback_limit: 5000000
    };

    const fCtx = frontCv.getContext('2d');
    const fw = frontCv.width;
    const fh = frontCv.height;
    fCtx.clearRect(0, 0, fw, fh);

    const gFront = fCtx.createLinearGradient(0, 0, fw, fh);
    if (__nxState.isAdmin) {
        gFront.addColorStop(0, '#090d16');
        gFront.addColorStop(0.5, '#064e3b');
        gFront.addColorStop(1, '#b45309');
    } else {
        gFront.addColorStop(0, '#052e16');
        gFront.addColorStop(0.52, '#047857');
        gFront.addColorStop(1, '#10b981');
    }
    fCtx.fillStyle = gFront;
    fCtx.fillRect(0, 0, fw, fh);

    fCtx.strokeStyle = 'rgba(255,255,255,0.06)';
    fCtx.lineWidth = 1;
    for (let y = 8; y < fh; y += 6) {
        fCtx.beginPath(); fCtx.moveTo(0, y); fCtx.lineTo(fw, y); fCtx.stroke();
    }

    fCtx.fillStyle = 'rgba(253, 224, 71, 0.14)';
    fCtx.beginPath();
    fCtx.arc(fw - 50, 45, 95, 0, Math.PI * 2);
    fCtx.fill();

    fCtx.fillStyle = '#fde047';
    fCtx.font = 'bold 13px sans-serif';
    fCtx.textAlign = 'left';
    fCtx.fillText('NEXORA EMERALD METAL CARD', 24, 34);

    fCtx.fillStyle = '#ffffff';
    fCtx.font = 'bold 11px sans-serif';
    fCtx.textAlign = 'right';
    fCtx.fillText(vcard.tier, fw - 24, 34);

    const gChip = fCtx.createLinearGradient(24, 62, 78, 102);
    gChip.addColorStop(0, '#fef08a');
    gChip.addColorStop(0.5, '#f59e0b');
    gChip.addColorStop(1, '#b45309');
    fCtx.fillStyle = gChip;
    fCtx.beginPath(); fCtx.roundRect(24, 62, 54, 40, 8); fCtx.fill();
    fCtx.strokeStyle = '#78350f';
    fCtx.lineWidth = 1.5;
    fCtx.strokeRect(36, 62, 14, 40);
    fCtx.strokeRect(24, 76, 54, 12);

    fCtx.strokeStyle = '#fde047';
    fCtx.lineWidth = 2.5;
    for (let r = 8; r <= 20; r += 6) {
        fCtx.beginPath(); fCtx.arc(94, 82, r, -0.6, 0.6); fCtx.stroke();
    }

    const dispNum = (__nxState.cardCvvUnlocked && __nxState.isLoggedIn && !__nxState.privacyTiltLocked)
        ? vcard.full_number
        : vcard.masked_number;
    fCtx.fillStyle = '#ffffff';
    fCtx.font = 'bold 21px monospace';
    fCtx.textAlign = 'left';
    fCtx.fillText(dispNum, 24, 144);

    fCtx.fillStyle = 'rgba(255,255,255,0.75)';
    fCtx.font = '10px sans-serif';
    fCtx.fillText('CHỦ THẺ / CARDHOLDER', 24, 174);
    fCtx.fillText('HẠN THẺ', fw - 95, 174);

    fCtx.fillStyle = '#fde047';
    fCtx.font = 'bold 14px sans-serif';
    fCtx.fillText(String(vcard.holder_name).slice(0, 26), 24, 196);
    fCtx.fillText(vcard.expiry || '--/--', fw - 95, 196);

    const bCtx = backCv.getContext('2d');
    const bw = backCv.width;
    const bh = backCv.height;
    bCtx.clearRect(0, 0, bw, bh);

    const gBack = bCtx.createLinearGradient(0, 0, bw, bh);
    gBack.addColorStop(0, '#022c22');
    gBack.addColorStop(1, '#064e3b');
    bCtx.fillStyle = gBack;
    bCtx.fillRect(0, 0, bw, bh);

    bCtx.fillStyle = '#090d16';
    bCtx.fillRect(0, 26, bw, 42);

    bCtx.fillStyle = '#e2e8f0';
    bCtx.beginPath(); bCtx.roundRect(24, 84, 230, 34, 6); bCtx.fill();
    bCtx.fillStyle = '#0f172a';
    bCtx.font = 'italic bold 13px sans-serif';
    bCtx.textAlign = 'left';
    bCtx.fillText('Nexora Escrow Verified', 34, 106);

    bCtx.fillStyle = '#fde047';
    bCtx.beginPath(); bCtx.roundRect(268, 84, 92, 34, 6); bCtx.fill();
    bCtx.fillStyle = '#052e16';
    bCtx.font = 'bold 14px monospace';
    bCtx.textAlign = 'center';
    const cvvTxt = (__nxState.cardCvvUnlocked && __nxState.isLoggedIn && !__nxState.privacyTiltLocked) ? ('CVV: ' + vcard.cvv) : 'CVV: ***';
    bCtx.fillText(cvvTxt, 314, 106);

    const cbEarned = Number(vcard.cashback_earned || 0);
    const cbLimit = Math.max(1, Number(vcard.cashback_limit || 5000000));
    const cbPct = Math.min(1, cbEarned / cbLimit);

    bCtx.textAlign = 'left';
    bCtx.fillStyle = '#ffffff';
    bCtx.font = 'bold 12px sans-serif';
    bCtx.fillText(`Hạn mức Hoàn tiền Cashback 5%: ${cbEarned.toLocaleString('vi-VN')} / ${cbLimit.toLocaleString('vi-VN')} ₫`, 24, 148);

    bCtx.fillStyle = 'rgba(255,255,255,0.18)';
    bCtx.beginPath(); bCtx.roundRect(24, 160, bw - 48, 14, 7); bCtx.fill();
    bCtx.fillStyle = '#10b981';
    bCtx.beginPath(); bCtx.roundRect(24, 160, Math.max(8, (bw - 48) * cbPct), 14, 7); bCtx.fill();

    bCtx.fillStyle = 'rgba(255,255,255,0.75)';
    bCtx.font = '11px sans-serif';
    bCtx.fillText('Chạm vào thẻ để lật Mặt Trước / Mặt Sau • Bảo mật phần cứng thực tế', 24, 198);
}

function toggleFlip3DMetalCard() {
    __nxState.cardFlipped = !__nxState.cardFlipped;
    const inner = document.getElementById('nxMetalCard3DInner');
    if (inner) inner.classList.toggle('is-flipped', __nxState.cardFlipped);
    render3DVirtualEmeraldCard();
}

function handle3DCardTouchMove(ev) {
    const box = document.getElementById('nxMetalCard3DInner');
    if (!box) return;
    const touch = (ev.touches && ev.touches[0]) || ev;
    const rect = box.getBoundingClientRect();
    const dx = (touch.clientX - (rect.left + rect.width / 2)) / (rect.width / 2);
    const dy = (touch.clientY - (rect.top + rect.height / 2)) / (rect.height / 2);
    const rotY = (__nxState.cardFlipped ? 180 : 0) + dx * 12;
    const rotX = -dy * 10;
    box.style.transform = `rotateY(${rotY.toFixed(1)}deg) rotateX(${rotX.toFixed(1)}deg)`;
}

function reset3DCardTilt() {
    const box = document.getElementById('nxMetalCard3DInner');
    if (!box) return;
    box.style.transform = __nxState.cardFlipped ? 'rotateY(180deg)' : 'rotateY(0deg)';
}

function requestUnlockCardCvvWithBiometric() {
    if (!requireMobileLoginForAction('mở khóa số thẻ 16 số & mã CVV')) return;
    if (__nxState.cardCvvUnlocked) {
        __nxState.cardCvvUnlocked = false;
        render3DVirtualEmeraldCard();
        nxToast('Đã ẩn bảo mật số thẻ và mã CVV!');
        return;
    }
    openBiometricShieldModal('Xác thực bảo mật thiết bị để mở khóa 16 số thẻ & mã CVV động', () => {
        __nxState.cardCvvUnlocked = true;
        if (!__nxState.cardFlipped) toggleFlip3DMetalCard();
        else render3DVirtualEmeraldCard();
        nxToast('Đã xác thực thành công và mở khóa 16 số thẻ & mã CVV!');
    });
}

async function detectDeviceSecurityCapabilities() {
    let hasPlatformBio = false;

    try {
        if (window.NexoraNativeBridge && typeof window.NexoraNativeBridge.hasHardwareBiometric === 'function') {
            hasPlatformBio = Boolean(window.NexoraNativeBridge.hasHardwareBiometric());
        }
    } catch (e) {}

    if (!hasPlatformBio) {
        try {
            if (window.PublicKeyCredential && typeof PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable === 'function') {
                hasPlatformBio = Boolean(await PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable());
            }
        } catch (e) {}
    }

    __nxState.deviceCaps = {
        hasPlatformBiometric: hasPlatformBio,
        hasWalletPin: true,
        checked: true
    };
    return __nxState.deviceCaps;
}

function ensureAdaptiveBiometricModalDom() {
    const modal = document.getElementById('nxBiometricShieldModal');
    if (!modal) return;
    const sheet = modal.querySelector('.nx-modal-sheet');
    if (!sheet) return;
    if (sheet.getAttribute('data-v16-bio') === '1') return;
    sheet.setAttribute('data-v16-bio', '1');
    sheet.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
            <strong style="font-size:0.96rem;">Khiên Bảo Mật Thiết Bị &amp; Mã PIN Ví SQLite</strong>
            <button class="nx-eye-btn" onclick="closeNxModal('nxBiometricShieldModal')">Đóng</button>
        </div>
        <div id="nxBiometricReasonText" style="font-size:0.78rem;color:var(--nx-muted);margin-bottom:8px;">Yêu cầu xác thực bảo mật trước khi thực hiện giao dịch</div>
        <div id="nxBioHardwareCapBadge" style="font-size:0.72rem;font-weight:800;padding:6px 10px;border-radius:10px;background:var(--nx-surface-2);color:var(--nx-primary);margin-bottom:10px;">
            Đang kiểm tra cảm biến sinh trắc học phần cứng của máy...
        </div>
        <div style="display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin-bottom:12px;">
            <button type="button" id="nxBioTabFingerprint" class="nx-eye-btn" style="display:none;padding:8px 14px;" onclick="switchBiometricMode('fingerprint')">
                <canvas class="nx-canvas-icon-xs nx-canvas-icon" data-nx-icon="fingerprint_scan" width="96" height="96"></canvas>
                <span>Sinh Trắc Học Hệ Điều Hành</span>
            </button>
            <button type="button" id="nxBioTabWalletPin" class="nx-eye-btn" style="padding:8px 14px;" onclick="switchBiometricMode('pin')">
                <canvas class="nx-canvas-icon-xs nx-canvas-icon" data-nx-icon="user_lock" width="96" height="96"></canvas>
                <span>Mã PIN Ví 6 Số (SQLite)</span>
            </button>
        </div>
        <div id="nxBioScannerViewportWrap" style="display:none;position:relative;width:200px;height:180px;margin:0 auto 12px auto;border-radius:20px;overflow:hidden;border:2px solid var(--nx-primary);background:#052e16;">
            <canvas id="nxBiometricScannerCanvas" width="200" height="180" style="width:100%;height:100%;display:block;"></canvas>
        </div>
        <div id="nxBioWalletPinWrap" style="display:block;padding:12px;border-radius:16px;background:var(--nx-surface-2);border:1px solid var(--nx-border);margin-bottom:12px;">
            <div style="font-size:0.75rem;font-weight:700;margin-bottom:8px;">Nhập Mã PIN Ví 6 Số đã lưu trong SQLite (Mặc định: 123456):</div>
            <input type="password" id="nxBioWalletPinInput" class="nx-pin-shield-input" maxlength="6" inputmode="numeric" placeholder="••••••">
        </div>
        <button type="button" id="nxBioHoldActionBtn" style="width:100%;padding:13px;border:none;border-radius:14px;background:var(--nx-primary-grad);color:#fff;font-weight:800;cursor:pointer;" onclick="executeActiveShieldVerification()">
            XÁC THỰC MÃ PIN VÍ NGAY
        </button>
    `;
    renderNexoraCanvasIcons();
}

function completeBiometricShieldSuccess() {
    closeNxModal('nxBiometricShieldModal');
    if (window.NexoraNativeBridge && typeof window.NexoraNativeBridge.vibrateShort === 'function') {
        try { window.NexoraNativeBridge.vibrateShort(); } catch (e) {}
    }
    if (typeof __nxState.biometricCallback === 'function') {
        const cb = __nxState.biometricCallback;
        __nxState.biometricCallback = null;
        cb();
    }
}

window.onNexoraSystemAuthResult = function(success, msg) {
    if (success) {
        nxToast(msg || 'Xác thực khóa sinh trắc học Hệ điều hành thành công!');
        completeBiometricShieldSuccess();
    } else {
        nxToast(msg || 'Xác thực hệ điều hành bị hủy! Bạn có thể nhập Mã PIN Ví 6 số.');
        switchBiometricMode('pin');
    }
};

async function openBiometricShieldModal(reasonText, onSuccessCallback) {
    ensureAdaptiveBiometricModalDom();
    __nxState.biometricCallback = onSuccessCallback;
    const reasonEl = document.getElementById('nxBiometricReasonText');
    if (reasonEl) reasonEl.textContent = reasonText || 'Yêu cầu xác thực Khiên Bảo Mật Nexora';
    const pinInp = document.getElementById('nxBioWalletPinInput');
    if (pinInp) pinInp.value = '';

    openNxModal('nxBiometricShieldModal');
    const caps = await detectDeviceSecurityCapabilities();

    const fpBtn = document.getElementById('nxBioTabFingerprint');
    const pinBtn = document.getElementById('nxBioTabWalletPin');
    const capBadge = document.getElementById('nxBioHardwareCapBadge');

    if (fpBtn) fpBtn.style.display = caps.hasPlatformBiometric ? 'inline-flex' : 'none';
    if (pinBtn) pinBtn.style.display = 'inline-flex';

    if (capBadge) {
        capBadge.textContent = caps.hasPlatformBiometric
            ? 'Phương thức khả dụng: Sinh Trắc Học Hệ Điều Hành • Mã PIN Ví 6 Số SQLite'
            : 'Thiết bị không có cảm biến vân tay: Đang sử dụng Mã PIN Ví 6 Số SQLite';
    }

    if (caps.hasPlatformBiometric) {
        switchBiometricMode('fingerprint');
    } else {
        switchBiometricMode('pin');
    }
}

function switchBiometricMode(mode) {
    ensureAdaptiveBiometricModalDom();
    const caps = __nxState.deviceCaps || {};
    if (mode === 'fingerprint' && !caps.hasPlatformBiometric) {
        mode = 'pin';
    }
    if (mode !== 'fingerprint') {
        mode = 'pin';
    }
    __nxState.biometricMode = mode;

    const fpBtn = document.getElementById('nxBioTabFingerprint');
    const pinBtn = document.getElementById('nxBioTabWalletPin');
    const viewportWrap = document.getElementById('nxBioScannerViewportWrap');
    const pinWrap = document.getElementById('nxBioWalletPinWrap');
    const holdBtn = document.getElementById('nxBioHoldActionBtn');

    if (fpBtn) {
        fpBtn.style.background = __nxState.biometricMode === 'fingerprint' ? 'var(--nx-primary)' : 'var(--nx-surface-2)';
        fpBtn.style.color = __nxState.biometricMode === 'fingerprint' ? '#fff' : 'var(--nx-text)';
    }
    if (pinBtn) {
        pinBtn.style.background = __nxState.biometricMode === 'pin' ? 'var(--nx-primary)' : 'var(--nx-surface-2)';
        pinBtn.style.color = __nxState.biometricMode === 'pin' ? '#fff' : 'var(--nx-text)';
    }

    if (__nxState.biometricMode === 'fingerprint') {
        if (viewportWrap) viewportWrap.style.display = 'block';
        if (pinWrap) pinWrap.style.display = 'none';
        if (holdBtn) {
            holdBtn.textContent = 'XÁC THỰC VÂN TAY / FACE ID HỆ ĐIỀU HÀNH THẬT';
            holdBtn.onclick = executeActiveShieldVerification;
        }
        drawBiometricScannerCanvas();
    } else {
        if (viewportWrap) viewportWrap.style.display = 'none';
        if (pinWrap) pinWrap.style.display = 'block';
        if (holdBtn) {
            holdBtn.textContent = 'XÁC THỰC MÃ PIN VÍ 6 SỐ (SQLITE)';
            holdBtn.onclick = executeActiveShieldVerification;
        }
    }
}

function drawBiometricScannerCanvas() {
    const cv = document.getElementById('nxBiometricScannerCanvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const w = cv.width;
    const h = cv.height;
    ctx.clearRect(0, 0, w, h);

    ctx.fillStyle = '#052e16';
    ctx.fillRect(0, 0, w, h);
    const cx = w / 2;
    const cy = h / 2;
    for (let r = 14; r <= 62; r += 10) {
        ctx.strokeStyle = '#10b981';
        ctx.lineWidth = 4;
        ctx.beginPath();
        ctx.arc(cx, cy, r, Math.PI * 1.08, Math.PI * 1.92);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(cx, cy, r, 0.15, Math.PI * 0.85);
        ctx.stroke();
    }
    ctx.strokeStyle = '#fde047';
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.arc(cx, cy, 74, 0, Math.PI * 2);
    ctx.stroke();
}

async function triggerHardwarePlatformBiometricAuth() {
    if (window.NexoraNativeBridge && typeof window.NexoraNativeBridge.requestSystemAuth === 'function') {
        try {
            window.NexoraNativeBridge.requestSystemAuth('Xác thực sinh trắc học Nexora Pay');
            return;
        } catch (e) {}
    }
    if (window.PublicKeyCredential && navigator.credentials && typeof navigator.credentials.create === 'function') {
        try {
            const challengeBytes = new Uint8Array(32);
            if (window.crypto && window.crypto.getRandomValues) {
                window.crypto.getRandomValues(challengeBytes);
            }
            const userIdBytes = new Uint8Array(16);
            userIdBytes[0] = Number((__nxState.authUser && __nxState.authUser.id) || 1) & 255;
            const rpHost = window.location.hostname || 'localhost';

            const cred = await navigator.credentials.create({
                publicKey: {
                    challenge: challengeBytes,
                    rp: { name: 'Nexora Super-App', id: rpHost },
                    user: {
                        id: userIdBytes,
                        name: String((__nxState.authUser && __nxState.authUser.username) || 'nexora_user'),
                        displayName: String((__nxState.authUser && __nxState.authUser.full_name) || 'Nexora User')
                    },
                    pubKeyCredParams: [{ type: 'public-key', alg: -7 }, { type: 'public-key', alg: -257 }],
                    authenticatorSelection: {
                        authenticatorAttachment: 'platform',
                        userVerification: 'required'
                    },
                    timeout: 45000
                }
            });
            if (cred) {
                nxToast('Đã xác thực Sinh trắc học phần cứng của Hệ điều hành thành công!');
                completeBiometricShieldSuccess();
                return;
            }
        } catch (err) {
            nxToast('Không thể hoàn tất xác thực sinh trắc học Hệ điều hành. Vui lòng nhập Mã PIN Ví 6 số!');
            switchBiometricMode('pin');
            return;
        }
    }
    nxToast('Thiết bị chưa kích hoạt khóa sinh trắc học Hệ điều hành. Vui lòng nhập Mã PIN Ví 6 số!');
    switchBiometricMode('pin');
}

async function submitWalletPinShieldVerify() {
    if (!requireMobileLoginForAction('xác thực Mã PIN Ví')) return;
    const pinInp = document.getElementById('nxBioWalletPinInput');
    const pinVal = (pinInp ? pinInp.value : '').trim();
    if (!pinVal || pinVal.length < 4) {
        nxToast('Vui lòng nhập Mã PIN Ví gồm 6 chữ số!');
        return;
    }
    try {
        const res = await fetch(nxApiUrl('/api/mobile/verify-wallet-pin'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({
                user_id: __nxState.authUser.id,
                wallet_pin: pinVal
            })
        });
        const data = await res.json();
        if (res.ok && data.ok && data.verified) {
            nxToast(data.message || 'Xác thực Mã PIN Ví thành công!');
            completeBiometricShieldSuccess();
        } else {
            nxToast(data.error || 'Mã PIN Ví không chính xác!');
        }
    } catch (e) {
        nxToast('Lỗi kết nối khi đối soát Mã PIN Ví trong SQLite!');
    }
}

async function executeActiveShieldVerification() {
    if (__nxState.biometricMode === 'fingerprint') {
        await triggerHardwarePlatformBiometricAuth();
    } else {
        await submitWalletPinShieldVerify();
    }
}

async function startBiometricScanHold() {
    await executeActiveShieldVerification();
}

async function openHardwareGarageModal() {
    if (!requireMobileLoginForAction('mở Tủ Thiết Bị & Hộ Chiếu Bảo Hành SHA-256')) return;
    openNxModal('nxHardwareGarageModal');
    try {
        const res = await fetch(nxApiUrl('/api/mobile/hardware-garage?_t=' + Date.now()), { headers: nxAuthHeaders() });
        const data = await res.json();
        if (res.ok && data.ok) {
            __nxState.garageList = data.garage_items || [];
            renderHardwareGarageModalContent();
        }
    } catch (e) {}
}

function renderHardwareGarageModalContent() {
    const list = __nxState.garageList || [];
    const tabsBox = document.getElementById('nxGarageDeviceSelectorTabs');
    const metaBox = document.getElementById('nxGarageSelectedMetaBox');
    const ringCv = document.getElementById('nxGarageWarrantyRingCanvas');
    const chainCv = document.getElementById('nxGarageBlockchainCanvas');

    if (!list.length) {
        if (__nxState.chainAnimTimer) {
            clearInterval(__nxState.chainAnimTimer);
            __nxState.chainAnimTimer = null;
        }
        if (tabsBox) tabsBox.innerHTML = '';
        if (ringCv) {
            const rCtx = ringCv.getContext('2d');
            rCtx.clearRect(0, 0, ringCv.width, ringCv.height);
            rCtx.strokeStyle = 'rgba(5, 150, 105, 0.2)';
            rCtx.lineWidth = 8;
            rCtx.beginPath(); rCtx.arc(ringCv.width / 2, ringCv.height / 2, 38, 0, Math.PI * 2); rCtx.stroke();
            rCtx.fillStyle = '#64748b';
            rCtx.font = 'bold 11px sans-serif';
            rCtx.textAlign = 'center';
            rCtx.fillText('0 thiết bị', ringCv.width / 2, ringCv.height / 2 + 4);
        }
        if (chainCv) {
            const cCtx = chainCv.getContext('2d');
            cCtx.clearRect(0, 0, chainCv.width, chainCv.height);
            cCtx.fillStyle = '#052e16';
            cCtx.beginPath(); cCtx.roundRect(0, 0, chainCv.width, chainCv.height, 14); cCtx.fill();
            cCtx.fillStyle = '#fde047';
            cCtx.font = 'bold 12px sans-serif';
            cCtx.textAlign = 'center';
            cCtx.fillText('Chưa có chuỗi khối bảo hành nào được kích hoạt', chainCv.width / 2, chainCv.height / 2 + 4);
        }
        if (metaBox) {
            metaBox.innerHTML = `
                <div style="font-size:0.8rem;font-weight:700;color:var(--nx-text);margin-bottom:8px;">
                    Bạn chưa có thiết bị nào kích hoạt bảo hành điện tử. Hãy mua sắm tại Cổng Nexora Mall để nhận Hộ chiếu Bảo hành 4-Block SHA-256.
                </div>
                <button type="button" class="nx-eye-btn" style="background:var(--nx-primary);color:#fff;padding:7px 12px;" onclick="closeNxModal('nxHardwareGarageModal');openInAppWebGateway('/services/home/index.html', 'Toàn Sàn Nexora Mall')">
                    Mở Cổng Nexora Mall Mua Sắm Ngay &gt;
                </button>
            `;
        }
        return;
    }

    if (__nxState.selectedGarageIdx >= list.length) __nxState.selectedGarageIdx = 0;
    const item = list[__nxState.selectedGarageIdx];

    if (tabsBox) {
        tabsBox.innerHTML = list.map((it, idx) => {
            const act = idx === __nxState.selectedGarageIdx;
            return `<button type="button" class="nx-eye-btn" style="background:${act ? 'var(--nx-primary)' : 'var(--nx-surface-2)'};color:${act ? '#fff' : 'var(--nx-text)'};" onclick="__nxState.selectedGarageIdx=${idx};renderHardwareGarageModalContent();">
                ${it.brand || 'NEXORA'} • ${it.serial_no}
            </button>`;
        }).join('');
    }

    if (metaBox) {
        metaBox.innerHTML = `
            <div style="font-weight:800;font-size:0.88rem;margin-bottom:4px;">${item.product_name}</div>
            <div style="font-size:0.75rem;color:var(--nx-muted);margin-bottom:4px;">Số Serial: <code>${item.serial_no}</code> • Ngày kích hoạt: <strong>${item.purchase_date}</strong></div>
            <div style="font-size:0.72rem;color:var(--nx-primary);word-break:break-all;">Merkle Root SHA-256: <code>0x${String(item.merkle_root_hash || '').slice(0, 24)}...</code></div>
        `;
    }

    drawGarageWarrantyCountdownCanvas(item);
    if (__nxState.chainAnimTimer) clearInterval(__nxState.chainAnimTimer);
    __nxState.chainAnimTimer = setInterval(() => {
        __nxState.chainAnimTick = (__nxState.chainAnimTick + 1) % 100;
        drawGarage4BlockChainCanvas(item, __nxState.chainAnimTick);
    }, 80);
}

function drawGarageWarrantyCountdownCanvas(item) {
    const cv = document.getElementById('nxGarageWarrantyRingCanvas');
    if (!cv || !item) return;
    const ctx = cv.getContext('2d');
    const w = cv.width;
    const h = cv.height;
    ctx.clearRect(0, 0, w, h);

    const rem = Number(item.remaining_days || 1075);
    const tot = Math.max(1, Number(item.total_days || 1095));
    const pct = Math.min(1, rem / tot);

    ctx.lineWidth = 10;
    ctx.strokeStyle = 'rgba(5, 150, 105, 0.16)';
    ctx.beginPath(); ctx.arc(w / 2, h / 2, 42, 0, Math.PI * 2); ctx.stroke();

    ctx.strokeStyle = '#059669';
    ctx.beginPath(); ctx.arc(w / 2, h / 2, 42, -Math.PI / 2, -Math.PI / 2 + pct * Math.PI * 2); ctx.stroke();

    ctx.fillStyle = '#052e16';
    ctx.font = 'bold 14px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(rem + ' ngày', w / 2, h / 2 - 2);
    ctx.fillStyle = '#166534';
    ctx.font = '10px sans-serif';
    ctx.fillText('/ ' + tot + ' ngày (36T)', w / 2, h / 2 + 14);
}

function drawGarage4BlockChainCanvas(item, tick) {
    const cv = document.getElementById('nxGarageBlockchainCanvas');
    if (!cv || !item) return;
    const ctx = cv.getContext('2d');
    const w = cv.width;
    const h = cv.height;
    ctx.clearRect(0, 0, w, h);

    ctx.fillStyle = '#052e16';
    ctx.beginPath(); ctx.roundRect(0, 0, w, h, 14); ctx.fill();

    const labels = ['B1: Xuất Xưởng', 'B2: Kiểm Định', 'B3: Khóa Escrow', 'B4: BH 36 Tháng'];
    const xs = [52, 144, 236, 328];
    const y = 52;

    ctx.strokeStyle = '#10b981';
    ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(xs[0], y); ctx.lineTo(xs[3], y); ctx.stroke();

    const pulseX = xs[0] + ((tick / 100) * (xs[3] - xs[0]));
    ctx.fillStyle = '#fde047';
    ctx.beginPath(); ctx.arc(pulseX, y, 6, 0, Math.PI * 2); ctx.fill();

    xs.forEach((x, idx) => {
        ctx.fillStyle = '#047857';
        ctx.strokeStyle = '#fde047';
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.roundRect(x - 36, y - 22, 72, 44, 8); ctx.fill(); ctx.stroke();
        ctx.fillStyle = '#ffffff';
        ctx.font = 'bold 10px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(labels[idx], x, y - 3);
        const sh = (item.chain && item.chain[idx] && item.chain[idx].short_hash) ? item.chain[idx].short_hash.slice(0, 10) : '0x9f8a...';
        ctx.fillStyle = '#fde047';
        ctx.font = '9px monospace';
        ctx.fillText(sh, x, y + 12);
    });
}

async function bookHardwareWarrantyService2H() {
    if (!requireMobileLoginForAction('đặt lịch vệ sinh / bảo hành tận nơi 2H')) return;
    const list = __nxState.garageList || [];
    if (!list.length) {
        nxToast('Bạn chưa có thiết bị nào trong Tủ Bảo Hành để đặt lịch!');
        return;
    }
    const item = list[__nxState.selectedGarageIdx] || list[0];
    const srvType = document.getElementById('nxGarageServiceTypeSelect')?.value || 'Vệ sinh tản nhiệt & Tra keo kim loại lỏng tận nơi 2H';
    const srvAddr = (document.getElementById('nxGarageServiceAddressInput')?.value || '').trim();

    try {
        const res = await fetch(nxApiUrl('/api/mobile/hardware-garage/book-service'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({
                garage_id: item.id,
                serial_no: item.serial_no,
                service_type: srvType,
                address: srvAddr
            })
        });
        const data = await res.json();
        if (res.ok && data.ok) {
            nxToast(data.message);
            triggerNativeOrWebLockScreenNotification('[NEXORA CARE 2H] Đã Xác Nhận Lịch Hẹn', data.message);
        } else {
            nxToast(data.error || 'Không thể đặt lịch bảo hành!');
        }
    } catch (e) {
        nxToast('Lỗi kết nối khi đặt lịch bảo hành!');
    }
}

window.onNexoraDeviceShake = async function() {
    const now = Date.now();
    if (now - __nxState.lastShakeTs < 2500) return;
    __nxState.lastShakeTs = now;

    if (__nxState.shakeMode === 'qr') {
        openMobileQrScannerCenter();
        return;
    }
    if (!requireMobileLoginForAction('lắc máy mở Rương Lì Xì Lục Bảo')) return;
    openNxModal('nxShakeRewardModal');
    try {
        const res = await fetch(nxApiUrl('/api/mobile/sensors/shake-reward'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({})
        });
        const data = await res.json();
        if (res.ok && data.ok) {
            drawShakeRewardChestCanvas(data.reward_coins || 15000);
            speakBalanceChangeByAiSoundbox(data.soundbox_speech || data.message);
            nxToast(data.message);
            await syncMobileBridge();
        }
    } catch (e) {}
};

function drawShakeRewardChestCanvas(rewardCoins) {
    const cv = document.getElementById('nxShakeChestCanvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const w = cv.width;
    const h = cv.height;
    ctx.clearRect(0, 0, w, h);

    ctx.fillStyle = '#052e16';
    ctx.beginPath(); ctx.roundRect(0, 0, w, h, 18); ctx.fill();

    ctx.fillStyle = '#f59e0b';
    ctx.beginPath(); ctx.roundRect(w / 2 - 58, 68, 116, 76, 12); ctx.fill();
    ctx.fillStyle = '#059669';
    ctx.fillRect(w / 2 - 58, 96, 116, 16);

    ctx.fillStyle = '#fde047';
    ctx.font = 'bold 24px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('+' + Number(rewardCoins || 15000).toLocaleString('vi-VN') + ' XU', w / 2, 46);
    ctx.fillStyle = '#ffffff';
    ctx.font = '12px sans-serif';
    ctx.fillText('Đã cộng trực tiếp vào Ví Lục Bảo Nexora Pay (SQLite)', w / 2, 168);
}

window.onNexoraPrivacyTilt = function(isTiltedOrFaceDown) {
    const nextState = Boolean(isTiltedOrFaceDown);
    if (nextState !== __nxState.privacyTiltLocked) {
        __nxState.privacyTiltLocked = nextState;
        const shieldBanner = document.getElementById('nxPrivacyTiltShieldBanner');
        if (shieldBanner) shieldBanner.style.display = nextState ? 'flex' : 'none';
        if (typeof renderBridgeDataToUi === 'function') renderBridgeDataToUi();
    }
};

function initHardwareSensorsListeners() {
    if (typeof window.DeviceOrientationEvent !== 'undefined') {
        window.addEventListener('deviceorientation', ev => {
            const gamma = Math.abs(Number(ev.gamma || 0));
            const beta = Math.abs(Number(ev.beta || 0));
            if (gamma > 58 || beta > 145) {
                window.onNexoraPrivacyTilt(true);
            } else if (gamma < 35 && beta < 120 && __nxState.privacyTiltLocked) {
                window.onNexoraPrivacyTilt(false);
            }
        });
    }
    if (typeof window.DeviceMotionEvent !== 'undefined') {
        let lastAcc = { x: 0, y: 0, z: 0 };
        window.addEventListener('devicemotion', ev => {
            const acc = ev.accelerationIncludingGravity;
            if (!acc) return;
            if (Number(acc.z || 0) < -7.8) {
                window.onNexoraPrivacyTilt(true);
            }
            const dx = Math.abs((acc.x || 0) - lastAcc.x);
            const dy = Math.abs((acc.y || 0) - lastAcc.y);
            const dz = Math.abs((acc.z || 0) - lastAcc.z);
            lastAcc = { x: acc.x || 0, y: acc.y || 0, z: acc.z || 0 };
            if (dx + dy + dz > 24) {
                window.onNexoraDeviceShake();
            }
        });
    }
}

async function nxApplyTheme(themeId, syncServer = true) {
    __nxState.themeId = themeId || 'emerald_fintech_light';
    localStorage.setItem('nexora_active_theme', __nxState.themeId);
    document.documentElement.setAttribute('data-nx-theme', __nxState.themeId);
    document.body.setAttribute('data-nx-theme', __nxState.themeId);
    if (window.NexoraNativeBridge && typeof window.NexoraNativeBridge.syncTheme === 'function') {
        try { window.NexoraNativeBridge.syncTheme(__nxState.themeId); } catch (e) {}
    }
    if (typeof renderThemeModalList === 'function') renderThemeModalList();
    renderNexoraCanvasIcons();
    render3DVirtualEmeraldCard();
    if (syncServer) {
        try {
            await fetch(nxApiUrl('/api/mobile/theme-sync'), {
                method: 'POST',
                headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
                body: JSON.stringify({ theme_id: __nxState.themeId, source: 'nexora_mobile_app' })
            });
        } catch (e) {}
    }
}

async function nxApplyCvdMode(cvdId, syncServer = true) {
    __nxState.cvdMode = cvdId || 'standard';
    localStorage.setItem('nexora_cvd_mode', __nxState.cvdMode);
    document.documentElement.setAttribute('data-nx-cvd', __nxState.cvdMode);
    document.body.setAttribute('data-nx-cvd', __nxState.cvdMode);
    renderCvdAccessibilityOptions();
    if (syncServer) {
        try {
            await fetch(nxApiUrl('/api/account/update-settings'), {
                method: 'POST',
                headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
                body: JSON.stringify({ cvd_mode: __nxState.cvdMode })
            });
        } catch (e) {}
    }
}

function renderCvdAccessibilityOptions() {
    const box = document.getElementById('nxCvdModeSelectorList');
    const previewBox = document.getElementById('nxCvdLivePreviewBox');
    const activeObj = NX_CVD_MODES.find(m => m.id === __nxState.cvdMode) || NX_CVD_MODES[0];

    if (previewBox) {
        previewBox.innerHTML = `
            <div style="font-size:0.74rem;font-weight:700;margin-bottom:6px;">Xem trước trực quan chế độ [${activeObj.name}]:</div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
                <button type="button" style="padding:9px;border:none;border-radius:10px;background:${activeObj.buyColor};color:#fff;font-weight:800;font-size:0.76rem;">${activeObj.buyLabel}</button>
                <button type="button" style="padding:9px;border:none;border-radius:10px;background:${activeObj.sellColor};color:#fff;font-weight:800;font-size:0.76rem;">${activeObj.sellLabel}</button>
            </div>
        `;
    }
    if (!box) return;
    box.innerHTML = NX_CVD_MODES.map(m => {
        const isAct = m.id === __nxState.cvdMode;
        return `<div class="nx-theme-option-card ${isAct ? 'active' : ''}" onclick="nxApplyCvdMode('${m.id}', true)">
            <div style="display:flex;align-items:center;gap:8px;">
                <span style="width:18px;height:18px;border-radius:50%;background:${m.buyColor};display:inline-block;"></span>
                <span style="width:18px;height:18px;border-radius:50%;background:${m.sellColor};display:inline-block;"></span>
                <div style="font-size:0.79rem;font-weight:700;">${m.name}</div>
            </div>
            <span style="font-size:0.74rem;font-weight:800;">${isAct ? 'Đang bật' : 'Chọn'}</span>
        </div>`;
    }).join('');
}

function updateOtpSendButtonLockState(isVerifiedLocked) {
    __nxState.otpSendLocked = Boolean(isVerifiedLocked);
    const sendBtn = document.getElementById('nxBtnSendSecurityOtp');
    const unlockBtn = document.getElementById('nxBtnUnlockReverifyOtp');
    if (sendBtn) {
        sendBtn.disabled = __nxState.otpSendLocked;
        sendBtn.style.opacity = __nxState.otpSendLocked ? '0.55' : '1';
        sendBtn.textContent = __nxState.otpSendLocked
            ? 'Tài Khoản Đã Xác Minh OTP Bảo Mật'
            : 'Gửi Mã OTP Xác Thực (6 Số)';
    }
    if (unlockBtn) {
        unlockBtn.style.display = __nxState.otpSendLocked ? 'inline-block' : 'none';
    }
}

function unlockOtpForPasswordChange() {
    updateOtpSendButtonLockState(false);
    nxToast('Đã mở khóa gửi mã OTP mới để đổi Mật khẩu / Mã PIN!');
}

async function sendMobileSecurityOtp() {
    if (!requireMobileLoginForAction('gửi mã OTP bảo mật')) return;
    const emailInp = document.getElementById('nxOtpEmailInput');
    const email = (emailInp ? emailInp.value : (__nxState.authUser.email || '')).trim();
    try {
        const res = await fetch(nxApiUrl('/api/account/send-security-otp'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({ email, purpose: 'security_verify' })
        });
        const data = await res.json();
        nxToast(data.message || data.error || 'Đã gửi mã OTP!');
        if (data.demo_otp_hint) {
            const otpInp = document.getElementById('nxOtpCodeInput');
            if (otpInp && !otpInp.value) otpInp.value = data.demo_otp_hint;
        }
    } catch (e) {
        nxToast('Không thể kết nối dịch vụ gửi OTP!');
    }
}

async function verifyMobileOtpAndSaveSecurity() {
    if (!requireMobileLoginForAction('xác minh OTP nhận +20.000 Xu')) return;
    const email = (document.getElementById('nxOtpEmailInput')?.value || '').trim();
    const otp_code = (document.getElementById('nxOtpCodeInput')?.value || '').trim();
    const new_password = (document.getElementById('nxOtpNewPasswordInput')?.value || '').trim();
    const new_wallet_pin = (document.getElementById('nxOtpNewPinInput')?.value || '').trim();

    try {
        const res = await fetch(nxApiUrl('/api/account/verify-otp-and-change-password'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({ email, otp_code, new_password, new_wallet_pin })
        });
        const data = await res.json();
        if (res.ok && data.ok) {
            __nxState.emailVerified = true;
            updateOtpSendButtonLockState(true);
            nxToast(data.message || 'Xác minh OTP thành công!');
            if (data.reward_coins_added > 0) {
                speakBalanceChangeByAiSoundbox('Nexora Pay thông báo: Cộng 20 nghìn xu thưởng xác thực bảo mật OTP thành công!');
                triggerNativeOrWebLockScreenNotification('[NEXORA BONUS] +20.000 Xu Bảo Mật OTP', data.message);
            }
            await syncMobileBridge();
        } else {
            nxToast(data.error || 'Mã OTP không hợp lệ!');
        }
    } catch (e) {
        nxToast('Lỗi kết nối khi xác minh mã OTP!');
    }
}

function persistAuthenticatedUserAcrossStorage(userProfile) {
    if (!userProfile) return;
    __nxState.authUser = userProfile;
    __nxState.isLoggedIn = true;
    __nxState.previewAsNormalUser = false;
    __nxState.emailVerified = Boolean(userProfile.email_verified);
    const serialized = JSON.stringify(userProfile);
    localStorage.setItem('nexora_mobile_auth_user', serialized);
    localStorage.setItem('auth_user', serialized);
    localStorage.setItem('nvx_current_user', serialized);
    localStorage.setItem('user_info', serialized);
}

function requireMobileLoginForAction(actionLabel = 'thực hiện chức năng này') {
    if (__nxState.isLoggedIn && __nxState.authUser && __nxState.authUser.id) {
        return true;
    }
    nxToast(`Vui lòng đăng nhập tài khoản Nexora để ${actionLabel}!`);
    openNxModal('nxMobileAuthModal');
    return false;
}

function openHeaderAccountOrProfileCenter() {
    let modal = document.getElementById('nxAccountProfileCenterModal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'nxAccountProfileCenterModal';
        modal.className = 'nx-modal-backdrop';
        modal.innerHTML = `
            <div class="nx-modal-sheet">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
                    <strong style="font-size:0.96rem;">Quản Lý Tài Khoản, Hồ Sơ &amp; Nhật Ký Bảo Mật</strong>
                    <button class="nx-eye-btn" onclick="closeNxModal('nxAccountProfileCenterModal')">Đóng</button>
                </div>
                <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;">
                    <button type="button" class="nx-eye-btn" style="background:var(--nx-primary);color:#fff;padding:8px 14px;" onclick="closeNxModal('nxAccountProfileCenterModal');openNxModal('nxMobileAuthModal');">
                        Đổi Tài Khoản Khác / Đăng Nhập Mới
                    </button>
                    <button type="button" class="nx-eye-btn" style="padding:8px 14px;" onclick="closeNxModal('nxAccountProfileCenterModal');openGoogleAccountChooserModal();">
                        <canvas class="nx-canvas-icon-xs nx-canvas-icon" data-nx-icon="google_g_logo" width="96" height="96"></canvas>
                        <span>Đăng Nhập Google OAuth 2.0</span>
                    </button>
                    <button type="button" class="nx-eye-btn" style="color:#ef4444;padding:8px 14px;" onclick="closeNxModal('nxAccountProfileCenterModal');logoutMobileAccount();">
                        Đăng Xuất
                    </button>
                </div>
                <div style="padding:12px;border-radius:16px;background:var(--nx-surface-2);border:1px solid var(--nx-border);margin-bottom:12px;">
                    <div style="font-size:0.78rem;font-weight:800;margin-bottom:8px;">Cập nhật Hồ sơ cá nhân &amp; Địa chỉ nhận hàng (SQLite):</div>
                    <input type="text" id="nxProfileFullNameInput" placeholder="Họ và tên..." style="width:100%;padding:9px 11px;border-radius:10px;border:1px solid var(--nx-border);margin-bottom:6px;background:var(--nx-surface);color:var(--nx-text);">
                    <input type="text" id="nxProfilePhoneInput" placeholder="Số điện thoại..." style="width:100%;padding:9px 11px;border-radius:10px;border:1px solid var(--nx-border);margin-bottom:6px;background:var(--nx-surface);color:var(--nx-text);">
                    <input type="text" id="nxProfileAddressInput" placeholder="Địa chỉ nhận hàng mặc định..." style="width:100%;padding:9px 11px;border-radius:10px;border:1px solid var(--nx-border);margin-bottom:8px;background:var(--nx-surface);color:var(--nx-text);">
                    <button type="button" style="width:100%;padding:10px;border:none;border-radius:10px;background:var(--nx-primary-grad);color:#fff;font-weight:800;cursor:pointer;" onclick="saveMobileUserProfileSettings()">
                        Lưu Hồ Sơ Vào SQLite
                    </button>
                </div>
                <div data-admin-only="true" style="display:none;padding:12px;border-radius:16px;background:var(--nx-surface-2);border:1.5px solid #f59e0b;margin-bottom:12px;">
                    <div style="font-size:0.78rem;font-weight:800;color:var(--nx-primary);margin-bottom:6px;">[ADMIN] Đổi Logo Thương Hiệu Đồng Bộ Web &amp; App:</div>
                    <div style="display:flex;gap:6px;margin-bottom:6px;">
                        <input type="text" id="nxAdminBrandLogoUrlInput" placeholder="/assets/icons/default/brand_logo.png" style="flex:1;padding:8px 10px;border-radius:10px;border:1px solid var(--nx-border);background:var(--nx-surface);color:var(--nx-text);">
                        <button type="button" class="nx-eye-btn" style="background:var(--nx-primary);color:#fff;" onclick="saveCustomBrandLogoFromApp()">Áp Dụng Logo</button>
                    </div>
                    <div style="display:flex;gap:6px;flex-wrap:wrap;">
                        <button type="button" class="nx-eye-btn" onclick="document.getElementById('nxAdminBrandLogoUrlInput').value='/assets/icons/default/brand_logo.png';saveCustomBrandLogoFromApp();">Logo Thương Hiệu Mặc Định</button>
                        <button type="button" class="nx-eye-btn" onclick="document.getElementById('nxAdminBrandLogoUrlInput').value='/assets/icons/icon.png';saveCustomBrandLogoFromApp();">Logo Biểu Tượng</button>
                    </div>
                </div>
                <div style="font-size:0.78rem;font-weight:800;margin-bottom:6px;">Nhật Ký Bảo Mật Thực Tế (SQLite security_audit_logs):</div>
                <div id="nxProfileSecurityAuditList" style="max-height:160px;overflow-y:auto;font-size:0.74rem;"></div>
            </div>
        `;
        document.body.appendChild(modal);
    }

    const prof = (__nxState.bridgeData && __nxState.bridgeData.user_profile) || __nxState.authUser || {};
    const fnInp = document.getElementById('nxProfileFullNameInput');
    const phInp = document.getElementById('nxProfilePhoneInput');
    const adInp = document.getElementById('nxProfileAddressInput');
    const lgInp = document.getElementById('nxAdminBrandLogoUrlInput');

    if (fnInp) fnInp.value = prof.full_name || '';
    if (phInp) phInp.value = prof.phone || '';
    if (adInp) adInp.value = prof.shipping_address || '';
    if (lgInp) lgInp.value = __nxState.brandLogoUrl || '/assets/icons/default/brand_logo.png';

    const logsBox = document.getElementById('nxProfileSecurityAuditList');
    const logs = (__nxState.bridgeData && __nxState.bridgeData.security_audit_logs) || [];
    if (logsBox) {
        if (!__nxState.isLoggedIn || !logs.length) {
            logsBox.innerHTML = '<div style="padding:10px;border-radius:12px;background:var(--nx-surface-2);color:var(--nx-muted);">Chưa có bản ghi nhật ký bảo mật nào cho phiên hiện tại.</div>';
        } else {
            logsBox.innerHTML = logs.map(l => `
                <div style="padding:8px 10px;border-radius:10px;background:var(--nx-surface-2);border:1px solid var(--nx-border);margin-bottom:6px;">
                    <div style="display:flex;justify-content:space-between;font-weight:800;">
                        <span style="color:var(--nx-primary);">${l.event_type || 'SECURITY'}</span>
                        <span style="font-size:0.66rem;color:var(--nx-muted);">${l.created_at || ''}</span>
                    </div>
                    <div style="font-size:0.72rem;margin-top:2px;">${l.detail || ''}</div>
                </div>
            `).join('');
        }
    }

    applyRbacVisibilityAcrossUi();
    openNxModal('nxAccountProfileCenterModal');
}

async function saveMobileUserProfileSettings() {
    if (!requireMobileLoginForAction('cập nhật hồ sơ cá nhân')) return;
    const full_name = (document.getElementById('nxProfileFullNameInput')?.value || '').trim();
    const phone = (document.getElementById('nxProfilePhoneInput')?.value || '').trim();
    const shipping_address = (document.getElementById('nxProfileAddressInput')?.value || '').trim();
    try {
        const res = await fetch(nxApiUrl('/api/account/update-profile-and-settings'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({
                user_id: __nxState.authUser.id,
                full_name,
                phone,
                shipping_address
            })
        });
        const data = await res.json();
        if (res.ok && data.ok) {
            nxToast(data.message || 'Đã lưu hồ sơ cá nhân vào SQLite!');
            await syncMobileBridge();
        } else {
            nxToast(data.error || 'Không thể lưu hồ sơ!');
        }
    } catch (e) {
        nxToast('Lỗi kết nối khi lưu hồ sơ!');
    }
}

function saveCustomBrandLogoFromApp() {
    const inp = document.getElementById('nxAdminBrandLogoUrlInput');
    const url = (inp ? inp.value : '/assets/icons/default/brand_logo.png').trim() || '/assets/icons/default/brand_logo.png';
    localStorage.setItem('nvx_custom_brand_logo', url);
    applyBrandLogoAcrossApp(url);
    nxToast('Đã đồng bộ Logo thương hiệu mới trên toàn ứng dụng!');
}

async function submitMobileAuthForm(mode = 'login') {
    const identifier = (document.getElementById('nxAuthIdentifierInput')?.value || '').trim();
    const password = (document.getElementById('nxAuthPasswordInput')?.value || '').trim();
    const fullName = (document.getElementById('nxAuthFullNameInput')?.value || '').trim();

    try {
        const res = await fetch(nxApiUrl('/api/mobile/auth-login'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action: mode, identifier, username: identifier, password, full_name: fullName })
        });
        const data = await res.json();
        if (res.ok && data.ok && data.user_profile) {
            persistAuthenticatedUserAcrossStorage(data.user_profile);
            closeNxModal('nxMobileAuthModal');
            nxToast(data.message || 'Đăng nhập thành công!');
            await syncMobileBridge();
        } else {
            nxToast(data.error || 'Đăng nhập không thành công!');
        }
    } catch (e) {
        nxToast('Lỗi kết nối máy chủ khi xác thực tài khoản!');
    }
}

window.onAndroidGoogleAccountPicked = async function(email) {
    const cleanEmail = String(email || '').trim().toLowerCase();
    if (!cleanEmail || !cleanEmail.includes('@')) {
        nxToast('Bạn đã hủy chọn tài khoản Google trên thiết bị Android.');
        return;
    }
    const displayName = cleanEmail.split('@')[0].replace(/[._]/g, ' ');
    await submitGoogleOAuthDirect(cleanEmail, displayName, 'android_os_account_' + Date.now(), '');
};

function triggerAndroidNativeGoogleAccountPicker() {
    if (window.NexoraNativeBridge && typeof window.NexoraNativeBridge.pickDeviceGoogleAccount === 'function') {
        try {
            window.NexoraNativeBridge.pickDeviceGoogleAccount();
            return true;
        } catch (e) {}
    }
    return false;
}

async function resolveGoogleClientIdFromBackend() {
    if (__nxState.googleClientId) return __nxState.googleClientId;
    if (__nxState.bridgeData && __nxState.bridgeData.google_client_id) {
        __nxState.googleClientId = String(__nxState.bridgeData.google_client_id).trim();
        if (__nxState.googleClientId) return __nxState.googleClientId;
    }
    const endpoints = ['/api/auth/google-config', '/api/mobile/google-oauth-config'];
    for (const ep of endpoints) {
        try {
            const res = await fetch(nxApiUrl(ep + '?_t=' + Date.now()), { cache: 'no-store' });
            const cfg = await res.json();
            const cid = String((cfg && (cfg.client_id || cfg.google_client_id)) || '').trim();
            if (cid) {
                __nxState.googleClientId = cid;
                return cid;
            }
        } catch (e) {}
    }
    return '';
}

async function openGoogleAccountChooserModal() {
    const hasAndroidAccountPicker = Boolean(window.NexoraNativeBridge && typeof window.NexoraNativeBridge.pickDeviceGoogleAccount === 'function');
    if (hasAndroidAccountPicker) {
        triggerAndroidNativeGoogleAccountPicker();
    }

    let modal = document.getElementById('nxGoogleAccountChooserModal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'nxGoogleAccountChooserModal';
        modal.className = 'nx-modal-backdrop';
        document.body.appendChild(modal);
    }
    modal.innerHTML = `
        <div class="nx-modal-sheet" style="text-align:center;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
                <div style="display:flex;align-items:center;gap:8px;">
                    <canvas class="nx-canvas-icon-sm nx-canvas-icon" data-nx-icon="google_g_logo" width="96" height="96"></canvas>
                    <strong style="font-size:0.96rem;">Đăng Nhập Google OAuth 2.0 Chính Chủ</strong>
                </div>
                <button class="nx-eye-btn" onclick="closeNxModal('nxGoogleAccountChooserModal')">Đóng</button>
            </div>
            <div id="nxGoogleOAuthStatusBox" style="font-size:0.76rem;color:var(--nx-muted);margin-bottom:14px;padding:10px 12px;border-radius:12px;background:var(--nx-surface-2);">
                Đang đồng bộ cấu hình GOOGLE_CLIENT_ID từ tệp .env của máy chủ...
            </div>
            <div id="nxAndroidDeviceGoogleBtnWrap" style="display:${hasAndroidAccountPicker ? 'block' : 'none'};margin-bottom:12px;">
                <button type="button" class="nx-google-oauth-btn" style="background:var(--nx-primary-grad);color:#fff;border:none;" onclick="triggerAndroidNativeGoogleAccountPicker()">
                    <canvas class="nx-canvas-icon-sm nx-canvas-icon" data-nx-icon="google_g_logo" width="96" height="96"></canvas>
                    <span>Chọn Tài Khoản Google Trong Máy Android</span>
                </button>
            </div>
            <div id="nxRealGoogleSignInBtnMount" style="display:flex;justify-content:center;align-items:center;margin:10px auto 14px auto;min-height:48px;"></div>
        </div>
    `;

    openNxModal('nxGoogleAccountChooserModal');
    renderNexoraCanvasIcons();

    const statusBox = document.getElementById('nxGoogleOAuthStatusBox');
    const mountEl = document.getElementById('nxRealGoogleSignInBtnMount');

    const clientId = await resolveGoogleClientIdFromBackend();
    if (clientId && window.google && window.google.accounts && window.google.accounts.id) {
        try {
            window.google.accounts.id.initialize({
                client_id: clientId,
                callback: handleGoogleIdentityCredentialResponse,
                auto_select: false
            });
            if (mountEl) {
                mountEl.innerHTML = '';
                window.google.accounts.id.renderButton(mountEl, {
                    theme: 'outline',
                    size: 'large',
                    shape: 'pill',
                    width: 300
                });
            }
            window.google.accounts.id.prompt();
            if (statusBox) {
                statusBox.textContent = 'Đã kết nối GOOGLE_CLIENT_ID từ .env thành công! Hãy bấm nút Google bên dưới để chọn tài khoản Google của bạn.';
            }
        } catch (err) {
            if (statusBox) {
                statusBox.textContent = 'Không thể khởi tạo Google SDK trên trình duyệt này. Nếu đang dùng APK, hãy bấm nút Chọn Tài Khoản Google Trong Máy Android.';
            }
        }
    } else if (hasAndroidAccountPicker) {
        if (statusBox) {
            statusBox.textContent = 'Đang mở bảng chọn tài khoản Google (com.google) gốc của hệ điều hành Android...';
        }
    } else {
        if (statusBox) {
            statusBox.textContent = clientId
                ? 'Đang tải thư viện Google Identity Services (accounts.google.com/gsi/client)... Vui lòng thử lại sau 1 giây.'
                : 'Chưa tìm thấy GOOGLE_CLIENT_ID trong tệp .env trên máy chủ.';
        }
    }
}

async function handleGoogleIdentityCredentialResponse(response) {
    if (!response || !response.credential) return;
    await submitGoogleOAuthDirect('', '', '', response.credential);
}

async function submitGoogleOAuthDirect(email, fullName, googleSub, credentialJwt = '') {
    try {
        const res = await fetch(nxApiUrl('/api/mobile/auth-google'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                email: email,
                full_name: fullName,
                google_sub: googleSub,
                credential: credentialJwt
            })
        });
        const data = await res.json();
        if (res.ok && data.ok && data.user_profile) {
            persistAuthenticatedUserAcrossStorage(data.user_profile);
            closeNxModal('nxGoogleAccountChooserModal');
            closeNxModal('nxMobileAuthModal');
            nxToast(data.message || 'Đăng nhập Google OAuth 2.0 thành công!');
            if (data.soundbox_speech && Number(data.reward_coins_added || 0) > 0) {
                speakBalanceChangeByAiSoundbox(data.soundbox_speech);
            }
            if (data.reward_coins_added && Number(data.reward_coins_added) > 0) {
                triggerNativeOrWebLockScreenNotification(
                    '[GOOGLE OAUTH 2.0] +20.000 Xu Xác Thực Lần Đầu',
                    data.message || 'Đã cộng +20.000 Xu thưởng vào Ví Lục Bảo Nexora Pay!'
                );
            }
            await syncMobileBridge();
        } else {
            nxToast(data.error || 'Không thể xác thực Google OAuth 2.0!');
        }
    } catch (e) {
        nxToast('Lỗi kết nối khi xác thực Google OAuth 2.0!');
    }
}

async function logoutMobileAccount() {
    try {
        await fetch(nxApiUrl('/api/mobile/auth-logout'), { method: 'POST', headers: nxAuthHeaders() });
    } catch (e) {}
    __nxState.authUser = null;
    __nxState.isLoggedIn = false;
    __nxState.isAdmin = false;
    __nxState.userRole = 'guest';
    __nxState.previewAsNormalUser = false;
    __nxState.emailVerified = false;
    __nxState.cardCvvUnlocked = false;
    __nxState.lastKnownWalletBalance = null;
    localStorage.removeItem('nexora_mobile_auth_user');
    localStorage.removeItem('auth_user');
    localStorage.removeItem('nvx_current_user');
    localStorage.removeItem('user_info');
    closeNxModal('nxThemeModal');
    nxToast('Đã đăng xuất khỏi tài khoản Nexora!');
    await syncMobileBridge();
}

function toggleBalanceVisibility() {
    if (!requireMobileLoginForAction('xem số dư ví')) return;
    __nxState.hideBalance = !__nxState.hideBalance;
    localStorage.setItem('nexora_hide_balance', __nxState.hideBalance ? '1' : '0');
    const eyeTxt = document.getElementById('nxEyeToggleLabel');
    if (eyeTxt) eyeTxt.textContent = __nxState.hideBalance ? 'Hiện số dư' : 'Ẩn số dư';
    if (typeof renderBridgeDataToUi === 'function') renderBridgeDataToUi();
}

function openNxModal(modalId) {
    document.querySelectorAll('.nx-modal-backdrop').forEach(m => {
        if (m.id !== 'nxWebGatewayViewportModal') {
            m.classList.remove('show');
        }
    });
    const target = document.getElementById(modalId);
    if (target) target.classList.add('show');
    if (modalId === 'nxReceiveQrModal') {
        drawRealPersonalVietQrCanvas();
    }
    renderNexoraCanvasIcons();
}

function closeNxModal(modalId) {
    if (modalId === 'nxQrScannerModal' && typeof stopMobileCameraQr === 'function') stopMobileCameraQr();
    if (modalId === 'nxTradeInModal' && typeof stopTradeInLiveCamera === 'function') stopTradeInLiveCamera();
    if (modalId === 'nxSmartOtpModal' && __nxState.smartOtpTimer) {
        clearInterval(__nxState.smartOtpTimer);
        __nxState.smartOtpTimer = null;
    }
    const target = document.getElementById(modalId);
    if (target) target.classList.remove('show');
}

function promptSwitchServerEndpoint() {
    openNxModal('nxServerConfigModal');
    const inp = document.getElementById('nxServerUrlInput');
    if (inp) inp.value = __nxState.apiBase || window.location.origin;
}

function saveServerEndpointConfig(modeUrl) {
    const inp = document.getElementById('nxServerUrlInput');
    const chosen = (modeUrl || (inp ? inp.value : '') || window.location.origin).trim().replace(/\/+$/, '');
    __nxState.apiBase = chosen;
    localStorage.setItem('nexora_api_base', chosen);
    if (window.NexoraNativeBridge && typeof window.NexoraNativeBridge.setServerUrl === 'function') {
        try { window.NexoraNativeBridge.setServerUrl(chosen); } catch (e) {}
    }
    updateServerHeaderPill();
    closeNxModal('nxServerConfigModal');
    nxToast('Đã chuyển kết nối máy chủ sang: ' + chosen);
    if (typeof syncMobileBridge === 'function') syncMobileBridge();
}

function updateServerHeaderPill() {
    const lbl = document.getElementById('nxServerStatusText');
    if (!lbl) return;
    const roleTag = __nxState.isAdmin ? 'ADMIN COMMANDER' : (__nxState.isLoggedIn ? (__nxState.authUser.username || 'MEMBER') : 'GUEST');
    lbl.textContent = `Nexora V18 • Real-Time 3s • ${roleTag}`;
}

function ensureV14SpaAndGatewayDom() {
    if (!document.getElementById('nxWebGatewayViewportModal')) {
        const gw = document.createElement('div');
        gw.id = 'nxWebGatewayViewportModal';
        gw.className = 'nx-modal-backdrop';
        gw.innerHTML = `
            <div class="nx-modal-sheet nx-web-gateway-sheet" id="nxWebGatewaySheet">
                <div class="nx-web-gateway-topbar">
                    <button type="button" class="nx-web-gateway-btn" onclick="closeInAppWebGateway()">⬅ Quay Về Daily App</button>
                    <div style="flex:1;min-width:0;text-align:center;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">
                        <strong style="font-size:0.78rem;" id="nxWebGatewayTitleText">Cổng Web Nexora</strong>
                        <span style="display:inline-block;margin-left:6px;padding:2px 7px;border-radius:999px;background:rgba(16,185,129,0.28);font-size:0.64rem;font-weight:800;" id="nxWebGatewaySyncBadge">Đã Đồng Bộ Tài Khoản &amp; Ví</span>
                    </div>
                    <div style="display:flex;align-items:center;gap:5px;">
                        <button type="button" class="nx-web-gateway-btn" id="nxWebGatewayExpandBtn" onclick="toggleInAppWebGatewayFullscreen()">⛶ Kéo Dãn</button>
                        <button type="button" class="nx-web-gateway-btn" onclick="openWebGatewayExternalBrowser()">↗ Mở Trình Duyệt Ngoài</button>
                    </div>
                </div>
                <iframe id="nxWebGatewayIframe" class="nx-web-gateway-iframe" title="Nexora In-App Web Gateway"></iframe>
            </div>
        `;
        document.body.appendChild(gw);
    }
    if (!document.getElementById('nxFallbacksHiddenRegistry')) {
        const reg = document.createElement('div');
        reg.id = 'nxFallbacksHiddenRegistry';
        reg.style.display = 'none';
        reg.innerHTML = `
            <div id="nxSpaView_home"></div>
            <div id="nxSpaView_wallet"></div>
            <div id="nxSpaView_qr"></div>
            <div id="nxSpaView_daily"></div>
            <div id="nxSpaView_portal"></div>
            <button id="nxBottomNavBtn_home"></button>
            <button id="nxBottomNavBtn_wallet"></button>
            <button id="nxBottomNavBtn_qr"></button>
            <button id="nxBottomNavBtn_daily"></button>
            <button id="nxBottomNavBtn_portal"></button>
            <div id="nxDailySnapshotBody"></div>
            <button id="nxQrFilterBtn_ALL"></button>
            <button id="nxQrFilterBtn_AWAITING_PAYMENT"></button>
            <button id="nxQrFilterBtn_APPROVED"></button>
            <div id="nxPortalGridContainer"></div>
            <canvas id="nxPersonalReceiveQrCanvas" width="220" height="220"></canvas>
            <div id="nxReceiveQrHolderName"></div>
            <code id="nxReceiveQrAccountNo"></code>
            <div id="nxBioHardwareCapBadge"></div>
            <button id="nxBioTabWalletPin"></button>
            <div id="nxBioScannerViewportWrap"></div>
            <div id="nxBioWalletPinWrap"></div>
            <input id="nxBioWalletPinInput">
            <div id="nxAccountProfileCenterModal"></div>
            <input id="nxProfileFullNameInput">
            <input id="nxProfilePhoneInput">
            <input id="nxProfileAddressInput">
            <input id="nxAdminBrandLogoUrlInput">
            <div id="nxProfileSecurityAuditList"></div>
            <div id="nxGoogleOAuthStatusBox"></div>
            <div id="nxAndroidDeviceGoogleBtnWrap"></div>
            <div id="nxRealGoogleSignInBtnMount"></div>
            <div id="nxCamStatusText"></div>
            <button id="nxCamZoomBtn_1"></button>
            <button id="nxCamZoomBtn_1_5"></button>
            <button id="nxCamZoomBtn_2"></button>
            <button id="nxCamZoomBtn_3"></button>
            <button id="nxCamTorchBtn"></button>
            <button id="nxCamSwitchFacingBtn"></button>
            <div id="nxTradeInModal"></div>
            <input id="nxTradeInFileInput" type="file">
            <img id="nxTradeInPreviewImg" alt="Preview">
            <div id="nxTradeInPlaceholderText"></div>
            <input id="nxTradeInDeviceHintInput">
            <button id="nxBtnRunAiTradeIn"></button>
            <div id="nxTradeInResultBox"></div>
            <div id="nxTradeInHistoryBox"></div>
        `;
        document.body.appendChild(reg);
    }
}

function ensureTradeInModalDom() {
    let modal = document.getElementById('nxTradeInModal');
    if (modal && modal.getAttribute('data-v18-ready') === '1') {
        return;
    }
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'nxTradeInModal';
        modal.className = 'nx-modal-backdrop';
        document.body.appendChild(modal);
    }
    modal.setAttribute('data-v18-ready', '1');
    modal.innerHTML = `
        <div class="nx-modal-sheet">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
                <div style="display:flex;align-items:center;gap:8px;">
                    <canvas class="nx-canvas-icon-sm nx-canvas-icon" data-nx-icon="ai_trade_in" width="96" height="96"></canvas>
                    <strong style="font-size:0.96rem;">AI Thẩm Định Đồ Cũ &amp; Thu Cũ Đổi Mới (Gemini Vision)</strong>
                </div>
                <button class="nx-eye-btn" onclick="closeNxModal('nxTradeInModal')">Đóng</button>
            </div>
            <div style="font-size:0.75rem;color:var(--nx-muted);margin-bottom:10px;">
                Chụp trực tiếp qua Camera hoặc tải ảnh linh kiện/thiết bị cũ. Gemini Vision AI sẽ phân tích ngoại hình (Grade S/A/B/C), định giá thu mua và khóa tiền vào Túi Bảo Lãnh Escrow.
            </div>
            <div class="nx-tradein-preview-box" id="nxTradeInPreviewContainer">
                <video id="nxTradeInLiveVideo" playsinline autoplay muted style="display:none;width:100%;height:100%;object-fit:cover;background:#030712;"></video>
                <img id="nxTradeInPreviewImg" src="" alt="Preview" style="display:none;">
                <div id="nxTradeInPlaceholderText" style="text-align:center;padding:14px;cursor:pointer;" onclick="document.getElementById('nxTradeInFileInput').click()">
                    <canvas class="nx-canvas-icon" data-nx-icon="ai_trade_in" width="96" height="96"></canvas>
                    <div style="font-weight:800;font-size:0.82rem;color:var(--nx-primary);margin-top:6px;">Chạm để Chọn ảnh hoặc Bật Camera chụp trực tiếp</div>
                    <div style="font-size:0.7rem;color:var(--nx-muted);">Hỗ trợ GPU, CPU, RAM, Laptop, Màn hình, Phím cơ...</div>
                </div>
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:10px;">
                <button type="button" class="nx-eye-btn" style="justify-content:center;padding:9px;background:var(--nx-surface-2);border:1px solid var(--nx-primary);color:var(--nx-primary);font-weight:800;" onclick="document.getElementById('nxTradeInFileInput').click()">
                    🖼️ Chọn Ảnh Từ Máy
                </button>
                <button type="button" id="nxBtnTradeInCameraToggle" class="nx-eye-btn" style="justify-content:center;padding:9px;background:var(--nx-primary);color:#fff;font-weight:800;" onclick="toggleTradeInLiveCamera()">
                    📷 Bật Camera Chụp
                </button>
            </div>
            <input type="file" id="nxTradeInFileInput" accept="image/*" style="display:none;" onchange="handleTradeInImageSelected(event)">
            <input type="text" id="nxTradeInDeviceHintInput" placeholder="Gợi ý tên thiết bị (VD: RTX 4070 Super Asus ROG, Bàn phím Keychron...)" style="width:100%;padding:9px 12px;border-radius:12px;border:1px solid var(--nx-border);margin-bottom:10px;background:var(--nx-surface-2);color:var(--nx-text);font-size:0.8rem;">
            <button type="button" id="nxBtnRunAiTradeIn" style="width:100%;padding:12px;border:none;border-radius:14px;background:var(--nx-primary-grad);color:#fff;font-weight:800;cursor:pointer;" onclick="submitAiTradeInValuation()">
                Bắt Đầu Thẩm Định Bằng AI
            </button>
            <div id="nxTradeInResultBox"></div>
            <div style="margin-top:14px;">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                    <span style="font-size:0.78rem;font-weight:800;">Lịch Sử Thẩm Định &amp; Thu Mua Của Bạn (SQLite):</span>
                    <button type="button" class="nx-eye-btn" style="font-size:0.68rem;" onclick="openInAppWebGateway('/services/admin_dispute/trade-in-manager.html', 'Quản Trị Thu Cũ Đổi Mới AI')">Mở Bảng Quản Trị Web &gt;</button>
                </div>
                <div id="nxTradeInHistoryBox"></div>
            </div>
        </div>
    `;
    renderNexoraCanvasIcons();
}

async function toggleTradeInLiveCamera() {
    const videoEl = document.getElementById('nxTradeInLiveVideo');
    const prevImg = document.getElementById('nxTradeInPreviewImg');
    const placeTxt = document.getElementById('nxTradeInPlaceholderText');
    const toggleBtn = document.getElementById('nxBtnTradeInCameraToggle');

    if (__nxState.tradeInCamStream && videoEl && videoEl.style.display !== 'none') {
        const cv = document.createElement('canvas');
        cv.width = videoEl.videoWidth || 640;
        cv.height = videoEl.videoHeight || 480;
        const ctx = cv.getContext('2d');
        ctx.drawImage(videoEl, 0, 0, cv.width, cv.height);
        const b64 = cv.toDataURL('image/jpeg', 0.84);
        __nxState.tradeInImageBase64 = b64;
        stopTradeInLiveCamera();
        if (prevImg) {
            prevImg.src = b64;
            prevImg.style.display = 'block';
        }
        if (placeTxt) placeTxt.style.display = 'none';
        if (toggleBtn) toggleBtn.textContent = '📷 Chụp Lại Camera';
        nxToast('Đã chụp ảnh thiết bị! Hãy bấm "Bắt Đầu Thẩm Định Bằng AI".');
        return;
    }

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !videoEl) {
        nxToast('Thiết bị không hỗ trợ bật Camera trực tiếp. Vui lòng bấm "Chọn Ảnh Từ Máy"!');
        return;
    }
    try {
        stopTradeInLiveCamera();
        __nxState.tradeInCamStream = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: { ideal: 'environment' }, width: { ideal: 960 }, height: { ideal: 720 } }
        });
        videoEl.srcObject = __nxState.tradeInCamStream;
        await videoEl.play();
        videoEl.style.display = 'block';
        if (prevImg) prevImg.style.display = 'none';
        if (placeTxt) placeTxt.style.display = 'none';
        if (toggleBtn) toggleBtn.textContent = '📸 Bấm Để Chụp Hình Này';
    } catch (e) {
        nxToast('Không thể mở Camera! Hãy chọn ảnh thiết bị từ thư viện máy.');
    }
}

function stopTradeInLiveCamera() {
    if (__nxState.tradeInCamStream) {
        __nxState.tradeInCamStream.getTracks().forEach(t => t.stop());
        __nxState.tradeInCamStream = null;
    }
    const videoEl = document.getElementById('nxTradeInLiveVideo');
    if (videoEl) videoEl.style.display = 'none';
}

function openAiTradeInModal() {
    if (!requireMobileLoginForAction('sử dụng AI Thẩm Định Đồ Cũ & Đổi Mới')) return;
    ensureTradeInModalDom();
    openNxModal('nxTradeInModal');
    const hist = (__nxState.bridgeData && __nxState.bridgeData.trade_in_history) || [];
    renderTradeInHistoryList(hist);
}

function handleTradeInImageSelected(ev) {
    const file = ev && ev.target && ev.target.files ? ev.target.files[0] : null;
    if (!file) return;
    const reader = new FileReader();
    reader.onload = function(loadEv) {
        const img = new Image();
        img.onload = function() {
            const cv = document.createElement('canvas');
            const maxDim = 800;
            let w = img.naturalWidth || img.width || 600;
            let h = img.naturalHeight || img.height || 600;
            if (w > maxDim || h > maxDim) {
                if (w > h) {
                    h = Math.round((h * maxDim) / w);
                    w = maxDim;
                } else {
                    w = Math.round((w * maxDim) / h);
                    h = maxDim;
                }
            }
            cv.width = w;
            cv.height = h;
            const ctx = cv.getContext('2d');
            ctx.drawImage(img, 0, 0, w, h);
            const compressedB64 = cv.toDataURL('image/jpeg', 0.82);
            __nxState.tradeInImageBase64 = compressedB64;

            const prevImg = document.getElementById('nxTradeInPreviewImg');
            const placeTxt = document.getElementById('nxTradeInPlaceholderText');
            if (prevImg) {
                prevImg.src = compressedB64;
                prevImg.style.display = 'block';
            }
            if (placeTxt) {
                placeTxt.style.display = 'none';
            }
            nxToast('Đã nạp ảnh thiết bị! Hãy bấm "Bắt Đầu Thẩm Định Bằng AI".');
        };
        img.src = loadEv.target.result;
    };
    reader.readAsDataURL(file);
}

async function submitAiTradeInValuation() {
    if (!requireMobileLoginForAction('thẩm định đồ cũ bằng AI')) return;
    if (__nxState.tradeInBusy) return;
    if (!__nxState.tradeInImageBase64) {
        nxToast('Vui lòng chạm vào khung ảnh để chụp hoặc chọn 1 bức ảnh thiết bị trước!');
        return;
    }
    const hint = (document.getElementById('nxTradeInDeviceHintInput')?.value || '').trim();
    const btn = document.getElementById('nxBtnRunAiTradeIn');
    const resBox = document.getElementById('nxTradeInResultBox');

    __nxState.tradeInBusy = true;
    if (btn) {
        btn.disabled = true;
        btn.textContent = 'AI Vision đang phân tích ngoại hình & định giá...';
    }
    if (resBox) {
        resBox.innerHTML = `<div style="padding:12px;text-align:center;font-size:0.8rem;color:var(--nx-primary);font-weight:700;">🤖 Đang quét bề mặt thiết bị, đối chiếu vết xước và tra cứu giá thị trường...</div>`;
    }

    try {
        const res = await fetch(nxApiUrl('/api/mobile/ai-trade-in-valuation'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({
                user_id: __nxState.authUser.id,
                username: __nxState.authUser.username,
                device_hint: hint,
                image_base64: __nxState.tradeInImageBase64
            })
        });
        const data = await res.json();
        if (res.ok && data.ok) {
            __nxState.lastTradeInResult = data;
            renderTradeInValuationResult(data);
            nxToast(data.message || 'AI thẩm định hoàn tất!');
            await syncMobileBridge();
            const hist = (__nxState.bridgeData && __nxState.bridgeData.trade_in_history) || [];
            renderTradeInHistoryList(hist);
        } else {
            if (resBox) resBox.innerHTML = '';
            nxToast(data.error || 'Không thể thẩm định ảnh thiết bị này!');
        }
    } catch (e) {
        if (resBox) resBox.innerHTML = '';
        nxToast('Lỗi kết nối tới máy chủ AI Thẩm Định!');
    } finally {
        __nxState.tradeInBusy = false;
        if (btn) {
            btn.disabled = false;
            btn.textContent = 'Bắt Đầu Thẩm Định Bằng AI';
        }
    }
}

function renderTradeInValuationResult(info) {
    const resBox = document.getElementById('nxTradeInResultBox');
    if (!resBox || !info) return;
    const mktP = Number(info.market_new_price || 0);
    const sugP = Number(info.suggested_trade_in_price || 0);
    const subP = Number(info.escrow_bonus_subsidies ?? info.escrow_bonus_subsidy ?? 0);
    const finP = Number(info.final_payout_price || (sugP + subP));
    const simList = Array.isArray(info.similar_products) ? info.similar_products : [];

    const upgradeHtml = simList.length ? `
        <div style="margin-top:10px;padding-top:8px;border-top:1px dashed var(--nx-border);">
            <div style="font-size:0.73rem;font-weight:800;color:var(--nx-primary);margin-bottom:6px;">🔄 Gợi Ý Lên Đời Máy Mới Trên Sàn (Trừ Trực Tiếp Giá Thu Cũ):</div>
            ${simList.slice(0, 3).map(sp => {
                const spPrice = Number(sp.price || 0);
                const diff = Math.max(0, spPrice - finP);
                return `<div style="display:flex;justify-content:space-between;align-items:center;padding:6px 8px;border-radius:10px;background:var(--nx-surface);border:1px solid var(--nx-border);margin-bottom:5px;font-size:0.72rem;cursor:pointer;" onclick="closeNxModal('nxTradeInModal');openInAppWebGateway('/services/home/index.html', 'Toàn Sàn Nexora Mall')">
                    <div style="max-width:64%;">
                        <div style="font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${sp.name || 'Sản phẩm mới'}</div>
                        <div style="font-size:0.66rem;color:var(--nx-muted);">Giá sàn: ${spPrice.toLocaleString('vi-VN')} ₫</div>
                    </div>
                    <div style="text-align:right;">
                        <span style="font-size:0.65rem;color:var(--nx-muted);display:block;">Bù thêm:</span>
                        <strong style="color:var(--nx-primary);">${diff.toLocaleString('vi-VN')} ₫ &gt;</strong>
                    </div>
                </div>`;
            }).join('')}
        </div>
    ` : '';

    resBox.innerHTML = `
        <div class="nx-tradein-result-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;flex-wrap:wrap;">
                <div>
                    <div style="font-size:0.72rem;color:var(--nx-muted);font-weight:700;">THIẾT BỊ NHẬN DIỆN (${String(info.category || 'TECH').toUpperCase()})</div>
                    <strong style="font-size:0.95rem;color:var(--nx-text);">${info.brand || 'NEXORA'} • ${info.model || 'Thiết bị công nghệ'}</strong>
                </div>
                <span class="nx-grade-badge">${info.condition_grade || 'Grade A'}</span>
            </div>
            <div style="font-size:0.78rem;font-weight:800;color:var(--nx-primary);margin-bottom:4px;">${info.condition_label || ''}</div>
            <div style="font-size:0.74rem;color:var(--nx-muted);margin-bottom:10px;line-height:1.35;">📋 Nhận xét AI: ${info.defect_notes || ''}</div>
            <div style="padding:10px;border-radius:12px;background:var(--nx-surface);border:1px solid var(--nx-border);margin-bottom:10px;font-size:0.76rem;">
                <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
                    <span>Giá máy mới tham chiếu:</span>
                    <strong>${mktP.toLocaleString('vi-VN')} ₫</strong>
                </div>
                <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
                    <span>Giá thu mua tiêu chuẩn:</span>
                    <strong>${sugP.toLocaleString('vi-VN')} ₫</strong>
                </div>
                <div style="display:flex;justify-content:space-between;margin-bottom:6px;color:#059669;">
                    <span>Trợ giá Thu Cũ Đổi Mới Nexora:</span>
                    <strong>+${subP.toLocaleString('vi-VN')} ₫</strong>
                </div>
                <div style="display:flex;justify-content:space-between;padding-top:6px;border-top:1px dashed var(--nx-border);font-size:0.9rem;">
                    <strong>TỔNG NHẬN VỀ VÍ ESCROW:</strong>
                    <strong style="color:#10b981;font-size:1.05rem;">${finP.toLocaleString('vi-VN')} ₫</strong>
                </div>
            </div>
            <button type="button" style="width:100%;padding:12px;border:none;border-radius:12px;background:#10b981;color:#fff;font-weight:900;font-size:0.84rem;cursor:pointer;box-shadow:0 6px 18px rgba(16,185,129,0.32);" onclick="acceptAiTradeInOfferEscrow(${Number(info.evaluation_id || 0)})">
                Đồng Ý Bán Khóa Escrow &amp; Nhận +${finP.toLocaleString('vi-VN')} ₫ Ngay
            </button>
            ${upgradeHtml}
        </div>
    `;
}

async function acceptAiTradeInOfferEscrow(evaluationId) {
    if (!requireMobileLoginForAction('chốt bán thiết bị nhận tiền Khóa Escrow')) return;
    try {
        const res = await fetch(nxApiUrl('/api/mobile/ai-trade-in-accept'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({
                user_id: __nxState.authUser.id,
                evaluation_id: evaluationId
            })
        });
        const data = await res.json();
        if (res.ok && data.ok) {
            speakBalanceChangeByAiSoundbox(data.soundbox_speech || data.message);
            triggerNativeOrWebLockScreenNotification('[NEXORA TRADE-IN] Đã Giải Ngân Thu Cũ Đổi Mới', data.message);
            nxToast(data.message);
            await syncMobileBridge();
            const hist = (__nxState.bridgeData && __nxState.bridgeData.trade_in_history) || [];
            renderTradeInHistoryList(hist);
        } else {
            nxToast(data.error || 'Không thể duyệt hồ sơ thu mua này!');
        }
    } catch (e) {
        nxToast('Lỗi kết nối khi duyệt bán Khóa Escrow!');
    }
}

function renderTradeInHistoryList(list) {
    const box = document.getElementById('nxTradeInHistoryBox');
    if (!box) return;
    if (!list || !list.length) {
        box.innerHTML = `<div style="padding:10px;border-radius:12px;background:var(--nx-surface-2);font-size:0.74rem;color:var(--nx-muted);text-align:center;">Bạn chưa có lịch sử thẩm định đồ cũ nào.</div>`;
        return;
    }
    box.innerHTML = list.slice(0, 4).map(it => {
        const stUp = String(it.status || '').toUpperCase();
        const isSold = ['ESCROW_LOCKED', 'ACCEPTED_ESCROW', 'APPROVED'].includes(stUp);
        const finP = Number(it.final_payout_price || it.suggested_trade_in_price || 0);
        const trackCode = it.pickup_tracking_code ? ` • Mã thu hồi: ${it.pickup_tracking_code}` : '';
        return `<div style="display:flex;justify-content:space-between;align-items:center;padding:8px 10px;border-radius:12px;background:var(--nx-surface-2);border:1px solid var(--nx-border);margin-bottom:6px;font-size:0.74rem;">
            <div>
                <div style="font-weight:800;">${it.brand || ''} ${it.model || ''} (${it.condition_grade || 'Grade A'})</div>
                <div style="font-size:0.68rem;color:var(--nx-muted);">${it.created_at || ''} • ${isSold ? 'ĐÃ KHÓA ESCROW' : 'ĐANG CHỜ CHỐT'}${trackCode}</div>
            </div>
            <div style="text-align:right;">
                <strong style="color:var(--nx-primary);display:block;">${finP.toLocaleString('vi-VN')} ₫</strong>
                ${!isSold ? `<button type="button" class="nx-eye-btn" style="background:#10b981;color:#fff;padding:2px 8px;font-size:0.65rem;margin-top:2px;" onclick="acceptAiTradeInOfferEscrow(${it.id})">Chốt Bán</button>` : ''}
            </div>
        </div>`;
    }).join('');
}

function ensureBankingCameraOverlayDom() {
    const camBox = document.getElementById('nxMobileCameraBox');
    if (!camBox) return;
    if (!camBox.querySelector('.nx-qr-viewfinder-overlay')) {
        const overlay = document.createElement('div');
        overlay.className = 'nx-qr-viewfinder-overlay';
        overlay.innerHTML = `
            <div class="nx-qr-status-pill" id="nxCamStatusText">🟢 Đưa mã VietQR / Nexora QR vào giữa khung ngắm</div>
            <div class="nx-qr-reticle-box">
                <span class="nx-qr-corner tl"></span>
                <span class="nx-qr-corner tr"></span>
                <span class="nx-qr-corner bl"></span>
                <span class="nx-qr-corner br"></span>
                <div class="nx-laser-line"></div>
            </div>
        `;
        const oldLaser = camBox.querySelector('.nx-laser-line');
        if (oldLaser) oldLaser.remove();
        camBox.appendChild(overlay);
    }
    if (!document.getElementById('nxBankingCamControlsBar')) {
        const ctrlBar = document.createElement('div');
        ctrlBar.id = 'nxBankingCamControlsBar';
        ctrlBar.className = 'nx-cam-controls-bar';
        ctrlBar.innerHTML = `
            <div class="nx-cam-zoom-group">
                <button type="button" id="nxCamZoomBtn_1" class="nx-cam-ctrl-btn active" onclick="setMobileCameraZoom(1)">1x</button>
                <button type="button" id="nxCamZoomBtn_1_5" class="nx-cam-ctrl-btn" onclick="setMobileCameraZoom(1.5)">1.5x</button>
                <button type="button" id="nxCamZoomBtn_2" class="nx-cam-ctrl-btn" onclick="setMobileCameraZoom(2)">2x</button>
                <button type="button" id="nxCamZoomBtn_3" class="nx-cam-ctrl-btn" onclick="setMobileCameraZoom(3)">3x</button>
            </div>
            <div class="nx-cam-zoom-group">
                <button type="button" id="nxCamTorchBtn" class="nx-cam-ctrl-btn" onclick="toggleMobileCameraTorch()">🔦 Flash</button>
                <button type="button" id="nxCamSwitchFacingBtn" class="nx-cam-ctrl-btn" onclick="switchMobileCameraFacing()">🔄 Đổi Cam</button>
            </div>
        `;
        camBox.insertAdjacentElement('afterend', ctrlBar);
    }
}

window.handleAndroidHardwareBackButton = function() {
    const gwModal = document.getElementById('nxWebGatewayViewportModal');
    if (gwModal && gwModal.classList.contains('show')) {
        closeInAppWebGateway();
        return 'HANDLED';
    }
    const openModals = document.querySelectorAll('.nx-modal-backdrop.show');
    if (openModals && openModals.length > 0) {
        openModals.forEach(m => closeNxModal(m.id));
        return 'HANDLED';
    }
    if (__nxState.activeSpaView && __nxState.activeSpaView !== 'home') {
        switchMobileSpaView('home');
        return 'HANDLED';
    }
    return 'PASS';
};

function openMiniGameCenterModal(gameType = 'wheel') {
    if (gameType === 'tree' || gameType === 'farm') {
        openInAppWebGateway('/services/farm/farm.html', 'Nông Trại Cây Tiền Nexora Farm (Web Thật)');
    } else if (gameType === 'voucher') {
        openInAppWebGateway('/services/voucher/voucher.html', 'Kho Siêu Voucher & Săn Mã Giảm Giá');
    } else {
        openInAppWebGateway('/services/minigame/lucky-wheel.html', 'Vòng Quay & Mini-Game Săn Xu (Web Thật)');
    }
}

function switchMobileSpaView(viewId) {
    const validViews = ['home', 'wallet', 'qr', 'daily', 'portal'];
    const targetView = validViews.includes(viewId) ? viewId : 'home';
    __nxState.activeSpaView = targetView;

    validViews.forEach(v => {
        const sec = document.getElementById('nxSpaView_' + v);
        if (sec) {
            if (v === targetView) {
                sec.classList.add('active');
                sec.style.display = 'block';
            } else {
                sec.classList.remove('active');
                sec.style.display = 'none';
            }
        }
        const btn = document.getElementById('nxBottomNavBtn_' + v);
        if (btn) {
            btn.classList.toggle('active', v === targetView);
        }
    });

    if (targetView !== 'qr') {
        stopMobileCameraQr();
    }
    if (targetView === 'wallet') {
        render3DVirtualEmeraldCard();
        if (__nxState.bridgeData) {
            renderSpendingDonut(__nxState.bridgeData.spending_analytics);
            renderPendingQrSessionsList(__nxState.bridgeData.pending_qr_sessions || []);
            renderRealTransactionsLedger(__nxState.bridgeData.recent_transactions || []);
        }
    } else if (targetView === 'qr') {
        drawSmartOtpCountdownRing();
        drawRealPersonalVietQrCanvas();
    } else if (targetView === 'daily') {
        drawCheckin7DaysCanvas();
        if (__nxState.isLoggedIn) {
            fetch(nxApiUrl('/api/mobile/hardware-garage?_t=' + Date.now()), { headers: nxAuthHeaders() })
                .then(r => r.json())
                .then(d => {
                    if (d && d.ok) {
                        __nxState.garageList = d.garage_items || [];
                        renderHardwareGarageModalContent();
                    }
                }).catch(() => {});
        } else {
            __nxState.garageList = [];
            renderHardwareGarageModalContent();
        }
    } else if (targetView === 'portal') {
        renderWebPortalCatalogGrid();
        renderThemeModalList();
        renderCvdAccessibilityOptions();
    }

    renderNexoraCanvasIcons();
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function renderWebPortalCatalogGrid() {
    const boxes = document.querySelectorAll('#nxPortalGridContainer, .nx-portal-catalog-mount');
    boxes.forEach(box => {
        if (!box) return;
        box.innerHTML = NX_WEB_PORTAL_ITEMS.map(item => `
            <div class="nx-portal-tile" onclick="openInAppWebGateway('${item.url}', '${item.title}')">
                <div style="display:flex;align-items:center;gap:10px;">
                    <div class="nx-service-icon-box" style="margin:0;width:44px;height:44px;">
                        <canvas class="nx-canvas-icon-sm nx-canvas-icon" data-nx-icon="${item.icon}" width="96" height="96"></canvas>
                    </div>
                    <div>
                        <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
                            <strong style="font-size:0.82rem;">${item.title}</strong>
                            <span style="background:var(--nx-primary);color:#fff;font-size:0.6rem;font-weight:800;padding:1px 6px;border-radius:999px;">${item.badge}</span>
                        </div>
                        <div style="font-size:0.71rem;color:var(--nx-muted);">${item.desc}</div>
                    </div>
                </div>
                <span style="font-size:0.78rem;font-weight:900;color:var(--nx-primary);white-space:nowrap;">Mở Cổng &gt;</span>
            </div>
        `).join('');
    });
    renderNexoraCanvasIcons();
}

function syncAppStateIntoWebIframe(iframeEl) {
    try {
        if (__nxState.isLoggedIn && __nxState.authUser) {
            const serialized = JSON.stringify(__nxState.authUser);
            localStorage.setItem('nexora_mobile_auth_user', serialized);
            localStorage.setItem('auth_user', serialized);
            localStorage.setItem('nvx_current_user', serialized);
            localStorage.setItem('user_info', serialized);
        }
        if (__nxState.themeId) {
            localStorage.setItem('nexora_active_theme', __nxState.themeId);
        }
        if (__nxState.cvdMode) {
            localStorage.setItem('nexora_cvd_mode', __nxState.cvdMode);
        }
    } catch (e) {}

    if (!iframeEl) return;
    iframeEl.style.transition = 'opacity 0.16s ease';
    iframeEl.style.opacity = '0';

    clearTimeout(window.__nxGatewayOpacityTimer);
    window.__nxGatewayOpacityTimer = setTimeout(() => {
        if (iframeEl) iframeEl.style.opacity = '1';
    }, 420);

    iframeEl.onload = function() {
        try {
            const win = iframeEl.contentWindow;
            const doc = iframeEl.contentDocument || (win && win.document);
            if (win) {
                try {
                    if (__nxState.isLoggedIn && __nxState.authUser) {
                        const serialized = JSON.stringify(__nxState.authUser);
                        win.localStorage.setItem('nexora_mobile_auth_user', serialized);
                        win.localStorage.setItem('auth_user', serialized);
                        win.localStorage.setItem('nvx_current_user', serialized);
                        win.localStorage.setItem('user_info', serialized);
                    }
                    if (__nxState.themeId) {
                        win.localStorage.setItem('nexora_active_theme', __nxState.themeId);
                    }
                    if (__nxState.cvdMode) {
                        win.localStorage.setItem('nexora_cvd_mode', __nxState.cvdMode);
                    }
                    win.postMessage({
                        type: 'NEXORA_CROSS_AUTH_SYNC',
                        authenticated: __nxState.isLoggedIn,
                        user_profile: __nxState.authUser || null,
                        active_theme: __nxState.themeId,
                        cvd_mode: __nxState.cvdMode
                    }, '*');
                } catch (e) {}
            }
            if (doc) {
                if (__nxState.themeId && doc.documentElement) {
                    doc.documentElement.setAttribute('data-nx-theme', __nxState.themeId);
                    if (doc.body) doc.body.setAttribute('data-nx-theme', __nxState.themeId);
                }
                if (__nxState.cvdMode && doc.documentElement) {
                    doc.documentElement.setAttribute('data-nx-cvd', __nxState.cvdMode);
                    if (doc.body) doc.body.setAttribute('data-nx-cvd', __nxState.cvdMode);
                }
                let styleEl = doc.getElementById('nxInAppGatewayInjectedStyle');
                if (!styleEl && doc.head) {
                    styleEl = doc.createElement('style');
                    styleEl.id = 'nxInAppGatewayInjectedStyle';
                    doc.head.appendChild(styleEl);
                }
                let cssRules = `
                    #header-placeholder,
                    header.site-header,
                    .site-header,
                    .top-announcement-bar,
                    .desktop-nav-wrapper,
                    .sub-navbar,
                    .nx-pc-top-header {
                        display: none !important;
                    }
                    body {
                        padding-top: 6px !important;
                        overflow-x: hidden !important;
                    }
                    main, .container, .container-fluid {
                        width: 100% !important;
                        max-width: 100% !important;
                        padding-left: clamp(8px, 2vw, 20px) !important;
                        padding-right: clamp(8px, 2vw, 20px) !important;
                    }
                `;
                if (!__nxState.isAdmin) {
                    cssRules += `
                        [data-admin-only="true"],
                        .demo-control-panel,
                        .shipper-demo-box,
                        #demoStageControlBox {
                            display: none !important;
                        }
                    `;
                }
                if (styleEl) styleEl.textContent = cssRules;

                if (!__nxState.isAdmin && doc.body) {
                    doc.querySelectorAll('div, section, button, a, span').forEach(el => {
                        const txt = (el.textContent || '').trim();
                        if (
                            txt.includes('CHUYỂN NHANH TRẠNG THÁI GIAO HÀNG (DEMO)') ||
                            (el.tagName === 'BUTTON' && (txt.includes('(Demo)') || txt.includes('(Test)')))
                        ) {
                            if (el.tagName === 'BUTTON') {
                                el.style.display = 'none';
                            } else if (el.children.length <= 6) {
                                el.style.display = 'none';
                            }
                        }
                    });
                }
            }
        } catch (err) {}
        clearTimeout(window.__nxGatewayOpacityTimer);
        iframeEl.style.opacity = '1';
    };
}

function openInAppWebGateway(targetUrl, title) {
    ensureV14SpaAndGatewayDom();
    const cleanUrl = targetUrl || '/services/home/index.html';
    __nxState.webGatewayUrl = cleanUrl;
    __nxState.webGatewayTitle = title || 'Cổng Web Chuyên Sâu Nexora';

    const titleEl = document.getElementById('nxWebGatewayTitleText');
    if (titleEl) titleEl.textContent = __nxState.webGatewayTitle;

    const badgeEl = document.getElementById('nxWebGatewaySyncBadge');
    if (badgeEl) {
        badgeEl.textContent = __nxState.isLoggedIn
            ? `Đã Đồng Bộ: ${__nxState.authUser.username || 'Member'}`
            : 'Chế Độ Khách (Đã Đồng Bộ Giao Diện)';
    }

    const modal = document.getElementById('nxWebGatewayViewportModal');
    const iframeEl = document.getElementById('nxWebGatewayIframe');
    if (iframeEl) {
        syncAppStateIntoWebIframe(iframeEl);
        const sep = cleanUrl.includes('?') ? '&' : '?';
        let authQuery = `_nx_inapp=1&_t=${Date.now()}`;
        if (__nxState.isLoggedIn && __nxState.authUser && __nxState.authUser.id) {
            authQuery += `&auth_uid=${encodeURIComponent(__nxState.authUser.id)}&auth_user=${encodeURIComponent(__nxState.authUser.username || '')}`;
        }
        iframeEl.src = nxApiUrl(cleanUrl + sep + authQuery);
    }
    if (modal) {
        modal.classList.add('show');
    }
}

function closeInAppWebGateway() {
    const modal = document.getElementById('nxWebGatewayViewportModal');
    if (modal) modal.classList.remove('show');
    const iframeEl = document.getElementById('nxWebGatewayIframe');
    if (iframeEl) {
        iframeEl.style.opacity = '0';
        iframeEl.src = 'about:blank';
    }
    syncMobileBridge();
}

function toggleInAppWebGatewayFullscreen() {
    __nxState.webGatewayFullscreen = !__nxState.webGatewayFullscreen;
    const sheet = document.getElementById('nxWebGatewaySheet');
    const btn = document.getElementById('nxWebGatewayExpandBtn');
    if (sheet) {
        sheet.classList.toggle('is-fullscreen', __nxState.webGatewayFullscreen);
    }
    if (btn) {
        btn.textContent = __nxState.webGatewayFullscreen ? '⛶ Thu Nhỏ Khung' : '⛶ Kéo Dãn 100%';
    }
}

function openWebGatewayExternalBrowser() {
    let url = nxApiUrl(__nxState.webGatewayUrl || '/services/home/index.html');
    if (__nxState.isLoggedIn && __nxState.authUser && __nxState.authUser.id) {
        const sep = url.includes('?') ? '&' : '?';
        url += `${sep}auth_uid=${encodeURIComponent(__nxState.authUser.id)}`;
    }
    window.open(url, '_blank');
}

async function syncMobileBridge() {
    try {
        const q = (__nxState.authUser && __nxState.authUser.id)
            ? `?user_id=${encodeURIComponent(__nxState.authUser.id)}&_t=${Date.now()}`
            : `?_t=${Date.now()}`;
        const res = await fetch(nxApiUrl('/api/mobile/bridge-sync' + q), {
            headers: nxAuthHeaders(),
            cache: 'no-store'
        });
        const data = await res.json();
        if (data && data.ok) {
            __nxState.bridgeData = data;
            if (data.google_client_id) {
                __nxState.googleClientId = String(data.google_client_id).trim();
            }
            __nxState.isLoggedIn = Boolean(data.authenticated && data.user_profile && data.user_profile.id > 0);
            if (data.brand_logo_url && !localStorage.getItem('nvx_custom_brand_logo')) {
                applyBrandLogoAcrossApp(data.brand_logo_url);
            }
            if (__nxState.isLoggedIn) {
                const newBal = Number(data.user_profile.wallet_balance ?? 0);
                if (__nxState.lastKnownWalletBalance !== null && Math.abs(newBal - __nxState.lastKnownWalletBalance) >= 1) {
                    const diff = newBal - __nxState.lastKnownWalletBalance;
                    const signWord = diff > 0 ? 'cộng thêm' : 'trừ';
                    const absDiff = Math.abs(diff);
                    const speech = `Nexora Pay thông báo: Biến động số dư ${signWord} ${absDiff} đồng. Số dư hiện tại là ${newBal} đồng.`;
                    speakBalanceChangeByAiSoundbox(speech);
                    triggerNativeOrWebLockScreenNotification(
                        `[Nexora Pay ${diff > 0 ? '+' : '-'}${absDiff.toLocaleString('vi-VN')} ₫] Biến Động Số Dư Tức Thì`,
                        `Số dư Ví Lục Bảo vừa thay đổi. Số dư hiện tại: ${newBal.toLocaleString('vi-VN')} VNĐ.`
                    );
                }
                __nxState.lastKnownWalletBalance = newBal;

                __nxState.authUser = data.user_profile;
                __nxState.emailVerified = Boolean(data.user_profile.email_verified);
                __nxState.garageList = data.hardware_garage || [];
                updateOtpSendButtonLockState(__nxState.emailVerified);
                const otpEm = document.getElementById('nxOtpEmailInput');
                if (otpEm && !otpEm.value && data.user_profile.email) {
                    otpEm.value = data.user_profile.email;
                }
            } else {
                __nxState.lastKnownWalletBalance = null;
                __nxState.garageList = [];
                updateOtpSendButtonLockState(false);
            }

            if (data.latest_notification && data.latest_notification.id) {
                const latestId = Number(data.latest_notification.id);
                if (__nxState.lastSeenNotifId === 0) {
                    __nxState.lastSeenNotifId = latestId;
                    localStorage.setItem('nexora_last_seen_notif_id', String(latestId));
                } else if (latestId > __nxState.lastSeenNotifId) {
                    __nxState.lastSeenNotifId = latestId;
                    localStorage.setItem('nexora_last_seen_notif_id', String(latestId));
                    const ln = data.latest_notification;
                    triggerNativeOrWebLockScreenNotification(
                        ln.title || 'Thông báo mới từ Nexora',
                        ln.message || '',
                        ln.target_url || '/services/mobile/mobile-app.html'
                    );
                    if (ln.category === 'terms') {
                        nxToast('🔔 [SOP-01] Admin vừa phát hành bản cập nhật Điều khoản mới! Chạm chuông thông báo để xem.');
                    } else {
                        nxToast('🔔 ' + (ln.title || 'Bạn có thông báo mới!'));
                    }
                }
            }

            if (!localStorage.getItem('nexora_active_theme') && data.active_theme) {
                await nxApplyTheme(data.active_theme, false);
            }
            applyRbacVisibilityAcrossUi();
            updateServerHeaderPill();
            const sigObj = {
                auth: __nxState.isLoggedIn,
                uid: data.user_profile && data.user_profile.id,
                bal: data.user_profile && data.user_profile.wallet_balance,
                esc: data.user_profile && data.user_profile.escrow_locked_balance,
                coins: data.user_profile && data.user_profile.coins,
                unread: data.unread_notifications_count,
                qrCnt: (data.pending_qr_sessions || []).length,
                qrFirst: data.pending_qr_sessions && data.pending_qr_sessions[0] && (data.pending_qr_sessions[0].pay_token + data.pending_qr_sessions[0].status),
                txCnt: (data.recent_transactions || []).length,
                txFirst: data.recent_transactions && data.recent_transactions[0] && data.recent_transactions[0].tx_code,
                aucFirst: data.active_auctions && data.active_auctions[0] && data.active_auctions[0].current_price,
                tiCnt: (data.trade_in_history || []).length
            };
            const nextSig = JSON.stringify(sigObj);
            if (nextSig !== __nxState.lastBridgeRenderSig) {
                __nxState.lastBridgeRenderSig = nextSig;
                renderBridgeDataToUi();
            }
        }
    } catch (err) {
        const lbl = document.getElementById('nxServerStatusText');
        if (lbl) lbl.textContent = 'Chế độ Offline/LAN • Chạm để đổi cấu hình';
    }
}

async function refreshLiveAuctionsList() {
    try {
        const res = await fetch(nxApiUrl('/api/auctions/list?_t=' + Date.now()), { cache: 'no-store' });
        const data = await res.json();
        if (data && Array.isArray(data.auctions)) {
            renderLiveAuctionsPreview(data.auctions);
        }
    } catch (e) {}
}

function renderBridgeDataToUi() {
    const d = __nxState.bridgeData || {};
    const prof = d.user_profile || {};
    const pockets = d.multi_pockets || {};

    const wEl = document.getElementById('nxPocketWalletVal');
    const eEl = document.getElementById('nxPocketEscrowVal');
    const aEl = document.getElementById('nxPocketAuctionVal');
    const uNameEl = document.getElementById('nxHeaderUserName');
    const uCoinsEl = document.getElementById('nxHeaderCoinsBadge');
    const authActionBtn = document.getElementById('nxHeaderAuthBtn');
    const notifDot = document.getElementById('nxUnreadNotifBadge');
    const garageCntEl = document.getElementById('nxGarageCountSummary');
    const brandLeftEl = document.querySelector('.nx-brand-left');

    if (brandLeftEl) {
        brandLeftEl.onclick = openHeaderAccountOrProfileCenter;
    }
    if (uCoinsEl) {
        uCoinsEl.onclick = openHeaderAccountOrProfileCenter;
    }

    if (notifDot) {
        const unread = Number(d.unread_notifications_count || (d.live_counters && d.live_counters.unread_notifications) || 0);
        notifDot.textContent = unread > 99 ? '99+' : String(unread);
        notifDot.style.display = unread > 0 ? 'flex' : 'none';
    }

    if (__nxState.isLoggedIn) {
        if (wEl) wEl.textContent = nxFormatVnd(pockets.nexora_pay_wallet ?? prof.wallet_balance ?? 0);
        if (eEl) eEl.textContent = nxFormatVnd(pockets.escrow_protection_bag ?? prof.escrow_locked_balance ?? 0);
        if (aEl) aEl.textContent = nxFormatVnd(pockets.auction_margin_10pct ?? prof.auction_deposit_balance ?? 0);
        if (uNameEl) uNameEl.textContent = (prof.full_name || prof.username) + ' • Hồ sơ & Đổi TK';
        if (uCoinsEl) {
            uCoinsEl.textContent = (__nxState.hideBalance || __nxState.privacyTiltLocked)
                ? '•••• Xu'
                : (Number(prof.coins || 0).toLocaleString('vi-VN') + ' Xu');
        }
        if (authActionBtn) {
            authActionBtn.textContent = 'Hồ Sơ / Đổi TK';
            authActionBtn.onclick = openHeaderAccountOrProfileCenter;
        }
        if (garageCntEl) {
            const gCnt = (__nxState.garageList && __nxState.garageList.length) || 0;
            garageCntEl.textContent = gCnt > 0
                ? `${gCnt} thiết bị bảo hành số SHA-256 đang hoạt động`
                : '0 thiết bị (Mua sắm tại Cổng Nexora Mall để kích hoạt BH 36 tháng)';
        }
    } else {
        if (wEl) wEl.textContent = 'Đăng nhập để xem';
        if (eEl) eEl.textContent = 'Đăng nhập để xem';
        if (aEl) aEl.textContent = 'Đăng nhập để xem';
        if (uNameEl) uNameEl.textContent = 'Khách vãng lai • Bấm để Đăng nhập';
        if (uCoinsEl) uCoinsEl.textContent = 'Đăng Nhập';
        if (authActionBtn) {
            authActionBtn.textContent = 'Đăng Nhập / Google';
            authActionBtn.onclick = () => openNxModal('nxMobileAuthModal');
        }
        if (garageCntEl) {
            garageCntEl.textContent = '0 thiết bị (Vui lòng đăng nhập để xem Tủ Bảo Hành SHA-256)';
        }
    }

    renderDailySnapshotCard(d);
    render3DVirtualEmeraldCard();
    renderSpendingDonut(d.spending_analytics);
    renderPendingQrSessionsList(d.pending_qr_sessions || []);
    renderLiveAuctionsPreview(d.active_auctions || []);
    renderRealTransactionsLedger(d.recent_transactions || []);
    renderWebPortalCatalogGrid();
    drawRealPersonalVietQrCanvas();
}

function renderDailySnapshotCard(bridgePayload) {
    const snapBox = document.getElementById('nxDailySnapshotBody');
    if (!snapBox) return;
    const d = bridgePayload || __nxState.bridgeData || {};
    const prof = d.user_profile || {};
    const streak = __nxState.isLoggedIn ? Number(prof.streak_days || 0) : 0;

    const cleanQrs = __nxState.isLoggedIn
        ? (d.pending_qr_sessions || []).filter(item =>
            isCleanNexoraRecord(item.buyer_name) &&
            isCleanNexoraRecord(item.order_code) &&
            isCleanNexoraRecord(item.pay_token)
        )
        : [];
    const latestWaitingQr = cleanQrs.find(item => item.status === 'AWAITING_PAYMENT') || cleanQrs[0] || null;

    const cleanTxs = __nxState.isLoggedIn
        ? (d.recent_transactions || []).filter(tx =>
            isCleanNexoraRecord(tx.note) && isCleanNexoraRecord(tx.tx_code)
        )
        : [];
    const latestTx = cleanTxs[0] || null;

    let qrHtml = `<div style="font-size:0.76rem;color:var(--nx-muted);padding:8px 10px;border-radius:12px;background:var(--nx-surface-2);">Đăng nhập để xem hóa đơn QR trên hệ thống (Hoặc bấm nút QR để quét trả hộ).</div>`;
    if (__nxState.isLoggedIn) {
        qrHtml = latestWaitingQr
            ? `<div class="nx-pending-qr-item" style="margin-bottom:0;" onclick="inspectQrTokenInvoice('${latestWaitingQr.pay_token}')">
                <div>
                    <div style="font-weight:800;font-size:0.8rem;">01 Hóa đơn QR mới nhất: ${latestWaitingQr.order_code} • ${latestWaitingQr.buyer_name}</div>
                    <div style="font-size:0.7rem;color:var(--nx-muted);">Mã: <code>${latestWaitingQr.pay_token}</code> (${latestWaitingQr.status})</div>
                </div>
                <strong style="font-size:0.84rem;color:var(--nx-primary);">${Number(latestWaitingQr.amount || 0).toLocaleString('vi-VN')} ₫</strong>
            </div>`
            : `<div style="font-size:0.76rem;color:var(--nx-muted);padding:8px 10px;border-radius:12px;background:var(--nx-surface-2);">Hiện không có hóa đơn QR nào đang chờ thanh toán (0 đơn).</div>`;
    }

    let txHtml = `<div style="font-size:0.76rem;color:var(--nx-muted);padding:8px 10px;border-radius:12px;background:var(--nx-surface-2);">Đăng nhập để xem giao dịch gần nhất của bạn.</div>`;
    if (__nxState.isLoggedIn) {
        if (latestTx) {
            const amt = Number(latestTx.amount || 0);
            const isPlus = amt >= 0;
            const safeNote = String(latestTx.note || latestTx.tx_type || 'Giao dịch ví').replace(/'/g, '');
            txHtml = `<div style="display:flex;justify-content:space-between;align-items:center;padding:8px 11px;border-radius:12px;background:var(--nx-surface-2);border:1px solid var(--nx-border);cursor:pointer;" onclick="openReceiptForTransaction('${latestTx.tx_code || 'NXPAY'}', ${Math.abs(amt)}, '${safeNote}', '${latestTx.created_at || ''}')">
                <div style="max-width:65%;">
                    <div style="font-weight:800;font-size:0.78rem;">01 GD gần nhất: ${latestTx.tx_code || 'NXPAY'}</div>
                    <div style="font-size:0.7rem;color:var(--nx-muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${latestTx.note || ''}</div>
                </div>
                <strong style="font-size:0.84rem;color:${isPlus ? '#10b981' : '#ef4444'};">${isPlus ? '+' : ''}${amt.toLocaleString('vi-VN')} ₫</strong>
            </div>`;
        } else {
            txHtml = `<div style="font-size:0.76rem;color:var(--nx-muted);padding:8px 10px;border-radius:12px;background:var(--nx-surface-2);">Sổ cái hiện tại: 0 giao dịch.</div>`;
        }
    }

    snapBox.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;padding:9px 12px;border-radius:14px;background:var(--nx-surface-2);border:1px solid var(--nx-border);margin-bottom:8px;">
            <div style="display:flex;align-items:center;gap:8px;">
                <canvas class="nx-canvas-icon-sm nx-canvas-icon" data-nx-icon="daily_fire" width="96" height="96"></canvas>
                <div>
                    <div style="font-weight:800;font-size:0.8rem;">Điểm danh Hằng ngày: Chuỗi ${streak} ngày</div>
                    <div style="font-size:0.7rem;color:var(--nx-muted);">Chạm 1 lần để điểm danh cộng Xu thật vào SQLite</div>
                </div>
            </div>
            <button type="button" class="nx-eye-btn" style="background:var(--nx-primary);color:#fff;" onclick="triggerMobileDailyCheckin()">Điểm Danh Ngay</button>
        </div>
        <div style="margin-bottom:8px;">${qrHtml}</div>
        <div style="margin-bottom:8px;">${txHtml}</div>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
            <button type="button" class="nx-eye-btn" style="background:var(--nx-primary-grad);color:#fff;" onclick="openAiTradeInModal()">
                <canvas class="nx-canvas-icon-xs nx-canvas-icon" data-nx-icon="ai_trade_in" width="96" height="96"></canvas>
                <span>AI Thẩm Định Đồ Cũ &amp; Đổi Mới</span>
            </button>
            <button type="button" class="nx-eye-btn" style="color:var(--nx-primary);font-weight:800;" onclick="switchMobileSpaView('wallet')">
                Xem toàn bộ &amp; Phân trang -&gt;
            </button>
        </div>
    `;
    renderNexoraCanvasIcons();
}

function setQrFilterStatus(status) {
    __nxState.qrFilterStatus = status || 'ALL';
    __nxState.qrPage = 1;
    ['ALL', 'AWAITING_PAYMENT', 'APPROVED'].forEach(st => {
        const b = document.getElementById('nxQrFilterBtn_' + st);
        if (b) {
            const act = st === __nxState.qrFilterStatus;
            b.style.background = act ? 'var(--nx-primary)' : 'var(--nx-surface-2)';
            b.style.color = act ? '#fff' : 'var(--nx-text)';
        }
    });
    const list = (__nxState.bridgeData && __nxState.bridgeData.pending_qr_sessions) || [];
    renderPendingQrSessionsList(list);
}

function changeQrPage(delta) {
    __nxState.qrPage = Math.max(1, (__nxState.qrPage || 1) + Number(delta || 0));
    const list = (__nxState.bridgeData && __nxState.bridgeData.pending_qr_sessions) || [];
    renderPendingQrSessionsList(list);
}

function changeTxPage(delta) {
    __nxState.txPage = Math.max(1, (__nxState.txPage || 1) + Number(delta || 0));
    const list = (__nxState.bridgeData && __nxState.bridgeData.recent_transactions) || [];
    renderRealTransactionsLedger(list);
}

function renderRealTransactionsLedger(txList) {
    const box = document.getElementById('nxRealTransactionsList');
    if (!box) return;
    if (!__nxState.isLoggedIn) {
        box.innerHTML = `<div style="font-size:0.78rem;color:var(--nx-muted);text-align:center;padding:12px;">Vui lòng đăng nhập để xem sổ cái lịch sử giao dịch thực tế trong SQLite.</div>`;
        return;
    }
    const cleanList = (txList || []).filter(tx =>
        isCleanNexoraRecord(tx.note) && isCleanNexoraRecord(tx.tx_code)
    );
    if (!cleanList.length) {
        box.innerHTML = `<div style="font-size:0.78rem;color:var(--nx-muted);text-align:center;padding:12px;background:var(--nx-surface-2);border-radius:14px;">Sổ cái sạch (0 giao dịch). Mọi giao dịch nạp/rút hoặc thanh toán QR mới sẽ hiển thị tại đây.</div>`;
        return;
    }

    const pageSize = __nxState.txPageSize || 4;
    const totalPages = Math.max(1, Math.ceil(cleanList.length / pageSize));
    if (__nxState.txPage > totalPages) __nxState.txPage = totalPages;
    const startIdx = (__nxState.txPage - 1) * pageSize;
    const pageItems = cleanList.slice(startIdx, startIdx + pageSize);

    const rowsHtml = pageItems.map(tx => {
        const amt = Number(tx.amount || 0);
        const isPlus = amt >= 0;
        const safeNote = String(tx.note || tx.tx_type || 'Giao dịch ví').replace(/'/g, '');
        return `<div style="display:flex;justify-content:space-between;align-items:center;padding:9px 11px;border-radius:14px;background:var(--nx-surface-2);border:1px solid var(--nx-border);margin-bottom:7px;cursor:pointer;" onclick="openReceiptForTransaction('${tx.tx_code || 'NXPAY'}', ${Math.abs(amt)}, '${safeNote}', '${tx.created_at || ''}')">
            <div style="max-width:65%;">
                <div style="font-weight:800;font-size:0.79rem;">${tx.tx_code || 'NXPAY'} • ${tx.tx_type || 'TX'}</div>
                <div style="font-size:0.71rem;color:var(--nx-muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${tx.note || ''}</div>
                <div style="font-size:0.66rem;color:var(--nx-muted);">${tx.created_at || ''} (Chạm xuất biên lai PNG)</div>
            </div>
            <div style="text-align:right;">
                <div style="font-weight:800;font-size:0.86rem;color:${isPlus ? '#10b981' : '#ef4444'};">${isPlus ? '+' : ''}${amt.toLocaleString('vi-VN')} ₫</div>
                <div style="font-size:0.68rem;color:var(--nx-muted);">Dư: ${Number(tx.balance_after || 0).toLocaleString('vi-VN')} ₫</div>
            </div>
        </div>`;
    }).join('');

    const pagerHtml = `
        <div class="nx-pagination-bar">
            <button type="button" class="nx-page-btn" ${__nxState.txPage <= 1 ? 'disabled' : ''} onclick="changeTxPage(-1)">◀ Trước</button>
            <span>Trang ${__nxState.txPage} / ${totalPages} (${cleanList.length} GD)</span>
            <button type="button" class="nx-page-btn" ${__nxState.txPage >= totalPages ? 'disabled' : ''} onclick="changeTxPage(1)">Sau ▶</button>
        </div>
    `;
    box.innerHTML = rowsHtml + pagerHtml;
}

async function clearRealTransactionsHistory() {
    if (!__nxState.isAdmin) {
        nxToast('Chức năng xóa sổ cái chỉ dành cho Quản trị viên (Admin)!');
        return;
    }
    try {
        const res = await fetch(nxApiUrl('/api/mobile/transactions/clear'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({ user_id: __nxState.authUser.id })
        });
        const data = await res.json();
        nxToast(data.message || 'Đã làm sạch lịch sử giao dịch về 0!');
        await syncMobileBridge();
    } catch (e) {
        nxToast('Không thể xóa lịch sử giao dịch!');
    }
}

function openReceiptForTransaction(txCode, amount, note, createdAt) {
    __nxState.lastReceiptData = {
        tx_code: txCode,
        amount: amount,
        recipient: (__nxState.authUser && __nxState.authUser.full_name) || 'Ví Lục Bảo Nexora Pay',
        note: note,
        created_at: createdAt || new Date().toLocaleString('vi-VN')
    };
    openNxModal('nxDigitalReceiptModal');
    drawDigitalReceiptOnCanvas(__nxState.lastReceiptData);
}

function drawDigitalReceiptOnCanvas(rcp) {
    const cv = document.getElementById('nxReceiptCanvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const w = cv.width;
    const h = cv.height;
    ctx.clearRect(0, 0, w, h);

    const gBg = ctx.createLinearGradient(0, 0, w, h);
    gBg.addColorStop(0, '#052e16');
    gBg.addColorStop(0.5, '#064e3b');
    gBg.addColorStop(1, '#047857');
    ctx.fillStyle = gBg;
    ctx.fillRect(0, 0, w, h);

    ctx.fillStyle = '#ffffff';
    ctx.beginPath(); ctx.roundRect(24, 24, w - 48, h - 48, 22); ctx.fill();

    ctx.fillStyle = '#059669';
    ctx.beginPath(); ctx.roundRect(24, 24, w - 48, 92, [22, 22, 0, 0]); ctx.fill();

    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 22px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('BIÊN LAI GIAO DỊCH NEXORA PAY', w / 2, 64);
    ctx.font = '13px sans-serif';
    ctx.fillText('BẢO CHỨNG THANH TOÁN ESCROW SOP-01', w / 2, 92);

    ctx.fillStyle = '#059669';
    ctx.font = 'bold 34px sans-serif';
    ctx.fillText(Number(rcp.amount || 0).toLocaleString('vi-VN') + ' VNĐ', w / 2, 166);

    ctx.strokeStyle = '#d1fae5';
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(52, 194); ctx.lineTo(w - 52, 194); ctx.stroke();

    ctx.textAlign = 'left';
    const rows = [
        ['Mã giao dịch:', String(rcp.tx_code || 'NXPAY-888')],
        ['Chủ tài khoản:', String((__nxState.authUser && __nxState.authUser.full_name) || 'Thành viên Nexora')],
        ['Thụ hưởng:', String(rcp.recipient || 'Quỹ Bảo Lãnh Nexora Escrow')],
        ['Thời gian:', String(rcp.created_at || new Date().toLocaleString('vi-VN'))],
        ['Nội dung:', String(rcp.note || 'Giao dịch bảo mật Nexora Pay').slice(0, 42)]
    ];
    let yPos = 232;
    rows.forEach(r => {
        ctx.fillStyle = '#64748b';
        ctx.font = '14px sans-serif';
        ctx.fillText(r[0], 52, yPos);
        ctx.fillStyle = '#0f172a';
        ctx.font = 'bold 14px sans-serif';
        ctx.fillText(r[1], 175, yPos);
        yPos += 38;
    });

    ctx.save();
    ctx.translate(w - 135, h - 105);
    ctx.rotate(-0.2);
    ctx.strokeStyle = '#dc2626';
    ctx.lineWidth = 3.5;
    ctx.beginPath(); ctx.roundRect(-78, -28, 156, 56, 10); ctx.stroke();
    ctx.fillStyle = '#dc2626';
    ctx.font = 'bold 13px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('ĐÃ BẢO LÃNH ESCROW', 0, -4);
    ctx.font = 'bold 11px sans-serif';
    ctx.fillText('NEXORA VERIFIED', 0, 14);
    ctx.restore();
}

function renderAndDownloadCanvasReceipt() {
    const cv = document.getElementById('nxReceiptCanvas');
    if (!cv) return;
    if (!__nxState.lastReceiptData) {
        __nxState.lastReceiptData = {
            tx_code: 'NXPAY-' + Date.now(),
            amount: 0,
            recipient: 'Ví Nexora Pay',
            note: 'Biên lai xác thực ví điện tử',
            created_at: new Date().toLocaleString('vi-VN')
        };
        drawDigitalReceiptOnCanvas(__nxState.lastReceiptData);
    }
    const url = cv.toDataURL('image/png');
    const a = document.createElement('a');
    a.href = url;
    a.download = `BienLai_${__nxState.lastReceiptData.tx_code || 'NexoraPay'}.png`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    nxToast('Đã tải ảnh Biên Lai Điện Tử (.PNG) về thiết bị!');
}

function renderSpendingDonut(analytics) {
    const segs = (analytics && analytics.segments) || [
        { label: 'Mua sắm Công nghệ', amount: 0, color: '#059669' },
        { label: 'Đấu giá & Ký quỹ', amount: 0, color: '#0ea5e9' },
        { label: 'Tiền hoàn trả 100% từ Hoàn đơn', amount: 0, color: '#f59e0b' }
    ];
    const rawTotal = segs.reduce((s, it) => s + Number(it.amount || 0), 0);
    const total = rawTotal > 0 ? rawTotal : 1;
    const svgEl = document.getElementById('nxSpendingDonutSvg');
    const legEl = document.getElementById('nxSpendingLegendBox');
    const totEl = document.getElementById('nxDonutCenterTotal');

    if (totEl) {
        if (!__nxState.isLoggedIn) totEl.textContent = '0 ₫';
        else if (__nxState.hideBalance || __nxState.privacyTiltLocked) totEl.textContent = '••••';
        else totEl.textContent = rawTotal >= 1000000 ? (rawTotal / 1000000).toFixed(1) + 'Tr' : rawTotal.toLocaleString('vi-VN') + 'đ';
    }
    if (!svgEl || !legEl) return;

    const r = 38;
    const c = 2 * Math.PI * r;
    let offset = 0;
    let circlesHtml = `<circle cx="54" cy="54" r="${r}" fill="none" stroke="rgba(148,163,184,0.22)" stroke-width="14"></circle>`;

    if (rawTotal > 0 && __nxState.isLoggedIn) {
        segs.forEach(seg => {
            const pct = Number(seg.amount || 0) / total;
            const dash = pct * c;
            circlesHtml += `<circle cx="54" cy="54" r="${r}" fill="none" stroke="${seg.color}" stroke-width="14" stroke-dasharray="${dash.toFixed(2)} ${(c - dash).toFixed(2)}" stroke-dashoffset="${(-offset).toFixed(2)}" transform="rotate(-90 54 54)"></circle>`;
            offset += dash;
        });
    }
    svgEl.innerHTML = circlesHtml;

    legEl.innerHTML = segs.map(seg => {
        const pct = (rawTotal > 0 && __nxState.isLoggedIn) ? Math.round((Number(seg.amount || 0) / total) * 100) : 0;
        const valText = !__nxState.isLoggedIn
            ? '0% (0đ)'
            : ((__nxState.hideBalance || __nxState.privacyTiltLocked) ? '••%' : `${pct}% (${Number(seg.amount || 0).toLocaleString('vi-VN')}đ)`);
        return `<div style="display:flex;justify-content:space-between;align-items:center;font-size:0.74rem;margin-bottom:5px;">
            <span style="display:flex;align-items:center;gap:6px;"><span style="width:9px;height:9px;border-radius:50%;background:${seg.color};display:inline-block;"></span>${seg.label}</span>
            <strong>${valText}</strong>
        </div>`;
    }).join('');
}

function renderPendingQrSessionsList(list) {
    const containers = [
        document.getElementById('nxAwaitingQrQuickList'),
        document.getElementById('nxModalPendingQrList')
    ];
    if (!__nxState.isLoggedIn) {
        containers.forEach(box => {
            if (!box) return;
            box.innerHTML = `<div style="font-size:0.78rem;color:var(--nx-muted);text-align:center;padding:12px;background:var(--nx-surface-2);border-radius:14px;">Vui lòng đăng nhập để đồng bộ danh sách hóa đơn QR từ Web (Hoặc quét Camera / nhập mã <code>pay_token</code> ở trên để thanh toán hộ).</div>`;
        });
        return;
    }

    const cleanAll = (list || []).filter(item =>
        isCleanNexoraRecord(item.buyer_name) &&
        isCleanNexoraRecord(item.order_code) &&
        isCleanNexoraRecord(item.pay_token)
    );
    const filtered = __nxState.qrFilterStatus === 'ALL'
        ? cleanAll
        : cleanAll.filter(item => item.status === __nxState.qrFilterStatus);

    const pageSize = __nxState.qrPageSize || 4;
    const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
    if (__nxState.qrPage > totalPages) __nxState.qrPage = totalPages;
    const startIdx = (__nxState.qrPage - 1) * pageSize;
    const pageItems = filtered.slice(startIdx, startIdx + pageSize);

    containers.forEach(box => {
        if (!box) return;
        if (!pageItems.length) {
            box.innerHTML = `<div style="font-size:0.78rem;color:var(--nx-muted);text-align:center;padding:12px;background:var(--nx-surface-2);border-radius:14px;">Hiện chưa có hóa đơn QR nào trong mục này (0 đơn).</div>`;
            return;
        }
        const rowsHtml = pageItems.map(item => {
            const isWait = item.status === 'AWAITING_PAYMENT';
            const badgeHtml = isWait
                ? `<span style="background:#f59e0b;color:#000;font-size:0.65rem;font-weight:800;padding:2px 7px;border-radius:999px;">AWAITING_PAYMENT</span>`
                : `<span style="background:#10b981;color:#fff;font-size:0.65rem;font-weight:800;padding:2px 7px;border-radius:999px;">ESCROW_LOCKED</span>`;
            return `<div class="nx-pending-qr-item" onclick="inspectQrTokenInvoice('${item.pay_token}')">
                <div>
                    <div style="font-weight:800;font-size:0.83rem;">${item.order_code} • ${item.buyer_name}</div>
                    <div style="font-size:0.72rem;color:var(--nx-muted);">Mã QR: <code>${item.pay_token}</code> • ${item.items_count || 1} sản phẩm</div>
                </div>
                <div style="text-align:right;">
                    ${badgeHtml}
                    <div style="font-weight:800;font-size:0.86rem;color:var(--nx-primary);margin-top:2px;">${Number(item.amount || 0).toLocaleString('vi-VN')} ₫</div>
                </div>
            </div>`;
        }).join('');

        const pagerHtml = `
            <div class="nx-pagination-bar">
                <button type="button" class="nx-page-btn" ${__nxState.qrPage <= 1 ? 'disabled' : ''} onclick="changeQrPage(-1)">◀ Trước</button>
                <span>Trang ${__nxState.qrPage} / ${totalPages} (${filtered.length} đơn)</span>
                <button type="button" class="nx-page-btn" ${__nxState.qrPage >= totalPages ? 'disabled' : ''} onclick="changeQrPage(1)">Sau ▶</button>
            </div>
        `;
        box.innerHTML = rowsHtml + pagerHtml;
    });
}

function renderLiveAuctionsPreview(auctions) {
    const box = document.getElementById('nxMobileAuctionsList');
    if (!box) return;
    if (!auctions.length) {
        box.innerHTML = `<div style="font-size:0.78rem;color:var(--nx-muted);">Hiện chưa có phiên đấu giá nào đang mở trong SQLite.</div>`;
        return;
    }
    box.innerHTML = auctions.slice(0, 4).map(a => {
        const isDutch = String(a.auction_type || '').toUpperCase().includes('DUTCH');
        const pName = a.product_name || a.title || 'Sản phẩm Đấu Giá Nexora';
        const stepVal = Number(a.min_step || a.min_step_price || 500000);
        const bidsCnt = Number(a.bid_count ?? a.total_bids ?? 0);
        const badge = isDutch
            ? `<span style="background:#f43f5e;color:#fff;font-size:0.64rem;font-weight:800;padding:2px 6px;border-radius:6px;">Đấu Giá Ngược Giảm Từng Giây</span>`
            : `<span style="background:#059669;color:#fff;font-size:0.64rem;font-weight:800;padding:2px 6px;border-radius:6px;">Ký Quỹ 10% Anti-Sniping +30s</span>`;
        const btnAction = isDutch
            ? `<button class="nx-eye-btn" style="background:var(--nx-primary);color:#fff;" onclick="claimDutchAuctionOnMobile(${a.id})">Chốt Giá Ngay</button>`
            : `<button class="nx-eye-btn" style="background:var(--nx-primary);color:#fff;" onclick="placeStandardBidOnMobile(${a.id}, ${Number(a.current_price || 0) + stepVal})">Đặt Giá +${stepVal.toLocaleString('vi-VN')}đ</button>`;
        return `<div style="border:1px solid var(--nx-border);border-radius:16px;padding:10px 12px;margin-bottom:8px;background:var(--nx-surface-2);">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
                ${badge}
                <small style="font-size:0.7rem;color:var(--nx-muted);">Lượt trả: ${bidsCnt}</small>
            </div>
            <div style="font-weight:800;font-size:0.84rem;margin-bottom:4px;">${pName}</div>
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <div>
                    <div style="font-size:0.68rem;color:var(--nx-muted);">Giá hiện tại:</div>
                    <div style="font-size:0.92rem;font-weight:800;color:var(--nx-primary);">${Number(a.current_price || 0).toLocaleString('vi-VN')} ₫</div>
                </div>
                ${btnAction}
            </div>
        </div>`;
    }).join('');
}

function renderThemeModalList() {
    const box = document.getElementById('nxThemeSelectorList');
    if (!box) return;
    box.innerHTML = NX_THEMES.map(t => {
        const isAct = t.id === __nxState.themeId;
        return `<div class="nx-theme-option-card ${isAct ? 'active' : ''}" onclick="nxApplyTheme('${t.id}', true)">
            <div style="display:flex;align-items:center;gap:10px;">
                <span style="width:32px;height:32px;border-radius:10px;background:${t.swatch};display:inline-block;border:1px solid rgba(255,255,255,0.4);"></span>
                <div style="font-size:0.82rem;font-weight:700;">${t.name}</div>
            </div>
            <span style="font-size:0.76rem;font-weight:800;">${isAct ? 'Đang dùng' : 'Chọn'}</span>
        </div>`;
    }).join('');
}

function applyCameraVideoTransform() {
    const video = document.getElementById('nxMobileQrVideo');
    if (!video) return;
    const z = Number(__nxState.camZoom || 1);
    const mirrorX = __nxState.camFacing === 'user' ? -1 : 1;
    video.style.transform = `scale(${(mirrorX * z).toFixed(2)}, ${z.toFixed(2)})`;
}

async function setMobileCameraZoom(level) {
    const z = Number(level) || 1;
    __nxState.camZoom = z;
    [
        [1, 'nxCamZoomBtn_1'],
        [1.5, 'nxCamZoomBtn_1_5'],
        [2, 'nxCamZoomBtn_2'],
        [3, 'nxCamZoomBtn_3']
    ].forEach(([val, btnId]) => {
        const btn = document.getElementById(btnId);
        if (btn) btn.classList.toggle('active', Math.abs(val - z) < 0.05);
    });
    applyCameraVideoTransform();

    if (__nxState.camStream) {
        try {
            const track = __nxState.camStream.getVideoTracks()[0];
            if (track && typeof track.getCapabilities === 'function') {
                const caps = track.getCapabilities();
                if (caps && caps.zoom) {
                    const clamped = Math.max(caps.zoom.min || 1, Math.min(caps.zoom.max || z, z));
                    await track.applyConstraints({ advanced: [{ zoom: clamped }] });
                }
            }
        } catch (e) {}
    }
}

async function toggleMobileCameraTorch() {
    if (!__nxState.camStream) {
        nxToast('Hãy bật Camera trước khi mở Đèn Flash!');
        return;
    }
    try {
        const track = __nxState.camStream.getVideoTracks()[0];
        if (track && typeof track.getCapabilities === 'function') {
            const caps = track.getCapabilities();
            if (caps && caps.torch) {
                __nxState.camTorchOn = !__nxState.camTorchOn;
                await track.applyConstraints({ advanced: [{ torch: __nxState.camTorchOn }] });
                const tBtn = document.getElementById('nxCamTorchBtn');
                if (tBtn) tBtn.classList.toggle('active', __nxState.camTorchOn);
                nxToast(__nxState.camTorchOn ? 'Đã bật Đèn Flash hỗ trợ quét QR!' : 'Đã tắt Đèn Flash!');
                return;
            }
        }
        nxToast('Ống kính hiện tại không hỗ trợ Đèn Flash phần cứng!');
    } catch (e) {
        nxToast('Không thể bật Đèn Flash trên thiết bị này!');
    }
}

async function switchMobileCameraFacing() {
    __nxState.camFacing = __nxState.camFacing === 'environment' ? 'user' : 'environment';
    __nxState.camTorchOn = false;
    const tBtn = document.getElementById('nxCamTorchBtn');
    if (tBtn) tBtn.classList.remove('active');
    await startMobileCameraQr();
}

async function openMobileQrScannerCenter() {
    openNxModal('nxQrScannerModal');
    ensureBankingCameraOverlayDom();
    await startMobileCameraQr();
    await syncMobileBridge();
}

async function startMobileCameraQr() {
    stopMobileCameraQr();
    ensureBankingCameraOverlayDom();
    const video = document.getElementById('nxMobileQrVideo');
    const wrap = document.getElementById('nxMobileCameraBox');
    const statusEl = document.getElementById('nxCamStatusText');

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        if (statusEl) statusEl.textContent = '⚠️ Trình duyệt chặn Camera • Hãy chọn Ảnh QR từ máy';
        nxToast('Bạn có thể chọn Ảnh Mã QR từ Thư viện máy hoặc bấm vào đơn đang chờ bên dưới!');
        return;
    }

    try {
        const constraints = {
            video: {
                facingMode: { ideal: __nxState.camFacing || 'environment' },
                width: { ideal: 1280 },
                height: { ideal: 720 }
            }
        };
        __nxState.camStream = await navigator.mediaDevices.getUserMedia(constraints);
        video.srcObject = __nxState.camStream;
        await video.play();
        if (wrap) wrap.style.display = 'block';
        applyCameraVideoTransform();
        if (statusEl) {
            statusEl.textContent = `🟢 Đang quét HD (${__nxState.camFacing === 'user' ? 'Cam Trước' : 'Cam Sau'} • Zoom ${__nxState.camZoom}x)`;
        }

        let nativeDetector = null;
        if (typeof window.BarcodeDetector === 'function') {
            try {
                nativeDetector = new window.BarcodeDetector({ formats: ['qr_code'] });
            } catch (e) {
                nativeDetector = null;
            }
        }

        const canvas = document.getElementById('nxMobileQrCanvas');
        const ctx = canvas.getContext('2d', { willReadFrequently: true });

        __nxState.camTimer = setInterval(async () => {
            if (!video || video.readyState !== video.HAVE_ENOUGH_DATA) return;

            if (nativeDetector) {
                try {
                    const barcodes = await nativeDetector.detect(video);
                    if (barcodes && barcodes.length > 0 && barcodes[0].rawValue) {
                        const rawVal = String(barcodes[0].rawValue).trim();
                        if (rawVal) {
                            stopMobileCameraQr();
                            handleDecodedQrString(rawVal);
                            return;
                        }
                    }
                } catch (e) {}
            }

            if (typeof jsQR === 'function') {
                const vw = video.videoWidth || 640;
                const vh = video.videoHeight || 480;
                const z = Math.max(1, Number(__nxState.camZoom || 1));

                const cropW = Math.round(vw / z);
                const cropH = Math.round(vh / z);
                const sx = Math.round((vw - cropW) / 2);
                const sy = Math.round((vh - cropH) / 2);

                canvas.width = 480;
                canvas.height = 480;
                ctx.drawImage(video, sx, sy, cropW, cropH, 0, 0, 480, 480);
                const centerData = ctx.getImageData(0, 0, 480, 480);
                const centerCode = jsQR(centerData.data, centerData.width, centerData.height, { inversionAttempts: 'attemptBoth' });
                if (centerCode && centerCode.data && String(centerCode.data).trim()) {
                    stopMobileCameraQr();
                    handleDecodedQrString(centerCode.data);
                    return;
                }

                const centerSquare = Math.round(Math.min(vw, vh) * 0.62);
                const csx = Math.round((vw - centerSquare) / 2);
                const csy = Math.round((vh - centerSquare) / 2);
                canvas.width = 400;
                canvas.height = 400;
                ctx.drawImage(video, csx, csy, centerSquare, centerSquare, 0, 0, 400, 400);
                const roiData = ctx.getImageData(0, 0, 400, 400);
                const roiCode = jsQR(roiData.data, roiData.width, roiData.height, { inversionAttempts: 'attemptBoth' });
                if (roiCode && roiCode.data && String(roiCode.data).trim()) {
                    stopMobileCameraQr();
                    handleDecodedQrString(roiCode.data);
                    return;
                }
            }
        }, 180);
    } catch (err) {
        if (statusEl) statusEl.textContent = '⚠️ Hãy chọn Ảnh Mã QR từ máy hoặc chọn đơn bên dưới';
        nxToast('Hãy chọn Ảnh Mã QR từ Thư viện máy hoặc bấm vào hóa đơn AWAITING_PAYMENT bên dưới!');
    }
}

function stopMobileCameraQr() {
    if (__nxState.camTimer) {
        clearInterval(__nxState.camTimer);
        __nxState.camTimer = null;
    }
    if (__nxState.camStream) {
        __nxState.camStream.getTracks().forEach(t => t.stop());
        __nxState.camStream = null;
    }
    __nxState.camTorchOn = false;
}

function handleQrGalleryImageSelected(ev) {
    const file = ev && ev.target && ev.target.files ? ev.target.files[0] : null;
    if (!file) return;
    const reader = new FileReader();
    reader.onload = function(loadEv) {
        const img = new Image();
        img.onload = async function() {
            if (typeof window.BarcodeDetector === 'function') {
                try {
                    const det = new window.BarcodeDetector({ formats: ['qr_code'] });
                    const codes = await det.detect(img);
                    if (codes && codes.length > 0 && codes[0].rawValue) {
                        stopMobileCameraQr();
                        handleDecodedQrString(String(codes[0].rawValue).trim());
                        return;
                    }
                } catch (e) {}
            }

            const canvas = document.getElementById('nxMobileQrCanvas');
            const ctx = canvas.getContext('2d', { willReadFrequently: true });
            const scales = [1, 1.4, 0.75, 0.5];
            let foundData = '';

            for (const sc of scales) {
                const dw = Math.max(120, Math.round((img.naturalWidth || img.width || 320) * sc));
                const dh = Math.max(120, Math.round((img.naturalHeight || img.height || 320) * sc));
                canvas.width = dw + 48;
                canvas.height = dh + 48;
                ctx.fillStyle = '#ffffff';
                ctx.fillRect(0, 0, canvas.width, canvas.height);
                ctx.drawImage(img, 24, 24, dw, dh);
                const imgData = ctx.getImageData(0, 0, canvas.width, canvas.height);
                if (typeof jsQR === 'function') {
                    const res = jsQR(imgData.data, imgData.width, imgData.height, { inversionAttempts: 'attemptBoth' });
                    if (res && res.data && String(res.data).trim()) {
                        foundData = String(res.data).trim();
                        break;
                    }
                }
            }

            if (foundData) {
                stopMobileCameraQr();
                handleDecodedQrString(foundData);
            } else {
                nxToast('Không tìm thấy mã QR hợp lệ trong bức ảnh bạn vừa chọn!');
            }
        };
        img.src = loadEv.target.result;
    };
    reader.readAsDataURL(file);
}

async function handleDecodedQrString(rawStr) {
    const s = String(rawStr || '').trim();
    if (!s) return;

    if (s.toUpperCase().startsWith('NEXORAPAY|')) {
        let userVal = 'Thành viên Nexora';
        let accVal = '';
        s.split('|').forEach(p => {
            const up = p.trim().toUpperCase();
            if (up.startsWith('USER:')) userVal = p.trim().slice(5).trim();
            else if (up.startsWith('ACC:')) accVal = p.trim().slice(4).trim();
        });
        closeNxModal('nxQrScannerModal');
        openProtectedWalletModal();
        const recInp = document.getElementById('nxWalletActionRecipient');
        const noteInp = document.getElementById('nxWalletActionNote');
        if (recInp) recInp.value = accVal ? `${userVal} (${accVal})` : userVal;
        if (noteInp) noteInp.value = `Chuyển tiền nhanh qua QR tới ${userVal}`;
        nxToast(`Đã quét mã QR nhận tiền của [${userVal}]! Hãy nhập số tiền cần chuyển.`);
        return;
    }

    if (s.toUpperCase().includes('QRWEB') || s.includes('web_login_token=')) {
        if (!requireMobileLoginForAction('phê duyệt đăng nhập QR trên máy tính')) return;
        closeNxModal('nxQrScannerModal');
        const res = await fetch(nxApiUrl('/api/mobile/smart-otp/approve-qr-login'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({ qr_login_token: s })
        });
        const data = await res.json();
        nxToast(data.message || data.error || 'Đã duyệt QR đăng nhập máy tính!');
        if (res.ok && data.ok) {
            speakBalanceChangeByAiSoundbox('Nexora Security thông báo: Đã phê duyệt đăng nhập bằng mã QR trên máy tính thành công!');
            triggerNativeOrWebLockScreenNotification('[CROSS-LOGIN] Duyệt QR Đăng Nhập Web', data.message);
            let modal = document.getElementById('nxQrCrossLoginApproveModal');
            if (!modal) {
                modal = document.createElement('div');
                modal.id = 'nxQrCrossLoginApproveModal';
                modal.className = 'nx-modal-backdrop';
                document.body.appendChild(modal);
            }
            modal.innerHTML = `
                <div class="nx-modal-sheet" style="text-align:center;">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
                        <strong style="font-size:0.96rem;">Xác Thực Đăng Nhập Máy Tính (QR Cross-Login)</strong>
                        <button class="nx-eye-btn" onclick="closeNxModal('nxQrCrossLoginApproveModal')">Đóng</button>
                    </div>
                    <div style="padding:16px;border-radius:18px;background:var(--nx-surface-2);border:2px solid #10b981;margin-bottom:12px;">
                        <canvas class="nx-canvas-icon" data-nx-icon="check_verified" width="96" height="96"></canvas>
                        <div style="font-weight:900;font-size:0.96rem;color:var(--nx-primary);margin-top:6px;">ĐÃ PHÊ DUYỆT ĐĂNG NHẬP WEB THÀNH CÔNG</div>
                        <div style="font-size:0.78rem;color:var(--nx-text);margin-top:4px;">Tài khoản: <strong>${(__nxState.authUser && (__nxState.authUser.full_name || __nxState.authUser.username)) || ''}</strong></div>
                        <div style="font-size:0.72rem;color:var(--nx-muted);margin-top:4px;">Mã phiên: <code>${s}</code> • PIN đồng bộ: <strong>${data.sync_pin || 'OK'}</strong></div>
                    </div>
                    <button type="button" style="width:100%;padding:12px;border:none;border-radius:14px;background:var(--nx-primary-grad);color:#fff;font-weight:800;cursor:pointer;" onclick="closeNxModal('nxQrCrossLoginApproveModal')">
                        Hoàn Tất • Máy Tính Đã Tự Động Đăng Nhập
                    </button>
                </div>
            `;
            openNxModal('nxQrCrossLoginApproveModal');
        }
        return;
    }

    await inspectQrTokenInvoice(s);
}

function parseCleanPayToken(rawInput) {
    const raw = String(rawInput || '').trim();
    if (!raw) return '';
    const directMatch = raw.match(/(NVXPAY-[A-Za-z0-9_-]+|QRWEB-[A-Za-z0-9_-]+|NXSMARTOTP-[A-Za-z0-9_-]+)/i);
    if (directMatch && directMatch[1]) {
        return directMatch[1].trim();
    }
    if (raw.startsWith('{') && raw.endsWith('}')) {
        try {
            const obj = JSON.parse(raw);
            const cand = obj.pay_token || obj.qr_token || obj.token || obj.order_id || obj.id;
            if (cand) return String(cand).trim();
        } catch (e) {}
    }
    if (raw.includes('pay_token=')) return decodeURIComponent(raw.split('pay_token=')[1].split('&')[0].trim());
    if (raw.includes('qr_token=')) return decodeURIComponent(raw.split('qr_token=')[1].split('&')[0].trim());
    if (raw.includes('order_id=')) return decodeURIComponent(raw.split('order_id=')[1].split('&')[0].trim());
    if (raw.includes('|')) {
        let tok = '';
        raw.split('|').forEach(part => {
            const up = part.trim().toUpperCase();
            if (up.startsWith('PAY_TOKEN:')) tok = part.trim().slice(10).trim();
            else if (up.startsWith('TOKEN:')) tok = part.trim().slice(6).trim();
            else if (up.startsWith('ORDER_ID:')) tok = part.trim().slice(9).trim();
        });
        if (tok) return tok;
    }
    const nvdMatch = raw.match(/NVD[-_]?(\d+)/i);
    if (nvdMatch && nvdMatch[1]) {
        return 'NVXPAY-' + nvdMatch[1];
    }
    return raw;
}

async function inspectQrTokenInvoice(rawTokenOrPayload) {
    const cleanTok = parseCleanPayToken(rawTokenOrPayload);
    if (!cleanTok) {
        nxToast('Vui lòng nhập hoặc quét mã pay_token hợp lệ!');
        return;
    }
    try {
        let res = await fetch(nxApiUrl(`/api/payment/qr-session/${encodeURIComponent(cleanTok)}?_t=${Date.now()}`), { cache: 'no-store' });
        let info = await res.json();
        if (!res.ok || info.ok === false) {
            res = await fetch(nxApiUrl(`/api/mobile/qr-lookup/${encodeURIComponent(cleanTok)}?_t=${Date.now()}`), { cache: 'no-store' });
            info = await res.json();
        }
        if (!res.ok || info.ok === false) {
            nxToast(info.error || 'Không tìm thấy phiên hóa đơn QR này!');
            return;
        }
        __nxState.selectedQrInvoice = info;
        openNxModal('nxInvoiceInspectModal');
        renderSelectedInvoiceDetail(info);
    } catch (e) {
        nxToast('Lỗi kết nối tới máy chủ khi tải chi tiết hóa đơn QR!');
    }
}

function setMobilePayerMode(mode) {
    __nxState.payerMode = mode === 'behalf' ? 'behalf' : 'self';
    const selfBtn = document.getElementById('nxBtnModeSelf');
    const behalfBtn = document.getElementById('nxBtnModeBehalf');
    const behalfBox = document.getElementById('nxBehalfInputsWrap');
    if (selfBtn) {
        selfBtn.style.background = __nxState.payerMode === 'self' ? 'var(--nx-primary)' : 'var(--nx-surface-2)';
        selfBtn.style.color = __nxState.payerMode === 'self' ? '#fff' : 'var(--nx-text)';
    }
    if (behalfBtn) {
        behalfBtn.style.background = __nxState.payerMode === 'behalf' ? 'var(--nx-primary)' : 'var(--nx-surface-2)';
        behalfBtn.style.color = __nxState.payerMode === 'behalf' ? '#fff' : 'var(--nx-text)';
    }
    if (behalfBox) {
        behalfBox.style.display = __nxState.payerMode === 'behalf' ? 'block' : 'none';
    }
}

function renderSelectedInvoiceDetail(info) {
    const box = document.getElementById('nxInvoiceDetailBody');
    const confirmBtn = document.getElementById('nxConfirmQrPayBtn');
    if (!box) return;

    const items = Array.isArray(info.items) ? info.items : [];
    const itemsRows = items.map((it, idx) => {
        const q = Number(it.quantity || 1);
        const p = Number(it.price || 0);
        const st = Number(it.subtotal || p * q);
        return `<div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px dashed var(--nx-border);font-size:0.79rem;">
            <span>${idx + 1}. <strong>${it.name || 'Sản phẩm công nghệ'}</strong> (x${q})</span>
            <strong>${st.toLocaleString('vi-VN')} ₫</strong>
        </div>`;
    }).join('');

    const isPaid = info.is_paid || info.status === 'APPROVED';
    box.innerHTML = `
        <div style="background:var(--nx-surface-2);border-radius:16px;padding:12px;margin-bottom:12px;border:1px solid var(--nx-border);">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                <span style="font-size:0.75rem;color:var(--nx-muted);">Mã đơn hàng:</span>
                <strong style="font-size:0.95rem;color:var(--nx-primary);">${info.order_code || ('#NVD-' + info.order_id)}</strong>
            </div>
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                <span style="font-size:0.75rem;color:var(--nx-muted);">Người mua hàng:</span>
                <strong style="font-size:0.83rem;">${info.buyer_name || 'Khách hàng'} (${info.customer_phone || ''})</strong>
            </div>
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                <span style="font-size:0.75rem;color:var(--nx-muted);">Mã phiên QR:</span>
                <code>${info.pay_token}</code>
            </div>
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <span style="font-size:0.75rem;color:var(--nx-muted);">Trạng thái:</span>
                <span style="font-weight:800;color:${isPaid ? '#10b981' : '#f59e0b'};">${isPaid ? 'ESCROW_LOCKED (APPROVED)' : 'AWAITING_PAYMENT'}</span>
            </div>
        </div>
        <div style="margin-bottom:10px;">
            <div style="font-size:0.78rem;font-weight:800;margin-bottom:4px;">Chi tiết từng sản phẩm:</div>
            ${itemsRows}
        </div>
        <div style="display:flex;justify-content:space-between;align-items:center;padding:10px 12px;background:rgba(16,185,129,0.12);border-radius:14px;border:1px solid #10b981;">
            <span style="font-size:0.84rem;font-weight:700;">Tổng tiền thanh toán:</span>
            <strong style="font-size:1.15rem;color:#10b981;">${Number(info.amount || 0).toLocaleString('vi-VN')} ₫</strong>
        </div>
    `;

    if (confirmBtn) {
        if (isPaid) {
            confirmBtn.disabled = true;
            confirmBtn.textContent = 'Hóa Đơn Đã Khóa Bảo Lãnh Escrow';
            confirmBtn.style.opacity = '0.65';
        } else {
            confirmBtn.disabled = false;
            confirmBtn.style.opacity = '1';
            confirmBtn.textContent = `Xác Nhận Chuyển Khoản Ngay (${Number(info.amount || 0).toLocaleString('vi-VN')} ₫)`;
        }
    }
}

async function confirmMobileQrPaymentNow() {
    if (!requireMobileLoginForAction('xác nhận thanh toán hóa đơn QR')) return;
    if (__nxState.confirmInFlight || !__nxState.selectedQrInvoice) return;
    const info = __nxState.selectedQrInvoice;
    const billAmt = Number(info.amount || 0);

    const executeQrConfirm = async () => {
        const payerName = (document.getElementById('nxBehalfPayerName')?.value || '').trim();
        const payerMsg = (document.getElementById('nxBehalfPayerMsg')?.value || '').trim();
        const btn = document.getElementById('nxConfirmQrPayBtn');

        __nxState.confirmInFlight = true;
        if (btn) {
            btn.disabled = true;
            btn.textContent = 'Đang khóa tiền Bảo Lãnh Escrow & đồng bộ PC...';
        }

        try {
            const payload = {
                user_id: __nxState.authUser.id,
                payer_id: __nxState.authUser.id,
                pay_token: info.pay_token,
                payer_mode: __nxState.payerMode,
                payment_mode: __nxState.payerMode,
                is_paid_on_behalf: __nxState.payerMode === 'behalf',
                payer_name: __nxState.payerMode === 'behalf' ? (payerName || __nxState.authUser.full_name) : (__nxState.authUser.full_name || __nxState.authUser.username),
                payer_message: __nxState.payerMode === 'behalf' ? payerMsg : ''
            };
            const res = await fetch(nxApiUrl('/api/payment/qr-session/confirm'), {
                method: 'POST',
                headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (res.ok && data.ok) {
                if (window.NexoraNativeBridge && typeof window.NexoraNativeBridge.vibrateShort === 'function') {
                    try { window.NexoraNativeBridge.vibrateShort(); } catch (e) {}
                }
                const paidAmt = Number(data.paid_amount || info.amount || 0);
                speakBalanceChangeByAiSoundbox(`Nexora Pay thông báo: Đã khóa bảo lãnh Escrow thành công ${paidAmt} đồng cho đơn hàng ${info.order_code || ''}`);
                triggerNativeOrWebLockScreenNotification(
                    `[NEXORA ESCROW] Đã Thanh Toán QR ${info.order_code || ''}`,
                    `Số tiền ${paidAmt.toLocaleString('vi-VN')} ₫ đã được bảo vệ trong Quỹ Bảo Lãnh Escrow.`,
                    data.next_step_url || '/services/order_tracking/tracking.html'
                );
                localStorage.setItem('nvx_qr_payment_confirmed', JSON.stringify({
                    ts: Date.now(),
                    pay_token: info.pay_token,
                    qr_token: info.pay_token,
                    tx_id: data.tx_code || info.pay_token,
                    order_id: data.order_id || info.order_id,
                    tracking_code: data.tracking_code || info.tracking_code,
                    amount: paidAmt,
                    is_paid_on_behalf: Boolean(data.is_paid_on_behalf),
                    payer_name: data.payer_name || '',
                    payer_message: data.payer_message || '',
                    next_step_url: data.next_step_url || '/services/order_tracking/tracking.html',
                    status: 'APPROVED'
                }));
                __nxState.lastReceiptData = {
                    tx_code: data.tx_code || info.pay_token,
                    amount: paidAmt,
                    recipient: 'Quỹ Bảo Lãnh Nexora Escrow',
                    note: `Thanh toán QR ${info.order_code || ''}`,
                    created_at: new Date().toLocaleString('vi-VN')
                };
                nxToast('Đã xác nhận thanh toán QR! Màn hình checkout.html trên PC đã tự động nhảy sang trang Vận đơn!');
                await inspectQrTokenInvoice(info.pay_token);
                await syncMobileBridge();
            } else {
                nxToast(data.error || 'Không thể xác nhận thanh toán QR!');
                if (btn) btn.disabled = false;
            }
        } catch (e) {
            nxToast('Lỗi kết nối khi gửi xác nhận thanh toán QR!');
            if (btn) btn.disabled = false;
        } finally {
            __nxState.confirmInFlight = false;
        }
    };

    if (billAmt >= 5000000) {
        openBiometricShieldModal(`Giao dịch QR giá trị lớn (${billAmt.toLocaleString('vi-VN')} ₫) yêu cầu xác thực bảo mật thiết bị`, executeQrConfirm);
    } else {
        await executeQrConfirm();
    }
}

function openProtectedWalletModal() {
    if (!requireMobileLoginForAction('nạp/rút hoặc chuyển tiền Ví Nexora Pay')) return;
    openNxModal('nxTopupWithdrawModal');
}

async function submitMobileWalletAction(actionType) {
    if (!requireMobileLoginForAction('giao dịch Ví Nexora Pay')) return;
    const amtInput = document.getElementById('nxWalletActionAmount');
    const recInput = document.getElementById('nxWalletActionRecipient');
    const noteInput = document.getElementById('nxWalletActionNote');
    const amount = Number(amtInput ? amtInput.value : 0);
    const recipient = (recInput ? recInput.value : '') || 'Ví Nexora Pay';
    const note = noteInput ? noteInput.value : '';

    if (amount <= 0) {
        nxToast('Vui lòng nhập số tiền lớn hơn 0 VNĐ!');
        return;
    }

    const doWalletRequest = async () => {
        try {
            const res = await fetch(nxApiUrl('/api/mobile/wallet-action'), {
                method: 'POST',
                headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
                body: JSON.stringify({
                    user_id: __nxState.authUser.id,
                    username: __nxState.authUser.username,
                    action: actionType,
                    amount,
                    recipient,
                    note
                })
            });
            const data = await res.json();
            if (res.status === 401 || data.require_login) {
                closeNxModal('nxTopupWithdrawModal');
                openNxModal('nxMobileAuthModal');
                nxToast(data.error || 'Vui lòng đăng nhập!');
                return;
            }
            if (res.ok && data.ok) {
                if (amtInput) amtInput.value = '';
                if (data.new_balance !== undefined) {
                    __nxState.lastKnownWalletBalance = Number(data.new_balance);
                }
                speakBalanceChangeByAiSoundbox(data.soundbox_speech || data.message);
                triggerNativeOrWebLockScreenNotification('[NEXORA PAY] Biến Động Số Dư', data.message);
                closeNxModal('nxTopupWithdrawModal');
                await syncMobileBridge();
                openReceiptForTransaction(data.tx_code, amount, data.note || note, data.created_at);
            } else {
                nxToast(data.error || 'Giao dịch không thành công');
            }
        } catch (e) {
            nxToast('Lỗi kết nối máy chủ khi thực hiện giao dịch ví!');
        }
    };

    if ((actionType === 'withdraw' || actionType === 'transfer') && amount >= 5000000) {
        openBiometricShieldModal(`Giao dịch ${actionType === 'withdraw' ? 'rút tiền' : 'chuyển khoản'} ${amount.toLocaleString('vi-VN')} ₫ yêu cầu xác thực bảo mật thiết bị`, doWalletRequest);
    } else {
        await doWalletRequest();
    }
}

async function openSmartOtpKeyModal() {
    if (!requireMobileLoginForAction('mở Khóa Bảo Mật Động Smart OTP Key')) return;
    openBiometricShieldModal('Xác thực bảo mật thiết bị để kích hoạt Khóa Bảo Mật Động Smart OTP 30s', async () => {
        openNxModal('nxSmartOtpModal');
        await generateNewSmartOtpCode(__nxState.smartOtpLen, false);
        if (__nxState.smartOtpTimer) clearInterval(__nxState.smartOtpTimer);
        __nxState.smartOtpTimer = setInterval(async () => {
            __nxState.smartOtpRemain -= 1;
            if (__nxState.smartOtpRemain <= 0) {
                await generateNewSmartOtpCode(__nxState.smartOtpLen, false);
            } else {
                drawSmartOtpCountdownRing();
            }
        }, 1000);
    });
}

async function generateNewSmartOtpCode(pinLength = 6, pushLockscreen = false) {
    if (!requireMobileLoginForAction('cấp mã Smart OTP')) return;
    __nxState.smartOtpLen = Number(pinLength) || 6;
    [4, 6, 8].forEach(l => {
        const b = document.getElementById('nxSmartOtpLenBtn' + l);
        if (b) {
            b.style.background = l === __nxState.smartOtpLen ? 'var(--nx-primary)' : 'var(--nx-surface-2)';
            b.style.color = l === __nxState.smartOtpLen ? '#fff' : 'var(--nx-text)';
        }
    });
    try {
        const res = await fetch(nxApiUrl('/api/mobile/smart-otp/generate'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({
                user_id: __nxState.authUser.id,
                pin_length: __nxState.smartOtpLen,
                push_lockscreen: pushLockscreen
            })
        });
        const data = await res.json();
        if (res.ok && data.ok) {
            __nxState.smartOtpCode = data.dynamic_pin;
            __nxState.smartOtpRemain = 30;
            const codeEl = document.getElementById('nxSmartOtpDigitsDisplay');
            if (codeEl) codeEl.textContent = String(data.dynamic_pin).split('').join(' ');
            drawSmartOtpCountdownRing();
            if (pushLockscreen) {
                triggerNativeOrWebLockScreenNotification(
                    `[SMART OTP ${__nxState.smartOtpLen} SỐ] Mã: ${data.dynamic_pin}`,
                    `Mã xác thực đăng nhập Web của bạn là ${data.dynamic_pin} (Hiệu lực 30 giây).`
                );
                nxToast('Đã bắn mã Smart OTP ra Màn Hình Khóa điện thoại!');
            }
        }
    } catch (e) {}
}

function drawSmartOtpCountdownRing() {
    const cv = document.getElementById('nxSmartOtpRingCanvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const w = cv.width;
    const h = cv.height;
    ctx.clearRect(0, 0, w, h);
    const pct = Math.max(0, __nxState.smartOtpRemain) / 30;
    ctx.lineWidth = 10;
    ctx.strokeStyle = 'rgba(5, 150, 105, 0.16)';
    ctx.beginPath();
    ctx.arc(w / 2, h / 2, 46, 0, Math.PI * 2);
    ctx.stroke();

    ctx.strokeStyle = __nxState.smartOtpRemain <= 7 ? '#ef4444' : '#059669';
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.arc(w / 2, h / 2, 46, -Math.PI / 2, -Math.PI / 2 + pct * Math.PI * 2);
    ctx.stroke();

    ctx.fillStyle = __nxState.smartOtpRemain <= 7 ? '#ef4444' : '#052e16';
    ctx.font = 'bold 20px sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(__nxState.smartOtpRemain + 's', w / 2, h / 2);
}

async function openNotificationInboxModal(tab = 'deal') {
    __nxState.activeNotifTab = tab;
    openNxModal('nxNotificationCenterModal');
    applyRbacVisibilityAcrossUi();
    await loadNotificationsByTab(tab);
}

async function loadNotificationsByTab(tab = 'deal') {
    __nxState.activeNotifTab = tab;
    ['deal', 'terms', 'balance'].forEach(t => {
        const b = document.getElementById('nxNotifTabBtn_' + t);
        if (b) {
            b.style.background = t === tab ? 'var(--nx-primary)' : 'var(--nx-surface-2)';
            b.style.color = t === tab ? '#fff' : 'var(--nx-text)';
        }
    });
    const termsAgreeBar = document.getElementById('nxTermsAgreementBox');
    if (termsAgreeBar) termsAgreeBar.style.display = tab === 'terms' ? 'block' : 'none';

    const listEl = document.getElementById('nxNotificationsInboxList');
    if (!listEl) return;
    try {
        const res = await fetch(nxApiUrl(`/api/mobile/notifications?category=${encodeURIComponent(tab)}&_t=${Date.now()}`), {
            headers: nxAuthHeaders()
        });
        const data = await res.json();
        const rows = (data && data.notifications) || [];
        if (!rows.length) {
            listEl.innerHTML = `<div style="font-size:0.78rem;color:var(--nx-muted);text-align:center;padding:14px;">Chưa có thông báo nào trong mục này.</div>`;
            return;
        }
        listEl.innerHTML = rows.map(n => {
            const tUrl = n.target_url || '/services/mobile/mobile-app.html';
            const clickAction = tUrl.includes('mobile-app.html')
                ? `closeNxModal('nxNotificationCenterModal')`
                : `closeNxModal('nxNotificationCenterModal');openInAppWebGateway('${tUrl}', '${String(n.title || 'Nexora').replace(/'/g, '')}')`;
            return `<div style="padding:11px 12px;border-radius:14px;background:var(--nx-surface-2);border:1.5px solid ${n.is_read ? 'var(--nx-border)' : 'var(--nx-primary)'};margin-bottom:8px;cursor:pointer;" onclick="${clickAction}">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
                    <strong style="font-size:0.82rem;color:var(--nx-primary);">${n.title}</strong>
                    <span style="font-size:0.65rem;color:var(--nx-muted);">${n.created_at || ''}</span>
                </div>
                <div style="font-size:0.76rem;line-height:1.35;">${n.message}</div>
            </div>`;
        }).join('');
    } catch (e) {}
}

async function triggerPushLockscreenDemo(category) {
    if (!__nxState.isAdmin) {
        nxToast('Chức năng phát thông báo kịch bản chỉ dành cho Quản trị viên (Admin)!');
        return;
    }
    const delayCheck = document.getElementById('nxDelayLockscreenToggle');
    const delayMs = delayCheck && delayCheck.checked ? 3000 : 100;
    if (delayMs >= 1000) {
        nxToast('Đã hẹn 3 giây! Hãy bấm nút Nguồn tắt/khóa màn hình điện thoại ngay để xem thông báo bật sáng trên Màn Hình Khóa!');
    }
    setTimeout(async () => {
        try {
            const res = await fetch(nxApiUrl('/api/mobile/notifications'), {
                method: 'POST',
                headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
                body: JSON.stringify({ action: 'push_lockscreen', category })
            });
            const data = await res.json();
            if (res.ok && data.ok) {
                triggerNativeOrWebLockScreenNotification(data.title, data.message, data.target_url);
                await loadNotificationsByTab(category);
                await syncMobileBridge();
            } else {
                nxToast(data.error || 'Từ chối truy cập!');
            }
        } catch (e) {}
    }, delayMs);
}

async function submitAgreeTermsV12() {
    try {
        const res = await fetch(nxApiUrl('/api/mobile/notifications/agree-terms'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({})
        });
        const data = await res.json();
        nxToast(data.message || 'Đã xác nhận đồng ý Điều khoản & Chính sách V18!');
        triggerNativeOrWebLockScreenNotification('[NEXORA SOP-01] Đã Đồng Ý Điều Khoản', data.message);
        await loadNotificationsByTab('terms');
    } catch (e) {}
}

function openCheckin7DaysModal() {
    openNxModal('nxCheckin7DaysModal');
    drawCheckin7DaysCanvas();
}

function drawCheckin7DaysCanvas() {
    const cv = document.getElementById('nxCheckin7DaysCanvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const w = cv.width;
    const h = cv.height;
    ctx.clearRect(0, 0, w, h);
    const streak = (__nxState.isLoggedIn && __nxState.authUser) ? Number(__nxState.authUser.streak_days || 0) : 0;
    const rewards = ['+5K', '+10K', '+15K', '+20K', '+25K', '+30K', '+50K'];

    for (let i = 0; i < 7; i++) {
        const x = 14 + i * 54;
        const y = 22;
        const done = (i + 1) <= streak;
        ctx.fillStyle = done ? '#059669' : '#dcfce7';
        ctx.beginPath();
        ctx.roundRect(x, y, 46, 76, 12);
        ctx.fill();
        ctx.fillStyle = done ? '#ffffff' : '#052e16';
        ctx.font = 'bold 11px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('Ngày ' + (i + 1), x + 23, y + 22);
        ctx.fillStyle = done ? '#fde047' : '#059669';
        ctx.font = 'bold 13px sans-serif';
        ctx.fillText(rewards[i], x + 23, y + 48);
        ctx.fillStyle = done ? '#ffffff' : '#166534';
        ctx.font = 'bold 10px sans-serif';
        ctx.fillText(done ? 'ĐÃ NHẬN' : 'CHỜ MỞ', x + 23, y + 68);
    }
}

async function triggerMobileDailyCheckin() {
    if (!requireMobileLoginForAction('điểm danh chuỗi lửa 7 ngày nhận Xu')) return;
    try {
        const res = await fetch(nxApiUrl('/api/settings/daily-checkin'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({ user_id: __nxState.authUser.id })
        });
        const data = await res.json();
        nxToast(data.message || 'Điểm danh chuỗi lửa thành công!');
        speakBalanceChangeByAiSoundbox(data.message || 'Điểm danh chuỗi lửa thành công');
        await syncMobileBridge();
        drawCheckin7DaysCanvas();
    } catch (e) {
        nxToast('Không thể kết nối API Điểm danh!');
    }
}

async function placeStandardBidOnMobile(auctionId, bidAmount) {
    if (!requireMobileLoginForAction('đặt giá đấu giá ký quỹ 10%')) return;
    try {
        const res = await fetch(nxApiUrl('/api/auctions/bid'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({
                auction_id: auctionId,
                bid_amount: bidAmount,
                user_id: __nxState.authUser.id,
                username: __nxState.authUser.username
            })
        });
        const data = await res.json();
        nxToast(data.message || data.error || 'Đã gửi lệnh đặt giá ký quỹ 10%!');
        await refreshLiveAuctionsList();
        await syncMobileBridge();
    } catch (e) {
        nxToast('Lỗi kết nối Sàn Đấu Giá!');
    }
}

async function claimDutchAuctionOnMobile(auctionId) {
    if (!requireMobileLoginForAction('chốt mua đấu giá ngược')) return;
    try {
        const res = await fetch(nxApiUrl('/api/auctions/dutch-claim'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({
                auction_id: auctionId,
                user_id: __nxState.authUser.id,
                username: __nxState.authUser.username
            })
        });
        const data = await res.json();
        nxToast(data.message || data.error || 'Đã chốt mua phiên Đấu giá ngược!');
        await refreshLiveAuctionsList();
        await syncMobileBridge();
    } catch (e) {
        nxToast('Lỗi kết nối Đấu Giá Ngược!');
    }
}

async function openMobileMarketTrackerModal(productId = 1) {
    openNxModal('nxMarketTrackerModal');
    const box = document.getElementById('nxMarketCandleContent');
    if (box) box.innerHTML = '<div style="font-size:0.8rem;color:var(--nx-muted);">Đang tải dữ liệu biểu đồ nến giá linh kiện VN...</div>';
    try {
        const res = await fetch(nxApiUrl(`/api/market-tracker/overview?product_id=${encodeURIComponent(productId)}&_t=${Date.now()}`));
        const data = await res.json();
        __nxState.marketOverview = data;
        const candles = data.candles || data.history || [];
        const prodName = (data.selected_product && data.selected_product.name) || data.product_name || 'Linh kiện công nghệ VN';
        const curPrice = Number((data.selected_product && data.selected_product.current_price) || data.current_price || 0);
        const targetInp = document.getElementById('nxWatchlistTargetPrice');
        if (targetInp && curPrice > 0) targetInp.value = Math.round(curPrice * 0.92);

        const barsHtml = candles.slice(-10).map(c => {
            const closeP = Number(c.close || c.price || curPrice);
            const openP = Number(c.open || closeP);
            const isUp = closeP >= openP;
            const col = isUp ? '#10b981' : '#ef4444';
            return `<div style="display:flex;justify-content:space-between;font-size:0.74rem;padding:4px 0;border-bottom:1px dashed var(--nx-border);">
                <span>Phiên ${c.date || c.session || 'VN'}</span>
                <strong style="color:${col};">${closeP.toLocaleString('vi-VN')} ₫ (${isUp ? '[TĂNG]' : '[GIẢM]'})</strong>
            </div>`;
        }).join('');

        if (box) {
            box.innerHTML = `
                <div style="font-weight:800;font-size:0.86rem;margin-bottom:4px;">${prodName}</div>
                <div style="font-size:0.8rem;margin-bottom:8px;">Giá thị trường VN hiện tại: <strong style="color:var(--nx-primary);">${curPrice.toLocaleString('vi-VN')} ₫</strong></div>
                <div style="max-height:170px;overflow-y:auto;padding:8px;background:var(--nx-surface-2);border-radius:12px;">${barsHtml || 'Đã đồng bộ dữ liệu 30 phiên.'}</div>
            `;
        }
    } catch (e) {
        if (box) box.innerHTML = '<div style="font-size:0.8rem;color:#ef4444;">Không thể tải dữ liệu biểu đồ nến.</div>';
    }
}

async function submitMobileWatchlistAlert() {
    if (!requireMobileLoginForAction('đặt báo động canh giá linh kiện')) return;
    const targetPrice = Number(document.getElementById('nxWatchlistTargetPrice')?.value || 0);
    try {
        const res = await fetch(nxApiUrl('/api/market-tracker/watchlist'), {
            method: 'POST',
            headers: nxAuthHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({
                user_id: __nxState.authUser.id,
                username: __nxState.authUser.username,
                product_id: 1,
                target_price: targetPrice
            })
        });
        const data = await res.json();
        const msg = data.message || `Đã đặt báo động giảm giá ở mức ${targetPrice.toLocaleString('vi-VN')} ₫!`;
        nxToast(msg);
        triggerNativeOrWebLockScreenNotification('[NEXORA WATCHLIST] Đã Đặt Báo Động Giảm Giá', msg, '/services/market_tracker/price-tracker.html');
    } catch (e) {
        nxToast('Lỗi khi lưu báo động giá!');
    }
}

function handleQuickSearchInput(ev) {
    if (ev && ev.key === 'Enter') {
        const val = (ev.target.value || '').trim();
        if (!val) return;
        handleDecodedQrString(val);
    }
}

document.addEventListener('DOMContentLoaded', async () => {
    ensureV14SpaAndGatewayDom();
    ensureAdaptiveBiometricModalDom();
    ensureReceiveQrCanvasDom();
    ensureBankingCameraOverlayDom();
    ensureTradeInModalDom();
    await syncSystemBrandLogo();
    await detectDeviceSecurityCapabilities();
    renderNexoraCanvasIcons();
    render3DVirtualEmeraldCard();
    drawRealPersonalVietQrCanvas();
    renderWebPortalCatalogGrid();
    initHardwareSensorsListeners();
    await nxApplyTheme(__nxState.themeId, false);
    await nxApplyCvdMode(__nxState.cvdMode, false);
    applyRbacVisibilityAcrossUi();
    resolveGoogleClientIdFromBackend().then(cid => {
        if (cid && window.google && window.google.accounts && window.google.accounts.id) {
            try {
                window.google.accounts.id.initialize({
                    client_id: cid,
                    callback: handleGoogleIdentityCredentialResponse,
                    auto_select: false
                });
            } catch (e) {}
        }
    }).catch(() => {});
    if ('Notification' in window && Notification.permission === 'default') {
        try { Notification.requestPermission(); } catch (e) {}
    }
    if ('serviceWorker' in navigator) {
        try { navigator.serviceWorker.register('/sw.js'); } catch (e) {}
    }
    await syncMobileBridge();
    await refreshLiveAuctionsList();
    const params = new URLSearchParams(window.location.search);
    const payTok = params.get('pay_token') || params.get('qr_token') || '';
    if (payTok) {
        setMobilePayerMode(params.get('mode') === 'behalf' ? 'behalf' : 'self');
        await inspectQrTokenInvoice(payTok);
    }
    if (__nxState.realtimePollTimer) clearInterval(__nxState.realtimePollTimer);
    __nxState.realtimePollTimer = setInterval(syncMobileBridge, 3000);
});
