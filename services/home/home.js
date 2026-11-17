/* [FEAT-HDR-001.2] & [FEAT-MKT-006.1] Kệ hàng 3/4/5/6 cột trong suốt Glassmorphism & Sàn TMĐT Đa Ngành Nexora */
let __homeAllProductsCache = [];
let __homeFeaturedStoresCache = [];
let __selectedNeedKeyword = '';
const __productClassificationCache = new Map();

// [SPRINT 6 - NHIỆM VỤ 3] Trạng thái Sự Kiện Admin & Voucher đồng bộ thời gian thực
let __activeEventsList = [];
const __eventStatusByCode = new Map();
const __eventStatusById = new Map();
const __eventStatusByVoucherCode = new Map();
let __selectedActiveEventIdx = 0;
let __currentEventQuickVoucherCode = '';
let __allHomeVouchersCache = [];
let __isSyncingEventsAndVouchers = false;

const CATEGORY_NEED_KEYWORDS = {
    all: [
        'Gaming Esport',
        'Học tập & Văn phòng',
        'Đồ họa & Render AI',
        'Tiết kiệm điện',
        'Công thái học & Chống ồn',
        'Gia đình & Sức khỏe',
        'Dễ dùng chữ to'
    ],
    gpu: [
        'Gaming 2K / 4K Ray Tracing',
        'Render 3D & AI Stable Diffusion',
        'Esport FPS Cao',
        'Tản nhiệt 3 quạt mát mẻ',
        'Tiết kiệm điện / Nguồn nhỏ'
    ],
    cpu: [
        'Gaming Đa Nhân Xung Cao',
        'Render Video & Lập trình',
        'Văn phòng tiết kiệm điện',
        'Ép xung OC Chuyên nghiệp',
        'Kèm tản nhiệt mát êm'
    ],
    mainboard: [
        'Hỗ trợ DDR5 & PCIe 5.0',
        'Tích hợp WiFi 6E & Bluetooth',
        'Dàn VRM khỏe chạy i7/i9',
        'Kích thước Micro-ATX gọn nhẹ',
        'Nhiều khe SSD NVMe'
    ],
    ram: [
        'DDR5 Bus Cao RGB',
        'Tốc độ đọc 7000MB/s',
        'Nâng cấp Laptop / PC',
        'Dung lượng lớn lưu trữ',
        'Tản nhiệt nhôm bền bỉ'
    ],
    keyboard: [
        'Gõ êm văn phòng (Silent)',
        'Custom Hot-swap Cơ học',
        'Không dây 3 Mode gọn bàn',
        'Rapid Trigger Esport',
        'Keycap chữ to dễ nhìn'
    ],
    headphones: [
        'Chống ồn chủ động ANC',
        'Nghe bước chân FPS 7.1',
        'Mic lọc ồn họp Online',
        'Đeo êm không đau tai',
        'Pin trâu 40+ giờ'
    ],
    home_living: [
        'Bảo vệ mắt chống cận',
        'Điều khiển thông minh App',
        'Tiết kiệm điện năng',
        'Decor góc Setup RGB',
        'Dễ thao tác cho người lớn tuổi'
    ],
    health_care: [
        'Theo dõi nhịp tim & SpO2',
        'Pin dùng 14 ngày',
        'Màn hình chữ to dễ đọc',
        'Tập luyện thể thao',
        'Thư giãn cổ vai gáy'
    ],
    fashion: [
        'Chống nước & Chống sốc Laptop',
        'Đựng vừa Laptop 15.6 - 17 inch',
        'Siêu nhẹ đi học / đi làm',
        'Nhiều ngăn phụ kiện thông minh',
        'Du lịch & Công tác'
    ]
};

const AGE_GROUP_BADGES = {
    '12-17': { label: '🎒 12-17 tuổi', style: 'background:rgba(14,165,233,0.16);color:#38bdf8;border:1px solid rgba(56,189,248,0.45);' },
    '18-24': { label: '🎓 18-24 tuổi', style: 'background:rgba(168,85,247,0.16);color:#c084fc;border:1px solid rgba(192,132,252,0.45);' },
    '25-45': { label: '💼 25-45 tuổi', style: 'background:rgba(245,158,11,0.16);color:#fbbf24;border:1px solid rgba(251,191,36,0.45);' },
    '45+':   { label: '👓 45+ tuổi',   style: 'background:rgba(16,185,129,0.16);color:#34d399;border:1px solid rgba(52,211,153,0.45);' }
};

function normalizeAgeGroupCode(rawAge) {
    const val = String(rawAge || '').trim().toLowerCase();
    if (!val) return '';
    if (val.includes('12') || val.includes('17') || val.includes('teen') || val.includes('hoc_sinh')) return '12-17';
    if (val.includes('18') || val.includes('24') || val.includes('genz') || val.includes('sinh_vien')) return '18-24';
    if (val.includes('25') || val.includes('45') || val.includes('adult') || val.includes('van_phong')) return '25-45';
    if (val.includes('45+') || val.includes('senior') || val.includes('trung_nien') || val.includes('nguoi_lon_tuoi')) return '45+';
    return '';
}

function getProductClassificationMeta(p) {
    const pid = Number(p.id || 0);
    if (pid && __productClassificationCache.has(pid)) {
        return __productClassificationCache.get(pid);
    }

    const cat = String(p.category || 'gpu').toLowerCase();
    const nameLower = String(p.name || '').toLowerCase();
    const price = Number(p.price || 0);

    let ageCode = normalizeAgeGroupCode(p.age_group || p.target_age || p.age_range || p.suitable_age);
    if (!ageCode) {
        if (cat === 'health_care' || cat === 'home_living') {
            ageCode = (pid % 2 === 0 || nameLower.includes('sức khỏe') || nameLower.includes('đèn') || nameLower.includes('massage')) ? '45+' : '25-45';
        } else if (nameLower.includes('học sinh') || nameLower.includes('mini') || (price > 0 && price <= 1500000 && (cat === 'keyboard' || cat === 'headphones' || cat === 'fashion'))) {
            ageCode = '12-17';
        } else if (price >= 18000000 || nameLower.includes('workstation') || nameLower.includes('pro') || nameLower.includes('enterprise')) {
            ageCode = '25-45';
        } else if (cat === 'gpu' || cat === 'cpu' || cat === 'mainboard' || cat === 'ram' || cat === 'keyboard' || cat === 'headphones') {
            const gamingAges = ['18-24', '25-45', '18-24', '12-17'];
            ageCode = gamingAges[pid % gamingAges.length];
        } else {
            const defaultAges = ['18-24', '25-45', '45+', '12-17'];
            ageCode = defaultAges[pid % defaultAges.length];
        }
    }

    let highlightKeyword = String(p.highlight_keyword || p.need_keyword || p.demand_keyword || '').trim();
    if (!highlightKeyword && Array.isArray(p.keywords) && p.keywords.length) {
        highlightKeyword = String(p.keywords[0]).trim();
    }
    if (!highlightKeyword) {
        const pool = CATEGORY_NEED_KEYWORDS[cat] || CATEGORY_NEED_KEYWORDS.all;
        if (nameLower.includes('silent') || nameLower.includes('văn phòng')) {
            highlightKeyword = 'Gõ êm văn phòng (Silent)';
        } else if (nameLower.includes('wireless') || nameLower.includes('không dây')) {
            highlightKeyword = 'Không dây 3 Mode gọn bàn';
        } else if (nameLower.includes('rtx') || nameLower.includes('4070') || nameLower.includes('4080') || nameLower.includes('4090')) {
            highlightKeyword = 'Gaming 2K / 4K Ray Tracing';
        } else if (nameLower.includes('rgb') || nameLower.includes('gaming')) {
            highlightKeyword = pool[0];
        } else {
            highlightKeyword = pool[pid % pool.length];
        }
    }

    const knownBrands = ['ASUS', 'MSI', 'NVIDIA', 'Intel', 'AMD', 'Logitech', 'Corsair', 'Samsung', 'Razer', 'Gigabyte', 'Kingston', 'Dell', 'LG', 'Apple', 'Sony', 'Xiaomi'];
    let detectedBrand = String(p.brand || '').trim();
    if (!detectedBrand) {
        const found = knownBrands.find(b => nameLower.includes(b.toLowerCase()));
        detectedBrand = found || '';
    }

    const meta = {
        ageCode,
        ageBadge: AGE_GROUP_BADGES[ageCode] || AGE_GROUP_BADGES['18-24'],
        highlightKeyword,
        brand: detectedBrand
    };

    if (pid) __productClassificationCache.set(pid, meta);
    return meta;
}

function renderHomeDemandKeywords(categoryKey = '') {
    const container = document.getElementById('homeDemandKeywordsList');
    if (!container) return;
    const normCat = (categoryKey && CATEGORY_NEED_KEYWORDS[categoryKey]) ? categoryKey : 'all';
    const keywords = CATEGORY_NEED_KEYWORDS[normCat];

    const labelHtml = `<span class="small fw-bold text-muted me-1">🏷️ Từ khóa nhu cầu:</span>`;
    const chipsHtml = keywords.map(kw => {
        const isActive = __selectedNeedKeyword.toLowerCase() === kw.toLowerCase();
        const btnCls = isActive ? 'btn-nvidia fw-bold shadow-sm' : 'btn-outline-secondary';
        const safeKw = kw.replace(/'/g, "\\'");
        return `
            <button type="button"
                    class="btn btn-sm ${btnCls} rounded-pill px-2 py-0"
                    style="font-size: 11px; line-height: 1.7;"
                    onclick="toggleHomeDemandKeyword('${safeKw}')">
                ${isActive ? '✓ ' : ''}${kw}
            </button>
        `;
    }).join('');

    container.innerHTML = labelHtml + chipsHtml;
}

function toggleHomeDemandKeyword(kw) {
    if (__selectedNeedKeyword.toLowerCase() === kw.toLowerCase()) {
        __selectedNeedKeyword = '';
    } else {
        __selectedNeedKeyword = kw;
    }
    const cat = document.getElementById('homeFilterCategory')?.value || '';
    renderHomeDemandKeywords(cat);
    loadProducts();
}
window.toggleHomeDemandKeyword = toggleHomeDemandKeyword;

function handleHomeCategoryChange() {
    const cat = document.getElementById('homeFilterCategory')?.value || '';
    __selectedNeedKeyword = '';
    renderHomeDemandKeywords(cat);
    loadProducts();
}
window.handleHomeCategoryChange = handleHomeCategoryChange;

function getShopPromotionMetaForProduct(p) {
    const price = Number(p.price || 0);
    const rawOld = Number(p.old_price || 0);
    const oldPrice = rawOld > price ? rawOld : Math.round((price * 1.18) / 10000) * 10000;
    const discountPct = oldPrice > price && price > 0 ? Math.max(5, Math.round(((oldPrice - price) / oldPrice) * 100)) : 15;
    const promos = [
        '🎁 KM Shop: Giảm 100K • Tặng quà',
        '🎟️ Mã Shop -80K • Freeship NX',
        '⚡ Flash Deal • Đổi mới 15 ngày',
        '🔥 Trợ giá 50K • Bảo hành tận nơi'
    ];
    const promoText = promos[Number(p.id || 1) % promos.length];
    return { price, oldPrice, discountPct, promoText };
}

function buildProductCardHtml(p) {
    const imgUrl = typeof getProductImageUrl === 'function' ? getProductImageUrl(p) : (p.image_url || '/assets/icons/icon.png');
    const favActive = typeof isProductFavorited === 'function' && isProductFavorited(p.id);
    const isMall = (p.shop_tier || 'mall') === 'mall';
    const tierBadge = isMall
        ? '<span class="badge bg-danger" style="font-size:9.5px;">👑 Mall</span>'
        : '<span class="badge bg-warning text-dark" style="font-size:9.5px;">⭐ Yêu thích</span>';
    const promo = getShopPromotionMetaForProduct(p);
    const classMeta = getProductClassificationMeta(p);
    const detailUrl = `/services/product/product-detail.html?id=${p.id}`;
    const catKey = (p.category || 'gpu').replace(/"/g, '&quot;');
    const safeKw = classMeta.highlightKeyword.replace(/"/g, '&quot;');

    return `
        <div class="col-6 col-sm-4 col-md-3 col-lg-3 nv-product-col" style="background:transparent !important;">
            <div class="nv-adaptive-card h-100 overflow-hidden d-flex flex-column justify-content-between nv-product-card product-card position-relative"
                 data-product-id="${p.id}"
                 data-nv-product-type="${catKey}"
                 data-age-group="${classMeta.ageCode}"
                 data-highlight-keyword="${safeKw}"
                 data-product-name="${(p.name || '').replace(/"/g, '&quot;')}">
                <div class="d-flex flex-column flex-fill">
                    <div class="position-relative nv-prod-thumb-wrap product-img-wrap product-card-img nvx-card-thumb">
                        <a href="${detailUrl}" class="d-flex align-items-center justify-content-center w-100 h-100">
                            <img src="${imgUrl}" loading="lazy" alt="${(p.name || '').replace(/"/g, '&quot;')}" class="w-100 h-100 nv-prod-thumb" style="width: 100% !important; height: 100% !important; object-fit: contain !important; object-position: center !important;">
                        </a>
                        <div class="position-absolute top-0 start-0 m-1 d-flex gap-1">
                            ${tierBadge}
                            <span class="badge bg-warning text-dark fw-bold" style="font-size:9.5px;">-${promo.discountPct}%</span>
                        </div>
                        <button type="button" class="btn btn-sm btn-light position-absolute top-0 end-0 m-1 py-0 px-1 rounded-circle shadow-sm"
                                style="font-size:11px;" onclick="toggleFavoriteGlobal(${p.id}, this)" title="Yêu thích">
                            ${favActive ? '❤️' : '🤍'}
                        </button>
                    </div>

                    <div class="p-2 pb-0">
                        <div class="d-flex justify-content-between align-items-center mb-1">
                            <small class="text-muted text-truncate" style="font-size:10px;">🏪 ${p.store_name || 'Nexora Mall'} ☑️</small>
                        </div>
                        <a href="${detailUrl}" class="fw-bold text-decoration-none nv-card-6col-title mb-1" title="${(p.name || '').replace(/"/g, '&quot;')}">${p.name}</a>

                        <!-- Huy hiệu Phân loại Độ tuổi & Từ khóa nổi bật -->
                        <div class="d-flex flex-wrap gap-1 mb-1">
                            <span class="badge rounded-pill" style="font-size:9.5px; ${classMeta.ageBadge.style}">${classMeta.ageBadge.label}</span>
                            <span class="badge rounded-pill text-truncate" style="max-width: 100%; font-size:9.5px; background:rgba(118,185,0,0.14); color:#84cc16; border:1px solid rgba(118,185,0,0.4);" title="${safeKw}">
                                🏷️ ${classMeta.highlightKeyword}
                            </span>
                        </div>

                        <div class="text-muted mb-1" style="font-size:10.5px;">
                            ĐVT: <strong>${p.unit || 'Chiếc'}</strong> • BH: <strong>${p.warranty || '24T'}</strong>
                        </div>
                        <div class="nv-promo-ribbon mb-1 text-truncate" title="${promo.promoText}">
                            ${promo.promoText}
                        </div>
                    </div>
                </div>

                <div class="p-2 pt-1">
                    <div class="mb-1">
                        <div class="fw-bold text-nvidia" style="font-size:13.5px;">${formatVND(promo.price)}</div>
                        <div class="d-flex justify-content-between align-items-center">
                            <del class="text-muted" style="font-size:10px;">${formatVND(promo.oldPrice)}</del>
                            <small class="text-muted" style="font-size:10px;">⭐${Number(p.rating || 4.9).toFixed(1)} (${p.sold_count || 28})</small>
                        </div>
                    </div>
                    <a href="${detailUrl}" class="btn btn-nvidia btn-sm w-100 fw-bold py-1" style="font-size:11px;">
                        🔍 Xem &amp; Chọn Loại
                    </a>
                </div>
            </div>
        </div>
    `;
}
window.buildProductCardHtml = buildProductCardHtml;

/* =====================================================================
   [SPRINT 6 - NHIỆM VỤ 3] TỰ ĐỘNG HÓA BANNER & LƯU NHANH VOUCHER SỰ KIỆN
   ===================================================================== */
function isEventActiveFlag(ev) {
    if (!ev || typeof ev !== 'object') return false;
    const val = ev.is_active;
    if (typeof val === 'boolean') return val;
    if (typeof val === 'number') return val === 1;
    if (typeof val === 'string') {
        const s = val.trim().toLowerCase();
        return s === '1' || s === 'true' || s === 'active' || s === 'on';
    }
    return false;
}

function parseCssColorToRgb(colorStr) {
    const raw = String(colorStr || '').trim();
    if (!raw) return { r: 118, g: 185, b: 0 };

    const hexMatch = raw.match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i);
    if (hexMatch) {
        let h = hexMatch[1];
        if (h.length === 3) h = h.split('').map(c => c + c).join('');
        return {
            r: parseInt(h.slice(0, 2), 16),
            g: parseInt(h.slice(2, 4), 16),
            b: parseInt(h.slice(4, 6), 16)
        };
    }

    const rgbMatch = raw.match(/^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/i);
    if (rgbMatch) {
        return {
            r: Math.min(255, Number(rgbMatch[1])),
            g: Math.min(255, Number(rgbMatch[2])),
            b: Math.min(255, Number(rgbMatch[3]))
        };
    }

    try {
        const probe = document.createElement('span');
        probe.style.color = raw;
        probe.style.display = 'none';
        document.body.appendChild(probe);
        const computed = getComputedStyle(probe).color;
        probe.remove();
        const m = computed.match(/^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/i);
        if (m) return { r: Number(m[1]), g: Number(m[2]), b: Number(m[3]) };
    } catch (e) {}

    return { r: 118, g: 185, b: 0 };
}

function applyThemeColorToEventBanner(bannerEl, rawThemeColor) {
    if (!bannerEl) return;
    const theme = String(rawThemeColor || '#76b900').trim();
    const tagBadge = document.getElementById('activeEvTagBadge');

    if (theme.startsWith('linear-gradient') || theme.startsWith('radial-gradient')) {
        bannerEl.style.background = theme;
        bannerEl.style.borderColor = '#facc15';
        bannerEl.style.boxShadow = '0 6px 24px rgba(250, 204, 21, 0.22)';
        if (tagBadge) {
            tagBadge.style.backgroundColor = '#facc15';
            tagBadge.style.color = '#090d16';
        }
        return;
    }

    const { r, g, b } = parseCssColorToRgb(theme);
    const solidRgb = `rgb(${r}, ${g}, ${b})`;
    bannerEl.style.background = `linear-gradient(135deg, #090d16 0%, rgba(${r}, ${g}, ${b}, 0.34) 52%, rgba(${r}, ${g}, ${b}, 0.74) 100%)`;
    bannerEl.style.borderColor = solidRgb;
    bannerEl.style.boxShadow = `0 6px 24px rgba(${r}, ${g}, ${b}, 0.25)`;

    if (tagBadge) {
        const luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
        tagBadge.style.backgroundColor = solidRgb;
        tagBadge.style.color = luminance > 0.58 ? '#090d16' : '#ffffff';
    }
}

function resolveVoucherForEvent(ev) {
    if (!ev) return null;
    const explicitCode = String(ev.voucher_code || ev.promo_code || ev.code || '').trim().toUpperCase();
    const evCode = String(ev.event_code || '').trim().toUpperCase();
    const evId = ev.id !== undefined && ev.id !== null ? String(ev.id) : '';

    if (explicitCode) {
        const matched = __allHomeVouchersCache.find(v => String(v.code || '').trim().toUpperCase() === explicitCode);
        if (matched) return matched;
        return {
            code: explicitCode,
            title: ev.voucher_title || `Ưu đãi ${ev.event_name || ev.title || explicitCode}`,
            discount_value: Number(ev.discount_value || 50000),
            is_claimed: false,
            is_used: false
        };
    }

    if (Array.isArray(ev.vouchers) && ev.vouchers.length > 0) {
        const firstEvVoucher = ev.vouchers[0];
        const c = String(firstEvVoucher.code || firstEvVoucher.voucher_code || '').trim().toUpperCase();
        if (c) {
            const matched = __allHomeVouchersCache.find(v => String(v.code || '').trim().toUpperCase() === c);
            return matched || firstEvVoucher;
        }
    }

    const byEventLink = __allHomeVouchersCache.find(v => {
        const vEvCode = String(v.event_code || v.campaign_code || v.source_event || '').trim().toUpperCase();
        const vEvId = v.event_id !== undefined && v.event_id !== null ? String(v.event_id) : '';
        return (evCode && vEvCode === evCode) || (evId && vEvId === evId);
    });
    if (byEventLink) return byEventLink;

    return __allHomeVouchersCache.find(v => !isVoucherDisabledByAdminEvent(v)) || null;
}

function renderSelectedActiveEventBanner(idx = 0) {
    const bannerEl = document.getElementById('activeEventDynamicBanner');
    const heroBadgeEl = document.getElementById('heroEventBadge');
    const heroTitleEl = document.getElementById('heroEventTitle');
    const heroSloganEl = document.getElementById('heroEventSlogan');

    if (!Array.isArray(__activeEventsList) || !__activeEventsList.length) {
        if (bannerEl) bannerEl.classList.add('d-none');
        __currentEventQuickVoucherCode = '';
        if (heroBadgeEl) heroBadgeEl.textContent = '🔥 NEXORA MALL • ĐẠI TIỆC CÔNG NGHỆ & ĐỜI SỐNG';
        if (heroTitleEl) heroTitleEl.textContent = 'Nexora Mall — Sàn Mua Sắm Minh Bạch 6 Tiêu Chí & Trợ Lý Mèo AI Tự Hành';
        if (heroSloganEl) heroSloganEl.textContent = 'Mọi sản phẩm trên nexora.castle-tech.cloud đều niêm yết rõ Đơn vị tính, Hạn bảo hành, Khuyến mãi của Gian hàng và Lịch sử giá chống tăng giá ảo.';
        return;
    }

    __selectedActiveEventIdx = Math.max(0, Math.min(idx, __activeEventsList.length - 1));
    const activeEv = __activeEventsList[__selectedActiveEventIdx];
    const themeColor = activeEv.theme_color || activeEv.color || '#76b900';

    if (bannerEl) {
        bannerEl.classList.remove('d-none');
        applyThemeColorToEventBanner(bannerEl, themeColor);
    }

    const tagBadge = document.getElementById('activeEvTagBadge');
    const dateBadge = document.getElementById('activeEvDateLabel');
    const titleEl = document.getElementById('activeEvBannerTitle');
    const descEl = document.getElementById('activeEvBannerDesc');
    const switcherEl = document.getElementById('activeEventsSwitcherTabs');

    if (tagBadge) {
        tagBadge.textContent = `🎉 SỰ KIỆN ${activeEv.event_code || 'ĐẶC BIỆT'} • ĐANG BẬT`;
    }
    if (dateBadge) {
        dateBadge.textContent = activeEv.date_label || activeEv.time_range || 'ÁP DỤNG TOÀN SÀN';
    }
    if (titleEl) {
        titleEl.textContent = activeEv.event_name || activeEv.title || 'Đại Tiệc Mua Sắm Nexora Mall';
    }
    if (descEl) {
        descEl.textContent = activeEv.description || activeEv.slogan || 'Săn mã giảm giá sự kiện độc quyền ngay hôm nay!';
    }

    if (switcherEl) {
        if (__activeEventsList.length > 1) {
            switcherEl.innerHTML = __activeEventsList.map((ev, i) => {
                const isSel = i === __selectedActiveEventIdx;
                return `
                    <button type="button"
                            class="btn btn-sm py-0 px-2 ${isSel ? 'btn-light text-dark fw-bold' : 'btn-outline-light'}"
                            style="font-size: 10.5px;"
                            onclick="renderSelectedActiveEventBanner(${i})">
                        ${ev.event_name || ev.title || ('Sự kiện #' + (i + 1))}
                    </button>
                `;
            }).join('');
        } else {
            switcherEl.innerHTML = '';
        }
    }

    const evVoucher = resolveVoucherForEvent(activeEv);
    const vCodeBox = document.getElementById('activeEvVoucherCodeText');
    const claimBtn = document.getElementById('btnQuickClaimEventVoucher');
    if (evVoucher && evVoucher.code) {
        __currentEventQuickVoucherCode = String(evVoucher.code).trim().toUpperCase();
        if (vCodeBox) {
            const valLabel = evVoucher.discount_value ? ` (-${formatVND(evVoucher.discount_value)})` : '';
            vCodeBox.textContent = `${__currentEventQuickVoucherCode}${valLabel}`;
        }
        if (claimBtn) {
            if (evVoucher.is_used) {
                claimBtn.disabled = true;
                claimBtn.className = 'btn btn-secondary btn-sm fw-bold px-3 py-2';
                claimBtn.textContent = '✓ Đã Sử Dụng Mã';
            } else if (evVoucher.is_claimed) {
                claimBtn.disabled = true;
                claimBtn.className = 'btn btn-success btn-sm fw-bold px-3 py-2';
                claimBtn.textContent = '✓ Đã Lưu Vào Ví';
            } else {
                claimBtn.disabled = false;
                claimBtn.className = 'btn btn-warning text-dark btn-sm fw-bold px-3 py-2 shadow-sm';
                claimBtn.textContent = '🎟️ Lưu Mã Voucher Nhanh';
            }
        }
    } else {
        __currentEventQuickVoucherCode = '';
        if (vCodeBox) vCodeBox.textContent = 'ĐANG CẬP NHẬT MÃ';
        if (claimBtn) {
            claimBtn.disabled = true;
            claimBtn.className = 'btn btn-outline-light btn-sm px-3 py-2';
            claimBtn.textContent = 'Chưa có mã gắn sự kiện';
        }
    }

    if (heroBadgeEl) {
        const countTxt = __activeEventsList.length > 1 ? ` (${__activeEventsList.length} CHIẾN DỊCH ĐANG BẬT)` : '';
        heroBadgeEl.textContent = `🎉 CHIẾN DỊCH ${activeEv.date_label || activeEv.event_code || 'SỰ KIỆN'}${countTxt}: ĐANG DIỄN RA`;
    }
    if (heroTitleEl && (activeEv.event_name || activeEv.title)) {
        heroTitleEl.textContent = activeEv.event_name || activeEv.title;
    }
}
window.renderSelectedActiveEventBanner = renderSelectedActiveEventBanner;

async function claimActiveEventQuickVoucher() {
    if (!__currentEventQuickVoucherCode) return;
    await claimHomeStarterVoucher(__currentEventQuickVoucherCode);
}
window.claimActiveEventQuickVoucher = claimActiveEventQuickVoucher;

async function loadHomeActiveEventBanner() {
    try {
        const res = await fetch(`/api/settings/events?_t=${Date.now()}`, { cache: 'no-store' });
        if (!res.ok) return;
        const data = await res.json();
        const allEvents = Array.isArray(data)
            ? data
            : (Array.isArray(data.events) ? data.events : (Array.isArray(data.active_events) ? data.active_events : []));

        __eventStatusByCode.clear();
        __eventStatusById.clear();
        __eventStatusByVoucherCode.clear();

        allEvents.forEach(ev => {
            const isAct = isEventActiveFlag(ev);
            if (ev.event_code) {
                __eventStatusByCode.set(String(ev.event_code).trim().toUpperCase(), isAct);
            }
            if (ev.id !== undefined && ev.id !== null) {
                __eventStatusById.set(String(ev.id), isAct);
            }
            const directVoucher = String(ev.voucher_code || ev.promo_code || ev.code || '').trim().toUpperCase();
            if (directVoucher) {
                __eventStatusByVoucherCode.set(directVoucher, isAct);
            }
            if (Array.isArray(ev.vouchers)) {
                ev.vouchers.forEach(v => {
                    const c = String(v.code || v.voucher_code || '').trim().toUpperCase();
                    if (c) __eventStatusByVoucherCode.set(c, isAct);
                });
            }
        });

        const activeEvents = Array.isArray(data.active_events)
            ? data.active_events.filter(e => e.is_active === undefined ? true : isEventActiveFlag(e))
            : allEvents.filter(e => isEventActiveFlag(e));

        __activeEventsList = activeEvents;
        renderSelectedActiveEventBanner(__selectedActiveEventIdx);
    } catch (e) {}
}

function isVoucherDisabledByAdminEvent(v) {
    if (!v || typeof v !== 'object') return false;
    const vCode = String(v.code || v.voucher_code || '').trim().toUpperCase();
    const vEvCode = String(v.event_code || v.campaign_code || v.source_event || '').trim().toUpperCase();
    const vEvId = v.event_id !== undefined && v.event_id !== null && v.event_id !== '' ? String(v.event_id) : '';

    if (v.event_is_active !== undefined && v.event_is_active !== null) {
        return !isEventActiveFlag({ is_active: v.event_is_active });
    }
    if (vCode && __eventStatusByVoucherCode.has(vCode)) {
        return __eventStatusByVoucherCode.get(vCode) === false;
    }
    if (vEvCode && __eventStatusByCode.has(vEvCode)) {
        return __eventStatusByCode.get(vEvCode) === false;
    }
    if (vEvId && __eventStatusById.has(vEvId)) {
        return __eventStatusById.get(vEvId) === false;
    }
    if ((vEvCode || vEvId) && __activeEventsList.length === 0 && (__eventStatusByCode.size > 0 || __eventStatusById.size > 0)) {
        return true;
    }
    return false;
}

async function loadHomeVouchersStrip() {
    const stripBox = document.getElementById('homeVoucherStrip');
    if (!stripBox) return;
    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const uid = user ? user.id : '';
    try {
        const res = await fetch(`/api/vouchers/list?user_id=${uid}&_t=${Date.now()}`, { cache: 'no-store' });
        if (!res.ok) return;
        const data = await res.json();
        const rawList = Array.isArray(data) ? data : (data.home_vouchers || data.vouchers || []);

        const nonExpiredList = rawList.filter(v =>
            !v.is_expired &&
            !v.is_out_of_stock &&
            (v.remaining_uses === undefined || v.remaining_uses > 0)
        );
        __allHomeVouchersCache = nonExpiredList;

        // Ưu tiên đưa các voucher thuộc sự kiện đang bật lên đầu dải hiển thị
        const sortedList = [...nonExpiredList].sort((a, b) => {
            const aDis = isVoucherDisabledByAdminEvent(a) ? 1 : 0;
            const bDis = isVoucherDisabledByAdminEvent(b) ? 1 : 0;
            if (aDis !== bDis) return aDis - bDis;
            const aIsEv = (a.event_code || a.campaign_code || __eventStatusByVoucherCode.has(String(a.code || '').toUpperCase())) ? 0 : 1;
            const bIsEv = (b.event_code || b.campaign_code || __eventStatusByVoucherCode.has(String(b.code || '').toUpperCase())) ? 0 : 1;
            return aIsEv - bIsEv;
        });

        const displayList = sortedList.slice(0, 6);
        renderSelectedActiveEventBanner(__selectedActiveEventIdx);

        if (!displayList.length) {
            stripBox.innerHTML = '';
            return;
        }

        stripBox.innerHTML = displayList.map(v => {
            const eventDisabled = isVoucherDisabledByAdminEvent(v);
            const claimed = Boolean(v.is_claimed);
            const used = Boolean(v.is_used);
            const canClick = !eventDisabled && !claimed && !used && v.can_claim !== false;

            let btnText = 'Lưu Mã';
            let btnCls = 'btn-nvidia';
            if (eventDisabled) {
                btnText = '⏸️ Sự kiện đã tắt';
                btnCls = 'btn-outline-secondary';
            } else if (used) {
                btnText = 'Đã Dùng';
                btnCls = 'btn-outline-secondary';
            } else if (claimed) {
                btnText = '✓ Đã Lưu Ví';
                btnCls = 'btn-outline-success';
            }

            const tagName = v.event_code || v.campaign_code || (__eventStatusByVoucherCode.has(String(v.code || '').toUpperCase()) ? 'SỰ KIỆN' : '');
            const eventTagHtml = tagName
                ? `<span class="badge ${eventDisabled ? 'bg-secondary' : 'bg-warning text-dark'}" style="font-size:9px;">${eventDisabled ? 'Tạm tắt' : ('🎉 ' + tagName)}</span>`
                : `<small class="text-nvidia fw-bold" style="font-size:9.5px;">Còn ${v.remaining_uses ?? 20}</small>`;

            return `
                <div class="col-6 col-sm-4 col-md-3 col-lg-2">
                    <div class="nv-adaptive-card p-2 h-100 d-flex flex-column justify-content-between ${eventDisabled ? 'opacity-50' : ''}">
                        <div>
                            <div class="d-flex justify-content-between align-items-center mb-1 gap-1">
                                <span class="badge ${eventDisabled ? 'bg-secondary' : 'bg-danger'} font-monospace" style="font-size:10px;">${v.code}</span>
                                ${eventTagHtml}
                            </div>
                            <div class="fw-bold text-truncate" style="font-size:11.5px;">${v.title || ('Giảm ' + formatVND(v.discount_value))}</div>
                            <small class="text-muted d-block" style="font-size:10px;">Đơn từ: ${formatVND(v.min_order_value || 0)}</small>
                        </div>
                        <button type="button"
                                class="btn btn-sm mt-1 py-0 fw-bold ${btnCls}"
                                style="font-size:11px;"
                                ${canClick ? '' : 'disabled'}
                                onclick="claimHomeStarterVoucher('${v.code}')">
                            ${btnText}
                        </button>
                    </div>
                </div>
            `;
        }).join('');
    } catch (e) {}
}

async function syncEventsAndVouchersRealtime() {
    if (__isSyncingEventsAndVouchers) return;
    __isSyncingEventsAndVouchers = true;
    try {
        await loadHomeActiveEventBanner();
        await loadHomeVouchersStrip();
    } finally {
        __isSyncingEventsAndVouchers = false;
    }
}
window.syncEventsAndVouchersRealtime = syncEventsAndVouchersRealtime;

async function claimHomeStarterVoucher(code) {
    const normCode = String(code || '').trim().toUpperCase();
    if (!normCode) return;

    const targetVoucher = __allHomeVouchersCache.find(v => String(v.code || '').trim().toUpperCase() === normCode);
    if ((targetVoucher && isVoucherDisabledByAdminEvent(targetVoucher)) || (__eventStatusByVoucherCode.get(normCode) === false)) {
        if (typeof notifyToast === 'function') {
            notifyToast('⏸️ Sự kiện của mã voucher này đã bị Admin tắt!', 'warning');
        }
        await syncEventsAndVouchersRealtime();
        return;
    }

    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const uid = user && user.id ? user.id : 13;
    try {
        const res = await fetch('/api/vouchers/claim', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: uid, code: normCode, voucher_code: normCode })
        });
        const data = await res.json();
        if (typeof notifyToast === 'function') {
            notifyToast(data.message || data.error || `Đã lưu mã ${normCode}!`, res.ok ? 'success' : 'warning');
        }
        await syncEventsAndVouchersRealtime();
    } catch (e) {}
}
window.claimHomeStarterVoucher = claimHomeStarterVoucher;

function filterHomeByShopTier(tierKey) {
    const tierEl = document.getElementById('homeFilterShopTier');
    if (tierEl) tierEl.value = tierKey;
    loadProducts();
    document.getElementById('allProductsSection')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}
window.filterHomeByShopTier = filterHomeByShopTier;

function renderFeaturedStoresStrip() {
    const box = document.getElementById('homeStoresStrip');
    if (!box) return;

    const brandCatalog = [
        { title: "ASUS ROG Official Mall", tier: "mall", badge: "👑 Flagship", voucher: "Giảm 150K", rating: 4.9, icon: "🎮" },
        { title: "MSI Gaming Flagship", tier: "mall", badge: "👑 Shop Mall", voucher: "Giảm 100K", rating: 4.9, icon: "⚡" },
        { title: "Logitech G Official", tier: "mall", badge: "👑 Shop Mall", voucher: "Freeship", rating: 5.0, icon: "🎧" },
        { title: "Corsair & Elgato VN", tier: "mall", badge: "👑 Shop Mall", voucher: "Giảm 80K", rating: 4.8, icon: "🖥️" },
        { title: "Samsung Memory Mall", tier: "mall", badge: "👑 Shop Mall", voucher: "Giảm 50K", rating: 4.9, icon: "💾" },
        { title: "Smart Home & Care 247", tier: "favorite", badge: "⭐ Yêu Thích", voucher: "Giảm 30K", rating: 4.8, icon: "⌚" }
    ];

    const baseList = __homeFeaturedStoresCache.length ? __homeFeaturedStoresCache.slice(0, 6) : brandCatalog.map((m, i) => ({ id: i + 1, product_count: 24 + i * 5 }));

    box.innerHTML = baseList.map((s, idx) => {
        const meta = brandCatalog[idx % brandCatalog.length];
        const rawName = (s.store_name || s.company_name || s.full_name || '').trim();
        const displayName = (!rawName || rawName.toLowerCase().includes('nivida official') || rawName.toLowerCase().includes('quản trị')) ? meta.title : rawName;
        const tierKey = s.shop_tier || meta.tier;
        const isMall = tierKey === 'mall';
        const badgeCls = isMall ? 'bg-danger' : 'bg-warning text-dark';
        const vTag = s.voucher_tag || meta.voucher;

        return `
            <div class="col-6 col-sm-4 col-md-4 col-lg-2">
                <a href="/services/seller/store.html?seller_id=${s.id || (idx + 1)}" class="text-decoration-none">
                    <div class="nv-adaptive-card p-2 h-100 d-flex flex-column justify-content-between">
                        <div class="d-flex align-items-center gap-2 mb-1">
                            <div class="rounded-3 d-flex align-items-center justify-content-center fw-bold flex-shrink-0"
                                 style="width:34px;height:34px;background:rgba(118,185,0,0.15);border:1px solid #76b900;font-size:16px;">
                                ${meta.icon}
                            </div>
                            <div class="text-truncate">
                                <div class="fw-bold text-truncate" style="font-size:11.5px;" title="${displayName}">${displayName}</div>
                                <span class="badge ${badgeCls}" style="font-size:9px;">${meta.badge}</span>
                                <span class="badge bg-success" style="font-size:9px;">${vTag}</span>
                            </div>
                        </div>
                        <div class="d-flex justify-content-between align-items-center border-top pt-1" style="font-size:10px;">
                            <span class="text-muted">⭐ ${s.rating || meta.rating} • ${s.product_count || 32} SP</span>
                            <span class="text-nvidia fw-bold">Vào Shop ➔</span>
                        </div>
                    </div>
                </a>
            </div>
        `;
    }).join('');
}

function syncUrlParamsToFilters() {
    const params = new URLSearchParams(window.location.search);
    const ordRedirect = params.get('ord');
    if (ordRedirect) {
        window.location.href = `/services/seller/order-detail.html?id=${encodeURIComponent(ordRedirect)}`;
        return;
    }
    const prodRedirect = params.get('p');
    if (prodRedirect) {
        window.location.href = `/services/product/product-detail.html?id=${encodeURIComponent(prodRedirect)}`;
        return;
    }

    const cat = params.get('cat') || params.get('category') || '';
    const brand = params.get('brand') || '';
    const ageGroup = params.get('age_group') || params.get('target_age') || '';
    const needKw = params.get('keyword') || params.get('need_keyword') || '';
    const q = params.get('q') || '';
    const shopTier = params.get('shop_tier') || '';
    const sortBy = params.get('sort_by') || '';

    const catEl = document.getElementById('homeFilterCategory');
    if (catEl && cat) catEl.value = cat;
    const brandEl = document.getElementById('homeFilterBrand');
    if (brandEl && brand) brandEl.value = brand;
    const ageEl = document.getElementById('homeFilterAgeGroup');
    if (ageEl && ageGroup) ageEl.value = normalizeAgeGroupCode(ageGroup) || ageGroup;
    if (needKw) __selectedNeedKeyword = needKw;
    const tierEl = document.getElementById('homeFilterShopTier');
    if (tierEl && shopTier) tierEl.value = shopTier;
    const sortEl = document.getElementById('homeFilterSortBy');
    if (sortEl && sortBy) sortEl.value = sortBy;

    const searchInput = document.getElementById('globalSearchInput');
    if (searchInput && q) searchInput.value = q;
    const localSearch = document.getElementById('searchInput');
    if (localSearch && q) localSearch.value = q;
}

function resetHomeAllFilters() {
    const catEl = document.getElementById('homeFilterCategory');
    if (catEl) catEl.value = '';
    const brandEl = document.getElementById('homeFilterBrand');
    if (brandEl) brandEl.value = '';
    const ageEl = document.getElementById('homeFilterAgeGroup');
    if (ageEl) ageEl.value = '';
    __selectedNeedKeyword = '';
    renderHomeDemandKeywords('');
    const tierEl = document.getElementById('homeFilterShopTier');
    if (tierEl) tierEl.value = '';
    const sortEl = document.getElementById('homeFilterSortBy');
    if (sortEl) sortEl.value = 'popular';
    const flashEl = document.getElementById('homeFilterFlashSale');
    if (flashEl) flashEl.checked = false;
    const searchInput = document.getElementById('globalSearchInput');
    if (searchInput) searchInput.value = '';
    const localSearch = document.getElementById('searchInput');
    if (localSearch) localSearch.value = '';
    window.history.replaceState({}, '', '/services/home/index.html');
    loadProducts();
}
window.resetHomeAllFilters = resetHomeAllFilters;

let __homeCurrentPage = 1;
const __homePageSize = 24;
let __homeRenderRafId = null;

function renderHomeProductsPage(page = 1) {
    const listEl = document.getElementById('productList');
    if (!listEl) return;
    const total = __homeAllProductsCache.length;

    if (__homeRenderRafId) {
        cancelAnimationFrame(__homeRenderRafId);
        __homeRenderRafId = null;
    }

    __homeRenderRafId = requestAnimationFrame(() => {
        if (!total) {
            listEl.innerHTML = `
                <div class="col-12 text-center py-5">
                    <div class="fs-2 mb-2">🔍</div>
                    <h6 class="fw-bold">Không tìm thấy sản phẩm nào khớp bộ lọc kết hợp</h6>
                    <p class="small text-muted mb-2">Thử bỏ bớt điều kiện Hãng, Từ khóa nhu cầu hoặc Độ tuổi để mở rộng kết quả.</p>
                    <button type="button" class="btn btn-nvidia btn-sm mt-1 fw-bold" onclick="resetHomeAllFilters()">🔄 Xem Toàn Bộ Sản Phẩm</button>
                </div>
            `;
            const oldPag = document.getElementById('homePaginationContainer');
            if (oldPag) oldPag.remove();
            return;
        }

        const totalPages = Math.ceil(total / __homePageSize);
        __homeCurrentPage = Math.max(1, Math.min(page, totalPages));
        const startIdx = (__homeCurrentPage - 1) * __homePageSize;
        const endIdx = Math.min(startIdx + __homePageSize, total);
        const pageProducts = __homeAllProductsCache.slice(startIdx, endIdx);

        listEl.innerHTML = pageProducts.map(p => buildProductCardHtml(p)).join('');

        if (typeof window.applyProductGridDensity === 'function') {
            window.applyProductGridDensity(localStorage.getItem('nvx_grid_density') || '4');
        }
        if (typeof window.syncActiveIconSetAcrossWebsite === 'function') {
            window.syncActiveIconSetAcrossWebsite();
        }

        let pagContainer = document.getElementById('homePaginationContainer');
        if (!pagContainer) {
            pagContainer = document.createElement('div');
            pagContainer.id = 'homePaginationContainer';
            pagContainer.className = 'col-12 mt-4';
            listEl.parentNode.insertBefore(pagContainer, listEl.nextSibling);
        }

        if (totalPages <= 1) {
            pagContainer.innerHTML = '';
            return;
        }

        let pageButtonsHtml = '';
        const maxVisible = 7;
        let startPage = Math.max(1, __homeCurrentPage - 3);
        let endPage = Math.min(totalPages, startPage + maxVisible - 1);
        if (endPage - startPage < maxVisible - 1) {
            startPage = Math.max(1, endPage - maxVisible + 1);
        }

        if (startPage > 1) {
            pageButtonsHtml += `<button type="button" class="btn btn-sm btn-outline-secondary px-2" onclick="changeHomeProductPage(1)">1</button>`;
            if (startPage > 2) pageButtonsHtml += `<span class="px-1 text-muted">...</span>`;
        }

        for (let p = startPage; p <= endPage; p++) {
            const isActive = (p === __homeCurrentPage);
            pageButtonsHtml += `
                <button type="button" class="btn btn-sm ${isActive ? 'btn-nvidia fw-bold' : 'btn-outline-secondary'} px-2" onclick="changeHomeProductPage(${p})">
                    ${p}
                </button>
            `;
        }

        if (endPage < totalPages) {
            if (endPage < totalPages - 1) pageButtonsHtml += `<span class="px-1 text-muted">...</span>`;
            pageButtonsHtml += `<button type="button" class="btn btn-sm btn-outline-secondary px-2" onclick="changeHomeProductPage(${totalPages})">${totalPages}</button>`;
        }

        pagContainer.innerHTML = `
            <div class="nv-adaptive-card p-3 d-flex flex-wrap justify-content-between align-items-center gap-2 border shadow-sm">
                <div class="small text-muted">
                    ⚡ Hiển thị <strong>${startIdx + 1} - ${endIdx}</strong> trên <strong>${total.toLocaleString('vi-VN')}</strong> sản phẩm (Trang <strong>${__homeCurrentPage}</strong>/<strong>${totalPages}</strong>)
                </div>
                <div class="d-flex flex-wrap align-items-center gap-1">
                    <button type="button" class="btn btn-sm btn-outline-secondary px-3" ${__homeCurrentPage <= 1 ? 'disabled' : ''} onclick="changeHomeProductPage(${__homeCurrentPage - 1})">
                        ◀ Trang Trước
                    </button>
                    ${pageButtonsHtml}
                    <button type="button" class="btn btn-sm btn-outline-secondary px-3" ${__homeCurrentPage >= totalPages ? 'disabled' : ''} onclick="changeHomeProductPage(${__homeCurrentPage + 1})">
                        Trang Sau ▶
                    </button>
                </div>
            </div>
        `;
    });
}
window.renderHomeProductsPage = renderHomeProductsPage;

function changeHomeProductPage(newPage) {
    renderHomeProductsPage(newPage);
    document.getElementById('allProductsSection')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}
window.changeHomeProductPage = changeHomeProductPage;

function applyCombinedSmartFilter(rawProducts, { brand, ageGroup, needKeyword }) {
    if (!Array.isArray(rawProducts) || !rawProducts.length) return [];

    return rawProducts.filter(p => {
        const meta = getProductClassificationMeta(p);

        if (brand) {
            const bLower = brand.toLowerCase();
            const prodBrand = (meta.brand || p.brand || '').toLowerCase();
            const prodName = (p.name || '').toLowerCase();
            if (!prodBrand.includes(bLower) && !prodName.includes(bLower)) {
                return false;
            }
        }

        if (ageGroup) {
            if (meta.ageCode !== ageGroup) {
                return false;
            }
        }

        if (needKeyword) {
            const kwLower = needKeyword.toLowerCase();
            const metaKw = (meta.highlightKeyword || '').toLowerCase();
            const haystack = `${metaKw} ${p.name || ''} ${p.description || ''} ${Array.isArray(p.keywords) ? p.keywords.join(' ') : ''}`.toLowerCase();
            if (!haystack.includes(kwLower)) {
                return false;
            }
        }

        return true;
    });
}

async function loadProducts() {
    const listEl = document.getElementById('productList');
    if (!listEl) return;

    const params = new URLSearchParams(window.location.search);
    const searchInput = document.getElementById('globalSearchInput');
    const localSearch = document.getElementById('searchInput');
    const q = (localSearch && localSearch.value.trim())
        ? localSearch.value.trim()
        : ((searchInput && searchInput.value.trim()) ? searchInput.value.trim() : (params.get('q') || ''));
    if (searchInput && q && !searchInput.value) searchInput.value = q;
    if (localSearch && q && !localSearch.value) localSearch.value = q;

    const cat = document.getElementById('homeFilterCategory')?.value || '';
    const brand = document.getElementById('homeFilterBrand')?.value || '';
    const ageGroup = document.getElementById('homeFilterAgeGroup')?.value || '';
    const needKeyword = __selectedNeedKeyword || '';
    const tier = document.getElementById('homeFilterShopTier')?.value || '';
    const sortBy = document.getElementById('homeFilterSortBy')?.value || 'popular';
    const flashOnly = document.getElementById('homeFilterFlashSale')?.checked ? '1' : '';

    const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
    const uid = user && user.id ? user.id : 13;
    const viewed = typeof getViewedProductIds === 'function' ? getViewedProductIds().join(',') : '';

    const qs = new URLSearchParams();
    if (q) qs.set('q', q);
    if (cat) qs.set('category', cat);
    if (brand) qs.set('brand', brand);
    if (ageGroup) {
        qs.set('age_group', ageGroup);
        qs.set('target_age', ageGroup);
    }
    if (needKeyword) {
        qs.set('keyword', needKeyword);
        qs.set('need_keyword', needKeyword);
    }
    if (tier) qs.set('shop_tier', tier);
    if (sortBy) qs.set('sort_by', sortBy);
    if (flashOnly) qs.set('flash_sale', '1');
    qs.set('user_id', String(uid));
    if (viewed) qs.set('viewed_ids', viewed);

    try {
        const res = await fetch(`/api/home/products?${qs.toString()}`);
        if (!res.ok) return;
        const data = await res.json();
        const apiProducts = data.products || [];

        const filteredProducts = applyCombinedSmartFilter(apiProducts, {
            brand,
            ageGroup,
            needKeyword
        });
        __homeAllProductsCache = filteredProducts;

        if (Array.isArray(data.stores) && data.stores.length && !__homeFeaturedStoresCache.length) {
            __homeFeaturedStoresCache = data.stores;
            renderFeaturedStoresStrip();
        }

        const totalBadge = document.getElementById('homeTotalProductsBadge');
        if (totalBadge) totalBadge.textContent = `${filteredProducts.length.toLocaleString('vi-VN')} SP`;

        const reasonEl = document.getElementById('recommendationReasonText');
        if (reasonEl) {
            const activeTags = [];
            if (cat) activeTags.push(`Danh mục: ${cat.toUpperCase()}`);
            if (brand) activeTags.push(`Hãng: ${brand}`);
            if (needKeyword) activeTags.push(`Từ khóa: "${needKeyword}"`);
            if (ageGroup) activeTags.push(`Độ tuổi: ${ageGroup}`);
            if (activeTags.length) {
                reasonEl.textContent = `🎯 Đang lọc kết hợp: ${activeTags.join(' • ')} (${filteredProducts.length.toLocaleString('vi-VN')} sản phẩm phù hợp)`;
            } else if (data.recommendation_reason) {
                reasonEl.textContent = data.recommendation_reason;
            }
        }

        renderHomeProductsPage(1);
    } catch (e) {}
}
window.loadProducts = loadProducts;

function triggerAiCatCatchVisibleProduct(preferredKeyword = '') {
    if (typeof window.executeGlobalCatSearchBarHunt === 'function') {
        window.executeGlobalCatSearchBarHunt(preferredKeyword || 'RTX 4070');
    }
}
window.triggerAiCatCatchVisibleProduct = triggerAiCatCatchVisibleProduct;

document.addEventListener('DOMContentLoaded', async () => {
    syncUrlParamsToFilters();
    const initialCat = document.getElementById('homeFilterCategory')?.value || '';
    renderHomeDemandKeywords(initialCat);
    if (typeof window.applyProductGridDensity === 'function') {
        window.applyProductGridDensity(localStorage.getItem('nvx_grid_density') || '4');
    }
    renderFeaturedStoresStrip();
    await syncEventsAndVouchersRealtime();
    loadProducts();

    // Lắng nghe cập nhật sự kiện tức thì giữa các tab (Admin Bật/Tắt sự kiện)
    window.addEventListener('focus', syncEventsAndVouchersRealtime);
    document.addEventListener('visibilitychange', () => {
        if (!document.hidden) syncEventsAndVouchersRealtime();
    });
    window.addEventListener('storage', (e) => {
        if (!e.key || e.key.includes('event') || e.key.includes('voucher') || e.key.includes('nvx_')) {
            syncEventsAndVouchersRealtime();
        }
    });
    try {
        const bc = new BroadcastChannel('nvx_events_sync');
        bc.onmessage = () => syncEventsAndVouchersRealtime();
    } catch (e) {}

    setInterval(syncEventsAndVouchersRealtime, 12000);
});