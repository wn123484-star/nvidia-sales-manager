async function loadComponents() {
    try {
        const headerContainer = document.getElementById('header-placeholder');
        if (headerContainer) {
            const headerResponse = await fetch('../../components/header.html');
            headerContainer.innerHTML = await headerResponse.text();
        }

        const footerContainer = document.getElementById('footer-placeholder');
        if (footerContainer) {
            const footerResponse = await fetch('../../components/footer.html');
            footerContainer.innerHTML = await footerResponse.text();
        }

        checkLoginStatus();
    } catch (error) {
        console.error(error);
    }
}

function checkLoginStatus() {
    const fullName = localStorage.getItem('full_name');
    if (fullName) {
        const actionsContainer = document.getElementById('userActions');
        if (actionsContainer) {
            actionsContainer.innerHTML = `
                <span style="margin-right: 15px;">Xin chào, <strong>${fullName}</strong></span>
                <button onclick="logout()" class="logout-btn" style="background-color: #d9534f; color: #fff; padding: 8px 15px; border: none; border-radius: 4px; cursor: pointer;">Đăng Xuất</button>
            `;
        }
    }
}

function logout() {
    localStorage.removeItem('user_id');
    localStorage.removeItem('full_name');
    window.location.reload();
}

document.addEventListener('DOMContentLoaded', loadComponents);