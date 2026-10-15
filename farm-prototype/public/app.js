'use strict';
const $ = id => document.getElementById(id);
const money = n => new Intl.NumberFormat('vi-VN').format(n) + ' đ';
const coins = n => new Intl.NumberFormat('vi-VN').format(n) + ' xu';
const kinds = { coin: 'Hạt xu', money: 'Hạt tiền', voucher: 'Hạt voucher' };
const stages = ['Hạt giống / mầm', 'Cây non', 'Trưởng thành'];
let state, selected = 0, shopKind = 'coin', storageTab = 'seeds', busy = false;
let signature = '', receivedAt = 0, toastTimer, svgId = 0, modalVersion = 0;

function esc(value) {
  return String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
function date(at) { return new Date(at * 1000).toLocaleString('vi-VN', {timeZone: 'Asia/Ho_Chi_Minh', hour:'2-digit', minute:'2-digit', day:'2-digit', month:'2-digit'}); }
function crop(id) { return state.catalog.find(c => c.id === id); }
function toast(text, error = false) {
  $('toast').textContent = text; $('toast').className = 'toast' + (error ? ' error' : ''); $('toast').hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => $('toast').hidden = true, 4800);
}
function modal(title, html) {
  modalVersion++; $('modal-title').textContent = title; $('modal-body').innerHTML = html;
  if (!$('modal').open) $('modal').showModal();
}
function closeModal() { modalVersion++; $('modal').close(); }

async function fetchState() {
  if (busy) return;
  try {
    const response = await fetch('/api/state', {cache:'no-store'});
    if (!response.ok) throw new Error('Không kết nối được server.');
    acceptState(await response.json()); $('connection').hidden = true;
  } catch (error) { $('connection').textContent = 'Mất kết nối. Tiến trình đã lưu ở server; đang thử kết nối lại…'; $('connection').hidden = false; }
}
function acceptState(next, force = false) {
  state = next; receivedAt = performance.now();
  const stable = JSON.stringify({...state, server_time:0, logical_time:0, notice:null,
    plots: state.plots.map(p => ({...p, plant:p.plant ? {...p.plant, progress:0} : null}))});
  if (force || stable !== signature) { signature = stable; render(); }
  tick();
}
async function act(action, fields = {}, close = true) {
  if (busy) return null;
  busy = true;
  const request_id = crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random();
  const origin = document.activeElement;
  if (origin instanceof HTMLButtonElement) origin.disabled = true;
  try {
    const response = await fetch('/api/action', {method:'POST', headers:{'Content-Type':'application/json', 'X-CSRF-Token':state.csrf}, body:JSON.stringify({action, request_id, ...fields})});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Thao tác chưa hoàn thành.');
    if (close && $('modal').open) closeModal();
    acceptState(result, true);
    if (result.notice) toast(result.notice);
    return result;
  } catch (error) { toast(error.message || 'Không kết nối được server.', true); return null; }
  finally { busy = false; if (origin instanceof HTMLButtonElement && origin.isConnected) origin.disabled = false; }
}

// Vector plants: three distinct growth stages, anchored at the soil surface.
function plantArt(id, stage = 2, sway = false) {
  const p = 'a' + (++svgId);
  let art = '';
  const leaf = (x, y, flip = 1, scale = 1) => `<path transform="translate(${x} ${y}) scale(${flip * scale} ${scale})" d="M0 0 Q-32 -2 -27 -24 Q-2 -29 0 0Z" fill="url(#${p}leaf)"/><path transform="translate(${x} ${y}) scale(${flip * scale} ${scale})" d="M-1 -1 L-21 -18" stroke="#91b55b" stroke-width="1.2" fill="none"/>`;
  const stem = h => `<path d="M0 0 Q-6 -${h/2} 0 -${h}" fill="none" stroke="#4b8428" stroke-width="5" stroke-linecap="round"/>`;
  if (stage === 0) art = `<ellipse cy="-2" rx="12" ry="4" fill="#695139" opacity=".3"/>${stem(18)}${leaf(-1,-11,1,.55)}${leaf(0,-15,-1,.5)}`;
  else if (stage === 1) art = `${stem(40)}${leaf(0,-13,1,.8)}${leaf(-2,-24,-1,.75)}${leaf(0,-35,1,.5)}${id === 'grape' ? '<path d="M20 1V-58" stroke="#9d7549" stroke-width="4"/>' : ''}`;
  else if (id === 'sunflower') {
    art = `${stem(69)}${leaf(-2,-22,1)}${leaf(-2,-38,-1,.85)}<g transform="translate(0 -72)">${Array.from({length:12},(_,i)=>`<ellipse transform="rotate(${i*30})" cy="-21" rx="8" ry="18" fill="${i%2?'#f6c629':'#f9d947'}" stroke="#d8a526" stroke-width=".8"/>`).join('')}<circle r="18" fill="#7d4e22"/><circle r="14" fill="#694a2b"/>${Array.from({length:13},(_,i)=>`<circle cx="${Math.cos(i*2.4)*Math.sqrt(i)*3}" cy="${Math.sin(i*2.4)*Math.sqrt(i)*3}" r="1.5" fill="#c7a54c"/>`).join('')}</g>`;
  } else if (id === 'carrot') {
    art = `<g transform="translate(-14 -5) rotate(-13)"><path d="M-9 -14Q0 -20 10 -14L2 23Q-2 27-4 21Z" fill="url(#${p}orange)"/><path d="M-5 -6L2 -6M-3 5L2 5" stroke="#d97820" stroke-width="1.5"/></g><g transform="translate(13 -3) rotate(17)"><path d="M-9 -12Q0 -18 10 -12L2 22Q-2 25-4 20Z" fill="url(#${p}orange)"/></g>${Array.from({length:7},(_,i)=>`<path d="M${i%2?11:-10} -15 Q${(i-3)*12} -35 ${(i-3)*10} -${45+Math.abs(i-3)*3}" fill="none" stroke="${i%2?'#4d8b2a':'#70a13c'}" stroke-width="5" stroke-linecap="round"/>`).join('')}${leaf(0,-25,1,.7)}${leaf(2,-23,-1,.7)}`;
  } else if (id === 'watermelon') {
    art = `<path d="M-40 -2Q-25 -29 7 -21Q40 -15 42 -3M-20 -7Q-8 -41 22 -34" stroke="#4f873b" stroke-width="4" fill="none"/>${leaf(-15,-14,1,.75)}${leaf(17,-24,-1,.6)}<g transform="translate(-12 -7) rotate(-8)"><ellipse rx="25" ry="19" fill="url(#${p}melon)"/><path d="M-14 -15Q-23 0-13 15M-3 -18Q-10 0-2 18M10 -17Q3 0 11 15" fill="none" stroke="#376b34" stroke-width="5"/><ellipse cx="-9" cy="-9" rx="8" ry="4" fill="#c1df7c" opacity=".35"/></g><g transform="translate(23 -1) scale(.7)"><ellipse rx="24" ry="19" fill="url(#${p}melon)"/><path d="M-10 -17Q-17 0-9 16M3 -18Q-2 0 5 18M14 -14Q10 0 15 13" fill="none" stroke="#3d7537" stroke-width="5"/></g>`;
  } else if (id === 'strawberry') {
    art = `${stem(43)}${leaf(0,-21,1,.85)}${leaf(0,-34,-1,.8)}${leaf(-2,-42,1,.65)}<path d="M-3 -31Q-30 -41-29 -15M1 -36Q23 -42 23 -25M-1 -20Q7 -20 7 -4" fill="none" stroke="#648c30" stroke-width="3"/>${[[-27,-15,.85],[24,-22,.8],[8,-2,1]].map(([x,y,s])=>`<g transform="translate(${x} ${y}) scale(${s})"><path d="M-12 -5Q-13 -16 0 -12Q14 -16 13 -5Q10 8 0 14Q-10 8-12 -5" fill="url(#${p}berry)"/><path d="M-9 -11L-2 -17L1 -11L8 -16L9 -9L0 -7Z" fill="#4f872f"/>${[[-6,-3],[4,-3],[-3,4],[4,6],[0,10]].map(([x,y])=>`<ellipse cx="${x}" cy="${y}" rx="1" ry="1.5" fill="#f3d57c"/>`).join('')}</g>`).join('')}`;
  } else if (id === 'grape') {
    art = `<path d="M22 4V-80M-35 -64H38" stroke="#a98855" stroke-width="5" stroke-linecap="round"/><path d="M-6 1Q-19 -19 -7 -35Q9 -47 15 -68Q-3 -83-28 -64" fill="none" stroke="#6d7b33" stroke-width="5"/>${leaf(-5,-30,1,.9)}${leaf(8,-60,-1,1)}${leaf(-10,-60,1,.7)}<path d="M2 -52V-45" stroke="#6e8735" stroke-width="3"/><g>${[[-10,-39],[3,-42],[16,-39],[-16,-27],[-3,-29],[10,-27],[23,-27],[-10,-15],[3,-17],[16,-15],[-3,-4],[9,-5],[4,6]].map(([x,y],i)=>`<circle cx="${x}" cy="${y}" r="8" fill="${i%3===0?'#9568b3':i%3===1?'#704690':'#8056a1'}" stroke="#634182" stroke-width=".6"/><circle cx="${x-2}" cy="${y-3}" r="2" fill="#c4a2db" opacity=".5"/>`).join('')}</g>`;
  }
  return `<defs><linearGradient id="${p}leaf" x2="0" y2="1"><stop stop-color="#83ac43"/><stop offset="1" stop-color="#43822c"/></linearGradient><linearGradient id="${p}orange"><stop stop-color="#f9b13e"/><stop offset="1" stop-color="#ee8b26"/></linearGradient><linearGradient id="${p}melon" x2="0" y2="1"><stop stop-color="#94ba4d"/><stop offset="1" stop-color="#6b993f"/></linearGradient><linearGradient id="${p}berry" x2=".5" y2="1"><stop stop-color="#ee6654"/><stop offset="1" stop-color="#c93234"/></linearGradient></defs><g${sway ? ' class="plant-sway"' : ''}>${art}</g>`;
}
function thumb(id, stage=2) { return `<span class="crop-thumb" aria-hidden="true"><svg viewBox="-60 -105 120 135">${plantArt(id,stage)}</svg></span>`; }
function tree(x,y,s=1) {
  return `<g transform="translate(${x} ${y}) scale(${s})"><ellipse cy="5" rx="36" ry="14" fill="#42652a" opacity=".15"/><path d="M-6 0L-4 -42L-15 -59M-2 -33L17 -52" stroke="#806940" stroke-width="7" fill="none"/><g fill="#6e963e"><circle cx="-23" cy="-51" r="24"/><circle cx="20" cy="-60" r="28"/></g><g fill="#87ac4d"><circle cx="-12" cy="-74" r="26"/><circle cx="12" cy="-80" r="22"/><circle cx="-30" cy="-66" r="18"/></g><circle cx="-10" cy="-88" r="15" fill="#9dbe5a"/><circle cx="28" cy="-70" r="12" fill="#95b857"/></g>`;
}
function fence(x1,y1,x2,y2) {
  const posts = 8;
  return `<g stroke-linejoin="round"><path d="M${x1} ${y1-25}L${x2} ${y2-25}M${x1} ${y1-12}L${x2} ${y2-12}" stroke="#ad8850" stroke-width="8"/>${Array.from({length:posts},(_,i)=>{const x=x1+(x2-x1)*i/(posts-1),y=y1+(y2-y1)*i/(posts-1);return `<path d="M${x-5} ${y+3}L${x-5} ${y-37}L${x} ${y-42}L${x+5} ${y-37}L${x+5} ${y+3}Z" fill="#c9a66c" stroke="#a88654" stroke-width="1"/>`;}).join('')}</g>`;
}
function renderScene() {
  const background = `<defs><linearGradient id="grass" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#b6cd78"/><stop offset="1" stop-color="#98b75d"/></linearGradient><linearGradient id="soil" x2=".7" y2="1"><stop stop-color="#ac8254"/><stop offset="1" stop-color="#8e663e"/></linearGradient><linearGradient id="sea" x2="0" y2="1"><stop stop-color="#a8dce7"/><stop offset="1" stop-color="#6db7ca"/></linearGradient><filter id="island-shadow"><feGaussianBlur stdDeviation="12"/></filter></defs>
    <g class="cloud" fill="#e9f1df" opacity=".65"><ellipse cx="177" cy="115" rx="41" ry="9"/><circle cx="165" cy="105" r="15"/><circle cx="188" cy="108" r="12"/></g><g class="cloud second" fill="#e9f1df" opacity=".6"><ellipse cx="761" cy="125" rx="36" ry="8"/><circle cx="750" cy="116" r="13"/><circle cx="770" cy="118" r="9"/></g>
    <ellipse cx="450" cy="550" rx="320" ry="48" fill="#416c37" opacity=".12" filter="url(#island-shadow)"/>
    <path d="M75 325Q57 354 83 381L405 606Q438 632 476 607L819 387Q854 365 832 331L469 116Q438 98 411 116Z" fill="url(#sea)"/>
    <path d="M95 340L95 372L419 585Q440 604 463 586L807 366V336L447 133Z" fill="#8d9575"/>
    <path d="M95 332L95 350L419 563Q440 579 463 562L807 350V331L447 126Z" fill="#a7ac84"/>
    <path d="M95 322Q86 334 100 343L418 550Q440 566 462 550L800 343Q816 333 802 322L465 119Q441 103 419 117Z" fill="url(#grass)" stroke="#9bb66b" stroke-width="2"/>
    <path d="M119 355L424 554M461 555L797 352" stroke="#c6e3e9" stroke-width="3" opacity=".8"/>
    ${Array.from({length:45},(_,i)=>{const r=(i*37)%100,c=(i*61)%100,x=170+c*5.2,y=250+r*2.15;return `<path d="M${x} ${y}l-3 -5m3 5l4 -6" stroke="#779b47" opacity=".4" stroke-width="1.5"/>`;}).join('')}
    ${tree(161,285,.8)}${tree(216,235,.7)}${tree(329,164,.65)}${tree(735,300,.8)}${tree(700,252,.65)}${tree(748,366,.65)}
    ${fence(155,296,421,148)}${fence(473,151,754,307)}
    <g transform="translate(568 204)"><path d="M-45 -10L5 18L55 -10V-70L5 -96L-45 -70Z" fill="#c69b5e"/><path d="M5 18V-53L55 -78V-10Z" fill="#9e7649"/><path d="M-55 -68L-5 -113L66 -77L13 -33Z" fill="#c86a37" stroke="#945831" stroke-width="3"/><path d="M-55 -68L-5 -113L15 -72L-35 -47Z" fill="#df8550"/><path d="M-36 -83L30 -48M-21 -97L46 -62M-7 -110L59 -76" stroke="#b66d3d" stroke-width="2"/><path d="M17 12V-25L37 -35V1Z" fill="#674f35"/><path d="M-26 -37L-8 -27V-7L-26 -17Z" fill="#5b7b69" stroke="#efd9a6" stroke-width="3"/><circle cx="32" cy="-11" r="1.5" fill="#ddbe7c"/><path d="M-55 6L-55 -20L-37 -10L-37 17Z" fill="#b49559"/><path d="M-55 -20L-45 -26L-28 -15L-37 -10Z" fill="#d3ba7e"/></g>
    <g transform="translate(230 468)"><path d="M-60 20L-14 -9L40 25L-5 56Z" fill="#c9a16a" stroke="#a78758" stroke-width="2"/><path d="M-47 28L0 1M-32 37L14 9M-17 47L29 19" stroke="#a78758" stroke-width="2"/><path d="M-60 20V30L-5 65V56M40 25V35L-5 65" fill="#a78657"/><path d="M-61 16V-6M38 22V0" stroke="#b79b67" stroke-width="6"/></g>
    <g fill="#8e987d"><ellipse cx="117" cy="373" rx="16" ry="10"/><ellipse cx="783" cy="389" rx="16" ry="11"/><ellipse cx="488" cy="568" rx="12" ry="8"/></g><g fill="#c0c6a7"><ellipse cx="119" cy="370" rx="14" ry="7"/><ellipse cx="785" cy="385" rx="13" ry="8"/></g>
    <g transform="translate(133 330) rotate(-27)"><path d="M0 2V39M75 2V39" stroke="#9c7f50" stroke-width="4"/><rect x="-7" y="-22" width="89" height="32" rx="2" fill="#d1b57d" stroke="#a78e62"/><text x="38" y="-1" text-anchor="middle" fill="#526c32" font-family="Arial" font-size="12" font-weight="700">NVIDIA FARM</text></g>`;
  const tiles = state.plots.map(plot => {
    const r = Math.floor(plot.id / 4), c = plot.id % 4;
    const x = 447 + (c-r)*80, y = 233 + (c+r)*43;
    const plant = plot.plant;
    const label = `Ô ${plot.id+1}: ${!plot.unlocked?'chưa mở':!plant?'đất trống':plant.name+', '+stages[plant.stage]+(plant.needs_water?', cần tưới':'')}`;
    const soil = plot.unlocked ? `<path d="M-65 0L0 -33L65 0L0 33Z" fill="#63813e"/><path class="soil-top" d="M-59 0L0 -29L59 0L0 29Z" fill="url(#soil)" stroke="#bb986a" stroke-width="3"/>${[-18,-8,2,12].map(v=>`<path d="M${-36+v} ${v/2+1}l49 -25" stroke="#765731" opacity=".4" stroke-width="2"/>`).join('')}` : `<path class="locked-top" d="M-61 0L0 -31L61 0L0 31Z" fill="#a3b48c" stroke="#c2cfab" stroke-width="3"/><g transform="translate(0 -4)" opacity=".6"><rect x="-8" y="-2" width="16" height="13" rx="3" fill="#eef3e6"/><path d="M-5 -2V-7a5 5 0 0 1 10 0v5" fill="none" stroke="#eef3e6" stroke-width="3"/><circle cy="4" r="1.5" fill="#8d9d78"/></g>`;
    const marker = !plant ? '' : plant.needs_water ? `<g transform="translate(30 -${plant.stage===0?42:68})"><circle r="10" fill="#edf8fc" stroke="#c5e8f4"/><path d="M0 -6Q-9 4 0 7Q9 4 0 -6" fill="#61afcd"/></g>` : plant.stage===2 ? `<g class="ready-glow" transform="translate(33 -87)"><circle r="11" fill="#76b900" stroke="#fff" stroke-width="2"/><path d="M-4 0L-1 4L5 -4" stroke="#fff" stroke-width="2" fill="none"/></g>` : '';
    return `<g class="plot${selected===plot.id?' selected':''}" transform="translate(${x} ${y})" role="button" tabindex="0" data-plot="${plot.id}" aria-label="${esc(label)}"><title>${esc(label)}</title>${soil}<text x="0" y="18" text-anchor="middle" fill="${plot.unlocked?'#e4c89d':'#d7e2ca'}" font-size="10" opacity=".7">${plot.id+1}</text>${plant?`<g transform="translate(0 -4)" pointer-events="none"><ellipse cy="2" rx="24" ry="9" fill="#3e4821" opacity=".14"/>${plantArt(plant.crop,plant.stage,true)}</g>`:''}${marker}</g>`;
  }).join('');
  $('scene').innerHTML = `<svg viewBox="0 50 900 600" xmlns="http://www.w3.org/2000/svg" role="group" aria-label="Khu vườn nhìn nghiêng, 16 ô đất">${background}${tiles}</svg>`;
}

function rewardText(c, kind) {
  return kind==='voucher' ? `${c.voucher.label} · ${c.voucher.category}` : kind==='coin' ? `Thu hoạch nhận ${coins(c.coin_reward)}` : `Bán cho Shop: ${money(c.money_reward)}`;
}
function renderShop() {
  document.querySelectorAll('[data-kind]').forEach(b=>b.setAttribute('aria-selected',String(b.dataset.kind===shopKind)));
  $('shop-info').innerHTML = shopKind==='coin' ? 'Dùng xu trong game, thu hoạch nhận thêm xu.' : shopKind==='money' ? `Còn <strong>${state.stock.remaining} / 300</strong> hạt toàn server hôm nay · Bạn còn ${state.stock.personal_remaining} lượt mua.<div class="stock-bar"><span style="width:${state.stock.remaining/3}%"></span></div>` : 'Hạt ưu đãi được tặng từ đơn hàng và nhiệm vụ. Thu hoạch để nhận voucher.';
  $('shop-items').innerHTML = state.catalog.map(c=>`<div class="shop-row">${thumb(c.id)}<div class="shop-description"><h3>${c.name}</h3><div class="duration">◷ ${c.hours} giờ · tưới 2 lần</div><div class="shop-price">${shopKind==='coin'?coins(c.coin_price):shopKind==='money'?money(c.money_price):c.voucher.label}</div><div class="shop-reward">${shopKind==='voucher'?c.voucher.category:rewardText(c,shopKind)}</div></div>${shopKind==='voucher'?'<span class="tag">Quà tặng</span>':`<button class="button small" data-action="buy-dialog" data-seed="${c.id}:${shopKind}" ${shopKind==='money'&&(!state.stock.remaining||!state.stock.personal_remaining)?'disabled':''}>Mua</button>`}</div>`).join('');
}
function renderDetails() {
  const p=state.plots[selected], plant=p.plant;
  $('plot-picker').value=selected;
  let illustration, title, description, actions;
  if (!p.unlocked) {
    illustration='<span class="expand-symbol" aria-hidden="true">◇</span>'; title=`Ô đất ${selected+1} chưa mở`;
    description=`Mở bằng ${coins(state.unlock_price)}. Giá ô sau tăng thêm 250 xu.`;
    actions=`<button class="button" data-action="unlock-dialog" data-plot="${selected}">Mở ô đất</button>`;
  } else if (!plant) {
    illustration=thumb('carrot',0); title=`Ô đất ${selected+1} · sẵn sàng gieo trồng`;
    description='Chọn hạt giống trong kho để bắt đầu một mùa mới.';
    actions=`<button class="button" data-action="plant-dialog" data-plot="${selected}">Gieo hạt</button>`;
  } else {
    illustration=thumb(plant.crop,plant.stage);title=plant.name;
    description=`<span class="stage-label">${stages[plant.stage]} · ${kinds[plant.kind]}</span><br>${plant.stage===2?'Sẵn sàng thu hoạch.':plant.needs_water?'Cây cần nước để tiếp tục phát triển.':'<span id="countdown">Đang phát triển…</span>'}`;
    actions=plant.stage===2?`<button class="button" data-action="harvest" data-plot="${selected}">Thu hoạch</button>`:plant.needs_water?`<button class="button water" data-action="water" data-plot="${selected}">♧ Tưới nước</button>`:'<span class="tag">Đang lớn lên</span>';
  }
  $('plot-details').innerHTML=`${illustration}<div class="plot-info"><h3>${title}</h3><p>${description}</p>${plant?`<div class="stage-track" aria-label="Giai đoạn ${plant.stage+1} trên 3">${[0,1,2].map(s=>`<span class="${s<=plant.stage?'done':''}"></span>`).join('')}</div>`:''}</div><div class="detail-actions">${actions}</div>`;
  tick();
}
function renderStorage() {
  document.querySelectorAll('[data-storage]').forEach(b=>b.setAttribute('aria-selected',String(b.dataset.storage===storageTab)));
  $('storage-count').textContent=`${Object.values(state.seeds).reduce((a,b)=>a+b,0)} hạt trong kho`;
  let html='';
  if (storageTab==='seeds') {
    html=Object.entries(state.seeds).filter(([,n])=>n>0).map(([key,n])=>{const [id,kind]=key.split(':');return `<div class="seed-item">${thumb(id)}<span class="quantity">×${n}</span><strong>${crop(id).name}</strong><p>${kinds[kind]}</p><button class="button secondary small" data-action="plant-dialog" data-seed="${key}">Trồng</button></div>`;}).join('');
    html=html?`<div class="inventory-grid">${html}</div>`:empty('Kho hạt đang trống','Mua hạt ở cửa hàng hoặc nhận hạt từ nhiệm vụ.');
  } else if (storageTab==='produce') {
    html=state.produce.map(p=>`<div class="produce-row">${thumb(p.crop)}<div><strong>${p.name}</strong><p>${date(p.harvested_at)}<br>${p.kind==='money'?p.sold?'Đã bán cho Shop':`Có thể bán: ${money(p.reward)}`:p.kind==='coin'?`Đã nhận ${coins(p.reward)}`:'Voucher đã thêm vào tài khoản'}</p></div>${p.kind==='money'&&!p.sold?`<button class="button small" data-action="sell-dialog" data-produce="${p.id}">Bán</button>`:'<span class="tag">Đã ghi nhận</span>'}</div>`).join('')||empty('Chưa có mùa thu hoạch','Cây trưởng thành sẽ xuất hiện ở đây sau khi thu hoạch.');
  } else if (storageTab==='vouchers') {
    html=state.vouchers.map(v=>`<div class="voucher-card"><div class="voucher-value">${v.label}</div><div><h3>${v.category}</h3><p>Đơn từ ${money(v.minimum)} · giảm tối đa ${money(v.maximum)}<br>Hạn dùng: ${date(v.expires_at)} · voucher mô phỏng</p><span class="voucher-code">${v.id}</span></div></div>`).join('')||empty('Voucher đang chờ bạn gieo trồng','Thu hoạch cây từ hạt voucher để nhận ưu đãi.');
  } else {
    html=state.purchases.map(p=>{const [id]=p.seed.split(':');return `<div class="produce-row">${thumb(id)}<div><strong>${crop(id).name} ×${p.quantity}</strong><p>${date(p.at)} · ${kinds[p.kind]}</p></div><strong>${p.kind==='coin'?coins(p.amount):money(p.amount)}</strong></div>`;}).join('')||empty('Chưa mua hạt giống','Hạt khởi đầu là quà tặng. Những lần mua mới sẽ được ghi lại ở đây.');
  }
  $('storage-items').innerHTML=html;
}
function empty(title, body) {return `<div class="empty-state"><strong>${title}</strong>${body}</div>`;}
function renderTasks() {
  const symbols={water:'♧',harvest:'❧',ad:'▷',order:'◇'};
  $('quest-items').innerHTML=state.tasks.map(t=>{
    const complete=t.progress>=t.target;
    const action=t.id==='ad'?'ad-dialog':t.id==='order'?'order-dialog':'task-guide';
    return `<div class="quest-row"><span class="quest-icon" aria-hidden="true">${symbols[t.id]}</span><div class="quest-body"><h3>${t.title}</h3><p>${t.description} · ${t.progress}/${t.target}</p><div class="quest-progress" role="progressbar" aria-label="${t.title}" aria-valuemin="0" aria-valuemax="${t.target}" aria-valuenow="${t.progress}"><span style="width:${t.progress/t.target*100}%"></span></div><span class="quest-reward">Thưởng: ${t.reward}</span></div>${t.claimed?'<span class="claimed">✓ Đã nhận</span>':complete?`<button class="button" data-action="claim" data-task="${t.id}">Nhận thưởng</button>`:`<button class="button secondary" data-action="${action}" data-task="${t.id}">${t.id==='ad'?'Xem thử':t.id==='order'?'Tạo đơn':'Thực hiện'}</button>`}</div>`;
  }).join('');
}
function render() {
  $('wallet').textContent=money(state.wallet);$('coins').textContent=coins(state.coins);
  if($('test-wallet')) $('test-wallet').textContent=money(state.wallet);
  if($('test-coins')) $('test-coins').textContent=coins(state.coins);
  $('plot-count').textContent=`${state.plots.filter(p=>p.unlocked).length} / 16 ô đất`;
  $('unlock-cost').textContent=state.plots.every(p=>p.unlocked)?'đã mở toàn bộ':coins(state.unlock_price);
  document.querySelector('[data-action="next-unlock"]').disabled=state.plots.every(p=>p.unlocked);
  $('speed').value=state.clock.speed;
  $('plot-picker').innerHTML=state.plots.map(p=>`<option value="${p.id}">Ô ${p.id+1} · ${!p.unlocked?'Chưa mở':!p.plant?'Đất trống':p.plant.name}</option>`).join('');
  renderScene();renderDetails();renderShop();renderStorage();renderTasks();
  $('activity').innerHTML=state.history.slice(0,3).map(h=>`<div class="activity-row"><span class="activity-dot">✓</span><div><p>${esc(h.text)}</p><time>${date(h.at)}</time></div></div>`).join('')||'<p class="empty-activity">Khu vườn mới đã sẵn sàng.<br>Bạn có 6 hạt giống khởi đầu trong kho.</p>';
}
function tick() {
  if(!state) return;
  const plant=state.plots[selected].plant;
  if(!plant||plant.needs_water||plant.stage===2||!$('countdown')) return;
  const logical=state.logical_time+(performance.now()-receivedAt)/1000*state.clock.speed;
  const remaining=Math.max(0,plant.stage_seconds-(logical-plant.started));
  const seconds=Math.ceil(remaining/state.clock.speed), h=Math.floor(seconds/3600),m=Math.floor(seconds%3600/60),s=seconds%60;
  $('countdown').textContent=remaining<=0?'Đang cập nhật giai đoạn…':`Còn ${h?`${h} giờ `:''}${m?`${m} phút `:''}${s} giây${state.clock.speed>1?' trong chế độ thử nhanh':''}`;
}
function selectPlot(index) {
  selected=index;
  document.querySelectorAll('.plot').forEach(p=>p.classList.toggle('selected',Number(p.dataset.plot)===selected));
  renderDetails();
}

function plantDialog(key, index) {
  if(index!==undefined) selected=index;
  let plot=state.plots[selected];
  if(!plot.unlocked||plot.plant){plot=state.plots.find(p=>p.unlocked&&!p.plant);if(!plot){toast('Hãy thu hoạch hoặc mở thêm đất trước.',true);return;}selected=plot.id;}
  selectPlot(selected);
  const seeds=Object.entries(state.seeds).filter(([seed,n])=>n>0&&(!key||key===seed));
  modal(`Gieo hạt vào ô ${selected+1}`,`<p>Mỗi cây cần tưới một lần khi gieo và một lần khi sang cây non.</p>${seeds.map(([seed,n])=>{const [id,kind]=seed.split(':');const c=crop(id);return `<div class="modal-seed">${thumb(id)}<div><h3>${c.name} <span class="tag">${kinds[kind]}</span></h3><p>${n} hạt trong kho · ${c.hours} giờ<br>${rewardText(c,kind)}</p></div><button class="button small" data-action="plant" data-plot="${selected}" data-seed="${seed}">Trồng</button></div>`;}).join('')||empty('Bạn chưa có hạt giống','Mua hạt từ cửa hàng để gieo vào ô đất này.')}`);
}
function buyDialog(key) {
  const [id,kind]=key.split(':'), c=crop(id),price=c[kind+'_price'];
  const max=kind==='money'?Math.min(10,state.stock.remaining,state.stock.personal_remaining,Math.floor(state.wallet/price)):Math.min(10,Math.floor(state.coins/price));
  modal(`Mua hạt ${c.name}`,`<div class="modal-seed">${thumb(id)}<div><h3>${kinds[kind]}</h3><p>Trưởng thành sau ${c.hours} giờ phát triển<br>${rewardText(c,kind)}</p></div></div><p style="margin-top:14px">${kind==='money'?'Thanh toán bằng ví mô phỏng. Giá mua và bán chỉ dùng thử, không phải cam kết lợi nhuận thật.':'Thanh toán bằng xu trong game; không trừ tiền ví.'}</p><label class="quantity-field" for="quantity">Số hạt <input id="quantity" type="number" min="1" max="${Math.max(1,max)}" value="1" inputmode="numeric"></label><div class="confirm-total"><span>Tổng thanh toán</span><strong id="buy-total">${kind==='money'?money(price):coins(price)}</strong></div><div class="modal-buttons"><button class="button secondary" data-action="close">Để sau</button><button class="button" data-action="buy" data-seed="${key}" ${max<1?'disabled':''}>${max<1?'Không đủ số dư':'Xác nhận mua'}</button></div>`);
  $('quantity').addEventListener('input',()=>{$('buy-total').textContent=kind==='money'?money(price*Number($('quantity').value)):coins(price*Number($('quantity').value));});
}
function unlockDialog(index) {
  selectPlot(index);
  modal(`Mở ô đất ${index+1}`,`<p>Ô đất được mở vĩnh viễn cho tài khoản demo này. Bạn có thể trồng bất kỳ loại hạt nào.</p><div class="confirm-total"><span>Thanh toán bằng xu</span><strong>${coins(state.unlock_price)}</strong></div><p>Ô tiếp theo sẽ có giá ${coins(state.unlock_price+250)}. Tiền trong ví không bị trừ.</p><div class="modal-buttons"><button class="button secondary" data-action="close">Để sau</button><button class="button" data-action="unlock" data-plot="${index}">Xác nhận mở đất</button></div>`);
}
function prices() {
  modal('Bảng giá thử nghiệm',`<p>Thông số v1 tự đặt để trải nghiệm; tất cả giá và phần thưởng tiền là mô phỏng. Thời gian tính khi cây đã được tưới, chia đều cho hai giai đoạn.</p><div class="table-wrap"><table class="price-table"><thead><tr><th>Cây</th><th>Thời gian</th><th>Hạt xu → thưởng</th><th>Hạt tiền → bán</th></tr></thead><tbody>${state.catalog.map(c=>`<tr><td>${c.name}</td><td>${c.hours} giờ</td><td>${coins(c.coin_price)} → ${coins(c.coin_reward)}</td><td>${money(c.money_price)} → ${money(c.money_reward)}</td></tr>`).join('')}</tbody></table></div><p>Hạt tiền: 300 hạt/ngày toàn server, tối đa 10 hạt/tài khoản. Làm mới lúc 00:00 giờ Việt Nam.</p><h3>Voucher từ hạt quà tặng</h3><div class="table-wrap"><table class="price-table"><thead><tr><th>Cây</th><th>Ưu đãi</th><th>Mặt hàng</th><th>Đơn tối thiểu</th></tr></thead><tbody>${state.catalog.map(c=>`<tr><td>${c.name}</td><td>${c.voucher.label}</td><td>${c.voucher.category}</td><td>${money(c.voucher.minimum)}</td></tr>`).join('')}</tbody></table></div><p>Voucher hạn 30 ngày; ưu đãi phần trăm có mức giảm tối đa. Điều kiện đầy đủ nằm trong kho voucher.</p>`);
}
function rules() {
  modal('Một mùa vụ bắt đầu thế nào?',`<div class="rule-step"><b>1</b><div><strong>Chọn hạt giống</strong>Hạt xu trả thưởng xu; hạt tiền cho nông sản bán được; hạt quà tặng cho voucher.</div></div><div class="rule-step"><b>2</b><div><strong>Gieo hạt và tưới nước</strong>Chọn một trong 7 ô mở sẵn. Tưới khi cây là mầm và tưới thêm khi cây sang giai đoạn non.</div></div><div class="rule-step"><b>3</b><div><strong>Chờ cây lớn</strong>Thời gian được tính ở server. Cây không chết; khi cần nước thì tạm dừng. Đóng trang không làm mất tiến trình.</div></div><div class="rule-step"><b>4</b><div><strong>Thu hoạch và nhận phần thưởng</strong>Xu và voucher được cấp ngay. Nông sản từ hạt tiền nằm trong kho, bạn chủ động bán cho Shop.</div></div><div class="rule-step"><b>5</b><div><strong>Mở rộng và làm nhiệm vụ</strong>Mở thêm 9 ô bằng xu, giá bắt đầu 500 xu và tăng 250 xu mỗi ô. Nhiệm vụ chỉ thêm quà, không chặn thu hoạch.</div></div><p>Muốn thử nhanh? Chọn “1 giây = 1 giờ” ở thanh thời gian. Đây là bản local mô phỏng; ví thật, đơn hàng thật, quảng cáo thật và áp dụng voucher chưa kết nối.</p>`);
}
function testMenu() {
  const plant=state.plots[selected].plant;
  const growing=state.plots.filter(p=>p.plant&&p.plant.stage<2).length;
  modal('Điều khiển test',`<p>Chỉ dùng trong bản demo. Các thay đổi được lưu cho tài khoản đang chơi.</p><section class="test-section"><h3>Thêm tiền ví mô phỏng</h3><p>Hiện có: <strong id="test-wallet">${money(state.wallet)}</strong></p><div class="test-amount-row"><label for="test-money-amount">Số tiền (đ)<input id="test-money-amount" type="number" min="1" max="1000000000" step="1" value="100000" inputmode="numeric"></label><button class="button" data-action="test-add" data-currency="wallet">Thêm tiền</button></div></section><section class="test-section"><h3>Thêm xu trong game</h3><p>Hiện có: <strong id="test-coins">${coins(state.coins)}</strong></p><div class="test-amount-row"><label for="test-coins-amount">Số xu<input id="test-coins-amount" type="number" min="1" max="1000000000" step="1" value="5000" inputmode="numeric"></label><button class="button" data-action="test-add" data-currency="coins">Thêm xu</button></div></section><section class="test-section"><h3>Cây phát triển ngay lập tức</h3><p>Bỏ qua thời gian chờ và tưới nước để cây trưởng thành. Phần thưởng chỉ được nhận khi bạn thu hoạch.</p><div class="test-grow-actions"><button class="button secondary" data-action="test-grow-selected" data-plot="${selected}" ${!plant||plant.stage===2?'disabled':''}>Trưởng thành ô ${selected+1}</button><button class="button" data-action="test-grow-all" ${!growing?'disabled':''}>Trưởng thành toàn vườn (${growing})</button></div></section>`);
}
async function adDialog() {
  if(!await act('ad_start',{},false)) return;
  modal('Quảng cáo mô phỏng',`<div class="ad-screen"><strong>NVIDIA STORE</strong><p>Một mùa xanh, một ưu đãi mới.</p><div class="ad-count" id="ad-count">5</div><p>Đây là nội dung mô phỏng, không gọi nhà cung cấp quảng cáo.</p></div><div class="modal-buttons"><button class="button" id="ad-finish" data-action="ad_complete" disabled>Đang xem…</button></div>`);
  const version=modalVersion,start=performance.now();
  const timer=setInterval(()=>{
    if(!$('modal').open||version!==modalVersion){clearInterval(timer);return;}
    const left=Math.max(0,Math.ceil(5-(performance.now()-start)/1000));$('ad-count').textContent=left;
    if(left===0){clearInterval(timer);$('ad-finish').disabled=false;$('ad-finish').textContent='Hoàn thành';}
  },200);
}
document.addEventListener('click',async event=>{
  const plot=event.target.closest('[data-plot].plot');if(plot){selectPlot(Number(plot.dataset.plot));return;}
  const kind=event.target.closest('[data-kind]');if(kind){shopKind=kind.dataset.kind;renderShop();return;}
  const tab=event.target.closest('[data-storage]');if(tab){storageTab=tab.dataset.storage;renderStorage();return;}
  const button=event.target.closest('[data-action]');if(!button||button.disabled||!state)return;
  const a=button.dataset.action,index=button.dataset.plot===undefined?undefined:Number(button.dataset.plot);
  if(a==='close')closeModal();
  else if(a==='rules')rules();
  else if(a==='prices')prices();
  else if(a==='test-menu')testMenu();
  else if(a==='test-add'){
    const currency=button.dataset.currency;
    const input=$(currency==='wallet'?'test-money-amount':'test-coins-amount');
    if(!input.reportValidity())return;
    await act('demo_add',{currency,amount:Number(input.value)},false);
  }
  else if(a==='test-grow-selected')await act('demo_grow',{plot:index});
  else if(a==='test-grow-all')await act('demo_grow');
  else if(a==='plant-dialog')plantDialog(button.dataset.seed,index);
  else if(a==='buy-dialog')buyDialog(button.dataset.seed);
  else if(a==='unlock-dialog')unlockDialog(index);
  else if(a==='next-unlock'){const next=state.plots.find(p=>!p.unlocked);if(next)unlockDialog(next.id);}
  else if(a==='buy')await act(a,{seed:button.dataset.seed,quantity:Number($('quantity').value)});
  else if(a==='plant'||a==='unlock')await act(a,{plot:index,seed:button.dataset.seed});
  else if(a==='water'){const result=await act(a,{plot:index});if(result){const tile=document.querySelector(`.plot[data-plot="${index}"]`);if(tile){tile.insertAdjacentHTML('beforeend','<g class="water-puff" fill="#72bdd4"><path d="M-18 -60Q-27 -49-18 -46Q-9 -49-18 -60M0 -72Q-9 -61 0 -58Q9 -61 0 -72M18 -60Q9 -49 18 -46Q27 -49 18 -60"/></g>');}}}
  else if(a==='harvest')await act(a,{plot:index});
  else if(a==='sell-dialog'){const p=state.produce.find(p=>p.id===button.dataset.produce);modal(`Bán ${p.name} cho Shop`,`<p>Nông sản sẽ được ghi nhận đã bán; tiền cộng vào ví mô phỏng.</p><div class="confirm-total"><span>Giá bán đã chốt khi trồng</span><strong>${money(p.reward)}</strong></div><div class="modal-buttons"><button class="button secondary" data-action="close">Để sau</button><button class="button" data-action="sell" data-produce="${p.id}">Xác nhận bán</button></div>`);}
  else if(a==='sell')await act(a,{produce:button.dataset.produce});
  else if(a==='claim')await act(a,{task:button.dataset.task});
  else if(a==='ad-dialog')await adDialog();
  else if(a==='ad_complete')await act(a);
  else if(a==='order-dialog')modal('Đơn hàng mô phỏng',`<p>Tạo một đơn hàng thử nghiệm trị giá <strong>20.000 đ</strong>. Số tiền này sẽ trừ khỏi ví mô phỏng, không phát sinh mua hàng thật.</p><p>Sau khi hoàn thành, nhận 1 hạt hướng dương voucher ở bảng nhiệm vụ. Mỗi ngày thực hiện một lần.</p><div class="modal-buttons"><button class="button secondary" data-action="close">Để sau</button><button class="button" data-action="demo_order">Tạo đơn · 20.000 đ</button></div>`);
  else if(a==='demo_order')await act(a);
  else if(a==='task-guide'){document.querySelector('#garden').scrollIntoView({behavior:'smooth'});toast(button.dataset.task==='water'?'Trồng một hạt, rồi tưới nước khi cây cần nước.':'Thu hoạch cây ở giai đoạn trưởng thành để hoàn thành nhiệm vụ.');}
});
document.addEventListener('keydown',e=>{if((e.key==='Enter'||e.key===' ')&&e.target.matches('.plot')){e.preventDefault();selectPlot(Number(e.target.dataset.plot));}});
$('speed').addEventListener('change',async e=>{const value=Number(e.target.value);await act('speed',{speed:value});$('speed').value=state.clock.speed;});
$('plot-picker').addEventListener('change',e=>selectPlot(Number(e.target.value)));
$('modal').addEventListener('click',e=>{if(e.target===$('modal')){const rect=$('modal').getBoundingClientRect();if(e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom)closeModal();}});
document.addEventListener('visibilitychange',()=>{if(!document.hidden)fetchState();});
fetchState();setInterval(fetchState,2000);setInterval(tick,250);
