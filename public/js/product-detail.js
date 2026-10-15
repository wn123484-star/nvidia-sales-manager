// Chọn sản phẩm từ liên kết; dùng cùng dữ liệu đang hiển thị trên trang chủ.
import {$, layoutReady, message, initializeCart, initializeFavorites} from './main.js';
import {products} from './home.js';

function initProductDetail() {
  initializeCart(products);
  initializeFavorites(products);
  const key = new URLSearchParams(location.search).get('id');
  const product = products.find(item => item.key === key);
  $('product-loading').hidden = true;
  if (!product) {
    $('product-not-found').hidden = false;
    document.title = 'Không tìm thấy sản phẩm – Nvidia';
    return;
  }
  document.title = `${product.name} – Nvidia`;
  $('breadcrumb-name').textContent = product.name;
  $('product-name').textContent = product.name;
  $('product-price').textContent = `${product.price} đ`;
  $('product-rating').textContent = product.rating;
  $('product-stars').setAttribute('aria-label', `Đánh giá ${product.rating} trên 5 sao`);
  $('product-sold').textContent = `Đã bán ${product.sold}`;
  $('product-description').textContent = product.description;
  $('product-image').classList.add(`product-${product.category || product.key}`);
  $('product-image').setAttribute('aria-label', product.name);
  $('product-add-cart').dataset.addToCart = product.key;
  $('product-detail').hidden = false;
}

layoutReady.then(initProductDetail).catch(() => {
  $('product-loading').hidden = true;
  message('Không tải được thông tin sản phẩm. Hãy tải lại trang.', true);
});
