let loadedProductsMap = {};

const heroSlides = [
    {
        badge: 'SIÊU SALE CÔNG NGHỆ 2026',
        title: 'Kiến Trúc Đồ Họa RTX Thế Hệ Mới',
        desc: 'Phân phối chính hãng GPU, Gaming Gear & Thiết bị thông minh. Freeship toàn quốc.'
    },
    {
        badge: 'FLASH SALE MỖI NGÀY',
        title: 'Nâng Cấp Góc Gaming & Đồ Họa',
        desc: 'Bàn phím cơ, Chuột không dây, Tai nghe chuẩn Studio giảm đến 35%.'
    },
    {
        badge: 'ĐỐI TÁC CHÍNH THỨC',
        title: 'Hệ Sinh Thái Kênh Người Bán',
        desc: 'Mở gian hàng hoặc nạp dữ liệu JSON siêu tốc dành cho Quản trị viên.'
    }
];

let currentSlideIdx = 0;

document.addEventListener('DOMContentLoaded', () => {
    fetchHomeProducts();
    startCountdownTimer();
    setInterval(() => {
        switchHeroSlide((currentSlideIdx + 1) % heroSlides.length);
    }, 5000);
});

function switchHeroSlide(idx) {
    currentSlideIdx = idx;
    const s = heroSlides[idx];
    document.getElementById('heroSlideBadge').textContent = s.badge;
    document.getElementById('heroSlideTitle').textContent = s.title;
    document.getElementById('heroSlideDesc').textContent = s.desc;
}

function startCountdownTimer() {
    let totalSeconds = 2 * 3600 + 45 * 60 + 19;
    setInterval(() => {
        if (totalSeconds <= 0) totalSeconds = 3 * 3600;
        totalSeconds--;
        const h = String(Math.floor(totalSeconds / 3600)).padStart(2, '0');
        const m = String(Math.floor((totalSeconds % 3600) / 60)).padStart(2, '0');
        const s = String(totalSeconds % 60).padStart(2, '0');
        const elH = document.getElementById('cdHours');
        const elM = document.getElementById('cdMins');
        const elS = document.getElementById('cdSecs');
        if (elH) elH.textContent = h;
        if (elM) elM.textContent = m;
        if (elS) elS.textContent = s;
    }, 1000);
}

async function fetchHomeProducts() {
    const params = new URLSearchParams(window.location.search);
    const category = params.get('category') || '';
    const q = params.get('q') || '';
    const user = getAuthUser();
    const userId = user ? user.id : '';
    const viewedIds = getViewedProductIds().join(',');

    if (category) {
        document.getElementById('productSectionTitle').textContent = `Danh mục: ${category.toUpperCase()}`;
    } else if (q) {
        document.getElementById('productSectionTitle').textContent = `Kết quả tìm kiếm: "${q}"`;
    }

    try {
        const url = `/api/home/products?category=${encodeURIComponent(category)}&q=${encodeURIComponent(q)}&user_id=${userId}&viewed_ids=${viewedIds}`;
        const res = await fetch(url);
        const data = await res.json();

        const mainGrid = document.getElementById('mainProductGrid');
        const flashSection = document.getElementById('flashSaleSection');
        const flashGrid = document.getElementById('flashSaleGrid');
        const bestSection = document.getElementById('bestsellerSection');
        const bestGrid = document.getElementById('bestsellerGrid');
        const personalSection = document.getElementById('personalHistorySection');
        const personalGrid = document.getElementById('personalHistoryGrid');

        data.products.forEach(p => { loadedProductsMap[p.id] = p; });
        (data.bought_products || []).forEach(p => { loadedProductsMap[p.id] = p; });
        (data.viewed_products || []).forEach(p => { loadedProductsMap[p.id] = p; });

        const combinedPersonal = [];
        const seenIds = new Set();

        (data.bought_products || []).forEach(p => {
            if (!seenIds.has(p.id)) {
                seenIds.add(p.id);
                combinedPersonal.push({ ...p, historyTag: 'Đã mua' });
            }
        });
        (data.viewed_products || []).forEach(p => {
            if (!seenIds.has(p.id)) {
                seenIds.add(p.id);
                combinedPersonal.push({ ...p, historyTag: 'Vừa xem' });
            }
        });

        if (combinedPersonal.length > 0 && !category && !q) {
            personalSection.classList.remove('d-none');
            personalGrid.innerHTML = combinedPersonal.slice(0, 4).map(p => renderProductCard(p, p.historyTag)).join('');
        } else {
            personalSection.classList.add('d-none');
        }

        if (!data.products.length) {
            mainGrid.innerHTML = `
                <div class="col-12">
                    <div class="p-5 text-center bg-surface border">
                        <h5 class="fw-bold">Chưa có sản phẩm nào trong cơ sở dữ liệu.</h5>
                        <p class="small text-muted mb-3">Nếu bạn là Admin (admin@nvidia.com / Admin@123), hãy vào Cài Đặt -> Nạp JSON Hệ Thống để đẩy nhanh hàng loạt sản phẩm mẫu vào SQL.</p>
                        <div class="d-flex justify-content-center gap-2">
                            <a href="/services/settings/settings.html#jsonSeedCard" class="btn btn-nvidia btn-sm">⚡ Nạp JSON (Admin)</a>
                            <a href="/services/seller/sell.html" class="btn btn-outline-secondary btn-sm">+ Đăng sản phẩm lẻ</a>
                        </div>
                    </div>
                </div>`;
            return;
        }

        mainGrid.innerHTML = data.products.map(p => renderProductCard(p)).join('');

        if (data.flash_sale && data.flash_sale.length > 0 && !category && !q) {
            flashSection.classList.remove('d-none');
            flashGrid.innerHTML = data.flash_sale.map(p => renderProductCard(p, 'FLASH SALE')).join('');
        }

        if (data.bestsellers && data.bestsellers.length > 0 && !category && !q) {
            bestSection.classList.remove('d-none');
            bestGrid.innerHTML = data.bestsellers.slice(0, 4).map((p, idx) => renderProductCard(p, `TOP ${idx + 1}`)).join('');
        }
    } catch (e) {
        console.error(e);
    }
}

function renderProductCard(p, customRibbon = '') {
    const badgeText = customRibbon || p.discount_badge || (p.is_flash_sale ? 'SALE' : '');
    const hasImg = p.image_url && p.image_url.trim() !== '';
    const thumbHtml = hasImg
        ? `<img src="${p.image_url}" alt="${p.name}" onerror="this.outerHTML='<div class=\\'product-placeholder-title\\'>${p.name}</div>'">`
        : `<div class="product-placeholder-title">${p.name}</div>`;

    const oldPriceHtml = p.old_price && Number(p.old_price) > Number(p.price)
        ? `<del class="text-muted small ms-2">${formatVND(p.old_price)}</del>`
        : '';

    return `
        <div class="col-12 col-sm-6 col-md-4 col-lg-3">
            <div class="card product-card bg-surface">
                ${badgeText ? `<span class="discount-ribbon">${badgeText}</span>` : ''}
                <a href="/services/product/product-detail.html?id=${p.id}" class="product-thumb-wrapper text-decoration-none">
                    ${thumbHtml}
                </a>
                <div class="card-body d-flex flex-column justify-content-between">
                    <div>
                        <div class="d-flex justify-content-between align-items-center mb-1">
                            <span class="badge bg-secondary">${(p.category || 'gpu').toUpperCase()}</span>
                            <small class="text-warning fw-bold">★ ${Number(p.rating || 5).toFixed(1)}</small>
                        </div>
                        <h6 class="card-title fw-bold mb-1">
                            <a href="/services/product/product-detail.html?id=${p.id}" class="text-decoration-none text-reset">${p.name}</a>
                        </h6>
                        <div class="mb-2">
                            <span class="text-nvidia fw-bold fs-5">${formatVND(p.price)}</span>
                            ${oldPriceHtml}
                        </div>
                        <small class="text-muted d-block mb-3">Đã bán: ${p.sold_count || 0} | Kho: ${p.stock || 0}</small>
                    </div>
                    <div class="d-flex gap-2">
                        <a href="/services/product/product-detail.html?id=${p.id}" class="btn btn-outline-secondary btn-sm w-50">Chi tiết</a>
                        <button onclick="quickAdd(${p.id})" class="btn btn-nvidia btn-sm w-50">+ Giỏ hàng</button>
                    </div>
                </div>
            </div>
        </div>
    `;
}

function quickAdd(id) {
    const p = loadedProductsMap[id];
    if (!p) return;
    addToCartGlobal(p);
    alert(`Đã thêm "${p.name}" vào giỏ hàng!`);
}

function clearViewedHistory() {
    localStorage.removeItem('viewed_products');
    fetchHomeProducts();
}