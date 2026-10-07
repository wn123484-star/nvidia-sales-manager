// Dữ liệu sản phẩm minh họa và các tương tác riêng của trang chủ.
import {$, icon, openUpgrade, layoutReady} from './main.js';

export const products = [
  {key:'headphones', name:'Tai nghe không dây', price:'590.000', old:'850.000', rating:'4,8', sold:320, discount:30, description:'Tai nghe chụp tai màu đen, phù hợp để nghe nhạc và sử dụng hằng ngày.'},
  {key:'keyboard', name:'Bàn phím cơ', price:'890.000', old:'1.190.000', rating:'4,9', sold:185, discount:25, description:'Bàn phím cơ với đèn nhiều màu, dành cho góc học tập, làm việc và giải trí.'},
  {key:'mouse', name:'Chuột không dây', price:'249.000', old:'310.000', rating:'4,7', sold:540, discount:20, description:'Chuột không dây màu đen, thiết kế gọn gàng cho bàn máy tính.'},
  {key:'speaker', name:'Loa Bluetooth', price:'450.000', old:'690.000', rating:'4,8', sold:210, discount:35, description:'Loa Bluetooth nhỏ gọn với quai cầm, thuận tiện mang theo khi di chuyển.'},
  {key:'bag', name:'Balo thời trang', price:'320.000', rating:'4,6', sold:156, description:'Balo màu đen với nhiều ngăn, phù hợp mang đồ dùng đi học hoặc đi làm.'},
  {key:'watch', name:'Đồng hồ thông minh', price:'1.290.000', rating:'4,9', sold:98, description:'Đồng hồ thông minh mặt vuông với dây màu đen và màn hình hiển thị nhiều màu.'},
  {key:'bottle', name:'Bình giữ nhiệt', price:'189.000', rating:'4,8', sold:425, description:'Bình giữ nhiệt màu xanh với nắp kim loại và quai xách, tiện mang theo hằng ngày.'},
  {key:'shoe', name:'Giày thể thao', price:'650.000', rating:'4,7', sold:267, description:'Giày thể thao màu trắng với chi tiết đen, dễ phối cùng trang phục hằng ngày.'}
];

function productCard(product, {flash = false, rank = 0} = {}) {
  const href = `./product-detail.html?id=${encodeURIComponent(product.key)}`;
  const badge = flash ? `<span class="product-badge">-${product.discount}%</span>` : rank && rank <= 3 ? `<span class="product-badge top">TOP ${rank}</span>` : '';
  return `<article class="product-card">
    ${badge}<button type="button" class="product-favorite" data-upgrade="Yêu thích" aria-label="Yêu thích ${product.name}">${icon('heart')}</button>
    <a href="${href}" class="product-image product-${product.key}" aria-label="Xem ${product.name}"></a>
    <h3><a href="${href}">${product.name}</a></h3>
    <p class="price">${flash ? `<del class="old-price">${product.old} đ</del>` : ''}${product.price} đ</p>
    ${flash ? '<p class="flash-progress">Đã bán 80/100<meter min="0" max="100" value="80" aria-label="Đã bán 80 trên 100"></meter></p>' : `<p class="product-rating"><span class="stars" aria-label="Đánh giá ${product.rating} trên 5 sao">★★★★★</span><strong>${product.rating}</strong><span class="sold">Đã bán ${product.sold}</span></p>`}
    <button type="button" class="add-cart" data-upgrade="Thêm vào giỏ hàng" aria-label="Thêm ${product.name} vào giỏ">${icon('cart')}Thêm vào giỏ</button>
  </article>`;
}

function initHome() {
  $('flash-products').innerHTML = products.slice(0, 4).map(product => productCard(product, {flash:true})).join('');
  $('suggested-products').innerHTML = products.map(product => productCard(product)).join('');
  $('bestseller-products').innerHTML = [0, 1, 5, 2, 7].map((index, rank) => productCard(products[index], {rank:rank + 1})).join('');
  $('newsletter-form').onsubmit = event => {
    event.preventDefault();
    openUpgrade('Đăng ký nhận tin');
  };
}

// Trang chi tiết nhập cùng mảng dữ liệu, nhưng chỉ trang chủ cần render lưới.
if (document.body.dataset.page === 'home') layoutReady.then(initHome).catch(() => {});
