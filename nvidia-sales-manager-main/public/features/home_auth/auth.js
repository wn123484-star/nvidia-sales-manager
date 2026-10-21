function switchTab(tabId) {
    document.querySelectorAll('.auth-form').forEach(form => form.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    
    document.getElementById(tabId + 'Form').classList.add('active');
    
    if (tabId === 'login' || tabId === 'register') {
        const btnId = tabId === 'login' ? 0 : 1;
        document.querySelectorAll('.tab-btn')[btnId].classList.add('active');
    }
}

async function handleRegister(e, role) {
    e.preventDefault();
    const prefix = role === 'seller' ? 'seller' : 'reg';
    
    const data = {
        full_name: document.getElementById(`${prefix}FullName`).value,
        email: document.getElementById(`${prefix}Email`).value,
        password: document.getElementById(`${prefix}Password`).value,
        gender: role === 'seller' ? 'other' : document.getElementById(`${prefix}Gender`).value,
        location: document.getElementById(`${prefix}Location`).value,
        dob: role === 'seller' ? '2000-01-01' : document.getElementById(`${prefix}Dob`).value,
        terms_accepted: document.getElementById(`${prefix}Terms`).checked,
        role: role
    };

    try {
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        const result = await response.json();
        
        if (response.ok) {
            alert('Đăng ký thành công! Vui lòng đăng nhập.');
            switchTab('login');
            e.target.reset();
        } else {
            alert('Lỗi: ' + result.detail);
        }
    } catch (error) {
        alert('Lỗi server!');
    }
}

document.getElementById('registerForm').addEventListener('submit', (e) => handleRegister(e, 'user'));
document.getElementById('sellerRegisterForm').addEventListener('submit', (e) => handleRegister(e, 'seller'));

document.getElementById('loginForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = {
        email: document.getElementById('loginEmail').value,
        password: document.getElementById('loginPassword').value
    };

    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        const result = await response.json();
        
        if (response.ok) {
            localStorage.setItem('token', result.token);
            localStorage.setItem('user_id', result.user_id);
            localStorage.setItem('full_name', result.full_name);
            localStorage.setItem('role', result.role);
            window.location.href = 'index.html';
        } else {
            alert('Sai email hoặc mật khẩu!');
        }
    } catch (error) {
        alert('Lỗi server!');
    }
});