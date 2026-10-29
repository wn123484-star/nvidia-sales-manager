let allClausesData = [];
let allChaptersList = [];
let selectedChapter = '';
let currentPage = 1;

const AUDIENCE_LABELS = {
    all: 'QUY ĐỊNH CHUNG (ALL)',
    buyer: 'NGƯỜI MUA (BUYER)',
    seller: 'NGƯỜI BÁN (SELLER)',
    ethics: 'QUY TẮC ĐẠO ĐỨC'
};

const AUDIENCE_BADGE_CLASSES = {
    all: 'bg-secondary text-white',
    buyer: 'bg-info text-dark',
    seller: 'bg-warning text-dark',
    ethics: 'bg-danger text-white'
};

document.addEventListener('DOMContentLoaded', () => {
    const params = new URLSearchParams(window.location.search);
    const roleParam = params.get('audience');
    const filterEl = document.getElementById('filterAudience');
    if (roleParam && filterEl) {
        filterEl.value = roleParam;
    }
    if (filterEl) {
        filterEl.onchange = () => {
            selectedChapter = '';
            currentPage = 1;
            loadLegalClauses();
        };
    }

    const user = getAuthUser();
    if (user && user.role === 'admin') {
        document.getElementById('btnAdminAddClause')?.classList.remove('d-none');
    }
    loadLegalClauses();
    document.getElementById('sqlClauseForm')?.addEventListener('submit', submitSqlClauseForm);
});

function highlightWordChanges(oldStr, newStr) {
    if (!oldStr || oldStr === newStr) return newStr;
    const oldWords = oldStr.split(/\s+/);
    const newWords = newStr.split(/\s+/);
    const oldSet = new Set(oldWords);
    const newSet = new Set(newWords);
    const removedPart = oldWords.filter(w => !newSet.has(w)).join(' ');
    const addedHighlighted = newWords.map(w => oldSet.has(w) ? w : `<ins class="diff-added">${w}</ins>`).join(' ');
    return (removedPart ? `<del class="diff-removed me-2">[Đã xóa: ${removedPart}]</del>` : '') + addedHighlighted;
}

async function loadLegalClauses() {
    const aud = document.getElementById('filterAudience')?.value || 'all';
    selectedChapter = '';
    currentPage = 1;
    const res = await fetch(`/api/legal/clauses?audience=${encodeURIComponent(aud)}`);
    const data = await res.json();
    allClausesData = data.clauses || [];
    allChaptersList = data.chapters || [];
    renderClausesPage();
}

function renderClausesPage() {
    const user = getAuthUser();
    const isAdmin = user && user.role === 'admin';
    const q = document.getElementById('filterSearch')?.value.trim().toLowerCase() || '';
    const showDiff = document.getElementById('toggleHighlightDiff')?.checked;
    const pageSize = parseInt(document.getElementById('clausesPerPage')?.value) || 6;

    const sidebar = document.getElementById('chapterSidebarList');
    if (sidebar) {
        sidebar.innerHTML = allChaptersList.map(ch => `
            <button type="button" class="chapter-nav-btn ${selectedChapter === ch ? 'active' : ''}" onclick="selectedChapter='${ch.replace(/'/g, "\\'")}'; currentPage=1; renderClausesPage()">
                ${ch}
            </button>
        `).join('');
    }

    const filtered = allClausesData.filter(c => {
        if (selectedChapter && c.chapter !== selectedChapter) return false;
        if (q && !(c.article_code.toLowerCase().includes(q) || c.title.toLowerCase().includes(q) || c.content.toLowerCase().includes(q))) return false;
        return true;
    });

    const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
    if (currentPage > totalPages) currentPage = totalPages;

    const audVal = document.getElementById('filterAudience')?.value || 'all';
    const audTitle = AUDIENCE_LABELS[audVal] || 'TẤT CẢ';
    document.getElementById('totalClausesBadge').textContent = `${filtered.length} điều khoản (${audTitle})`;
    document.getElementById('pageStatusText').textContent = `Trang ${currentPage} / ${totalPages}`;

    const slice = filtered.slice((currentPage - 1) * pageSize, currentPage * pageSize);
    const container = document.getElementById('legalClausesContainer');
    if (!slice.length) {
        container.innerHTML = '<div class="bg-surface border p-4 text-center text-muted">Không tìm thấy điều khoản phù hợp với bộ lọc hiện tại.</div>';
        document.getElementById('legalPaginationBar').innerHTML = '';
        return;
    }

    container.innerHTML = slice.map(c => {
        const hasHistory = c.history && c.history.length > 0;
        const latestOld = hasHistory ? c.history[0] : null;
        const bodyHtml = (showDiff && latestOld)
            ? highlightWordChanges(latestOld.old_content, c.content)
            : c.content;
        const cAud = (c.audience || 'all').toLowerCase();
        const badgeCls = AUDIENCE_BADGE_CLASSES[cAud] || 'bg-info text-dark';
        const badgeTxt = AUDIENCE_LABELS[cAud] || cAud.toUpperCase();

        return `
            <article class="bg-surface border p-3 shadow-sm legal-clause-box">
                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                    <div>
                        <span class="badge bg-secondary me-1">${c.chapter}</span>
                        <span class="badge bg-nvidia me-1">Phiên bản v${c.version}</span>
                        <span class="badge ${badgeCls}">Đối tượng: ${badgeTxt}</span>
                    </div>
                    <div class="d-flex align-items-center gap-2">
                        <small class="text-muted">Cập nhật: ${c.updated_at} | <strong>Có hiệu lực: <span class="text-warning">${c.effective_date}</span></strong></small>
                        ${isAdmin ? `
                            <button class="btn btn-sm btn-outline-warning py-0 px-2" onclick="openSqlClauseModal(${c.id})">✏️ Sửa</button>
                            <button class="btn btn-sm btn-outline-danger py-0 px-2" onclick="deleteSqlClause(${c.id})">Xóa</button>
                        ` : ''}
                    </div>
                </div>
                <h5 class="fw-bold text-nvidia mb-2">${c.article_code}: ${c.title}</h5>
                <div class="small" style="white-space: pre-line; line-height: 1.55;">${bodyHtml}</div>
                ${hasHistory ? `
                    <details class="mt-3 border-top pt-2 small">
                        <summary class="fw-bold text-info" style="cursor:pointer;">🕒 Xem lịch sử chỉnh sửa &amp; đối chiếu phiên bản trước (${c.history.length} lần sửa)</summary>
                        <div class="mt-2 d-flex flex-column gap-2">
                            ${c.history.map(h => `
                                <div class="p-2 border rounded" style="background: rgba(128,128,128,0.08);">
                                    <div class="d-flex justify-content-between">
                                        <strong>Bản v${h.version} (Sửa bởi: ${h.modified_by})</strong>
                                        <span>Sửa lúc: ${h.modified_at} -> Hiệu lực: <strong>${h.effective_date}</strong></span>
                                    </div>
                                    <div class="text-nvidia fw-semibold">Lý do sửa: ${h.change_note}</div>
                                    <div class="text-muted mt-1" style="white-space: pre-line;"><em>Nội dung cũ:</em> ${h.old_content}</div>
                                </div>
                            `).join('')}
                        </div>
                    </details>
                ` : ''}
            </article>
        `;
    }).join('');

    let pagHtml = '';
    for (let i = 1; i <= totalPages; i++) {
        pagHtml += `<button class="btn btn-sm ${i === currentPage ? 'btn-nvidia' : 'btn-outline-secondary'}" onclick="currentPage=${i}; renderClausesPage()">${i}</button>`;
    }
    document.getElementById('legalPaginationBar').innerHTML = pagHtml;
}

function openSqlClauseModal(clauseId = null) {
    const modal = document.getElementById('sqlClauseModal');
    if (clauseId) {
        const c = allClausesData.find(x => x.id === clauseId);
        if (!c) return;
        document.getElementById('sqlModalTitle').textContent = `Chỉnh Sửa ${c.article_code}`;
        document.getElementById('sqlClauseId').value = c.id;
        document.getElementById('sqlChapter').value = c.chapter;
        document.getElementById('sqlCode').value = c.article_code;
        document.getElementById('sqlAudience').value = c.audience;
        document.getElementById('sqlTitle').value = c.title;
        document.getElementById('sqlContent').value = c.content;
        document.getElementById('sqlDelayDays').value = 3;
        document.getElementById('sqlChangeNote').value = '';
    } else {
        document.getElementById('sqlModalTitle').textContent = 'Thêm Điều Khoản Mới';
        document.getElementById('sqlClauseId').value = '';
        document.getElementById('sqlChapter').value = 'VII. ĐIỀU KHOẢN THI HÀNH';
        document.getElementById('sqlCode').value = `Điều ${allClausesData.length + 1}`;
        document.getElementById('sqlAudience').value = document.getElementById('filterAudience')?.value || 'buyer';
        document.getElementById('sqlTitle').value = '';
        document.getElementById('sqlContent').value = '';
        document.getElementById('sqlDelayDays').value = 3;
        document.getElementById('sqlChangeNote').value = 'Bổ sung điều khoản mới';
    }
    modal.classList.remove('d-none');
}

function closeSqlClauseModal() {
    document.getElementById('sqlClauseModal').classList.add('d-none');
}

async function submitSqlClauseForm(e) {
    e.preventDefault();
    const id = document.getElementById('sqlClauseId').value;
    const user = getAuthUser();
    const payload = {
        chapter: document.getElementById('sqlChapter').value.trim(),
        article_code: document.getElementById('sqlCode').value.trim(),
        audience: document.getElementById('sqlAudience').value,
        title: document.getElementById('sqlTitle').value.trim(),
        content: document.getElementById('sqlContent').value.trim(),
        delay_days: Number(document.getElementById('sqlDelayDays').value || 3),
        change_note: document.getElementById('sqlChangeNote').value.trim(),
        modified_by: user ? user.full_name : 'Admin'
    };
    const url = id ? `/api/legal/clauses/${id}` : '/api/legal/clauses';
    const method = id ? 'PUT' : 'POST';
    const res = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (res.ok) {
        alert(data.message);
        closeSqlClauseModal();
        loadLegalClauses();
    }
}

async function deleteSqlClause(id) {
    if (!confirm('Xác nhận xóa điều khoản này khỏi cơ sở dữ liệu?')) return;
    await fetch(`/api/legal/clauses/${id}`, { method: 'DELETE' });
    loadLegalClauses();
}
