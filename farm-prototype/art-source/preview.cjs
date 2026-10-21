// Offline art composition only. Uses SVG rasterization, no browser or network.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {execFileSync} = require('node:child_process');
const sharp = require('sharp');
const root = path.resolve(__dirname, '..');
const fixture = JSON.parse(execFileSync(process.argv[2], ['-c',
  "import json,tempfile; from pathlib import Path; from game import Farm; p=Path('tests/.tmp'); p.mkdir(exist_ok=True); t=tempfile.TemporaryDirectory(dir=p); print(json.dumps(Farm(Path(t.name)/'preview.db').state('preview'))); t.cleanup()"],
  {cwd:root,encoding:'utf8'}));
const grapes = process.argv.includes('--grapes');
const elements = new Map();
function element(id) {
  if(!elements.has(id))elements.set(id,{innerHTML:'',hidden:false,addEventListener(){}});
  return elements.get(id);
}
const context=vm.createContext({document:{getElementById:element,addEventListener(){}},
  window:{addEventListener(){}},console,Intl,Date,Math,performance:{now:()=>0},
  setInterval(){},setTimeout(){},fetch:()=>new Promise(()=>{})});
for(const file of ['assets/manifest.js','app.js'])vm.runInContext(fs.readFileSync(path.join(root,'public',file),'utf8'),context);
fixture.plots.forEach((plot,index)=>{
  plot.unlocked=true;
  const item=fixture.catalog[index%5];
  plot.plant=grapes?{crop:'grape',name:'Nho tím',stage:2,needs_water:false}:
    index===15?null:{crop:item.id,name:item.name,stage:Math.floor(index/5),needs_water:index<10};
});
context.fixture=fixture;
vm.runInContext('state=fixture;selected=15;renderScene()',context);
let svg=element('scene').innerHTML;
svg=svg.replace(/href="(\/assets\/[^\"]+)"/g,(_,href)=>`href="data:image/png;base64,${fs.readFileSync(path.join(root,'public',href)).toString('base64')}"`);
svg=svg.replace('viewBox="0 50 900 600"','width="1350" height="900" viewBox="0 50 900 600"');
svg=svg.replace('</svg>','<style>.plot.selected .soil-top{stroke:#a9e447;stroke-width:5}</style></svg>');
const destination=path.join(__dirname,`preview/${grapes?'grapes':'garden'}.png`);
fs.mkdirSync(path.dirname(destination),{recursive:true});
sharp(Buffer.from(svg)).flatten({background:'#f6faf0'}).png().toFile(destination)
  .then(()=>console.log(destination)).catch(error=>{console.error(error);process.exitCode=1});
