document.getElementById('addToCartBtn').addEventListener('click', () => {
    // Kiểm tra xem đã đăng nhập chưa
    const userId = localStorage.getItem('user_id');
    if (!userId) {
        alert('Vui lòng đăng nhập để mua hàng!');
        window.location.href = '../home_auth/auth.html';
        return;
    }
    
    alert('Sản phẩm đã được thêm vào giỏ hàng thành công!');
});