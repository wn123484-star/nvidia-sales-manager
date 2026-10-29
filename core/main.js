let activeChatSessionId = null;

function loadExternalScripts() {
    if (!window.Swal) {
        const s1 = document.createElement('script');
        s1.src = 'https://cdn.jsdelivr.net/npm/sweetalert2@11';
        document.head.appendChild(s1);
    }
    if (!window.Swiper) {
        const s2 = document.createElement('script');
        s2.src = 'https://cdn.jsdelivr.net/npm/swiper@11/swiper-bundle.min.js';
        document.head.appendChild(s2);
    }
    if (!window.AOS) {
        const s3 = document.createElement('script');
        s3.src = 'https://cdn.jsdelivr.net/npm/aos@2.3.4/dist/aos.js';
        s3.onload = () => window.AOS.init({ duration: 450, once: true });
        document.head.appendChild(s3);
    }
}

loadExternalScripts();

function notifyToast(title, icon = 'success') {
    if (window.Swal) {
        Swal.fire({
            toast: true,
            position: 'top-end',
            icon: icon,
            title: title,
            showConfirmButton: false,
            timer: 2600,
            timerProgressBar: true
        });
    } else {
        alert(title);
    }
}

function getAuthUser() {
    try {
        return JSON.parse(localStorage.getItem('nvidia_user')) || null;
    } catch {
        return null;
    }
}

function getProductImageUrl(product, useGeneratedImage = false) {
    if (!useGeneratedImage && typeof product.image_url === 'string' && product.image_url.trim()) {
        return product.image_url;
    }

    const name = String(product.name || 'Sản phẩm công nghệ');
    const category = String(product.category || '').toLowerCase();
    const artwork = {
        gpu: '<rect x="95" y="74" width="270" height="128" rx="14" fill="#252c35" stroke="#90d43a" stroke-width="4"/><rect x="112" y="90" width="232" height="94" rx="10" fill="#171c22"/><circle cx="184" cy="137" r="34" fill="#303a42" stroke="#a1df52" stroke-width="5"/><circle cx="184" cy="137" r="10" fill="#a1df52"/><circle cx="272" cy="137" r="34" fill="#303a42" stroke="#a1df52" stroke-width="5"/><circle cx="272" cy="137" r="10" fill="#a1df52"/><path d="M365 111h19v55h-19M126 202v12m20-12v12m20-12v12m20-12v12" stroke="#c3d2db" stroke-width="5"/>',
        cpu: '<rect x="154" y="66" width="172" height="150" rx="12" fill="#252d34" stroke="#90d43a" stroke-width="5"/><rect x="179" y="89" width="122" height="104" rx="8" fill="#a9b5b7"/><rect x="194" y="104" width="92" height="74" rx="4" fill="#242c31"/><text x="240" y="151" fill="#c6f18c" text-anchor="middle" font-size="18" font-weight="800">CPU</text><path d="M170 58v-12m28 12v-12m28 12v-12m28 12v-12m28 12v-12m28 12v-12m-168 176v12m28-12v12m28-12v12m28-12v12m28-12v12m28-12v12" stroke="#c8d0d5" stroke-width="5"/>',
        mainboard: '<rect x="126" y="52" width="228" height="174" rx="12" fill="#1d342a" stroke="#91d33d" stroke-width="5"/><rect x="145" y="70" width="72" height="70" rx="8" fill="#26353b" stroke="#a9b7bc" stroke-width="4"/><rect x="236" y="73" width="88" height="16" rx="4" fill="#c3d0d2"/><rect x="236" y="101" width="88" height="16" rx="4" fill="#c3d0d2"/><rect x="148" y="158" width="160" height="10" rx="4" fill="#93b9a2"/><rect x="148" y="181" width="108" height="10" rx="4" fill="#93b9a2"/><circle cx="322" cy="175" r="14" fill="#344b57" stroke="#c7d2d3" stroke-width="4"/>',
        ram: '<rect x="104" y="96" width="272" height="48" rx="10" fill="#252e37" stroke="#90d43a" stroke-width="4"/><rect x="104" y="154" width="272" height="48" rx="10" fill="#252e37" stroke="#759fdf" stroke-width="4"/><path d="M132 106h152v24H132zm0 58h152v24H132z" fill="#31404b"/><path d="M148 110v16m24-16v16m24-16v16m24-16v16m24-16v16m-96 42v16m24-16v16m24-16v16m24-16v16m24-16v16" stroke="#c2f581" stroke-width="5"/><path d="M142 144v8m28-8v8m28-8v8m28-8v8m28-8v8m-112 48v10m28-10v10m28-10v10m28-10v10m28-10v10" stroke="#d6dfe2" stroke-width="4"/>',
        psu: '<rect x="112" y="66" width="256" height="156" rx="16" fill="#242d35" stroke="#90d43a" stroke-width="5"/><circle cx="224" cy="144" r="54" fill="#171d23" stroke="#87969e" stroke-width="5"/><circle cx="224" cy="144" r="12" fill="#9ad64b"/><path d="M224 90v42m0 24v42m-54-54h42m24 0h42m-92-38 30 30m16 16 30 30m0-76-30 30m-16 16-30 30" stroke="#667780" stroke-width="6"/><path d="M315 99h32m-32 19h32m-32 19h32" stroke="#c4d0d4" stroke-width="5"/>',
        keyboard: '<rect x="70" y="88" width="340" height="138" rx="16" fill="#242c35" stroke="#90d43a" stroke-width="5"/><g fill="#4a5861" stroke="#a8b7bd" stroke-width="2"><rect x="91" y="107" width="34" height="27" rx="5"/><rect x="133" y="107" width="34" height="27" rx="5"/><rect x="175" y="107" width="34" height="27" rx="5"/><rect x="217" y="107" width="34" height="27" rx="5"/><rect x="259" y="107" width="34" height="27" rx="5"/><rect x="301" y="107" width="34" height="27" rx="5"/><rect x="343" y="107" width="43" height="27" rx="5"/><rect x="91" y="147" width="43" height="27" rx="5"/><rect x="142" y="147" width="34" height="27" rx="5"/><rect x="184" y="147" width="34" height="27" rx="5"/><rect x="226" y="147" width="34" height="27" rx="5"/><rect x="268" y="147" width="34" height="27" rx="5"/><rect x="310" y="147" width="76" height="27" rx="5"/><rect x="112" y="187" width="256" height="20" rx="6"/></g>',
        mouse: '<path d="M240 58c-63 0-91 45-91 100v22c0 49 37 78 91 78s91-29 91-78v-22c0-55-28-100-91-100z" fill="#252e37" stroke="#90d43a" stroke-width="5"/><path d="M240 62v71m-91 7h182" stroke="#84969f" stroke-width="5"/><rect x="229" y="84" width="22" height="38" rx="10" fill="#a9e85a"/>',
        headphones: '<path d="M135 156v-22a105 105 0 0 1 210 0v22" fill="none" stroke="#95d747" stroke-width="18" stroke-linecap="round"/><rect x="116" y="142" width="62" height="104" rx="22" fill="#303a44" stroke="#bdcbd0" stroke-width="5"/><rect x="302" y="142" width="62" height="104" rx="22" fill="#303a44" stroke="#bdcbd0" stroke-width="5"/><path d="M178 207q30 40 77 17" fill="none" stroke="#a8b7bd" stroke-width="8" stroke-linecap="round"/><circle cx="258" cy="221" r="12" fill="#a1e453"/>'
    };
    const productArtwork = artwork[category] || artwork.gpu;
    const title = name.length > 39 ? `${name.slice(0, 36)}...` : name;
    const escapeXml = (value) => value.replace(/[&<>"']/g, (character) => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&apos;"
    })[character]);
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 300"><defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#202a31"/><stop offset="1" stop-color="#0e1419"/></linearGradient><radialGradient id="glow"><stop stop-color="#76b900" stop-opacity=".2"/><stop offset="1" stop-color="#76b900" stop-opacity="0"/></radialGradient></defs><rect width="480" height="300" rx="18" fill="url(#bg)"/><circle cx="240" cy="130" r="180" fill="url(#glow)"/><path d="M24 24h52M24 24v32M456 276h-52m52 0v-32" fill="none" stroke="#76b900" stroke-opacity=".55" stroke-width="3"/>${productArtwork}<text x="240" y="258" fill="#9cdb4a" font-family="Segoe UI,Arial,sans-serif" font-size="13" font-weight="700" letter-spacing="2" text-anchor="middle">${escapeXml(category.toUpperCase() || "SẢN PHẨM")}</text><text x="240" y="281" fill="#eef4f6" font-family="Segoe UI,Arial,sans-serif" font-size="13" font-weight="600" text-anchor="middle">${escapeXml(title)}</text></svg>`;
    return `data:image/svg+xml;charset=UTF-8,${encodeURIComponent(svg)}`;
}

function setAuthUser(user) {
    localStorage.setItem('nvidia_user', JSON.stringify(user));
}

function clearAuthUser() {
    localStorage.removeItem('nvidia_user');
}

function getCart() {
    try {
        return JSON.parse(localStorage.getItem('shopping_cart')) || [];
    } catch {
        return [];
    }
}

function saveCart(cart) {
    localStorage.setItem('shopping_cart', JSON.stringify(cart));
    window.dispatchEvent(new Event('cartUpdated'));
}

function addToCartGlobal(product) {
    const cart = getCart();
    const existing = cart.find(item => String(item.id) === String(product.id));
    if (existing) {
        existing.quantity = (existing.quantity || 1) + 1;
    } else {
        cart.push({
            id: product.id,
            name: product.name,
            category: product.category || 'gpu',
            price: Number(product.price),
            image_url: product.image_url || '',
            quantity: 1
        });
    }
    saveCart(cart);
    recordInterestKeyword(product.name);
    notifyToast(`Đã thêm "${product.name}" vào giỏ hàng!`);
}

async function syncCartResetVersion() {
    try {
        const res = await fetch('/api/settings/cart-version');
        if (!res.ok) return;
        const data = await res.json();
        const serverVer = String(data.cart_reset_version || 1);
        const localVer = localStorage.getItem('cart_reset_version');
        if (localVer && localVer !== serverVer) {
            localStorage.removeItem('shopping_cart');
            window.dispatchEvent(new Event('cartUpdated'));
        }
        localStorage.setItem('cart_reset_version', serverVer);
    } catch {}
}

function getViewedProductIds() {
    try {
        return JSON.parse(localStorage.getItem('viewed_products')) || [];
    } catch {
        return [];
    }
}

function addViewedProductId(id) {
    const list = getViewedProductIds().filter(x => Number(x) !== Number(id));
    list.unshift(Number(id));
    localStorage.setItem('viewed_products', JSON.stringify(list.slice(0, 12)));
}

function getInterestKeywords() {
    try {
        const saved = JSON.parse(localStorage.getItem('interest_keywords')) || [];
        if (saved.length > 0) return saved;
    } catch {}
    return ['RTX 5090', 'Bàn phím cơ Custom', 'Tai nghe Gaming', 'Vô Lăng Chơi Game', 'Ram Laptop DDR5', 'Chuột Không Dây'];
}

function recordInterestKeyword(keyword) {
    if (!keyword || keyword.trim().length < 2) return;
    const clean = keyword.trim();
    let current = getInterestKeywords().filter(k => k.toLowerCase() !== clean.toLowerCase());
    current.unshift(clean);
    localStorage.setItem('interest_keywords', JSON.stringify(current.slice(0, 8)));
}

function formatVND(amount) {
    return Number(amount || 0).toLocaleString('vi-VN') + ' đ';
}

function getDefaultAvatarDataUri(name) {
    const initial = (name || 'U').trim().charAt(0).toUpperCase();
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="32" fill="#f3f4f6"/><circle cx="32" cy="24" r="12" fill="#76b900"/><path d="M12 56c3-13 37-13 40 0" fill="#76b900"/><text x="32" y="29" text-anchor="middle" fill="#fff" font-size="13" font-family="Arial" font-weight="bold">${initial}</text></svg>`;
    return 'data:image/svg+xml;utf8,' + encodeURIComponent(svg);
}

function applySavedTheme() {
    const theme = localStorage.getItem('theme') || 'dark';
    document.body.classList.toggle('dark-mode', theme === 'dark');

    const bsStyle = localStorage.getItem('bs_style') || 'nvidia';
    document.body.setAttribute('data-bs-style', bsStyle);

    const customAccent = localStorage.getItem('custom_accent_color');
    if (customAccent && bsStyle === 'custom') {
        document.documentElement.style.setProperty('--primary-accent', customAccent);
        document.documentElement.style.setProperty('--primary-accent-hover', customAccent);
    } else {
        document.documentElement.style.removeProperty('--primary-accent');
        document.documentElement.style.removeProperty('--primary-accent-hover');
    }

    const customRadius = localStorage.getItem('custom_card_radius');
    if (customRadius !== null) {
        document.documentElement.style.setProperty('--card-radius', `${customRadius}px`);
    }
}

async function detectBrandIcon() {
    const iconEl = document.getElementById('brandLogoImg');
    const textEl = document.getElementById('brandLogoText');
    if (!iconEl || !textEl) return;

    const candidates = ['/assets/icons/icon.png', '/assets/icons/icon.ico', '/assets/icons/logo_Nvidia.ico'];
    for (const url of candidates) {
        try {
            const res = await fetch(url, { method: 'HEAD' });
            if (res.ok) {
                iconEl.src = url;
                iconEl.classList.remove('d-none');
                textEl.classList.add('d-none');
                return;
            }
        } catch {}
    }
}

async function initLayout() {
    applySavedTheme();
    await syncCartResetVersion();

    const headerEl = document.getElementById('header-placeholder');
    if (headerEl) {
        const res = await fetch('/components/header.html');
        headerEl.innerHTML = await res.text();
    }

    const footerEl = document.getElementById('footer-placeholder');
    if (footerEl) {
        const res = await fetch('/components/footer.html');
        footerEl.innerHTML = await res.text();
    }

    await detectBrandIcon();
    setupHeaderState();
    setupHeaderDailyCheckin();
    renderTrendingKeywordsBar();
    highlightCurrentCategory();
    updateCartBadge();
    await loadChatSellersDropdown();
}

function renderTrendingKeywordsBar() {
    const bar = document.getElementById('trendingKeywordsBar');
    if (!bar) return;
    const keywords = getInterestKeywords();
    bar.innerHTML = keywords.map(kw =>
        `<a href="/services/home/index.html?q=${encodeURIComponent(kw)}" onclick="recordInterestKeyword('${kw.replace(/'/g, "\\'")}')">${kw}</a>`
    ).join('');
}

function highlightCurrentCategory() {
    const params = new URLSearchParams(window.location.search);
    const cat = params.get('category') || '';
    document.querySelectorAll('#headerCategoryBar a[data-cat]').forEach(a => {
        a.classList.toggle('active', a.getAttribute('data-cat') === cat && window.location.pathname.includes('/home/'));
    });
}

function toggleUserPopover(event) {
    if (event) event.stopPropagation();
    document.getElementById('shopeeUserChip')?.classList.toggle('open');
}

document.addEventListener('click', () => {
    document.getElementById('shopeeUserChip')?.classList.remove('open');
});

function setupHeaderState() {
    const user = getAuthUser();
    const guestBox = document.getElementById('guestNavActions');
    const userBox = document.getElementById('userNavActions');
    const sellerLink = document.getElementById('popoverSellerLink');
    const adminCenterLink = document.getElementById('popoverAdminCenterLink');
    const topAdminLink = document.getElementById('topBarAdminLink');
    const searchForm = document.getElementById('globalSearchForm');

    if (user) {
        guestBox?.classList.add('d-none');
        if (userBox) {
            userBox.classList.remove('d-none');
            const displayLabel = user.username || user.full_name;
            document.getElementById('navUserName').textContent = displayLabel;
            document.getElementById('navWalletBalance').textContent = formatVND(user.wallet_balance);
            const avatarImg = document.getElementById('navUserAvatar');
            if (avatarImg) avatarImg.src = user.avatar_url || getDefaultAvatarDataUri(displayLabel);
        }
        sellerLink?.classList.toggle('d-none', !(user.role === 'seller' || user.role === 'admin'));
        adminCenterLink?.classList.toggle('d-none', user.role !== 'admin');
        topAdminLink?.classList.toggle('d-none', user.role !== 'admin');
    } else {
        guestBox?.classList.remove('d-none');
        userBox?.classList.add('d-none');
    }

    if (searchForm) {
        searchForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const q = document.getElementById('globalSearchInput').value.trim();
            if (q) recordInterestKeyword(q);
            window.location.href = `/services/home/index.html?q=${encodeURIComponent(q)}`;
        });
    }
}

function setupHeaderDailyCheckin() {
    const status = document.getElementById('headerDailyCheckinStatus');
    const button = document.getElementById('headerDailyCheckinButton');
    const calendar = document.getElementById('headerCheckinCalendar');
    if (!status || !button || !calendar) return;

    function renderDailyCalendar(streakCount = 0, canCheckin = false, isLoggedIn = false) {
        const completedDays = streakCount % 7 || (streakCount > 0 && !canCheckin ? 7 : 0);
        const activeDay = canCheckin ? completedDays + 1 : 0;

        calendar.innerHTML = '';
        for (let day = 1; day <= 7; day++) {
            const checked = isLoggedIn && day <= completedDays;
            const active = isLoggedIn && day === activeDay;
            const card = document.createElement('div');
            card.className = `header-checkin-day${checked ? ' is-checked' : ''}${active ? ' is-today' : ''}`;
            card.setAttribute('aria-label', `Ngày ${day}: ${checked ? 'đã điểm danh' : active ? 'có thể điểm danh hôm nay' : 'chưa mở'}`);

            const label = document.createElement('strong');
            label.textContent = `Ngày ${day}`;
            const icon = document.createElement('span');
            icon.textContent = checked ? '✓' : active ? '🎁' : '🔒';
            card.append(label, icon);
            calendar.appendChild(card);
        }
    }

    const user = getAuthUser();
    if (!user || !user.id) {
        status.textContent = 'Đăng nhập để điểm danh mỗi ngày và duy trì chuỗi.';
        button.textContent = 'Đăng nhập';
        renderDailyCalendar();
        button.addEventListener('click', () => {
            const nextPath = `${window.location.pathname}${window.location.search}`;
            window.location.href = `/services/auth/auth.html?next=${encodeURIComponent(nextPath)}`;
        });
        return;
    }

    let statusUnavailable = false;
    let sessionExpired = false;

    async function loadDailyCheckinStatus() {
        try {
            const response = await fetch('/api/minigame/status');
            const data = await response.json();
            if (response.status === 401) {
                sessionExpired = true;
                statusUnavailable = false;
                status.textContent = 'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.';
                button.textContent = 'Đăng nhập';
                button.disabled = false;
                return;
            }
            if (!response.ok) throw new Error(data.error || 'Không thể tải trạng thái điểm danh');

            sessionExpired = false;
            statusUnavailable = false;
            status.textContent = `🔥 Chuỗi điểm danh: ${data.streak_count} ngày`;
            button.textContent = data.can_checkin ? 'Điểm danh hôm nay' : 'Đã điểm danh hôm nay';
            button.disabled = !data.can_checkin;
            renderDailyCalendar(data.streak_count, data.can_checkin, true);
        } catch (err) {
            console.error('Lỗi tải điểm danh hàng ngày:', err);
            statusUnavailable = true;
            status.textContent = 'Chưa thể tải trạng thái điểm danh.';
            button.textContent = 'Thử lại';
            button.disabled = false;
            renderDailyCalendar();
        }
    }

    button.addEventListener('click', async () => {
        if (sessionExpired) {
            window.location.href = '/services/auth/auth.html';
            return;
        }
        if (statusUnavailable) {
            await loadDailyCheckinStatus();
            return;
        }

        try {
            button.disabled = true;
            const response = await fetch('/api/minigame/checkin', { method: 'POST' });
            const data = await response.json();
            if (response.status === 401) {
                const nextPath = `${window.location.pathname}${window.location.search}`;
                window.location.href = `/services/auth/auth.html?next=${encodeURIComponent(nextPath)}`;
                return;
            }
            if (!response.ok) throw new Error(data.error || 'Không thể điểm danh hôm nay');

            status.textContent = `🔥 Chuỗi điểm danh: ${data.streak_count} ngày`;
            button.textContent = 'Đã điểm danh hôm nay';
            button.disabled = true;
            renderDailyCalendar(data.streak_count, false, true);
            if (typeof notifyToast === 'function') notifyToast(data.message || 'Điểm danh thành công!');
        } catch (err) {
            console.error('Lỗi điểm danh hàng ngày:', err);
            if (typeof notifyToast === 'function') notifyToast(err.message || 'Không thể điểm danh hôm nay', 'error');
            button.disabled = false;
        }
    });

    loadDailyCheckinStatus();
}

function updateCartBadge() {
    const badge = document.getElementById('navCartCount');
    if (!badge) return;
    const cart = getCart();
    badge.textContent = cart.reduce((sum, item) => sum + (Number(item.quantity) || 0), 0);
}

async function loadChatSellersDropdown() {
    const sel = document.getElementById('chatSellerSelect');
    if (!sel) return;
    try {
        const res = await fetch('/api/seller/list-stores');
        const stores = await res.json();
        sel.innerHTML = stores.map(s => `<option value="${s.id}">🏪 Gian hàng: ${s.company_name || s.full_name}</option>`).join('');
        onChatSellerChanged();
    } catch {}
}

async function onChatSellerChanged() {
    const sel = document.getElementById('chatSellerSelect');
    const sellerId = sel ? sel.value : 1;
    const shopLink = document.getElementById('visitSelectedShopLink');
    if (shopLink) {
        shopLink.href = `/services/home/index.html?seller_id=${sellerId}`;
    }
    await fetchStoreChatHistory();
}

async function fetchStoreChatHistory() {
    const sel = document.getElementById('chatSellerSelect');
    const log = document.getElementById('globalChatMessages');
    const modeBadge = document.getElementById('chatModeIndicator');
    if (!sel || !log) return;

    const user = getAuthUser();
    const buyerId = user ? user.id : 0;
    const sellerId = sel.value || 1;

    try {
        const res = await fetch(`/api/admin-dispute/store-chat/history?buyer_id=${buyerId}&seller_id=${sellerId}`);
        const data = await res.json();
        activeChatSessionId = data.session.id;

        if (modeBadge) {
            const isHuman = data.session.chat_mode === 'human';
            modeBadge.textContent = isHuman ? '👤 Đang chat với Người thật (Chủ Shop)' : '🤖 Trợ lý AI Gian hàng';
            modeBadge.className = `badge ${isHuman ? 'bg-info text-dark' : 'bg-dark'}`;
        }

        if (!data.messages.length) {
            log.innerHTML = `<div class="chat-msg bot">Xin chào! Bạn đang kết nối với <strong>${data.session.seller_store_name}</strong>. Gõ câu hỏi hoặc bấm <strong>"Chỉ nói chuyện với người"</strong> nếu muốn gặp trực tiếp Chủ Shop.</div>`;
            return;
        }

        log.innerHTML = data.messages.map(m => {
            if (m.is_error) {
                return `<div class="chat-msg error-box">⚠️ <strong>Lỗi API AI:</strong> ${m.message}</div>`;
            }
            const cls = m.sender_role === 'buyer' ? 'user' : (m.sender_role === 'seller' ? 'seller' : 'bot');
            return `<div class="chat-msg ${cls}"><small class="d-block fw-bold opacity-75">${m.sender_name}</small>${m.message}</div>`;
        }).join('');
        log.scrollTop = log.scrollHeight;
    } catch {}
}

function toggleChatPopup(forceOpen = null) {
    const win = document.getElementById('globalChatWindow');
    if (!win) return;
    if (forceOpen === true) win.classList.remove('d-none');
    else if (forceOpen === false) win.classList.add('d-none');
    else win.classList.toggle('d-none');

    if (!win.classList.contains('d-none')) {
        fetchStoreChatHistory();
    }
}

async function openChatWithSeller(sellerId) {
    toggleChatPopup(true);
    const sel = document.getElementById('chatSellerSelect');
    if (sel) {
        sel.value = String(sellerId);
        await onChatSellerChanged();
    }
}

function sendQuickChat(text) {
    const input = document.getElementById('globalChatInput');
    if (input) {
        input.value = text;
        handleChatSubmit(new Event('submit'));
    }
}

async function handleChatSubmit(e) {
    if (e && e.preventDefault) e.preventDefault();
    const input = document.getElementById('globalChatInput');
    const sel = document.getElementById('chatSellerSelect');
    if (!input || !sel) return;

    const text = input.value.trim();
    if (!text) return;
    input.value = '';

    const user = getAuthUser();
    try {
        const res = await fetch('/api/admin-dispute/store-chat/send', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                buyer_id: user ? user.id : 0,
                buyer_name: user ? user.full_name : 'Khách vãng lai',
                seller_id: Number(sel.value || 1),
                sender_role: 'buyer',
                message: text
            })
        });
        const data = await res.json();
        if (data.api_error) {
            notifyToast(data.api_error, 'error');
        }
        await fetchStoreChatHistory();
    } catch {
        notifyToast('Không thể kết nối máy chủ Chat!', 'error');
    }
}

async function globalLogout() {
    try {
        const response = await fetch('/api/auth/logout', { method: 'POST' });
        if (!response.ok) {
            console.error('Không thể đăng xuất phiên máy chủ.');
        }
    } catch (err) {
        console.error('Lỗi đăng xuất:', err);
    }
    clearAuthUser();
    window.location.href = '/services/home/index.html';
}

window.addEventListener('cartUpdated', updateCartBadge);
window.addEventListener('storage', updateCartBadge);
document.addEventListener('DOMContentLoaded', initLayout);