/* ==========================================================================
   CORE/V19_UX_ACCESSIBILITY.JS — NEXORA MALL V19.0 (finnal)
   1. [FEAT-VIS-013] Tìm Kiếm Sản Phẩm Bằng Hình Ảnh (Canvas RGB + API SQLite)
   2. [FEAT-ACC-009.6] Đọc Màu Nhanh Vùng Pixel Dưới Chuột (Canvas/Img/DOM Sampling + 45+ Tên Màu VN + TTS)
   3. [FEAT-ACC-009.7] Hệ Thống Phím Tắt Đơn Giản & Thanh Truy Cập 1 Chạm Cho Người Khuyết Tật
   4. [FEAT-CAT-002.7] Ra Lệnh Giọng Nói Cho Mèo AI + Đọc Phản Hồi (TTS) + Lịch Sử Chat Cách Ly Theo User
   5. [FEAT-SEC-014] Đồng Bộ SSO Có Chữ Ký (_nx_sso) & Đăng Xuất Không Rò Rỉ Chat Giữa Các Tab
   ========================================================================== */
(function () {
    if (window.__nvxV19UxModuleLoaded) return;
    window.__nvxV19UxModuleLoaded = true;

    /* ----------------------------------------------------------------------
       1. TỪ ĐIỂN 45+ MÀU SẮC TIẾNG VIỆT CHÍNH XÁC THEO HSL + RGB
       ---------------------------------------------------------------------- */
    function rgbToHslTuple(r, g, b) {
        var rn = r / 255, gn = g / 255, bn = b / 255;
        var mx = Math.max(rn, gn, bn), mn = Math.min(rn, gn, bn);
        var h = 0, s = 0, l = (mx + mn) / 2;
        if (mx !== mn) {
            var d = mx - mn;
            s = l > 0.5 ? d / (2 - mx - mn) : d / (mx + mn);
            if (mx === rn) h = (gn - bn) / d + (gn < bn ? 6 : 0);
            else if (mx === gn) h = (bn - rn) / d + 2;
            else h = (rn - gn) / d + 4;
            h *= 60;
        }
        return [Math.round(h), Math.round(s * 100), Math.round(l * 100)];
    }

    function getPreciseVietnameseColorName(rgb) {
        var r = Number(rgb[0] || 0), g = Number(rgb[1] || 0), b = Number(rgb[2] || 0);
        var hsl = rgbToHslTuple(r, g, b);
        var h = hsl[0], s = hsl[1], l = hsl[2];

        if (l <= 7) return 'Đen tuyền';
        if (l <= 16 && s < 20) return 'Đen than';
        if (l >= 96) return 'Trắng tinh';
        if (l >= 90 && s < 18) return 'Trắng sứ';
        if (s < 11) {
            if (l < 35) return 'Xám đậm';
            if (l < 62) return 'Xám trung tính';
            return 'Xám bạc nhạt';
        }
        if (s < 24 && l < 25) return 'Đen ánh xanh/xám';

        if (h < 12 || h >= 348) {
            if (l < 30) return 'Đỏ đô đậm';
            if (l > 72) return 'Hồng đỏ nhạt';
            return 'Đỏ tươi';
        }
        if (h < 28) {
            if (l < 32) return 'Nâu đỏ đất';
            if (l < 52) return 'Cam đất';
            if (l > 75) return 'Cam đào nhạt';
            return 'Cam rực';
        }
        if (h < 45) {
            if (l < 34) return 'Nâu cafe';
            if (l > 78) return 'Kem vàng nhạt';
            return 'Vàng cam hổ phách';
        }
        if (h < 68) {
            if (l < 35) return 'Vàng ô-liu đậm';
            if (l > 78) return 'Vàng kem dịu';
            return 'Vàng chanh sáng';
        }
        if (h < 95) {
            if (l < 35) return 'Xanh rêu đậm';
            return 'Xanh lá mạ (NVIDIA)';
        }
        if (h < 152) {
            if (l < 26) return 'Xanh lục bảo đậm';
            if (l > 74) return 'Xanh bạc hà nhạt';
            return 'Xanh lá lục bảo';
        }
        if (h < 178) {
            if (l < 32) return 'Xanh cổ vịt đậm';
            return 'Xanh ngọc bích';
        }
        if (h < 205) {
            if (l < 34) return 'Xanh lam biển sâu';
            if (l > 74) return 'Xanh da trời nhạt';
            return 'Xanh Cyan sáng';
        }
        if (h < 238) {
            if (l < 24) return 'Xanh Navy tối';
            if (l < 44) return 'Xanh dương đậm';
            if (l > 74) return 'Xanh dương pastel';
            return 'Xanh dương tươi';
        }
        if (h < 268) {
            if (l < 30) return 'Xanh chàm Indigo đậm';
            return 'Tím xanh Hoàng gia';
        }
        if (h < 298) {
            if (l < 30) return 'Tím than đậm';
            if (l > 74) return 'Tím oải hương nhạt';
            return 'Tím Neon';
        }
        if (h < 332) {
            if (l < 32) return 'Tím mận đậm';
            if (l > 74) return 'Hồng phấn nhạt';
            return 'Hồng cánh sen';
        }
        return l > 68 ? 'Hồng san hô' : 'Đỏ hồng rượu vang';
    }
    window.getPreciseVietnameseColorName = getPreciseVietnameseColorName;

    function rgbToHexStr(rgb) {
        function hx(n) { return Math.max(0, Math.min(255, Math.round(n || 0))).toString(16).padStart(2, '0'); }
        return ('#' + hx(rgb[0]) + hx(rgb[1]) + hx(rgb[2])).toUpperCase();
    }

    function parseCssRgba(str) {
        if (!str || str === 'transparent') return null;
        var m = String(str).match(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*([\d.]+))?\s*\)/i);
        if (!m) return null;
        var a = m[4] !== undefined ? parseFloat(m[4]) : 1;
        if (a <= 0.05) return null;
        return [parseInt(m[1], 10), parseInt(m[2], 10), parseInt(m[3], 10)];
    }

    function parseGradientFirstRgb(bgImgStr) {
        if (!bgImgStr || bgImgStr === 'none') return null;
        var m = String(bgImgStr).match(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/i);
        if (m) return [parseInt(m[1], 10), parseInt(m[2], 10), parseInt(m[3], 10)];
        return null;
    }

    var __imgCanvasSampleCache = new WeakMap();

    function samplePixelFromElementAtPoint(el, clientX, clientY) {
        if (!el) return null;
        try {
            // 1. Lấy mẫu pixel trực tiếp từ Canvas 2D (Biểu đồ, Thẻ 3D, Radar...)
            if (el.tagName === 'CANVAS') {
                var cRect = el.getBoundingClientRect();
                if (cRect.width > 0 && cRect.height > 0) {
                    var cx = Math.floor(((clientX - cRect.left) / cRect.width) * el.width);
                    var cy = Math.floor(((clientY - cRect.top) / cRect.height) * el.height);
                    var cCtx = el.getContext('2d');
                    if (cCtx) {
                        var px = cCtx.getImageData(Math.max(0, Math.min(el.width - 1, cx)), Math.max(0, Math.min(el.height - 1, cy)), 1, 1).data;
                        if (px && px[3] > 20) {
                            return { rgb: [px[0], px[1], px[2]], source: 'Pixel Canvas' };
                        }
                    }
                }
            }

            // 2. Lấy mẫu pixel thực tế từ <img> (Ảnh sản phẩm, Banner, Icon...) qua offscreen canvas cache
            if (el.tagName === 'IMG' && el.complete && el.naturalWidth > 0) {
                var iRect = el.getBoundingClientRect();
                if (iRect.width > 0 && iRect.height > 0) {
                    var cached = __imgCanvasSampleCache.get(el);
                    if (!cached) {
                        var off = document.createElement('canvas');
                        var sw = Math.min(240, el.naturalWidth);
                        var sh = Math.max(1, Math.round((el.naturalHeight / el.naturalWidth) * sw));
                        off.width = sw;
                        off.height = sh;
                        var oCtx = off.getContext('2d', { willReadFrequently: true });
                        oCtx.drawImage(el, 0, 0, sw, sh);
                        cached = { canvas: off, ctx: oCtx, w: sw, h: sh };
                        __imgCanvasSampleCache.set(el, cached);
                    }
                    var ix = Math.floor(((clientX - iRect.left) / iRect.width) * cached.w);
                    var iy = Math.floor(((clientY - iRect.top) / iRect.height) * cached.h);
                    ix = Math.max(0, Math.min(cached.w - 1, ix));
                    iy = Math.max(0, Math.min(cached.h - 1, iy));
                    var imgPx = cached.ctx.getImageData(ix, iy, 1, 1).data;
                    if (imgPx && imgPx[3] > 20) {
                        return { rgb: [imgPx[0], imgPx[1], imgPx[2]], source: 'Pixel Ảnh' };
                    }
                }
            }
        } catch (e) {}

        // 3. Duyệt ngược DOM đọc màu nền / gradient / màu chữ thực tế
        var node = el;
        while (node && node.nodeType === 1) {
            var cs = window.getComputedStyle(node);
            var bgRgb = parseCssRgba(cs.backgroundColor);
            if (bgRgb) return { rgb: bgRgb, source: 'Vùng Giao Diện', textRgb: parseCssRgba(cs.color) };
            var gradRgb = parseGradientFirstRgb(cs.backgroundImage);
            if (gradRgb) return { rgb: gradRgb, source: 'Dải Màu Gradient', textRgb: parseCssRgba(cs.color) };
            node = node.parentElement;
        }
        return { rgb: [248, 250, 252], source: 'Nền Trang' };
    }
    window.samplePixelFromElementAtPoint = samplePixelFromElementAtPoint;

    /* ----------------------------------------------------------------------
       2. KÍNH LÚP MÈO ĐỌC MÀU NHANH VÙNG PIXEL DƯỚI CON TRỎ CHUỘT (~120ms + TTS)
       ---------------------------------------------------------------------- */
    var __lastSpokenColorName = '';
    var __lastSpeakTs = 0;
    var __pixelMoveDebounce = null;

    function speakColorFastVi(textStr, forceSpeak) {
        if (!('speechSynthesis' in window)) return;
        if (!forceSpeak && localStorage.getItem('nvx_color_tts_enabled') === '0') return;
        try {
            var now = Date.now();
            if (!forceSpeak && now - __lastSpeakTs < 950) return;
            __lastSpeakTs = now;
            window.speechSynthesis.cancel();
            var utt = new SpeechSynthesisUtterance(textStr);
            utt.lang = 'vi-VN';
            utt.rate = 1.15;
            window.speechSynthesis.speak(utt);
        } catch (e) {}
    }
    window.speakColorFastVi = speakColorFastVi;

    function ensurePixelLoupeDom() {
        var box = document.getElementById('nvxPixelColorLoupe');
        if (box) return box;
        box = document.createElement('div');
        box.id = 'nvxPixelColorLoupe';
        box.setAttribute('aria-live', 'polite');
        box.style.cssText =
            'position:fixed;left:16px;top:16px;z-index:2147483646;display:none;pointer-events:none;' +
            'background:rgba(15,23,42,0.94);color:#f8fafc;border:2px solid #10b981;border-radius:14px;' +
            'padding:8px 12px;box-shadow:0 12px 30px rgba(0,0,0,0.45);min-width:210px;max-width:290px;' +
            'font-family:system-ui,-apple-system,sans-serif;font-size:12px;backdrop-filter:blur(8px);';
        box.innerHTML =
            '<div style="display:flex;align-items:center;gap:10px;">' +
                '<div id="nvxLoupeSwatch" style="width:34px;height:34px;border-radius:10px;border:2px solid #fff;flex-shrink:0;background:#10b981;"></div>' +
                '<div style="min-width:0;">' +
                    '<div style="font-size:10px;color:#6ee7b7;font-weight:800;letter-spacing:0.3px;">🐱 MÈO ĐỌC MÀU PIXEL NHANH (Alt+C)</div>' +
                    '<div id="nvxLoupeColorName" style="font-weight:900;font-size:13.5px;color:#ffffff;">Xanh lá lục bảo</div>' +
                    '<div id="nvxLoupeMeta" style="font-size:10.5px;color:#cbd5e1;font-family:monospace;">#10B981 • RGB(16,185,129)</div>' +
                '</div>' +
            '</div>';
        document.body.appendChild(box);
        return box;
    }

    function updateFastPixelColorLoupe(clientX, clientY, targetEl) {
        if (localStorage.getItem('nvx_color_hover_assist_enabled') !== '1') {
            var oldBox = document.getElementById('nvxPixelColorLoupe');
            if (oldBox) oldBox.style.display = 'none';
            return;
        }
        var box = ensurePixelLoupeDom();
        var sample = samplePixelFromElementAtPoint(targetEl, clientX, clientY);
        if (!sample || !sample.rgb) return;
        var rgb = sample.rgb;
        var hex = rgbToHexStr(rgb);
        var viName = getPreciseVietnameseColorName(rgb);

        var sw = document.getElementById('nvxLoupeSwatch');
        var nm = document.getElementById('nvxLoupeColorName');
        var mt = document.getElementById('nvxLoupeMeta');
        if (sw) sw.style.backgroundColor = hex;
        if (nm) nm.textContent = viName;
        if (mt) mt.textContent = hex + ' • RGB(' + rgb[0] + ',' + rgb[1] + ',' + rgb[2] + ') • ' + sample.source;

        var leftPos = Math.min(window.innerWidth - 295, Math.max(10, clientX + 18));
        var topPos = Math.min(window.innerHeight - 92, Math.max(10, clientY + 18));
        box.style.left = leftPos + 'px';
        box.style.top = topPos + 'px';
        box.style.display = 'block';

        if (viName !== __lastSpokenColorName) {
            __lastSpokenColorName = viName;
            if (window.__nividaCatInstance && typeof window.__nividaCatInstance.showBubble === 'function') {
                window.__nividaCatInstance.showBubble('🎨 Vùng chuột: ' + viName + ' (' + hex + ')', 2600);
            }
            speakColorFastVi('Màu ' + viName, false);
        }
    }

    function bindFastPixelColorReader() {
        if (window.__nvxFastPixelReaderBound) return;
        window.__nvxFastPixelReaderBound = true;
        document.addEventListener('mousemove', function (ev) {
            if (localStorage.getItem('nvx_color_hover_assist_enabled') !== '1') {
                var b = document.getElementById('nvxPixelColorLoupe');
                if (b && b.style.display !== 'none') b.style.display = 'none';
                return;
            }
            var cx = ev.clientX, cy = ev.clientY, tgt = ev.target;
            if (__pixelMoveDebounce) clearTimeout(__pixelMoveDebounce);
            __pixelMoveDebounce = setTimeout(function () {
                updateFastPixelColorLoupe(cx, cy, tgt);
            }, 90);
        }, { passive: true });
    }

    /* ----------------------------------------------------------------------
       3. TÌM KIẾM BẰNG HÌNH ẢNH (VISUAL IMAGE SEARCH MODAL + CANVAS EXTRACTOR)
       ---------------------------------------------------------------------- */
    function extractDominantRgbFromImageEl(imgEl) {
        try {
            var c = document.createElement('canvas');
            c.width = 40;
            c.height = 40;
            var ctx = c.getContext('2d');
            ctx.drawImage(imgEl, 0, 0, 40, 40);
            var data = ctx.getImageData(0, 0, 40, 40).data;
            var rSum = 0, gSum = 0, bSum = 0, cnt = 0;
            for (var i = 0; i < data.length; i += 4) {
                if (data[i + 3] < 80) continue;
                rSum += data[i];
                gSum += data[i + 1];
                bSum += data[i + 2];
                cnt++;
            }
            if (cnt > 0) return [Math.round(rSum / cnt), Math.round(gSum / cnt), Math.round(bSum / cnt)];
        } catch (e) {}
        return [30, 41, 59];
    }

    async function runVisualImageSearchRequest(payload) {
        var resBox = document.getElementById('nvxVisualSearchResultsGrid');
        var statusEl = document.getElementById('nvxVisualSearchStatus');
        if (statusEl) statusEl.innerHTML = '<span class="text-info fw-bold">⏳ Đang phân tích màu sắc, đặc trưng hình ảnh và tìm kiếm sản phẩm tương đồng...</span>';
        if (resBox) resBox.innerHTML = '';

        try {
            var res = await fetch('/api/products/visual-search', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload || {})
            });
            var data = await res.json();
            if (!res.ok || !data.ok) {
                if (statusEl) statusEl.innerHTML = '<span class="text-danger fw-bold">❌ ' + (data.error || 'Không thể tìm kiếm hình ảnh!') + '</span>';
                return;
            }
            if (statusEl) {
                statusEl.innerHTML = '<span class="text-success fw-bold">' + data.message + '</span>';
            }
            var prods = data.products || [];
            if (!prods.length) {
                if (resBox) resBox.innerHTML = '<div class="col-12 text-center text-muted py-3">Chưa tìm thấy sản phẩm tương đồng.</div>';
                return;
            }
            if (resBox) {
                resBox.innerHTML = prods.map(function (p) {
                    var imgUrl = (typeof window.getProductImageUrl === 'function') ? window.getProductImageUrl(p) : (p.image_url || '/assets/icons/icon.png');
                    var priceTxt = Number(p.price || 0).toLocaleString('vi-VN') + ' ₫';
                    return (
                        '<div class="col-6 col-md-4">' +
                            '<a href="/services/product/product-detail.html?id=' + p.id + '" class="text-decoration-none d-block h-100">' +
                                '<div class="p-2 rounded-3 border h-100 d-flex flex-column justify-content-between" style="background:rgba(15,23,42,0.75);border-color:rgba(16,185,129,0.45)!important;color:#f8fafc;">' +
                                    '<div>' +
                                        '<div class="d-flex justify-content-between align-items-center mb-1">' +
                                            '<span class="badge bg-success" style="font-size:10px;">Khớp ' + (p.similarity_score || 88) + '%</span>' +
                                            '<span class="badge bg-secondary" style="font-size:9.5px;">' + String(p.category || 'SP').toUpperCase() + '</span>' +
                                        '</div>' +
                                        '<div class="text-center mb-1" style="height:82px;display:flex;align-items:center;justify-content:center;background:#090d16;border-radius:8px;padding:4px;">' +
                                            '<img src="' + imgUrl + '" alt="" style="max-height:74px;max-width:100%;object-fit:contain;">' +
                                        '</div>' +
                                        '<div class="fw-bold small text-truncate" title="' + String(p.name || '').replace(/"/g, '') + '">' + (p.name || '') + '</div>' +
                                        '<div style="font-size:10px;color:#94a3b8;" class="text-truncate">' + (p.matched_reason || '') + '</div>' +
                                    '</div>' +
                                    '<div class="fw-bold text-nvidia small mt-1">' + priceTxt + '</div>' +
                                '</div>' +
                            '</a>' +
                        '</div>'
                    );
                }).join('');
            }
        } catch (err) {
            if (statusEl) statusEl.innerHTML = '<span class="text-danger fw-bold">❌ Lỗi kết nối API Tìm kiếm Hình ảnh!</span>';
        }
    }

    function handleVisualSearchFileObject(fileObj) {
        if (!fileObj) return;
        var previewWrap = document.getElementById('nvxVisualSearchPreviewWrap');
        var previewImg = document.getElementById('nvxVisualSearchPreviewImg');
        var reader = new FileReader();
        reader.onload = function (ev) {
            var dataUrl = ev.target.result;
            if (previewImg) {
                previewImg.onload = function () {
                    var domRgb = extractDominantRgbFromImageEl(previewImg);
                    runVisualImageSearchRequest({
                        filename: fileObj.name || 'upload_product.png',
                        dominant_rgb: domRgb,
                        category_hint: (document.getElementById('nvxVisualSearchHintInput') || {}).value || ''
                    });
                };
                previewImg.src = dataUrl;
            }
            if (previewWrap) previewWrap.classList.remove('d-none');
        };
        reader.readAsDataURL(fileObj);
    }

    function runVisualSearchSamplePreset(catKey, labelHint, rgbArr) {
        var hintInp = document.getElementById('nvxVisualSearchHintInput');
        if (hintInp) hintInp.value = labelHint;
        runVisualImageSearchRequest({
            filename: catKey + '_sample.png',
            category_hint: labelHint,
            dominant_rgb: rgbArr || [16, 185, 129]
        });
    }
    window.runVisualSearchSamplePreset = runVisualSearchSamplePreset;

    var __nvxVisualCamStream = null;
    var __nvxVisualCamFacing = 'environment';
    var __nvxVisualModalPasteHandler = null;
    var __nvxVisualModalKeyHandler = null;

    function stopVisualSearchCameraStream() {
        if (__nvxVisualCamStream) {
            try {
                __nvxVisualCamStream.getTracks().forEach(function (t) { t.stop(); });
            } catch (e) {}
            __nvxVisualCamStream = null;
        }
        var vid = document.getElementById('nvxVisualCamVideo');
        if (vid) {
            try { vid.srcObject = null; } catch (e) {}
        }
    }
    window.stopVisualSearchCameraStream = stopVisualSearchCameraStream;

    function closeVisualImageSearchModal() {
        stopVisualSearchCameraStream();
        if (__nvxVisualModalPasteHandler) {
            document.removeEventListener('paste', __nvxVisualModalPasteHandler);
            __nvxVisualModalPasteHandler = null;
        }
        if (__nvxVisualModalKeyHandler) {
            document.removeEventListener('keydown', __nvxVisualModalKeyHandler);
            __nvxVisualModalKeyHandler = null;
        }
        var m = document.getElementById('nvxImageSearchModal');
        if (m) m.remove();
    }
    window.closeVisualImageSearchModal = closeVisualImageSearchModal;

    async function startVisualSearchCameraStream() {
        stopVisualSearchCameraStream();
        var vid = document.getElementById('nvxVisualCamVideo');
        var errBox = document.getElementById('nvxVisualCamError');
        var capBtn = document.getElementById('nvxVisualCamCaptureBtn');
        if (errBox) {
            errBox.classList.add('d-none');
            errBox.innerHTML = '';
        }
        if (capBtn) capBtn.disabled = true;

        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            if (errBox) {
                errBox.classList.remove('d-none');
                errBox.innerHTML = '⚠️ Trình duyệt hoặc thiết bị hiện tại chưa hỗ trợ bật camera trực tiếp. Bạn có thể chuyển sang tab <strong>Kéo Thả / Chọn Ảnh</strong> hoặc chụp bằng ứng dụng máy ảnh.';
            }
            return;
        }

        try {
            var stream = null;
            try {
                stream = await navigator.mediaDevices.getUserMedia({
                    video: { facingMode: { ideal: __nvxVisualCamFacing }, width: { ideal: 960 }, height: { ideal: 720 } },
                    audio: false
                });
            } catch (e1) {
                stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
            }
            __nvxVisualCamStream = stream;
            if (vid) {
                vid.srcObject = stream;
                await vid.play().catch(function () {});
            }
            if (capBtn) capBtn.disabled = false;
        } catch (err) {
            if (errBox) {
                errBox.classList.remove('d-none');
                errBox.innerHTML =
                    '⚠️ Không thể mở camera (chưa cấp quyền hoặc máy tính không có webcam). ' +
                    '<button type="button" class="btn btn-outline-warning btn-sm py-0 px-2 ms-1" onclick="switchVisualSearchMode(\'drop\')">↩ Quay lại Kéo Thả Ảnh</button>';
            }
        }
    }
    window.startVisualSearchCameraStream = startVisualSearchCameraStream;

    function flipVisualSearchCamera() {
        __nvxVisualCamFacing = (__nvxVisualCamFacing === 'environment') ? 'user' : 'environment';
        startVisualSearchCameraStream();
    }
    window.flipVisualSearchCamera = flipVisualSearchCamera;

    function captureVisualSearchCameraFrame() {
        var vid = document.getElementById('nvxVisualCamVideo');
        var canvas = document.getElementById('nvxVisualCamCanvas');
        var previewWrap = document.getElementById('nvxVisualSearchPreviewWrap');
        var previewImg = document.getElementById('nvxVisualSearchPreviewImg');
        if (!vid || !canvas || !vid.videoWidth) {
            if (typeof window.notifyToast === 'function') {
                window.notifyToast('⚠️ Camera đang khởi động, vui lòng đợi 1 giây rồi chụp lại!', 'warning');
            }
            return;
        }
        canvas.width = vid.videoWidth;
        canvas.height = vid.videoHeight;
        var ctx = canvas.getContext('2d');
        ctx.drawImage(vid, 0, 0, canvas.width, canvas.height);
        var dataUrl = canvas.toDataURL('image/jpeg', 0.88);
        if (previewImg) {
            previewImg.onload = function () {
                var domRgb = extractDominantRgbFromImageEl(previewImg);
                runVisualImageSearchRequest({
                    filename: 'camera_capture_' + Date.now() + '.jpg',
                    dominant_rgb: domRgb,
                    category_hint: (document.getElementById('nvxVisualSearchHintInput') || {}).value || ''
                });
            };
            previewImg.src = dataUrl;
        }
        if (previewWrap) previewWrap.classList.remove('d-none');
        stopVisualSearchCameraStream();
        switchVisualSearchMode('drop', true);
    }
    window.captureVisualSearchCameraFrame = captureVisualSearchCameraFrame;

    function switchVisualSearchMode(mode, skipStopReset) {
        var dropPane = document.getElementById('nvxVisualDropPane');
        var camPane = document.getElementById('nvxVisualCamPane');
        var dropBtn = document.getElementById('nvxVisualDropTabBtn');
        var camBtn = document.getElementById('nvxVisualCamTabBtn');
        var isCam = (mode === 'camera');

        if (dropPane) dropPane.classList.toggle('d-none', isCam);
        if (camPane) camPane.classList.toggle('d-none', !isCam);
        if (dropBtn) {
            dropBtn.className = isCam ? 'btn btn-outline-light btn-sm fw-bold flex-fill' : 'btn btn-nvidia btn-sm fw-bold flex-fill';
        }
        if (camBtn) {
            camBtn.className = isCam ? 'btn btn-nvidia btn-sm fw-bold flex-fill' : 'btn btn-outline-info btn-sm fw-bold flex-fill';
        }
        if (isCam) {
            startVisualSearchCameraStream();
        } else if (!skipStopReset) {
            stopVisualSearchCameraStream();
        }
    }
    window.switchVisualSearchMode = switchVisualSearchMode;

    function openVisualImageSearchModal() {
        closeVisualImageSearchModal();

        var modal = document.createElement('div');
        modal.id = 'nvxImageSearchModal';
        modal.style.cssText =
            'position:fixed;inset:0;z-index:2147483645;background:rgba(9,13,22,0.82);backdrop-filter:blur(10px);' +
            'display:flex;align-items:center;justify-content:center;padding:14px;';
        modal.innerHTML =
            '<div class="p-3 p-md-4 rounded-4 border border-success shadow-lg" style="max-width:790px;width:100%;background:#0f172a;color:#f8fafc;max-height:90vh;overflow-y:auto;">' +
                '<div class="d-flex justify-content-between align-items-center border-bottom border-secondary border-opacity-25 pb-2 mb-3">' +
                    '<div>' +
                        '<span class="badge bg-nvidia fw-bold mb-1">📷 TÌM KIẾM SẢN PHẨM BẰNG HÌNH ẢNH</span>' +
                        '<h5 class="fw-bold m-0 text-white">Kéo Thả Ảnh Hoặc Bật Camera Chụp Để Tìm Sản Phẩm</h5>' +
                    '</div>' +
                    '<button type="button" class="btn btn-sm btn-outline-light rounded-circle fw-bold" style="width:32px;height:32px;" onclick="closeVisualImageSearchModal()">✕</button>' +
                '</div>' +

                '<div class="d-flex gap-2 mb-3">' +
                    '<button type="button" id="nvxVisualDropTabBtn" class="btn btn-nvidia btn-sm fw-bold flex-fill" onclick="switchVisualSearchMode(\'drop\')">📂 Kéo Thả / Chọn Ảnh (Mặc định)</button>' +
                    '<button type="button" id="nvxVisualCamTabBtn" class="btn btn-outline-info btn-sm fw-bold flex-fill" onclick="switchVisualSearchMode(\'camera\')">📸 Bật Camera Chụp Ảnh</button>' +
                '</div>' +

                '<div class="row g-3 mb-3 align-items-stretch">' +
                    '<div class="col-md-7">' +
                        '<!-- TAB 1 (MẶC ĐỊNH): KÉO THẢ ẢNH / CHỌN TỆP / DÁN CTRL+V -->' +
                        '<div id="nvxVisualDropPane" class="h-100">' +
                            '<label id="nvxVisualDropZone" for="nvxVisualSearchFileInput" class="nvx-visual-dropzone d-flex flex-column align-items-center justify-content-center h-100 p-4 rounded-3 text-center border border-2 border-success" style="border-style:dashed !important;cursor:pointer;background:rgba(16,185,129,0.08);min-height:178px;">' +
                                '<div class="fs-1 mb-1">🖼️</div>' +
                                '<div class="fw-bold small text-nvidia mb-1">Kéo thả ảnh sản phẩm vào đây hoặc bấm để chọn từ máy</div>' +
                                '<div class="small text-secondary" style="font-size:11.5px;">Hỗ trợ JPG, PNG, WEBP • Có thể nhấn <strong>Ctrl+V</strong> để dán ảnh chụp màn hình</div>' +
                                '<input type="file" id="nvxVisualSearchFileInput" accept="image/*" class="d-none">' +
                            '</label>' +
                        '</div>' +

                        '<!-- TAB 2: BẬT CAMERA CHỤP ẢNH TRỰC TIẾP -->' +
                        '<div id="nvxVisualCamPane" class="d-none">' +
                            '<div class="rounded-3 border border-info overflow-hidden text-center p-2" style="background:#020617;">' +
                                '<video id="nvxVisualCamVideo" autoplay playsinline muted style="width:100%;max-height:210px;border-radius:8px;background:#090d16;object-fit:cover;"></video>' +
                                '<canvas id="nvxVisualCamCanvas" class="d-none"></canvas>' +
                                '<div id="nvxVisualCamError" class="alert alert-warning small py-2 mt-2 mb-1 d-none"></div>' +
                                '<div class="d-flex flex-wrap gap-2 mt-2">' +
                                    '<button type="button" id="nvxVisualCamCaptureBtn" class="btn btn-nvidia btn-sm fw-bold flex-fill" onclick="captureVisualSearchCameraFrame()" disabled>📸 Chụp Ảnh &amp; Tìm Ngay</button>' +
                                    '<button type="button" id="nvxVisualCamFlipBtn" class="btn btn-outline-light btn-sm fw-bold" onclick="flipVisualSearchCamera()">🔄 Đổi Camera</button>' +
                                    '<label class="btn btn-outline-warning btn-sm fw-bold m-0" style="cursor:pointer;">📱 Máy Ảnh Thiết Bị<input type="file" id="nvxVisualNativeCamInput" accept="image/*" capture="environment" class="d-none"></label>' +
                                '</div>' +
                            '</div>' +
                        '</div>' +
                    '</div>' +

                    '<div class="col-md-5">' +
                        '<div class="p-3 rounded-3 border border-secondary border-opacity-25 h-100 d-flex flex-column justify-content-between" style="background:rgba(15,23,42,0.75);">' +
                            '<div>' +
                                '<label class="form-label small fw-bold text-info mb-1">Gợi ý thêm từ khóa (tùy chọn):</label>' +
                                '<input type="text" id="nvxVisualSearchHintInput" class="form-control form-control-sm bg-dark text-white border-secondary mb-3" placeholder="VD: RTX 4090, bàn phím trắng...">' +
                            '</div>' +
                            '<div>' +
                                '<div class="small text-secondary mb-2 fw-bold">Hoặc thử nhanh gợi ý 1 chạm:</div>' +
                                '<div class="d-flex flex-wrap gap-1">' +
                                    '<button type="button" class="btn btn-outline-success btn-sm py-1 px-2" style="font-size:11px;" onclick="runVisualSearchSamplePreset(\'gpu\', \'Card RTX 4090 xanh đen\', [20,160,50])">🎮 Card RTX</button>' +
                                    '<button type="button" class="btn btn-outline-info btn-sm py-1 px-2" style="font-size:11px;" onclick="runVisualSearchSamplePreset(\'keyboard\', \'Bàn phím cơ trắng\', [240,244,248])">⌨️ Phím Cơ</button>' +
                                    '<button type="button" class="btn btn-outline-warning btn-sm py-1 px-2" style="font-size:11px;" onclick="runVisualSearchSamplePreset(\'headphones\', \'Tai nghe chống ồn hồng tím\', [236,72,153])">🎧 Tai Nghe</button>' +
                                    '<button type="button" class="btn btn-outline-light btn-sm py-1 px-2" style="font-size:11px;" onclick="runVisualSearchSamplePreset(\'cpu\', \'Vi xử lý Core Ryzen\', [37,99,235])">⚡ Vi Xử Lý</button>' +
                                '</div>' +
                            '</div>' +
                        '</div>' +
                    '</div>' +
                '</div>' +

                '<div id="nvxVisualSearchPreviewWrap" class="d-none mb-3 text-center p-2 rounded-3" style="background:rgba(2,6,23,0.7);">' +
                    '<img id="nvxVisualSearchPreviewImg" alt="Ảnh đã chọn" style="max-height:115px;max-width:100%;object-fit:contain;border-radius:8px;">' +
                '</div>' +
                '<div id="nvxVisualSearchStatus" class="small mb-2 text-light opacity-75">Kéo thả ảnh vào khung trên hoặc chuyển sang tab Bật Camera để tìm sản phẩm tương đồng ngay.</div>' +
                '<div id="nvxVisualSearchResultsGrid" class="row g-2"></div>' +
            '</div>';

        document.body.appendChild(modal);

        var fInp = document.getElementById('nvxVisualSearchFileInput');
        if (fInp) {
            fInp.addEventListener('change', function (ev) {
                if (ev.target.files && ev.target.files[0]) {
                    handleVisualSearchFileObject(ev.target.files[0]);
                }
            });
        }
        var natCam = document.getElementById('nvxVisualNativeCamInput');
        if (natCam) {
            natCam.addEventListener('change', function (ev) {
                if (ev.target.files && ev.target.files[0]) {
                    stopVisualSearchCameraStream();
                    switchVisualSearchMode('drop', true);
                    handleVisualSearchFileObject(ev.target.files[0]);
                }
            });
        }

        // Gắn sự kiện Kéo & Thả (Drag & Drop) thật cho vùng mặc định
        var dropZone = document.getElementById('nvxVisualDropZone');
        if (dropZone) {
            ['dragenter', 'dragover'].forEach(function (evtName) {
                dropZone.addEventListener(evtName, function (ev) {
                    ev.preventDefault();
                    ev.stopPropagation();
                    dropZone.classList.add('is-dragover');
                });
            });
            ['dragleave', 'drop'].forEach(function (evtName) {
                dropZone.addEventListener(evtName, function (ev) {
                    ev.preventDefault();
                    ev.stopPropagation();
                    dropZone.classList.remove('is-dragover');
                });
            });
            dropZone.addEventListener('drop', function (ev) {
                var files = ev.dataTransfer && ev.dataTransfer.files;
                if (files && files[0]) {
                    handleVisualSearchFileObject(files[0]);
                }
            });
        }

        // Hỗ trợ dán ảnh trực tiếp bằng Ctrl+V khi hộp thoại đang mở
        __nvxVisualModalPasteHandler = function (ev) {
            if (!document.getElementById('nvxImageSearchModal')) return;
            var items = (ev.clipboardData || {}).items;
            if (!items) return;
            for (var i = 0; i < items.length; i++) {
                if (items[i].type && items[i].type.indexOf('image') === 0) {
                    var blob = items[i].getAsFile();
                    if (blob) {
                        ev.preventDefault();
                        handleVisualSearchFileObject(blob);
                        break;
                    }
                }
            }
        };
        document.addEventListener('paste', __nvxVisualModalPasteHandler);

        __nvxVisualModalKeyHandler = function (ev) {
            if (ev.key === 'Escape') closeVisualImageSearchModal();
        };
        document.addEventListener('keydown', __nvxVisualModalKeyHandler);

        modal.addEventListener('click', function (ev) {
            if (ev.target === modal) closeVisualImageSearchModal();
        });
    }
    window.openVisualImageSearchModal = openVisualImageSearchModal;

    /* ----------------------------------------------------------------------
       4. HỆ THỐNG PHÍM TẮT ĐƠN GIẢN CHO NGƯỜI KHUYẾT TẬT KHÓ GÕ CHỮ
       ---------------------------------------------------------------------- */
    function openAccessibilityHotkeysModal() {
        var old = document.getElementById('nvxHotkeysGuideModal');
        if (old) { old.remove(); return; }
        var modal = document.createElement('div');
        modal.id = 'nvxHotkeysGuideModal';
        modal.style.cssText =
            'position:fixed;inset:0;z-index:2147483615;background:rgba(9,13,22,0.84);backdrop-filter:blur(8px);' +
            'display:flex;align-items:center;justify-content:center;padding:14px;';
        modal.innerHTML =
            '<div class="p-3 p-md-4 rounded-4 border border-info shadow-lg" style="max-width:660px;width:100%;background:#0f172a;color:#f8fafc;max-height:90vh;overflow-y:auto;">' +
                '<div class="d-flex justify-content-between align-items-center border-bottom border-secondary border-opacity-25 pb-2 mb-3">' +
                    '<div>' +
                        '<span class="badge bg-info text-dark fw-bold mb-1">♿ INCLUSIVE TECH • PHÍM TẮT ĐƠN GIẢN &amp; TRỢ NĂNG 1 CHẠM</span>' +
                        '<h5 class="fw-bold m-0 text-white">⌨️ Bảng Phím Tắt Hỗ Trợ Người Khuyết Tật Khó Gõ Chữ</h5>' +
                    '</div>' +
                    '<button type="button" class="btn btn-sm btn-outline-light rounded-circle fw-bold" style="width:32px;height:32px;" onclick="document.getElementById(\'nvxHotkeysGuideModal\')?.remove()">✕</button>' +
                '</div>' +
                '<div class="row g-2 mb-3 small">' +
                    '<div class="col-6"><button type="button" class="btn btn-nvidia btn-sm w-100 fw-bold py-2" onclick="document.getElementById(\'nvxHotkeysGuideModal\')?.remove(); startCatVoiceCommand();">🎙️ Nói Lệnh Cho Mèo (Alt + V / F2)</button></div>' +
                    '<div class="col-6"><button type="button" class="btn btn-outline-warning btn-sm w-100 fw-bold py-2" onclick="toggleHoverColorInspector()">🎨 Đọc Màu Pixel Nhanh (Alt + C)</button></div>' +
                    '<div class="col-6"><button type="button" class="btn btn-outline-info btn-sm w-100 fw-bold py-2" onclick="document.getElementById(\'nvxHotkeysGuideModal\')?.remove(); openVisualImageSearchModal();">📷 Tìm Kiếm Hình Ảnh (Alt + I)</button></div>' +
                    '<div class="col-6"><button type="button" class="btn btn-outline-success btn-sm w-100 fw-bold py-2" onclick="cycleNextNexoraTheme()">🎨 Đổi Tông Màu Kế Tiếp (Alt + T)</button></div>' +
                    '<div class="col-6"><button type="button" class="btn btn-outline-light btn-sm w-100 fw-bold py-2" onclick="stepNexoraFontScale(1)">🔤 Phóng To Chữ A+ (Alt + =)</button></div>' +
                    '<div class="col-6"><button type="button" class="btn btn-outline-light btn-sm w-100 fw-bold py-2" onclick="stepNexoraFontScale(-1)">🔤 Thu Nhỏ Chữ A- (Alt + -)</button></div>' +
                '</div>' +
                '<div class="table-responsive">' +
                    '<table class="table table-dark table-sm table-bordered small mb-0">' +
                        '<thead><tr><th>Phím Tắt</th><th>Tác Vụ Tự Động</th></tr></thead>' +
                        '<tbody>' +
                            '<tr><td><kbd>F2</kbd> hoặc <kbd>Alt + V</kbd></td><td>Bật Micro ra lệnh giọng nói trực tiếp cho Trợ lý Mèo AI</td></tr>' +
                            '<tr><td><kbd>Alt + C</kbd></td><td>Bật / Tắt Mèo đọc màu nhanh vùng Pixel dưới chuột (Mù màu)</td></tr>' +
                            '<tr><td><kbd>Alt + M</kbd></td><td>Mở / Thu gọn Trạm Trợ lý Mèo &amp; Chat Sàn</td></tr>' +
                            '<tr><td><kbd>Alt + T</kbd></td><td>Chuyển nhanh sang Tông màu / Giao diện kế tiếp (16 Style)</td></tr>' +
                            '<tr><td><kbd>Alt + =</kbd> / <kbd>Alt + -</kbd></td><td>Tăng / Giảm cỡ chữ toàn sàn (92% → 100% → 110% → 120%)</td></tr>' +
                            '<tr><td><kbd>Alt + I</kbd></td><td>Mở Tìm kiếm sản phẩm bằng Hình ảnh</td></tr>' +
                            '<tr><td><kbd>Alt + H</kbd> / <kbd>Alt + K</kbd></td><td>Về Trang chủ / Mở Giỏ hàng ngay lập tức</td></tr>' +
                            '<tr><td><kbd>Alt + /</kbd></td><td>Mở / Đóng bảng hướng dẫn phím tắt này</td></tr>' +
                        '</tbody>' +
                    '</table>' +
                '</div>' +
            '</div>';
        document.body.appendChild(modal);
        modal.addEventListener('click', function (ev) { if (ev.target === modal) modal.remove(); });
    }
    window.openAccessibilityHotkeysModal = openAccessibilityHotkeysModal;

    function cycleNextNexoraTheme() {
        var list = Array.isArray(window.NV_SEASONAL_THEMES) ? window.NV_SEASONAL_THEMES : [];
        if (!list.length) return;
        var cur = document.documentElement.getAttribute('data-nv-skin') || localStorage.getItem('nvx_visual_skin') || list[0].key;
        var idx = list.findIndex(function (t) { return t.key === cur; });
        var next = list[(idx + 1) % list.length];
        if (typeof window.applyNvidiaVisualSkin === 'function') {
            window.applyNvidiaVisualSkin(next.key);
        }
        if (typeof window.notifyToast === 'function') {
            window.notifyToast('🎨 Đã chuyển tông màu: ' + next.label, 'success');
        }
        return next;
    }
    window.cycleNextNexoraTheme = cycleNextNexoraTheme;

    function stepNexoraFontScale(delta) {
        var order = ['small', 'normal', 'large', 'xlarge'];
        var cur = document.documentElement.getAttribute('data-font-scale') || localStorage.getItem('nvx_font_scale') || 'normal';
        var idx = order.indexOf(cur);
        if (idx === -1) idx = 1;
        var nextIdx = Math.max(0, Math.min(order.length - 1, idx + (delta >= 0 ? 1 : -1)));
        var nextKey = order[nextIdx];
        if (typeof window.applyGlobalFontScale === 'function') {
            window.applyGlobalFontScale(nextKey, true);
        }
        if (typeof window.selectSettingsFontScale === 'function') {
            window.selectSettingsFontScale(nextKey, true);
        }
        return nextKey;
    }
    window.stepNexoraFontScale = stepNexoraFontScale;

    async function cycleOrSetNexoraIconPack(targetSetId) {
        var packs = ['default', 'set_1', 'set_2', 'set_3', 'set_4'];
        var cur = localStorage.getItem('nvx_active_icon_set') || 'default';
        var nextId = targetSetId;
        if (!nextId || nextId === 'next' || packs.indexOf(nextId) === -1) {
            var idx = packs.indexOf(cur);
            nextId = packs[(idx + 1) % packs.length];
        }
        try {
            var res = await fetch('/api/settings/icon-sets', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ action: 'switch_set', set_id: nextId })
            });
            var data = await res.json();
            if (res.ok && data.ok) {
                localStorage.setItem('nvx_active_icon_set', nextId);
                if (typeof window.syncActiveIconSetAcrossWebsite === 'function') {
                    await window.syncActiveIconSetAcrossWebsite();
                }
                if (typeof window.loadSettingsIconStudioGrid === 'function') {
                    window.loadSettingsIconStudioGrid(nextId);
                }
                if (typeof window.notifyToast === 'function') {
                    window.notifyToast(data.message || ('🖼️ Đã chuyển sang bộ icon: ' + nextId), 'success');
                }
            }
        } catch (e) {}
        return nextId;
    }
    window.cycleOrSetNexoraIconPack = cycleOrSetNexoraIconPack;

    function bindAccessibilityHotkeys() {
        if (window.__nvxHotkeysBound) return;
        window.__nvxHotkeysBound = true;
        document.addEventListener('keydown', function (ev) {
            var keyLow = String(ev.key || '').toLowerCase();
            if (ev.key === 'F2') {
                ev.preventDefault();
                startCatVoiceCommand();
                return;
            }
            if (!ev.altKey || ev.ctrlKey || ev.metaKey) return;

            if (keyLow === 'v') {
                ev.preventDefault();
                startCatVoiceCommand();
            } else if (keyLow === 'c') {
                ev.preventDefault();
                if (typeof window.toggleHoverColorInspector === 'function') window.toggleHoverColorInspector();
            } else if (keyLow === 'm') {
                ev.preventDefault();
                if (typeof window.toggleUnifiedHubDock === 'function') window.toggleUnifiedHubDock();
            } else if (keyLow === 't') {
                ev.preventDefault();
                cycleNextNexoraTheme();
            } else if (keyLow === '=' || keyLow === '+') {
                ev.preventDefault();
                stepNexoraFontScale(1);
            } else if (keyLow === '-') {
                ev.preventDefault();
                stepNexoraFontScale(-1);
            } else if (keyLow === 'i') {
                ev.preventDefault();
                openVisualImageSearchModal();
            } else if (keyLow === 'h') {
                ev.preventDefault();
                window.location.href = '/services/home/index.html';
            } else if (keyLow === 'k') {
                ev.preventDefault();
                window.location.href = '/services/cart_checkout/cart.html';
            } else if (keyLow === 's') {
                ev.preventDefault();
                var sInp = document.getElementById('globalSearchInput') || document.getElementById('searchInput');
                if (sInp) { sInp.focus(); sInp.select(); }
            } else if (keyLow === '/' || keyLow === '?') {
                ev.preventDefault();
                openAccessibilityHotkeysModal();
            }
        });
    }

    /* ----------------------------------------------------------------------
       5. RA LỆNH GIỌNG NÓI CHO MÈO AI + LỊCH SỬ CHAT BỀN VỮNG KHÔNG RÒ RỈ
       ---------------------------------------------------------------------- */
    function getScopedCatChatStorageKey() {
        var u = typeof window.getAuthUser === 'function' ? window.getAuthUser() : null;
        if (!u || !u.id) return null;
        return 'nvx_cat_chat_u_' + String(u.id);
    }

    function escapeHtmlSafe(str) {
        return String(str || '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;');
    }

    function renderCatChatHistoryBox(messagesList) {
        var box = document.getElementById('nvxCatChatHistoryBox');
        if (!box) return;
        var u = typeof window.getAuthUser === 'function' ? window.getAuthUser() : null;
        if (!u || !u.id) {
            box.innerHTML = '<div class="text-center py-2" style="font-size:11px;color:#94a3b8;">🔒 Đăng nhập để lưu lịch sử trò chuyện riêng với Mèo AI (Tự động xóa sạch khi Đăng xuất).</div>';
            return;
        }
        var arr = Array.isArray(messagesList) ? messagesList : [];
        if (!arr.length) {
            box.innerHTML = '<div class="text-center py-2" style="font-size:11px;color:#94a3b8;">🐾 Xin chào ' + escapeHtmlSafe(u.full_name || u.username) + '! Hãy nói hoặc gõ lệnh (đổi giao diện, đổi icon, tăng cỡ chữ, săn deal)...</div>';
            return;
        }
        box.innerHTML = arr.slice(-24).map(function (m) {
            var isUser = m.sender === 'user';
            return (
                '<div class="mb-1 d-flex ' + (isUser ? 'justify-content-end' : 'justify-content-start') + '">' +
                    '<div class="px-2 py-1 rounded-3" style="max-width:88%;font-size:11.5px;line-height:1.35;' +
                        (isUser
                            ? 'background:rgba(16,185,129,0.28);border:1px solid #10b981;color:#ecfdf5;'
                            : 'background:rgba(30,41,59,0.9);border:1px solid rgba(148,163,184,0.35);color:#f8fafc;') +
                    '">' +
                        '<strong>' + (isUser ? 'Bạn: ' : '🐱 Mèo: ') + '</strong>' + escapeHtmlSafe(m.message) +
                    '</div>' +
                '</div>'
            );
        }).join('');
        box.scrollTop = box.scrollHeight;
    }

    function appendCatChatHistoryEntry(sender, message, actionType, syncToServer) {
        var txt = String(message || '').trim();
        if (!txt) return;
        var key = getScopedCatChatStorageKey();
        if (!key) {
            // Khách vãng lai: chỉ hiện tạm trong RAM, không lưu xuống localStorage
            window.__nvxGuestCatTempMsgs = (window.__nvxGuestCatTempMsgs || []).concat([{ sender: sender, message: txt }]);
            var box = document.getElementById('nvxCatChatHistoryBox');
            if (box) {
                box.innerHTML = window.__nvxGuestCatTempMsgs.slice(-10).map(function (m) {
                    var isU = m.sender === 'user';
                    return '<div class="mb-1 small" style="color:' + (isU ? '#a7f3d0' : '#f8fafc') + ';"><strong>' + (isU ? 'Bạn: ' : '🐱 Mèo: ') + '</strong>' + escapeHtmlSafe(m.message) + '</div>';
                }).join('');
                box.scrollTop = box.scrollHeight;
            }
            return;
        }
        var curList = [];
        try { curList = JSON.parse(localStorage.getItem(key) || '[]') || []; } catch (e) { curList = []; }
        curList.push({ sender: sender, message: txt, action_type: actionType || 'CHAT_REPLY', created_at: new Date().toISOString() });
        if (curList.length > 40) curList = curList.slice(-40);
        try { localStorage.setItem(key, JSON.stringify(curList)); } catch (e) {}
        renderCatChatHistoryBox(curList);

        if (syncToServer) {
            fetch('/api/cat-assistant/history', {
                method: 'POST',
                credentials: 'same-origin',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ sender: sender, message: txt, action_type: actionType || 'CHAT_REPLY' })
            }).catch(function () {});
        }
    }
    window.appendCatChatHistoryEntry = appendCatChatHistoryEntry;

    async function loadPersistentCatChatHistory() {
        var key = getScopedCatChatStorageKey();
        if (!key) {
            renderCatChatHistoryBox([]);
            return;
        }
        // Hiển thị nhanh cache cục bộ theo đúng user_id trước
        try {
            var cached = JSON.parse(localStorage.getItem(key) || '[]');
            if (Array.isArray(cached) && cached.length) renderCatChatHistoryBox(cached);
        } catch (e) {}

        // Đồng bộ nguồn thật từ SQLite (chỉ trả về đúng user_id đang đăng nhập)
        try {
            var res = await fetch('/api/cat-assistant/history?_t=' + Date.now(), { credentials: 'same-origin', cache: 'no-store' });
            if (!res.ok) return;
            var data = await res.json();
            if (data && data.ok && data.authenticated && Array.isArray(data.messages)) {
                var uNow = typeof window.getAuthUser === 'function' ? window.getAuthUser() : null;
                if (uNow && Number(uNow.id) === Number(data.user_id)) {
                    var merged = data.messages;
                    if (!merged.length) {
                        try {
                            var localOld = JSON.parse(localStorage.getItem(key) || '[]');
                            if (Array.isArray(localOld) && localOld.length) merged = localOld;
                        } catch (e) {}
                    } else {
                        try { localStorage.setItem(key, JSON.stringify(merged)); } catch (e) {}
                    }
                    renderCatChatHistoryBox(merged);
                }
            }
        } catch (e) {}
    }
    window.loadPersistentCatChatHistory = loadPersistentCatChatHistory;

    function wipeAllClientChatCachesOnLogout() {
        window.__nvxGuestCatTempMsgs = [];
        try {
            var toDel = [];
            for (var i = 0; i < localStorage.length; i++) {
                var k = localStorage.key(i);
                if (k && (k.indexOf('nvx_cat_chat_') === 0 || k.indexOf('nvx_active_store_chat_') === 0)) {
                    toDel.push(k);
                }
            }
            toDel.forEach(function (k) { localStorage.removeItem(k); });
        } catch (e) {}
        var catBox = document.getElementById('nvxCatChatHistoryBox');
        if (catBox) renderCatChatHistoryBox([]);
        var threadBox = document.getElementById('nvMessengerInlineThreadBox');
        if (threadBox) { threadBox.innerHTML = ''; threadBox.classList.add('d-none'); }
        var contactBox = document.getElementById('nvMessengerContactList');
        if (contactBox) contactBox.innerHTML = '';
    }
    window.wipeAllClientChatCachesOnLogout = wipeAllClientChatCachesOnLogout;

    function startCatVoiceCommand() {
        if (typeof window.toggleUnifiedHubDock === 'function') window.toggleUnifiedHubDock(true);
        if (typeof window.switchMessengerPopupTab === 'function') window.switchMessengerPopupTab('cat');

        var SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
        var btn = document.getElementById('nividaCatVoiceBtn');
        var inp = document.getElementById('nividaCatCmdInput');

        if (!SpeechRec) {
            if (typeof window.notifyToast === 'function') {
                window.notifyToast('🎙️ Trình duyệt không hỗ trợ Web Speech API trực tiếp — hãy nhập lệnh hoặc bấm thử lệnh mẫu nhanh!', 'info');
            }
            if (inp) {
                inp.focus();
                inp.placeholder = 'VD: Đổi giao diện cyberpunk, tăng cỡ chữ, đổi bộ icon 1...';
            }
            return;
        }

        try {
            var rec = new SpeechRec();
            rec.lang = 'vi-VN';
            rec.interimResults = false;
            rec.maxAlternatives = 1;
            if (btn) {
                btn.classList.add('btn-danger');
                btn.textContent = '🔴';
            }
            if (typeof window.notifyToast === 'function') {
                window.notifyToast('🎙️ Mèo AI đang lắng nghe lệnh giọng nói Tiếng Việt (VD: "Đổi giao diện cyberpunk", "Tăng cỡ chữ", "Đổi bộ icon 1")...', 'info');
            }
            rec.onresult = function (ev) {
                var spoken = (ev.results && ev.results[0] && ev.results[0][0]) ? String(ev.results[0][0].transcript || '').trim() : '';
                if (spoken) {
                    if (inp) inp.value = spoken;
                    if (typeof window.submitUnifiedCatCommand === 'function') {
                        window.submitUnifiedCatCommand(null);
                    } else if (window.__nividaCatInstance && typeof window.__nividaCatInstance.sendCommandToCat === 'function') {
                        window.__nividaCatInstance.sendCommandToCat(spoken);
                    }
                }
            };
            rec.onerror = function () {
                if (btn) { btn.classList.remove('btn-danger'); btn.textContent = '🎙️'; }
                if (typeof window.notifyToast === 'function') {
                    window.notifyToast('🎙️ Không nhận được âm thanh Micro (kiểm tra quyền Micro) — bạn có thể gõ hoặc dùng phím tắt!', 'warning');
                }
            };
            rec.onend = function () {
                if (btn) { btn.classList.remove('btn-danger'); btn.textContent = '🎙️'; }
            };
            rec.start();
        } catch (err) {
            if (btn) { btn.classList.remove('btn-danger'); btn.textContent = '🎙️'; }
        }
    }
    window.startCatVoiceCommand = startCatVoiceCommand;

    /* ----------------------------------------------------------------------
       6. ĐỒNG BỘ SSO TỰ ĐỘNG QUA TICKET CÓ CHỮ KÝ (_nx_sso) & CHỐNG RÒ RỈ CROSS-TAB
       ---------------------------------------------------------------------- */
    async function processSignedSsoTicketFromUrl() {
        var params = new URLSearchParams(window.location.search || '');
        var ssoTok = params.get('_nx_sso') || '';
        if (!ssoTok) return false;
        try {
            var cleanObj = new URL(window.location.href);
            cleanObj.searchParams.delete('_nx_sso');
            cleanObj.searchParams.delete('_nx_inapp');
            window.history.replaceState({}, document.title, cleanObj.pathname + (cleanObj.search || ''));
        } catch (e) {}

        try {
            var res = await fetch('/api/auth/sso-exchange?token=' + encodeURIComponent(ssoTok) + '&_t=' + Date.now(), {
                credentials: 'same-origin',
                cache: 'no-store'
            });
            if (!res.ok) return false;
            var data = await res.json();
            if (data && data.ok && data.user_profile && Number(data.user_profile.id || 0) > 0) {
                sessionStorage.removeItem('nx_explicit_logged_out');
                if (typeof window.setAuthUser === 'function') {
                    window.setAuthUser(data.user_profile);
                } else {
                    var ser = JSON.stringify(data.user_profile);
                    localStorage.setItem('nvx_explicit_login', '1');
                    localStorage.setItem('nvidia_user', ser);
                    localStorage.setItem('auth_user', ser);
                    localStorage.setItem('nexora_mobile_auth_user', ser);
                }
                if (typeof window.renderGlobalHeaderAndFooter === 'function') window.renderGlobalHeaderAndFooter();
                if (typeof window.loadMessengerContactsList === 'function') window.loadMessengerContactsList();
                if (typeof window.loadPersistentCatChatHistory === 'function') window.loadPersistentCatChatHistory();
                return true;
            }
        } catch (e) {}
        return false;
    }
    window.processSignedSsoTicketFromUrl = processSignedSsoTicketFromUrl;

    // Lắng nghe sự kiện đăng xuất từ Tab khác -> xóa sạch chat và trạng thái đăng nhập ngay lập tức
    window.addEventListener('storage', function (ev) {
        if (ev && ev.key === 'nvx_logout_event_ts' && ev.newValue) {
            wipeAllClientChatCachesOnLogout();
            localStorage.removeItem('nvx_explicit_login');
            localStorage.removeItem('nvidia_user');
            localStorage.removeItem('auth_user');
            if (typeof window.renderGlobalHeaderAndFooter === 'function') window.renderGlobalHeaderAndFooter();
        }
    });

    function bootstrapV19UxModule() {
        bindFastPixelColorReader();
        bindAccessibilityHotkeys();
        processSignedSsoTicketFromUrl();
        setTimeout(loadPersistentCatChatHistory, 350);
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', bootstrapV19UxModule);
    } else {
        bootstrapV19UxModule();
    }
})();