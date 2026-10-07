// Đăng ký, xác minh Gmail, đăng nhập, đăng xuất và hiển thị phiên tài khoản.
import {$, appState, layoutReady, message, flashMessage, api, busy, show} from './main.js';

const passwordRequirement = 'Mật khẩu cần 8–128 ký tự, có chữ hoa, chữ thường, số và ký tự đặc biệt (ví dụ: !, @, #).';
const passwordSpecialCharacters = "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~";

function validNewPassword(value) {
  return value.length >= 8 && value.length <= 128
    && /[A-Z]/.test(value) && /[a-z]/.test(value) && /[0-9]/.test(value)
    && Array.from(value).some(character => passwordSpecialCharacters.includes(character));
}

function validationError(input, text) {
  message(text, true);
  window.alert(text);
  input.focus();
  return false;
}

function validateAuthForm(form, mode) {
  for (const input of form.querySelectorAll('input[required]')) {
    const isPassword = ['login-password', 'register-password', 'confirm'].includes(input.id);
    const empty = isPassword ? input.value === '' : input.value.trim() === '';
    if (empty) {
      const label = input.labels[0]?.textContent.trim() || 'Thông tin';
      return validationError(input, `Vui lòng điền trường “${label}”.`);
    }
  }
  if (mode === 'register') {
    const password = $('register-password');
    const valid = validNewPassword(password.value);
    password.setCustomValidity(valid ? '' : passwordRequirement);
    if (!valid) return validationError(password, passwordRequirement);
    if (password.value !== $('confirm').value) {
      return validationError($('confirm'), 'Hai mật khẩu không trùng khớp.');
    }
  }
  // Vẫn kiểm tra định dạng Gmail, username, độ dài và mã xác minh của HTML.
  return form.reportValidity();
}

function hidePasswords() {
  for (const id of ['login-password', 'register-password', 'confirm']) {
    if ($(id)) $(id).type = 'password';
  }
  for (const id of ['login-show-password', 'register-show-password']) {
    if ($(id)) $(id).checked = false;
  }
}

function fillText(id, value) {
  if ($(id)) $(id).textContent = value;
}

async function refresh() {
  const {user} = await api('me');
  appState.user = user;
  $('guest-actions').hidden = !!user;
  $('member-actions').hidden = !user;
  fillText('header-user-label', user ? (user.username || user.name) : '');
  fillText('home-description', user ? 'Đã đăng nhập' : 'Bạn chưa đăng nhập.');
  if ($('home-user-fields')) $('home-user-fields').hidden = !user;
  if ($('home-account-link')) {
    $('home-account-link').textContent = user ? 'Xem tài khoản' : 'Đăng nhập';
    $('home-account-link').href = user ? './account.html' : './login.html';
  }
  fillText('home-fullname', user?.name || '');
  fillText('home-username', user ? (user.username || 'Chưa có username') : '');
  fillText('home-email', user?.email || '');
  if (document.body.dataset.page === 'account') {
    $('account-loading').hidden = true;
    if (!user) {
      flashMessage('Vui lòng đăng nhập để xem tài khoản.');
      location.replace('./login.html');
      return;
    }
    fillText('welcome', user.name);
    fillText('account-email', user.email);
    $('account-username').hidden = !user.username;
    fillText('account-username', user.username ? `Username: ${user.username}` : '');
    $('account').hidden = false;
  } else if (user && ['login', 'register'].includes(document.body.dataset.page)) {
    location.replace('./account.html');
  }
}

function initAuth() {
  const registerPassword = $('register-password');
  registerPassword?.addEventListener('input', () => {
    registerPassword.setCustomValidity(registerPassword.value && !validNewPassword(registerPassword.value) ? passwordRequirement : '');
  });
  $('login-show-password')?.addEventListener('change', event => {
    $('login-password').type = event.target.checked ? 'text' : 'password';
  });
  $('register-show-password')?.addEventListener('change', event => {
    for (const id of ['register-password', 'confirm']) $(id).type = event.target.checked ? 'text' : 'password';
  });
  document.addEventListener('nvidia:viewchange', hidePasswords);
  window.addEventListener('pageshow', hidePasswords);
  hidePasswords();
  if ($('verify-email')) $('verify-email').value = sessionStorage.getItem('nvidia:verification-email') || '';
  if ($('login-identifier')) {
    $('login-identifier').value = sessionStorage.getItem('nvidia:login-identifier') || '';
    sessionStorage.removeItem('nvidia:login-identifier');
  }
  if ($('open-verify')) $('open-verify').onclick = () => {
    const identifier = $('login-identifier').value;
    if (identifier.includes('@')) sessionStorage.setItem('nvidia:verification-email', identifier);
  };
  for (const mode of ['login', 'register', 'verify']) {
    const form = $(`${mode}-form`);
    if (!form) continue;
    // Chỉ tắt kiểm tra tự động khi JS đã sẵn sàng; kiểm tra thủ công bên dưới.
    form.noValidate = true;
    form.onsubmit = event => {
      event.preventDefault();
      message('');
      if (!validateAuthForm(form, mode)) return;
      busy(async () => {
        const data = Object.fromEntries(new FormData(form));
        const result = await api(mode, data);
        form.reset();
        hidePasswords();
        if (mode === 'register') {
          sessionStorage.setItem('nvidia:verification-email', data.email);
          $('verify-email').value = data.email;
          show('verify');
          message(result.message);
        } else {
          if (mode === 'verify') {
            sessionStorage.removeItem('nvidia:verification-email');
            sessionStorage.setItem('nvidia:login-identifier', data.email);
          }
          if (mode === 'login') window.alert(result.message);
          flashMessage(result.message);
          show(mode === 'login' ? 'home' : 'login');
        }
      });
    };
  }
  if ($('resend')) $('resend').onclick = () => busy(async () => {
    message((await api('resend', {email: $('verify-email').value})).message);
  });
  if ($('logout')) $('logout').onclick = () => busy(async () => {
    await api('logout', {});
    appState.user = null;
    flashMessage('Đã đăng xuất.');
    show('home');
  });
  return refresh().catch(error => {
    if ($('account-loading')) $('account-loading').hidden = true;
    message(error.message || 'Không kết nối được máy chủ. Hãy tải lại trang.', true);
  });
}

layoutReady.then(initAuth).catch(() => {});
