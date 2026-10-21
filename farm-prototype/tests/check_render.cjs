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
const handlers = new Map();
function element(id) {
  if (!elements.has(id)) elements.set(id, {innerHTML:'',textContent:'',value:'',hidden:false,open:false,dataset:{},
    addEventListener(){},showModal(){this.open=true;},close(){this.open=false;},
    setAttribute(){},scrollIntoView(){},focus(){},insertAdjacentHTML(position,html){this.innerHTML+=html;},remove(){this.removed=true;},
    getBoundingClientRect(){return {left:100,top:100,width:120,height:60}},
    style:{setProperty(){}},classList:{toggle(){}}});
  return elements.get(id);
}
const context = vm.createContext({document:{getElementById:element,querySelectorAll(){return []},querySelector(){return element('query')},addEventListener(name,callback){if(!handlers.has(name))handlers.set(name,[]);handlers.get(name).push(callback)},activeElement:null},
  Intl, Date, Math, String, Number, JSON, Object, Array, console, performance:{now:()=>0},
  window:{innerWidth:1280,innerHeight:800,addEventListener(){}},
  crypto:{randomUUID:()=> 'request-1'},setInterval(){},setTimeout(){},clearTimeout(){},clearInterval(){},
  fetch:()=>new Promise(()=>{}),HTMLButtonElement:class{}});
vm.runInContext(fs.readFileSync(path.join(root,'public/assets/manifest.js'),'utf8'),context);
vm.runInContext(fs.readFileSync(path.join(root,'public/app.js'),'utf8'),context);
context.fixture=fixture;
vm.runInContext('acceptState(fixture, true)',context);
assert.equal(vm.runInContext('plotPosition(0).y',context),193,'rear plot must sit toward the island center');
assert.equal(vm.runInContext('plotPosition(15).y',context),451,'front plot must clear the island rim');
assert.ok(element('scene').innerHTML.includes('transform="translate(447 193)"'),'rendered soil must use the centered position');
assert.equal((element('scene').innerHTML.match(/role="button"/g)||[]).length,16);
assert.equal((element('scene').innerHTML.match(/class="locked-top"/g)||[]).length,9);
for (const name of ['ground','fence','bridge','sign']) {
  assert.ok(element('scene').innerHTML.includes(`/assets/scenery/${name}.png`),`${name} must be visible in the garden`);
}
assert.ok(element('watering-can').innerHTML.includes('/assets/scenery/watering-can.png'),'watering tool must use the painted asset');
assert.equal((element('shop-items').innerHTML.match(/class="shop-row"/g)||[]).length,5);
vm.runInContext("buyDialog('carrot:coin')",context);
assert.ok(element('modal-body').innerHTML.includes('max="16"'),'coin seed dialog must allow sixteen in one purchase');
vm.runInContext("buyDialog('carrot:money')",context);
assert.ok(element('modal-body').innerHTML.includes('max="16"'),'money seed dialog must allow sixteen when balance and stock permit');
vm.runInContext('closeModal()',context);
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
vm.runInContext("modal('Mua hạt thử nghiệm','');",context);
element('quantity').value='4';
element('toast').hidden=true;
vm.runInContext("toast('Không đủ xu.',true)",context);
assert.equal(element('modal').open,true,'purchase dialog must stay open after insufficient funds');
assert.equal(element('modal-error').hidden,false,'error must be visible inside the dialog');
assert.equal(element('modal-error').textContent,'Không đủ xu.');
assert.equal(element('toast').hidden,true,'modal error must not appear behind the backdrop');
assert.equal(element('quantity').value,'4','error must preserve the entered quantity');
vm.runInContext("modal('Mua hạt khác','')",context);
assert.equal(element('modal-error').hidden,true,'new dialog must clear the previous error');
vm.runInContext("closeModal();toast('Không đủ tiền trong ví mô phỏng.',true)",context);
assert.equal(element('toast').hidden,false,'errors outside dialogs must still use the normal toast');
vm.runInContext('testMenu()',context);
assert.equal(element('modal').open,true);
assert.ok(element('modal-body').innerHTML.includes('data-currency="wallet"'));
assert.ok(element('modal-body').innerHTML.includes('data-currency="coins"'));
assert.ok(element('modal-body').innerHTML.includes('data-action="test-grow-all" disabled'));
vm.runInContext('closeModal(); openSeedWheel(0, 200, 200)',context);
assert.equal(element('seed-wheel').hidden,false);
assert.equal((element('seed-wheel').innerHTML.match(/class="wheel-option/g)||[]).length,5);
assert.ok(element('seed-wheel').innerHTML.includes('data-seed="carrot:coin"'));
assert.ok(!element('seed-wheel').innerHTML.includes('data-seed="carrot:money"'));
vm.runInContext("wheel.kind='voucher';renderSeedWheel()",context);
assert.ok(element('seed-wheel').innerHTML.includes('data-seed="sunflower:voucher"'));
for(const [x,y,index] of [[160,60,0],[255,129,1],[219,241,2],[101,241,3],[65,129,4],[160,160,null],[160,-50,null]]) {
  context.point={x,y};
  assert.equal(vm.runInContext('wheelChoice(point.x,point.y,160,160,320)',context),index);
}
vm.runInContext('closeSeedWheel()',context);
assert.equal(element('seed-wheel').hidden,true);
for(const crop of fixture.catalog) for(let stage=0;stage<3;stage++) {
  context.cropId=crop.id; context.stageNumber=stage;
  const art=vm.runInContext('plantArt(cropId,stageNumber,true)',context);
  assert.ok(art.includes('plant-sway'));
  assert.ok(!/undefined|NaN/.test(art));
  const asset=art.match(/href="(\/assets\/[^\"]+\.png)"/);
  assert.ok(asset,'each growth stage must display its illustrated PNG');
  const png=fs.readFileSync(path.join(root,'public',asset[1]));
  assert.equal(png.subarray(1,4).toString(),'PNG','all displayed crop assets must be real PNGs');
  assert.equal(png.readUInt32BE(16),256);
  assert.equal(png.readUInt32BE(20),256);
}
for(const href of [...element('scene').innerHTML.matchAll(/href="(\/assets\/[^\"]+)"/g)].map(m=>m[1])) {
  assert.ok(fs.existsSync(path.join(root,'public',href)),`missing scenery asset: ${href}`);
}
async function interactionChecks() {
  context.calls=[];
  vm.runInContext('act=async(action,fields)=>{calls.push({action,fields});return null;}',context);
  const plot={dataset:{plot:'0'},closest(selector){return selector==='[data-plot].plot'?this:null;},setPointerCapture(){}};
  const down={target:plot,button:0,pointerId:1,clientX:200,clientY:250,preventDefault(){}};
  for(const callback of handlers.get('pointerdown'))await callback(down);
  assert.equal(element('seed-wheel').hidden,false);
  const end={...down,clientX:295,clientY:219};
  for(const callback of handlers.get('pointermove'))await callback(end);
  for(const callback of handlers.get('pointerup'))await callback(end);
  assert.equal(context.calls.length,1);
  assert.equal(context.calls[0].action,'plant');
  assert.equal(context.calls[0].fields.seed,'carrot:coin');
  assert.equal(context.calls[0].fields.plot,0);
  assert.equal(element('seed-wheel').hidden,true);
  context.calls.length=0;
  for(const callback of handlers.get('pointerdown'))await callback(down);
  for(const callback of handlers.get('pointermove'))await callback({...down,clientX:210,clientY:270});
  for(const callback of handlers.get('pointerup'))await callback({...down,clientX:210,clientY:270});
  assert.equal(context.calls.length,0,'release in center must cancel planting');
  context.fixture.plots[0].plant={crop:'carrot',name:'Cà rốt',kind:'coin',stage:0,needs_water:true};
  await vm.runInContext('activatePlot(0)',context);
  assert.equal(context.calls.length,1);
  assert.equal(context.calls[0].action,'water');
  assert.equal(context.calls[0].fields.plot,0);
  context.calls.length=0;context.fixture.plots[0].plant.needs_water=false;
  await vm.runInContext('activatePlot(0)',context);
  assert.equal(context.calls.length,0,'already watered plant must not submit again');
  context.fixture.plots[0].plant.stage=2;
  context.fixture.plots[0].plant.reward=420;
  await vm.runInContext('activatePlot(0)',context);
  assert.equal(context.calls.length,1,'clicking a mature plant must harvest it');
  assert.equal(context.calls[0].action,'harvest');
  assert.equal(context.calls[0].fields.plot,0);
  context.calls.length=0;
  context.harvestResponse=JSON.parse(JSON.stringify(context.fixture));
  context.harvestResponse.plots[0].plant=null;
  vm.runInContext('act=async(action,fields)=>{calls.push({action,fields});return harvestResponse;}',context);
  await vm.runInContext('harvestPlots(0)',context);
  assert.ok(element('harvest-effects').innerHTML.includes('harvest-crop'),'successful harvest must animate the picked crop');
  assert.ok(element('harvest-effects').innerHTML.includes('transform="translate(447 193)"'),'harvest effect must follow the centered plot');
  assert.ok(element('harvest-effects').innerHTML.includes('+420 xu'));
  element('harvest-effects').innerHTML='';
  vm.runInContext('act=async()=>null;',context);
  await vm.runInContext('harvestPlots(0)',context);
  assert.equal(element('harvest-effects').innerHTML,'','failed harvest must not display success animation');
  context.fixture.plots[1].plant={crop:'watermelon',name:'Dưa hấu',kind:'money',stage:2,reward:18540};
  context.harvestResponse.plots[1].plant=null;
  vm.runInContext('act=async(action,fields)=>{calls.push({action,fields});return harvestResponse;}',context);
  await vm.runInContext('harvestPlots()',context);
  assert.equal(context.calls.at(-1).action,'harvest_all');
  assert.equal((element('harvest-effects').innerHTML.match(/class="harvest-crop"/g)||[]).length,2);
  assert.ok(element('harvest-effects').innerHTML.includes('+1 nông sản'));
  context.fixture.plots.forEach(p=>p.plant=null);
  context.fixture.seeds['carrot:coin']=2;
  vm.runInContext("beginBatchPlant('carrot:coin');addBatchPlot(0);addBatchPlot(0);addBatchPlot(15);addBatchPlot(1);addBatchPlot(2);",context);
  assert.equal(vm.runInContext('seedBatch.plots.join(",")',context),'0,1');
  context.calls.length=0;
  vm.runInContext('act=async(action,fields)=>{calls.push({action,fields});return null;}',context);
  await vm.runInContext('submitBatchPlant()',context);
  assert.equal(context.calls.length,1);
  assert.equal(context.calls[0].action,'plant_many');
  assert.equal(context.calls[0].fields.seed,'carrot:coin');
  assert.equal(context.calls[0].fields.plots.join(','),'0,1');
  vm.runInContext("beginBatchPlant('carrot:coin');cancelBatchPlant()",context);
  assert.equal(vm.runInContext('seedBatch',context),null);
  context.rect={left:0,top:0,width:900,height:600};
  for(const [x,y,want] of [[447,143,0],[527,186,1],[447,401,15],[447,441,null],[0,0,null]]){
    context.point={x,y};assert.equal(vm.runInContext('plotAtPoint(point.x,point.y,rect)',context),want);
  }
  element('query').getBoundingClientRect=()=>({left:0,top:0,width:900,height:600});
  const source={dataset:{seed:'carrot:coin'},disabled:false,closest(selector){return selector==='.wheel-option[data-seed]'?this:null;}};
  const seedDown={target:source,button:0,pointerId:7,clientX:542,clientY:152,preventDefault(){}};
  vm.runInContext('openSeedWheel(0,447,143)',context);
  context.calls.length=0;
  for(const callback of handlers.get('pointerdown'))await callback(seedDown);
  assert.equal(vm.runInContext('seedBatch.plots.length',context),0,'pressing a wheel seed must not select the land behind its icon');
  for(const [x,y] of [[447,143],[527,186],[607,229]]){
    for(const callback of handlers.get('pointermove'))await callback({...seedDown,clientX:x,clientY:y});
  }
  for(const callback of handlers.get('pointerup'))await callback({...seedDown,clientX:607,clientY:229});
  assert.equal(context.calls.length,1,'one drag must submit a single batch request');
  assert.equal(context.calls[0].action,'plant_many');
  assert.equal(context.calls[0].fields.plots.join(','),'0,1');
  context.calls.length=0;
  vm.runInContext('openSeedWheel(0,447,143)',context);
  for(const callback of handlers.get('pointerdown'))await callback(seedDown);
  for(const callback of handlers.get('pointermove'))await callback({...seedDown,clientX:447,clientY:143});
  for(const callback of handlers.get('pointercancel'))await callback({});
  for(const callback of handlers.get('pointerup'))await callback({...seedDown,clientX:447,clientY:143});
  assert.equal(context.calls.length,0,'cancelled seed drag must not consume seeds');
  vm.runInContext('openSeedWheel(0,447,143)',context);
  for(const callback of handlers.get('pointerdown'))await callback(seedDown);
  for(const callback of handlers.get('pointerup'))await callback(seedDown);
  assert.equal(context.calls.length,1,'clicking a seed without dragging must still plant in the selected plot');
  assert.equal(context.calls[0].action,'plant');
  assert.equal(context.calls[0].fields.plot,0);
  context.calls.length=0;
  context.fixture.plots[0].plant={crop:'carrot',name:'Cà rốt',kind:'coin',stage:0,needs_water:true};
  context.fixture.plots[1].plant={crop:'carrot',name:'Cà rốt',kind:'coin',stage:0,needs_water:false};
  context.fixture.plots[2].plant={crop:'strawberry',name:'Dâu tây',kind:'voucher',stage:1,needs_water:true};
  const can={closest(selector){return selector==='#watering-can'?this:null;}};
  const canDown={target:can,button:0,pointerId:9,clientX:700,clientY:80,preventDefault(){}};
  for(const callback of handlers.get('pointerdown'))await callback(canDown);
  for(const [x,y] of [[447,143],[527,186],[607,229]]){
    for(const callback of handlers.get('pointermove'))await callback({...canDown,clientX:x,clientY:y});
  }
  for(const callback of handlers.get('pointerup'))await callback({...canDown,clientX:607,clientY:229});
  assert.equal(context.calls.length,1,'watering can drag must submit a single request');
  assert.equal(context.calls[0].action,'water_many');
  assert.equal(context.calls[0].fields.plots.join(','),'0,2','only thirsty plants should be watered');
  context.calls.length=0;
  for(const callback of handlers.get('pointerdown'))await callback(canDown);
  for(const callback of handlers.get('pointermove'))await callback({...canDown,clientX:447,clientY:143});
  for(const callback of handlers.get('pointercancel'))await callback({});
  assert.equal(context.calls.length,0,'cancelled watering drag must not submit');
  console.log('PASS: seed/watering can drag, thirsty plant filtering, cancel, radial and harvest interactions');
}
interactionChecks().catch(error=>{console.error(error);process.exitCode=1;});
