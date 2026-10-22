document.addEventListener('DOMContentLoaded', () => {
    const token = localStorage.getItem('token');
    const role = localStorage.getItem('role');
    const userId = localStorage.getItem('user_id');
    
    if (!token || (role !== 'seller' && role !== 'admin')) {
        window.location.href = '../../index.html';
        return;
    }
    
    const storeName = localStorage.getItem('nvidiaStoreName') || localStorage.getItem('full_name');
    document.getElementById('storeNameDisplay').textContent = `Cửa Hàng: ${storeName}`;
    
    const menuItems = document.querySelectorAll('.menu-item');
    const contentSections = document.querySelectorAll('.content-section');
    menuItems.forEach(item => {
        item.addEventListener('click', function(e) {
            e.preventDefault();
            menuItems.forEach(m => m.classList.remove('active'));
            contentSections.forEach(section => section.classList.remove('active-section'));
            this.classList.add('active');
            const targetSection = document.getElementById(this.getAttribute('data-target'));
            if (targetSection) targetSection.classList.add('active-section');
        });
    });

    async function loadProducts() {
        try {
            const res = await fetch(`/api/seller/products/seller/${userId}`);
            const products = await res.json();
            document.getElementById('gpuCountText').textContent = products.length;
            const tbody = document.getElementById('gpuTableBody');
            tbody.innerHTML = '';
            products.forEach(p => {
                tbody.innerHTML += `
                    <tr>
                        <td><img src="${p.image_url}" style="width: 50px; height: 50px; object-fit: cover; border-radius: 4px;"></td>
                        <td><strong>${p.name}</strong></td>
                        <td style="color: #76b900; font-weight: bold;">${Number(p.price).toLocaleString('vi-VN')} đ</td>
                        <td>${p.description.substring(0, 40)}...</td>
                        <td>
                            <button onclick="alert('Tính năng sửa API đang cập nhật!')" style="padding: 6px 12px; background: #e3f2fd; color: #1565c0; border: none; border-radius: 4px; cursor: pointer; margin-right: 5px;">Sửa</button>
                        </td>
                    </tr>
                `;
            });
        } catch (e) { console.error("Lỗi tải sản phẩm", e); }
    }

    async function loadOrders() {
        try {
            const res = await fetch(`/api/seller/orders`, {
                headers: { 'Authorization': 'Bearer ' + token }
            });
            const orders = await res.json();
            document.getElementById('orderCountText').textContent = orders.length;
            const tbody = document.getElementById('orderTableBody');
            tbody.innerHTML = '';
            let totalRevenue = 0;
            orders.forEach(o => {
                totalRevenue += (o.price * o.quantity);
                tbody.innerHTML += `
                    <tr>
                        <td><strong>${o.customer_name}</strong></td>
                        <td>${o.phone}</td>
                        <td>${o.product_name} (x${o.quantity})</td>
                        <td style="color: #76b900; font-weight: bold;">${Number(o.price * o.quantity).toLocaleString('vi-VN')} đ</td>
                        <td><span class="badge-success">Đã xác nhận</span></td>
                    </tr>
                `;
            });
            document.getElementById('revenueText').textContent = totalRevenue.toLocaleString('vi-VN') + ' đ';
        } catch (e) { console.error("Lỗi tải đơn hàng", e); }
    }

    const modal = document.getElementById('addProductModal');
    document.getElementById('openAddModalBtn').onclick = () => modal.style.display = 'flex';
    document.getElementById('closeAddModalBtn').onclick = () => modal.style.display = 'none';

    document.getElementById('addProductForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const btn = document.getElementById('saveProductBtn');
        btn.disabled = true;
        btn.textContent = "Đang tải lên...";
        try {
            const fileInput = document.getElementById('gpuImage');
            const formData = new FormData();
            formData.append('file', fileInput.files[0]);
            
            const uploadRes = await fetch('/api/seller/upload-image', {
                method: 'POST',
                headers: { 'Authorization': 'Bearer ' + token },
                body: formData
            });
            const uploadData = await uploadRes.json();
            
            const productData = {
                name: document.getElementById('gpuName').value,
                price: parseFloat(document.getElementById('gpuPrice').value),
                description: document.getElementById('gpuDesc').value,
                image_url: uploadData.image_url
            };
            
            await fetch('/api/seller/products', {
                method: 'POST',
                headers: { 
                    'Content-Type': 'application/json',
                    'Authorization': 'Bearer ' + token 
                },
                body: JSON.stringify(productData)
            });
            
            modal.style.display = 'none';
            document.getElementById('addProductForm').reset();
            loadProducts();
        } catch (e) {
            alert("Lỗi khi thêm sản phẩm");
        } finally {
            btn.disabled = false;
            btn.textContent = "Lưu";
        }
    });

    loadProducts();
    loadOrders();
});