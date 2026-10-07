// Bố cục dùng chung, API, điều hướng và thông báo nâng cấp.
export const $ = id => document.getElementById(id);
export const appState = {user: null};
export const icon = name => `<svg class="icon" aria-hidden="true"><use href="#i-${name}"/></svg>`;
const pages = {home: './index.html', login: './login.html', register: './register.html', verify: './register.html#verify', account: './account.html'};
const connectionError = 'Không kết nối được máy chủ tài khoản. Hãy mở server.bat rồi thử lại.';

export function message(text, error = false) {
  $('message').textContent = text;
  $('message').className = error ? 'error' : 'success';
}

export async function api(path, data) {
  const options = data === undefined
    ? {cache: 'no-store'}
    : {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)};
  let response, result;
  try {
    response = await fetch(`/api/${path}`, options);
  } catch {
    throw new Error(connectionError);
  }
  try {
    result = await response.json();
  } catch {
    // Live Server có thể trả HTML khi proxy không kết nối được với Python.
    throw new Error(connectionError);
  }
  if (!response.ok) throw new Error(result.error || 'Không thể thực hiện yêu cầu.');
  return result;
}

export async function busy(action) {
  const buttons = [...document.querySelectorAll('button')];
  buttons.forEach(button => button.disabled = true);
  try {
    await action();
  } catch (error) {
    message(error.message, true);
  } finally {
    buttons.forEach(button => button.disabled = false);
  }
}

export function flashMessage(text) {
  sessionStorage.setItem('nvidia:notice', text);
}

export function show(mode) {
  if (!(mode in pages)) mode = 'home';
  if (document.body.dataset.page === 'register' && ['register', 'verify'].includes(mode)) {
    history.pushState(null, '', mode === 'verify' ? '#verify' : location.pathname);
    updateVerificationView();
    message('');
    return;
  }
  location.assign(pages[mode]);
}

function updateVerificationView() {
  if (document.body.dataset.page !== 'register') return;
  const verifying = location.hash === '#verify';
  $('register-form').hidden = verifying;
  $('verify-form').hidden = !verifying;
  $('register-tab').classList.toggle('selected', !verifying);
  document.dispatchEvent(new Event('nvidia:viewchange'));
}

export function openUpgrade(feature) {
  $('upgrade-feature').textContent = feature;
  const user = appState.user;
  const showAccount = feature === 'Tài khoản' && !!user;
  $('upgrade-account').hidden = !showAccount;
  $('upgrade-name').textContent = showAccount ? user.name : '';
  $('upgrade-username').textContent = showAccount ? (user.username || 'Chưa có username') : '';
  $('upgrade-email').textContent = showAccount ? user.email : '';
  if (!$('upgrade-dialog').open) $('upgrade-dialog').showModal();
}

export async function loadComponents() {
  const parts = await Promise.all(['header', 'footer'].map(async name => {
    const url = new URL(`../components/${name}.html`, import.meta.url);
    const response = await fetch(url, {cache: 'no-store'});
    if (!response.ok) throw new Error('Không tải được bố cục trang. Hãy tải lại trang.');
    return {name, html: await response.text()};
  }));
  for (const {name, html} of parts) {
    const component = new DOMParser().parseFromString(html, 'text/html');
    // Component chỉ chứa bố cục; bỏ script tự reload do Live Server chèn vào.
    component.querySelectorAll('script').forEach(script => script.remove());
    $(`site-${name}`).innerHTML = component.body.innerHTML;
  }
}

function handleLegacyLink() {
  if (document.body.dataset.page !== 'home') return;
  const mode = location.hash.slice(1);
  if (['login', 'register', 'verify', 'account'].includes(mode)) location.replace(pages[mode]);
}

function initSharedEvents() {
  if (document.body.dataset.page !== 'home') document.querySelector('.category-nav .active')?.classList.remove('active');
  document.addEventListener('click', event => {
    const trigger = event.target.closest('[data-upgrade]');
    if (trigger) openUpgrade(trigger.dataset.upgrade);
  });
  $('search-form').onsubmit = event => {
    event.preventDefault();
    openUpgrade('Tìm kiếm sản phẩm');
  };
  for (const id of ['close-upgrade', 'confirm-upgrade']) $(id).onclick = () => $('upgrade-dialog').close();
  $('upgrade-dialog').addEventListener('click', event => {
    const dialog = $('upgrade-dialog');
    const rect = dialog.getBoundingClientRect();
    const outside = event.clientX < rect.left || event.clientX > rect.right
      || event.clientY < rect.top || event.clientY > rect.bottom;
    if (event.target === dialog && outside) dialog.close();
  });
  $('back-to-top').onclick = () => window.scrollTo({top: 0});
  window.addEventListener('hashchange', () => {
    handleLegacyLink();
    updateVerificationView();
  });
  window.addEventListener('popstate', updateVerificationView);
  updateVerificationView();
  const notice = sessionStorage.getItem('nvidia:notice');
  sessionStorage.removeItem('nvidia:notice');
  if (notice) message(notice);
  for (const id of ['site-header', 'main-content', 'site-footer']) $(id).inert = false;
  handleLegacyLink();
}

export const layoutReady = loadComponents().then(initSharedEvents);
layoutReady.catch(error => message(error.message || 'Không tải được bố cục trang. Hãy tải lại trang.', true));
