# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Mount the actual Vue templates and test physical Q/E with focus outside HOTW."""
from pathlib import Path
import json,re,subprocess

root=Path(__file__).resolve().parents[1]
ui=root/'mod/ui/ui-vue/mods/hotw'
names=('CalibrationMain','CharacterPanel','CharacterColors','HotwIcon')
sources={name:(ui/(name+'.vue')).read_text(encoding='utf-8')for name in names}
templates={name:text.split('<template>',1)[1].split('<script setup>',1)[0].rsplit('</template>',1)[0]for name,text in sources.items()}
scripts={name:re.sub(r'^import .*$', '',text.split('<script setup>',1)[1].split('</script>',1)[0],flags=re.M)for name,text in sources.items()}
bindings={name:sorted(set(re.findall(r'\b[A-Za-z_$][\w$]*\b',text))-{'name'})for name,text in sources.items()}
css='\n'.join(re.search(r'<style(?: scoped)?>(.*?)</style>',text,re.S)[1]for text in sources.values())
output=root/'experiments/tab-navigation-20261024'
output.mkdir(parents=True,exist_ok=True)
code=r'''
const fs=require('fs'),assert=require('node:assert/strict');
const {chromium}=require('C:/Users/mathe/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});
 try{
 const page=await browser.newPage({viewport:{width:1000,height:850}}),errors=[];
 page.on('pageerror',e=>errors.push(String(e)));
 await page.setContent('<style>:root{--fnt-defs:Arial}body{background:#131820;color:white;font-family:Arial}#host{width:480px;background:#1e232b}button{font:inherit}kbd{display:inline-block;border:1px solid #adb3bb;border-bottom-width:3px;border-radius:3px;padding:0 4px;font:600 12px monospace}</style><input id="outside" placeholder="Outside HOTW"><div id="host"></div>');
 await page.addScriptTag({path:'G:/SteamLibrary/steamapps/common/BeamNG.drive/ui/lib/ext/vue3/vue.global.js'});
 await page.addStyleTag({content:CSS});
 await page.evaluate(({templates,scripts,bindings})=>{
  Object.assign(window,Vue);
  window.defineExpose=()=>{};
  window.waitingCatalog=[];window.colorReads=0;
  window.useBridge=()=>({api:{engineLua(source,callback){
   const name=source.match(/extensions\.hotw\.(\w+)/)[1];
   if(name==='getCharacters'){waitingCatalog.push(callback);return}
   if(name==='getCharacterColors'){colorReads++;callback({success:true,character:'default',available:{clothing:true,skin:true},values:{clothing:{hue:0,strength:0,lightness:0},skin:{hue:0,strength:0,lightness:0}}});return}
   callback({success:true,available:true,key:'wheel',vehicleKey:'vehicle',values:{}})
  }},events:{emit(){},on(){},off(){}}});
  window.ACCENTS={};
  const stub={template:'<div />'};
  window.BngButton={props:['disabled'],template:'<button :disabled="disabled"><slot/></button>'};
  window.BngSwitch={props:['modelValue','disabled'],template:'<input type="checkbox" :checked="modelValue" :disabled="disabled">'};
  window.BngBinding={props:['viewerObj'],template:'<span class="binding-wrapper"><kbd>{{viewerObj.control}}</kbd></span>'};
  for(const name of ['HotwSelect','FeetCalibration','LeverCalibration','DebugValues','ScaleControl','ColorWheel'])window[name]=stub;
  function component(name,props=[],emits=[]){
   const setup=new Function('properties','context','const defineProps=()=>properties,defineEmits=()=>context.emit;'+scripts[name]+';const exposed={};for(const name of '+JSON.stringify(bindings[name])+'){try{exposed[name]=eval(name)}catch{}}return exposed');
   return {template:templates[name],props,emits,setup(properties,context){const values=setup(properties,context);const local=Vue.getCurrentInstance().type.components;for(const key of ['SettingRow','PlacementRow'])if(values[key])local[key]=values[key];return values},components:{BngBinding,BngButton,BngSwitch,HotwIcon:window.HotwIcon,CharacterColors:window.CharacterColors,CharacterPanel:window.CharacterPanel,HotwSelect,FeetCalibration,LeverCalibration,DebugValues,ScaleControl,ColorWheel}};
  }
  window.HotwIcon=component('HotwIcon',['name']);
  window.CharacterColors=component('CharacterColors',['character','disabled'],['busy']);
  window.CharacterPanel=component('CharacterPanel',['disabled'],['busy']);
  window.app=Vue.createApp(component('CalibrationMain'));app.mount('#host');
 },{templates:TEMPLATES,scripts:SCRIPTS,bindings:BINDINGS});
 const selected=()=>page.locator('[role="tab"][aria-selected="true"]').innerText();
 await page.locator('[role="tab"]').first().waitFor();
 assert.equal((await selected()).trim(),'Body');
 // Before the player focuses a control, keyboard events target document.body.
 await page.locator('#outside').evaluate(e=>e.blur());
 await page.keyboard.press('e');assert.equal((await selected()).trim(),'Hands');
 await page.keyboard.press('q');assert.equal((await selected()).trim(),'Body');
 // A game input handler below window capture cannot swallow the shortcut.
 await page.evaluate(()=>document.addEventListener('keydown',e=>e.stopPropagation()));
 await page.locator('#outside').focus();await page.keyboard.type('qe');
 assert.equal(await page.locator('#outside').inputValue(),'qe');assert.equal((await selected()).trim(),'Body');
 await page.locator('#outside').evaluate(e=>e.blur());await page.keyboard.press('q');assert.equal((await selected()).trim(),'Settings');
 const hints=page.locator('.hotw-tab-hint');assert.equal(await hints.count(),2);
 assert(await hints.evaluateAll(xs=>xs.every(x=>x.tagName==='SPAN'&&x.tabIndex===-1&&getComputedStyle(x).pointerEvents==='none')));
 for(const hint of await hints.all()){await hint.dispatchEvent('click');assert.equal((await selected()).trim(),'Settings')}
 await page.getByRole('button',{name:'General',exact:true}).waitFor();
 assert.equal(await page.locator('[aria-label="Enable mod"]').count(),1);
 assert.equal(await page.locator('[aria-label="Enable motion blur mask"]').count(),1);
 assert.equal(await page.locator('[aria-label="Limit limb stretching"]').count(),1);
 assert(await page.getByText('Keep arms and legs within their natural reach.',{exact:true}).isVisible());
 assert(!(await page.locator('[aria-label="Limit limb stretching"]').isChecked()));
 await page.getByRole('tab',{name:'Character',exact:true}).click();
 await page.locator('.hotw-section-links button').nth(1).waitFor();
 assert.deepEqual(await page.locator('.hotw-section-links button').evaluateAll(xs=>xs.map(x=>x.getAttribute('aria-label'))),['Characters','Colors']);
 assert.equal(await page.evaluate(()=>waitingCatalog.length),1);
 assert.equal(await page.evaluate(()=>colorReads),0,'Colors loaded before the selected character was known');
 await page.screenshot({path:OUTPUT+'/wide.png'});
 await page.evaluate(()=>waitingCatalog.shift()({success:true,characters:[{id:'default',name:'Original Driver'}],selected:'default'}));
 await page.locator('.hotw-character-card').waitFor();assert.equal(await page.evaluate(()=>colorReads),1);
 assert.equal(await page.locator('[data-hotw-section="colors"]').count(),1);
 await page.getByRole('button',{name:'Colors',exact:true}).click();
 assert.equal(await page.evaluate(()=>document.activeElement.dataset.hotwSection),'colors');
 // Verify the tab names and both keyboard hints remain inside the panel.
 for(const width of [480,360,320]){
  await page.setViewportSize({width:width+20,height:850});await page.locator('#host').evaluate((e,w)=>e.style.width=w+'px',width);
  const layout=await page.locator('.hotw-tab-navigation').evaluate(e=>({width:e.clientWidth,scroll:e.scrollWidth,labels:[...e.querySelectorAll('[role="tab"]')].map(b=>{const s=b.querySelector('span');return {width:s.clientWidth,scroll:s.scrollWidth}})}));
  assert(layout.scroll<=layout.width+1,JSON.stringify({width,layout}));
  assert(layout.labels.every(s=>s.scroll<=s.width+1),JSON.stringify({width,layout}));
 }
 await page.screenshot({path:OUTPUT+'/compact.png'});
 await page.getByRole('tab',{name:'Settings',exact:true}).click();
 await page.getByRole('button',{name:'General',exact:true}).waitFor();
 assert.equal(await page.locator('[data-hotw-section="general"] svg path').count(),2,'General gear icon missing');
 assert(await page.locator('.hotw-tabs button').evaluateAll(xs=>xs.every(e=>parseFloat(getComputedStyle(e).fontSize)>=13)),'Tab text is still too small');
 await page.screenshot({path:OUTPUT+'/general.png'});
 await page.evaluate(()=>{app.unmount();window.qeConsumed=false;window.addEventListener('keydown',e=>qeConsumed=e.defaultPrevented)});
 await page.keyboard.press('e');assert.equal(await page.evaluate(()=>qeConsumed),false,'Shortcut leaked after unmount');
 assert.deepEqual(errors,[]);
 console.log('PASS: actual mounted templates, browser Q/E from outside focus, text entry, visual-only SVG hints, immediate Characters/Colors before catalog, color read ordering, responsive tab layout, and listener cleanup.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
'''
for key,value in {'CSS':css,'TEMPLATES':templates,'SCRIPTS':scripts,'BINDINGS':bindings,'OUTPUT':output.as_posix()}.items():
    code=code.replace(key,json.dumps(value))
subprocess.run(['node'],input=code,text=True,check=True)
