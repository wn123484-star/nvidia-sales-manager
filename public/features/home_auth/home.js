document.addEventListener('DOMContentLoaded', () => {
    const fullName = localStorage.getItem('full_name');
    if (fullName) {
        const actionsContainer = document.getElementById('userActions');
        actionsContainer.innerHTML = `
            <span style="margin-right: 15px;">Xin chào, <strong>${fullName}</strong></span>
            <button onclick="logout()" class="logout-btn">Đăng Xuất</button>
        `;
    }
});

function logout() {
    localStorage.removeItem('user_id');
    localStorage.removeItem('full_name');
    window.location.reload();
}