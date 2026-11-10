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
    renderTrendingKeywordsBar();
    highlightCurrentCategory();
    updateCartBadge();
    await loadChatSellersDropdown();
}

function renderTrendingKeywordsBar() {
    const bar = document.getElementById('trendingKeywordsBar');
    if (!bar) return;
    const keywords = getInterestKeywords();
    bar.replaceChildren(...keywords.map(keyword => {
        const link = document.createElement('a');
        link.href = `/services/home/index.html?q=${encodeURIComponent(keyword)}`;
        link.textContent = keyword;
        link.addEventListener('click', () => recordInterestKeyword(keyword));
        return link;
    }));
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
    const searchInput = document.getElementById('globalSearchInput');
    if (searchInput && window.location.pathname.includes('/services/home/')) {
        searchInput.value = new URLSearchParams(window.location.search).get('q') || '';
    }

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

function globalLogout() {
    clearAuthUser();
    window.location.href = '/services/home/index.html';
}

window.addEventListener('cartUpdated', updateCartBadge);
window.addEventListener('storage', updateCartBadge);
document.addEventListener('DOMContentLoaded', initLayout);