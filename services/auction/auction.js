/* [FEAT-AUC-007] Sàn Đấu Giá Ký Quỹ Robin Hood (+30s Anti-Sniping, Hoàn Cọc 10% Tức Thì & Liên Kết Quỹ Tài Trợ Voucher) | Trạng thái: PRODUCTION_DB_LINKED | Liên kết: /api/auctions/bid, /api/finance/public-robinhood-summary / auctions, auction_bids / auction.js */
var __liveAuctionsCache = [];
var __auctionTickerInterval = null;
var __auctionLiveSyncInterval = null;

function _formatAuctionVND(val) {
    if (typeof formatVND === 'function') return formatVND(val);
    return Number(val || 0).toLocaleString('vi-VN') + ' ₫';
}

function _getAuctionCurrentUsername() {
    try {
        var u = typeof getAuthUser === 'function' ? getAuthUser() : null;
        if (u && (u.username || u.full_name)) return String(u.username || u.full_name);
    } catch (e) {}
    return '';
}

function _formatCountdownClock(sec) {
    var s = Math.max(0, Math.floor(Number(sec || 0)));
    var h = Math.floor(s / 3600);
    var m = Math.floor((s % 3600) / 60);
    var rem = s % 60;
    return String(h).padStart(2, '0') + ':' + String(m).padStart(2, '0') + ':' + String(rem).padStart(2, '0');
}

async function loadRobinHoodImpactSummary() {
    try {
        var res = await fetch('/api/finance/public-robinhood-summary?_t=' + Date.now(), { cache: 'no-store' });
        if (!res.ok) return;
        var data = await res.json();
        if (!data || !data.ok) return;
        var elPool = document.getElementById('rhAuctionFeePoolVal');
        var elSub = document.getElementById('rhFeeSubsidyVal');
        var elVch = document.getElementById('rhVoucherFundVal');
        var elEff = document.getElementById('rhEffectivePlatformFeeVal');
        if (elPool) elPool.textContent = _formatAuctionVND(data.auction_fee_revenue || 0);
        if (elSub) elSub.textContent = '-' + Number(data.fee_discount_pct || 0).toFixed(2) + '% (' + _formatAuctionVND(data.fee_subsidy_fund || 0) + ')';
        if (elVch) elVch.textContent = _formatAuctionVND(data.voucher_fund_available || 0) + ' (~' + Number(data.estimated_vouchers_fundable || 0) + ' mã)';
        if (elEff) elEff.textContent = Number(data.effective_platform_fee_pct || 0).toFixed(2) + '% (Gốc ' + Number(data.base_platform_fee_pct || 5).toFixed(1) + '%)';
    } catch (e) {}
}
window.loadRobinHoodImpactSummary = loadRobinHoodImpactSummary;

async function loadLiveDualAuctions() {
    try {
        var res = await fetch('/api/auctions/list?_t=' + Date.now(), { cache: 'no-store' });
        var data = await res.json();
        if (!data || !data.ok) return;
        __liveAuctionsCache = data.standard_auctions || data.auctions || [];
        renderStandardEscrowAuctions(__liveAuctionsCache);
        loadRobinHoodImpactSummary();
    } catch (e) {}
}

function renderStandardEscrowAuctions(list) {
    var grid = document.getElementById('standardAuctionsGrid');
    if (!grid) return;
    var stdList = (list || []).filter(function (item) {
        return !item.auction_type || item.auction_type === 'standard';
    });
    if (!stdList.length) {
        grid.innerHTML = '<div class="col-12 text-center py-4 text-muted">Chưa có phiên đấu giá ký quỹ nào.</div>';
        return;
    }

    grid.innerHTML = stdList.map(function (a) {
        var nextBid = Number(a.next_min_bid || (Number(a.current_price) + Number(a.min_step_price || 200000)));
        var depAmt = Number(a.next_required_deposit || Math.round(nextBid * 0.1));
        var bidsHtml = (a.bids || []).slice(0, 3).map(function (b) {
            var stBadge = Number(b.is_refunded) === 1
                ? '<span class="badge bg-secondary">✅ Đã hoàn cọc 100%</span>'
                : '<span class="badge bg-warning text-dark">🔒 Đang giữ cọc 10%</span>';
            var snipeTag = Number(b.anti_snipe_triggered) === 1
                ? ' <span class="badge bg-danger">+30s Anti-Snipe</span>'
                : '';
            return (
                '<div class="d-flex justify-content-between align-items-center py-1 border-bottom border-secondary border-opacity-25 small">' +
                    '<span class="text-truncate" style="max-width:48%;">👤 ' + b.bidder_name + snipeTag + '</span>' +
                    '<strong class="text-nvidia">' + _formatAuctionVND(b.bid_amount) + '</strong>' +
                    stBadge +
                '</div>'
            );
        }).join('');

        return (
            '<div class="col-md-6 col-lg-4">' +
                '<div class="nv-adaptive-card auction-card-live p-3 h-100 d-flex flex-column justify-content-between">' +
                    '<div>' +
                        '<div class="d-flex justify-content-between align-items-center mb-2">' +
                            '<span class="badge bg-nvidia fw-bold">🛡️ Cọc Ký Quỹ ' + Number(a.escrow_deposit_pct || 10) + '%</span>' +
                            '<span class="badge bg-danger font-monospace" data-auction-timer="' + a.id + '" data-rem="' + a.remaining_seconds + '">' +
                                '⏱️ ' + _formatCountdownClock(a.remaining_seconds) +
                            '</span>' +
                        '</div>' +
                        '<div class="text-center p-2 rounded-3 mb-2" style="background:#080e1a;">' +
                            '<img src="' + (a.image_url || '/assets/icons/icon.png') + '" alt="' + a.title + '" style="height:130px;object-fit:contain;" class="img-fluid">' +
                        '</div>' +
                        '<h6 class="fw-bold mb-2">' + a.title + '</h6>' +
                        '<div class="p-2 rounded-3 border mb-2" style="background:rgba(118,185,0,0.08);">' +
                            '<div class="d-flex justify-content-between small">' +
                                '<span class="text-muted">Giá dẫn đầu hiện tại:</span>' +
                                '<span class="badge bg-info text-dark">+' + Number(a.anti_snipe_extensions || 0) + ' lần gia hạn +30s</span>' +
                            '</div>' +
                            '<div class="fw-bold text-nvidia fs-4">' + _formatAuctionVND(a.current_price) + '</div>' +
                            '<div class="small text-warning">👑 Người dẫn đầu: <strong>' + (a.highest_bidder_name || 'Chưa có') + '</strong> (' + Number(a.total_bids || 0) + ' lượt đặt)</div>' +
                        '</div>' +
                        '<div class="mb-2">' +
                            '<div class="small fw-bold text-info mb-1">📋 Sổ cái đặt giá &amp; trạng thái hoàn cọc tự động:</div>' +
                            (bidsHtml || '<div class="small text-muted">Hãy là người đặt giá đầu tiên!</div>') +
                        '</div>' +
                    '</div>' +
                    '<div class="pt-2 border-top border-secondary border-opacity-25">' +
                        '<div class="input-group input-group-sm mb-2">' +
                            '<span class="input-group-text">Giá đặt</span>' +
                            '<input type="number" id="bidInput_' + a.id + '" class="form-control fw-bold" value="' + nextBid + '" step="' + Number(a.min_step_price || 200000) + '">' +
                            '<span class="input-group-text">₫</span>' +
                        '</div>' +
                        '<div class="small text-muted mb-2">Cọc tạm khóa 10%: <strong class="text-warning">' + _formatAuctionVND(depAmt) + '</strong> (Tự hoàn 100% nếu có người trả cao hơn)</div>' +
                        '<div class="d-grid gap-2">' +
                            '<button type="button" class="btn btn-nvidia btn-sm fw-bold py-2" onclick="submitStandardAuctionBid(' + a.id + ', false)">' +
                                '🔨 Đặt Giá Ngay (' + _formatAuctionVND(nextBid) + ')' +
                            '</button>' +
                            '<button type="button" class="btn btn-outline-danger btn-sm fw-bold py-1" onclick="submitStandardAuctionBid(' + a.id + ', true)">' +
                                '⚡ Đặt Giá Phút Chót (&lt;10s) Kích Hoạt +30s Anti-Sniping' +
                            '</button>' +
                        '</div>' +
                    '</div>' +
                '</div>' +
            '</div>'
        );
    }).join('');
}

async function submitStandardAuctionBid(auctionId, simulateLast10s) {
    if (typeof requireAuthOrPrompt === 'function' && !requireAuthOrPrompt('đặt giá ký quỹ 10% trên Sàn Đấu Giá')) return;
    var u = typeof getAuthUser === 'function' ? getAuthUser() : null;
    if (!u || !u.id) {
        if (typeof notifyToast === 'function') notifyToast('Vui lòng đăng nhập để tham gia đấu giá ký quỹ!', 'warning');
        window.location.href = '/services/auth/auth.html';
        return;
    }
    var inp = document.getElementById('bidInput_' + auctionId);
    var bidVal = Number((inp && inp.value) || 0);
    var user = _getAuctionCurrentUsername();

    try {
        var res = await fetch('/api/auctions/bid', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'same-origin',
            body: JSON.stringify({
                auction_id: Number(auctionId),
                user_id: Number(u.id),
                bidder_username: user,
                bid_amount: bidVal,
                simulate_last_10s: Boolean(simulateLast10s)
            })
        });
        var data = await res.json();
        if (!res.ok || !data.ok) {
            if (typeof notifyToast === 'function') notifyToast(data.error || 'Đặt giá chưa thành công!', 'warning');
            return;
        }
        if (typeof notifyToast === 'function') {
            notifyToast(data.message || 'Đặt giá thành công!', data.anti_sniping_extended ? 'danger' : 'success');
        }
        await loadLiveDualAuctions();
    } catch (e) {}
}

function startAuctionRealtimeTickers() {
    if (__auctionTickerInterval) clearInterval(__auctionTickerInterval);
    __auctionTickerInterval = setInterval(function () {
        document.querySelectorAll('[data-auction-timer]').forEach(function (el) {
            var rem = Math.max(0, Number(el.getAttribute('data-rem') || 0) - 1);
            el.setAttribute('data-rem', String(rem));
            el.textContent = '⏱️ ' + _formatCountdownClock(rem);
        });
    }, 1000);

    if (__auctionLiveSyncInterval) clearInterval(__auctionLiveSyncInterval);
    __auctionLiveSyncInterval = setInterval(function () {
        if (document.hidden) return;
        var activeEl = document.activeElement;
        if (activeEl && activeEl.id && activeEl.id.indexOf('bidInput_') === 0) return;
        loadLiveDualAuctions();
    }, 6000);
}

window.loadLiveDualAuctions = loadLiveDualAuctions;
window.submitStandardAuctionBid = submitStandardAuctionBid;

document.addEventListener('DOMContentLoaded', function () {
    loadLiveDualAuctions();
    startAuctionRealtimeTickers();
});