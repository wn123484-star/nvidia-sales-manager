document.addEventListener('DOMContentLoaded', loadProduct);

let currentProduct = null;

async function loadProduct() {
    const params = new URLSearchParams(window.location.search);
    const id = params.get('id');
    if (!id) {
        document.getElementById('productContent').innerHTML = '<h2 style="text-align: center; width: 100%;">Không tìm thấy sản phẩm!</h2>';
        return;
    }

    try {
        const response = await fetch(`/api/seller/product/${id}`);
        if (response.ok) {
            currentProduct = await response.json();
            renderProduct();
        } else {
            document.getElementById('productContent').innerHTML = '<h2 style="text-align: center; width: 100%;">Sản phẩm không tồn tại!</h2>';
        }
    } catch (err) {
        console.error(err);
    }
}

function renderProduct() {
    const role = localStorage.getItem('role');
    const userId = parseInt(localStorage.getItem('user_id'));
    const isAdminOrOwner = role === 'admin' || (role === 'seller' && currentProduct.seller_id === userId);

    const content = document.getElementById('productContent');
    content.innerHTML = `
        <div class="product-image" style="flex: 1; text-align: center; background: #fff; border-radius: 8px; padding: 10px;">
            <img src="${currentProduct.image_url}" alt="${currentProduct.name}" style="width: 100%; border-radius: 8px; object-fit: contain; max-height: 450px;">
        </div>
        <div class="product-info" id="viewMode" style="flex: 1;">
            <h1>${currentProduct.name}</h1>
            <p class="price">${currentProduct.price} VNĐ</p>
            <p class="desc">${currentProduct.description}</p>
            <button id="addToCartBtn" class="buy-btn" style="width: 100%; margin-bottom: 10px;">Thêm vào giỏ hàng</button>
            ${isAdminOrOwner ? `<button onclick="toggleEditMode()" style="width: 100%; background: #f0ad4e;" class="buy-btn">Chỉnh sửa sản phẩm</button>` : ''}
        </div>
        
        ${isAdminOrOwner ? `
        <div class="product-info" id="editMode" style="display: none; flex: 1;">
            <h2 style="margin-top: 0; color: #76b900;">Chỉnh sửa thông tin</h2>
            <label style="font-weight: bold; display: block; margin-top: 10px;">Tên sản phẩm</label>
            <input type="text" id="editName" value="${currentProduct.name}" style="width:100%; padding:10px; margin-bottom:10px; border: 1px solid #ccc; border-radius: 4px; box-sizing: border-box;">
            
            <label style="font-weight: bold; display: block;">Giá (VNĐ)</label>
            <input type="number" id="editPrice" value="${currentProduct.price}" style="width:100%; padding:10px; margin-bottom:10px; border: 1px solid #ccc; border-radius: 4px; box-sizing: border-box;">
            
            <label style="font-weight: bold; display: block;">Ảnh mới (Bỏ trống nếu giữ nguyên)</label>
            <input type="file" id="editImageFile" accept="image/*" style="width:100%; padding:10px; margin-bottom:10px; border: 1px solid #ccc; border-radius: 4px; box-sizing: border-box; background: #f9f9f9;">
            
            <label style="font-weight: bold; display: block;">Mô tả</label>
            <textarea id="editDesc" style="width:100%; padding:10px; margin-bottom:15px; height:100px; border: 1px solid #ccc; border-radius: 4px; box-sizing: border-box;">${currentProduct.description}</textarea>
            
            <button onclick="saveProduct()" class="buy-btn" style="width: 100%; background: #28a745; margin-bottom: 10px;" id="saveEditBtn">Lưu thay đổi</button>
            <button onclick="toggleEditMode()" class="buy-btn" style="width: 100%; background: #ccc; color: black;">Hủy</button>
        </div>
        ` : ''}
    `;

    document.getElementById('addToCartBtn')?.addEventListener('click', () => {
        if (!localStorage.getItem('token')) {
            alert('Vui lòng đăng nhập để mua hàng!');
            window.location.href = '../home_auth/auth.html';
        } else {
            try {
                addProductToCart(currentProduct);
                alert('Đã thêm sản phẩm vào giỏ hàng!');
            } catch (error) {
                alert(error.message || 'Không thể thêm sản phẩm vào giỏ hàng.');
            }
        }
    });
}

function toggleEditMode() {
    const view = document.getElementById('viewMode');
    const edit = document.getElementById('editMode');
    if (view.style.display === 'none') {
        view.style.display = 'block';
        edit.style.display = 'none';
    } else {
        view.style.display = 'none';
        edit.style.display = 'block';
    }
}

async function saveProduct() {
    const token = localStorage.getItem('token');
    let imageUrl = currentProduct.image_url;
    
    const saveBtn = document.getElementById('saveEditBtn');
    saveBtn.innerText = 'Đang lưu...';
    saveBtn.disabled = true;

    const fileInput = document.getElementById('editImageFile');
    if (fileInput.files.length > 0) {
        const formData = new FormData();
        formData.append('file', fileInput.files[0]);
        try {
            const uploadRes = await fetch('/api/seller/upload-image', {
                method: 'POST',
                headers: { 'Authorization': 'Bearer ' + token },
                body: formData
            });
            if (uploadRes.ok) {
                const uploadData = await uploadRes.json();
                imageUrl = uploadData.image_url;
            }
        } catch (e) {
            alert('Lỗi upload ảnh mới, vẫn giữ nguyên ảnh cũ.');
        }
    }

    const data = {
        name: document.getElementById('editName').value,
        price: parseFloat(document.getElementById('editPrice').value),
        description: document.getElementById('editDesc').value,
        image_url: imageUrl
    };

    try {
        const response = await fetch(`/api/seller/products/${currentProduct.id}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer ' + token
            },
            body: JSON.stringify(data)
        });
        
        saveBtn.innerText = 'Lưu thay đổi';
        saveBtn.disabled = false;

        if (response.ok) {
            alert('Cập nhật sản phẩm thành công!');
            loadProduct(); 
        } else {
            const res = await response.json();
            alert('Lỗi: ' + res.detail);
        }
    } catch (err) {
        alert('Lỗi kết nối máy chủ!');
        saveBtn.innerText = 'Lưu thay đổi';
        saveBtn.disabled = false;
    }
}