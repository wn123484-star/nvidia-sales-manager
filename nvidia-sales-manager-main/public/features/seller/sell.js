document.addEventListener('DOMContentLoaded', () => {
    const token = localStorage.getItem('token');
    const role = localStorage.getItem('role');
    
    if (!token || (role !== 'seller' && role !== 'admin')) {
        alert('Bạn cần có quyền người bán để truy cập trang này!');
        window.location.href = '../home_auth/auth.html';
        return;
    }

    const sellForm = document.getElementById('sellForm');
    
    sellForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const submitBtn = document.getElementById('submitSellBtn');
        submitBtn.disabled = true;
        submitBtn.textContent = 'Đang tải dữ liệu lên...';
        
        try {
            const fileInput = document.getElementById('productImage');
            const formData = new FormData();
            formData.append('file', fileInput.files[0]);
            
            const uploadRes = await fetch('/api/seller/upload-image', {
                method: 'POST',
                headers: { 'Authorization': 'Bearer ' + token },
                body: formData
            });
            
            if (!uploadRes.ok) {
                throw new Error('Đã xảy ra lỗi khi tải ảnh lên hệ thống!');
            }
            const uploadData = await uploadRes.json();
            
            const productData = {
                name: document.getElementById('productName').value,
                price: parseFloat(document.getElementById('productPrice').value),
                description: document.getElementById('productDesc').value,
                image_url: uploadData.image_url
            };
            
            const productRes = await fetch('/api/seller/products', {
                method: 'POST',
                headers: { 
                    'Content-Type': 'application/json',
                    'Authorization': 'Bearer ' + token 
                },
                body: JSON.stringify(productData)
            });
            
            if (!productRes.ok) {
                throw new Error('Không thể lưu sản phẩm, vui lòng thử lại!');
            }
            
            alert('Sản phẩm đã được đăng bán thành công!');
            window.location.href = 'seller-dashboard.html';
            
        } catch (error) {
            alert(error.message);
            submitBtn.disabled = false;
            submitBtn.textContent = 'Xác Nhận Đăng Bán';
        }
    });
});