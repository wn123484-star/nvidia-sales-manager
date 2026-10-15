// Đăng ký, xác minh Gmail, đăng nhập, đăng xuất và hiển thị phiên tài khoản.
import {$, appState, layoutReady, message, flashMessage, api, busy, show, loadCart, loadFavorites, saveCart, clearChatbotHistory} from './main.js';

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
    const isPassword = ['login-password', 'register-password', 'confirm', 'forgot-reset-password', 'forgot-reset-confirm'].includes(input.id);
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
  if (mode === 'reset') {
    const password = $('forgot-reset-password');
    const valid = validNewPassword(password.value);
    password.setCustomValidity(valid ? '' : passwordRequirement);
    if (!valid) return validationError(password, passwordRequirement);
    if (password.value !== $('forgot-reset-confirm').value) {
      return validationError($('forgot-reset-confirm'), 'Hai mật khẩu không trùng khớp.');
    }
    if (!/^\d{6}$/.test($('forgot-code').value.trim())) {
      return validationError($('forgot-code'), 'Mã xác minh phải gồm 6 chữ số.');
    }
  }
  // Vẫn kiểm tra định dạng Gmail, username, độ dài và mã xác minh của HTML.
  return form.reportValidity();
}

function hidePasswords() {
  for (const id of ['login-password', 'register-password', 'confirm', 'forgot-reset-password', 'forgot-reset-confirm']) {
    if ($(id)) $(id).type = 'password';
  }
  for (const id of ['login-show-password', 'register-show-password', 'forgot-reset-show-password']) {
    if ($(id)) $(id).checked = false;
  }
}

function fillText(id, value) {
  if ($(id)) $(id).textContent = value;
}

let adminKey = '';
let adminUsers = [];

function formatMoney(amount) {
  return `${new Intl.NumberFormat('vi-VN').format(amount)} đ`;
}

function renderOrders(orders) {
  const list = $('account-orders');
  list.replaceChildren();
  if (!orders.length) {
    const empty = document.createElement('p');
    empty.textContent = 'Bạn chưa có đơn hàng.';
    list.append(empty);
    return;
  }
  const methods = {wallet: 'Ví', bank_transfer: 'Chuyển khoản', qr: 'QR', cod: 'Khi nhận hàng'};
  const statuses = {paid: 'Đã thanh toán', pending_transfer: 'Chờ thanh toán', pending_cod: 'Chờ giao hàng'};
  for (const order of orders) {
    const row = document.createElement('article');
    row.className = 'account-order';
    const title = document.createElement('strong');
    title.textContent = `Đơn #${order.id} · ${formatMoney(order.total)}`;
    const details = document.createElement('p');
    details.textContent = `${methods[order.payment_method] || order.payment_method} · ${statuses[order.status] || order.status} · ${new Date(order.created_at * 1000).toLocaleString('vi-VN')}`;
    row.append(title, details);
    list.append(row);
  }
}

function renderAdminUsers() {
  const select = $('admin-user');
  const selected = select.value;
  select.replaceChildren();
  for (const user of adminUsers) {
    const option = document.createElement('option');
    option.value = user.email;
    option.textContent = `${user.username || user.name} · ${user.email}`;
    select.append(option);
  }
  if (adminUsers.some(user => user.email === selected)) select.value = selected;
  const current = adminUsers.find(user => user.email === select.value);
  $('admin-user-balance').textContent = current ? `Số dư: ${formatMoney(current.balance)}` : '';
}

async function loadAdminUsers() {
  const {users} = await api('admin/users', {admin_key: adminKey});
  adminUsers = users;
  $('admin-tools').hidden = false;
  renderAdminUsers();
}

async function refresh() {
  const {user} = await api('me');
  appState.user = user;
  await loadCart(user);
  await loadFavorites(user);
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
    fillText('account-balance', formatMoney(user.balance));
    $('account-username').hidden = !user.username;
    fillText('account-username', user.username ? `Username: ${user.username}` : '');
    const {orders} = await api('orders');
    renderOrders(orders);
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
  $('forgot-reset-show-password')?.addEventListener('change', event => {
    for (const id of ['forgot-reset-password', 'forgot-reset-confirm']) $(id).type = event.target.checked ? 'text' : 'password';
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
  const showForgotPasswordFlow = (step) => {
    const loginForm = $('login-form');
    const forgotForm = $('forgot-password-form');
    const resetForm = $('forgot-reset-form');
    const forms = [loginForm, forgotForm, resetForm].filter(Boolean);
    forms.forEach(form => form.hidden = true);
    if (step === 'login') loginForm.hidden = false;
    if (step === 'request') forgotForm.hidden = false;
    if (step === 'reset') resetForm.hidden = false;
    message('');
  };
  $('forgot-password')?.addEventListener('click', () => {
    const email = $('login-identifier')?.value.trim() || '';
    if (email) $('forgot-email').value = email;
    showForgotPasswordFlow('request');
  });
  $('back-to-login-from-forgot')?.addEventListener('click', () => showForgotPasswordFlow('login'));
  $('back-to-login-from-reset')?.addEventListener('click', () => showForgotPasswordFlow('login'));
  $('forgot-password-form')?.addEventListener('submit', event => {
    event.preventDefault();
    message('');
    const form = event.currentTarget;
    form.noValidate = true;
    if (!form.reportValidity()) return;
    busy(async () => {
      const email = $('forgot-email').value.trim();
      const result = await api('forgot-password', {email});
      $('forgot-reset-email').value = email;
      showForgotPasswordFlow('reset');
      message(result.message);
    });
  });
  $('forgot-reset-form')?.addEventListener('submit', event => {
    event.preventDefault();
    message('');
    const form = event.currentTarget;
    form.noValidate = true;
    if (!validateAuthForm(form, 'reset')) return;
    busy(async () => {
      const email = $('forgot-reset-email').value.trim();
      const result = await api('reset-password', {
        email,
        code: $('forgot-code').value.trim(),
        password: $('forgot-reset-password').value,
      });
      form.reset();
      hidePasswords();
      showForgotPasswordFlow('login');
      flashMessage(result.message);
      window.alert(result.message);
      show('login');
    });
  });
  $('resend-reset-code')?.addEventListener('click', () => busy(async () => {
    const email = $('forgot-reset-email').value.trim();
    if (!email) return validationError($('forgot-reset-email'), 'Vui lòng nhập Gmail trước khi gửi lại mã.');
    const result = await api('forgot-password', {email});
    message(result.message);
  }));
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
  if ($('admin-login-form')) $('admin-login-form').onsubmit = async event => {
    event.preventDefault();
    const status = $('admin-message');
    status.textContent = '';
    adminKey = $('admin-key').value;
    try {
      await loadAdminUsers();
      status.textContent = 'Đã tải danh sách tài khoản.';
    } catch (error) {
      adminKey = '';
      status.textContent = error.message;
    }
  };
  if ($('admin-user')) $('admin-user').onchange = renderAdminUsers;
  if ($('admin-adjust-form')) $('admin-adjust-form').onsubmit = async event => {
    event.preventDefault();
    const status = $('admin-message');
    const amount = Number($('admin-amount').value);
    const adjustment = $('admin-operation').value === 'subtract' ? -amount : amount;
    try {
      const result = await api('admin/adjust', {
        admin_key: adminKey,
        identifier: $('admin-user').value,
        amount: adjustment,
        reason: $('admin-reason').value.trim(),
      });
      await loadAdminUsers();
      $('admin-user-balance').textContent = `Số dư: ${formatMoney(result.balance)}`;
      $('admin-adjust-form').reset();
      status.textContent = result.message;
    } catch (error) {
      status.textContent = error.message;
    }
  };
  if ($('admin-panel')) $('admin-panel').addEventListener('toggle', () => {
    if (!$('admin-panel').open) {
      adminKey = '';
      $('admin-key').value = '';
      $('admin-tools').hidden = true;
      adminUsers = [];
    }
  });
  if ($('logout')) $('logout').onclick = () => busy(async () => {
    await saveCart();
    await api('logout', {});
    appState.user = null;
    clearChatbotHistory();
    flashMessage('Đã đăng xuất.');
    show('home');
  });
  return refresh().catch(error => {
    if ($('account-loading')) $('account-loading').hidden = true;
    message(error.message || 'Không kết nối được máy chủ. Hãy tải lại trang.', true);
  });
}

layoutReady.then(initAuth).catch(() => {});
