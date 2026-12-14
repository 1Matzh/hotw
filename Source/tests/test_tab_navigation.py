# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Actual SFC setup code with the game's Vue: hidden reads cannot lock navigation."""
from pathlib import Path
import json
import subprocess

root=Path(__file__).resolve().parents[1]
ui=root/'mod/ui/ui-vue/mods/hotw'
sources={name:(ui/(name+'.vue')).read_text(encoding='utf-8')for name in ('CalibrationMain','CharacterPanel','LeverCalibration')}
scripts={name:text.split('<script setup>',1)[1].split('</script>',1)[0]for name,text in sources.items()}
code=r'''
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const vueContext={console:{info(){},warn(){},log(){}},setTimeout,clearTimeout};
vm.createContext(vueContext);vm.runInContext(fs.readFileSync(VUE,'utf8'),vueContext);
const Vue=vueContext.Vue;
function setup(name,exports,properties={}){
 const mounted=[],unmounted=[],emitted=[],requests=[],timers=new Map();let serial=0;
 const call=(method,callback)=>{
  requests.push({method,callback});
  if(method==='getPedalSettings')callback({success:true,available:false});
  if(method==='getPassengers')callback({success:true,seats:[],allowed:{},rows:0});
 };
 const context={...Vue,console,Promise,JSON,Math,performance,
  BngBinding:{},BngButton:{},BngSwitch:{},ACCENTS:{},HotwIcon:{},HotwSelect:{},FeetCalibration:{},LeverCalibration:{},CharacterPanel:{},DebugValues:{},ScaleControl:{},CharacterColors:{},
  window:{getComputedStyle:host=>({visibility:host.hidden?'hidden':'visible'})},document:{activeElement:null,querySelector:()=>null},
  onMounted:f=>mounted.push(f),onBeforeUnmount:f=>unmounted.push(f),provide(){},
  inject:key=>key==='hotwMenuPlayer'?Vue.ref(0):()=>method=>new Promise(resolve=>call(method,resolve)),
  t:text=>text,useHotwLanguage:()=>Vue.ref({locale:'en-US'}),useUINavState:()=>({isControllerUsed:Vue.ref(false)}),
  useScopedNav:()=>({isActiveScope:()=>false}),setHotwLanguage(){},
  defineProps:()=>Vue.reactive(properties),defineEmits:()=>(...args)=>emitted.push(args),defineExpose(){},
  setTimeout(f){timers.set(++serial,f);return serial},clearTimeout(id){timers.delete(id)},
  setInterval(){return 1},clearInterval(){},requestAnimationFrame:f=>{f();return 1},cancelAnimationFrame(){},
  useBridge:()=>({api:{engineLua(source,callback){call(source.match(/extensions\.hotw\.(\w+)/)[1],callback)}},events:{emit(){},on(){},off(){}}})
 };
 vm.createContext(context);
 const source=SCRIPTS[name].replace(/^import .*$/gm,'');
 vm.runInContext(source+'\nglobalThis.test={'+exports+'}',context,{filename:name+'.vue'});
 return {state:context.test,props:Vue.reactive(properties),mounted,unmounted,emitted,requests,timers};
}
async function settle(){for(let i=0;i<8;i++)await Vue.nextTick()}
function key(value,ctrl=false){return {key:value,ctrlKey:ctrl,altKey:false,metaKey:false,isComposing:false,defaultPrevented:false,preventDefault(){this.defaultPrevented=true},stopPropagation(){this.stopped=true}}}
(async()=>{
 const main=setup('CalibrationMain','tab,handTarget,session,feetBusy,characterBusy,leverBusy,sizeBusy,actionBusy,switchingHandTarget,navigationBusy,tabDisabled,selectTab,moveTab,tabShortcut,nativeTabInput,tabKeys,tabList,panel');
 const s=main.state;
 s.characterBusy.value=true;s.feetBusy.value=true;s.leverBusy.value=true;
 assert.equal(s.tab.value,'arms');assert.equal(s.navigationBusy.value,false,'Hidden panel busy flags trapped Body');
 s.selectTab('hands');assert.equal(s.tab.value,'hands');assert.equal(s.navigationBusy.value,false,'Hidden lever blocked steering-wheel page');
 s.handTarget.value='lever';assert.equal(s.navigationBusy.value,true,'An active lever operation must stay protected');
 s.leverBusy.value=false;s.feetBusy.value=false;s.characterBusy.value=false;s.handTarget.value='wheel';
 s.selectTab('arms');await settle();
 let focused=0;s.tabList.value={querySelector(){return {focus(){focused++}}}};
 s.panel.value={getClientRects:()=>[{}]};
 const expected=['hands','feet','character','debug','arms'];
 for(const tab of expected){const event=key('e');s.tabShortcut(event);await settle();assert.equal(s.tab.value,tab);assert(event.defaultPrevented&&event.stopped)}
 s.tabShortcut(key('Q'));await settle();assert.equal(s.tab.value,'debug');assert(focused>=6);
 s.tabKeys(key('Home'));await settle();assert.equal(s.tab.value,'arms');
 s.tabKeys(key('ArrowLeft'));await settle();assert.equal(s.tab.value,'debug');
 s.tabKeys(key('ArrowRight'));await settle();assert.equal(s.tab.value,'arms');
 const ordinary=key('ArrowRight');s.tabShortcut(ordinary);assert.equal(ordinary.defaultPrevented,false,'Grid arrows intercepted');
 for(const busy of [s.actionBusy,s.sizeBusy,s.switchingHandTarget]){busy.value=true;s.selectTab('feet');s.tabShortcut(key('e'));assert.equal(s.tab.value,'arms');busy.value=false}
 for(const extra of [{target:{closest:()=>true}},{repeat:true},{ctrlKey:true},{altKey:true},{metaKey:true},{isComposing:true}]){const event=Object.assign(key('e'),extra);s.tabShortcut(event);assert.equal(s.tab.value,'arms');assert(!event.defaultPrevented)}
 s.panel.value.hidden=true;const hidden=key('e');s.tabShortcut(hidden);assert.equal(s.tab.value,'arms');assert(!hidden.defaultPrevented);
 s.panel.value={getClientRects:()=>[]};s.tabShortcut(key('e'));assert.equal(s.tab.value,'arms');
 s.panel.value={getClientRects:()=>[{}]};
 s.session.value=7;assert.equal(s.tabDisabled('character'),false);s.selectTab('character');assert.equal(s.tab.value,'arms','Editing session was discarded by tab navigation');s.tabShortcut(key('e'));assert.equal(s.tab.value,'arms','Q/E bypassed unsaved-edit protection');s.session.value=null;
 await new Promise(resolve=>setTimeout(resolve,160));
 s.nativeTabInput(1);await settle();assert.equal(s.tab.value,'hands','Native bridge event did not change the tab');
 s.tabShortcut(key('e'));await settle();assert.equal(s.tab.value,'hands','Native plus DOM event moved two tabs');
 s.nativeTabInput(-1);await settle();assert.equal(s.tab.value,'arms');
 // A catalog callback that never arrives must leave navigation available and
 // eventually expose Try again, rather than holding the parent's busy flag.
 const chars=setup('CharacterPanel','characters,selected,busy,failed,load,select',{disabled:false});
 chars.mounted.forEach(f=>f());assert.equal(chars.state.busy.value,true);assert(!chars.emitted.some(([name,value])=>name==='busy'&&value));
 assert.equal(chars.requests[0].method,'refreshCharacterDownloads');
 for(const timeout of [...chars.timers.values()])timeout();await settle();
 assert.equal(chars.state.failed.value,true);assert.equal(chars.state.busy.value,false);
 const retry=chars.state.load();chars.requests.at(-1).callback({success:true,characters:[{id:'default'}],selected:'default'});await retry;
 assert.equal(chars.state.characters.value.length,1);assert.equal(chars.state.failed.value,false);
 const change=chars.state.select({id:'ada'});await settle();
 assert(chars.emitted.some(([name,value])=>name==='busy'&&value),'Model changes lost their navigation guard');
 chars.requests.at(-1).callback({success:true,characters:[{id:'ada'}],selected:'ada'});await change;
 assert.equal(chars.emitted.at(-1)[1],false);
 chars.unmounted.forEach(f=>f());assert.equal(chars.emitted.at(-1)[1],false,'Unmount leaked busy state');
 const props={active:false,disabled:false,keepSession:false};
 const lever=setup('LeverCalibration','busy,dragging',props);
 lever.props.disabled=true;await settle();assert(!lever.emitted.some(([name,value])=>name==='busy'&&value),'Hidden lever echoed parent disabled as its own work');
 lever.state.busy.value=true;await settle();assert.equal(lever.emitted.at(-1)[1],true);
 lever.state.busy.value=false;await settle();assert.equal(lever.emitted.at(-1)[1],false);
})().catch(e=>{console.error(e);process.exitCode=1});
'''
code=code.replace('SCRIPTS',json.dumps(scripts)).replace('VUE',json.dumps('G:/SteamLibrary/steamapps/common/BeamNG.drive/ui/lib/ext/vue3/vue.global.js'))
subprocess.run(['node'],input=code,text=True,check=True)
main=sources['CalibrationMain']
assert '<CharacterPanel v-if="tab===\'character\'"'in main,'Catalog still mounts invisibly on Body'
assert ':title="section.label"'not in main and ':aria-label="section.label"'in main
assert '<CharacterColors v-if="characters.length"'in sources['CharacterPanel']
assert 'data-hotw-section="colors"'in sources['CharacterPanel'],'Colors heading still waits for the catalog'
assert "window.addEventListener('keydown',tabShortcut,true)"in main
assert "window.removeEventListener('keydown',tabShortcut,true)"in main
assert "events.on('HotwTabInput',nativeTabInput)"in main
assert "events.off('HotwTabInput',nativeTabInput)"in main
assert 'name="key-q"'in main and 'name="key-e"'in main
print('PASS: real Vue navigation, Q/E cycling without panel focus, text/modifier/repeat/hidden guards, catalog timeout/retry, immediate Colors heading, and owned lever busy state.')
