const cartItemsContainer = document.getElementById('cartItems');
const cartMessage = document.getElementById('cartMessage');
const cartSummary = document.getElementById('cartSummary');

function renderCart() {
    try {
        const cart = getCartItems();
        cartItemsContainer.replaceChildren();
        cartMessage.textContent = '';
        cartSummary.style.display = cart.length ? 'block' : 'none';

        if (!cart.length) {
            cartMessage.textContent = 'Giỏ hàng đang trống.';
            return;
        }

        let total = 0;
        cart.forEach((item) => {
            const quantity = Math.max(1, Number.parseInt(item.quantity, 10) || 1);
            const price = Number(item.price);
            if (!Number.isFinite(price) || price < 0) {
                throw new Error('Sản phẩm trong giỏ hàng có giá không hợp lệ.');
            }
            total += price * quantity;

            const row = document.createElement('article');
            row.style.cssText = 'display:flex;align-items:center;gap:20px;padding:16px;margin-bottom:12px;background:#fff;border-radius:8px;box-shadow:0 2px 5px rgba(0,0,0,0.1);';

            const image = document.createElement('img');
            image.src = item.image_url;
            image.alt = item.name;
            image.style.cssText = 'width:100px;height:100px;object-fit:cover;border-radius:4px;';

            const details = document.createElement('div');
            details.style.flex = '1';

            const name = document.createElement('h2');
            name.textContent = item.name;
            name.style.cssText = 'margin:0 0 8px;color:#76b900;font-size:20px;';

            const priceText = document.createElement('p');
            priceText.textContent = `Đơn giá: ${formatPrice(price)}`;

            const quantityLabel = document.createElement('label');
            quantityLabel.textContent = 'Số lượng: ';
            const quantityInput = document.createElement('input');
            quantityInput.type = 'number';
            quantityInput.min = '1';
            quantityInput.step = '1';
            quantityInput.value = String(quantity);
            quantityInput.dataset.action = 'quantity';
            quantityInput.dataset.productId = String(item.id);
            quantityInput.setAttribute('aria-label', `Số lượng ${item.name}`);
            quantityInput.style.cssText = 'width:75px;padding:6px;';
            quantityLabel.append(quantityInput);

            const removeButton = document.createElement('button');
            removeButton.type = 'button';
            removeButton.textContent = 'Xóa';
            removeButton.dataset.action = 'remove';
            removeButton.dataset.productId = String(item.id);
            removeButton.style.cssText = 'padding:8px 14px;background:#d9534f;color:#fff;border:0;border-radius:4px;cursor:pointer;';

            details.append(name, priceText, quantityLabel);
            row.append(image, details, removeButton);
            cartItemsContainer.append(row);
        });

        document.getElementById('cartTotal').textContent = formatPrice(total);
    } catch (error) {
        cartSummary.style.display = 'none';
        cartMessage.textContent = error.message || 'Không thể đọc giỏ hàng.';
    }
}

cartItemsContainer.addEventListener('change', (event) => {
    const input = event.target.closest('[data-action="quantity"]');
    if (!input) return;

    try {
        const quantity = Number.parseInt(input.value, 10);
        if (!Number.isInteger(quantity) || quantity < 1) {
            throw new Error('Số lượng phải từ 1 trở lên.');
        }
        const cart = getCartItems();
        const item = cart.find((product) => String(product.id) === input.dataset.productId);
        if (!item) {
            throw new Error('Không tìm thấy sản phẩm trong giỏ hàng.');
        }
        item.quantity = quantity;
        saveCartItems(cart);
        renderCart();
    } catch (error) {
        cartMessage.textContent = error.message || 'Không thể cập nhật số lượng.';
        renderCart();
    }
});

cartItemsContainer.addEventListener('click', (event) => {
    const button = event.target.closest('[data-action="remove"]');
    if (!button) return;

    try {
        const cart = getCartItems().filter((item) => String(item.id) !== button.dataset.productId);
        saveCartItems(cart);
        renderCart();
    } catch (error) {
        cartMessage.textContent = error.message || 'Không thể xóa sản phẩm.';
    }
});

document.getElementById('clearCartBtn').addEventListener('click', () => {
    try {
        saveCartItems([]);
        renderCart();
    } catch (error) {
        cartMessage.textContent = error.message || 'Không thể xóa giỏ hàng.';
    }
});

window.addEventListener('cartUpdated', renderCart);
document.addEventListener('DOMContentLoaded', renderCart);
