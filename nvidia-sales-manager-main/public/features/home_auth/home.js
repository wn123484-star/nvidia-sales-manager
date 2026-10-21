document.addEventListener('DOMContentLoaded', () => {
    loadAllProducts();
});

async function loadAllProducts() {
    try {
        const response = await fetch('/api/seller/all_products');
        if (response.ok) {
            const products = await response.json();
            const grid = document.getElementById('productGrid');
            
            grid.style.display = 'flex';
            grid.style.flexWrap = 'wrap';
            grid.style.justifyContent = 'center';
            grid.style.gap = '30px';
            grid.style.marginTop = '30px';

            if (!products || products.length === 0) {
                grid.innerHTML = '<p style="width: 100%; text-align: center; font-size: 18px; color: #666;">Chưa có sản phẩm nào đang bán.</p>';
                return;
            }

            grid.innerHTML = products.map(p => `
                <div class="product-card" style="display: flex; flex-direction: column; justify-content: space-between; width: 300px; background: #fff; padding: 20px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); transition: transform 0.3s;">
                    <div>
                        <img src="${p.image_url}" alt="${p.name}" style="width: 100%; border-radius: 4px; height: 200px; object-fit: contain; background-color: #fff;">
                        <h3 style="color: #76b900; margin: 15px 0 10px 0;">${p.name}</h3>
                        <p style="color: #333; font-weight: bold; font-size: 20px; margin: 0;">${p.price} VNĐ</p>
                    </div>
                    <div style="margin-top: 20px;">
                        <button onclick="window.location.href='../product/product-detail.html?id=${p.id}'" style="width: 100%; padding: 12px; background: #000; color: #76b900; border: none; border-radius: 4px; cursor: pointer; font-weight: bold; font-size: 16px; transition: background 0.3s;" onmouseover="this.style.background='#333'" onmouseout="this.style.background='#000'">Xem chi tiết</button>
                    </div>
                </div>
            `).join('');
        } else {
            document.getElementById('productGrid').innerHTML = '<p style="text-align:center; width:100%;">Lỗi khi tải dữ liệu sản phẩm.</p>';
        }
    } catch (error) {
        document.getElementById('productGrid').innerHTML = '<p style="text-align:center; width:100%;">Không thể kết nối đến máy chủ.</p>';
    }
}