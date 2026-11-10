let __activeRecoveryMethod = 'otp';

function showAuthBanner(msg, type = 'success') {
    const banner = document.getElementById('authAlertBanner');
    if (!banner) return;
    banner.className = `alert alert-${type === 'error' ? 'danger' : type} py-2 small mb-3`;
    banner.textContent = msg;
    banner.classList.remove('d-none');
}

function switchAuthTab(tabKey) {
    ['login', 'register', 'recovery'].forEach(k => {
        const pane = document.getElementById('authPane_' + k);
        const btn = document.getElementById('authTabBtn_' + k);
        if (pane) pane.classList.toggle('d-none', k !== tabKey);
        if (btn) {
            btn.className = k === tabKey
                ? 'btn btn-nvidia fw-bold px-3 py-2'
                : 'btn btn-outline-secondary fw-bold px-3 py-2';
        }
    });
    const titles = {
        'login': '🔑 Đăng Nhập Hệ Thống Nvidia Store',
        'register': '📝 Đăng Ký Tài Khoản & Thiết Lập Bảo Mật',
        'recovery': '🛡️ Đổi / Khôi Phục Mật Khẩu (OTP & Câu Hỏi Bảo Mật)'
    };
    const titleEl = document.getElementById('authHeaderTitle');
    if (titleEl && titles[tabKey]) titleEl.textContent = titles[tabKey];
    document.getElementById('authAlertBanner')?.classList.add('d-none');

    if (tabKey === 'recovery') {
        const loginUser = document.getElementById('loginUsername')?.value.trim();
        const recInp = document.getElementById('recIdentifierInput');
        if (loginUser && recInp) recInp.value = loginUser;
        loadUserSecurityQuestionForRecovery();
    }
}

function togglePasswordVisibility(inputId, btnEl) {
    const inp = document.getElementById(inputId);
    if (!inp) return;
    const isPw = inp.type === 'password';
    inp.type = isPw ? 'text' : 'password';
    if (btnEl) btnEl.textContent = isPw ? '🙈' : '👁️';
}

function evaluatePasswordStrength(pw, barId, textId) {
    const bar = document.getElementById(barId);
    const txt = document.getElementById(textId);
    if (!bar || !txt) return;
    const val = String(pw || '');
    let score = 0;
    if (val.length >= 4) score += 25;
    if (val.length >= 8) score += 25;
    if (/[A-Z]/.test(val) || /[0-9]/.test(val)) score += 25;
    if (/[^A-Za-z0-9]/.test(val) || val.length >= 10) score += 25;

    bar.style.width = score + '%';
    if (score <= 25) {
        bar.className = 'progress-bar bg-danger';
        txt.textContent = 'Độ mạnh mật khẩu: Yếu (Nên thêm chữ số hoặc ký tự)';
    } else if (score <= 50) {
        bar.className = 'progress-bar bg-warning';
        txt.textContent = 'Độ mạnh mật khẩu: Trung bình (Hợp lệ)';
    } else if (score <= 75) {
        bar.className = 'progress-bar bg-info';
        txt.textContent = 'Độ mạnh mật khẩu: Tốt';
    } else {
        bar.className = 'progress-bar bg-success';
        txt.textContent = 'Độ mạnh mật khẩu: Rất mạnh (An toàn cao)';
    }
}

async function quickDemoLogin(username, password) {
    const uInp = document.getElementById('loginUsername');
    const pInp = document.getElementById('loginPassword');
    if (uInp) uInp.value = username;
    if (pInp) pInp.value = password;
    switchAuthTab('login');
    await handleLoginSubmit(null);
}

async function handleLoginSubmit(e) {
    if (e && e.preventDefault) e.preventDefault();
    const username = document.getElementById('loginUsername')?.value.trim() || '';
    const password = document.getElementById('loginPassword')?.value.trim() || '';
    try {
        const res = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        const data = await res.json();
        if (!res.ok) {
            showAuthBanner(data.error || 'Đăng nhập thất bại!', 'error');
            if (typeof notifyToast === 'function') notifyToast(data.error || 'Sai thông tin đăng nhập!', 'warning');
            return;
        }
        const userObj = data.user || {};
        localStorage.setItem('nvidia_user', JSON.stringify(userObj));
        localStorage.setItem('auth_user', JSON.stringify(userObj));
        if (typeof setAuthUser === 'function') setAuthUser(userObj);
        showAuthBanner(data.message || 'Đăng nhập thành công!', 'success');
        if (typeof notifyToast === 'function') notifyToast(data.message || 'Đăng nhập thành công!', 'success');

        const secScore = userObj.security_profile?.completion_score ?? 100;
        setTimeout(() => {
            if (secScore < 75) {
                window.location.href = '/services/settings/settings.html?complete_security=1';
            } else if (userObj.role === 'seller') {
                window.location.href = '/services/seller/seller-dashboard.html';
            } else if (userObj.role === 'admin') {
                window.location.href = '/services/admin_dispute/admin-center.html';
            } else {
                window.location.href = '/services/home/index.html';
            }
        }, 550);
    } catch (err) {
        showAuthBanner('Lỗi kết nối máy chủ khi đăng nhập!', 'error');
    }
}

async function handleRegisterSubmit(e) {
    if (e && e.preventDefault) e.preventDefault();
    const payload = {
        username: document.getElementById('regUsername')?.value.trim() || '',
        full_name: document.getElementById('regFullName')?.value.trim() || '',
        email: document.getElementById('regEmail')?.value.trim() || '',
        phone: document.getElementById('regPhone')?.value.trim() || '',
        password: document.getElementById('regPassword')?.value.trim() || '',
        role: document.getElementById('regRole')?.value || 'buyer',
        security_question: document.getElementById('regSecurityQuestion')?.value || '',
        security_answer: document.getElementById('regSecurityAnswer')?.value.trim() || ''
    };
    try {
        const res = await fetch('/api/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (!res.ok) {
            showAuthBanner(data.error || 'Không thể đăng ký tài khoản!', 'error');
            return;
        }
        const userObj = data.user || {};
        localStorage.setItem('nvidia_user', JSON.stringify(userObj));
        localStorage.setItem('auth_user', JSON.stringify(userObj));
        if (typeof setAuthUser === 'function') setAuthUser(userObj);
        showAuthBanner(data.message || 'Đăng ký thành công!', 'success');
        if (typeof notifyToast === 'function') notifyToast(data.message || 'Đăng ký thành công!', 'success');
        setTimeout(() => {
            window.location.href = '/services/home/index.html';
        }, 700);
    } catch (err) {
        showAuthBanner('Lỗi kết nối máy chủ khi đăng ký!', 'error');
    }
}

function selectRecoveryMethod(methodKey) {
    __activeRecoveryMethod = methodKey;
    ['otp', 'security_question', 'old_password'].forEach(m => {
        const box = document.getElementById('recBox_' + m);
        if (box) box.classList.toggle('d-none', m !== methodKey);
    });
    const bOtp = document.getElementById('recMethodBtn_otp');
    const bQues = document.getElementById('recMethodBtn_question');
    const bOld = document.getElementById('recMethodBtn_oldpw');
    if (bOtp) bOtp.className = methodKey === 'otp' ? 'btn btn-nvidia fw-bold py-2' : 'btn btn-outline-secondary fw-bold py-2';
    if (bQues) bQues.className = methodKey === 'security_question' ? 'btn btn-nvidia fw-bold py-2' : 'btn btn-outline-info fw-bold py-2';
    if (bOld) bOld.className = methodKey === 'old_password' ? 'btn btn-nvidia fw-bold py-2' : 'btn btn-outline-secondary fw-bold py-2';

    if (methodKey === 'security_question') {
        loadUserSecurityQuestionForRecovery();
    }
}

async function requestSendOtpCode() {
    const ident = document.getElementById('recIdentifierInput')?.value.trim() || 'khachhang';
    const banner = document.getElementById('smartOtpDisplayBanner');
    try {
        const res = await fetch('/api/auth/send-otp', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ identifier: ident })
        });
        const data = await res.json();
        if (!res.ok) {
            showAuthBanner(data.error || 'Không thể gửi OTP!', 'error');
            return;
        }
        if (banner) {
            banner.classList.remove('d-none');
            banner.innerHTML = `
                <div class="d-flex justify-content-between align-items-center">
                    <span>📲 <strong>Smart OTP (${data.delivery_channel}):</strong> Mã xác thực của tài khoản <code>${data.username}</code> là:</span>
                    <span class="badge bg-nvidia fs-6 font-monospace">${data.otp_demo_code}</span>
                </div>
            `;
        }
        const otpInp = document.getElementById('recOtpCodeInput');
        if (otpInp && data.otp_demo_code) otpInp.value = data.otp_demo_code;
        if (typeof notifyToast === 'function') notifyToast(data.message, 'success');
    } catch (e) {}
}

async function loadUserSecurityQuestionForRecovery() {
    const ident = document.getElementById('recIdentifierInput')?.value.trim() || 'khachhang';
    const qEl = document.getElementById('recLoadedQuestionText');
    const hintEl = document.getElementById('recQuestionHintText');
    try {
        const res = await fetch('/api/auth/lookup-security-question', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ identifier: ident })
        });
        const data = await res.json();
        if (res.ok) {
            if (qEl) qEl.textContent = data.security_question;
            if (hintEl) hintEl.textContent = data.default_hint || 'Hãy nhập câu trả lời bảo mật bạn đã lưu trong hồ sơ.';
        } else if (qEl) {
            qEl.textContent = data.error || 'Không tìm thấy tài khoản!';
        }
    } catch (e) {}
}

async function submitPasswordResetAction(e) {
    if (e && e.preventDefault) e.preventDefault();
    const ident = document.getElementById('recIdentifierInput')?.value.trim() || '';
    const newPw = document.getElementById('recNewPasswordInput')?.value.trim() || '';
    const confirmPw = document.getElementById('recConfirmPasswordInput')?.value.trim() || '';

    if (newPw !== confirmPw) {
        showAuthBanner('Mật khẩu xác nhận không khớp với mật khẩu mới!', 'error');
        return;
    }

    const payload = {
        identifier: ident,
        method: __activeRecoveryMethod,
        new_password: newPw,
        otp_code: document.getElementById('recOtpCodeInput')?.value.trim() || '',
        security_answer: document.getElementById('recSecurityAnswerInput')?.value.trim() || '',
        old_password: document.getElementById('recOldPasswordInput')?.value.trim() || ''
    };

    try {
        const res = await fetch('/api/auth/reset-password', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (!res.ok) {
            showAuthBanner(data.error || 'Đổi mật khẩu thất bại!', 'error');
            if (typeof notifyToast === 'function') notifyToast(data.error || 'Xác thực không hợp lệ!', 'warning');
            return;
        }
        showAuthBanner(data.message, 'success');
        if (typeof notifyToast === 'function') notifyToast(data.message, 'success');
        if (data.user) {
            localStorage.setItem('nvidia_user', JSON.stringify(data.user));
            localStorage.setItem('auth_user', JSON.stringify(data.user));
        }
        setTimeout(() => {
            document.getElementById('loginUsername').value = ident;
            document.getElementById('loginPassword').value = newPw;
            switchAuthTab('login');
        }, 900);
    } catch (err) {
        showAuthBanner('Lỗi kết nối khi đổi mật khẩu!', 'error');
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const params = new URLSearchParams(window.location.search);
    const tab = params.get('tab') || params.get('mode');
    if (tab === 'register') switchAuthTab('register');
    else if (tab === 'recovery' || tab === 'forgot' || tab === 'reset') switchAuthTab('recovery');
});
