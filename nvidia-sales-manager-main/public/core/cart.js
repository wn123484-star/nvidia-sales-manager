const CART_STORAGE_KEY = 'shopping_cart';

function getCartItems() {
    const cart = JSON.parse(localStorage.getItem(CART_STORAGE_KEY) || '[]');
    if (!Array.isArray(cart)) {
        throw new Error('Dữ liệu giỏ hàng không hợp lệ.');
    }
    return cart;
}

function saveCartItems(cart) {
    localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(cart));
    window.dispatchEvent(new Event('cartUpdated'));
}

function addProductToCart(product) {
    const cart = getCartItems();
    const existingItem = cart.find((item) => String(item.id) === String(product.id));

    if (existingItem) {
        existingItem.quantity = (Number(existingItem.quantity) || 0) + 1;
    } else {
        cart.push({
            id: product.id,
            name: product.name,
            image_url: product.image_url,
            price: Number(product.price),
            quantity: 1
        });
    }

    saveCartItems(cart);
}

function formatPrice(price) {
    return `${Number(price).toLocaleString('vi-VN')} VNĐ`;
}
