function switchTab(tabId) {
    document.querySelectorAll('.auth-form').forEach(form => form.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));

    document.getElementById(tabId + 'Form').classList.add('active');
    event.target.classList.add('active');
}

document.getElementById('registerForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const data = {
        full_name: document.getElementById('regFullName').value,
        email: document.getElementById('regEmail').value,
        password: document.getElementById('regPassword').value,
        gender: document.getElementById('regGender').value,
        location: document.getElementById('regLocation').value,
        dob: document.getElementById('regDob').value,
        terms_accepted: document.getElementById('regTerms').checked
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
            document.getElementById('registerForm').reset();
        } else {
            alert('Lỗi: ' + result.detail);
        }
    } catch (error) {
        alert('Lỗi kết nối server!');
    }
});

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
            localStorage.setItem('user_id', result.user_id);
            localStorage.setItem('full_name', result.full_name);
            window.location.href = 'index.html';
        } else {
            alert('Sai email hoặc mật khẩu!');
        }
    } catch (error) {
        alert('Lỗi kết nối server!');
    }
});