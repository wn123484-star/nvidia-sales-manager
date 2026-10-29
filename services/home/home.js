let loadedProductsMap = {};

document.addEventListener('DOMContentLoaded', () => {
    renderSkeletonGrid();
    fetchHomeProducts();
    startCountdownTimer();
    renderFloatingCompareBar();
    initSwiperSlider();
    window.addEventListener('scroll', handleFlashStickyScroll);
});

function initSwiperSlider() {
    setTimeout(() => {
        if (window.Swiper) {
            new Swiper('.heroSwiper', {
                loop: true,
                autoplay: { delay: 4200, disableOnInteraction: false },
                effect: 'coverflow',
                coverflowEffect: { rotate: 10, stretch: 0, depth: 80, modifier: 1, slideShadows: false },
                pagination: { el: '.swiper-pagination', clickable: true }
            });
        }
    }, 350);
}

function renderSkeletonGrid() {
    const mainGrid = document.getElementById('mainProductGrid');
    if (!mainGrid) return;
    mainGrid.innerHTML = Array.from({ length: 8 }).map(() => `
        <div class="col-6 col-md-4 col-lg-3">
            <div class="card bg-surface p-2">
                <div class="skeleton-box mb-2" style="height: 160px;"></div>
                <div class="skeleton-box mb-2" style="height: 18px; width: 75%;"></div>
                <div class="skeleton-box mb-2" style="height: 22px; width: 50%;"></div>
                <div class="skeleton-box" style="height: 30px;"></div>
            </div>
        </div>
    `).join('');
}

function handleFlashStickyScroll() {
    const flashSec = document.getElementById('flashSaleSection');
    const pill = document.getElementById('stickyFlashPill');
    if (!flashSec || !pill || flashSec.classList.contains('d-none')) return;
    const rect = flashSec.getBoundingClientRect();
    pill.classList.toggle('d-none', rect.bottom > 0);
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
        const pillTxt = document.getElementById('stickyCdText');
        if (elH) elH.textContent = h;
        if (elM) elM.textContent = m;
        if (elS) elS.textContent = s;
        if (pillTxt) pillTxt.textContent = `${h}:${m}:${s}`;
    }, 1000);
}

function resetHomeFilters() {
    document.getElementById('filterBrand').value = '';
    document.getElementById('filterPriceRange').value = '';
    document.getElementById('filterRating').value = '';
    document.getElementById('filterSortBy').value = 'newest';
    window.history.replaceState({}, '', '/services/home/index.html');
    fetchHomeProducts();
}

async function fetchHomeProducts() {
    const params = new URLSearchParams(window.location.search);
    const category = params.get('category') || '';
    const sellerId = params.get('seller_id') || '';
    const q = params.get('q') || '';
    const brand = document.getElementById('filterBrand')?.value || '';
    const priceRange = document.getElementById('filterPriceRange')?.value || '';
    const minRating = document.getElementById('filterRating')?.value || '';
    const sortBy = document.getElementById('filterSortBy')?.value || 'newest';

    let minPrice = '', maxPrice = '';
    if (priceRange.includes('-')) [minPrice, maxPrice] = priceRange.split('-');

    const user = getAuthUser();
    const userId = user ? user.id : '';
    const viewedIds = getViewedProductIds().join(',');

    const queryUrl = `/api/home/products?category=${encodeURIComponent(category)}&seller_id=${encodeURIComponent(sellerId)}&brand=${encodeURIComponent(brand)}&q=${encodeURIComponent(q)}&min_price=${minPrice}&max_price=${maxPrice}&min_rating=${minRating}&sort_by=${sortBy}&user_id=${userId}&viewed_ids=${viewedIds}`;
    const res = await fetch(queryUrl);
    const data = await res.json();

    data.products.forEach(p => { loadedProductsMap[p.id] = p; });
    (data.bought_products || []).forEach(p => { loadedProductsMap[p.id] = p; });
    (data.viewed_products || []).forEach(p => { loadedProductsMap[p.id] = p; });

    const vStrip = document.getElementById('homeVoucherStrip');
    if (vStrip && data.vouchers) {
        vStrip.innerHTML = data.vouchers.map(v => `
            <div class="col-6 col-lg-3">
                <div class="voucher-mini-ticket">
                    <div>
                        <strong class="text-nvidia small d-block">${v.code}</strong>
                        <span class="small text-muted" style="font-size:0.72rem;">Giảm ${formatVND(v.discount_value)}</span>
                    </div>
                    <button class="btn btn-nvidia btn-sm py-0 px-2" onclick="saveVoucherQuick('${v.code}')">Lưu</button>
                </div>
            </div>
        `).join('');
    }

    const combinedPersonal = [];
    const seenIds = new Set();
    (data.bought_products || []).forEach(p => {
        if (!seenIds.has(p.id)) { seenIds.add(p.id); combinedPersonal.push({ ...p, historyTag: 'Đã mua' }); }
    });
    (data.viewed_products || []).forEach(p => {
        if (!seenIds.has(p.id)) { seenIds.add(p.id); combinedPersonal.push({ ...p, historyTag: 'Vừa xem' }); }
    });

    const personalSection = document.getElementById('personalHistorySection');
    if (combinedPersonal.length > 0 && !category && !q && !sellerId) {
        personalSection.classList.remove('d-none');
        document.getElementById('personalHistoryGrid').innerHTML = combinedPersonal.slice(0, 4).map(p => renderProductCard(p, p.historyTag)).join('');
    } else {
        personalSection.classList.add('d-none');
    }

    const flashSection = document.getElementById('flashSaleSection');
    if (data.flash_sale && data.flash_sale.length > 0 && !category && !q && !sellerId) {
        flashSection.classList.remove('d-none');
        document.getElementById('flashSaleGrid').innerHTML = data.flash_sale.slice(0, 4).map(p => renderProductCard(p, 'FLASH SALE')).join('');
    } else {
        flashSection.classList.add('d-none');
    }

    const mainGrid = document.getElementById('mainProductGrid');
    if (!data.products.length) {
        mainGrid.innerHTML = '<div class="col-12"><div class="p-4 text-center bg-surface border text-muted">Không có sản phẩm nào khớp bộ lọc.</div></div>';
        return;
    }
    mainGrid.innerHTML = data.products.map(p => renderProductCard(p)).join('');
}

function renderProductCard(p, customRibbon = '') {
    const badgeText = customRibbon || p.discount_badge || (p.is_flash_sale ? 'SALE' : '');
    const imageUrl = getProductImageUrl(p);
    const fallbackImageUrl = getProductImageUrl(p, true);
    const thumbHtml = `<img src="${imageUrl}" class="primary-img" alt="${p.name}" onerror="this.onerror=null;this.src='${fallbackImageUrl}'">`;

    let specs = {};
    try { specs = JSON.parse(p.specs_json || '{}'); } catch {}
    const specPreview = Object.entries(specs).slice(0, 3).map(([k, v]) => `<div><strong class="text-nvidia">${k}:</strong> ${v}</div>`).join('') || '<div>Bảo hành 36 tháng chính hãng</div>';

    return `
        <div class="col-6 col-md-4 col-lg-3" data-aos="fade-up">
            <div class="card product-card bg-surface">
                ${badgeText ? `<span class="discount-ribbon">${badgeText}</span>` : ''}
                <a href="/services/product/product-detail.html?id=${p.id}" class="product-thumb-wrapper text-decoration-none">
                    ${thumbHtml}
                    <div class="product-hover-specs-overlay">
                        <div class="badge bg-nvidia mb-1">Góc Nhìn Thông Số Nhanh</div>
                        ${specPreview}
                        <small class="mt-1 text-info">Shop: ${p.company_name || 'NVIDIA Official Store'}</small>
                    </div>
                </a>
                <div class="card-body p-2 p-md-3 d-flex flex-column justify-content-between">
                    <div>
                        <div class="d-flex justify-content-between align-items-center mb-1">
                            <span class="badge bg-secondary" style="font-size:0.68rem;">${p.brand || 'NVIDIA'}</span>
                            <small class="text-warning fw-bold">★ ${Number(p.rating || 5).toFixed(1)}</small>
                        </div>
                        <h6 class="card-title fw-bold mb-1 small">
                            <a href="/services/product/product-detail.html?id=${p.id}" class="text-decoration-none text-reset">${p.name}</a>
                        </h6>
                        <div class="mb-1">
                            <span class="text-nvidia fw-bold">${formatVND(p.price)}</span>
                        </div>
                        <small class="text-muted d-block mb-2" style="font-size:0.74rem;">Đã bán: ${p.sold_count || 0} | Kho: ${p.stock || 0}</small>
                    </div>
                    <div class="d-flex gap-1">
                        <button onclick="openQuickView(${p.id})" class="btn btn-outline-secondary btn-sm py-1 px-2" title="Xem nhanh">👁️</button>
                        <button onclick="openChatWithSeller(${p.seller_id || 1})" class="btn btn-outline-warning btn-sm py-1 px-2" title="Chat với Shop">💬</button>
                        <button onclick="quickAdd(${p.id})" class="btn btn-nvidia btn-sm py-1 flex-fill">+ Giỏ</button>
                    </div>
                </div>
            </div>
        </div>
    `;
}

function openQuickView(id) {
    const p = loadedProductsMap[id];
    if (!p) return;
    let specs = {};
    try { specs = JSON.parse(p.specs_json || '{}'); } catch {}
    const specsRows = Object.entries(specs).map(([k, v]) => `<span class="badge bg-secondary me-1 mb-1">${k}: ${v}</span>`).join('');

    document.getElementById('qvName').textContent = p.name;
    document.getElementById('qvBody').innerHTML = `
        <p class="text-nvidia fw-bold fs-4 mb-2">${formatVND(p.price)}</p>
        <div class="mb-2">${specsRows}</div>
        <p class="small text-muted mb-3">${p.description}</p>
        <div class="d-flex gap-2">
            <button class="btn btn-nvidia flex-fill" onclick="quickAdd(${p.id}); closeQuickView();">+ Thêm Vào Giỏ Hàng</button>
            <button class="btn btn-outline-warning" onclick="closeQuickView(); openChatWithSeller(${p.seller_id || 1});">💬 Liên Hệ Gian Hàng</button>
            <a href="/services/product/product-detail.html?id=${p.id}" class="btn btn-outline-secondary">Chi Tiết →</a>
        </div>
    `;
    document.getElementById('quickViewModal').classList.remove('d-none');
}

function closeQuickView() {
    document.getElementById('quickViewModal').classList.add('d-none');
}

function getCompareIds() {
    try { return JSON.parse(localStorage.getItem('compare_ids')) || []; } catch { return []; }
}

function toggleCompareItem(id) {
    let list = getCompareIds();
    if (list.includes(id)) list = list.filter(x => x !== id);
    else {
        if (list.length >= 3) list.shift();
        list.push(id);
    }
    localStorage.setItem('compare_ids', JSON.stringify(list));
    renderFloatingCompareBar();
}

function clearCompareSelection() {
    localStorage.removeItem('compare_ids');
    renderFloatingCompareBar();
}

function renderFloatingCompareBar() {
    const ids = getCompareIds();
    const bar = document.getElementById('floatingCompareBar');
    if (!bar) return;
    if (!ids.length) {
        bar.classList.add('d-none');
        return;
    }
    bar.classList.remove('d-none');
    document.getElementById('compareBarItems').innerHTML = `<span class="small fw-bold text-nvidia">Đang chọn so sánh (${ids.length}/3):</span>` +
        ids.map(id => `<span class="badge bg-secondary">#SP-${id}</span>`).join('');
}

async function saveVoucherQuick(code) {
    const user = getAuthUser();
    if (!user) {
        notifyToast('Vui lòng đăng nhập để lưu Voucher!', 'warning');
        window.location.href = '/services/auth/auth.html';
        return;
    }
    const res = await fetch('/api/vouchers/claim', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: user.id, voucher_code: code })
    });
    const data = await res.json();
    notifyToast(data.message || data.error, res.ok ? 'success' : 'error');
}

function quickAdd(id) {
    const p = loadedProductsMap[id];
    if (!p) return;
    addToCartGlobal(p);
}

function clearViewedHistory() {
    localStorage.removeItem('viewed_products');
    fetchHomeProducts();
}
document.addEventListener("DOMContentLoaded", () => {
    const user = getAuthUser();
    const isLoggedIn = Boolean(user && user.id);
    let isSpinning = false;
    let currentRotation = 0;

    const wheelToggle = document.getElementById("minigame-wheel-toggle");
    const closeBtn = document.getElementById("minigame-close-btn");
    const popup = document.getElementById("minigame-popup");
    const popupTitle = document.getElementById("minigame-popup-title");
    const wheelWalletBalance = document.getElementById("widget-wheel-wallet-balance");
    
    const wheelDisc = document.getElementById("widget-wheel-disc");
    const btnSpin = document.getElementById("widget-btn-spin");
    const spinMsg = document.getElementById("widget-spin-msg");
    const prizeModal = document.getElementById("widget-prize-modal");
    const prizeModalTitle = document.getElementById("widget-prize-modal-title");
    const prizeModalMessage = document.getElementById("widget-prize-modal-message");
    const prizeModalName = document.getElementById("widget-prize-modal-name");
    const prizeModalClose = document.getElementById("widget-prize-modal-close");
    const prizeModalConfirm = document.getElementById("widget-prize-modal-confirm");

    function redirectToLogin() {
        const nextPath = `${window.location.pathname}${window.location.search}`;
        window.location.href = `/services/auth/auth.html?next=${encodeURIComponent(nextPath)}`;
    }

    function toggleWheelPanel() {
        if (!isLoggedIn) {
            redirectToLogin();
            return;
        }

        const isOpen = !popup.classList.contains("hidden");
        popup.classList.toggle("hidden", isOpen);
        popupTitle.textContent = "🎡 Vòng Quay May Mắn";
        wheelToggle.setAttribute("aria-expanded", String(!isOpen));
    }

    wheelToggle.addEventListener("click", toggleWheelPanel);

    closeBtn.addEventListener("click", () => {
        popup.classList.add("hidden");
        wheelToggle.setAttribute("aria-expanded", "false");
    });

    function showPrizeModal(prize) {
        const isWin = prize.type !== "none";
        prizeModalTitle.textContent = isWin ? "🎉 Chúc mừng bạn!" : "🎡 Kết quả vòng quay";
        prizeModalMessage.textContent = isWin ? "Phần thưởng bạn nhận được:" : "Lần quay này bạn nhận được:";
        prizeModalName.textContent = prize.label;
        prizeModal.classList.remove("hidden");
        prizeModalConfirm.focus();
    }

    function closePrizeModal() {
        prizeModal.classList.add("hidden");
        btnSpin.focus();
    }

    prizeModalClose.addEventListener("click", closePrizeModal);
    prizeModalConfirm.addEventListener("click", closePrizeModal);
    prizeModal.addEventListener("click", (event) => {
        if (event.target === prizeModal) closePrizeModal();
    });
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && !prizeModal.classList.contains("hidden")) {
            closePrizeModal();
        }
    });

    async function loadWidgetStatus() {
        if (!isLoggedIn) return;
        try {
            const res = await fetch("/api/minigame/status");
            const data = await res.json();
            if (res.status === 401) {
                redirectToLogin();
                return;
            }
            if (!res.ok) throw new Error(data.error || "Không thể tải trạng thái mini game");

            const formattedBalance = Number(data.wallet_balance).toLocaleString('vi-VN');
            wheelWalletBalance.textContent = formattedBalance;
        } catch (err) {
            console.error("Lỗi widget minigame:", err);
        }
    }

    btnSpin.addEventListener("click", async () => {
        if (!isLoggedIn) {
            redirectToLogin();
            return;
        }
        if (isSpinning) return;
        isSpinning = true;
        btnSpin.disabled = true;
        spinMsg.textContent = "Đang quay...";

        try {
            const res = await fetch("/api/minigame/spin", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({})
            });
            const data = await res.json();

            if (res.status === 401) {
                isSpinning = false;
                redirectToLogin();
                return;
            }
            if (res.ok) {
                const prizeIdx = data.prize_index;
                const prizeCount = wheelDisc.querySelectorAll(".m-slice").length;
                if (
                    !Number.isInteger(prizeIdx)
                    || prizeIdx < 0
                    || prizeIdx >= prizeCount
                    || !data.prize
                    || typeof data.prize.label !== "string"
                ) {
                    throw new Error("Kết quả vòng quay không hợp lệ");
                }

                const sliceAngle = 360 / prizeCount;
                const prizeCenter = prizeIdx * sliceAngle + sliceAngle / 2;
                const targetOrientation = (360 - prizeCenter) % 360;
                const currentOrientation = ((currentRotation % 360) + 360) % 360;
                const alignmentRotation = (targetOrientation - currentOrientation + 360) % 360;
                const targetAngle = 360 * 4 + alignmentRotation;

                currentRotation += targetAngle;
                wheelDisc.style.transform = `rotate(${currentRotation}deg)`;

                setTimeout(() => {
                    isSpinning = false;
                    btnSpin.disabled = false;
                    spinMsg.textContent = data.prize.type === "none"
                        ? "Chúc bạn may mắn lần sau!"
                        : `🎉 Trúng: ${data.prize.label}`;
                    const formattedBalance = Number(data.wallet_balance).toLocaleString('vi-VN');
                    wheelWalletBalance.textContent = formattedBalance;
                    showPrizeModal(data.prize);
                }, 4000);
            } else {
                isSpinning = false;
                btnSpin.disabled = false;
                spinMsg.textContent = data.error || "Có lỗi xảy ra!";
            }
        } catch (err) {
            isSpinning = false;
            btnSpin.disabled = false;
            console.error(err);
            spinMsg.textContent = err.message || "Không thể quay lúc này. Vui lòng thử lại.";
        }
    });

    if (isLoggedIn) loadWidgetStatus();
});