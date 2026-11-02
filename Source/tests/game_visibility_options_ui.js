// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import {nextTick} from 'vue'
import {getComponent} from '@/services/uiMods/compiler'
import {useBridge} from '@/bridge'
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms))
const stable=value=>JSON.stringify(value&&typeof value==='object'?Object.keys(value).sort().map(k=>[k,stable(value[k])]):value)
async function until(check){for(let i=0;i<100;i++){if(check())return;await sleep(100)}throw Error('Settings UI timed out')}
export function onLoad(){
 const {api,events}=useBridge()
 events.on('HotwVisibilityOptionsTest',async()=>{
  const result={success:false}
  try{
   const component=await getComponent('/ui/ui-vue/mods/hotw/CalibrationMain.vue')
   if(component.error||!component.component)throw Error(component.error||'Settings failed to compile')
   await window.bngVue.gotoGameState('pause');await sleep(700)
   const visible=e=>e&&e.getBoundingClientRect().height>0
   const button=text=>[...document.querySelectorAll('button')].find(e=>visible(e)&&e.textContent.includes(text))
   const panel=()=>[...document.querySelectorAll('.hotw-panel')].find(visible)
   if(!panel()){button('Mods')?.click();await until(()=>panel()||button('HOTW Settings'))}
   if(!panel())button('HOTW Settings')?.click()
   await until(panel);const host=panel()
   const body=[...host.querySelectorAll('.hotw-tabs button')].find(e=>e.textContent.trim()==='Body');body.click();await nextTick()
   await until(()=>host.textContent.includes('Upper body'))
   for(const label of ['Upper body','Lower body','Official driver','Head follows camera'])if(!host.textContent.includes(label))throw Error('Missing '+label)
   const binding=host.__vueParentComponent?.setupState
   if(!binding?.interfaceSettings)throw Error('Interface bindings missing')
   const engine=command=>new Promise(resolve=>api.engineLua(command,resolve))
   const ready=async(check,label)=>{try{await until(check)}catch(e){throw Error(label+' '+JSON.stringify({target:binding.handTarget,wheel:binding.session,lever:binding.leverEditor?.session,editing:binding.handEditing,switching:binding.switchingHandTarget,busy:binding.actionBusy,leverBusy:binding.leverBusy,message:binding.message}))}}
   const scroll=host.querySelector('.hotw-scroll'),navigation=host.querySelector('.hotw-navigation')
   const jump=async label=>{await sleep(80);const link=[...host.querySelectorAll('.hotw-section-links button')].find(e=>e.getAttribute('aria-label')===label);if(!link)throw Error('Missing section shortcut '+label);link.click();await sleep(650)}
   const top=navigation.getBoundingClientRect().top
   const tabsTop=host.querySelector('.hotw-tabs').getBoundingClientRect().top
   await jump('Animation')
   if(host.querySelector('.hotw-section-links [aria-current="location"]')?.getAttribute('aria-label')!=='Animation')throw Error('Section highlight did not follow shortcut')
   if(scroll.scrollTop<100||Math.abs(navigation.getBoundingClientRect().top-top)>1||Math.abs(host.querySelector('.hotw-tabs').getBoundingClientRect().top-tabsTop)>1)throw Error('Header/tabs moved during section navigation')
   const head=host.querySelector('[aria-label="Head follows camera"]')
   if(head.closest('.hotw-animation-group').previousElementSibling.dataset.hotwSection!=='animation')throw Error('Head follows camera is not in Animation')
   if(!host.querySelector('[aria-label="Show official driver"]').closest('.hotw-setting').textContent.includes('Show or hide the official game character.'))throw Error('Official driver description is not simple')
   const headerRect=navigation.getBoundingClientRect(),panelRect=host.getBoundingClientRect(),scrollRect=scroll.getBoundingClientRect()
   if(scroll.clientHeight<100||scrollRect.bottom>window.innerHeight+1||headerRect.bottom>panelRect.bottom)throw Error('Panel does not fit available height: '+JSON.stringify({panel:panelRect.toJSON(),scroll:scrollRect.toJSON()}))
   await sleep(350);await engine("screenshot.doScreenshot(nil,nil,'/settings/hotw_interface_body','png')");await sleep(1200)
   const checkTitles=async()=>{await until(()=>{const titles=[...scroll.querySelectorAll('h3[data-hotw-section]')].filter(visible).map(e=>e.textContent.trim()),links=[...host.querySelectorAll('.hotw-section-links button')].map(e=>e.getAttribute('aria-label'));return stable(titles)===stable(links)})}
   for(const [tab,label] of [['feet','Setup'],['character','Colors']]){binding.tab=tab;await nextTick();await jump(label);await checkTitles();if(scroll.scrollTop<50)throw Error(tab+' section shortcut did not scroll')}
   result.navigation={fixedHeader:true,body:true,feet:true,character:true}
   const wheels=stable(await engine("require('hotw/calibrationFiles').get('hands').wheels"))
   binding.tab='hands';binding.handTarget='wheel';await nextTick();await jump('Setup')
   const placement=[...host.querySelectorAll('[aria-label="Hand placement target"]')].find(visible)
   if(placement.closest('.hotw-options').previousElementSibling.dataset.hotwSection!=='setup')throw Error('Wheel/lever selector is not in Setup')
   const label=placement.querySelector('.label');if(label.scrollWidth>label.clientWidth+1)throw Error('Steering wheel label is truncated')
   if(!placement.querySelector('[data-testid="next-btn"]').disabled)throw Error('Editing target is enabled with editing off')
   await binding.open();await ready(()=>binding.session&&binding.handEditing,'Wheel editor');await jump('Setup')
   const beforeSwitch=scroll.scrollTop
   const wheelLease=binding.session
   placement.querySelector('[data-testid="next-btn"]').click();await nextTick()
   await ready(()=>binding.handTarget==='lever'&&!binding.switchingHandTarget&&binding.leverEditor.session,'Switch to lever')
   if(scroll.scrollTop<100||Math.abs(scroll.scrollTop-beforeSwitch)>40)throw Error('Switch to lever reset scroll position')
   const target=()=>[...host.querySelectorAll('[aria-label="Hand placement target"]')].find(visible)
   target().querySelector('[data-testid="previous-btn"]').click()
   await ready(()=>binding.handTarget==='wheel'&&!binding.switchingHandTarget&&binding.session,'Switch back to wheel')
   if(scroll.scrollTop<100||Math.abs(scroll.scrollTop-beforeSwitch)>40)throw Error('Switch back to wheel reset scroll position')
   if(binding.session!==wheelLease)throw Error('Target switch recreated wheel editor')
   target().querySelector('[data-testid="next-btn"]').click()
   await ready(()=>binding.handTarget==='lever'&&!binding.switchingHandTarget&&binding.leverEditor.session,'Second lever switch')
   await until(()=>visible(host.querySelector('.hotw-lever')))
   const lever=host.querySelector('.hotw-lever').__vueParentComponent?.setupState
   if(!lever?.open)throw Error('Gear lever editor did not compile')
   await until(()=>lever.ready&&lever.state.available)
   if(!lever.session)throw Error('Gear lever editing did not open')
   if(host.querySelector('.hotw-lever').textContent.includes('selected from the gear lever position')||host.querySelector('.hotw-lever').textContent.includes(lever.state.key))throw Error('Read-only technical rows remain in lever Setup')
   const lease=lever.session;await jump('Setup');await jump('Position');if(lever.session!==lease)throw Error('Section navigation discarded active edits')
   const before=JSON.parse(JSON.stringify(lever.draft.lever))
   const grid=host.querySelector('.hotw-lever .hotw-grid')
   grid.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}));await lever.flush()
   lever.mode='rotation';await nextTick()
   await until(()=>[...host.querySelectorAll('.hotw-section-links button')].some(e=>e.getAttribute('aria-label')==='Rotation'));await checkTitles()
   grid.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowUp',bubbles:true}));await lever.flush()
   if(lever.draft.lever.position[0]===before.position[0]||lever.draft.lever.gripRotation?.[0]===(before.gripRotation?.[0]||0))throw Error('Position/rotation controls did not change grip')
   const twist=host.querySelector('#hotw-lever-depth')
   for(const value of [-88,-90,-92,-120,-178,178,120,92,90,88,0]){
    twist.value=value;twist.dispatchEvent(new Event('input',{bubbles:true}));await lever.flush();await nextTick()
    if(Math.abs(Number(twist.value)-value)>.01||Math.abs(lever.draft.lever.gripRotation[1]+value)>.01)throw Error('Twist jumped at '+value)
   }
   result.twist={fullRange:true,noAxisJump:true}
   await sleep(500)
   const contact=await engine("require('hotw/shiftAnimation').diagnostics()")
   if(!contact.contact||contact.contactError==null||contact.contactError>.0001)throw Error('Preview hand did not reach calibrated contact: '+JSON.stringify(contact))
   const expected=JSON.parse(JSON.stringify(lever.draft.lever)),key=lever.state.key
   await lever.close(true)
   await ready(()=>!binding.actionBusy&&!binding.session,'Finish lever save')
   const hands=await engine("jsonReadFile('/settings/hotw/hands.json')")
   if(stable(hands.shifters[key][lever.state.side])!==stable(expected))throw Error('Gear lever calibration was not saved per hand')
   if(stable(await engine("require('hotw/calibrationFiles').get('hands').wheels"))!==wheels)throw Error('Lever save changed steering wheel settings')
   await lever.open();grid.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowDown',bubbles:true}));await lever.flush();await lever.close(false)
   if(stable(lever.draft.lever)!==stable(expected))throw Error('Cancel did not restore grip')
   result.lever={saved:true,cancel:true,position:true,rotation:true,contactError:contact.contactError,key}
   await jump('Setup');await sleep(350);await engine("screenshot.doScreenshot(nil,nil,'/settings/hotw_interface_hands','png')");await sleep(1200)
   const available=JSON.parse(JSON.stringify(lever.state));lever.accept({success:true,available:false,message:'No gear lever found in this vehicle.'});await nextTick()
   if(![...host.querySelectorAll('[aria-label="Hand placement target"]')].some(visible))throw Error('Cannot switch away from missing lever')
   lever.accept(available)
   binding.tab='debug';await nextTick()
   await until(()=>host.querySelector('.hotw-lever-status .hotw-config-badge')?.textContent==='Saved')
   await checkTitles()
   if(host.querySelector('.hotw-lever-status .hotw-icon path')?.getAttribute('d')!=='M9 5a3 3 0 1 0 6 0 3 3 0 0 0-6 0')throw Error('Gear lever icon missing')
   await sleep(650);await engine("screenshot.doScreenshot(nil,nil,'/settings/hotw_interface_debug','png')");await sleep(1200)
   await jump('Current values');result.navigation.debug=true;result.navigation.matchTitles=true;result.navigation.preserveScroll=true;result.lever.debugStatus=true
   await until(()=>host.querySelectorAll('.hotw-value-group').length===7)
   const values=host.querySelector('.hotw-debug-values').textContent
   for(const label of ['Body rotation','Left hand rotation','Right hand rotation','Grip pitch / twist / yaw','Pedals','Character','Head follows camera','Motion blur mask'])if(!values.includes(label))throw Error('Missing debug values: '+label)
   const debugSnapshot=await engine('extensions.hotw.getDebugValues()')
   if(!debugSnapshot.success||!debugSnapshot.feet||!debugSnapshot.colors||!debugSnapshot.motionBlur)throw Error('Incomplete debug snapshot')
   const overlay=host.querySelector('[aria-label="Show motion blur mask"]');if(!overlay)throw Error('Mask overlay switch missing')
   binding.interfaceSettings.debug.enabled=true;binding.interfaceSettings.debug.mask=true
   await binding.interfaceChanged();await sleep(400)
   if(!(await engine("require('hotw/motionBlurMask').diagnostics()")).overlay)throw Error('Mask overlay not activated')
   result.debugValues=true;result.maskOverlay=true
   binding.interfaceSettings.debug.mask=false;await binding.interfaceChanged();await sleep(150)
   binding.tab='arms';await nextTick()
   binding.interfaceSettings.visibility.upperBody=false
   binding.interfaceSettings.visibility.lowerBody=false
   binding.interfaceSettings.visibility.officialDriver=true
   binding.interfaceSettings.animation.headMovement=false
   binding.interfaceSettings.animation.headStraight=false
   binding.interfaceSettings.animation.headTilt=0
   binding.interfaceSettings.debug.enabled=true
   await nextTick();await binding.interfaceChanged();await sleep(400)
   const saved=await new Promise(resolve=>api.engineLua('extensions.hotw.getInterfaceSettings()',resolve))
   if(!saved?.visibility?.officialDriver||saved.visibility.upperBody||saved.visibility.lowerBody||saved.animation?.headMovement!==false)throw Error('Options were not saved')
   await window.bngVue.gotoGameState('play');result.success=true
  }catch(error){result.error=String(error)}
  api.engineLua('extensions.hotwHandAnchorTest.uiResult(jsonDecode([=['+JSON.stringify(result)+']=]))')
 })
}
