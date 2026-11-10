document.addEventListener('DOMContentLoaded', loadMinigameHub);

async function loadMinigameHub() {
    try {
        const res = await fetch('/api/minigame/status');
        const data = await res.json();

        document.getElementById('mgTitle').textContent = data.title;
        document.getElementById('mgMessage').textContent = data.message;

        const grid = document.getElementById('mgGamesGrid');
        grid.innerHTML = data.upcoming_games.map(g => `
            <div class="col-md-4">
                <div class="card game-preview-card bg-surface border h-100 p-4 d-flex flex-column justify-content-between">
                    <div>
                        <span class="badge bg-warning text-dark mb-2">Tiến độ: ${g.progress}%</span>
                        <h5 class="fw-bold mb-2">${g.name}</h5>
                        <p class="small text-muted mb-3">Phần thưởng dự kiến: <strong class="text-nvidia">${g.reward}</strong></p>
                        <div class="progress mb-4" style="height: 8px;">
                            <div class="progress-bar bg-nvidia" style="width: ${g.progress}%"></div>
                        </div>
                    </div>
                    <button class="btn btn-outline-secondary w-100 fw-semibold nv-btn" onclick="openDevModal('${g.name}')"><svg class="nv-icon" aria-hidden="true" focusable="false"><use href="/assets/icons/ui-icons.svg#i-game"></use></svg> Chơi Thử (Đang phát triển)</button>
                </div>
            </div>
        `).join('');
    } catch (e) {
        console.error(e);
    }
}

function openDevModal(gameName) {
    document.getElementById('modalGameName').textContent = gameName;
    document.getElementById('devNoticeModal').classList.remove('d-none');
}

function closeDevModal() {
    document.getElementById('devNoticeModal').classList.add('d-none');
}