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
    if (theme === 'dark') {
        document.body.classList.add('dark-mode');
    } else {
        document.body.classList.remove('dark-mode');
    }

    const bsStyle = localStorage.getItem('bs_style') || 'nvidia';
    document.body.setAttribute('data-bs-style', bsStyle);
}

async function detectBrandIcon() {
    const iconEl = document.getElementById('brandLogoImg');
    const textEl = document.getElementById('brandLogoText');
    if (!iconEl || !textEl) return;

    const candidates = [
        '/assets/icons/icon.png',
        '/assets/icons/icon.ico',
        '/assets/icons/logo_Nvidia.ico'
    ];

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
        if (a.getAttribute('data-cat') === cat && window.location.pathname.includes('/home/')) {
            a.classList.add('active');
        } else {
            a.classList.remove('active');
        }
    });
}

function toggleUserPopover(event) {
    if (event) event.stopPropagation();
    const chip = document.getElementById('shopeeUserChip');
    if (chip) chip.classList.toggle('open');
}

document.addEventListener('click', () => {
    const chip = document.getElementById('shopeeUserChip');
    if (chip) chip.classList.remove('open');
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
        if (guestBox) guestBox.classList.add('d-none');
        if (userBox) {
            userBox.classList.remove('d-none');
            const displayLabel = user.username || user.full_name;
            document.getElementById('navUserName').textContent = displayLabel;
            document.getElementById('navWalletBalance').textContent = formatVND(user.wallet_balance);
            const avatarImg = document.getElementById('navUserAvatar');
            if (avatarImg) {
                avatarImg.src = user.avatar_url || getDefaultAvatarDataUri(displayLabel);
            }
        }
        if (sellerLink) {
            sellerLink.classList.toggle('d-none', !(user.role === 'seller' || user.role === 'admin'));
        }
        if (adminCenterLink) {
            adminCenterLink.classList.toggle('d-none', user.role !== 'admin');
        }
        if (topAdminLink) {
            topAdminLink.classList.toggle('d-none', user.role !== 'admin');
        }
    } else {
        if (guestBox) guestBox.classList.remove('d-none');
        if (userBox) userBox.classList.add('d-none');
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
    const count = cart.reduce((sum, item) => sum + (Number(item.quantity) || 0), 0);
    badge.textContent = count;
}

function toggleChatPopup() {
    const win = document.getElementById('globalChatWindow');
    if (!win) return;
    win.classList.toggle('d-none');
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
    const log = document.getElementById('globalChatMessages');
    if (!input || !log) return;

    const text = input.value.trim();
    if (!text) return;

    log.innerHTML += `<div class="chat-msg user">${text}</div>`;
    input.value = '';
    log.scrollTop = log.scrollHeight;

    const user = getAuthUser();
    try {
        const res = await fetch('/api/admin-dispute/chat-ai', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_name: user ? user.full_name : 'Khách vãng lai',
                message: text
            })
        });
        const data = await res.json();
        log.innerHTML += `<div class="chat-msg bot">${data.reply || data.error || 'Hệ thống đang bận.'}</div>`;
        log.scrollTop = log.scrollHeight;
    } catch {
        log.innerHTML += `<div class="chat-msg bot">Không thể kết nối máy chủ AI lúc này.</div>`;
        log.scrollTop = log.scrollHeight;
    }
}

function globalLogout() {
    clearAuthUser();
    window.location.href = '/services/home/index.html';
}

window.addEventListener('cartUpdated', updateCartBadge);
window.addEventListener('storage', updateCartBadge);
document.addEventListener('DOMContentLoaded', initLayout);