document.addEventListener("DOMContentLoaded", () => {
    const leaderboardBody = document.getElementById("leaderboard-body");
    const walletBalance = document.getElementById("farm-wallet-balance");
    const spinTicketsEl = document.getElementById("farm-spin-tickets");
    const seedShop = document.getElementById("shop-items");
    const gardenGrid = document.getElementById("garden-grid");
    const gardenCount = document.getElementById("garden-count");
    const message = document.getElementById("farm-message");
    const loginPrompt = document.getElementById("farm-login-prompt");
    const missionsGrid = document.getElementById("missionsGrid");

    let farmState = null;
    let countdownTimer = null;
    let actionPending = false;
    let wheelRotation = 0;

    function toggleLoginBanner(show) {
        if (!loginPrompt) return;
        if (show) {
            loginPrompt.classList.remove("d-none");
            loginPrompt.classList.add("d-flex");
        } else {
            loginPrompt.classList.add("d-none");
            loginPrompt.classList.remove("d-flex");
        }
    }

    function getCurrentUserId() {
        const u = typeof getAuthUser === "function" ? getAuthUser() : null;
        return u && u.id ? u.id : null;
    }

    function authHeaders() {
        const uid = getCurrentUserId();
        const h = { "Content-Type": "application/json" };
        if (uid) h["X-User-Id"] = String(uid);
        return h;
    }

    function syncUserBalanceLocal(newBalance) {
        if (typeof getAuthUser === "function" && typeof setAuthUser === "function") {
            const u = getAuthUser();
            if (u && newBalance !== undefined) {
                u.wallet_balance = newBalance;
                setAuthUser(u);
                if (typeof setupHeaderState === "function") setupHeaderState();
            }
        }
    }

    function formatXu(value) {
        return Number(value || 0).toLocaleString("vi-VN");
    }

    function formatDuration(seconds) {
        const safeSeconds = Math.max(0, Math.ceil(Number(seconds) || 0));
        const minutes = Math.floor(safeSeconds / 60);
        const remainingSeconds = safeSeconds % 60;
        if (minutes > 0) return `${minutes} phút ${remainingSeconds}s`;
        return `${remainingSeconds} giây`;
    }

    function setFarmMessage(text, isError = false) {
        if (!message) return;
        message.textContent = text;
        message.classList.toggle("error", isError);
    }

    function createElement(tagName, className, text) {
        const element = document.createElement(tagName);
        if (className) element.className = className;
        if (text !== undefined) element.textContent = text;
        return element;
    }

    function createActionButton(label, action, values, className = "") {
        const button = createElement("button", `farm-action-button ${className}`.trim(), label);
        button.type = "button";
        button.dataset.farmAction = action;
        Object.entries(values).forEach(([key, value]) => {
            button.dataset[key] = String(value);
        });
        return button;
    }

    function renderMissions() {
        if (!missionsGrid || !farmState || !farmState.missions) return;
        missionsGrid.innerHTML = farmState.missions.map((m) => {
            const pct = Math.min(100, Math.round((m.progress / m.target_progress) * 100));
            let btnLabel = `Tiến độ: ${m.progress}/${m.target_progress}`;
            let btnDisabled = "disabled";
            if (m.claimed) {
                btnLabel = "✅ Đã Nhận Thưởng";
            } else if (m.completed) {
                btnLabel = `🎁 Nhận +${m.reward_spins} Vé Quay & +${formatXu(m.reward_xu)} Xu`;
                btnDisabled = "";
            }
            return `
                <div class="col-md-4">
                    <div class="seed-card h-100">
                        <div>
                            <span class="seed-rarity">${m.sponsor_brand}</span>
                            <h3 class="mt-2">${m.title}</h3>
                            <p class="small text-muted mt-1 mb-2">${m.description}</p>
                            <div class="progress mb-2" style="height: 6px;">
                                <div class="progress-bar bg-nvidia" style="width: ${pct}%;"></div>
                            </div>
                        </div>
                        <button type="button" class="farm-action-button" data-mission-claim="${m.code}" ${btnDisabled}>
                            ${btnLabel}
                        </button>
                    </div>
                </div>
            `;
        }).join("");
    }

    function renderShop() {
        if (!seedShop || !farmState) return;
        seedShop.replaceChildren();
        farmState.crops.forEach((crop) => {
            const count = Number(farmState.inventory[crop.id] || 0);
            const card = createElement("article", "seed-card");
            const top = createElement("div", "seed-card-top");
            top.append(createElement("span", "seed-emoji", crop.emoji));
            const titleGroup = createElement("div");
            titleGroup.append(
                createElement("h3", "", crop.name),
                createElement("span", "seed-rarity", crop.seed_price === 0 ? "VỐN 0 XU • MIỄN PHÍ" : `GIỐNG CÓ PHÍ: ${formatXu(crop.seed_price)} XU`)
            );
            top.appendChild(titleGroup);

            const details = createElement("div", "seed-details");
            details.innerHTML = `
                <span>📦 Đang có trong kho: <strong>${count} hạt giống</strong></span>
                <span>⏱ Thời gian lớn: <strong>${formatDuration(crop.grow_seconds)}</strong></span>
                <span>🎁 Thu hoạch nhận: <strong class="text-nvidia">+${formatXu(crop.reward)} Xu &amp; Mã ${crop.voucher_code} (-${formatXu(crop.voucher_discount)} Xu)</strong></span>
            `;

            const btnText = crop.seed_price === 0
                ? "🎁 Nhận Giống 0 Xu (Miễn Phí)"
                : `🛒 Mua Hạt Giống (${formatXu(crop.seed_price)} Xu)`;
            card.append(top, details, createActionButton(btnText, "buy", { cropId: crop.id }));
            seedShop.appendChild(card);
        });
    }

    function renderEmptyPlot(plot) {
        const card = createElement("article", "garden-plot");
        card.innerHTML = `
            <div class="plot-topline">
                <strong>Ô đất số ${plot.plot_number}</strong>
                <span class="plot-status">Đất trống</span>
            </div>
            <div class="plot-stage"><span class="empty-prompt">🌱</span></div>
            <h3>Chọn giống Cây Voucher để gieo</h3>
        `;
        const availableCrops = farmState.crops.filter(
            (crop) => Number(farmState.inventory[crop.id] || 0) > 0
        );
        const actions = createElement("div", "plot-actions");
        const select = document.createElement("select");
        select.dataset.plotSelect = String(plot.plot_number);
        if (availableCrops.length) {
            availableCrops.forEach((crop) => {
                const option = document.createElement("option");
                option.value = crop.id;
                option.textContent = `${crop.emoji} ${crop.name} (Kho: ${farmState.inventory[crop.id]})`;
                select.appendChild(option);
            });
        } else {
            const option = document.createElement("option");
            option.textContent = "Chưa có hạt (Nhận ở Bước 1)";
            select.appendChild(option);
            select.disabled = true;
        }
        const plantButton = createActionButton("🌱 Gieo Cây", "plant", { plotNumber: plot.plot_number });
        plantButton.disabled = availableCrops.length === 0;
        plantButton.style.width = "auto";
        actions.append(select, plantButton);
        card.appendChild(actions);
        return card;
    }

    function renderOccupiedPlot(plot) {
        const crop = plot.crop;
        const card = createElement("article", `garden-plot${plot.ready ? " garden-plot-ready" : ""}`);
        card.innerHTML = `
            <div class="plot-topline">
                <strong>Ô đất số ${plot.plot_number}</strong>
                <span class="plot-status">${plot.ready ? "🎉 Đã chín!" : crop.voucher_code}</span>
            </div>
            <div class="plot-stage" data-plot-stage="${plot.plot_number}">
                <span class="plot-plant">${plot.ready ? crop.emoji : "🌿"}</span>
            </div>
            <h3>${crop.emoji} ${crop.name}</h3>
            <p class="plot-countdown ${plot.ready ? "is-ready" : ""}" data-plot-countdown="${plot.plot_number}">
                ${plot.ready ? "Sẵn sàng thu hoạch Xu & Voucher!" : `Còn ${formatDuration(plot.seconds_remaining)}`}
            </p>
            <p class="plot-reward">Quà: <strong>+${formatXu(crop.reward)} Xu + Mã ${crop.voucher_code}</strong></p>
        `;
        const actions = createElement("div", "plot-actions");
        if (plot.ready) {
            actions.appendChild(
                createActionButton("🎁 THU HOẠCH XU & VOUCHER NGAY", "harvest", { plotNumber: plot.plot_number })
            );
        } else {
            const waterButton = createActionButton(
                plot.watered ? "✅ Đã tưới nước (-25% tg)" : "💧 Tưới Nước Giảm 25% Thời Gian",
                "water",
                { plotNumber: plot.plot_number },
                "secondary"
            );
            waterButton.disabled = plot.watered;
            actions.appendChild(waterButton);
        }
        card.appendChild(actions);
        return card;
    }

    function renderGarden() {
        if (!gardenGrid || !farmState) return;
        gardenGrid.replaceChildren();
        let growingCount = 0;
        farmState.plots.forEach((plot) => {
            if (plot.crop) growingCount += 1;
            gardenGrid.appendChild(plot.crop ? renderOccupiedPlot(plot) : renderEmptyPlot(plot));
        });
        if (gardenCount) gardenCount.textContent = `🌱 ${growingCount}/9 ô đang trồng`;
    }

    function startCountdown() {
        if (countdownTimer) window.clearInterval(countdownTimer);
        countdownTimer = window.setInterval(() => {
            if (!farmState || !farmState.plots) return;
            let becameReady = false;
            farmState.plots.forEach((plot) => {
                if (!plot.crop || plot.ready) return;
                plot.seconds_remaining = Math.max(0, plot.seconds_remaining - 1);
                if (plot.seconds_remaining === 0) {
                    plot.ready = true;
                    becameReady = true;
                }
                if (gardenGrid) {
                    const cd = gardenGrid.querySelector(`[data-plot-countdown="${plot.plot_number}"]`);
                    if (cd) {
                        cd.textContent = plot.ready
                            ? "Sẵn sàng thu hoạch Xu & Voucher!"
                            : `Còn ${formatDuration(plot.seconds_remaining)}`;
                    }
                }
            });
            if (becameReady) renderGarden();
        }, 1000);
    }

    function renderFarm() {
        if (!farmState) return;
        toggleLoginBanner(false);
        if (walletBalance) walletBalance.textContent = `${formatXu(farmState.wallet_balance)} Xu`;
        if (spinTicketsEl) spinTicketsEl.textContent = `Lượt quay: ${farmState.spin_tickets || 0}`;
        syncUserBalanceLocal(farmState.wallet_balance);
        renderMissions();
        renderShop();
        renderGarden();
        startCountdown();
    }

    async function loadFarm() {
        const uid = getCurrentUserId();
        if (!uid) {
            toggleLoginBanner(true);
            return false;
        }
        toggleLoginBanner(false);
        const url = `/api/minigame/farm?user_id=${uid}`;
        const response = await fetch(url, { headers: authHeaders() });
        if (response.status === 401) {
            toggleLoginBanner(true);
            return false;
        }
        farmState = await response.json();
        renderFarm();
        return true;
    }

    async function sendFarmAction(action, payload, button) {
        if (actionPending) return;
        actionPending = true;
        if (button) button.disabled = true;
        setFarmMessage("");
        try {
            const uid = getCurrentUserId();
            const response = await fetch(`/api/minigame/farm/${action}`, {
                method: "POST",
                headers: authHeaders(),
                body: JSON.stringify({ ...payload, user_id: uid })
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "Thao tác thất bại");
            setFarmMessage(data.message);
            if (action === "harvest") {
                showNividaXPopup(data.message, "🎁 Thu Hoạch Cây Voucher Thành Công!", "🌳");
            }
            await loadFarm();
        } catch (error) {
            setFarmMessage(error.message, true);
            if (button) button.disabled = false;
        } finally {
            actionPending = false;
        }
    }

    async function loadLeaderboard() {
        if (!leaderboardBody) return;
        try {
            const response = await fetch("/api/minigame/leaderboard");
            const list = await response.json();
            leaderboardBody.innerHTML = list.map((item, idx) => `
                <tr>
                    <td class="fw-bold">${idx === 0 ? "🥇 #1" : idx === 1 ? "🥈 #2" : idx === 2 ? "🥉 #3" : `#${idx + 1}`}</td>
                    <td class="fw-semibold">${item.username || "Thành viên"}</td>
                    <td>🔥 ${item.streak} ngày</td>
                    <td class="text-nvidia fw-bold">🪙 ${formatXu(item.wallet_balance)} Xu</td>
                    <td><span class="badge bg-nvidia">Voucher ${formatXu(item.reward)} Xu</span></td>
                </tr>
            `).join("");
        } catch {}
    }

    async function setupStandaloneWheelPage() {
        const btnSpinPage = document.getElementById("btnPageSpinWheel");
        const wheelDisc = document.getElementById("standaloneWheelDisc");
        const balEl = document.getElementById("page-wheel-balance");
        const tickEl = document.getElementById("page-wheel-tickets");
        const msgEl = document.getElementById("pageSpinResultMsg");
        if (!btnSpinPage) return;

        const uid = getCurrentUserId();
        if (uid) {
            const stRes = await fetch(`/api/minigame/status?user_id=${uid}`, { headers: authHeaders() });
            if (stRes.ok) {
                const stData = await stRes.json();
                if (balEl) balEl.textContent = `${formatXu(stData.wallet_balance)} Xu`;
                if (tickEl) tickEl.textContent = `Lượt quay miễn phí: ${stData.spin_tickets}`;
            }
        }

        btnSpinPage.addEventListener("click", async () => {
            const currentUid = getCurrentUserId();
            if (!currentUid) {
                showNividaXPopup("Vui lòng đăng nhập tài khoản để tham gia Vòng Quay May Mắn!", "Cần Đăng Nhập", "🎡", () => {
                    window.location.href = "/services/auth/auth.html?next=%2Fservices%2Fminigame%2Fminigame.html";
                });
                return;
            }
            btnSpinPage.disabled = true;
            if (msgEl) msgEl.textContent = "🎡 Đang quay thưởng...";
            try {
                const res = await fetch("/api/minigame/spin", {
                    method: "POST",
                    headers: authHeaders(),
                    body: JSON.stringify({ user_id: currentUid })
                });
                const data = await res.json();
                if (!res.ok) {
                    btnSpinPage.disabled = false;
                    showNividaXPopup(data.error || "Không thể quay thưởng", "Hết Lượt Quay", "⚠️");
                    return;
                }

                const prizeIdx = Number(data.prize_index || 0);
                const sliceAngle = 360 / 8;
                const prizeCenter = prizeIdx * sliceAngle + sliceAngle / 2;
                const targetOrientation = (360 - prizeCenter) % 360;
                const currentOrientation = ((wheelRotation % 360) + 360) % 360;
                const alignment = (targetOrientation - currentOrientation + 360) % 360;
                wheelRotation += 360 * 5 + alignment;

                if (wheelDisc) {
                    wheelDisc.style.transform = `rotate(${wheelRotation}deg)`;
                }

                setTimeout(() => {
                    btnSpinPage.disabled = false;
                    if (balEl) balEl.textContent = `${formatXu(data.wallet_balance)} Xu`;
                    if (tickEl) tickEl.textContent = `Lượt quay miễn phí: ${data.spin_tickets}`;
                    syncUserBalanceLocal(data.wallet_balance);
                    const prizeNote = data.prize.type === "voucher"
                        ? `Bạn đã trúng ${data.prize.label} (Mã ${data.prize.code} đã lưu vào Ví Voucher)!`
                        : `Bạn đã trúng +${data.prize.label} cộng trực tiếp vào Ví Xu!`;
                    if (msgEl) msgEl.textContent = `🎉 ${prizeNote}`;
                    showNividaXPopup(prizeNote, "🎉 Chúc Mừng Trúng Thưởng Vòng Quay!", "🎁");
                    loadLeaderboard();
                }, 4200);
            } catch {
                btnSpinPage.disabled = false;
            }
        });
    }

    if (seedShop && gardenGrid) {
        seedShop.addEventListener("click", (event) => {
            const button = event.target.closest("[data-farm-action='buy']");
            if (!button || button.disabled) return;
            sendFarmAction("buy", { crop_id: button.dataset.cropId }, button);
        });

        gardenGrid.addEventListener("click", (event) => {
            const button = event.target.closest("[data-farm-action]");
            if (!button || button.disabled) return;
            const plotNumber = Number(button.dataset.plotNumber);
            const action = button.dataset.farmAction;
            if (action === "plant") {
                const select = gardenGrid.querySelector(`[data-plot-select="${plotNumber}"]`);
                if (!select || !select.value) return;
                sendFarmAction("plant", { crop_id: select.value, plot_number: plotNumber }, button);
            } else if (action === "water" || action === "harvest") {
                sendFarmAction(action, { plot_number: plotNumber }, button);
            }
        });

        missionsGrid?.addEventListener("click", async (event) => {
            const btn = event.target.closest("[data-mission-claim]");
            if (!btn || btn.disabled) return;
            btn.disabled = true;
            const res = await fetch("/api/minigame/missions/claim", {
                method: "POST",
                headers: authHeaders(),
                body: JSON.stringify({ mission_code: btn.dataset.missionClaim, user_id: getCurrentUserId() })
            });
            const data = await res.json();
            if (res.ok) {
                showNividaXPopup(data.message, "🎁 Nhận Thưởng Nhiệm Vụ", "✨");
                await loadFarm();
            } else {
                setFarmMessage(data.error, true);
                btn.disabled = false;
            }
        });

        document.getElementById("btnSponsorVisit")?.addEventListener("click", async () => {
            const uid = getCurrentUserId();
            if (!uid) return;
            await fetch("/api/minigame/missions/progress", {
                method: "POST",
                headers: authHeaders(),
                body: JSON.stringify({ mission_code: "visit_sponsor", add_progress: 1, category_tag: "watch", user_id: uid })
            });
            showNividaXPopup("Đã ghi nhận ghé thăm Gian hàng đối tác! Hãy bấm nút 'Nhận +1 Vé Quay' ở thẻ nhiệm vụ bên dưới.", "✨ Hoàn Thành Nhiệm Vụ", "🎁");
            await loadFarm();
        });

        loadFarm();
    }

    if (leaderboardBody) loadLeaderboard();
    setupStandaloneWheelPage();
});
