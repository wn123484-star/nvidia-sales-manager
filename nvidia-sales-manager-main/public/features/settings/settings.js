const toggle = document.getElementById('darkModeToggle');
toggle.addEventListener('change', (e) => {
    if (e.target.checked) {
        document.body.classList.add('dark-mode');
        localStorage.setItem('theme', 'dark');
    } else {
        document.body.classList.remove('dark-mode');
        localStorage.setItem('theme', 'light');
    }
});

document.addEventListener('DOMContentLoaded', () => {
    if (localStorage.getItem('theme') === 'dark') {
        toggle.checked = true;
    }

    const role = localStorage.getItem('role');
    if (role === 'user') {
        document.getElementById('partnerUpgradeBox').style.display = 'block';
    }
});

async function upgradeToSeller() {
    const token = localStorage.getItem('token');
    if (!token) {
        alert('Vui lòng đăng nhập!');
        return;
    }
    
    try {
        const response = await fetch('/api/auth/upgrade-seller', {
            method: 'POST',
            headers: {
                'Authorization': 'Bearer ' + token
            }
        });
        if (response.ok) {
            alert('Đăng ký thành công! Vui lòng đăng nhập lại để cập nhật quyền hạn.');
            localStorage.clear();
            window.location.href = '../home_auth/auth.html';
        } else {
            alert('Đã xảy ra lỗi khi đăng ký.');
        }
    } catch (e) {
        alert('Lỗi kết nối máy chủ.');
    }
}