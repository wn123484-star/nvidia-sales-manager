// Bố cục dùng chung, API, điều hướng và thông báo nâng cấp.
export const $ = id => document.getElementById(id);
export const appState = {user: null};
export const icon = name => `<svg class="icon" aria-hidden="true"><use href="#i-${name}"/></svg>`;
const pages = {home: './index.html', login: './login.html', register: './register.html', verify: './register.html#verify', account: './account.html'};
const connectionError = 'Không kết nối được máy chủ tài khoản. Hãy mở server.bat rồi thử lại.';
let cartProducts = new Map();
let cartItems = [];
let cartOwner = null;
let cartLoad = null;
let cartUpdate = Promise.resolve();
let favoriteProducts = new Map();
let favoriteItems = [];
let favoriteOwner = null;
let favoriteLoad = null;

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

export function clearChatbotHistory() {
  const thread = $('chatbot-messages');
  if (!thread) return;
  thread.replaceChildren();
  const welcome = document.createElement('div');
  welcome.className = 'chatbot-message bot';
  const paragraph = document.createElement('p');
  paragraph.textContent = 'Xin chào! Tôi có thể hỗ trợ bạn về sản phẩm, thanh toán, giao hàng, đổi trả hoặc tài khoản.';
  welcome.append(paragraph);
  thread.append(welcome);
}

function showLoginRequired(message = 'Vui lòng đăng nhập') {
  const dialog = $('login-required-dialog');
  const text = $('login-required-message');
  if (!dialog || !text) return;
  if ($('chatbot-dialog')?.open) $('chatbot-dialog').close();
  text.textContent = message;
  dialog.showModal();
}

function addChatbotMessage(role, text) {
  const thread = $('chatbot-messages');
  if (!thread) return;
  const bubble = document.createElement('div');
  bubble.className = `chatbot-message ${role}`;
  const paragraph = document.createElement('p');
  paragraph.textContent = text;
  bubble.append(paragraph);
  thread.append(bubble);
  thread.scrollTop = thread.scrollHeight;
}

function openChatbot() {
  const dialog = $('chatbot-dialog');
  if (!dialog) return;
  if (!appState.user) {
    showLoginRequired('Vui lòng đăng nhập');
    return;
  }
  dialog.showModal();
  const input = $('chatbot-input');
  if (input) requestAnimationFrame(() => input.focus());
}

async function sendChatbotMessage(event) {
  event.preventDefault();
  if (!appState.user) {
    showLoginRequired('Vui lòng đăng nhập');
    return;
  }
  const input = $('chatbot-input');
  if (!input || !input.value.trim()) return;
  const question = input.value.trim();
  addChatbotMessage('user', question);
  input.value = '';
  input.disabled = true;
  try {
    const {message} = await api('chatbot', {message: question});
    addChatbotMessage('bot', message);
  } catch (error) {
    addChatbotMessage('bot', error.message || 'Bot đang gặp sự cố. Vui lòng thử lại sau.');
  } finally {
    input.disabled = false;
    input.focus();
  }
}

function readCart() {
  if (!Array.isArray(cartItems) || cartItems.some(item =>
    !item || typeof item.key !== 'string' || typeof item.name !== 'string'
    || typeof item.price !== 'string' || !Number.isSafeInteger(item.quantity) || item.quantity < 1
  )) {
    throw new Error('Dữ liệu giỏ hàng không hợp lệ. Vui lòng tải lại trang rồi thử lại.');
  }
  return cartItems;
}

function renderCart() {
  const cart = readCart();
  const count = cart.reduce((total, item) => total + item.quantity, 0);
  document.querySelectorAll('.cart-count').forEach(badge => badge.textContent = count);
  document.querySelectorAll('.cart-trigger').forEach(button => {
    button.setAttribute('aria-label', `Giỏ hàng, ${count} sản phẩm`);
  });

  const list = $('cart-items');
  if (!list) return;
  list.replaceChildren();
  let totalPrice = 0;
  for (const item of cart) {
    const product = cartProducts.get(item.key) || item;
    const row = document.createElement('div');
    row.className = 'cart-item';
    const details = document.createElement('div');
    const name = document.createElement('strong');
    name.textContent = product.name;
    const price = document.createElement('p');
    price.textContent = `${product.price} đ × ${item.quantity}`;
    details.append(name, price);
    const remove = document.createElement('button');
    remove.type = 'button';
    remove.className = 'cart-remove';
    remove.dataset.removeCart = item.key;
    remove.textContent = 'Xóa';
    remove.setAttribute('aria-label', `Xóa ${product.name} khỏi giỏ hàng`);
    row.append(details, remove);
    list.append(row);
    totalPrice += Number(product.price.replace(/\D/g, '')) * item.quantity;
  }
  if (cart.length === 0) {
    const empty = document.createElement('p');
    empty.className = 'cart-empty';
    empty.textContent = 'Giỏ hàng của bạn đang trống.';
    list.append(empty);
  }
  $('cart-total').textContent = `Tổng cộng: ${new Intl.NumberFormat('vi-VN').format(totalPrice)} đ`;
}

async function submitCheckout(event) {
  event.preventDefault();
  const result = $('checkout-result');
  const submit = $('checkout-submit');
  result.hidden = false;
  result.className = '';
  result.replaceChildren();
  submit.disabled = true;
  try {
    const method = new FormData($('checkout-form')).get('method');
    const {order} = await api('checkout', {method});
    cartItems = [];
    cartOwner = appState.user?.email || cartOwner;
    if (appState.user) appState.user.balance = order.balance;
    renderCart();
    const message = document.createElement('p');
    const amount = new Intl.NumberFormat('vi-VN').format(order.total);
    if (order.status === 'paid') {
      message.textContent = `Thanh toán thành công. Đơn #${order.order_id}, ${amount} đ. Số dư ví còn ${new Intl.NumberFormat('vi-VN').format(order.balance)} đ.`;
    } else if (order.status === 'pending_cod') {
      message.textContent = `Đã tạo đơn #${order.order_id}, ${amount} đ. Bạn thanh toán khi nhận hàng.`;
    } else {
      message.textContent = `Đã tạo đơn #${order.order_id}, ${amount} đ. Đơn đang chờ thanh toán chuyển khoản.`;
    }
    result.append(message);
    if (order.payment) {
      const details = document.createElement('p');
      details.textContent = `${order.payment.bank_name || order.payment.bank_id} · ${order.payment.account} · Nội dung: ${order.payment.transfer_note}`;
      result.append(details);
      if (method === 'qr') {
        const image = document.createElement('img');
        image.src = order.payment.qr_url;
        image.alt = `Mã QR thanh toán ${amount} đồng`;
        result.append(image);
      }
    } else if (method === 'qr' || method === 'bank_transfer') {
      const note = document.createElement('p');
      note.textContent = 'Chưa cấu hình tài khoản ngân hàng. Đơn sẽ chờ thanh toán; vui lòng liên hệ quản trị viên.';
      result.append(note);
    }
  } catch (error) {
    result.className = 'error';
    const text = document.createElement('p');
    text.textContent = error.message;
    result.append(text);
    if (error.message.includes('nạp thêm')) {
      const link = document.createElement('a');
      link.href = './account.html';
      link.textContent = 'Mở tài khoản để xem cách nạp ví';
      result.append(link);
    }
  } finally {
    submit.disabled = false;
  }
}

export function initializeCart(products) {
  cartProducts = new Map(products.map(product => [product.key, product]));
  try {
    renderCart();
  } catch (error) {
    message(error.message, true);
  }
}

export async function loadCart(user) {
  if (!user) {
    cartOwner = null;
    cartLoad = null;
    cartItems = [];
    renderCart();
    return;
  }
  if (cartOwner === user.email) return;
  if (cartLoad?.owner === user.email) return cartLoad.promise;
  cartItems = [];
  renderCart();
  const promise = api('cart').then(({cart}) => {
    cartItems = cart;
    cartOwner = user.email;
    renderCart();
  });
  cartLoad = {owner: user.email, promise};
  try {
    await promise;
  } finally {
    if (cartLoad?.promise === promise) cartLoad = null;
  }
}

export async function saveCart() {
  if (!appState.user) throw new Error('Vui lòng đăng nhập để lưu giỏ hàng.');
  await cartUpdate;
  await api('cart', {cart: readCart()});
}

function updateCart(update) {
  const operation = cartUpdate.then(async () => {
    const cart = update(readCart());
    await api('cart', {cart});
    cartItems = cart;
    renderCart();
    return cart;
  });
  cartUpdate = operation.catch(() => {});
  return operation;
}

async function addToCart(key) {
  const product = cartProducts.get(key);
  if (!product) throw new Error('Không tìm thấy sản phẩm để thêm vào giỏ hàng.');
  const cart = await updateCart(items => {
    const updated = items.map(item => ({...item}));
    const item = updated.find(entry => entry.key === key);
    if (item) item.quantity += 1;
    else updated.push({key, name: product.name, price: product.price, quantity: 1});
    return updated;
  });
  const quantity = cart.find(entry => entry.key === key).quantity;
  $('cart-added-message').textContent = `Đã thêm ${product.name} vào giỏ hàng. Số lượng: ${quantity}.`;
  $('cart-added-dialog').showModal();
}

async function removeFromCart(key) {
  await updateCart(items => items.filter(item => item.key !== key));
}

function renderFavoriteButtons() {
  const keys = new Set(favoriteItems.map(item => item.key));
  document.querySelectorAll('[data-favorite]').forEach(button => {
    const product = favoriteProducts.get(button.dataset.favorite);
    const isFavorite = keys.has(button.dataset.favorite);
    button.classList.toggle('is-favorite', isFavorite);
    button.setAttribute('aria-pressed', String(isFavorite));
    if (product) button.setAttribute('aria-label', `${isFavorite ? 'Xóa' : 'Thêm'} ${product.name} ${isFavorite ? 'khỏi' : 'vào'} mục yêu thích`);
  });
}

function renderFavorites() {
  const list = $('favorite-items');
  if (!list) return;
  list.replaceChildren();
  for (const product of favoriteItems) {
    const row = document.createElement('div');
    row.className = 'favorite-item';
    const details = document.createElement('div');
    const link = document.createElement('a');
    link.href = `./product-detail.html?id=${encodeURIComponent(product.key)}`;
    link.textContent = product.name;
    const price = document.createElement('p');
    price.textContent = `${product.price} đ`;
    details.append(link, price);
    const remove = document.createElement('button');
    remove.type = 'button';
    remove.className = 'favorite-remove';
    remove.dataset.removeFavorite = product.key;
    remove.textContent = 'Xóa';
    remove.setAttribute('aria-label', `Xóa ${product.name} khỏi mục yêu thích`);
    row.append(details, remove);
    list.append(row);
  }
  if (favoriteItems.length === 0) {
    const empty = document.createElement('p');
    empty.className = 'cart-empty';
    empty.textContent = 'Bạn chưa có sản phẩm yêu thích.';
    list.append(empty);
  }
}

export function initializeFavorites(products) {
  favoriteProducts = new Map(products.map(product => [product.key, product]));
  renderFavoriteButtons();
}

export function refreshFavoriteButtons() {
  renderFavoriteButtons();
}

export async function loadFavorites(user) {
  if (!user) {
    favoriteOwner = null;
    favoriteLoad = null;
    favoriteItems = [];
    renderFavoriteButtons();
    renderFavorites();
    return;
  }
  if (favoriteOwner === user.email) return;
  if (favoriteLoad?.owner === user.email) return favoriteLoad.promise;
  const promise = api('favorites').then(({favorites}) => {
    favoriteItems = favorites;
    favoriteOwner = user.email;
    renderFavoriteButtons();
    renderFavorites();
  });
  favoriteLoad = {owner: user.email, promise};
  try {
    await promise;
  } finally {
    if (favoriteLoad?.promise === promise) favoriteLoad = null;
  }
}

async function updateFavorites(items) {
  if (!appState.user) throw new Error('Vui lòng đăng nhập.');
  await api('favorites', {favorites: items});
  favoriteItems = items;
  favoriteOwner = appState.user.email;
  renderFavoriteButtons();
  renderFavorites();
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
  const menuDialog = $('menu-dialog');
  const menuTrigger = document.querySelector('.menu-trigger');
  menuTrigger.removeAttribute('data-upgrade');
  menuTrigger.setAttribute('aria-controls', 'menu-dialog');
  menuTrigger.setAttribute('aria-expanded', 'false');
  menuTrigger.addEventListener('click', () => {
    if (!menuDialog.open) {
      menuDialog.showModal();
      menuTrigger.setAttribute('aria-expanded', 'true');
    }
  });
  $('close-menu').addEventListener('click', () => menuDialog.close());
  menuDialog.addEventListener('close', () => menuTrigger.setAttribute('aria-expanded', 'false'));
  menuDialog.addEventListener('click', event => {
    if (event.target === menuDialog) menuDialog.close();
  });
  menuDialog.addEventListener('cancel', () => menuTrigger.setAttribute('aria-expanded', 'false'));
  document.addEventListener('click', async event => {
    const menuAction = event.target.closest('[data-menu-action]');
    if (menuAction) {
      menuDialog.close();
      const trigger = document.querySelector(menuAction.dataset.menuAction === 'cart' ? '.cart-trigger' : '.favorite-trigger');
      trigger?.click();
      return;
    }
    const favoriteButton = event.target.closest('[data-favorite]');
    if (favoriteButton) {
      try {
        const {user} = await api('me');
        appState.user = user;
        if (!user) {
          showLoginRequired('Vui lòng đăng nhập');
          return;
        }
        if (favoriteOwner !== user.email) await loadFavorites(user);
        const product = favoriteProducts.get(favoriteButton.dataset.favorite);
        if (!product) throw new Error('Không tìm thấy sản phẩm để lưu yêu thích.');
        const alreadyFavorite = favoriteItems.some(item => item.key === product.key);
        const updated = alreadyFavorite
          ? favoriteItems.filter(item => item.key !== product.key)
          : [...favoriteItems, {key:product.key, name:product.name, price:product.price}];
        await updateFavorites(updated);
        message(alreadyFavorite ? 'Đã xóa khỏi mục yêu thích.' : 'Đã thêm vào mục yêu thích.');
      } catch (error) {
        message(error.message, true);
      }
      return;
    }
    const removeFavorite = event.target.closest('[data-remove-favorite]');
    if (removeFavorite) {
      try {
        await updateFavorites(favoriteItems.filter(item => item.key !== removeFavorite.dataset.removeFavorite));
      } catch (error) {
        message(error.message, true);
      }
      return;
    }
    const addButton = event.target.closest('[data-add-to-cart]');
    if (addButton) {
      try {
        const {user} = await api('me');
        appState.user = user;
        if (!user) {
          $('login-required-dialog').showModal();
          return;
        }
        if (cartOwner !== user.email) await loadCart(user);
        await addToCart(addButton.dataset.addToCart);
      } catch (error) {
        message(error.message, true);
      }
      return;
    }
    const removeButton = event.target.closest('[data-remove-cart]');
    if (removeButton) {
      try {
        removeFromCart(removeButton.dataset.removeCart);
      } catch (error) {
        message(error.message, true);
      }
      return;
    }
    if (event.target.closest('.cart-trigger')) {
      try {
        const {user} = await api('me');
        appState.user = user;
        $('checkout-wallet-balance').textContent = user
          ? `Số dư ví: ${new Intl.NumberFormat('vi-VN').format(user.balance)} đ`
          : 'Đăng nhập để xem số dư và thanh toán.';
        renderCart();
        $('cart-dialog').showModal();
      } catch (error) {
        message(error.message, true);
      }
      return;
    }
    if (event.target.closest('.favorite-trigger')) {
      try {
        const {user} = await api('me');
        appState.user = user;
        if (!user) {
          showLoginRequired('Vui lòng đăng nhập');
          return;
        }
        await loadFavorites(user);
        $('favorites-dialog').showModal();
      } catch (error) {
        message(error.message, true);
      }
      return;
    }
    if (event.target.closest('.chat-button')) {
      openChatbot();
      return;
    }
    const trigger = event.target.closest('[data-upgrade]');
    if (trigger) openUpgrade(trigger.dataset.upgrade);
  });
  try {
    renderCart();
  } catch (error) {
    message(error.message, true);
  }
  $('search-form').onsubmit = event => {
    event.preventDefault();
    openUpgrade('Tìm kiếm sản phẩm');
  };
  for (const id of ['close-upgrade', 'confirm-upgrade']) $(id).onclick = () => $('upgrade-dialog').close();
  $('close-chatbot').onclick = () => $('chatbot-dialog').close();
  $('close-login-required').onclick = () => $('login-required-dialog').close();
  $('close-cart-added').onclick = () => $('cart-added-dialog').close();
  $('close-cart').onclick = () => $('cart-dialog').close();
  $('close-favorites').onclick = () => $('favorites-dialog').close();
  $('continue-shopping').onclick = () => $('cart-dialog').close();
  $('checkout-form').onsubmit = submitCheckout;
  $('chatbot-form').onsubmit = sendChatbotMessage;
  $('upgrade-dialog').addEventListener('click', event => {
    const dialog = $('upgrade-dialog');
    const rect = dialog.getBoundingClientRect();
    const outside = event.clientX < rect.left || event.clientX > rect.right
      || event.clientY < rect.top || event.clientY > rect.bottom;
    if (event.target === dialog && outside) dialog.close();
  });
  $('login-required-dialog').addEventListener('click', event => {
    const dialog = $('login-required-dialog');
    const rect = dialog.getBoundingClientRect();
    const outside = event.clientX < rect.left || event.clientX > rect.right
      || event.clientY < rect.top || event.clientY > rect.bottom;
    if (event.target === dialog && outside) dialog.close();
  });
  $('cart-dialog').addEventListener('click', event => {
    const dialog = $('cart-dialog');
    const rect = dialog.getBoundingClientRect();
    const outside = event.clientX < rect.left || event.clientX > rect.right
      || event.clientY < rect.top || event.clientY > rect.bottom;
    if (event.target === dialog && outside) dialog.close();
  });
  $('favorites-dialog').addEventListener('click', event => {
    const dialog = $('favorites-dialog');
    const rect = dialog.getBoundingClientRect();
    const outside = event.clientX < rect.left || event.clientX > rect.right
      || event.clientY < rect.top || event.clientY > rect.bottom;
    if (event.target === dialog && outside) dialog.close();
  });
  $('cart-added-dialog').addEventListener('click', event => {
    const dialog = $('cart-added-dialog');
    const rect = dialog.getBoundingClientRect();
    const outside = event.clientX < rect.left || event.clientX > rect.right
      || event.clientY < rect.top || event.clientY > rect.bottom;
    if (event.target === dialog && outside) dialog.close();
  });
  $('chatbot-dialog').addEventListener('click', event => {
    const dialog = $('chatbot-dialog');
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
