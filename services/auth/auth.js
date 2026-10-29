function showAuthMessage(msg, type = 'info') {
    const box = document.getElementById('authAlert');
    if (!box) return;
    box.className = `alert alert-${type}`;
    box.textContent = msg;
    box.classList.remove('d-none');
}

function getAuthRedirectPath() {
    const nextPath = new URLSearchParams(window.location.search).get('next');
    if (nextPath && nextPath.startsWith('/services/') && !nextPath.startsWith('//') && !nextPath.includes('\\')) {
        return nextPath;
    }
    return '/services/home/index.html';
}

function switchAuthTab(tab) {
    const loginForm = document.getElementById('loginForm');
    const regForm = document.getElementById('registerForm');
    const btnLogin = document.getElementById('tabLoginBtn');
    const btnReg = document.getElementById('tabRegisterBtn');

    if (tab === 'login') {
        loginForm.classList.remove('d-none');
        regForm.classList.add('d-none');
        btnLogin.classList.add('active');
        btnReg.classList.remove('active');
    } else {
        loginForm.classList.add('d-none');
        regForm.classList.remove('d-none');
        btnLogin.classList.remove('active');
        btnReg.classList.add('active');
    }
}

async function sendOtpCode(emailInputId) {
    const email = document.getElementById(emailInputId).value.trim();
    if (!email) {
        showAuthMessage('Vui lòng nhập địa chỉ Email trước khi lấy mã OTP!', 'warning');
        return;
    }
    try {
        const res = await fetch('/api/auth/send-otp', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email })
        });
        const data = await res.json();
        if (res.ok) {
            const otpNotice = data.dev_otp ? `${data.message} [${data.dev_otp}]` : data.message;
            showAuthMessage(otpNotice, 'success');
        } else {
            showAuthMessage(data.error || 'Lỗi gửi OTP', 'danger');
        }
    } catch {
        showAuthMessage('Lỗi kết nối máy chủ', 'danger');
    }
}

document.getElementById('loginForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = document.getElementById('loginEmail').value.trim();
    const password = document.getElementById('loginPassword').value;

    const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
    });
    const data = await res.json();
    if (res.ok) {
        setAuthUser(data.user);
        window.location.href = getAuthRedirectPath();
    } else {
        showAuthMessage(data.error || 'Đăng nhập thất bại', 'danger');
    }
});

document.getElementById('registerForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
        full_name: document.getElementById('regFullName').value.trim(),
        email: document.getElementById('regEmail').value.trim(),
        otp_code: document.getElementById('regOtp').value.trim(),
        password: document.getElementById('regPassword').value,
        gender: document.getElementById('regGender').value,
        dob: document.getElementById('regDob').value,
        location: document.getElementById('regLocation').value.trim(),
        role: 'user'
    };

    const res = await fetch('/api/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (res.ok) {
        setAuthUser(data.user);
        window.location.href = getAuthRedirectPath();
    } else {
        showAuthMessage(data.error || 'Đăng ký thất bại', 'danger');
    }
});

document.getElementById('sellerRegForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
        full_name: document.getElementById('sellerFullName').value.trim(),
        company_name: document.getElementById('sellerCompany').value.trim(),
        email: document.getElementById('sellerEmail').value.trim(),
        otp_code: document.getElementById('sellerOtp').value.trim(),
        password: document.getElementById('sellerPassword').value,
        location: document.getElementById('sellerLocation').value.trim(),
        role: 'seller'
    };

    const res = await fetch('/api/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (res.ok) {
        setAuthUser(data.user);
        window.location.href = '/services/seller/seller-dashboard.html';
    } else {
        showAuthMessage(data.error || 'Đăng ký Seller thất bại', 'danger');
    }
});