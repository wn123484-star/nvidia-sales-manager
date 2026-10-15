// No browser, no network: exercise the UI rendering functions with a small DOM adapter.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const root = path.resolve(__dirname, '..');
const python = process.argv[2];
if (!python) throw new Error('Pass the bundled Python executable as the first argument.');
const fixture = JSON.parse(execFileSync(python, ['-c',
  "import json,tempfile; from pathlib import Path; from game import Farm; root=Path('tests/.tmp'); root.mkdir(exist_ok=True); t=tempfile.TemporaryDirectory(dir=root); print(json.dumps(Farm(Path(t.name)/'render.db').state('render'))); t.cleanup()"],
  {cwd: root, encoding:'utf8'}));
const elements = new Map();
function element(id) {
  if (!elements.has(id)) elements.set(id, {innerHTML:'',textContent:'',value:'',hidden:false,open:false,dataset:{},
    addEventListener(){},showModal(){this.open=true;},close(){this.open=false;},
    setAttribute(){},scrollIntoView(){},classList:{toggle(){}}});
  return elements.get(id);
}
const context = vm.createContext({document:{getElementById:element,querySelectorAll(){return []},querySelector(){return element('query')},addEventListener(){},activeElement:null},
  Intl, Date, Math, String, Number, JSON, Object, Array, console, performance:{now:()=>0},
  crypto:{randomUUID:()=> 'request-1'},setInterval(){},setTimeout(){},clearTimeout(){},clearInterval(){},
  fetch:()=>new Promise(()=>{}),HTMLButtonElement:class{}});
vm.runInContext(fs.readFileSync(path.join(root,'public/app.js'),'utf8'),context);
context.fixture=fixture;
vm.runInContext('acceptState(fixture, true)',context);
assert.equal((element('scene').innerHTML.match(/role="button"/g)||[]).length,16);
assert.equal((element('scene').innerHTML.match(/class="locked-top"/g)||[]).length,9);
assert.equal((element('shop-items').innerHTML.match(/class="shop-row"/g)||[]).length,5);
assert.equal(element('wallet').textContent,'250.000 đ');
assert.ok(element('plot-details').innerHTML.includes('Gieo hạt'));
assert.equal((element('storage-items').innerHTML.match(/class="seed-item"/g)||[]).length,5);
assert.equal((element('quest-items').innerHTML.match(/class="quest-row"/g)||[]).length,4);
vm.runInContext("shopKind='money';renderShop();selectPlot(15);",context);
assert.ok(element('shop-info').innerHTML.includes('300'));
assert.ok(element('plot-details').innerHTML.includes('Mở ô đất'));
vm.runInContext("prices();",context);
assert.ok(element('modal-body').innerHTML.includes('26.000 đ'));
vm.runInContext("shopKind='voucher';renderShop();",context);
assert.equal((element('shop-items').innerHTML.match(/Quà tặng/g)||[]).length,5);
vm.runInContext("storageTab='vouchers';renderStorage();",context);
assert.ok(element('storage-items').innerHTML.includes('Voucher đang chờ'));
vm.runInContext('testMenu()',context);
assert.equal(element('modal').open,true);
assert.ok(element('modal-body').innerHTML.includes('data-currency="wallet"'));
assert.ok(element('modal-body').innerHTML.includes('data-currency="coins"'));
assert.ok(element('modal-body').innerHTML.includes('data-action="test-grow-all" disabled'));
for(const crop of fixture.catalog) for(let stage=0;stage<3;stage++) {
  context.cropId=crop.id; context.stageNumber=stage;
  const art=vm.runInContext('plantArt(cropId,stageNumber,true)',context);
  assert.ok(art.includes('plant-sway'));
  assert.ok(!/undefined|NaN/.test(art));
}
console.log('PASS: 16 plots, 7 unlocked, 5 crops, 3 seed kinds, 15 growth sprites, inventory, quests and price dialogs');
