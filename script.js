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
document.addEventListener("DOMContentLoaded", function() {
    // Lấy tất cả các nút menu và các phần nội dung
    const menuItems = document.querySelectorAll('.menu-item');
    const contentSections = document.querySelectorAll('.content-section');

    // Thêm sự kiện click cho từng mục menu
    menuItems.forEach(item => {
        item.addEventListener('click', function() {
            // 1. Xóa class 'active' khỏi tất cả các menu
            menuItems.forEach(m => m.classList.remove('active'));
            
            // 2. Ẩn tất cả các phần nội dung
            contentSections.forEach(section => {
                section.style.display = 'none';
                section.classList.remove('active-section');
            });

            // 3. Thêm class 'active' cho menu vừa được click
            this.classList.add('active');

            // 4. Hiển thị phần nội dung tương ứng dựa vào data-target
            const targetId = this.getAttribute('data-target');
            const targetSection = document.getElementById(targetId);
            if (targetSection) {
                targetSection.style.display = 'block';
                targetSection.classList.add('active-section');
            }
        });
    });
});