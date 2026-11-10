// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import {useBridge} from '@/bridge'
import {getComponent} from '@/services/uiMods/compiler'
import {eventFirer} from '@/services/uiNav'
import useControls from '@/services/controls'
import {setFocus} from '@/services/uiNavFocus'
const sleep=ms=>new Promise(r=>setTimeout(r,ms))
const assert=(ok,message)=>{if(!ok)throw Error(message)}
async function until(check,message){for(let i=0;i<100;i++){if(check())return;await sleep(100)}throw Error(message)}
const visible=e=>e&&e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'
export function onLoad(){
 const {api,events}=useBridge()
 const lua=code=>new Promise(resolve=>api.engineLua('(function() '+code+' end)()',resolve))
 events.on('HotwTabNavigationTest',async()=>{
  const result={success:false,compiled:[],layouts:[],nativeTabs:[]};let host
  const recent=[...useControls().lastDevices],devices=recent.filter(name=>!name.startsWith('keyboard')&&!name.startsWith('mouse'))
  try{
   for(const name of ['HotwSlider','HotwStickSurface','HotwAxes','CalibrationMain','FeetCalibration','LeverCalibration','CharacterPanel','CharacterColors','ColorWheel','ScaleControl']){
    const c=await getComponent('/ui/ui-vue/mods/hotw/'+name+'.vue');assert(!c.error&&c.component,name+': '+c.error);result.compiled.push(name)
   }
   const panel=()=>[...document.querySelectorAll('.hotw-panel')].find(visible)
   const button=text=>[...document.querySelectorAll('button')].find(e=>visible(e)&&e.textContent.includes(text))
   async function open(){await window.bngVue.gotoGameState('pause');await sleep(600);if(!panel())button('Mods')?.click();await until(()=>panel()||button('HOTW Settings'),'Mods category missing');if(!panel())button('HOTW Settings').click();await until(panel,'Panel missing');host=panel();await sleep(600)}
   await open()
   assert(host.querySelector('.hotw-version').textContent.trim()==='v0.6.0 beta','UI version mismatch')
   assert(await lua("return jsonReadFile('/mod_info/handsonthewheel/info.json').version")==='0.6.0','Package version mismatch')
   const selected=()=>host.querySelector('[role="tab"][aria-selected="true"]')?.dataset.hotwTab
   const ready=()=>!host.querySelector('[data-hotw-tab="arms"]').disabled
   const sections=()=>[...host.querySelectorAll('h3[data-hotw-section]')].filter(visible)
   const section=id=>sections().find(e=>e.dataset.hotwSection===id)
   async function expand(id){const h=section(id);assert(h,'Missing section: '+id);h.scrollIntoView({block:'center'});await sleep(100)}
   async function select(tab){host.querySelector('[data-hotw-tab="'+tab+'"]').click();await until(ready,'Tab busy');await sleep(120);assert(selected()===tab,'Tab not selected: '+tab)}
   async function ui(name){eventFirer(name)(1);await sleep(70);eventFirer(name)(0);await sleep(150)}
   async function axis(name,value,hold=180){eventFirer(name)(value);await sleep(hold);eventFirer(name)(0);await sleep(160)}
   async function key(direction,expected){await until(ready,'Keyboard stayed busy');const action=direction===1?'hotw_tab_next':'hotw_tab_previous';await lua('ActionMap.triggerBindingByNameDigital("'+action+'",true,os.clockhp());ActionMap.triggerBindingByNameDigital("'+action+'",false,os.clockhp());return true');await until(()=>selected()===expected,'Q/E did not select '+expected);result.nativeTabs.push(expected)}
   assert(sections().length===3,'Body sections missing')
   assert(host.querySelector('.hotw-section-links'),'Category jump strip missing')
   await key(1,'hands');await key(1,'feet');await key(1,'character')
   assert(sections().map(e=>e.querySelector(':scope > span:not(.hotw-icon)')?.textContent.trim()).join(',')==='Characters,Passengers,Visibility,Animation,Colors','Character sections not independently accessible')
   await key(1,'debug');await key(1,'arms')
   for(const width of [480,360,320,280]){
    host.style.width=width+'px';host.style.maxWidth=width+'px'
    for(const tab of ['arms','hands','feet','debug','character']){
     await select(tab)
     await sleep(120);const scroll=host.querySelector('.hotw-scroll')
     assert(scroll.scrollWidth<=scroll.clientWidth+2,'Overflow at '+width+' in '+tab)
    }
    result.layouts.push(width)
   }
   host.style.width='480px';host.style.maxWidth='480px';await select('arms');await expand('posture')
   result.devices=devices
   events.emit('RecentDevicesChanged',[devices[0]||'xinput0','keyboard0','mouse0']);await sleep(300)
   assert(host.classList.contains('hotw-controller'),'Device change did not update HOTW')
   const tabFocus=host.querySelector('[data-hotw-tab="hands"]')
   setFocus(tabFocus,true,false);await sleep(100)
   const tabStyle=getComputedStyle(tabFocus),tabFrame=getComputedStyle(tabFocus,'::before')
   assert(tabStyle.outlineStyle==='none'&&(tabFrame.display==='none'||tabFrame.content==='none'),'Top tab has an extra focus border')
   assert(tabStyle.backgroundColor==='rgba(255, 255, 255, 0.05)','Top tab lost its original hover background: '+tabStyle.backgroundColor)
   result.tabHoverStyle=true
   result.bindings=[...host.querySelectorAll('.hotw-tab-hint')].map(e=>e.innerHTML)
   result.controllerHardwareBindings=result.bindings.every(x=>x.includes('binding'))
   section('posture').focus();
   await axis('subtab_r',.1);assert(selected()==='arms','Trigger deadzone changed tab')
   eventFirer('subtab_r')(.7);await sleep(150);eventFirer('subtab_r')(.9);await sleep(150)
   assert(selected()==='hands','Held trigger skipped tabs');eventFirer('subtab_r')(0);await sleep(150)
   await ui('subtab_l');
   await ui('subtab_r');await until(()=>selected()==='hands','Controller right tab failed')
   await ui('subtab_l');await until(()=>selected()==='arms','Controller left tab failed');result.controllerTabs=true
   await expand('posture')
   let width=host.querySelector('[aria-label="Elbow width"]')
   assert(width?.classList.contains('bng-slider-container'),'Not using native BngSlider')
   let range=width.querySelector('input[type="range"]')
   range.focus();await ui('ok');await ui('subtab_r')
   await until(()=>selected()==='hands','RT blocked by native slider scope')
   await ui('subtab_l');await until(()=>selected()==='arms','LT failed after native slider')
   await expand('posture');width=host.querySelector('[aria-label="Elbow width"]');range=width.querySelector('input[type="range"]')
   const before=Number(range.value)
   width.scrollIntoView({block:'center'});range.focus();await sleep(150);await axis('focus_lr',.9)
   assert(Number(range.value)>before,'Analog did not move native slider')
   const focused=()=>document.activeElement
   await axis('focus_ud',-1)
   assert(focused()!==range,'Horizontal slider trapped vertical analog navigation')
   result.analogNavigation=[]
   for(const value of [1,-1,1,-1]){
    const previous=focused();await axis('focus_ud',value)
    result.analogNavigation.push({value,changed:focused()!==previous,focus:focused()?.getAttribute('aria-label')||focused()?.className})
   }
   assert(result.analogNavigation.some(x=>x.changed),'Analog up/down never moved menu focus')
   host.querySelector('[aria-label="Apply elbow width"]').click();await until(ready,'Apply stayed busy')
   result.controllerSlider=true
   // Lua normalizes positions to five decimals; a late preview reply may
   // round the dot by less than .002 percent after the input has stopped.
   const point=e=>[parseFloat(e.style.left),parseFloat(e.style.top)]
   const near=(e,p)=>point(e).every((v,i)=>Math.abs(v-p[i])<.005)
   result.grids=[]
   for(const [tab,label]of [['arms','Enable editing'],['hands','Enable editing'],['feet','Enable foot editing']]){
    await select(tab);await expand('position')
    ;[...host.querySelectorAll('[aria-label="'+label+'"]')].find(visible).click()
    await until(()=>visible(host.querySelector('.hotw-editor-footer'))&&ready(),'Editor did not start: '+tab)
    if(tab==='arms'){
     events.emit('RecentDevicesChanged',[devices[0]||'xinput0','keyboard0','mouse0']);await sleep(150)
     result.controlHighlights=[]
     const candidates=[host.querySelector('[aria-label="Body edit mode"]'),host.querySelector('[aria-label="Fine body adjustment"]'),[...host.querySelector('.hotw-editor-footer').querySelectorAll('button')].find(e=>e.textContent.trim()==='Cancel')]
     for(const element of candidates){
      assert(element&&!element.hasAttribute('disabled'),'Highlight control unavailable')
      element.scrollIntoView({block:'center'});setFocus(element,true,false);await sleep(100)
      const style=getComputedStyle(element),overlay=getComputedStyle(element,'::before')
      assert(style.outlineStyle==='none','Custom outline duplicates the native frame: '+element.className)
      assert(overlay.display!=='none'&&overlay.content!=='none'&&overlay.borderTopStyle==='solid'&&parseFloat(overlay.borderTopWidth)===2&&parseFloat(overlay.top)<=-4&&parseFloat(overlay.left)<=-4,'Missing spaced native focus frame: '+element.className+' '+JSON.stringify({display:overlay.display,content:overlay.content,border:overlay.border,top:overlay.top,left:overlay.left}))
      result.controlHighlights.push(element.getAttribute('aria-label')||element.textContent.trim())
     }
     candidates[0].scrollIntoView({block:'center'});setFocus(candidates[0],true,false);await sleep(150)
     await lua("screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_options','png');return true");await sleep(300)
    }
    const grid=[...host.querySelectorAll('.hotw-grid')].find(visible),dot=grid.querySelector('.hotw-point')
    assert(grid,'Controller grid missing in '+tab)
    grid.scrollIntoView({block:'center'});grid.focus();await ui('ok')
    await until(()=>grid.dataset.hotwStickActive==='true','OK did not enter '+tab+' grid')
    const start={x:parseFloat(dot.style.left),y:parseFloat(dot.style.top)},scroll=host.querySelector('.hotw-scroll').scrollTop
    await axis('focus_lr',.8,260);await axis('focus_ud',.8,260)
    const moved={x:parseFloat(dot.style.left),y:parseFloat(dot.style.top)}
    assert(moved.x>start.x+.1&&moved.y<start.y-.1,'Analog did not move grid dot in both axes: '+tab+JSON.stringify({start,moved}))
    assert(focused()===grid,'Grid gesture moved menu focus')
    assert(Math.abs(host.querySelector('.hotw-scroll').scrollTop-scroll)<3,'Grid gesture scrolled menu')
    const stopped=point(dot);await sleep(180);assert(near(dot,stopped),'Dot drifted after stick release: '+JSON.stringify({stopped,after:point(dot)}))
    eventFirer('focus_lr')(.8);await sleep(160);const right=parseFloat(dot.style.left);eventFirer('focus_lr')(-.8);await sleep(160);eventFirer('focus_lr')(0);await sleep(160)
    assert(parseFloat(dot.style.left)<right-.1,'Stick reversal required a neutral sample')
     await axis('focus_r',1,120)
     const released=point(dot);await sleep(180)
     assert(near(dot,released),'D-pad release left grid moving: '+JSON.stringify({released,after:point(dot)}))
     await axis('focus_lr',.1,100)
     assert(near(dot,released),'Stick deadzone allowed grid drift')
    await ui('back');assert(grid.dataset.hotwStickActive==='false','Back did not leave grid')
    const depth=[...host.querySelectorAll('.hotw-axes')].filter(visible)[0],native=depth.querySelector('.hotw-native-slider'),input=native.querySelector('input')
    const g=grid.getBoundingClientRect(),r=native.getBoundingClientRect()
    assert(r.height>r.width*2&&r.left>g.right-2,'Depth slider is not vertical beside grid')
    grid.focus();await ui('ok');await until(()=>grid.dataset.hotwStickActive==='true','Grid reentry failed')
    input.focus();await sleep(200)
    assert(focused()===input&&grid.dataset.hotwStickActive==='false','Leaving grid stole focus back from next control')
    const d0=Number(input.value);await axis('focus_ud',.8,120)
    assert(Number(input.value)>d0,'Vertical slider did not respond to analog up')
    await ui('back')
    const footer=host.querySelector('.hotw-editor-footer')
    await ui('subtab_r');assert(selected()===tab,'Controller discarded active editing')
    ;[...footer.querySelectorAll('button')].find(e=>e.textContent.trim()==='Cancel').click();await until(()=>!visible(footer)&&ready(),'Cancel failed')
    result.grids.push({tab,start,moved,vertical:true})
   }
   result.editorProtected=true
   await lua("screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_controller','png');return true");await sleep(500)
   await select('character')
   events.emit('RecentDevicesChanged',[devices[0]||'xinput0','keyboard0','mouse0']);await sleep(200)
   assert(host.classList.contains('hotw-controller'),'Character test lost controller input mode')
   const cards=[...host.querySelectorAll('.hotw-character-card')].filter(visible)
   cards[0].scrollIntoView({block:'center'});cards[0].focus();await sleep(220)
   assert(cards[0].classList.contains('is-focused'),'Character focus highlight missing')
   const focusedStyle=getComputedStyle(cards[0]);
   assert(focusedStyle.backgroundColor==='rgb(43, 48, 57)'&&focusedStyle.outlineStyle==='none','Controller character highlight differs from mouse hover: '+JSON.stringify({background:focusedStyle.backgroundColor,outline:focusedStyle.outlineStyle,host:host.className}))
   const frame=getComputedStyle(cards[0],'::before')
   assert(frame.display==='none'||frame.content==='none','Duplicate native focus frame remains')
   await lua("screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_character','png');return true");await sleep(300)
   await axis('focus_lr',1)
   const next=focused()?.closest('.hotw-character-card')
   assert(next&&next!==cards[0]&&next.classList.contains('is-focused'),'Analog character focus did not move/highlight')
   assert(host.querySelector('.hotw-character-card.selected[aria-pressed="true"]'),'Applied character marker missing')
   result.characterFocus=true
   await expand('colors')
   const disc=[...host.querySelectorAll('.hotw-color-disc')].find(visible),dot=disc.querySelector('.hotw-color-dot')
   assert(disc,'Color disc hidden for controller')
   disc.scrollIntoView({block:'center'});disc.focus();await ui('ok');await until(()=>disc.dataset.hotwStickActive==='true','OK did not enter color disc')
   const c0=dot.getAttribute('style'),x=parseFloat(dot.style.left)>50?-.8:.8,y=parseFloat(dot.style.top)>50?.8:-.8
   await axis('focus_lr',x,240);await axis('focus_ud',y,240)
   assert(dot.getAttribute('style')!==c0&&focused()===disc,'Analog did not move color point in place')
   const neutral=dot.getAttribute('style');await sleep(180);assert(dot.getAttribute('style')===neutral,'Color point drifted')
   await ui('back');assert(disc.dataset.hotwStickActive==='false','Back did not exit color disc')
   result.colorStick=true
   events.emit('RecentDevicesChanged',['keyboard0','mouse0']);await sleep(300)
   assert(!host.classList.contains('hotw-controller'),'Keyboard hints did not return')
   await window.bngVue.gotoGameState('play');await sleep(600)
   assert(!(await lua('return require("hotw/tabInput").isEnabled()')),'Key map leaked into driving')
   await open();await key(1,'hands');await key(-1,'arms');result.reopen=true
   await lua("screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_keyboard','png');return true");await sleep(500)
   events.emit('RecentDevicesChanged',[devices[0]||'xinput0','keyboard0','mouse0']);await sleep(150)
   host.querySelector('[data-hotw-tab="arms"]').focus();await ui('tab_l')
   await until(()=>!panel(),'LB did not return control to the game main categories')
   result.gameBumper=true
   await window.bngVue.gotoGameState('play');await sleep(500)
   result.success=true
  }catch(e){result.error=String(e);result.text=host?.textContent?.slice(0,600);result.focus=document.activeElement?.outerHTML;result.activeGrids=[...host?.querySelectorAll('[data-hotw-stick-active]')||[]].filter(visible).map(e=>({active:e.dataset.hotwStickActive,html:e.outerHTML.slice(0,600)}))}
  finally{events.emit('RecentDevicesChanged',recent)}
  const payload=JSON.stringify(result);let eq='=';while(payload.includes(']'+eq+']'))eq+='='
  api.engineLua('extensions.hotwTabTest.uiResult(jsonDecode(['+eq+'['+payload+']'+eq+']))')
 })
}
