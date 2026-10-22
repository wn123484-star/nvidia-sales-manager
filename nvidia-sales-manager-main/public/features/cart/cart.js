// --- LƯU TRỮ VÀ XỬ LÝ LÕI ---
function getCartItems() {
    try {
        return JSON.parse(localStorage.getItem('shopping_cart')) || [];
    } catch {
        return [];
    }
}

function saveCartItems(cart) {
    localStorage.setItem('shopping_cart', JSON.stringify(cart));
    window.dispatchEvent(new Event('cartUpdated')); 
}

function addProductToCart(product) {
    const cart = getCartItems();
    const existingItem = cart.find(item => String(item.id) === String(product.id));
    
    if (existingItem) {
        existingItem.quantity = (existingItem.quantity || 1) + 1;
    } else {
        product.quantity = 1;
        cart.push(product);
    }
    
    saveCartItems(cart);
}

function formatPrice(price) {
    return Number(price).toLocaleString('vi-VN') + ' đ';
}

// --- XỬ LÝ GIAO DIỆN TRANG GIỎ HÀNG ---
const cartItemsContainer = document.getElementById('cartItems');
const cartMessage = document.getElementById('cartMessage');
const cartSummary = document.getElementById('cartSummary');

function renderCart() {
    if (!cartItemsContainer) return;

    try {
        const cart = getCartItems();
        cartItemsContainer.replaceChildren();
        if (cartMessage) cartMessage.textContent = '';
        if (cartSummary) cartSummary.style.display = cart.length ? 'block' : 'none';

        if (!cart.length) {
            if (cartMessage) cartMessage.textContent = 'Giỏ hàng của bạn đang trống.';
            return;
        }

        let total = 0;
        cart.forEach((item) => {
            const quantity = Math.max(1, Number.parseInt(item.quantity, 10) || 1);
            const price = Number(item.price);
            total += price * quantity;

            const row = document.createElement('article');
            row.className = 'cart-item-row';

            const image = document.createElement('img');
            image.src = item.image_url || '/assets/default-product.png';
            image.alt = item.name;
            image.className = 'cart-item-image';

            const details = document.createElement('div');
            details.className = 'cart-item-details';

            const name = document.createElement('h2');
            name.textContent = item.name;
            name.className = 'cart-item-name';

            const priceText = document.createElement('p');
            priceText.textContent = `Đơn giá: ${formatPrice(price)}`;
            priceText.className = 'cart-item-price';

            const quantityLabel = document.createElement('label');
            quantityLabel.textContent = 'Số lượng: ';
            const quantityInput = document.createElement('input');
            quantityInput.type = 'number';
            quantityInput.min = '1';
            quantityInput.step = '1';
            quantityInput.value = String(quantity);
            quantityInput.dataset.action = 'quantity';
            quantityInput.dataset.productId = String(item.id);
            quantityInput.className = 'cart-quantity-input';
            quantityLabel.append(quantityInput);

            const removeButton = document.createElement('button');
            removeButton.type = 'button';
            removeButton.textContent = 'Xóa';
            removeButton.dataset.action = 'remove';
            removeButton.dataset.productId = String(item.id);
            removeButton.className = 'btn-remove';

            details.append(name, priceText, quantityLabel);
            row.append(image, details, removeButton);
            cartItemsContainer.append(row);
        });

        const totalEl = document.getElementById('cartTotal');
        if (totalEl) totalEl.textContent = formatPrice(total);
    } catch (error) {
        if (cartSummary) cartSummary.style.display = 'none';
        if (cartMessage) cartMessage.textContent = 'Lỗi hiển thị giỏ hàng.';
    }
}

if (cartItemsContainer) {
    cartItemsContainer.addEventListener('change', (event) => {
        const input = event.target.closest('[data-action="quantity"]');
        if (!input) return;

        const quantity = Number.parseInt(input.value, 10);
        if (quantity < 1) return;
        
        const cart = getCartItems();
        const item = cart.find((product) => String(product.id) === input.dataset.productId);
        if (item) {
            item.quantity = quantity;
            saveCartItems(cart);
            renderCart();
        }
    });

    cartItemsContainer.addEventListener('click', (event) => {
        const button = event.target.closest('[data-action="remove"]');
        if (!button) return;

        const cart = getCartItems().filter((item) => String(item.id) !== button.dataset.productId);
        saveCartItems(cart);
        renderCart();
    });
}

const clearCartBtn = document.getElementById('clearCartBtn');
if (clearCartBtn) {
    clearCartBtn.addEventListener('click', () => {
        saveCartItems([]);
        renderCart();
    });
}

const checkoutBtn = document.getElementById('checkoutBtn');
if (checkoutBtn) {
    checkoutBtn.addEventListener('click', () => {
        const cart = getCartItems();
        if (cart.length === 0) {
            alert('Giỏ hàng trống! Vui lòng thêm sản phẩm.');
            return;
        }
        if (!localStorage.getItem('token')) {
            alert('Vui lòng đăng nhập để tiến hành thanh toán!');
            window.location.href = '../home_auth/auth.html';
            return;
        }
        window.location.href = '../checkout/checkout.html';
    });
}

window.addEventListener('cartUpdated', renderCart);
document.addEventListener('DOMContentLoaded', renderCart);