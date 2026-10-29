let newlyRegisteredUser = null;

function saveUserLocalSafe(user) {
    if (!user) return;
    localStorage.setItem('auth_user', JSON.stringify(user));
    localStorage.setItem('user', JSON.stringify(user));
    if (typeof setAuthUser === 'function') {
        setAuthUser(user);
    }
}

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
    if (!loginForm || !regForm) return;
    if (tab === 'login') {
        loginForm.classList.remove('d-none');
        regForm.classList.add('d-none');
        btnLogin?.classList.add('active');
        btnReg?.classList.remove('active');
    } else {
        loginForm.classList.add('d-none');
        regForm.classList.remove('d-none');
        btnLogin?.classList.remove('active');
        btnReg?.classList.add('active');
    }
}

function skipIdentityVerification() {
    document.getElementById('verifyIdentityModal')?.classList.add('d-none');
    window.location.href = getAuthRedirectPath();
}

async function submitIdentityVerificationNow() {
    const codeInput = document.getElementById('demoIdentityInput');
    const errBox = document.getElementById('verifyModalError');
    const btn = document.getElementById('btnConfirmVerifyNow');
    const code = codeInput?.value.trim() || '';
    const u = newlyRegisteredUser || (typeof getAuthUser === 'function' ? getAuthUser() : null);

    if (!code) {
        if (errBox) {
            errBox.textContent = 'Vui lòng nhập mã định danh (VD: CCCD09090)!';
            errBox.classList.remove('d-none');
        }
        return;
    }

    if (btn) btn.disabled = true;
    try {
        const res = await fetch('/api/auth/verify-identity', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: u ? u.id : null,
                identity_code: code
            })
        });
        const data = await res.json();
        if (res.ok) {
            saveUserLocalSafe(data.user);
            document.getElementById('verifyIdentityModal')?.classList.add('d-none');
            showNividaXPopup(data.message, '🎉 Xác Minh Nhận Thưởng Thành Công!', '🎁', () => {
                window.location.href = getAuthRedirectPath();
            });
        } else if (errBox) {
            errBox.textContent = data.error || 'Xác minh thất bại';
            errBox.classList.remove('d-none');
            if (btn) btn.disabled = false;
        }
    } catch (err) {
        if (errBox) {
            errBox.textContent = 'Lỗi kết nối: ' + err.message;
            errBox.classList.remove('d-none');
        }
        if (btn) btn.disabled = false;
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const tabParam = new URLSearchParams(window.location.search).get('tab');
    if (tabParam === 'register') {
        switchAuthTab('register');
    }

    document.getElementById('loginForm')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = document.getElementById('loginEmail')?.value.trim() || '';
        const password = document.getElementById('loginPassword')?.value || '';
        try {
            const res = await fetch('/api/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, password })
            });
            const data = await res.json();
            if (res.ok) {
                saveUserLocalSafe(data.user);
                showAuthMessage(data.message || 'Đăng nhập thành công!', 'success');
                window.location.href = getAuthRedirectPath();
            } else {
                showAuthMessage(data.error || 'Đăng nhập thất bại', 'danger');
            }
        } catch (err) {
            showAuthMessage('Không thể gửi yêu cầu đăng nhập: ' + err.message, 'danger');
        }
    });

    document.getElementById('registerForm')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const payload = {
            full_name: document.getElementById('regFullName')?.value.trim() || '',
            email: document.getElementById('regEmail')?.value.trim() || '',
            password: document.getElementById('regPassword')?.value || '',
            gender: document.getElementById('regGender')?.value || 'other',
            dob: document.getElementById('regDob')?.value || '',
            location: document.getElementById('regLocation')?.value.trim() || '',
            role: 'user'
        };
        try {
            const res = await fetch('/api/auth/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (res.ok) {
                newlyRegisteredUser = data.user;
                saveUserLocalSafe(data.user);
                if (typeof setupHeaderState === 'function') setupHeaderState();
                document.getElementById('verifyIdentityModal')?.classList.remove('d-none');
            } else {
                showAuthMessage(data.error || 'Đăng ký thất bại', 'danger');
            }
        } catch (err) {
            showAuthMessage('Không thể gửi yêu cầu đăng ký: ' + err.message, 'danger');
        }
    });

    document.getElementById('sellerRegForm')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const payload = {
            full_name: document.getElementById('sellerFullName')?.value.trim() || '',
            company_name: document.getElementById('sellerCompany')?.value.trim() || '',
            email: document.getElementById('sellerEmail')?.value.trim() || '',
            password: document.getElementById('sellerPassword')?.value || '',
            location: document.getElementById('sellerLocation')?.value.trim() || '',
            gender: 'other',
            role: 'seller'
        };
        try {
            const res = await fetch('/api/auth/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (res.ok) {
                saveUserLocalSafe(data.user);
                window.location.href = '/services/seller/seller-dashboard.html';
            } else {
                showAuthMessage(data.error || 'Đăng ký Seller thất bại', 'danger');
            }
        } catch (err) {
            showAuthMessage('Không thể gửi yêu cầu đăng ký Seller: ' + err.message, 'danger');
        }
    });
});
