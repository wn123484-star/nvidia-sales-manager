document.addEventListener("DOMContentLoaded", () => {
    const leaderboardBody = document.getElementById("leaderboard-body");
    const walletBalance = document.getElementById("farm-wallet-balance");
    const seedShop = document.getElementById("shop-items");
    const gardenGrid = document.getElementById("garden-grid");
    const gardenCount = document.getElementById("garden-count");
    const message = document.getElementById("farm-message");
    const loginPrompt = document.getElementById("farm-login-prompt");
    let farmState = null;
    let countdownTimer = null;
    let actionPending = false;

    function formatXu(value) {
        return Number(value || 0).toLocaleString("vi-VN");
    }

    function formatDuration(seconds) {
        const safeSeconds = Math.max(0, Math.ceil(Number(seconds) || 0));
        const minutes = Math.floor(safeSeconds / 60);
        const remainingSeconds = safeSeconds % 60;
        if (minutes > 0) return `${minutes} phút ${remainingSeconds} giây`;
        return `${remainingSeconds} giây`;
    }

    function setFarmMessage(text, isError = false) {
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

    function renderShop() {
        seedShop.replaceChildren();
        farmState.crops.forEach((crop) => {
            const count = Number(farmState.inventory[crop.id] || 0);
            const card = createElement("article", "seed-card");
            const top = createElement("div", "seed-card-top");
            top.append(
                createElement("span", "seed-emoji", crop.emoji),
            );
            const titleGroup = createElement("div");
            titleGroup.append(
                createElement("h3", "", crop.name),
                createElement("span", "seed-rarity", crop.rarity),
            );
            top.appendChild(titleGroup);

            const details = createElement("div", "seed-details");
            const price = createElement("span");
            price.append("Giá hạt: ");
            price.appendChild(createElement("strong", "", `${formatXu(crop.seed_price)} Xu`));
            const stock = createElement("span", "", `Trong kho: ${count} hạt`);
            const time = createElement("span", "", `Lớn sau ${formatDuration(crop.grow_seconds)}`);
            const reward = createElement("span");
            reward.append("Thu hoạch: ");
            reward.appendChild(createElement("strong", "", `${formatXu(crop.reward)} Xu`));
            details.append(price, stock, time, reward);

            card.append(
                top,
                details,
                createActionButton(`🛒 Mua hạt · ${formatXu(crop.seed_price)} Xu`, "buy", {
                    cropId: crop.id,
                }),
            );
            seedShop.appendChild(card);
        });
    }

    function makePlotTopline(plot, statusText) {
        const topline = createElement("div", "plot-topline");
        topline.append(
            createElement("strong", "", `Ô đất ${plot.plot_number}`),
            createElement("span", "plot-status", statusText),
        );
        return topline;
    }

    function renderEmptyPlot(plot) {
        const card = createElement("article", "garden-plot garden-plot-empty");
        card.append(makePlotTopline(plot, "Đất nghỉ"));
        const stage = createElement("div", "plot-stage");
        stage.setAttribute("aria-hidden", "true");
        stage.appendChild(createElement("span", "empty-prompt", "+"));
        card.append(
            stage,
            createElement("h3", "", "Sẵn sàng gieo hạt"),
            createElement("p", "plot-countdown", "Chọn một loại hạt giống trong kho."),
        );

        const availableCrops = farmState.crops.filter(
            (crop) => Number(farmState.inventory[crop.id] || 0) > 0,
        );
        const actions = createElement("div", "plot-actions");
        const select = document.createElement("select");
        select.setAttribute("aria-label", `Chọn hạt giống cho ô đất ${plot.plot_number}`);
        select.dataset.plotSelect = String(plot.plot_number);

        if (availableCrops.length) {
            availableCrops.forEach((crop) => {
                const option = document.createElement("option");
                option.value = crop.id;
                option.textContent = `${crop.emoji} ${crop.name} (${farmState.inventory[crop.id]})`;
                select.appendChild(option);
            });
        } else {
            const option = document.createElement("option");
            option.textContent = "Chưa có hạt giống";
            select.appendChild(option);
            select.disabled = true;
        }

        const plantButton = createActionButton("🌱 Trồng", "plant", {
            plotNumber: plot.plot_number,
        });
        plantButton.disabled = availableCrops.length === 0;
        actions.append(select, plantButton);
        card.appendChild(actions);
        return card;
    }

    function renderOccupiedPlot(plot) {
        const crop = plot.crop;
        const card = createElement(
            "article",
            `garden-plot${plot.ready ? " garden-plot-ready" : ""}`,
        );
        card.append(makePlotTopline(plot, plot.ready ? "Thu hoạch được!" : crop.rarity));

        const stage = createElement("div", "plot-stage");
        stage.dataset.plotStage = String(plot.plot_number);
        stage.setAttribute("aria-label", `${crop.name} đang phát triển`);
        stage.appendChild(createElement("span", "plot-plant", getPlantEmoji(plot)));
        card.append(
            stage,
            createElement("h3", "", `${crop.emoji} ${crop.name}`),
        );

        const countdown = createElement(
            "p",
            `plot-countdown${plot.ready ? " is-ready" : ""}`,
            plot.ready ? "✨ Đã lớn, có thể thu hoạch!" : `⏳ Còn ${formatDuration(plot.seconds_remaining)}`,
        );
        countdown.dataset.plotCountdown = String(plot.plot_number);
        const reward = createElement("p", "plot-reward");
        reward.append("Phần thưởng: ");
        reward.appendChild(createElement("strong", "", `${formatXu(crop.reward)} Xu`));
        card.append(countdown, reward);

        const actions = createElement("div", "plot-actions");
        if (plot.ready) {
            actions.appendChild(
                createActionButton("🧺 Thu hoạch", "harvest", { plotNumber: plot.plot_number }),
            );
        } else {
            const waterButton = createActionButton(
                plot.watered ? "💧 Đã tưới" : "💧 Tưới cây",
                "water",
                { plotNumber: plot.plot_number },
                "secondary",
            );
            waterButton.disabled = plot.watered;
            actions.appendChild(waterButton);
        }
        card.appendChild(actions);
        return card;
    }

    function getPlantEmoji(plot) {
        if (plot.ready) return plot.crop.emoji;
        const fullGrowTime = plot.crop.grow_seconds * (plot.watered ? 0.75 : 1);
        const progress = Math.min(1, Math.max(0, 1 - plot.seconds_remaining / fullGrowTime));
        const stage = Math.min(3, Math.floor(progress * 4));
        return ["🌱", "🌿", plot.crop.emoji, plot.crop.emoji][stage];
    }

    function renderGarden() {
        gardenGrid.replaceChildren();
        let growingCount = 0;
        farmState.plots.forEach((plot) => {
            if (plot.crop) growingCount += 1;
            gardenGrid.appendChild(plot.crop ? renderOccupiedPlot(plot) : renderEmptyPlot(plot));
        });
        gardenCount.textContent = `🌱 ${growingCount}/9 ô đang trồng`;
    }

    function startCountdown() {
        if (countdownTimer) window.clearInterval(countdownTimer);
        countdownTimer = window.setInterval(() => {
            let becameReady = false;
            farmState.plots.forEach((plot) => {
                if (!plot.crop || plot.ready) return;
                plot.seconds_remaining = Math.max(0, plot.seconds_remaining - 1);
                if (plot.seconds_remaining === 0) {
                    plot.ready = true;
                    becameReady = true;
                }

                const countdown = gardenGrid.querySelector(
                    `[data-plot-countdown="${plot.plot_number}"]`,
                );
                if (countdown) {
                    countdown.textContent = plot.ready
                        ? "✨ Đã lớn, có thể thu hoạch!"
                        : `⏳ Còn ${formatDuration(plot.seconds_remaining)}`;
                    countdown.classList.toggle("is-ready", plot.ready);
                }

                const plant = gardenGrid.querySelector(
                    `[data-plot-stage="${plot.plot_number}"] .plot-plant`,
                );
                if (plant) plant.textContent = getPlantEmoji(plot);
            });
            if (becameReady) renderGarden();
        }, 1000);
    }

    function renderFarm() {
        if (!farmState) return;
        walletBalance.textContent = `${formatXu(farmState.wallet_balance)} Xu`;
        renderShop();
        renderGarden();
        startCountdown();
    }

    async function readResponse(response) {
        let data;
        try {
            data = await response.json();
        } catch {
            throw new Error("Phản hồi từ máy chủ không hợp lệ. Vui lòng thử lại.");
        }
        if (!response.ok) {
            if (response.status === 401) {
                loginPrompt.hidden = false;
            }
            throw new Error(data.error || "Không thể hoàn tất thao tác.");
        }
        return data;
    }

    async function loadFarm() {
        const response = await fetch("/api/minigame/farm");
        if (response.status === 401) {
            loginPrompt.hidden = false;
            walletBalance.textContent = "Cần đăng nhập";
            gardenGrid.replaceChildren(createElement("p", "farm-loading", "Đăng nhập để bắt đầu khu vườn của bạn."));
            seedShop.replaceChildren(createElement("p", "farm-loading", "Đăng nhập để xem quầy hạt giống."));
            return false;
        }

        farmState = await readResponse(response);
        loginPrompt.hidden = true;
        renderFarm();
        return true;
    }

    async function sendFarmAction(action, payload, button) {
        if (actionPending) return;
        actionPending = true;
        if (button) button.disabled = true;
        setFarmMessage("");

        try {
            const response = await fetch(`/api/minigame/farm/${action}`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
            const data = await readResponse(response);
            setFarmMessage(data.message || "Khu vườn đã được cập nhật.");
            await loadFarm();
        } catch (error) {
            setFarmMessage(error.message || "Không thể kết nối tới khu vườn.", true);
            if (button) button.disabled = false;
        } finally {
            actionPending = false;
        }
    }

    async function loadLeaderboard() {
        try {
            const response = await fetch("/api/minigame/leaderboard");
            const list = await readResponse(response);
            leaderboardBody.replaceChildren();
            if (!list.length) {
                const row = document.createElement("tr");
                const cell = createElement(
                    "td",
                    "leaderboard-empty",
                    "Chưa có người dùng nào có chuỗi điểm danh đang hoạt động.",
                );
                cell.colSpan = 4;
                row.appendChild(cell);
                leaderboardBody.appendChild(row);
                return;
            }

            list.forEach((item, index) => {
                const row = document.createElement("tr");
                if (index < 3) row.classList.add(`leaderboard-top-${index + 1}`);
                const rank = index === 0 ? "🥇 #1" : index === 1 ? "🥈 #2" : index === 2 ? "🥉 #3" : `#${index + 1}`;
                const cells = [
                    createElement("td", "", rank),
                    createElement("td", "", item.username || "Người dùng"),
                    createElement("td", "", `${item.streak} ngày 🔥`),
                    createElement("td", "leaderboard-reward", `Voucher ${formatXu(item.reward)}đ`),
                ];
                row.append(...cells);
                leaderboardBody.appendChild(row);
            });
        } catch (error) {
            console.error("Lỗi tải bảng xếp hạng:", error);
            leaderboardBody.replaceChildren();
            const row = document.createElement("tr");
            const cell = createElement(
                "td",
                "leaderboard-empty",
                "Không thể tải bảng xếp hạng. Vui lòng thử tải lại trang.",
            );
            cell.colSpan = 4;
            row.appendChild(cell);
            leaderboardBody.appendChild(row);
        }
    }

    if (seedShop && gardenGrid && walletBalance && message && loginPrompt) {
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
                if (!select || !select.value) {
                    setFarmMessage("Hãy chọn hạt giống trước khi trồng.", true);
                    return;
                }
                sendFarmAction("plant", { crop_id: select.value, plot_number: plotNumber }, button);
            } else if (action === "water" || action === "harvest") {
                sendFarmAction(action, { plot_number: plotNumber }, button);
            }
        });

        loadFarm().catch((error) => {
            console.error("Lỗi tải khu vườn:", error);
            setFarmMessage(error.message || "Không thể tải khu vườn. Vui lòng thử lại.", true);
        });
    }

    if (leaderboardBody) loadLeaderboard();
});
