/* ==========================================================================
   CORE/MAIN.JS - ĐỒNG BỘ HEADER/FOOTER SẪM MÀU, TRẠM HỢP NHẤT MÈO AI & CHAT
   ========================================================================== */

const NV_SEASONAL_THEMES = [
    { key: 'nvidia-emerald', label: '🟢 1. Nvidia Emerald (Công Nghệ)', dark: true },
    { key: 'tet-festival', label: '🧧 2. Tết Nguyên Đán (Hoa Đào & Lì Xì)', dark: true },
    { key: 'christmas-snow', label: '🎄 3. Giáng Sinh (Tuyết Rơi & Quà)', dark: true },
    { key: 'football-cup', label: '⚽ 4. Mùa Bóng Đá (Sân Cỏ & Cúp Vàng)', dark: true },
    { key: 'cyber-halloween', label: '🎃 5. Đêm Hội Cyber Halloween', dark: true },
    { key: 'pure-daylight', label: '☀️ 6. Minimalist Daylight (Nền Sáng)', dark: false }
];

const NV_CATEGORY_DEFAULT_SVG_MAP = {
    gpu: { bg1: '#0f172a', bg2: '#365314', accent: '#76b900', icon: '🎮', title: 'GEFORCE RTX GPU' },
    cpu: { bg1: '#09192b', bg2: '#1d4ed8', accent: '#38bdf8', icon: '⚡', title: 'CORE PROCESSOR' },
    mainboard: { bg1: '#18181b', bg2: '#7f1d1d', accent: '#f43f5e', icon: '🎛️', title: 'MAINBOARD PRO' },
    ram: { bg1: '#1e1b4b', bg2: '#581c87', accent: '#c084fc', icon: '💾', title: 'DDR5 MEMORY' },
    monitor: { bg1: '#042f2e', bg2: '#0f766e', accent: '#2dd4bf', icon: '🖥️', title: 'GAMING MONITOR' },
    psu: { bg1: '#1c1917', bg2: '#78350f', accent: '#facc15', icon: '🔋', title: '80+ GOLD PSU' },
    keyboard: { bg1: '#111827', bg2: '#374151', accent: '#a3e635', icon: '⌨️', title: 'MECH KEYBOARD' },
    mouse: { bg1: '#0f172a', bg2: '#1e3a8a', accent: '#60a5fa', icon: '🖱️', title: 'ESPORTS MOUSE' },
    headphones: { bg1: '#2e1065', bg2: '#4c1d95', accent: '#f472b6', icon: '🎧', title: 'STUDIO AUDIO' },
    speaker: { bg1: '#1f2937', bg2: '#312e81', accent: '#818cf8', icon: '🔊', title: 'HI-FI SPEAKER' },
    fashion: { bg1: '#14532d', bg2: '#064e3b', accent: '#4ade80', icon: '🎒', title: 'TECH BACKPACK' },
    home_living: { bg1: '#27272a', bg2: '#713f12', accent: '#fde047', icon: '💡', title: 'SMART DECOR' },
    health_care: { bg1: '#064e3b', bg2: '#047857', accent: '#34d399', icon: '⌚', title: 'HEALTH & CARE' }
};

let __nvCanvasAnimId = null;
let __nvParticles = [];
let __nvNotifFilterMode = 'all';
let __nvNotificationsCache = [];
let __nvMessengerOpenWindows = [];
let __nvMessengerSessionsCache = [];
let __nvMessengerPollTimer = null;
let __nvSearchDebounceTimer = null;

function formatVND(amount) {
    const num = Number(amount || 0);
    return num.toLocaleString('vi-VN') + ' ₫';
}
window.formatVND = formatVND;

function getAuthUser() {
    try {
        if (localStorage.getItem('nvx_explicit_login') !== '1') {
            localStorage.removeItem('nvidia_user');
            localStorage.removeItem('auth_user');
            return null;
        }
        const raw = localStorage.getItem('nvidia_user') || localStorage.getItem('auth_user');
        if (!raw || raw === 'null' || raw === 'undefined') return null;
        const parsed = JSON.parse(raw);
        if (parsed && (parsed.id || parsed.username || parsed.email)) {
            return parsed;
        }
    } catch (e) {}
    return null;
}
window.getAuthUser = getAuthUser;

function setAuthUser(userObj) {
    if (!userObj) {
        localStorage.removeItem('nvx_explicit_login');
        localStorage.removeItem('nvidia_user');
        localStorage.removeItem('auth_user');
        return;
    }
    localStorage.setItem('nvx_explicit_login', '1');
    localStorage.setItem('nvidia_user', JSON.stringify(userObj));
    localStorage.setItem('auth_user', JSON.stringify(userObj));
    localStorage.setItem('nvx_auth_sync_ts', String(Date.now()));
}
window.setAuthUser = setAuthUser;

async function logoutUser() {
    localStorage.removeItem('nvx_explicit_login');
    localStorage.removeItem('nvidia_user');
    localStorage.removeItem('auth_user');
    sessionStorage.clear();
    localStorage.setItem('nvx_logout_event_ts', String(Date.now()));
    try {
        await fetch('/api/auth/logout', { method: 'POST' });
    } catch (e) {}
    window.location.replace('/services/auth/auth.html');
}
window.logoutUser = logoutUser;

function enforceProtectedRouteGuard() {
    const path = window.location.pathname.toLowerCase();
    const user = getAuthUser();

    if (path.includes('/admin_dispute/admin-center.html')) {
        if (!user || user.role !== 'admin') {
            window.location.replace('/services/auth/auth.html?redirect=admin');
            return false;
        }
    } else if (path.includes('/seller/seller-dashboard.html') || path.includes('/seller/sell.html') || path.includes('/seller/store-customization.html')) {
        if (!user || (user.role !== 'seller' && user.role !== 'admin')) {
            window.location.replace('/services/auth/seller-auth.html');
            return false;
        }
    }
    return true;
}

window.addEventListener('storage', (ev) => {
    if (ev.key === 'nvx_logout_event_ts' || ((ev.key === 'nvidia_user' || ev.key === 'auth_user') && !ev.newValue)) {
        const path = window.location.pathname.toLowerCase();
        if (path.includes('/admin_dispute/') || path.includes('/seller/seller-dashboard') || path.includes('/seller/sell') || path.includes('/settings/')) {
            window.location.replace('/services/auth/auth.html');
        } else {
            window.location.reload();
        }
    } else if (ev.key === 'nvx_auth_sync_ts') {
        window.location.reload();
    }
});

function inferSmartCategoryKey(catKey, itemName = '') {
    const rawCat = String(catKey || '').toLowerCase().trim();
    const nameLow = String(itemName || '').toLowerCase();
    if (nameLow.includes('đồng hồ') || nameLow.includes('watch') || nameLow.includes('massage') || nameLow.includes('sức khỏe') || nameLow.includes('cân')) return 'health_care';
    if (nameLow.includes('bàn phím') || nameLow.includes('keyboard') || nameLow.includes('keycap')) return 'keyboard';
    if (nameLow.includes('chuột') || nameLow.includes('mouse')) return 'mouse';
    if (nameLow.includes('tai nghe') || nameLow.includes('headphone') || nameLow.includes('earbuds')) return 'headphones';
    if (nameLow.includes('loa') || nameLow.includes('speaker') || nameLow.includes('mic')) return 'speaker';
    if (nameLow.includes('balo') || nameLow.includes('túi') || nameLow.includes('áo')) return 'fashion';
    if (nameLow.includes('đèn') || nameLow.includes('bình giữ nhiệt') || nameLow.includes('quạt') || nameLow.includes('decor') || nameLow.includes('ghế')) return 'home_living';
    if (nameLow.includes('màn hình') || nameLow.includes('monitor') || nameLow.includes('oled')) return 'monitor';
    if (nameLow.includes('ram') || nameLow.includes('ssd') || nameLow.includes('ổ cứng') || nameLow.includes('nvme')) return 'ram';
    if (nameLow.includes('mainboard') || nameLow.includes('bo mạch') || nameLow.includes('z790') || nameLow.includes('b760')) return 'mainboard';
    if (nameLow.includes('cpu') || nameLow.includes('vi xử lý') || nameLow.includes('core i') || nameLow.includes('ryzen')) return 'cpu';
    if (nameLow.includes('nguồn') || nameLow.includes('psu') || nameLow.includes('tản nhiệt')) return 'psu';
    if (NV_CATEGORY_DEFAULT_SVG_MAP[rawCat]) return rawCat;
    return 'gpu';
}

function buildCategoryDefaultSvgDataUri(catKey, itemName = '') {
    const resolvedKey = inferSmartCategoryKey(catKey, itemName);
    const cfg = NV_CATEGORY_DEFAULT_SVG_MAP[resolvedKey] || NV_CATEGORY_DEFAULT_SVG_MAP.gpu;
    const shortLabel = String(itemName || cfg.title).slice(0, 24).replace(/[<>&"']/g, '');
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220" width="320" height="220">
        <defs>
            <linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="${cfg.bg1}"/>
                <stop offset="100%" stop-color="${cfg.bg2}"/>
            </linearGradient>
        </defs>
        <rect width="320" height="220" rx="16" fill="url(#g)"/>
        <rect x="8" y="8" width="304" height="204" rx="12" fill="none" stroke="${cfg.accent}" stroke-width="2" stroke-opacity="0.55"/>
        <circle cx="160" cy="84" r="42" fill="${cfg.accent}" fill-opacity="0.16" stroke="${cfg.accent}" stroke-width="1.5"/>
        <text x="160" y="100" font-size="42" text-anchor="middle" font-family="Segoe UI Emoji, Arial">${cfg.icon}</text>
        <text x="160" y="154" font-size="12.5" font-weight="bold" fill="${cfg.accent}" text-anchor="middle" font-family="Arial, sans-serif">${cfg.title}</text>
        <text x="160" y="176" font-size="11.5" fill="#e2e8f0" text-anchor="middle" font-family="Arial, sans-serif">${shortLabel}</text>
        <text x="160" y="198" font-size="9.5" fill="#94a3b8" text-anchor="middle" font-family="Arial, sans-serif">NVIDIA STORE VERIFIED</text>
    </svg>`;
    return 'data:image/svg+xml;utf8,' + encodeURIComponent(svg);
}
window.buildCategoryDefaultSvgDataUri = buildCategoryDefaultSvgDataUri;

function getProductImageUrl(p) {
    if (!p) return buildCategoryDefaultSvgDataUri('gpu', 'Nvidia Product');
    const img = String(p.image_url || p.image || '').trim();
    if (img && img !== 'null' && img !== 'undefined' && img !== '/assets/icons/icon.png' && !img.endsWith('placeholder.png')) {
        return img;
    }
    return buildCategoryDefaultSvgDataUri(p.category || 'gpu', p.name || '');
}
window.getProductImageUrl = getProductImageUrl;

function getCart() {
    try {
        return JSON.parse(localStorage.getItem('nvidia_cart') || '[]');
    } catch (e) {
        return [];
    }
}
window.getCart = getCart;

function saveCart(cartList) {
    const arr = Array.isArray(cartList) ? cartList : [];
    localStorage.setItem('nvidia_cart', JSON.stringify(arr));
    updateCartBadge();
    const u = getAuthUser();
    if (u && u.id) {
        fetch('/api/compare/cart/sync', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: u.id, items: arr })
        }).catch(() => {});
    }
}
window.saveCart = saveCart;

function updateCartBadge() {
    const cart = getCart();
    const total = cart.reduce((s, i) => s + Math.max(1, parseInt(i.quantity || i.qty || 1, 10)), 0);
    document.querySelectorAll('#headerCartCount, .header-cart-badge').forEach(el => {
        el.textContent = String(total);
    });
}
window.updateCartBadge = updateCartBadge;

function addToCartGlobal(product, opts = {}) {
    if (!product) return;
    const cart = getCart();
    const pid = Number(product.id || product.product_id || 1);
    const addQty = Math.max(1, parseInt(opts.quantity || product.quantity || product.qty || 1, 10));
    const existing = cart.find(i => Number(i.id || i.product_id) === pid);
    if (existing) {
        existing.quantity = Math.max(1, parseInt(existing.quantity || existing.qty || 1, 10)) + addQty;
        existing.qty = existing.quantity;
    } else {
        cart.push({
            id: pid,
            product_id: pid,
            name: product.name || ('Sản phẩm #' + pid),
            price: Number(product.price || 0),
            quantity: addQty,
            qty: addQty,
            unit: product.unit || 'Chiếc',
            warranty: product.warranty || '36 tháng',
            category: product.category || 'gpu',
            image_url: product.image_url || '/assets/icons/icon.png'
        });
    }
    saveCart(cart);
    if (!opts.silent) {
        notifyToast(`🛒 Đã thêm x${addQty} "${product.name}" vào Giỏ hàng!`, 'success');
    }
}
window.addToCartGlobal = addToCartGlobal;

function getFavoriteIds() {
    try {
        return JSON.parse(localStorage.getItem('nvidia_favorites') || '[]').map(Number);
    } catch (e) {
        return [];
    }
}
window.getFavoriteIds = getFavoriteIds;

function isProductFavorited(prodId) {
    return getFavoriteIds().includes(Number(prodId));
}
window.isProductFavorited = isProductFavorited;

function toggleFavoriteGlobal(prodId, btnEl) {
    const pid = Number(prodId);
    let favs = getFavoriteIds();
    const exists = favs.includes(pid);
    if (exists) {
        favs = favs.filter(x => x !== pid);
        if (btnEl) btnEl.innerHTML = '🤍';
        notifyToast('Đã bỏ khỏi danh sách Yêu thích', 'info');
    } else {
        favs.push(pid);
        if (btnEl) btnEl.innerHTML = '❤️';
        notifyToast('❤️ Đã lưu vào Yêu thích (Sẽ báo ngay khi giảm giá)!', 'success');
    }
    localStorage.setItem('nvidia_favorites', JSON.stringify(favs));
}
window.toggleFavoriteGlobal = toggleFavoriteGlobal;

function getViewedProductIds() {
    try {
        return JSON.parse(localStorage.getItem('nvidia_viewed_ids') || '[]').map(Number);
    } catch (e) {
        return [];
    }
}
window.getViewedProductIds = getViewedProductIds;

function addViewedProductId(prodId) {
    const pid = Number(prodId);
    if (!pid) return;
    let list = getViewedProductIds().filter(x => x !== pid);
    list.unshift(pid);
    localStorage.setItem('nvidia_viewed_ids', JSON.stringify(list.slice(0, 12)));
}
window.addViewedProductId = addViewedProductId;

function notifyToast(message, type = 'info') {
    let container = document.getElementById('nvGlobalToastContainer');
    if (!container) {
        container = document.createElement('div');
        container.id = 'nvGlobalToastContainer';
        Object.assign(container.style, {
            position: 'fixed',
            top: '68px',
            right: '18px',
            zIndex: '10999',
            display: 'flex',
            flexDirection: 'column',
            gap: '8px',
            maxWidth: '370px'
        });
        document.body.appendChild(container);
    }
    const toast = document.createElement('div');
    toast.className = 'nv-toast-card';
    const borderCol = type === 'success' ? '#76b900' : (type === 'warning' || type === 'error' ? '#f59e0b' : '#38bdf8');
    const iconSym = type === 'success' ? '✅' : (type === 'warning' || type === 'error' ? '⚠️' : '🔔');
    toast.style.borderLeft = `4px solid ${borderCol}`;
    toast.style.border = `1.5px solid ${borderCol}`;
    toast.innerHTML = `
        <span style="font-size:16px;">${iconSym}</span>
        <div class="flex-fill">${message}</div>
    `;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 3400);
}
window.notifyToast = notifyToast;

function applyNvidiaVisualSkin(skinKey) {
    const found = NV_SEASONAL_THEMES.find(t => t.key === skinKey) || NV_SEASONAL_THEMES[0];
    document.documentElement.setAttribute('data-nv-skin', found.key);
    document.documentElement.setAttribute('data-theme', found.dark ? 'dark' : 'light');
    localStorage.setItem('nvx_visual_skin', found.key);
    localStorage.setItem('theme', found.dark ? 'dark' : 'light');
    const sel = document.getElementById('headerThemeSkinSelector');
    if (sel && sel.value !== found.key) sel.value = found.key;
    initSeasonalAnimatedCanvas(found.key);
}
window.applyNvidiaVisualSkin = applyNvidiaVisualSkin;

function toggleTheme() {
    const cur = document.documentElement.getAttribute('data-nv-skin') || 'pure-daylight';
    const nextKey = (cur === 'pure-daylight') ? 'nvidia-emerald' : 'pure-daylight';
    applyNvidiaVisualSkin(nextKey);
}
window.toggleTheme = toggleTheme;

function syncBrowserTabFaviconPng(customIconUrl = '') {
    const iconHref = customIconUrl || localStorage.getItem('nvx_active_brand_icon_url') || '/assets/icons/icon.png';
    if (customIconUrl) {
        localStorage.setItem('nvx_active_brand_icon_url', customIconUrl);
    }
    const head = document.head || document.getElementsByTagName('head')[0];
    if (head) {
        document.querySelectorAll("link[rel*='icon']").forEach(el => el.remove());
        const link1 = document.createElement('link');
        link1.rel = 'icon';
        link1.type = 'image/png';
        link1.href = iconHref;
        head.appendChild(link1);

        const link2 = document.createElement('link');
        link2.rel = 'shortcut icon';
        link2.type = 'image/png';
        link2.href = iconHref;
        head.appendChild(link2);
    }
    const hdrImg = document.getElementById('headerBrandLogoImg');
    if (hdrImg) {
        hdrImg.src = iconHref;
        hdrImg.classList.remove('d-none');
    }
    const nBox = document.getElementById('headerBrandNBox');
    if (nBox) {
        nBox.classList.add('d-none');
    }
}
window.syncBrowserTabFaviconPng = syncBrowserTabFaviconPng;

function toggleWebIconMode() {
    localStorage.setItem('nvx_use_web_icon', '1');
    const freshUrl = `/assets/icons/icon.png?v=${Date.now()}`;
    syncBrowserTabFaviconPng(freshUrl);
    if (typeof notifyToast === 'function') {
        notifyToast('🖼️ Đã đồng bộ Icon Logo PNG (assets/icons/icon.png) trên cả Header và Thanh Tab trình duyệt!', 'info');
    }
}
window.toggleWebIconMode = toggleWebIconMode;

setTimeout(() => syncBrowserTabFaviconPng(), 50);
window.toggleWebIconMode = toggleWebIconMode;

function initSeasonalAnimatedCanvas(skinKey) {
    let canvas = document.getElementById('nvSeasonalCanvas');
    if (!canvas) {
        canvas = document.createElement('canvas');
        canvas.id = 'nvSeasonalCanvas';
        document.body.prepend(canvas);
    }
    const ctx = canvas.getContext('2d');
    const resize = () => {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
    };
    resize();
    if (!window.__nvCanvasResizeBound) {
        window.__nvCanvasResizeBound = true;
        window.addEventListener('resize', resize);
    }

    if (__nvCanvasAnimId) cancelAnimationFrame(__nvCanvasAnimId);

    const count = 30;
    __nvParticles = Array.from({ length: count }, (_, idx) => ({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height,
        r: 7.5 + (idx % 5) * 2.2,
        vx: (Math.random() - 0.35) * 0.65,
        vy: 0.42 + (idx % 4) * 0.22,
        sway: Math.random() * Math.PI * 2,
        swaySpeed: 0.018 + (idx % 3) * 0.007,
        angle: Math.random() * Math.PI * 2,
        vAngle: (Math.random() - 0.5) * 0.022,
        flip: Math.random() * Math.PI * 2,
        vFlip: 0.02 + (idx % 3) * 0.01,
        kind: idx % 3
    }));

    /* 1. Vẽ Hoa Đào / Hoa Mai 5 cánh khuyết tim có nhụy vàng & xoay 3D */
    function draw3DSakuraOrApricotBlossom(p, petalCol, coreCol) {
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.angle);
        ctx.scale(1, Math.max(0.32, Math.abs(Math.cos(p.flip))));
        ctx.fillStyle = petalCol;
        for (let i = 0; i < 5; i++) {
            ctx.save();
            ctx.rotate((i * Math.PI * 2) / 5);
            ctx.beginPath();
            ctx.moveTo(0, 0);
            ctx.bezierCurveTo(-p.r * 0.45, -p.r * 0.35, -p.r * 0.52, -p.r * 0.92, -p.r * 0.12, -p.r * 1.02);
            ctx.lineTo(0, -p.r * 0.82);
            ctx.lineTo(p.r * 0.12, -p.r * 1.02);
            ctx.bezierCurveTo(p.r * 0.52, -p.r * 0.92, p.r * 0.45, -p.r * 0.35, 0, 0);
            ctx.fill();
            ctx.restore();
        }
        ctx.fillStyle = coreCol;
        ctx.beginPath();
        ctx.arc(0, 0, p.r * 0.22, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
    }

    /* 2. Vẽ Chiếc Lá Trà Xanh Non Có Sống Gân Lá Rõ Nét */
    function draw3DVeinedGreenLeaf(p, fillCol, veinCol) {
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.angle);
        ctx.scale(1, Math.max(0.38, Math.abs(Math.sin(p.flip))));
        ctx.fillStyle = fillCol;
        ctx.beginPath();
        ctx.moveTo(0, -p.r * 1.05);
        ctx.quadraticCurveTo(p.r * 0.72, -p.r * 0.1, 0, p.r * 1.05);
        ctx.quadraticCurveTo(-p.r * 0.72, -p.r * 0.1, 0, -p.r * 1.05);
        ctx.fill();

        ctx.strokeStyle = veinCol;
        ctx.lineWidth = 0.85;
        ctx.beginPath();
        ctx.moveTo(0, -p.r * 0.85);
        ctx.lineTo(0, p.r * 0.85);
        ctx.moveTo(0, -p.r * 0.2);
        ctx.lineTo(p.r * 0.32, -p.r * 0.45);
        ctx.moveTo(0, p.r * 0.15);
        ctx.lineTo(-p.r * 0.32, -p.r * 0.1);
        ctx.stroke();
        ctx.restore();
    }

    /* 3. Vẽ Cánh Bướm Đập Cánh Mềm Mại Cho Giao Diện Sáng */
    function drawFlutteringButterfly(p, tick) {
        const wingScale = 0.3 + 0.7 * Math.abs(Math.sin(tick * 7 + p.sway));
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.angle * 0.3);
        ctx.scale(wingScale, 1);

        ctx.fillStyle = 'rgba(56, 189, 248, 0.55)';
        ctx.strokeStyle = 'rgba(2, 132, 199, 0.65)';
        ctx.lineWidth = 0.9;
        [-1, 1].forEach(dir => {
            ctx.beginPath();
            ctx.moveTo(0, 0);
            ctx.bezierCurveTo(dir * p.r * 1.2, -p.r * 0.9, dir * p.r * 1.3, p.r * 0.4, 0, p.r * 0.3);
            ctx.fill();
            ctx.stroke();
        });
        ctx.restore();
    }

    /* 4. Vẽ Tinh Thể Lục Bảo 3D & Mạng Lưới Năng Lượng Cho Nvidia Emerald */
    function draw3DEmeraldCrystal(p) {
        const r = p.r * 0.92;
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.angle * 0.5);

        /* Nửa sáng bên trái tinh thể */
        ctx.fillStyle = 'rgba(163, 230, 53, 0.42)';
        ctx.beginPath();
        ctx.moveTo(0, -r * 1.25);
        ctx.lineTo(-r * 0.68, 0);
        ctx.lineTo(0, r * 1.25);
        ctx.closePath();
        ctx.fill();

        /* Nửa đậm bên phải tinh thể */
        ctx.fillStyle = 'rgba(118, 185, 0, 0.28)';
        ctx.beginPath();
        ctx.moveTo(0, -r * 1.25);
        ctx.lineTo(r * 0.68, 0);
        ctx.lineTo(0, r * 1.25);
        ctx.closePath();
        ctx.fill();

        ctx.strokeStyle = 'rgba(190, 242, 100, 0.65)';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(0, -r * 1.25);
        ctx.lineTo(r * 0.68, 0);
        ctx.lineTo(0, r * 1.25);
        ctx.lineTo(-r * 0.68, 0);
        ctx.closePath();
        ctx.stroke();
        ctx.restore();
    }

    /* 5. Vẽ Bao Lì Xì 3D & Đèn Lồng Lụa Cho Chủ Đề Tết */
    function drawTetLuxuryItem(p, tick) {
        if (p.kind === 0) {
            ctx.save();
            ctx.translate(p.x, p.y);
            ctx.rotate(Math.sin(tick * 2 + p.sway) * 0.18);
            const w = p.r * 1.25, h = p.r * 1.75;
            ctx.fillStyle = 'rgba(220, 38, 38, 0.85)';
            ctx.strokeStyle = '#facc15';
            ctx.lineWidth = 1.4;
            ctx.fillRect(-w * 0.5, -h * 0.5, w, h);
            ctx.strokeRect(-w * 0.5, -h * 0.5, w, h);

            ctx.fillStyle = '#fde047';
            ctx.beginPath();
            ctx.arc(0, -h * 0.08, w * 0.24, 0, Math.PI * 2);
            ctx.fill();
            ctx.restore();
        } else if (p.kind === 1) {
            draw3DSakuraOrApricotBlossom(p, 'rgba(251, 113, 133, 0.82)', '#fef08a');
        } else {
            draw3DSakuraOrApricotBlossom(p, 'rgba(250, 204, 21, 0.82)', '#dc2626');
        }
    }

    /* 6. Vẽ Bông Tuyết Tinh Thể 6 Nhánh Xương Cá & Hộp Quà 3D Cho Giáng Sinh */
    function drawChristmasCrystalOrGift(p) {
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.angle);
        if (p.kind === 0) {
            const s = p.r * 1.2;
            ctx.fillStyle = 'rgba(239, 68, 68, 0.82)';
            ctx.strokeStyle = '#fef08a';
            ctx.lineWidth = 1;
            ctx.fillRect(-s * 0.5, -s * 0.5, s, s);
            ctx.strokeRect(-s * 0.5, -s * 0.5, s, s);
            ctx.fillStyle = '#facc15';
            ctx.fillRect(-s * 0.14, -s * 0.5, s * 0.28, s);
            ctx.fillRect(-s * 0.5, -s * 0.14, s, s * 0.28);
        } else {
            ctx.strokeStyle = 'rgba(224, 242, 254, 0.82)';
            ctx.lineWidth = 1.4;
            const arm = p.r * 0.95;
            for (let i = 0; i < 6; i++) {
                ctx.save();
                ctx.rotate((i * Math.PI) / 3);
                ctx.beginPath();
                ctx.moveTo(0, 0);
                ctx.lineTo(0, -arm);
                ctx.moveTo(0, -arm * 0.55);
                ctx.lineTo(-arm * 0.28, -arm * 0.78);
                ctx.moveTo(0, -arm * 0.55);
                ctx.lineTo(arm * 0.28, -arm * 0.78);
                ctx.stroke();
                ctx.restore();
            }
        }
        ctx.restore();
    }

    /* 7. Vẽ Trái Bóng Đá 3D & Ngôi Sao Vô Địch Cho Mùa Bóng Đá */
    function drawFootball3DOrTrophyStar(p) {
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.angle);
        if (p.kind === 0) {
            ctx.fillStyle = 'rgba(250, 204, 21, 0.85)';
            ctx.strokeStyle = '#fef9c3';
            ctx.lineWidth = 1;
            ctx.beginPath();
            for (let i = 0; i < 5; i++) {
                ctx.lineTo(Math.cos(((18 + i * 72) * Math.PI) / 180) * p.r, -Math.sin(((18 + i * 72) * Math.PI) / 180) * p.r);
                ctx.lineTo(Math.cos(((54 + i * 72) * Math.PI) / 180) * p.r * 0.42, -Math.sin(((54 + i * 72) * Math.PI) / 180) * p.r * 0.42);
            }
            ctx.closePath();
            ctx.fill();
            ctx.stroke();
        } else {
            const rad = p.r * 0.82;
            const bg = ctx.createRadialGradient(-rad * 0.25, -rad * 0.25, 1, 0, 0, rad);
            bg.addColorStop(0, '#ffffff');
            bg.addColorStop(1, '#cbd5e1');
            ctx.fillStyle = bg;
            ctx.strokeStyle = '#15803d';
            ctx.lineWidth = 1.4;
            ctx.beginPath();
            ctx.arc(0, 0, rad, 0, Math.PI * 2);
            ctx.fill();
            ctx.stroke();

            ctx.fillStyle = '#0f172a';
            ctx.beginPath();
            for (let i = 0; i < 5; i++) {
                const a = (i * Math.PI * 2) / 5 - Math.PI / 2;
                const px = Math.cos(a) * rad * 0.42;
                const py = Math.sin(a) * rad * 0.42;
                if (i === 0) ctx.moveTo(px, py);
                else ctx.lineTo(px, py);
            }
            ctx.closePath();
            ctx.fill();
        }
        ctx.restore();
    }

    /* 8. Vẽ Bí Ngô Phát Sáng & Dơi Đêm Vỗ Cánh Cho Cyber Halloween */
    function drawHalloweenPumpkinOrBat(p, tick) {
        ctx.save();
        ctx.translate(p.x, p.y);
        if (p.kind === 0) {
            ctx.rotate(Math.sin(tick * 2 + p.sway) * 0.15);
            const rx = p.r * 0.95, ry = p.r * 0.72;
            ctx.fillStyle = 'rgba(249, 115, 22, 0.85)';
            ctx.strokeStyle = '#7c2d12';
            ctx.lineWidth = 1.1;
            ctx.beginPath();
            ctx.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2);
            ctx.fill();
            ctx.stroke();

            ctx.fillStyle = '#fef08a';
            ctx.beginPath();
            ctx.moveTo(-rx * 0.45, -ry * 0.15);
            ctx.lineTo(-rx * 0.2, -ry * 0.42);
            ctx.lineTo(-rx * 0.1, -ry * 0.15);
            ctx.moveTo(rx * 0.45, -ry * 0.15);
            ctx.lineTo(rx * 0.2, -ry * 0.42);
            ctx.lineTo(rx * 0.1, -ry * 0.15);
            ctx.fill();
        } else {
            const flap = Math.sin(tick * 8 + p.sway) * 0.45;
            ctx.fillStyle = 'rgba(168, 85, 247, 0.65)';
            [-1, 1].forEach(dir => {
                ctx.save();
                ctx.rotate(dir * flap);
                ctx.beginPath();
                ctx.moveTo(0, 0);
                ctx.quadraticCurveTo(dir * p.r * 0.9, -p.r * 0.6, dir * p.r * 1.25, 0);
                ctx.quadraticCurveTo(dir * p.r * 0.6, p.r * 0.3, 0, p.r * 0.15);
                ctx.fill();
                ctx.restore();
            });
        }
        ctx.restore();
    }

    let tick = 0;
    function animateLoop() {
        tick += 0.016;
        const w = canvas.width;
        const h = canvas.height;
        ctx.clearRect(0, 0, w, h);

        /* NẾU LÀ GIAO DIỆN SÁNG (PURE-DAYLIGHT): VẼ TIA NẮNG SỚM & HẠT BOKEH MỀM MẠI */
        if (skinKey === 'pure-daylight') {
            ctx.save();
            for (let i = 0; i < 3; i++) {
                const beamX = w * (0.18 + i * 0.32) + Math.sin(tick * 0.7 + i) * 35;
                const beamGrad = ctx.createLinearGradient(beamX, 0, beamX + 180, h * 0.65);
                beamGrad.addColorStop(0, 'rgba(250, 204, 21, 0.12)');
                beamGrad.addColorStop(0.5, 'rgba(132, 204, 22, 0.06)');
                beamGrad.addColorStop(1, 'rgba(255, 255, 255, 0)');
                ctx.fillStyle = beamGrad;
                ctx.beginPath();
                ctx.moveTo(beamX - 60, 0);
                ctx.lineTo(beamX + 90, 0);
                ctx.lineTo(beamX + 260, h * 0.65);
                ctx.lineTo(beamX + 40, h * 0.65);
                ctx.closePath();
                ctx.fill();
            }
            ctx.restore();
        }

        /* NẾU LÀ NVIDIA EMERALD (TỐI MẶC ĐỊNH): VẼ ĐƯỜNG NỐI CONSTELLATION GIỮA CÁC TINH THỂ */
        if (skinKey === 'nvidia-emerald') {
            ctx.strokeStyle = 'rgba(118, 185, 0, 0.11)';
            ctx.lineWidth = 1;
            for (let i = 0; i < __nvParticles.length; i++) {
                for (let j = i + 1; j < __nvParticles.length; j++) {
                    const dx = __nvParticles[i].x - __nvParticles[j].x;
                    const dy = __nvParticles[i].y - __nvParticles[j].y;
                    if (dx * dx + dy * dy < 16500) {
                        ctx.beginPath();
                        ctx.moveTo(__nvParticles[i].x, __nvParticles[i].y);
                        ctx.lineTo(__nvParticles[j].x, __nvParticles[j].y);
                        ctx.stroke();
                    }
                }
            }
        }

        for (const p of __nvParticles) {
            p.sway += p.swaySpeed;
            p.x += p.vx + Math.sin(p.sway) * 0.38;
            p.y += p.vy;
            p.angle += p.vAngle;
            p.flip += p.vFlip;

            if (p.y > h + 24) {
                p.y = -18;
                p.x = Math.random() * w;
            }
            if (p.x > w + 24) p.x = -18;
            if (p.x < -24) p.x = w + 18;

            if (skinKey === 'pure-daylight') {
                if (p.kind === 0) {
                    draw3DSakuraOrApricotBlossom(p, 'rgba(244, 114, 182, 0.58)', 'rgba(250, 204, 21, 0.85)');
                } else if (p.kind === 1) {
                    draw3DVeinedGreenLeaf(p, 'rgba(101, 163, 13, 0.46)', 'rgba(255, 255, 255, 0.7)');
                } else {
                    drawFlutteringButterfly(p, tick);
                }
            } else if (skinKey === 'tet-festival') {
                drawTetLuxuryItem(p, tick);
            } else if (skinKey === 'christmas-snow') {
                drawChristmasCrystalOrGift(p);
            } else if (skinKey === 'football-cup') {
                drawFootball3DOrTrophyStar(p);
            } else if (skinKey === 'cyber-halloween') {
                drawHalloweenPumpkinOrBat(p, tick);
            } else {
                if (p.kind === 0) {
                    draw3DEmeraldCrystal(p);
                } else if (p.kind === 1) {
                    draw3DVeinedGreenLeaf(p, 'rgba(118, 185, 0, 0.36)', 'rgba(190, 242, 100, 0.65)');
                } else {
                    const fg = ctx.createRadialGradient(p.x, p.y, 0.5, p.x, p.y, p.r);
                    fg.addColorStop(0, 'rgba(190, 242, 100, 0.85)');
                    fg.addColorStop(1, 'rgba(118, 185, 0, 0)');
                    ctx.fillStyle = fg;
                    ctx.beginPath();
                    ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
                    ctx.fill();
                }
            }
        }
        __nvCanvasAnimId = requestAnimationFrame(animateLoop);
    }
    animateLoop();
}

function renderGlobalHeaderAndFooter() {
    const hdrBox = document.getElementById('header-placeholder');
    const ftrBox = document.getElementById('footer-placeholder');
    const user = getAuthUser();
    const cartCount = getCart().reduce((s, i) => s + Math.max(1, parseInt(i.quantity || i.qty || 1, 10)), 0);
    const savedSkin = localStorage.getItem('nvx_visual_skin') || 'pure-daylight';
    const useWebIcon = localStorage.getItem('nvx_use_web_icon') !== '0';

    const isAdmin = Boolean(user && user.role === 'admin');
    /* Ưu tiên hiển thị full_name (Tên hiển thị Gmail/Facebook như "William") thay vì username */
    const displayName = user ? (user.full_name || user.username || 'Thành viên') : '';
    const avatarHtml = (user && user.avatar_url)
        ? `<img src="${user.avatar_url}" alt="" class="rounded-circle me-1" style="width:18px;height:18px;object-fit:cover;border:1px solid #76b900;">`
        : '👤 ';

    const userControlsHtml = user ? `
        <button type="button" id="headerNotifBellBtn" class="btn btn-outline-warning btn-sm py-1 px-2 rounded-pill fw-bold" style="font-size: 11.5px;" onclick="toggleGlobalNotificationDrawer()">
            🔔 <span id="headerNotifCount">3</span>
        </button>
        <span class="badge bg-dark border border-warning text-warning py-1 px-2" style="font-size: 11px;" id="headerUserCoinsBadge">🪙 ${Number(user.coins || 25000).toLocaleString('vi-VN')} Xu</span>
        ${isAdmin ? `<a href="/services/admin_dispute/admin-center.html" class="btn btn-warning text-dark btn-sm py-1 px-2 fw-bold text-nowrap" style="font-size: 11.5px;">🛠️ Quản Trị</a>` : ''}
        <a href="/services/settings/settings.html" class="btn btn-outline-light btn-sm py-1 px-2 fw-semibold text-nowrap d-inline-flex align-items-center" style="font-size: 11.5px;">${avatarHtml}<span>${displayName}</span></a>
        <button type="button" class="btn btn-outline-danger btn-sm py-1 px-2 text-nowrap" style="font-size: 11px;" onclick="logoutUser()">Thoát</button>
    ` : `
        <button type="button" id="headerNotifBellBtn" class="btn btn-outline-warning btn-sm py-1 px-2 rounded-pill fw-bold" style="font-size: 11.5px;" onclick="toggleGlobalNotificationDrawer()">
            🔔 <span id="headerNotifCount">2</span>
        </button>
        <a href="/services/auth/seller-auth.html" class="btn btn-outline-info btn-sm py-1 px-2 fw-bold text-nowrap" style="font-size: 11.5px;">🏪 Kênh Người Bán</a>
        <a href="/services/auth/auth.html?tab=register" class="btn btn-outline-light btn-sm py-1 px-2 fw-bold text-nowrap" style="font-size: 11.5px;">Đăng Ký</a>
        <a href="/services/auth/auth.html" class="btn btn-warning text-dark btn-sm py-1 px-2 fw-bold text-nowrap" style="font-size: 11.5px;">Đăng Nhập</a>
    `;

    if (hdrBox) {
        hdrBox.innerHTML = `
            <header class="nvidia-header-bar">
                <div class="nvidia-header-shell">
                    <div class="nv-header-top-row">
                        <div class="d-flex align-items-center gap-3">
                            <a href="${user && (user.role === 'seller' || user.role === 'admin') ? '/services/seller/seller-dashboard.html' : '/services/auth/seller-auth.html'}" class="nv-hdr-link">🏪 Kênh Người Bán</a>
                            <a href="/services/pc_builder/pc-builder.html" class="nv-hdr-link">🛠️ Build PC</a>
                            <a href="/services/compare/compare.html" class="nv-hdr-link">⚖️ So Sánh &amp; Wishlist</a>
                            <a href="/services/vouchers_deals/vouchers.html" class="nv-hdr-link">🎟️ Kho Voucher</a>
                            <a href="/services/minigame/farm.html" class="text-nvidia fw-bold text-decoration-none text-nowrap">🌱 Nông Trại Cây</a>
                            <a href="/services/minigame/minigame.html" class="text-warning fw-bold text-decoration-none text-nowrap">🎡 Vòng Quay</a>
                        </div>
                        <div class="d-flex align-items-center gap-2">
                            <a href="/services/cart_checkout/bank.html" id="headerBankBalanceBtn" class="btn btn-nvidia btn-sm py-0 px-2 fw-bold nv-bank-qr-nav-link text-nowrap" style="font-size: 11px;">🏦 Bank</a>
                            <a href="/services/order_tracking/tracking.html" class="nv-hdr-link">🚚 Tra Cứu Đơn</a>
                            <a href="/services/legal/terms.html" class="nv-hdr-link">📜 Điều Khoản</a>
                            <select id="headerThemeSkinSelector" class="form-select form-select-sm d-inline-block py-0 px-2 fw-bold"
                                    style="width:auto;height:22px;font-size:11px;background:#1e293b;color:#76b900;border-color:#76b900;"
                                    onchange="applyNvidiaVisualSkin(this.value)">
                                ${NV_SEASONAL_THEMES.map(t => `<option value="${t.key}" ${t.key === savedSkin ? 'selected' : ''}>${t.label}</option>`).join('')}
                            </select>
                            <button type="button" class="btn btn-outline-info btn-sm py-0 px-2 text-nowrap" style="font-size: 10.5px;" onclick="toggleWebIconMode()">🖼️ Icon Web</button>
                            <button type="button" id="headerThemeToggleBtn" class="btn btn-outline-light btn-sm py-0 px-2 fw-bold text-nowrap" style="font-size: 10.5px;" onclick="toggleTheme()">🌓 Sáng/Tối</button>
                        </div>
                    </div>

                    <div class="nv-header-main-row">
                        <a href="/services/home/index.html" class="d-flex align-items-center text-decoration-none">
                            <img id="headerBrandLogoImg" src="/assets/icons/icon.png" alt="Nvidia" class="${useWebIcon ? '' : 'd-none'}">
                            <span id="headerBrandNBox" class="nv-logo-n-box badge bg-nvidia fs-5 me-2 ${useWebIcon ? 'd-none' : ''}">N</span>
                            <div>
                                <div class="fw-bold fs-4 text-nvidia lh-1">Nivida</div>
                                <small style="font-size: 10.5px; color: #cbd5e1 !important;">Công Nghệ &amp; Đời Sống</small>
                            </div>
                        </a>

                        <div class="nv-header-search-col">
                            <form onsubmit="handleGlobalHeaderSearch(event)" class="d-flex">
                                <input type="search" id="globalSearchInput" class="form-control form-control-sm rounded-start-3" placeholder="✨ Tìm kiếm sản phẩm, thương hiệu, linh kiện PC...">
                                <button type="submit" class="btn btn-nvidia btn-sm px-3 rounded-end-3 fw-bold">🔍</button>
                            </form>
                            <div id="nvSmartQuickSuggestRow"></div>
                        </div>

                        <div class="d-flex align-items-center justify-content-end gap-1">
                            ${userControlsHtml}
                            <a href="/services/cart_checkout/cart.html" id="headerCartLinkBtn" class="btn btn-nvidia btn-sm py-1 px-2 fw-bold text-nowrap" style="font-size: 12px;">
                                🛒 <span id="headerCartCount">${cartCount}</span>
                            </a>
                        </div>
                    </div>

                    <div class="nv-header-cat-row">
                        <div class="d-flex align-items-center gap-3">
                            <a href="/services/home/index.html" class="badge bg-nvidia text-decoration-none">Tất cả</a>
                            <a href="/services/home/index.html?category=gpu" class="nv-hdr-link">🔥 Card đồ họa (GPU)</a>
                            <a href="/services/home/index.html?category=cpu" class="nv-hdr-link">Vi xử lý (CPU)</a>
                            <a href="/services/home/index.html?category=mainboard" class="nv-hdr-link">Mainboard</a>
                            <a href="/services/home/index.html?category=ram" class="nv-hdr-link">RAM &amp; SSD</a>
                            <a href="/services/home/index.html?category=keyboard" class="nv-hdr-link">Bàn phím &amp; Chuột</a>
                            <a href="/services/home/index.html?category=headphones" class="nv-hdr-link">Tai nghe</a>
                            <a href="/services/home/index.html?category=home_living" class="nv-hdr-link">Đèn &amp; Gia dụng</a>
                            <a href="/services/home/index.html?category=health_care" class="nv-hdr-link">Đồng hồ &amp; Sức khỏe</a>
                            <a href="/services/home/index.html?category=fashion" class="nv-hdr-link">Balo &amp; Phụ kiện</a>
                        </div>
                        <a href="/services/compare/compare.html" class="text-nvidia fw-bold text-decoration-none text-nowrap">📊 So Sánh &amp; Wishlist</a>
                    </div>
                </div>
            </header>
        `;
    }

    if (ftrBox) {
        ftrBox.innerHTML = `
            <footer class="nvidia-unified-footer">
                <div class="nvidia-header-shell small">
                    <div class="row g-4 align-items-start">
                        <div class="col-md-5">
                            <div class="d-flex align-items-center gap-2 mb-2">
                                <span class="badge bg-nvidia fs-6">N</span>
                                <h6 class="fw-bold text-nvidia m-0">Nivida — Sàn Thương Mại Công Nghệ &amp; Đa Ngành Hàng</h6>
                            </div>
                            <p class="mb-2" style="color: #cbd5e1 !important;">
                                Mua sắm trực tuyến minh bạch 6 tiêu chí, chọn phân loại sản phẩm trực quan, áp dụng trực tiếp Voucher Shop và bảo vệ người mua 100% bởi Quỹ Đảm Bảo Nvidia Escrow.
                            </p>
                            <div class="d-flex flex-wrap gap-2">
                                <span class="badge bg-dark border border-secondary text-light">🛡️ Bảo lãnh Escrow 100%</span>
                                <span class="badge bg-dark border border-secondary text-light">🚚 Giao nhanh NVX 2H</span>
                                <span class="badge bg-dark border border-secondary text-light">🐾 Linh vật Mèo Lỏng AI</span>
                            </div>
                        </div>
                        <div class="col-md-4">
                            <h6 class="fw-bold text-nvidia mb-2">Tiện Ích Mua Sắm &amp; Tài Chính</h6>
                            <div class="d-flex flex-column gap-1">
                                <a href="/services/cart_checkout/bank.html" class="text-info fw-semibold">🏦 Ngân Hàng Số NVIDIA PAY &amp; Quét QR</a>
                                <a href="/services/vouchers_deals/vouchers.html">🎟️ Trung Tâm Săn Siêu Voucher Toàn Sàn</a>
                                <a href="/services/minigame/farm.html">🌱 Nông Trại 7 Giống Cây Voucher &amp; Siêu Xu</a>
                                <a href="/services/order_tracking/tracking.html">🚚 Tra Cứu Mã Vận Đơn NVX &amp; Cam Kết SLA</a>
                            </div>
                        </div>
                        <div class="col-md-3">
                            <h6 class="fw-bold text-nvidia mb-2">Quản Trị &amp; Pháp Lý</h6>
                            <div class="d-flex flex-column gap-1">
                                <a href="/services/admin_dispute/admin-center.html" class="text-warning fw-bold">🤖 Trung Tâm Admin &amp; Đội Bot QA</a>
                                <a href="/services/admin_dispute/arbitration-court.html">⚖️ Cổng Phân Xử &amp; Tòa Án Trọng Tài 3 Bên</a>
                                <a href="/services/legal/terms.html">📜 Điều Khoản Pháp Lý &amp; Quy Chuẩn SOP</a>
                                <a href="/services/settings/settings.html">⚙️ Cài Đặt Bảo Mật OTP / Câu Hỏi</a>
                            </div>
                        </div>
                    </div>
                </div>
            </footer>
        `;
    }
}
window.renderGlobalHeaderAndFooter = renderGlobalHeaderAndFooter;
window.renderGlobalHeaderAndFooter = renderGlobalHeaderAndFooter;

function handleGlobalHeaderSearch(e) {
    if (e && e.preventDefault) e.preventDefault();
    const q = (document.getElementById('globalSearchInput')?.value || '').trim();
    window.location.href = `/services/home/index.html?q=${encodeURIComponent(q)}`;
}
window.handleGlobalHeaderSearch = handleGlobalHeaderSearch;

function renderSmartQuickSuggestStrip(keywords) {
    const searchInput = document.getElementById('globalSearchInput');
    if (!searchInput || !Array.isArray(keywords) || !keywords.length) return;

    const params = new URLSearchParams(window.location.search);
    if (!params.get('q') && document.activeElement !== searchInput) {
        searchInput.placeholder = `✨ Đề xuất thông minh (1p): ${keywords[0]} • ${keywords[1] || ''}`;
    }

    const strip = document.getElementById('nvSmartQuickSuggestRow');
    if (!strip) return;
    strip.innerHTML = `
        <span class="text-nvidia fw-bold me-1">⚡ Gợi ý (1p):</span>
        ${keywords.slice(0, 5).map(kw => `
            <a href="/services/home/index.html?q=${encodeURIComponent(kw)}"
               class="badge text-decoration-none fw-normal px-2 py-0"
               style="font-size:10.5px;">✨ ${kw}</a>
        `).join('')}
    `;
}
window.renderSmartQuickSuggestStrip = renderSmartQuickSuggestStrip;

async function initSmartSearchSuggestionRotator() {
    try {
        const res = await fetch('/api/settings/smart-search-keywords');
        if (!res.ok) return;
        const data = await res.json();
        window.__nvSmartBatches = data.all_batches || [];
        window.__nvSmartIdx = Number(data.active_batch_index || 0);
        const activeList = data.active_keywords || (window.__nvSmartBatches[0] || []);
        renderSmartQuickSuggestStrip(activeList);

        if (window.__nvSmartIntervalId) clearInterval(window.__nvSmartIntervalId);
        if (data.auto_rotate && window.__nvSmartBatches.length > 1) {
            const ms = Math.max(10000, Number(data.interval_seconds || 60) * 1000);
            window.__nvSmartIntervalId = setInterval(() => {
                window.__nvSmartIdx = (window.__nvSmartIdx + 1) % window.__nvSmartBatches.length;
                renderSmartQuickSuggestStrip(window.__nvSmartBatches[window.__nvSmartIdx]);
            }, ms);
        }
    } catch (e) {}
}
window.initSmartSearchSuggestionRotator = initSmartSearchSuggestionRotator;

/* ==========================================================================
   HỘP THÔNG BÁO CHUÔNG (NOTIFICATION DRAWER) GIAO DIỆN KÍNH MỜ XỊN XÒ
   ========================================================================== */

async function toggleGlobalNotificationDrawer() {
    let drawer = document.getElementById('nvGlobalNotifDrawer');
    if (drawer) {
        const isHidden = drawer.classList.contains('d-none');
        if (isHidden) {
            drawer.classList.remove('d-none');
            await loadGlobalNotificationsIntoDrawer();
        } else {
            drawer.classList.add('d-none');
        }
        return;
    }

    drawer = document.createElement('div');
    drawer.id = 'nvGlobalNotifDrawer';
    drawer.innerHTML = `
        <div class="px-3 py-2 d-flex justify-content-between align-items-center border-bottom border-secondary border-opacity-25" style="background: linear-gradient(135deg, #090d16, #1e293b);">
            <div class="d-flex align-items-center gap-2">
                <span style="font-size:16px;">🔔</span>
                <strong class="small text-white">Trung Tâm Thông Báo</strong>
                <span id="nvDrawerUnreadBadge" class="badge rounded-pill bg-nvidia text-dark fw-bold" style="font-size:10px;">Mới</span>
            </div>
            <div class="d-flex align-items-center gap-2">
                <button type="button" class="btn btn-sm text-nvidia p-0 border-0 fw-bold" style="font-size:11px;" onclick="markAllGlobalNotificationsRead()">✓ Đọc tất cả</button>
                <button type="button" class="btn btn-sm text-light p-0 border-0 fs-6" onclick="document.getElementById('nvGlobalNotifDrawer')?.classList.add('d-none')">✕</button>
            </div>
        </div>
        <div class="nv-hub-seg-bar" id="nvNotifFilterPills">
            <button type="button" class="nv-hub-seg-btn active" onclick="switchNotifDrawerTab('all', this)">🌐 Tất cả</button>
            <button type="button" class="nv-hub-seg-btn" onclick="switchNotifDrawerTab('legal', this)">⚖️ Điều khoản</button>
            <button type="button" class="nv-hub-seg-btn" onclick="switchNotifDrawerTab('order', this)">🎁 Đơn &amp; Ưu đãi</button>
        </div>
        <div id="nvGlobalNotifList" class="p-2 flex-fill" style="overflow-y:auto;max-height:380px;"></div>
    `;
    document.body.appendChild(drawer);
    await loadGlobalNotificationsIntoDrawer();
}
window.toggleGlobalNotificationDrawer = toggleGlobalNotificationDrawer;

function switchNotifDrawerTab(mode, btnEl) {
    __nvNotifFilterMode = mode;
    document.querySelectorAll('#nvNotifFilterPills .nv-hub-seg-btn').forEach(b => b.classList.remove('active'));
    if (btnEl) btnEl.classList.add('active');
    renderCategorizedNotificationsList();
}
window.switchNotifDrawerTab = switchNotifDrawerTab;

function markAllGlobalNotificationsRead() {
    localStorage.setItem('nvx_notif_read_ts', String(Date.now()));
    const cntEl = document.getElementById('headerNotifCount');
    if (cntEl) cntEl.textContent = '0';
    const bEl = document.getElementById('nvDrawerUnreadBadge');
    if (bEl) bEl.textContent = 'Đã đọc';
    renderCategorizedNotificationsList(true);
    notifyToast('Đã đánh dấu đọc toàn bộ thông báo!', 'success');
}
window.markAllGlobalNotificationsRead = markAllGlobalNotificationsRead;

async function loadGlobalNotificationsIntoDrawer() {
    const u = getAuthUser();
    const uid = u && u.id ? u.id : 1;
    try {
        const [notifRes, legalRes] = await Promise.all([
            fetch(`/api/compare/notifications?user_id=${uid}`),
            fetch('/api/legal/clauses?audience=all')
        ]);
        const nData = await notifRes.json();
        const rawNotifs = nData.notifications || (Array.isArray(nData) ? nData : []);

        let legalItems = [];
        if (legalRes.ok) {
            const lData = await legalRes.json();
            const clauses = lData.clauses || (Array.isArray(lData) ? lData : []);
            legalItems = clauses.slice(0, 3).map(c => ({
                id: 'leg_' + c.id,
                notif_type: 'legal_update',
                title: `Cập nhật ${c.article_code || 'Điều khoản'} (Phiên bản v${c.version || 1})`,
                message: `${c.title} — ${c.change_note || 'Áp dụng bảo vệ quyền lợi người mua & đối chiếu SOP.'}`,
                created_at: c.effective_date || c.updated_at || 'Mới cập nhật',
                link: '/services/legal/terms.html'
            }));
        }

        const merged = [...rawNotifs, ...legalItems];
        __nvNotificationsCache = merged.length ? merged : [
            {
                id: 'def_1',
                notif_type: 'legal_update',
                title: 'Cập nhật Điều khoản Bảo lãnh Escrow (v2)',
                message: 'Tự động đền bù mã HOATOC50K khi giao trễ SLA và lưu vết chính sách gian hàng.',
                created_at: 'Hôm nay',
                link: '/services/legal/terms.html'
            },
            {
                id: 'def_2',
                notif_type: 'price_drop',
                title: 'Giảm giá sản phẩm trong Wishlist',
                message: 'Card đồ họa RTX 4070 Super vừa giảm thêm 1.500.000đ kèm Freeship NVX!',
                created_at: '10 phút trước',
                link: '/services/compare/compare.html'
            }
        ];

        const cntEl = document.getElementById('headerNotifCount');
        if (cntEl) cntEl.textContent = String(__nvNotificationsCache.length);
        const bEl = document.getElementById('nvDrawerUnreadBadge');
        if (bEl) bEl.textContent = `${__nvNotificationsCache.length} tin`;

        renderCategorizedNotificationsList();
    } catch (e) {}
}

function renderCategorizedNotificationsList(allRead = false) {
    const listEl = document.getElementById('nvGlobalNotifList');
    if (!listEl) return;

    const filtered = __nvNotificationsCache.filter(n => {
        const t = String(n.notif_type || '').toLowerCase();
        const title = String(n.title || '').toLowerCase();
        const isLegal = t.includes('legal') || title.includes('điều khoản') || title.includes('dieu-');
        if (__nvNotifFilterMode === 'legal') return isLegal;
        if (__nvNotifFilterMode === 'order') return !isLegal;
        return true;
    });

    if (!filtered.length) {
        listEl.innerHTML = `<div class="text-center py-4 small" style="color:#94a3b8;">Không có thông báo nào trong mục này.</div>`;
        return;
    }

    listEl.innerHTML = filtered.slice(0, 14).map(n => {
        const t = String(n.notif_type || '').toLowerCase();
        const title = String(n.title || '');
        const isLegal = t.includes('legal') || title.toLowerCase().includes('điều khoản') || title.includes('DIEU-');
        const isPrice = t.includes('price') || title.toLowerCase().includes('giảm giá');
        const iconTxt = isLegal ? '⚖️' : (isPrice ? '📉' : '🎁');
        const iconBg = isLegal ? 'rgba(250, 204, 21, 0.18)' : (isPrice ? 'rgba(244, 63, 94, 0.18)' : 'rgba(118, 185, 0, 0.18)');
        const iconBorder = isLegal ? '#facc15' : (isPrice ? '#f43f5e' : '#76b900');
        const href = n.link || (isLegal ? '/services/legal/terms.html' : (isPrice ? '/services/compare/compare.html' : '/services/vouchers_deals/vouchers.html'));

        return `
            <a href="${href}" class="nv-notif-item-card">
                <div class="rounded-circle d-flex align-items-center justify-content-center flex-shrink-0 mt-1"
                     style="width:36px;height:36px;background:${iconBg};border:1.5px solid ${iconBorder};font-size:16px;">
                    ${iconTxt}
                </div>
                <div class="flex-fill" style="min-width:0;">
                    <div class="d-flex justify-content-between align-items-center">
                        <span class="notif-title text-truncate">${title}</span>
                        ${!allRead ? `<span class="rounded-circle bg-nvidia ms-1 flex-shrink-0" style="width:7px;height:7px;"></span>` : ''}
                    </div>
                    <div class="notif-desc">${n.message || ''}</div>
                    <span class="notif-time">🕒 ${String(n.created_at || 'Vừa xong').slice(0, 16)}</span>
                </div>
            </a>
        `;
    }).join('');
}

/* ==========================================================================
   AUTOCOMPLETE TÌM KIẾM THÔNG MINH TRÊN HEADER
   ========================================================================== */

function setupSmartSearchEngineAutocomplete() {
    const searchInput = document.getElementById('globalSearchInput');
    if (!searchInput || searchInput.dataset.nvAutocompleteBound) return;
    searchInput.dataset.nvAutocompleteBound = '1';
    searchInput.setAttribute('autocomplete', 'off');

    const formEl = searchInput.closest('form') || searchInput.parentElement;
    if (formEl) formEl.style.position = 'relative';

    let drop = document.getElementById('nvSearchAutocompleteDropdown');
    if (!drop && formEl) {
        drop = document.createElement('div');
        drop.id = 'nvSearchAutocompleteDropdown';
        drop.className = 'p-2 shadow-lg d-none';
        Object.assign(drop.style, {
            position: 'absolute',
            top: '38px',
            left: '0',
            right: '0',
            zIndex: '1099',
            maxHeight: '390px',
            overflowY: 'auto',
            background: 'rgba(9, 14, 24, 0.96)',
            color: '#f8fafc',
            border: '2px solid #76b900',
            borderRadius: '14px',
            backdropFilter: 'blur(18px)'
        });
        formEl.appendChild(drop);
    }

    searchInput.addEventListener('input', () => {
        clearTimeout(__nvSearchDebounceTimer);
        const q = searchInput.value.trim();
        __nvSearchDebounceTimer = setTimeout(() => fetchLiveSearchSuggestions(q), 140);
    });

    searchInput.addEventListener('focus', () => {
        fetchLiveSearchSuggestions(searchInput.value.trim());
    });

    document.addEventListener('click', (e) => {
        if (!e.target.closest('#nvSearchAutocompleteDropdown') && e.target !== searchInput) {
            drop?.classList.add('d-none');
        }
    });
}

async function fetchLiveSearchSuggestions(queryText) {
    const drop = document.getElementById('nvSearchAutocompleteDropdown');
    if (!drop) return;
    try {
        const res = await fetch(`/api/home/products?q=${encodeURIComponent(queryText)}&sort_by=popular`);
        if (!res.ok) return;
        const data = await res.json();
        const products = (data.products || []).slice(0, 6);
        drop.classList.remove('d-none');

        if (!products.length) {
            drop.innerHTML = `<div class="p-2 text-center small" style="color:#94a3b8;">Không tìm thấy sản phẩm khớp với "<strong>${queryText}</strong>".</div>`;
            return;
        }

        drop.innerHTML = `
            <div class="d-flex justify-content-between align-items-center px-2 py-1 border-bottom border-secondary border-opacity-25 mb-1" style="font-size:11px;">
                <span class="fw-bold text-nvidia">🔍 ${queryText ? `Kết quả khớp nhanh (${data.count || products.length} SP)` : '🔥 Xu hướng tìm kiếm'}</span>
            </div>
            ${products.map(p => {
                const img = getProductImageUrl(p);
                return `
                    <div class="nv-notif-item-card align-items-center justify-content-between mb-1 py-1">
                        <a href="/services/product/product-detail.html?id=${p.id}" class="d-flex align-items-center gap-2 text-truncate pe-2 text-decoration-none flex-fill" style="color:#f8fafc;">
                            <img src="${img}" style="width:36px;height:36px;object-fit:cover;" class="rounded border flex-shrink-0">
                            <div class="text-truncate">
                                <div class="fw-bold small text-truncate text-white">${p.name}</div>
                                <small style="font-size:10.5px;color:#cbd5e1;">🏪 ${p.store_name || 'Shop Mall'} • <strong class="text-nvidia">${formatVND(p.price)}</strong></small>
                            </div>
                        </a>
                        <button type="button" class="btn btn-nvidia btn-sm py-0 px-2 fw-bold flex-shrink-0" style="font-size:10.5px;" onclick="document.getElementById('nvSearchAutocompleteDropdown')?.classList.add('d-none'); executeGlobalCatSearchBarHunt('Mua 1 ${(p.name || '').slice(0, 22).replace(/'/g, '')} bỏ vào giỏ');">🐾 Mèo Gắp</button>
                    </div>
                `;
            }).join('')}
        `;
    } catch (e) {}
}

/* ==========================================================================
   TRẠM HỢP NHẤT MÈO LỎNG AI & CHAT GIAN HÀNG (1 KHUNG DUY NHẤT PHÂN 3 TAB)
   ========================================================================== */

function initMultiWindowMessengerDock() {
    setupSmartSearchEngineAutocomplete();
    ['nvLiquidCatWidget', 'nvMasterCatActor', 'nvUnifiedCatStation', 'nvCompanionCatAvatar', 'nividaCatControlDock', 'nividaCatOpenBtn'].forEach(id => {
        document.getElementById(id)?.remove();
    });

    if (document.getElementById('nvMessengerLauncherBar')) return;

    const hubMinimized = localStorage.getItem('nvx_unified_hub_minimized') === '1';

    const launcher = document.createElement('div');
    launcher.id = 'nvMessengerLauncherBar';
    Object.assign(launcher.style, {
        position: 'fixed',
        bottom: '14px',
        right: '18px',
        zIndex: '10051',
        display: 'flex',
        alignItems: 'flex-end',
        gap: '10px',
        pointerEvents: 'none'
    });

    launcher.innerHTML = `
        <!-- Khay chứa các cửa sổ Chat Gian Hàng mở song song -->
        <div id="nvMessengerWindowsSlot" style="display:flex;align-items:flex-end;gap:10px;pointer-events:auto;"></div>

        <!-- Khung Hợp Nhất 3 Tab: Mèo Lỏng AI | Chat Gian Hàng | Khiếu Nại -->
        <div style="pointer-events:auto;position:relative;">
            <div id="nvUnifiedHubDock" class="${hubMinimized ? 'd-none' : ''}">
                <!-- Thanh tiêu đề & Điều khiển nhanh Linh vật Mèo Lỏng -->
                <div class="px-3 py-2 d-flex justify-content-between align-items-center border-bottom border-secondary border-opacity-25" style="background:linear-gradient(135deg,#090d16,#1e293b);">
                    <div class="d-flex align-items-center gap-1">
                        <span style="font-size:15px;">🐱</span>
                        <strong class="small text-nvidia">Trạm Mèo Lỏng AI &amp; Chat Sàn</strong>
                    </div>
                    <div class="d-flex align-items-center gap-1">
                        <button type="button" class="cat-action-chip py-0 px-2" title="Làm mờ khung để nhìn xuyên thấu" onclick="document.getElementById('nvUnifiedHubDock')?.classList.toggle('hub-translucent')">👁️ Mờ</button>
                        <button type="button" class="btn btn-sm text-light p-0 px-1 border-0 fw-bold" title="Thu gọn trạm" onclick="toggleUnifiedHubDock(false)">✕</button>
                    </div>
                </div>

                <!-- Thanh chuyển 3 Tab: 1. Mèo Lỏng AI | 2. Chat Gian Hàng | 3. Khiếu Nại -->
                <div class="nv-hub-seg-bar">
                    <button type="button" id="msgHubTabBtn_cat" class="nv-hub-seg-btn active" onclick="switchMessengerPopupTab('cat')">🐾 1. Mèo Lỏng AI</button>
                    <button type="button" id="msgHubTabBtn_chat" class="nv-hub-seg-btn" onclick="switchMessengerPopupTab('chat')">💬 2. Chat Shop (<span id="nvMessengerActiveCount">3</span>)</button>
                    <button type="button" id="msgHubTabBtn_report" class="nv-hub-seg-btn" onclick="switchMessengerPopupTab('report')">🚨 3. Khiếu Nại</button>
                </div>

                <!-- TAB 1: ĐIỀU KHIỂN LINH VẬT MÈO LỎNG GỐC (5 GIỐNG MÈO, LEO TRẦN, SĂN HÀNG) -->
                <div id="msgHubPane_cat" class="p-3 small">
                    <div class="d-flex flex-wrap justify-content-between align-items-center gap-1 mb-2 pb-2 border-bottom border-secondary border-opacity-25">
                        <span class="text-warning fw-bold" style="font-size:11px;">🎨 Đổi Giống &amp; Di Chuyển:</span>
                        <div class="d-flex flex-wrap gap-1">
                            <button type="button" class="cat-action-chip" onclick="window.__nividaCatInstance?.switchCatBreed()">🎨 Đổi Mèo (5 Giống)</button>
                            <button type="button" class="cat-action-chip" onclick="window.__nividaCatInstance?.goToCeilingWalk()">🐾 Leo Trần</button>
                            <button type="button" class="cat-action-chip" onclick="window.__nividaCatInstance?.goToRandom2DTarget()">🚀 Đi Khắp Màn</button>
                        </div>
                    </div>

                    <div class="d-flex flex-wrap gap-1 mb-2">
                        <button type="button" class="cat-action-chip" onclick="executeGlobalCatSearchBarHunt('Cho ăn cá')">🐟 Ăn cá</button>
                        <button type="button" class="cat-action-chip" onclick="executeGlobalCatSearchBarHunt('Uống trà sữa boba')">🧋 Trà sữa</button>
                        <button type="button" class="cat-action-chip" onclick="executeGlobalCatSearchBarHunt('Lộn vòng backflip')">🤸 Nhào lộn</button>
                        <button type="button" class="cat-action-chip" onclick="executeGlobalCatSearchBarHunt('Nằm ổ bánh mì')">🍞 Bánh mì</button>
                        <button type="button" class="cat-action-chip" onclick="executeGlobalCatSearchBarHunt('Tan chảy sploot')">🫠 Tan chảy</button>
                        <button type="button" class="cat-action-chip" onclick="executeGlobalCatSearchBarHunt('Nhảy múa')">🎵 Nhảy múa</button>
                    </div>

                    <div class="d-flex flex-wrap gap-1 mb-2">
                        <button type="button" class="cat-action-chip" style="border-color:#76b900;color:#a3e635;" onclick="executeGlobalCatSearchBarHunt('Mua 2 card RTX 4070 bỏ vào giỏ')">🛒 Săn 2 RTX 4070</button>
                        <button type="button" class="cat-action-chip" style="border-color:#38bdf8;color:#7dd3fc;" onclick="executeGlobalCatSearchBarHunt('Lấy 3 bàn phím cơ bỏ vào giỏ')">⌨️ Săn 3 Phím Cơ</button>
                        <button type="button" class="cat-action-chip" style="border-color:#facc15;color:#fde047;" onclick="executeGlobalCatSearchBarHunt('Tìm màn hình bỏ vào giỏ')">🖥️ Săn Màn Hình</button>
                        <button type="button" class="cat-action-chip" onclick="executeGlobalCatSearchBarHunt('Đổi giao diện tối')">🌙 Nền Tối</button>
                        <button type="button" class="cat-action-chip" onclick="executeGlobalCatSearchBarHunt('Đổi giao diện sáng')">☀️ Nền Sáng</button>
                    </div>

                    <form id="nividaCatCmdForm" onsubmit="submitUnifiedCatCommand(event)" class="d-flex gap-1 mt-2">
                        <input type="text" id="nividaCatCmdInput" class="form-control form-control-sm" style="background:rgba(15,23,42,0.92);color:#fff;border-color:#76b900;font-size:12px;" placeholder="💬 Gõ lệnh cho Mèo (VD: mua 2 tai nghe, ăn cá)..." required>
                        <button type="submit" class="btn btn-nvidia btn-sm px-3 fw-bold">Gửi</button>
                    </form>
                </div>

                <!-- TAB 2: DANH SÁCH CHAT GIAN HÀNG ĐA CỬA SỔ -->
                <div id="msgHubPane_chat" class="p-2 d-none">
                    <div class="small px-1 mb-2" style="font-size:11px;color:#cbd5e1;">Chọn gian hàng để mở cửa sổ chat trực tuyến:</div>
                    <div id="nvMessengerContactList" class="d-flex flex-column gap-1" style="max-height:240px;overflow-y:auto;"></div>
                </div>

                <!-- TAB 3: GỬI KHIẾU NẠI NHANH & MỞ TÒA ÁN PHÂN XỬ 3 BÊN -->
                <div id="msgHubPane_report" class="p-3 d-none">
                    <form onsubmit="submitQuickDisputeOrBugFromChat(event)" class="small">
                        <div class="mb-2">
                            <label class="fw-bold mb-1 text-light">Phân loại yêu cầu *</label>
                            <select id="chatReportTypeSelect" class="form-select form-select-sm" style="background:#0f172a;color:#fff;border-color:#475569;">
                                <option value="dispute">⚖️ Khiếu nại Đơn hàng / Bảo vệ Escrow</option>
                                <option value="sla">🚚 Báo trễ hẹn SLA (Nhận Voucher HOATOC50K)</option>
                                <option value="bug">🛠️ Báo lỗi hiển thị / Kỹ thuật</option>
                            </select>
                        </div>
                        <div class="row g-2 mb-2">
                            <div class="col-5">
                                <label class="fw-bold mb-1 text-light">Mã đơn #</label>
                                <input type="number" id="chatReportOrderId" class="form-control form-control-sm" style="background:#0f172a;color:#fff;border-color:#475569;" value="1" min="1">
                            </div>
                            <div class="col-7">
                                <label class="fw-bold mb-1 text-light">Gian hàng</label>
                                <input type="text" id="chatReportTarget" class="form-control form-control-sm" style="background:#0f172a;color:#fff;border-color:#475569;" value="ASUS ROG Official Mall">
                            </div>
                        </div>
                        <div class="mb-2">
                            <label class="fw-bold mb-1 text-light">Nội dung chi tiết *</label>
                            <textarea id="chatReportDesc" class="form-control form-control-sm" style="background:#0f172a;color:#fff;border-color:#475569;" rows="2" placeholder="Mô tả vấn đề cần hỗ trợ..." required></textarea>
                        </div>
                        <div class="d-flex gap-2">
                            <button type="submit" class="btn btn-warning text-dark btn-sm flex-fill fw-bold rounded-pill">🚀 Gửi Ngay</button>
                            <a href="/services/admin_dispute/arbitration-court.html" class="btn btn-outline-info btn-sm rounded-pill fw-bold">⚖️ Tòa Án 3 Bên</a>
                        </div>
                    </form>
                    <div id="chatReportResultMsg" class="small mt-2 d-none"></div>
                </div>
            </div>

            <!-- Nút Pill Hợp Nhất Duy Nhất Ở Góc Dưới Phải -->
            <button type="button" id="nvUnifiedHubToggleBtn"
                    class="btn btn-nvidia rounded-pill shadow-lg px-3 py-2 fw-bold d-flex align-items-center gap-2"
                    style="border:2px solid #ffffff;font-size:12.5px;box-shadow:0 10px 28px rgba(0,0,0,0.6);"
                    onclick="toggleUnifiedHubDock()">
                <span>🐾 Mèo AI &amp; 💬 Chat Gian Hàng</span>
                <span class="badge rounded-pill bg-warning text-dark">Mở</span>
            </button>
        </div>
    `;
    document.body.appendChild(launcher);

    loadMessengerContactsList();
    if (!__nvMessengerPollTimer) {
        __nvMessengerPollTimer = setInterval(refreshAllOpenMessengerWindows, 3800);
    }
}
window.initMultiWindowMessengerDock = initMultiWindowMessengerDock;

function toggleUnifiedHubDock(forceState = null) {
    const dock = document.getElementById('nvUnifiedHubDock');
    if (!dock) return;
    const willShow = forceState !== null ? forceState : dock.classList.contains('d-none');
    dock.classList.toggle('d-none', !willShow);
    localStorage.setItem('nvx_unified_hub_minimized', willShow ? '0' : '1');
    if (willShow) {
        loadMessengerContactsList();
    }
}
window.toggleUnifiedHubDock = toggleUnifiedHubDock;
window.toggleMessengerContactListPopup = () => toggleUnifiedHubDock();
window.closeUnifiedPopupAndRestoreDock = () => toggleUnifiedHubDock(false);

function openMessengerWithTab(tabKey) {
    toggleUnifiedHubDock(true);
    switchMessengerPopupTab(tabKey);
}
window.openMessengerWithTab = openMessengerWithTab;

function switchMessengerPopupTab(tabKey) {
    ['cat', 'chat', 'report'].forEach(k => {
        document.getElementById('msgHubPane_' + k)?.classList.toggle('d-none', k !== tabKey);
        document.getElementById('msgHubTabBtn_' + k)?.classList.toggle('active', k === tabKey);
    });
    if (tabKey === 'chat') loadMessengerContactsList();
    if (tabKey === 'cat') setTimeout(() => document.getElementById('nividaCatCmdInput')?.focus(), 50);
}
window.switchMessengerPopupTab = switchMessengerPopupTab;

function submitUnifiedCatCommand(e) {
    if (e && e.preventDefault) e.preventDefault();
    const inp = document.getElementById('nividaCatCmdInput');
    const msg = (inp ? inp.value : '').trim();
    if (!msg) return;
    inp.value = '';
    executeGlobalCatSearchBarHunt(msg);
}
window.submitUnifiedCatCommand = submitUnifiedCatCommand;

async function loadMessengerContactsList() {
    const u = getAuthUser();
    try {
        const res = await fetch(`/api/admin-dispute/store-chat/sessions?seller_id=${(u && u.id) || 1}&role=admin`);
        const data = await res.json();
        let list = Array.isArray(data) ? data : (data.sessions || []);
        if (!list.length) {
            list = [
                { id: 1, buyer_id: 101, buyer_name: 'Nguyễn Văn Khách (VIP)', seller_id: 1, seller_store_name: 'ASUS ROG Official Mall', chat_mode: 'ai' },
                { id: 2, buyer_id: 102, buyer_name: 'Trần Minh Quân (Build PC)', seller_id: 2, seller_store_name: 'MSI Gaming Flagship', chat_mode: 'human' },
                { id: 3, buyer_id: 103, buyer_name: 'Lê Hoàng Hải (Săn Deal)', seller_id: 3, seller_store_name: 'Logitech G Official', chat_mode: 'ai' }
            ];
        }
        __nvMessengerSessionsCache = list;
        const cntEl = document.getElementById('nvMessengerActiveCount');
        if (cntEl) cntEl.textContent = String(list.length);

        const box = document.getElementById('nvMessengerContactList');
        if (!box) return;
        box.innerHTML = list.map(s => `
            <div class="nv-chat-contact-item" onclick="openMessengerChatWindow(${s.id}, '${(s.buyer_name || 'Khách hàng').replace(/'/g, '')}', '${(s.seller_store_name || 'Gian hàng').replace(/'/g, '')}', '${s.chat_mode || 'ai'}')">
                <div class="text-truncate pe-2">
                    <div class="fw-bold small text-truncate text-white">🟢 ${s.buyer_name || 'Khách hàng'}</div>
                    <small style="font-size:10.5px;color:#cbd5e1;">🏪 ${s.seller_store_name || 'Shop Mall'}</small>
                </div>
                <span class="badge ${s.chat_mode === 'human' ? 'bg-warning text-dark' : 'bg-info text-dark'}" style="font-size:10px;">
                    ${s.chat_mode === 'human' ? '👤 Người thật' : '🤖 AI'}
                </span>
            </div>
        `).join('');
    } catch (e) {}
}
window.loadMessengerContactsList = loadMessengerContactsList;

async function openMessengerChatWindow(sessionId, buyerName = 'Khách hàng', storeName = 'Shop', chatMode = 'ai') {
    const sid = Number(sessionId || 1);
    const existing = __nvMessengerOpenWindows.find(w => w.sessionId === sid);
    if (existing) {
        existing.minimized = false;
        renderMessengerWindowsDock();
        fetchSingleMessengerWindowHistory(sid);
        return;
    }
    if (__nvMessengerOpenWindows.length >= 2) {
        __nvMessengerOpenWindows.shift();
    }
    __nvMessengerOpenWindows.push({
        sessionId: sid,
        buyerName: buyerName,
        storeName: storeName,
        chatMode: chatMode,
        minimized: false
    });
    renderMessengerWindowsDock();
    await fetchSingleMessengerWindowHistory(sid);
}
window.openMessengerChatWindow = openMessengerChatWindow;

function closeMessengerChatWindow(sessionId) {
    __nvMessengerOpenWindows = __nvMessengerOpenWindows.filter(w => w.sessionId !== Number(sessionId));
    renderMessengerWindowsDock();
}
window.closeMessengerChatWindow = closeMessengerChatWindow;

function toggleMinimizeMessengerWindow(sessionId) {
    const w = __nvMessengerOpenWindows.find(x => x.sessionId === Number(sessionId));
    if (w) {
        w.minimized = !w.minimized;
        renderMessengerWindowsDock();
        if (!w.minimized) fetchSingleMessengerWindowHistory(w.sessionId);
    }
}
window.toggleMinimizeMessengerWindow = toggleMinimizeMessengerWindow;

function renderMessengerWindowsDock() {
    const slot = document.getElementById('nvMessengerWindowsSlot');
    if (!slot) return;
    slot.innerHTML = __nvMessengerOpenWindows.map(w => {
        const initials = String(w.buyerName || 'KH').trim().slice(0, 2).toUpperCase();
        if (w.minimized) {
            return `
                <div class="position-relative" style="cursor:pointer;" title="${w.buyerName}" onclick="toggleMinimizeMessengerWindow(${w.sessionId})">
                    <div class="rounded-circle shadow-lg d-flex align-items-center justify-content-center fw-bold text-white"
                         style="width:46px;height:46px;background:linear-gradient(135deg,#0f172a,#15803d);border:2px solid #76b900;font-size:13px;">
                        ${initials}
                    </div>
                    <span class="position-absolute bottom-0 start-0 p-1 bg-success border border-light rounded-circle"></span>
                    <button type="button" class="position-absolute top-0 end-0 badge rounded-pill bg-danger border-0 p-1"
                            style="font-size:8px;line-height:1;"
                            onclick="event.stopPropagation(); closeMessengerChatWindow(${w.sessionId})">✕</button>
                </div>
            `;
        }
        return `
            <div class="shadow-lg d-flex flex-column"
                 style="width:300px;height:370px;background:rgba(9,14,24,0.95);color:#f8fafc;border:1.5px solid rgba(118,185,0,0.7);border-radius:18px;overflow:hidden;box-shadow:0 18px 42px rgba(0,0,0,0.6);backdrop-filter:blur(18px);">
                <div class="px-3 py-2 d-flex justify-content-between align-items-center" style="background:linear-gradient(135deg,#090d16,#1e293b);color:#fff;border-bottom:1px solid rgba(118,185,0,0.4);">
                    <div class="d-flex align-items-center gap-2 text-truncate pe-1" style="cursor:pointer;" onclick="toggleMinimizeMessengerWindow(${w.sessionId})">
                        <div class="rounded-circle d-flex align-items-center justify-content-center fw-bold text-dark flex-shrink-0"
                             style="width:28px;height:28px;background:#76b900;font-size:11px;">${initials}</div>
                        <div class="text-truncate">
                            <div class="fw-bold small text-truncate lh-1 mb-1 text-white">${w.buyerName}</div>
                            <small style="font-size:10px;color:#a3e635;">● ${w.storeName}</small>
                        </div>
                    </div>
                    <div class="d-flex align-items-center gap-1">
                        <button type="button" id="msgModeBtn_${w.sessionId}" class="badge rounded-pill border-0 ${w.chatMode === 'human' ? 'bg-warning text-dark' : 'bg-info text-dark'}" style="font-size:10px;cursor:pointer;" onclick="switchMessengerWindowMode(${w.sessionId})">
                            ${w.chatMode === 'human' ? '👤 Người' : '🤖 AI'}
                        </button>
                        <button type="button" class="btn btn-sm py-0 px-1 text-light border-0" onclick="toggleMinimizeMessengerWindow(${w.sessionId})">—</button>
                        <button type="button" class="btn btn-sm py-0 px-1 text-secondary border-0" onclick="closeMessengerChatWindow(${w.sessionId})">✕</button>
                    </div>
                </div>
                <div id="msgHistoryBox_${w.sessionId}" class="flex-fill p-2 small" style="overflow-y:auto;"></div>
                <div class="px-2 py-1 border-top border-secondary border-opacity-25 d-flex gap-1" style="overflow-x:auto;white-space:nowrap;scrollbar-width:none;background:rgba(15,23,42,0.5);">
                    <span class="cat-action-chip py-0 px-2" style="font-size:10px;" onclick="quickSendMessengerText(${w.sessionId}, 'Shop xác nhận đơn của bạn đã đóng gói kèm ảnh minh chứng nhé!')">📦 Đã đóng gói</span>
                    <span class="cat-action-chip py-0 px-2" style="font-size:10px;" onclick="quickSendMessengerText(${w.sessionId}, 'Sản phẩm bảo hành chính hãng 36 tháng 1 đổi 1 ạ!')">🛡️ Bảo hành 36T</span>
                </div>
                <form onsubmit="submitMessengerWindowSend(event, ${w.sessionId})" class="p-2 border-top border-secondary border-opacity-25 d-flex align-items-center gap-1">
                    <input type="text" id="msgInput_${w.sessionId}" class="form-control form-control-sm rounded-pill px-3" style="background:#0f172a;color:#fff;border-color:#475569;" placeholder="Nhắn tin..." required>
                    <button type="submit" class="btn btn-nvidia btn-sm rounded-circle d-flex align-items-center justify-content-center flex-shrink-0" style="width:32px;height:32px;padding:0;">➤</button>
                </form>
            </div>
        `;
    }).join('');
}

async function fetchSingleMessengerWindowHistory(sessionId) {
    const box = document.getElementById(`msgHistoryBox_${sessionId}`);
    if (!box) return;
    try {
        const res = await fetch(`/api/admin-dispute/store-chat/session/${sessionId}`);
        if (!res.ok) return;
        const data = await res.json();
        const msgs = data.messages || [];
        if (data.session) {
            const w = __nvMessengerOpenWindows.find(x => x.sessionId === Number(sessionId));
            if (w) w.chatMode = data.session.chat_mode || w.chatMode;
            const mBtn = document.getElementById(`msgModeBtn_${sessionId}`);
            if (mBtn && w) {
                mBtn.className = `badge rounded-pill border-0 ${w.chatMode === 'human' ? 'bg-warning text-dark' : 'bg-info text-dark'}`;
                mBtn.textContent = w.chatMode === 'human' ? '👤 Người' : '🤖 AI';
            }
        }
        if (!msgs.length) {
            box.innerHTML = `<div class="small text-center py-3" style="color:#94a3b8;">Bắt đầu trò chuyện trực tuyến ngay!</div>`;
            return;
        }
        box.innerHTML = msgs.map(m => {
            const isBuyer = m.sender_role === 'buyer';
            return `
                <div class="mb-2 d-flex flex-column ${isBuyer ? 'align-items-start' : 'align-items-end'}">
                    <small style="font-size:9.5px;color:#94a3b8;">${m.sender_name || (isBuyer ? 'Khách' : 'Shop')}</small>
                    <div class="px-2 py-1 rounded-3 text-white" style="max-width:88%;font-size:12px;background:${isBuyer ? 'rgba(51,65,85,0.75)' : 'rgba(118,185,0,0.28)'};border:1px solid ${isBuyer ? '#64748b' : '#76b900'};">
                        ${m.message}
                    </div>
                </div>
            `;
        }).join('');
        box.scrollTop = box.scrollHeight;
    } catch (e) {}
}

function refreshAllOpenMessengerWindows() {
    __nvMessengerOpenWindows.forEach(w => {
        if (!w.minimized) fetchSingleMessengerWindowHistory(w.sessionId);
    });
}

async function switchMessengerWindowMode(sessionId) {
    const w = __nvMessengerOpenWindows.find(x => x.sessionId === Number(sessionId));
    if (!w) return;
    const nextMode = w.chatMode === 'human' ? 'ai' : 'human';
    w.chatMode = nextMode;
    try {
        await fetch(`/api/admin-dispute/store-chat/session/${sessionId}/mode`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ chat_mode: nextMode })
        });
        fetchSingleMessengerWindowHistory(sessionId);
    } catch (e) {}
}
window.switchMessengerWindowMode = switchMessengerWindowMode;

async function quickSendMessengerText(sessionId, textVal) {
    const inp = document.getElementById(`msgInput_${sessionId}`);
    if (inp) {
        inp.value = textVal;
        await submitMessengerWindowSend(null, sessionId);
    }
}
window.quickSendMessengerText = quickSendMessengerText;

async function submitMessengerWindowSend(e, sessionId) {
    if (e && e.preventDefault) e.preventDefault();
    const inp = document.getElementById(`msgInput_${sessionId}`);
    if (!inp) return;
    const msg = inp.value.trim();
    if (!msg) return;
    inp.value = '';

    const u = getAuthUser();
    const isSellerOrAdmin = u && (u.role === 'seller' || u.role === 'admin');
    try {
        if (isSellerOrAdmin) {
            await fetch('/api/admin-dispute/store-chat/seller-reply', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: sessionId,
                    seller_name: u.company_name || u.store_name || u.full_name || 'Chủ Shop',
                    message: msg
                })
            });
        } else {
            await fetch('/api/admin-dispute/store-chat/send', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: sessionId,
                    buyer_id: (u && u.id) || 1,
                    buyer_name: (u && (u.full_name || u.username)) || 'Khách hàng',
                    seller_id: 1,
                    message: msg
                })
            });
        }
        await fetchSingleMessengerWindowHistory(sessionId);
    } catch (err) {}
}
window.submitMessengerWindowSend = submitMessengerWindowSend;

async function submitQuickDisputeOrBugFromChat(e) {
    if (e && e.preventDefault) e.preventDefault();
    const u = getAuthUser();
    const rType = document.getElementById('chatReportTypeSelect')?.value || 'dispute';
    const ordId = Number(document.getElementById('chatReportOrderId')?.value || 1);
    const targetName = document.getElementById('chatReportTarget')?.value.trim() || 'Gian hàng';
    const desc = document.getElementById('chatReportDesc')?.value.trim() || '';
    const msgBox = document.getElementById('chatReportResultMsg');

    try {
        if (rType === 'bug') {
            recordTesterTelemetryEvent('USER_BUG_REPORT', targetName, 'ERR-USER-REPORT', window.location.pathname, desc);
            if (msgBox) {
                msgBox.className = 'small mt-2 p-2 rounded border border-info text-info fw-bold';
                msgBox.textContent = 'Đã ghi nhận báo cáo kỹ thuật vào bảng Telemetry!';
                msgBox.classList.remove('d-none');
            }
            notifyToast('Đã gửi báo cáo sự cố kỹ thuật!', 'info');
        } else {
            if (rType === 'sla') {
                await fetch(`/api/tracking/lookup?order_code=${ordId}&action=simulate_late_sla`);
            }
            const res = await fetch('/api/admin-dispute/disputes', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    order_id: ordId,
                    buyer_name: (u && (u.full_name || u.username)) || 'Khách hàng',
                    seller_name: targetName,
                    reason: desc,
                    description: desc
                })
            });
            const data = await res.json();
            if (msgBox) {
                msgBox.className = 'small mt-2 p-2 rounded border border-success text-nvidia fw-bold';
                msgBox.innerHTML = `${data.message || 'Đã gửi khiếu nại!'}<br><small class="text-light">${data.ai_suggestion || ''}</small>`;
                msgBox.classList.remove('d-none');
            }
            notifyToast(data.message || 'Đã gửi khiếu nại lên Trọng tài AI!', 'success');
        }
        document.getElementById('chatReportDesc').value = '';
    } catch (err) {}
}
window.submitQuickDisputeOrBugFromChat = submitQuickDisputeOrBugFromChat;

function recordTesterTelemetryEvent(actionType, targetEl, errCode = 'OK-200', srcHint = '', detail = '') {
    try {
        const u = getAuthUser();
        const userName = u ? `${u.username || u.full_name} (${u.role || 'buyer'})` : 'Khách';
        fetch('/api/settings/telemetry', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_name: userName,
                page_path: window.location.pathname + window.location.search,
                action_type: actionType,
                target_element: targetEl,
                error_code: errCode,
                source_file_hint: srcHint,
                detail: detail
            })
        }).catch(() => {});
    } catch (e) {}
}
window.recordTesterTelemetryEvent = recordTesterTelemetryEvent;

function executeGlobalCatSearchBarHunt(rawCommand = '') {
    if (window.__nividaCatInstance && typeof window.__nividaCatInstance.sendCommandToCat === 'function') {
        window.__nividaCatInstance.sendCommandToCat(rawCommand || 'Mua 1 RTX 4070 bỏ vào giỏ');
        return;
    }
    ensureCatWidgetScriptLoaded();
    setTimeout(() => {
        if (window.__nividaCatInstance && typeof window.__nividaCatInstance.sendCommandToCat === 'function') {
            window.__nividaCatInstance.sendCommandToCat(rawCommand || 'Mua 1 RTX 4070 bỏ vào giỏ');
        }
    }, 350);
}
window.executeGlobalCatSearchBarHunt = executeGlobalCatSearchBarHunt;
window.triggerAiCatCatchVisibleProduct = executeGlobalCatSearchBarHunt;

function ensureCatWidgetScriptLoaded() {
    if (window.__nividaCatInstance) return;
    const existing = document.querySelector('script[src*="cat_widget.js"]');
    if (existing) return;
    const s = document.createElement('script');
    s.src = '/core/cat_widget.js?v=' + Date.now();
    document.body.appendChild(s);
}

function initNvidiaPlatformBootstrap() {
    /* Xóa hẳn chế độ giả lập điện thoại nếu từng lưu trong sessionStorage */
    sessionStorage.removeItem('nvx_mobile_app_mode');
    document.body.classList.remove('mobile-app-sim-active');

    if (localStorage.getItem('nvx_default_light_v61') !== '1') {
        localStorage.setItem('nvx_default_light_v61', '1');
        localStorage.setItem('nvx_visual_skin', 'pure-daylight');
        localStorage.setItem('theme', 'light');
    }

    if (!enforceProtectedRouteGuard()) return;
    renderGlobalHeaderAndFooter();
    const savedSkin = localStorage.getItem('nvx_visual_skin') || 'pure-daylight';
    applyNvidiaVisualSkin(savedSkin);
    initSmartSearchSuggestionRotator();
    initMultiWindowMessengerDock();
    ensureCatWidgetScriptLoaded();

    document.querySelectorAll('img').forEach(img => {
        if (!img.dataset.nvFallbackBound) {
            img.dataset.nvFallbackBound = '1';
            img.addEventListener('error', function() {
                if (!this.src.startsWith('data:image/svg+xml')) {
                    this.src = buildCategoryDefaultSvgDataUri('gpu', this.alt || 'Nvidia Store');
                }
            });
        }
    });

    const bankBtn = document.getElementById('headerBankBalanceBtn');
    if (bankBtn) bankBtn.innerHTML = '🏦 Bank';

    const u = getAuthUser();
    if (u && u.id) {
        fetch(`/api/settings/bank-wallet?user_id=${u.id}`)
            .then(r => r.json())
            .then(d => {
                if (d && d.coins !== undefined) {
                    const cEl = document.getElementById('headerUserCoinsBadge');
                    if (cEl) cEl.textContent = `🪙 ${Number(d.coins).toLocaleString('vi-VN')} Xu`;
                }
            })
            .catch(() => {});
    }

    if (!window.__nvTelemetryAttached) {
        window.__nvTelemetryAttached = true;
        document.addEventListener('click', (e) => {
            const btn = e.target.closest('button, a.btn, [onclick]');
            if (!btn) return;
            const label = (btn.textContent || btn.getAttribute('title') || btn.id || 'Button').trim().slice(0, 48);
            const idHint = btn.id ? `#${btn.id}` : (btn.getAttribute('onclick') || btn.getAttribute('href') || '');
            recordTesterTelemetryEvent('CLICK', `${label} (${idHint})`, 'OK-200', window.location.pathname, 'Thao tác người dùng');
        });
    }
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initNvidiaPlatformBootstrap);
} else {
    initNvidiaPlatformBootstrap();
}
