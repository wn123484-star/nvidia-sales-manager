document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('sellerRegisterForm');
    const termsCheckbox = document.getElementById('terms');
    const errorMessage = document.getElementById('errorMessage');

    form.addEventListener('submit', function (event) {

        errorMessage.style.display = 'none';
        errorMessage.textContent = '';

        if (!termsCheckbox.checked) {
            
            event.preventDefault();

            alert('LỖI: Bạn chưa đồng ý với Điều khoản sử dụng! Vui lòng tích chọn trước khi đăng ký.');

            errorMessage.textContent = '⚠️ Bạn phải đồng ý với Điều khoản sử dụng để tiếp tục!';
            errorMessage.style.display = 'block';

            return false;
        }

        event.preventDefault(); 
        alert('Đăng ký tài khoản người bán thành công!');
      
    });
});