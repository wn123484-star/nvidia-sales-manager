document.addEventListener('DOMContentLoaded', () => {
    const toggle = document.getElementById('farm-toggle');
    const modal = document.getElementById('farm-modal');
    const closeButton = document.getElementById('farm-close');
    const walletBalance = document.getElementById('farm-wallet-balance');
    const seedShop = document.getElementById('farm-seed-shop');
    const plotsContainer = document.getElementById('farm-plots');
    const message = document.getElementById('farm-message');
    let farmState = null;
    let refreshTimer = null;

    if (!toggle || !modal) return;

    function redirectToLogin() {
        const nextPath = `${window.location.pathname}${window.location.search}`;
        window.location.href = `/services/auth/auth.html?next=${encodeURIComponent(nextPath)}`;
    }

    function setMessage(text, isError = false) {
        message.textContent = text;
        message.classList.toggle('error', isError);
    }

    function formatXu(value) {
        return Number(value).toLocaleString('vi-VN');
    }

    function renderFarm() {
        if (!farmState) return;
        walletBalance.textContent = formatXu(farmState.wallet_balance);
        seedShop.innerHTML = farmState.crops.map((crop) => `
            <article class="farm-seed-card">
                <h4>${crop.emoji} ${crop.name}</h4>
                <p>Độ hiếm: ${crop.rarity}</p>
                <p>Giá hạt: ${formatXu(crop.seed_price)} Xu · Kho: ${farmState.inventory[crop.id] || 0}</p>
                <p>Thời gian: ${formatDuration(crop.grow_seconds)} · Thưởng: ${formatXu(crop.reward)} Xu</p>
                <button class="btn btn-nvidia btn-sm" type="button"
                    data-farm-action="buy" data-crop-id="${crop.id}">Mua hạt</button>
            </article>
        `).join('');

        plotsContainer.innerHTML = farmState.plots.map((plot) => {
            if (plot.crop) {
                const fullGrowTime = plot.crop.grow_seconds * (plot.watered ? 0.75 : 1);
                const growth = Math.min(1, Math.max(0, 1 - plot.seconds_remaining / fullGrowTime));
                const growthStage = plot.ready ? 4 : Math.min(3, Math.floor(growth * 4));
                return `
                    <article class="farm-plot-card garden-tile ${plot.ready ? 'is-ready' : ''}">
                        <div class="farm-plot-content garden-tile-content">
                            <div class="farm-plot-label">
                                <strong>Luống ${plot.plot_number}</strong>
                                <span>${plot.crop.rarity}</span>
                            </div>
                            <div class="farm-plant-scene stage-${growthStage}" data-farm-stage="${plot.plot_number}"
                                aria-label="${plot.crop.name} đang phát triển">
                                <div class="farm-soil-bed" aria-hidden="true"><span></span><span></span><span></span></div>
                                <span class="farm-plant">${plot.ready ? plot.crop.emoji : ['🌱', '🌿', plot.crop.emoji, plot.crop.emoji, plot.crop.emoji][growthStage]}</span>
                                ${plot.ready ? '<span class="farm-ready-sparkle" aria-hidden="true">✨</span>' : ''}
                            </div>
                            <h4>${plot.crop.emoji} ${plot.crop.name}</h4>
                            <p class="${plot.ready ? 'farm-ready' : ''}" data-farm-countdown="${plot.plot_number}">
                                ${plot.ready ? 'Đã đến lúc thu hoạch!' : `🌱 Còn ${formatDuration(plot.seconds_remaining)}`}
                            </p>
                            <p class="farm-crop-reward">Thu hoạch: <strong>${formatXu(plot.crop.reward)} Xu</strong></p>
                            <div class="farm-plot-actions">
                                ${plot.ready
                                    ? `<button class="btn btn-nvidia btn-sm" type="button"
                                        data-farm-action="harvest" data-plot-number="${plot.plot_number}">Thu hoạch</button>`
                                    : `<button class="btn btn-outline-light btn-sm" type="button"
                                        data-farm-action="water" data-plot-number="${plot.plot_number}"
                                        ${plot.watered ? 'disabled' : ''}>${plot.watered ? 'Đã tưới' : 'Tưới cây'}</button>`}
                            </div>
                        </div>
                    </article>`;
            }

            const availableCrops = farmState.crops.filter((crop) => farmState.inventory[crop.id] > 0);
            const options = availableCrops.map((crop) =>
                `<option value="${crop.id}">${crop.emoji} ${crop.name} (${farmState.inventory[crop.id]})</option>`
            ).join('');
            return `
                <article class="farm-plot-card farm-plot-empty garden-tile">
                    <div class="farm-plot-content garden-tile-content">
                        <div class="farm-plot-label">
                            <strong>Luống ${plot.plot_number}</strong>
                            <span>Đất trống</span>
                        </div>
                        <div class="farm-plant-scene farm-empty-scene" aria-hidden="true">
                            <div class="farm-soil-bed"><span></span><span></span><span></span></div>
                            <span class="farm-empty-plant">＋</span>
                        </div>
                        <h4>Luống đang nghỉ</h4>
                        <p>Chọn hạt giống trong kho để bắt đầu trồng.</p>
                        <div class="farm-plot-actions">
                            <select aria-label="Chọn hạt giống cho ô ${plot.plot_number}"
                                data-farm-select="${plot.plot_number}" ${availableCrops.length ? '' : 'disabled'}>
                                ${availableCrops.length ? options : '<option>Chưa có hạt giống</option>'}
                            </select>
                            <button class="btn btn-nvidia btn-sm" type="button"
                                data-farm-action="plant" data-plot-number="${plot.plot_number}"
                                ${availableCrops.length ? '' : 'disabled'}>Trồng</button>
                        </div>
                    </div>
                </article>`;
        }).join('');

        startCountdown();
    }

    function formatDuration(seconds) {
        const minutes = Math.floor(seconds / 60);
        const remainingSeconds = seconds % 60;
        return minutes > 0 ? `${minutes} phút ${remainingSeconds} giây` : `${remainingSeconds} giây`;
    }

    function startCountdown() {
        if (refreshTimer) clearInterval(refreshTimer);
        refreshTimer = setInterval(() => {
            let becameReady = false;
            farmState.plots.forEach((plot) => {
                if (!plot.crop || plot.ready) return;
                plot.seconds_remaining = Math.max(0, plot.seconds_remaining - 1);
                if (plot.seconds_remaining === 0) {
                    plot.ready = true;
                    becameReady = true;
                }
                const countdown = plotsContainer.querySelector(`[data-farm-countdown="${plot.plot_number}"]`);
                const fullGrowTime = plot.crop.grow_seconds * (plot.watered ? 0.75 : 1);
                const growth = Math.min(1, Math.max(0, 1 - plot.seconds_remaining / fullGrowTime));
                const growthStage = Math.min(3, Math.floor(growth * 4));
                const plantScene = plotsContainer.querySelector(`[data-farm-stage="${plot.plot_number}"]`);
                if (plantScene) {
                    plantScene.className = `farm-plant-scene stage-${growthStage}`;
                    plantScene.querySelector('.farm-plant').textContent =
                        ['🌱', '🌿', plot.crop.emoji, plot.crop.emoji][growthStage];
                }
                if (countdown) countdown.textContent = plot.ready
                    ? 'Đã lớn, có thể thu hoạch!'
                    : `Còn ${formatDuration(plot.seconds_remaining)}`;
                if (plot.ready && countdown) countdown.classList.add('farm-ready');
            });
            if (becameReady) renderFarm();
        }, 1000);
    }

    async function loadFarm() {
        const response = await fetch('/api/minigame/farm');
        const data = await response.json();
        if (response.status === 401) {
            redirectToLogin();
            return;
        }
        if (!response.ok) throw new Error(data.error || 'Không thể tải nông trại');
        farmState = data;
        renderFarm();
    }

    async function sendFarmAction(action, payload) {
        setMessage('');
        try {
            const response = await fetch(`/api/minigame/farm/${action}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await response.json();
            if (response.status === 401) {
                redirectToLogin();
                return;
            }
            if (!response.ok) throw new Error(data.error || 'Thao tác nông trại thất bại');
            setMessage(data.message || 'Đã cập nhật nông trại.');
            await loadFarm();
        } catch (error) {
            setMessage(error.message || 'Không thể kết nối tới nông trại.', true);
        }
    }

    toggle.addEventListener('click', async () => {
        const user = typeof getAuthUser === 'function' ? getAuthUser() : null;
        if (!user || !user.id) {
            redirectToLogin();
            return;
        }
        modal.classList.remove('hidden');
        document.body.classList.add('modal-open');
        try {
            setMessage('');
            await loadFarm();
        } catch (error) {
            setMessage(error.message || 'Không thể tải nông trại.', true);
        }
    });

    function closeFarm() {
        modal.classList.add('hidden');
        document.body.classList.remove('modal-open');
        if (refreshTimer) clearInterval(refreshTimer);
    }

    closeButton.addEventListener('click', closeFarm);
    modal.addEventListener('click', (event) => {
        if (event.target === modal) closeFarm();
    });
    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && !modal.classList.contains('hidden')) closeFarm();
    });
    modal.addEventListener('click', (event) => {
        const button = event.target.closest?.('[data-farm-action]');
        if (!button || button.disabled) return;

        const { farmAction, cropId, plotNumber } = button.dataset;
        if (farmAction === 'buy') {
            sendFarmAction('buy', { crop_id: cropId });
        } else if (farmAction === 'plant') {
            const select = plotsContainer.querySelector(`[data-farm-select="${plotNumber}"]`);
            sendFarmAction('plant', { crop_id: select.value, plot_number: Number(plotNumber) });
        } else if (farmAction === 'water' || farmAction === 'harvest') {
            sendFarmAction(farmAction, { plot_number: Number(plotNumber) });
        }
    });
});
