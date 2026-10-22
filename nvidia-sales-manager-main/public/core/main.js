async function loadComponents() {
    try {
        const headerContainer = document.getElementById('header-placeholder');
        if (headerContainer) {
            const headerResponse = await fetch('../../components/header.html');
            headerContainer.innerHTML = await headerResponse.text();
        }
        const footerContainer = document.getElementById('footer-placeholder');
        if (footerContainer) {
            const footerResponse = await fetch('../../components/footer.html');
            footerContainer.innerHTML = await footerResponse.text();
        }
        checkLoginStatus();
        updateCartCount();
        applyTheme();
    } catch (error) {
        console.error(error);
    }
}

function checkLoginStatus() {
    const fullName = localStorage.getItem('full_name');
    const role = localStorage.getItem('role');
    
    if (fullName) {
        const actionsContainer = document.getElementById('userActions');
        if (actionsContainer) {
            actionsContainer.innerHTML = `
                <span style="margin-right: 15px;">Xin chào, <strong>${fullName}</strong></span>
                <button onclick="logout()" class="logout-btn" style="background-color: #d9534f; color: #fff; padding: 8px 15px; border: none; border-radius: 4px; cursor: pointer;">Đăng Xuất</button>
            `;
        }
    }
    
    const sellerMenuBtn = document.getElementById('sellerMenuBtn');
    if (sellerMenuBtn) {
        if (role === 'seller' || role === 'admin') {
            sellerMenuBtn.style.display = 'inline-block';
        } else {
            sellerMenuBtn.style.display = 'none';
        }
    }
}

function updateCartCount() {
    const cartCount = document.getElementById('cartCount');
    if (!cartCount) return;

    try {
        const cart = JSON.parse(localStorage.getItem('shopping_cart') || '[]');
        cartCount.textContent = Array.isArray(cart)
            ? cart.reduce((total, item) => total + (Number(item.quantity) || 0), 0)
            : '0';
    } catch (error) {
        console.error('Không thể đọc giỏ hàng:', error);
        cartCount.textContent = '0';
    }
}

window.addEventListener('storage', updateCartCount);
window.addEventListener('cartUpdated', updateCartCount);

function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('user_id');
    localStorage.removeItem('full_name');
    localStorage.removeItem('role');
    window.location.href = '/features/home_auth/index.html';
}

function applyTheme() {
    if (localStorage.getItem('theme') === 'dark') {
        document.body.classList.add('dark-mode');
    }
}

document.addEventListener('DOMContentLoaded', loadComponents);