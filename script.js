document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('sellerRegisterForm');
    const termsCheckbox = document.getElementById('terms');
    const errorMessage = document.getElementById('errorMessage');

    form.addEventListener('submit', function (event) {
        // Ngăn chặn form submit mặc định để kiểm tra lỗi
        event.preventDefault();

        errorMessage.style.display = 'none';
        errorMessage.textContent = '';

        // Kiểm tra xem đã tích chọn điều khoản chưa
        if (!termsCheckbox.checked) {
            alert('LỖI: Bạn chưa đồng ý với Điều khoản sử dụng! Vui lòng tích chọn trước khi đăng ký.');
            errorMessage.textContent = '⚠️ Bạn phải đồng ý với Điều khoản sử dụng để tiếp tục!';
            errorMessage.style.display = 'block';
            return false;
        }

        // Lấy giá trị tên cửa hàng người dùng vừa nhập
        const storeName = document.getElementById('storeName').value;

        // Lưu tên cửa hàng vào localStorage để chuyển sang trang dashboard
        localStorage.setItem('nvidiaStoreName', storeName);

        alert('Đăng ký tài khoản người bán thành công! Đang chuyển vào trang quản lý...');
        
        // Tự động chuyển hướng sang file dashboard.html
        window.location.href = 'dashboard.html';
    });
});