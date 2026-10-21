const productForm = document.getElementById('addProductForm');
const formMessage = document.getElementById('formMessage');

function showFormMessage(message, isError = false) {
    formMessage.textContent = message;
    formMessage.style.color = isError ? '#d9534f' : '#397000';
}

async function getErrorMessage(response) {
    const result = await response.json();
    return result.detail || 'Không thể xử lý yêu cầu.';
}

productForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const token = localStorage.getItem('token');

    if (!token) {
        showFormMessage('Vui lòng đăng nhập với tư cách người bán hoặc admin!', true);
        return;
    }

    const fileInput = document.getElementById('prodImage');
    if (!fileInput.files.length) {
        showFormMessage('Vui lòng chọn ảnh sản phẩm từ máy tính.', true);
        return;
    }

    const submitButton = productForm.querySelector('button[type="submit"]');
    submitButton.disabled = true;
    submitButton.textContent = 'Đang xử lý...';
    showFormMessage('');

    try {
        const imageForm = new FormData();
        imageForm.append('file', fileInput.files[0]);

        const uploadResponse = await fetch('/api/seller/upload-image', {
            method: 'POST',
            headers: { Authorization: `Bearer ${token}` },
            body: imageForm
        });
        if (!uploadResponse.ok) {
            throw new Error(await getErrorMessage(uploadResponse));
        }

        const { image_url: imageUrl } = await uploadResponse.json();
        const product = {
            name: document.getElementById('prodName').value.trim(),
            price: Number(document.getElementById('prodPrice').value),
            description: document.getElementById('prodDesc').value.trim(),
            image_url: imageUrl
        };

        const createResponse = await fetch('/api/seller/products', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`
            },
            body: JSON.stringify(product)
        });
        if (!createResponse.ok) {
            throw new Error(await getErrorMessage(createResponse));
        }

        productForm.reset();
        showFormMessage('Đăng bán sản phẩm thành công!');
        await loadProducts();
    } catch (error) {
        showFormMessage(error.message || 'Lỗi kết nối máy chủ.', true);
    } finally {
        submitButton.disabled = false;
        submitButton.textContent = 'Thêm Sản Phẩm';
    }
});

async function loadProducts() {
    const userId = localStorage.getItem('user_id');
    const role = localStorage.getItem('role');
    const list = document.getElementById('productList');

    if (!userId || (role !== 'seller' && role !== 'admin')) {
        list.textContent = 'Vui lòng đăng nhập bằng tài khoản người bán hoặc admin để xem sản phẩm.';
        return;
    }

    const fetchUrl = role === 'admin'
        ? '/api/seller/all_products'
        : `/api/seller/products/seller/${encodeURIComponent(userId)}`;

    try {
        const response = await fetch(fetchUrl);
        if (!response.ok) {
            throw new Error(await getErrorMessage(response));
        }

        const products = await response.json();
        list.replaceChildren();
        if (!products.length) {
            list.textContent = 'Bạn chưa đăng sản phẩm nào.';
            return;
        }

        products.forEach((product) => {
            const card = document.createElement('div');
            card.style.cssText = 'background:#fff;padding:20px;border-radius:8px;margin-bottom:15px;box-shadow:0 2px 5px rgba(0,0,0,0.1);display:flex;align-items:center;gap:20px;';

            const image = document.createElement('img');
            image.src = product.image_url;
            image.alt = product.name;
            image.style.cssText = 'width:100px;height:100px;object-fit:cover;border-radius:4px;';

            const details = document.createElement('div');
            details.style.flex = '1';

            const name = document.createElement('h3');
            name.textContent = product.name;
            name.style.cssText = 'color:#76b900;margin:0 0 5px;';

            const price = document.createElement('p');
            price.textContent = `Giá: ${Number(product.price).toLocaleString('vi-VN')} VNĐ`;
            price.style.cssText = 'font-weight:bold;margin:0 0 10px;';

            const description = document.createElement('p');
            description.textContent = product.description;
            description.style.cssText = 'color:#666;font-size:14px;margin:0;';

            const detailsButton = document.createElement('button');
            detailsButton.type = 'button';
            detailsButton.textContent = 'Chi tiết / Sửa';
            detailsButton.style.cssText = 'padding:10px 20px;background:#333;color:white;border:none;cursor:pointer;border-radius:4px;';
            detailsButton.addEventListener('click', () => {
                window.location.href = `../product/product-detail.html?id=${encodeURIComponent(product.id)}`;
            });

            details.append(name, price, description);
            card.append(image, details, detailsButton);
            list.append(card);
        });
    } catch (error) {
        list.textContent = error.message || 'Không thể tải danh sách sản phẩm.';
    }
}

document.addEventListener('DOMContentLoaded', loadProducts);
