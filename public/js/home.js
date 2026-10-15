// Dữ liệu sản phẩm minh họa và các tương tác riêng của trang chủ.
import {$, icon, openUpgrade, layoutReady, initializeCart, initializeFavorites, refreshFavoriteButtons} from './main.js';

export const products = [
  {key:'headphones', name:'Tai nghe không dây', price:'590.000', old:'850.000', rating:'4,8', sold:320, discount:30, description:'Tai nghe chụp tai màu đen, phù hợp để nghe nhạc và sử dụng hằng ngày.'},
  {key:'keyboard', name:'Bàn phím cơ', price:'890.000', old:'1.190.000', rating:'4,9', sold:185, discount:25, description:'Bàn phím cơ với đèn nhiều màu, dành cho góc học tập, làm việc và giải trí.'},
  {key:'mouse', name:'Chuột không dây', price:'249.000', old:'310.000', rating:'4,7', sold:540, discount:20, description:'Chuột không dây màu đen, thiết kế gọn gàng cho bàn máy tính.'},
  {key:'speaker', name:'Loa Bluetooth', price:'450.000', old:'690.000', rating:'4,8', sold:210, discount:35, description:'Loa Bluetooth nhỏ gọn với quai cầm, thuận tiện mang theo khi di chuyển.'},
  {key:'bag', name:'Balo thời trang', price:'320.000', rating:'4,6', sold:156, description:'Balo màu đen với nhiều ngăn, phù hợp mang đồ dùng đi học hoặc đi làm.'},
  {key:'watch', name:'Đồng hồ thông minh', price:'1.290.000', rating:'4,9', sold:98, description:'Đồng hồ thông minh mặt vuông với dây màu đen và màn hình hiển thị nhiều màu.'},
  {key:'bottle', name:'Bình giữ nhiệt', price:'189.000', rating:'4,8', sold:425, description:'Bình giữ nhiệt màu xanh với nắp kim loại và quai xách, tiện mang theo hằng ngày.'},
  {key:'shoe', name:'Giày thể thao', price:'650.000', rating:'4,7', sold:267, description:'Giày thể thao màu trắng với chi tiết đen, dễ phối cùng trang phục hằng ngày.'},
  {key:'headphones-2', category:'headphones', name:'Tai nghe Bluetooth chụp tai', price:'790.000', rating:'4,8', sold:142, description:'Tai nghe Bluetooth chụp tai êm ái, pin lâu, phù hợp nghe nhạc và làm việc.'},
  {key:'keyboard-2', category:'keyboard', name:'Bàn phím không dây', price:'590.000', rating:'4,7', sold:203, description:'Bàn phím không dây thiết kế gọn nhẹ, tiện dùng cho máy tính và máy tính bảng.'},
  {key:'mouse-2', category:'mouse', name:'Chuột gaming RGB', price:'399.000', rating:'4,8', sold:318, description:'Chuột gaming có đèn RGB, cảm biến nhạy và thiết kế thoải mái khi sử dụng.'},
  {key:'speaker-2', category:'speaker', name:'Loa mini Bluetooth', price:'290.000', rating:'4,6', sold:176, description:'Loa mini Bluetooth nhỏ gọn, âm thanh rõ và dễ dàng mang theo.'},
  {key:'bag-2', category:'bag', name:'Balo laptop chống nước', price:'450.000', rating:'4,8', sold:124, description:'Balo laptop có ngăn chống sốc và chất liệu hạn chế thấm nước.'},
  {key:'watch-2', category:'watch', name:'Đồng hồ dây thể thao', price:'890.000', rating:'4,7', sold:86, description:'Đồng hồ dây thể thao nhẹ, dễ xem giờ và phù hợp sử dụng hằng ngày.'},
  {key:'bottle-2', category:'bottle', name:'Bình nước thể thao', price:'159.000', rating:'4,7', sold:291, description:'Bình nước thể thao có nắp bật tiện lợi, phù hợp mang theo khi tập luyện.'},
  {key:'shoe-2', category:'shoe', name:'Giày sneaker năng động', price:'720.000', rating:'4,8', sold:193, description:'Giày sneaker đế êm, kiểu dáng năng động phù hợp đi học và đi chơi.'},
  {key:'headphones-3', category:'headphones', name:'Tai nghe chụp tai chống ồn', price:'1.090.000', old:'1.390.000', rating:'4,9', sold:276, discount:22, description:'Tai nghe chụp tai đệm êm, hỗ trợ giảm tiếng ồn khi làm việc và di chuyển.'},
  {key:'headphones-4', category:'headphones', name:'Tai nghe gaming có mic', price:'690.000', rating:'4,7', sold:231, description:'Tai nghe gaming có micro linh hoạt, âm thanh rõ cho chơi game và trò chuyện.'},
  {key:'headphones-5', category:'headphones', name:'Tai nghe in-ear có dây', price:'199.000', rating:'4,6', sold:384, description:'Tai nghe in-ear nhỏ gọn, kết nối có dây tiện dùng với thiết bị tương thích.'},
  {key:'headphones-6', category:'headphones', name:'Tai nghe thể thao Bluetooth', price:'490.000', old:'650.000', rating:'4,8', sold:167, discount:25, description:'Tai nghe Bluetooth gọn nhẹ, ôm tai chắc chắn khi tập luyện.'},
  {key:'headphones-7', category:'headphones', name:'Tai nghe chụp tai màu kem', price:'850.000', rating:'4,8', sold:118, description:'Tai nghe chụp tai màu kem với thiết kế tối giản, phù hợp nghe nhạc hằng ngày.'},
  {key:'keyboard-3', category:'keyboard', name:'Bàn phím cơ mini RGB', price:'1.090.000', old:'1.390.000', rating:'4,9', sold:242, discount:22, description:'Bàn phím cơ kích thước gọn, có đèn RGB và phím bấm phản hồi tốt.'},
  {key:'keyboard-4', category:'keyboard', name:'Bàn phím văn phòng yên tĩnh', price:'349.000', rating:'4,7', sold:356, description:'Bàn phím gõ êm, bố cục đầy đủ cho nhu cầu học tập và làm việc.'},
  {key:'keyboard-5', category:'keyboard', name:'Bàn phím gaming có dây', price:'690.000', rating:'4,8', sold:204, description:'Bàn phím gaming có dây với đèn nền và thiết kế chắc chắn.'},
  {key:'keyboard-6', category:'keyboard', name:'Bàn phím Bluetooth đa thiết bị', price:'790.000', old:'990.000', rating:'4,8', sold:139, discount:20, description:'Bàn phím Bluetooth chuyển đổi linh hoạt giữa máy tính bảng và máy tính.'},
  {key:'keyboard-7', category:'keyboard', name:'Bàn phím cơ switch đỏ', price:'1.290.000', rating:'4,9', sold:96, description:'Bàn phím cơ switch đỏ cho thao tác nhanh và cảm giác gõ mượt.'},
  {key:'mouse-3', category:'mouse', name:'Chuột công thái học không dây', price:'590.000', old:'790.000', rating:'4,8', sold:267, discount:25, description:'Chuột không dây dáng công thái học, hỗ trợ cầm nắm thoải mái.'},
  {key:'mouse-4', category:'mouse', name:'Chuột văn phòng Bluetooth', price:'299.000', rating:'4,7', sold:412, description:'Chuột Bluetooth nhỏ gọn, kết nối nhanh cho bàn làm việc gọn gàng.'},
  {key:'mouse-5', category:'mouse', name:'Chuột gaming có dây', price:'499.000', rating:'4,8', sold:286, description:'Chuột gaming có dây với độ nhạy điều chỉnh được và kiểu dáng vừa tay.'},
  {key:'mouse-6', category:'mouse', name:'Chuột không dây sạc lại', price:'390.000', old:'520.000', rating:'4,7', sold:193, discount:25, description:'Chuột không dây có thể sạc lại, tiện dùng ở nhà và văn phòng.'},
  {key:'mouse-7', category:'mouse', name:'Chuột mini du lịch', price:'179.000', rating:'4,6', sold:328, description:'Chuột mini nhẹ, dễ cất trong túi và mang theo khi đi công tác.'},
  {key:'speaker-3', category:'speaker', name:'Loa Bluetooth chống nước', price:'790.000', old:'990.000', rating:'4,9', sold:219, discount:20, description:'Loa Bluetooth nhỏ gọn, thiết kế chống nước phù hợp sử dụng ngoài trời.'},
  {key:'speaker-4', category:'speaker', name:'Loa máy tính stereo', price:'550.000', rating:'4,7', sold:174, description:'Loa stereo cho máy tính, phù hợp nghe nhạc và xem phim tại nhà.'},
  {key:'speaker-5', category:'speaker', name:'Loa mini để bàn', price:'320.000', rating:'4,6', sold:263, description:'Loa để bàn nhỏ gọn, dễ bố trí cạnh máy tính hoặc màn hình.'},
  {key:'speaker-6', category:'speaker', name:'Loa karaoke Bluetooth', price:'1.190.000', old:'1.490.000', rating:'4,8', sold:111, discount:20, description:'Loa Bluetooth công suất lớn, có micro đi kèm cho những buổi tụ họp.'},
  {key:'speaker-7', category:'speaker', name:'Loa Bluetooth pin lâu', price:'690.000', rating:'4,8', sold:145, description:'Loa Bluetooth dễ mang theo, pin lâu cho các chuyến đi ngắn.'},
  {key:'bag-3', category:'bag', name:'Balo laptop 15 inch', price:'590.000', old:'750.000', rating:'4,8', sold:231, discount:21, description:'Balo có ngăn đệm bảo vệ laptop 15 inch và nhiều ngăn phụ tiện dụng.'},
  {key:'bag-4', category:'bag', name:'Balo du lịch gọn nhẹ', price:'690.000', rating:'4,7', sold:178, description:'Balo dung tích rộng, trọng lượng nhẹ, phù hợp cho chuyến đi cuối tuần.'},
  {key:'bag-5', category:'bag', name:'Túi đeo chéo đa năng', price:'290.000', rating:'4,6', sold:305, description:'Túi đeo chéo nhỏ gọn với ngăn chứa tiện lợi cho vật dụng cá nhân.'},
  {key:'bag-6', category:'bag', name:'Balo chống sốc cao cấp', price:'790.000', old:'990.000', rating:'4,9', sold:127, discount:20, description:'Balo có lớp đệm chống sốc và chất liệu bền, phù hợp mang thiết bị điện tử.'},
  {key:'bag-7', category:'bag', name:'Balo thời trang màu xanh', price:'420.000', rating:'4,7', sold:164, description:'Balo màu xanh kiểu dáng trẻ trung, có ngăn chính rộng và ngăn phụ phía trước.'},
  {key:'watch-3', category:'watch', name:'Đồng hồ thông minh GPS', price:'1.790.000', old:'2.190.000', rating:'4,9', sold:153, discount:18, description:'Đồng hồ thông minh theo dõi hoạt động thể thao và định vị GPS.'},
  {key:'watch-4', category:'watch', name:'Đồng hồ thông minh mặt tròn', price:'1.490.000', rating:'4,8', sold:132, description:'Đồng hồ mặt tròn thanh lịch với thông báo cuộc gọi và tin nhắn.'},
  {key:'watch-5', category:'watch', name:'Đồng hồ theo dõi sức khỏe', price:'990.000', rating:'4,7', sold:204, description:'Đồng hồ theo dõi bước chân, giấc ngủ và các hoạt động hằng ngày.'},
  {key:'watch-6', category:'watch', name:'Đồng hồ thông minh AMOLED', price:'1.890.000', old:'2.290.000', rating:'4,9', sold:98, discount:17, description:'Đồng hồ thông minh màn hình AMOLED sắc nét, dây đeo êm nhẹ.'},
  {key:'watch-7', category:'watch', name:'Đồng hồ thông minh trẻ em', price:'890.000', rating:'4,6', sold:76, description:'Đồng hồ thông minh dễ sử dụng với dây đeo mềm và nhiều màu sắc.'},
  {key:'bottle-3', category:'bottle', name:'Bình giữ nhiệt inox 750 ml', price:'290.000', old:'360.000', rating:'4,8', sold:319, discount:19, description:'Bình inox dung tích lớn, giữ nóng lạnh và thuận tiện mang theo.'},
  {key:'bottle-4', category:'bottle', name:'Bình nước thể thao có ống hút', price:'220.000', rating:'4,7', sold:274, description:'Bình thể thao có ống hút bật mở, tiện bổ sung nước khi vận động.'},
  {key:'bottle-5', category:'bottle', name:'Ly giữ nhiệt có quai', price:'249.000', rating:'4,8', sold:347, description:'Ly giữ nhiệt có quai cầm chắc chắn, phù hợp dùng ở văn phòng.'},
  {key:'bottle-6', category:'bottle', name:'Bình giữ nhiệt nắp bật', price:'320.000', old:'400.000', rating:'4,8', sold:186, discount:20, description:'Bình giữ nhiệt nắp bật tiện dụng, thiết kế kín hạn chế rò rỉ.'},
  {key:'bottle-7', category:'bottle', name:'Bình nước nhựa Tritan', price:'169.000', rating:'4,6', sold:401, description:'Bình nước nhẹ bằng nhựa Tritan, có vạch chia dung tích dễ theo dõi.'},
  {key:'shoe-3', category:'shoe', name:'Giày chạy bộ đế êm', price:'890.000', old:'1.090.000', rating:'4,9', sold:287, discount:18, description:'Giày chạy bộ đế nhẹ và êm, hỗ trợ vận động thoải mái mỗi ngày.'},
  {key:'shoe-4', category:'shoe', name:'Giày sneaker cổ thấp', price:'590.000', rating:'4,7', sold:334, description:'Giày sneaker cổ thấp kiểu dáng đơn giản, dễ phối đồ hằng ngày.'},
  {key:'shoe-5', category:'shoe', name:'Giày tập luyện đa năng', price:'750.000', rating:'4,8', sold:216, description:'Giày tập luyện đế bám tốt, phù hợp cho nhiều hoạt động thể thao.'},
  {key:'shoe-6', category:'shoe', name:'Giày thể thao nhẹ', price:'690.000', old:'850.000', rating:'4,8', sold:195, discount:19, description:'Giày thể thao trọng lượng nhẹ, thân thoáng khí cho bước đi dễ chịu.'},
  {key:'shoe-7', category:'shoe', name:'Giày sneaker trắng cổ điển', price:'820.000', rating:'4,9', sold:143, description:'Giày sneaker trắng phong cách cổ điển, dễ kết hợp với trang phục thường ngày.'}
];

function productCard(product, {flash = false, rank = 0} = {}) {
  const href = `./product-detail.html?id=${encodeURIComponent(product.key)}`;
  const badge = flash ? `<span class="product-badge">-${product.discount}%</span>` : rank && rank <= 3 ? `<span class="product-badge top">TOP ${rank}</span>` : '';
  return `<article class="product-card">
    ${badge}<button type="button" class="product-favorite" data-favorite="${product.key}" aria-pressed="false" aria-label="Thêm ${product.name} vào mục yêu thích">${icon('heart')}</button>
    <a href="${href}" class="product-image product-${product.category || product.key}" aria-label="Xem ${product.name}"></a>
    <h3><a href="${href}">${product.name}</a></h3>
    <p class="price">${flash ? `<del class="old-price">${product.old} đ</del>` : ''}${product.price} đ</p>
    ${flash ? '<p class="flash-progress">Đã bán 80/100<meter min="0" max="100" value="80" aria-label="Đã bán 80 trên 100"></meter></p>' : `<p class="product-rating"><span class="stars" aria-label="Đánh giá ${product.rating} trên 5 sao">★★★★★</span><strong>${product.rating}</strong><span class="sold">Đã bán ${product.sold}</span></p>`}
    <button type="button" class="add-cart" data-add-to-cart="${product.key}" aria-label="Thêm ${product.name} vào giỏ">${icon('cart')}Thêm vào giỏ</button>
  </article>`;
}

function initBannerCarousel() {
  const originalBanner = document.querySelector('.sale-banner');
  const carousel = document.createElement('section');
  carousel.className = 'banner-carousel';
  carousel.setAttribute('role', 'region');
  carousel.setAttribute('aria-roledescription', 'carousel');
  carousel.setAttribute('aria-label', 'Ưu đãi nổi bật');

  const track = document.createElement('div');
  track.className = 'banner-track';
  track.setAttribute('aria-live', 'off');
  originalBanner.replaceWith(carousel);
  carousel.append(track);
  originalBanner.classList.add('banner-slide');
  track.append(originalBanner);

  const keyboardSlide = document.createElement('a');
  keyboardSlide.className = 'banner-slide banner-slide-keyboard';
  keyboardSlide.href = './index.html?category=keyboard';
  keyboardSlide.setAttribute('aria-label', 'Xem danh mục bàn phím');
  keyboardSlide.innerHTML = '<span class="banner-copy"><span class="banner-eyebrow">ƯU ĐÃI CÔNG NGHỆ</span><strong>Nâng cấp góc làm việc</strong><span>Bàn phím chất lượng, giá tốt mỗi ngày</span><span class="banner-cta">Khám phá bàn phím</span></span><span class="banner-product product-image product-keyboard" aria-hidden="true"></span>';

  const shoeSlide = document.createElement('a');
  shoeSlide.className = 'banner-slide banner-slide-shoes';
  shoeSlide.href = './index.html?category=shoe';
  shoeSlide.setAttribute('aria-label', 'Xem danh mục giày thể thao');
  shoeSlide.innerHTML = '<span class="banner-copy"><span class="banner-eyebrow">BỘ SƯU TẬP MỚI</span><strong>Sẵn sàng vận động</strong><span>Giày thể thao êm nhẹ cho mỗi ngày</span><span class="banner-cta">Khám phá giày</span></span><span class="banner-product product-image product-shoe" aria-hidden="true"></span>';
  track.append(keyboardSlide, shoeSlide);

  const controls = document.createElement('div');
  controls.className = 'banner-controls';
  controls.innerHTML = `<button type="button" class="banner-arrow banner-previous" aria-label="Banner trước">${icon('arrow')}</button><div class="banner-indicators" aria-label="Chọn banner"></div><button type="button" class="banner-arrow banner-next" aria-label="Banner tiếp theo">${icon('arrow')}</button><button type="button" class="banner-toggle">Tạm dừng</button>`;
  carousel.append(controls);

  const slides = [...track.children];
  const indicators = controls.querySelector('.banner-indicators');
  let activeIndex = 0;
  let timerId;
  let userPaused = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let interactionPaused = false;
  const toggle = controls.querySelector('.banner-toggle');

  const startTimer = () => {
    window.clearInterval(timerId);
    if (userPaused || interactionPaused || document.hidden) return;
    timerId = window.setInterval(() => showSlide(activeIndex + 1), 5000);
  };
  const showSlide = index => {
    activeIndex = (index + slides.length) % slides.length;
    track.style.transform = `translateX(-${activeIndex * 100}%)`;
    slides.forEach((slide, slideIndex) => {
      const isActive = slideIndex === activeIndex;
      slide.setAttribute('aria-hidden', String(!isActive));
      slide.inert = !isActive;
    });
    [...indicators.children].forEach((indicator, indicatorIndex) => {
      if (indicatorIndex === activeIndex) indicator.setAttribute('aria-current', 'true');
      else indicator.removeAttribute('aria-current');
    });
    startTimer();
  };

  slides.forEach((_, index) => {
    const indicator = document.createElement('button');
    indicator.type = 'button';
    indicator.className = 'banner-indicator';
    indicator.setAttribute('aria-label', `Chuyển đến banner ${index + 1}`);
    indicator.addEventListener('click', () => showSlide(index));
    indicators.append(indicator);
  });
  controls.querySelector('.banner-previous').addEventListener('click', () => showSlide(activeIndex - 1));
  controls.querySelector('.banner-next').addEventListener('click', () => showSlide(activeIndex + 1));
  toggle.textContent = userPaused ? 'Phát' : 'Tạm dừng';
  toggle.setAttribute('aria-label', userPaused ? 'Tiếp tục tự động chuyển banner' : 'Tạm dừng tự động chuyển banner');
  toggle.addEventListener('click', () => {
    userPaused = !userPaused;
    toggle.textContent = userPaused ? 'Phát' : 'Tạm dừng';
    toggle.setAttribute('aria-label', userPaused ? 'Tiếp tục tự động chuyển banner' : 'Tạm dừng tự động chuyển banner');
    startTimer();
  });
  carousel.addEventListener('mouseenter', () => { interactionPaused = true; startTimer(); });
  carousel.addEventListener('mouseleave', () => { interactionPaused = false; startTimer(); });
  carousel.addEventListener('focusin', () => { interactionPaused = true; startTimer(); });
  carousel.addEventListener('focusout', event => {
    if (!carousel.contains(event.relatedTarget)) {
      interactionPaused = false;
      startTimer();
    }
  });
  document.addEventListener('visibilitychange', startTimer);
  showSlide(0);
}

function initHome() {
  initBannerCarousel();
  initializeCart(products);
  initializeFavorites(products);
  const flashProducts = products.filter(product => product.discount);
  const renderSuggestions = list => {
    $('suggested-products').innerHTML = list.map(product => productCard(product)).join('');
    refreshFavoriteButtons();
  };
  const setSuggestionTitle = title => $('suggestion-title').textContent = title;
  $('flash-products').innerHTML = flashProducts.slice(0, 4).map(product => productCard(product, {flash:true})).join('');
  renderSuggestions(products.filter(product => !product.category));
  $('bestseller-products').innerHTML = [0, 1, 5, 2, 7].map((index, rank) => productCard(products[index], {rank:rank + 1})).join('');
  refreshFavoriteButtons();
  document.querySelector('[data-view-all="flash"]').addEventListener('click', () => {
    $('flash-products').innerHTML = flashProducts.map(product => productCard(product, {flash:true})).join('');
    refreshFavoriteButtons();
    $('flash-products').scrollIntoView({behavior:'smooth', block:'center'});
  });
  document.querySelector('[data-view-all="suggested"]').addEventListener('click', () => {
    renderSuggestions(products);
    setSuggestionTitle('Tất cả sản phẩm');
    categoryButtons.forEach(item => item.setAttribute('aria-pressed', 'false'));
    $('suggested-products').scrollIntoView({behavior:'smooth', block:'center'});
  });
  document.querySelector('[data-view-all="bestseller"]').addEventListener('click', () => {
    $('bestseller-products').innerHTML = [...products].sort((first, second) => second.sold - first.sold)
      .map((product, index) => productCard(product, {rank:index + 1})).join('');
    refreshFavoriteButtons();
    $('bestseller-products').scrollIntoView({behavior:'smooth', block:'center'});
  });
  const featuredCategoryButtons = [...document.querySelectorAll('.featured-categories [data-category]')];
  document.querySelectorAll('.category-sidebar button').forEach((button, index) => {
    const categoryButton = featuredCategoryButtons[index];
    if (!categoryButton) return;
    button.removeAttribute('data-upgrade');
    button.dataset.category = categoryButton.dataset.category;
    button.dataset.categoryName = categoryButton.querySelector('span:last-child').textContent;
    button.setAttribute('aria-pressed', 'false');
    button.querySelector('span:first-of-type').textContent = button.dataset.categoryName;
    button.querySelector('use').setAttribute('href', categoryButton.querySelector('use').getAttribute('href'));
  });
  const categoryButtons = [...document.querySelectorAll('[data-category]')];
  const selectCategory = button => {
    const category = button.dataset.category;
    const name = button.dataset.categoryName || button.querySelector('span:last-child').textContent;
    setSuggestionTitle(`Sản phẩm: ${name}`);
    renderSuggestions(products.filter(product => (product.category || product.key) === category));
    categoryButtons.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    $('suggested-products').scrollIntoView({behavior:'smooth', block:'center'});
  };
  categoryButtons.forEach(button => {
    button.addEventListener('click', () => selectCategory(button));
  });
  const requestedCategory = new URLSearchParams(location.search).get('category');
  const requestedCategoryButton = [...document.querySelectorAll('.featured-categories [data-category]')]
    .find(button => button.dataset.category === requestedCategory);
  if (requestedCategoryButton) selectCategory(requestedCategoryButton);
  $('newsletter-form').onsubmit = event => {
    event.preventDefault();
    openUpgrade('Đăng ký nhận tin');
  };
}

// Trang chi tiết nhập cùng mảng dữ liệu, nhưng chỉ trang chủ cần render lưới.
if (document.body.dataset.page === 'home') layoutReady.then(initHome).catch(() => {});
