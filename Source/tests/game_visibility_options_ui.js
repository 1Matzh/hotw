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
   for(const label of ['Upper body','Lower body','Official driver','Head movement'])if(!host.textContent.includes(label))throw Error('Missing '+label)
   const binding=host.__vueParentComponent?.setupState
   if(!binding?.interfaceSettings)throw Error('Interface bindings missing')
   const engine=command=>new Promise(resolve=>api.engineLua(command,resolve))
   const wheels=stable(await engine("require('hotw/calibrationFiles').get('hands').wheels"))
   binding.tab='hands';binding.handTarget='lever';await nextTick()
   await until(()=>visible(host.querySelector('.hotw-lever')))
   const lever=host.querySelector('.hotw-lever').__vueParentComponent?.setupState
   if(!lever?.open)throw Error('Gear lever editor did not compile')
   await until(()=>lever.ready&&lever.state.available)
   await lever.open();if(!lever.session)throw Error('Gear lever editing did not open')
   const before=JSON.parse(JSON.stringify(lever.draft.lever))
   const grid=host.querySelector('.hotw-lever .hotw-grid')
   grid.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}));await lever.flush()
   lever.mode='rotation';await nextTick()
   grid.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowUp',bubbles:true}));await lever.flush()
   if(lever.draft.lever.position[0]===before.position[0]||lever.draft.lever.rotation[0]===before.rotation[0])throw Error('Position/rotation controls did not change grip')
   await sleep(500)
   const contact=await engine("require('hotw/shiftAnimation').diagnostics()")
   if(!contact.contact||contact.contactError==null||contact.contactError>.0001)throw Error('Preview hand did not reach calibrated contact: '+JSON.stringify(contact))
   const expected=JSON.parse(JSON.stringify(lever.draft.lever)),key=lever.state.key
   await lever.close(true)
   const hands=await engine("jsonReadFile('/settings/hotw/hands.json')")
   if(stable(hands.shifters[key])!==stable(expected))throw Error('Gear lever calibration was not saved')
   if(stable(await engine("require('hotw/calibrationFiles').get('hands').wheels"))!==wheels)throw Error('Lever save changed steering wheel settings')
   await lever.open();grid.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowDown',bubbles:true}));await lever.flush();await lever.close(false)
   if(stable(lever.draft.lever)!==stable(expected))throw Error('Cancel did not restore grip')
   result.lever={saved:true,cancel:true,position:true,rotation:true,contactError:contact.contactError,key}
   binding.tab='arms';await nextTick()
   binding.interfaceSettings.visibility.upperBody=false
   binding.interfaceSettings.visibility.lowerBody=false
   binding.interfaceSettings.visibility.officialDriver=true
   binding.interfaceSettings.animation.headMovement=false
   binding.interfaceSettings.debug.enabled=true
   await nextTick();await binding.interfaceChanged();await sleep(400)
   const saved=await new Promise(resolve=>api.engineLua('extensions.hotw.getInterfaceSettings()',resolve))
   if(!saved?.visibility?.officialDriver||saved.visibility.upperBody||saved.visibility.lowerBody||saved.animation?.headMovement!==false)throw Error('Options were not saved')
   await window.bngVue.gotoGameState('play');result.success=true
  }catch(error){result.error=String(error)}
  api.engineLua('extensions.hotwHandAnchorTest.uiResult(jsonDecode([=['+JSON.stringify(result)+']=]))')
 })
}
