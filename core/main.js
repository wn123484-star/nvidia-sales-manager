/* ==========================================================================
   CORE/MAIN.JS - HỆ THỐNG DỰNG HEADER/FOOTER, GIỎ HÀNG, NỀN ĐỘNG & TELEMETRY
   ========================================================================== */

const NV_SEASONAL_THEMES = [
    { key: 'nvidia-emerald', label: '🟢 1. Nvidia Emerald (Công Nghệ)', dark: true },
    { key: 'tet-festival', label: '🧧 2. Tết Nguyên Đán (Hoa Đào & Lì Xì)', dark: true },
    { key: 'christmas-snow', label: '🎄 3. Giáng Sinh (Tuyết Rơi & Quà)', dark: true },
    { key: 'football-cup', label: '⚽ 4. Mùa Bóng Đá (Sân Cỏ & Cúp Vàng)', dark: true },
    { key: 'cyber-halloween', label: '🎃 5. Đêm Hội Cyber Halloween', dark: true },
    { key: 'pure-daylight', label: '☀️ 6. Minimalist Daylight (Nền Sáng)', dark: false }
];

function formatVND(amount) {
    const num = Number(amount || 0);
    return num.toLocaleString('vi-VN') + ' ₫';
}
window.formatVND = formatVND;

function getAuthUser() {
    try {
        const raw = localStorage.getItem('nvidia_user') || localStorage.getItem('auth_user');
        if (raw) return JSON.parse(raw);
    } catch (e) {}
    return { id: 13, username: 'quantri', full_name: 'Quản Trị Viên Nvidia', role: 'admin', coins: 25000 };
}
window.getAuthUser = getAuthUser;

function setAuthUser(userObj) {
    if (!userObj) return;
    localStorage.setItem('nvidia_user', JSON.stringify(userObj));
    localStorage.setItem('auth_user', JSON.stringify(userObj));
}
window.setAuthUser = setAuthUser;

function logoutUser() {
    localStorage.removeItem('nvidia_user');
    localStorage.removeItem('auth_user');
    fetch('/api/auth/logout', { method: 'POST' }).catch(() => {});
    window.location.href = '/services/auth/auth.html';
}
window.logoutUser = logoutUser;

function getProductImageUrl(p) {
    if (!p) return '/assets/icons/icon.png';
    const img = p.image_url || p.image || '';
    if (img && img !== 'null') return img;
    return '/assets/icons/icon.png';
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
    const addQty = Math.max(1, parseInt(product.quantity || product.qty || 1, 10));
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
        notifyToast(`🛒 Đã thêm "${product.name}" vào Giỏ hàng!`, 'success');
    }
    if (typeof renderFloatingCompareBar === 'function') renderFloatingCompareBar();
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
    if (typeof renderFloatingCompareBar === 'function') renderFloatingCompareBar();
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
            top: '76px',
            right: '20px',
            zIndex: '10999',
            display: 'flex',
            flexDirection: 'column',
            gap: '8px',
            maxWidth: '360px'
        });
        document.body.appendChild(container);
    }
    const toast = document.createElement('div');
    const borderCol = type === 'success' ? '#76b900' : (type === 'warning' || type === 'error' ? '#f59e0b' : '#38bdf8');
    Object.assign(toast.style, {
        background: 'rgba(11, 15, 25, 0.94)',
        color: '#f8fafc',
        borderLeft: `4px solid ${borderCol}`,
        border: `1px solid ${borderCol}`,
        borderRadius: '10px',
        padding: '10px 14px',
        fontSize: '12.5px',
        fontWeight: '600',
        boxShadow: '0 10px 25px rgba(0,0,0,0.45)',
        backdropFilter: 'blur(10px)'
    });
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 3400);
}
window.notifyToast = notifyToast;

/* ==========================================================================
   HỆ THỐNG CHỦ ĐỀ & VẼ VẬT PHẨM CHUYỂN ĐỘNG TRÊN CANVAS (TẾT, NOEL, BÓNG ĐÁ...)
   ========================================================================== */

let __nvCanvasAnimId = null;
let __nvParticles = [];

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
    const cur = document.documentElement.getAttribute('data-nv-skin') || 'nvidia-emerald';
    if (cur === 'pure-daylight') {
        applyNvidiaVisualSkin('nvidia-emerald');
    } else {
        applyNvidiaVisualSkin('pure-daylight');
    }
}
window.toggleTheme = toggleTheme;

function toggleWebIconMode() {
    const imgEl = document.getElementById('headerBrandLogoImg');
    const nBox = document.getElementById('headerBrandNBox');
    if (!imgEl || !nBox) return;
    const hideImg = !imgEl.classList.contains('d-none');
    imgEl.classList.toggle('d-none', hideImg);
    nBox.classList.toggle('d-none', !hideImg);
    localStorage.setItem('nvx_use_web_icon', hideImg ? '0' : '1');
}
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
    if (skinKey === 'pure-daylight') {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        return;
    }

    const count = 26;
    __nvParticles = Array.from({ length: count }, (_, idx) => ({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height,
        r: 7 + Math.random() * 9,
        vx: (Math.random() - 0.5) * 0.8,
        vy: 0.55 + Math.random() * 1.1,
        angle: Math.random() * Math.PI * 2,
        vAngle: (Math.random() - 0.5) * 0.025,
        kind: idx % 3
    }));

    function drawTetBlossomOrEnvelope(p) {
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.angle);
        if (p.kind === 0) {
            /* Vẽ Bao Lì Xì Đỏ Viền Vàng bằng Code */
            ctx.fillStyle = '#dc2626';
            ctx.strokeStyle = '#facc15';
            ctx.lineWidth = 1.5;
            ctx.fillRect(-7, -10, 14, 20);
            ctx.strokeRect(-7, -10, 14, 20);
            ctx.fillStyle = '#facc15';
            ctx.beginPath();
            ctx.arc(0, -2, 3, 0, Math.PI * 2);
            ctx.fill();
        } else {
            /* Vẽ Hoa Đào Hồng / Hoa Mai Vàng 5 cánh */
            ctx.fillStyle = p.kind === 1 ? '#fb7185' : '#facc15';
            for (let i = 0; i < 5; i++) {
                ctx.beginPath();
                ctx.rotate((Math.PI * 2) / 5);
                ctx.arc(0, -p.r * 0.55, p.r * 0.36, 0, Math.PI * 2);
                ctx.fill();
            }
            ctx.fillStyle = '#fef08a';
            ctx.beginPath();
            ctx.arc(0, 0, 2.2, 0, Math.PI * 2);
            ctx.fill();
        }
        ctx.restore();
    }

    function drawChristmasSnowOrGift(p) {
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.angle);
        if (p.kind === 0) {
            /* Vẽ Hộp Quà Giáng Sinh Nơ Vàng */
            ctx.fillStyle = '#ef4444';
            ctx.fillRect(-7, -7, 14, 14);
            ctx.fillStyle = '#facc15';
            ctx.fillRect(-2, -7, 4, 14);
            ctx.fillRect(-7, -2, 14, 4);
        } else {
            /* Vẽ Bông Tuyết Pha Lê 6 Nhánh */
            ctx.strokeStyle = 'rgba(224, 242, 254, 0.85)';
            ctx.lineWidth = 1.6;
            for (let i = 0; i < 6; i++) {
                ctx.rotate(Math.PI / 3);
                ctx.beginPath();
                ctx.moveTo(0, 0);
                ctx.lineTo(0, -p.r * 0.8);
                ctx.stroke();
            }
        }
        ctx.restore();
    }

    function drawFootballOrStar(p) {
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.angle);
        if (p.kind === 0) {
            /* Vẽ Ngôi Sao Cúp Vô Địch Vàng */
            ctx.fillStyle = '#facc15';
            ctx.beginPath();
            for (let i = 0; i < 5; i++) {
                ctx.lineTo(Math.cos((18 + i * 72) * Math.PI / 180) * p.r * 0.85, -Math.sin((18 + i * 72) * Math.PI / 180) * p.r * 0.85);
                ctx.lineTo(Math.cos((54 + i * 72) * Math.PI / 180) * p.r * 0.38, -Math.sin((54 + i * 72) * Math.PI / 180) * p.r * 0.38);
            }
            ctx.closePath();
            ctx.fill();
        } else {
            /* Vẽ Trái Bóng Đá Xoay */
            const rad = p.r * 0.75;
            ctx.fillStyle = '#f8fafc';
            ctx.strokeStyle = '#16a34a';
            ctx.lineWidth = 1.5;
            ctx.beginPath();
            ctx.arc(0, 0, rad, 0, Math.PI * 2);
            ctx.fill();
            ctx.stroke();
            ctx.fillStyle = '#0f172a';
            ctx.beginPath();
            ctx.arc(0, 0, rad * 0.42, 0, Math.PI * 2);
            ctx.fill();
        }
        ctx.restore();
    }

    function drawHalloweenOrEmerald(p, isHalloween) {
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.angle);
        if (isHalloween) {
            /* Vẽ Bí Ngô Phát Sáng */
            ctx.fillStyle = 'rgba(249, 115, 22, 0.78)';
            ctx.beginPath();
            ctx.ellipse(0, 0, p.r * 0.8, p.r * 0.62, 0, 0, Math.PI * 2);
            ctx.fill();
            ctx.fillStyle = '#fef08a';
            ctx.fillRect(-3, -2, 2, 2);
            ctx.fillRect(1, -2, 2, 2);
        } else {
            /* Vẽ Hạt Lục Giác AI Nvidia */
            ctx.strokeStyle = 'rgba(118, 185, 0, 0.36)';
            ctx.fillStyle = 'rgba(118, 185, 0, 0.14)';
            ctx.lineWidth = 1.2;
            ctx.beginPath();
            for (let i = 0; i < 6; i++) {
                const a = (Math.PI / 3) * i;
                const px = Math.cos(a) * p.r * 0.65;
                const py = Math.sin(a) * p.r * 0.65;
                if (i === 0) ctx.moveTo(px, py);
                else ctx.lineTo(px, py);
            }
            ctx.closePath();
            ctx.fill();
            ctx.stroke();
        }
        ctx.restore();
    }

    function animateLoop() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        for (const p of __nvParticles) {
            p.x += p.vx;
            p.y += p.vy;
            p.angle += p.vAngle;
            if (p.y > canvas.height + 20) {
                p.y = -15;
                p.x = Math.random() * canvas.width;
            }
            if (p.x > canvas.width + 20) p.x = -15;
            if (p.x < -20) p.x = canvas.width + 15;

            if (skinKey === 'tet-festival') drawTetBlossomOrEnvelope(p);
            else if (skinKey === 'christmas-snow') drawChristmasSnowOrGift(p);
            else if (skinKey === 'football-cup') drawFootballOrStar(p);
            else if (skinKey === 'cyber-halloween') drawHalloweenOrEmerald(p, true);
            else drawHalloweenOrEmerald(p, false);
        }
        __nvCanvasAnimId = requestAnimationFrame(animateLoop);
    }
    animateLoop();
}

/* ==========================================================================
   DỰNG THANH HEADER CỐ ĐỊNH NHỎ GỌN & FOOTER TOÀN SÀN (KHÔNG BAO GIỜ MẤT)
   ========================================================================== */

function renderGlobalHeaderAndFooter() {
    const hdrBox = document.getElementById('header-placeholder');
    const ftrBox = document.getElementById('footer-placeholder');
    const user = getAuthUser();
    const cartCount = getCart().reduce((s, i) => s + Math.max(1, parseInt(i.quantity || i.qty || 1, 10)), 0);
    const savedSkin = localStorage.getItem('nvx_visual_skin') || 'nvidia-emerald';
    const useWebIcon = localStorage.getItem('nvx_use_web_icon') !== '0';

    if (hdrBox && !hdrBox.dataset.nvHeaderRendered) {
        hdrBox.dataset.nvHeaderRendered = '1';
        hdrBox.innerHTML = `
            <header class="nvidia-header-bar">
                <div class="container">
                    <!-- Dòng 1: Menu điều hướng nhanh + Ngân hàng + Chọn Chủ đề lễ hội -->
                    <div class="d-flex flex-wrap justify-content-between align-items-center py-1 border-bottom border-secondary border-opacity-25" style="font-size: 11.5px;">
                        <div class="d-flex flex-wrap align-items-center gap-2">
                            <a href="/services/seller/seller-dashboard.html" class="text-light text-decoration-none">🏪 Kênh Người Bán</a>
                            <a href="/services/pc_builder/pc-builder.html" class="text-light text-decoration-none">🛠️ Build PC</a>
                            <a href="/services/compare/compare.html" class="text-light text-decoration-none">⚖️ So Sánh &amp; Wishlist</a>
                            <a href="/services/vouchers_deals/vouchers.html" class="text-light text-decoration-none">🎟️ Kho Voucher</a>
                            <a href="/services/minigame/farm.html" class="text-nvidia fw-bold text-decoration-none">🌱 Nông Trại Voucher</a>
                            <a href="/services/minigame/minigame.html" class="text-warning fw-bold text-decoration-none">🎡 Vòng Quay</a>
                        </div>
                        <div class="d-flex flex-wrap align-items-center gap-1">
                            <a href="/services/cart_checkout/bank.html" id="headerBankBalanceBtn" class="btn btn-nvidia btn-sm py-0 px-2 fw-bold nv-bank-qr-nav-link" style="font-size: 11px;">🏦 NVIDIA PAY</a>
                            <a href="/services/order_tracking/tracking.html" class="text-light text-decoration-none px-1">🚚 Tra Cứu Đơn</a>
                            <a href="/services/legal/terms.html" class="text-light text-decoration-none px-1">📜 Điều Khoản</a>
                            <select id="headerThemeSkinSelector" class="form-select form-select-sm d-inline-block py-0 px-2 fw-bold"
                                    style="width:auto;height:22px;font-size:11px;background:#1e293b;color:#76b900;border-color:#76b900;"
                                    onchange="applyNvidiaVisualSkin(this.value)">
                                ${NV_SEASONAL_THEMES.map(t => `<option value="${t.key}" ${t.key === savedSkin ? 'selected' : ''}>${t.label}</option>`).join('')}
                            </select>
                            <button type="button" class="btn btn-outline-info btn-sm py-0 px-2" style="font-size: 10.5px;" onclick="toggleWebIconMode()">🖼️ Icon Web</button>
                            <button type="button" class="btn btn-outline-light btn-sm py-0 px-2" style="font-size: 10.5px;" onclick="toggleTheme()">🌓 Sáng/Tối</button>
                        </div>
                    </div>

                    <!-- Dòng 2: Logo + Thanh tìm kiếm dài & 1 hàng gợi ý thông minh + Tài khoản / Giỏ hàng -->
                    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 py-1">
                        <a href="/services/home/index.html" class="d-flex align-items-center text-decoration-none me-2">
                            <img id="headerBrandLogoImg" src="/assets/icons/icon.png" alt="Nvidia" class="${useWebIcon ? '' : 'd-none'}">
                            <span id="headerBrandNBox" class="nv-logo-n-box badge bg-nvidia fs-5 me-2 ${useWebIcon ? 'd-none' : ''}">N</span>
                            <div>
                                <div class="fw-bold fs-5 text-nvidia lh-1">Nivida</div>
                                <small class="text-secondary" style="font-size: 10px;">Công Nghệ &amp; Đời Sống</small>
                            </div>
                        </a>

                        <div class="flex-fill" style="max-width: 720px;">
                            <form onsubmit="handleGlobalHeaderSearch(event)" class="d-flex">
                                <input type="search" id="globalSearchInput" class="form-control form-control-sm rounded-start-3" placeholder="✨ Tìm kiếm sản phẩm, thương hiệu, linh kiện PC...">
                                <button type="submit" class="btn btn-nvidia btn-sm px-3 rounded-end-3 fw-bold">🔍</button>
                            </form>
                            <div id="nvSmartQuickSuggestRow"></div>
                        </div>

                        <div class="d-flex align-items-center gap-1">
                            <button type="button" id="headerNotifBellBtn" class="btn btn-outline-warning btn-sm py-0 px-2 rounded-pill fw-bold" style="font-size: 11.5px;" onclick="toggleGlobalNotificationDrawer(this)">
                                🔔 <span id="headerNotifCount">3</span>
                            </button>
                            <span class="badge bg-dark border border-warning text-warning py-1 px-2" style="font-size: 11px;" id="headerUserCoinsBadge">🪙 ${Number(user.coins || 25000).toLocaleString('vi-VN')} Xu</span>
                            <a href="/services/admin_dispute/admin-center.html" class="btn btn-warning text-dark btn-sm py-0 px-2 fw-bold" style="font-size: 11.5px;">🛠️ Quản Trị</a>
                            <a href="/services/settings/settings.html" class="btn btn-outline-light btn-sm py-0 px-2" style="font-size: 11.5px;">👤 ${user.username || 'quantri'}</a>
                            <button type="button" class="btn btn-outline-danger btn-sm py-0 px-2" style="font-size: 11px;" onclick="logoutUser()">Thoát</button>
                            <a href="/services/cart_checkout/cart.html" class="btn btn-nvidia btn-sm py-0 px-2 fw-bold" style="font-size: 12px;">
                                🛒 <span id="headerCartCount">${cartCount}</span>
                            </a>
                        </div>
                    </div>

                    <!-- Dòng 3: Thanh danh mục ngành hàng gọn trên 1 hàng -->
                    <div class="d-flex flex-wrap justify-content-between align-items-center pt-1 border-top border-secondary border-opacity-25" style="font-size: 11.5px;">
                        <div class="d-flex flex-wrap gap-2">
                            <a href="/services/home/index.html" class="badge bg-nvidia text-decoration-none">Tất cả</a>
                            <a href="/services/home/index.html?category=gpu" class="text-light text-decoration-none">🔥 Card đồ họa (GPU)</a>
                            <a href="/services/home/index.html?category=cpu" class="text-light text-decoration-none">Vi xử lý (CPU)</a>
                            <a href="/services/home/index.html?category=mainboard" class="text-light text-decoration-none">Mainboard</a>
                            <a href="/services/home/index.html?category=ram" class="text-light text-decoration-none">RAM &amp; SSD</a>
                            <a href="/services/home/index.html?category=keyboard" class="text-light text-decoration-none">Bàn phím &amp; Chuột</a>
                            <a href="/services/home/index.html?category=headphones" class="text-light text-decoration-none">Tai nghe</a>
                            <a href="/services/home/index.html?category=home_living" class="text-light text-decoration-none">Đèn &amp; Gia dụng</a>
                            <a href="/services/home/index.html?category=fashion" class="text-light text-decoration-none">Balo &amp; Phụ kiện</a>
                        </div>
                        <a href="/services/compare/compare.html" class="text-nvidia fw-bold text-decoration-none">📊 So Sánh &amp; Wishlist</a>
                    </div>
                </div>
            </header>
        `;
    }

    if (ftrBox && !ftrBox.dataset.nvFooterRendered) {
        ftrBox.dataset.nvFooterRendered = '1';
        ftrBox.innerHTML = `
            <footer class="nv-adaptive-card mt-5 py-4 border-top">
                <div class="container small">
                    <div class="row g-3">
                        <div class="col-md-5">
                            <h6 class="fw-bold text-nvidia">⚡ Nivida - Sàn Thương Mại Công Nghệ &amp; Đa Ngành Hàng</h6>
                            <p class="text-muted mb-1">Mua sắm trực tuyến minh bạch 6 tiêu chí, áp dụng trực tiếp Xu và Mã giảm giá khi thanh toán, bảo vệ người mua 100% bởi Quỹ Nvidia Escrow.</p>
                        </div>
                        <div class="col-md-4">
                            <h6 class="fw-bold">Tiện Ích Mua Sắm &amp; Tài Chính</h6>
                            <div class="d-flex flex-column gap-1">
                                <a href="/services/cart_checkout/bank.html" class="text-decoration-none text-info">🏦 Ngân Hàng Số NVIDIA PAY &amp; Nạp Tiền Tự Do</a>
                                <a href="/services/minigame/farm.html" class="text-decoration-none text-muted">🌱 Nông Trại Cây Voucher (Vốn 0 Xu)</a>
                                <a href="/services/order_tracking/tracking.html" class="text-decoration-none text-muted">🚚 Tra Cứu Mã Vận Đơn NVX &amp; Cam Kết SLA</a>
                            </div>
                        </div>
                        <div class="col-md-3">
                            <h6 class="fw-bold">Quản Trị &amp; Pháp Lý</h6>
                            <div class="d-flex flex-column gap-1">
                                <a href="/services/admin_dispute/admin-center.html" class="text-decoration-none text-warning fw-bold">🤖 Trung Tâm Admin &amp; Đội Bot QA</a>
                                <a href="/services/legal/terms.html" class="text-decoration-none text-muted">📜 Điều Khoản Pháp Lý &amp; 10 SOP</a>
                                <a href="/services/settings/settings.html" class="text-decoration-none text-muted">⚙️ Cài Đặt Bảo Mật OTP / Câu Hỏi</a>
                            </div>
                        </div>
                    </div>
                </div>
            </footer>
        `;
    }
}
window.renderGlobalHeaderAndFooter = renderGlobalHeaderAndFooter;

function handleGlobalHeaderSearch(e) {
    if (e && e.preventDefault) e.preventDefault();
    const q = (document.getElementById('globalSearchInput')?.value || '').trim();
    window.location.href = `/services/home/index.html?q=${encodeURIComponent(q)}`;
}
window.handleGlobalHeaderSearch = handleGlobalHeaderSearch;

/* ==========================================================================
   GỢI Ý TÌM KIẾM THÔNG MINH (TỰ ĐỔI SAU MỖI 1 PHÚT) & HỘP CHUÔNG THÔNG BÁO
   ========================================================================== */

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
               class="badge bg-dark border border-secondary text-light text-decoration-none fw-normal px-2 py-0"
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

async function toggleGlobalNotificationDrawer() {
    let drawer = document.getElementById('nvGlobalNotifDrawer');
    if (drawer) {
        drawer.classList.toggle('d-none');
        if (!drawer.classList.contains('d-none')) await loadGlobalNotificationsIntoDrawer();
        return;
    }
    drawer = document.createElement('div');
    drawer.id = 'nvGlobalNotifDrawer';
    drawer.className = 'nv-adaptive-card p-3 shadow-lg';
    Object.assign(drawer.style, {
        position: 'fixed',
        top: '68px',
        right: '24px',
        width: '360px',
        maxWidth: '94vw',
        maxHeight: '420px',
        overflowY: 'auto',
        zIndex: '1090',
        border: '2px solid #76b900'
    });
    drawer.innerHTML = `
        <div class="d-flex justify-content-between align-items-center border-bottom pb-2 mb-2">
            <strong class="small text-nvidia">🔔 Hộp Thư Thông Báo &amp; Cảnh Báo Sàn</strong>
            <button type="button" class="btn btn-sm btn-outline-secondary py-0 px-2" onclick="document.getElementById('nvGlobalNotifDrawer')?.classList.add('d-none')">Đóng</button>
        </div>
        <div id="nvGlobalNotifList" class="small">Đang tải thông báo...</div>
    `;
    document.body.appendChild(drawer);
    await loadGlobalNotificationsIntoDrawer();
}
window.toggleGlobalNotificationDrawer = toggleGlobalNotificationDrawer;

async function loadGlobalNotificationsIntoDrawer() {
    const listEl = document.getElementById('nvGlobalNotifList');
    if (!listEl) return;
    const u = getAuthUser();
    try {
        const res = await fetch(`/api/compare/notifications?user_id=${u.id || 13}`);
        const data = await res.json();
        const notifs = data.notifications || (Array.isArray(data) ? data : []);
        const cntEl = document.getElementById('headerNotifCount');
        if (cntEl) cntEl.textContent = String(notifs.length);
        if (!notifs.length) {
            listEl.innerHTML = `<div class="text-muted py-3 text-center">Hiện chưa có thông báo mới nào.</div>`;
            return;
        }
        listEl.innerHTML = notifs.slice(0, 12).map(n => `
            <a href="/services/vouchers_deals/vouchers.html" class="text-decoration-none d-block p-2 rounded border mb-2 nv-adaptive-card">
                <div class="fw-bold text-nvidia">${n.title || 'Thông báo từ Nvidia Store'}</div>
                <div class="text-muted mt-1" style="font-size:11.5px;">${n.message || ''}</div>
            </a>
        `).join('');
    } catch (e) {}
}

/* ==========================================================================
   HIỆU ỨNG MÈO AI CHUI VÀO THANH TÌM KIẾM BẮT MÓN HÀNG THẢ VÀO GIỎ
   ========================================================================== */

async function executeGlobalCatSearchBarHunt(rawKeyword = '') {
    const keyword = String(rawKeyword || 'RTX 4070').replace(/^(săn|tìm|mua|bắt)\s+/i, '').trim() || 'RTX 4070';
    const searchInput = document.getElementById('globalSearchInput');
    const searchRect = searchInput ? searchInput.getBoundingClientRect() : { left: window.innerWidth / 2 - 90, top: 18, width: 220, height: 32 };
    const cartAnchor = document.getElementById('headerCartCount') || document.body;
    const cartRect = cartAnchor.getBoundingClientRect();

    document.getElementById('nvAiCatHunterSprite')?.remove();
    const catSprite = document.createElement('div');
    catSprite.id = 'nvAiCatHunterSprite';
    catSprite.innerHTML = `🐱💨 <span style="font-size:11.5px;background:rgba(11,15,25,0.9);color:#76b900;padding:3px 9px;border-radius:99px;border:1px solid #76b900;font-weight:bold;">Chui vào thanh tìm kiếm...</span>`;
    Object.assign(catSprite.style, {
        position: 'fixed',
        left: '28px',
        bottom: '56px',
        zIndex: '99999',
        fontSize: '30px',
        pointerEvents: 'none',
        transition: 'all 0.45s cubic-bezier(0.22, 1, 0.36, 1)'
    });
    document.body.appendChild(catSprite);

    setTimeout(() => {
        catSprite.style.left = Math.max(20, searchRect.left + searchRect.width / 2 - 60) + 'px';
        catSprite.style.top = Math.max(8, searchRect.top) + 'px';
        catSprite.style.bottom = 'auto';
        if (searchInput) {
            searchInput.value = keyword;
            searchInput.style.boxShadow = '0 0 0 3px #76b900';
        }
    }, 30);

    setTimeout(() => {
        catSprite.style.transform = 'scale(0.05)';
        catSprite.style.opacity = '0';
    }, 480);

    let foundProduct = { id: 1, name: `NVIDIA ${keyword.toUpperCase()} Chính Hãng`, price: 15990000, unit: 'Chiếc', warranty: '36 tháng', image_url: '/assets/icons/icon.png' };
    try {
        const res = await fetch(`/api/home/products?q=${encodeURIComponent(keyword)}`);
        if (res.ok) {
            const data = await res.json();
            if (data.products && data.products.length) foundProduct = data.products[0];
        }
    } catch (e) {}

    const shortProdName = (foundProduct.name || keyword).slice(0, 22);
    setTimeout(() => {
        if (searchInput) searchInput.style.boxShadow = '';
        catSprite.style.transform = 'scale(1.05)';
        catSprite.style.opacity = '1';
        catSprite.innerHTML = `🐱🎁 <span style="font-size:11.5px;background:#76b900;color:#0b0f19;padding:3px 9px;border-radius:99px;font-weight:bold;">Tóm được: ${shortProdName}!</span>`;
    }, 980);

    setTimeout(() => {
        catSprite.style.left = Math.max(20, (cartRect.left || window.innerWidth - 120)) + 'px';
        catSprite.style.top = Math.max(10, (cartRect.top || 16)) + 'px';
        catSprite.style.transform = 'scale(0.8)';
    }, 1520);

    setTimeout(() => {
        catSprite.remove();
        addToCartGlobal(foundProduct);
    }, 1980);
}
window.executeGlobalCatSearchBarHunt = executeGlobalCatSearchBarHunt;
window.triggerAiCatCatchVisibleProduct = executeGlobalCatSearchBarHunt;

function recordTesterTelemetryEvent(actionType, targetEl, errCode = 'OK-200', srcHint = '', detail = '') {
    try {
        const u = getAuthUser();
        const userName = u ? `${u.username || u.full_name} (${u.role || 'admin'})` : 'Tester';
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

function initNvidiaPlatformBootstrap() {
    renderGlobalHeaderAndFooter();
    const savedSkin = localStorage.getItem('nvx_visual_skin') || 'nvidia-emerald';
    applyNvidiaVisualSkin(savedSkin);
    initSmartSearchSuggestionRotator();

    const u = getAuthUser();
    fetch(`/api/settings/bank-wallet?user_id=${u.id || 13}`)
        .then(r => r.json())
        .then(d => {
            if (d && d.bank_balance !== undefined) {
                const btn = document.getElementById('headerBankBalanceBtn');
                if (btn) btn.innerHTML = `🏦 ${(Number(d.bank_balance) / 1000000).toFixed(1)}Tr ₫`;
            }
            if (d && d.coins !== undefined) {
                const cEl = document.getElementById('headerUserCoinsBadge');
                if (cEl) cEl.textContent = `🪙 ${Number(d.coins).toLocaleString('vi-VN')} Xu`;
            }
        })
        .catch(() => {});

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
