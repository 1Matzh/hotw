// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import {getComponent} from '@/services/modManager/compiler'
import {useBridge} from '@/bridge'

const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms))
const assert=(ok,message)=>{if(!ok)throw Error(message)}
const visible=e=>e && e.getBoundingClientRect().height>0
const cabinPosition=(state,signal)=>{const b=state.pedals.find(p=>p.value===signal).editorBasis,v=state.values[signal].position;return [0,3,6].map(r=>b[r]*v[0]+b[r+1]*v[1]+b[r+2]*v[2])}
const difference=(a,b)=>a.map((v,i)=>v-b[i])
async function until(predicate,message){for(let i=0;i<180;i++){if(await predicate())return;await sleep(150)}throw Error(message)}
export async function onLoad(){
  const {api,events}=useBridge()
  events.on('HotwDriveTestResume',async()=>{await window.bngVue.gotoGameState('play')})
  const lua=code=>new Promise(resolve=>api.engineLua(code,resolve))
  const report=data=>lua('extensions.hotwFullBodyTest.footUI(jsonDecode([=['+JSON.stringify(data)+']=]))')
  const state=()=>lua('extensions.hotw.getPedalSettings()')
  const native=async()=>{await sleep(400);return lua('extensions.hotwFullBodyTest.verifyFeet()')}
  const notifications=[]
  events.on('toastrMsg',value=>{if(value?.label==='hotw-feet-status')notifications.push(value)})
  events.on('HotwFeetUIStart',async()=>{
    const result={finished:true},errors=[]
    const onError=e=>errors.push(String(e.message || e.reason))
    window.addEventListener('error',onError);window.addEventListener('unhandledrejection',onError)
    const panelNow=()=>Array.from(document.querySelectorAll('.hotw-panel')).find(visible)
    const capture=async name=>{await sleep(700);await lua("(function() screenshot.doScreenshot(nil,nil,'/settings/hotw_fullbody_"+name+"','png');return true end)()");await sleep(1200)}
    try{
      const compiled=await getComponent('/ui/ui-vue/mods/hotw/CalibrationMain.vue')
      assert(!compiled.error && compiled.component,'Settings compilation failed: '+compiled.error)
      await window.bngVue.gotoGameState('pause');await sleep(700)
      const globalButton=text=>Array.from(document.querySelectorAll('button')).find(e=>visible(e) && e.textContent.includes(text))
      if(!panelNow()){globalButton('Mods')?.click();await until(()=>panelNow() || globalButton('HOTW Settings'),'Mods page missing')}
      if(!panelNow())globalButton('HOTW Settings')?.click()
      await until(panelNow,'Mod panel missing')
      const panel=panelNow(),button=text=>Array.from(panel.querySelectorAll('button')).find(e=>e.textContent.trim().endsWith(text))
      const tab=text=>Array.from(panel.querySelectorAll('.hotw-tabs button')).find(e=>e.textContent.trim().endsWith(text))
      assert(Array.from(panel.querySelectorAll('.hotw-tabs button')).map(e=>e.lastElementChild.textContent.trim()).join('|')==='Body|Hands|Feet|Debug','Tab order')
      tab('Feet').click();await until(()=>panel.querySelector('[aria-label="Enable foot editing"]'),'Feet tab missing')
      assert(panel.querySelector('[aria-label="Foot placement grid"]').getAttribute('tabindex')==='-1','Disabled foot grid accepts focus')
      assert(panel.querySelector('.hotw-feet .hotw-options.hotw-disabled'),'Disabled controls are not gray')
      assert(!panel.querySelector('.icon-not-found'),'Invalid Feet icon')
      const cachedGrid=panel.querySelector('[aria-label="Foot placement grid"]')
      for(let i=0;i<3;i++){tab('Hands').click();await sleep(80);tab('Feet').click();await sleep(80);assert(panel.querySelector('[aria-label="Foot placement grid"]')===cachedGrid,'Feet component remounted between tabs');assert(!panel.querySelector('.hotw-feet .hotw-empty'),'Transient enter-vehicle message')}
      tab('Debug').click();await until(()=>panel.querySelector('.hotw-saved-pedal')?.textContent.includes('configuration.'),'General feet configuration status missing');assert(!panel.querySelector('.hotw-saved-pedal').textContent.includes('Accelerator'),'Status names one pedal instead of feet');tab('Feet').click();await sleep(150)
      assert(!panel.querySelector('.hotw-feet .hotw-saved-wheel'),'Foot configuration status belongs in Debug')
      assert(panel.querySelector('[aria-label="Editing foot"]').textContent.includes('Right foot'),'Right-foot selector missing')
      const original=await state();assert(original.available && original.pedals.length===2,'DCT should expose accelerator and brake only')
      result.original=original
      await capture('feet_disabled')
      panel.querySelector('[aria-label="Enable foot editing"]').click()
      await until(async()=>!!(await state()).session && !!button('Save'),'Foot editing did not open')
      await sleep(300)
      const initialNative=await native();assert(initialNative.success && initialNative.actorCount===1,'Native body missing')
      const grid=panel.querySelector('[aria-label="Foot placement grid"]')
      grid.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}))
      grid.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowUp',bubbles:true}))
      const slider=panel.querySelector('[aria-label="Foot depth or twist"]')
      slider.value=.02;slider.dispatchEvent(new Event('input',{bubbles:true}));slider.dispatchEvent(new Event('change',{bubbles:true}))
      await until(async()=>Math.abs(cabinPosition(await state(),'throttle')[1]+.02)<2e-5,'Foot depth not previewed in cabin axes')
      const moved=await state(),delta=difference(cabinPosition(moved,'throttle'),cabinPosition(original,'throttle'))
      assert(Math.abs(delta[0]+.005)<2e-5 && Math.abs(delta[2]-.005)<2e-5,'Grid directions must be right/up in cabin axes')
      const choose=async(label,text)=>{const control=panel.querySelector('[aria-label="'+label+'"]');control.querySelector('[data-testid="next-btn"]').click();await until(()=>control.textContent.includes(text),'Selector did not change to '+text);await sleep(300)}
      await choose('Editing pedal','Brake')
      await until(async()=>(await state()).selected==='brake','Brake selection did not preview')
      let n=await native();assert(n.feet.R.mesh===original.pedals.find(p=>p.value==='brake').mesh,'Released brake was not held while editing')
      await choose('Foot edit mode','Rotate')
      grid.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}))
      grid.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowUp',bubbles:true}))
      await until(async()=>(await state()).values.brake.rotation.some((x,i)=>Math.abs(x-original.values.brake.rotation[i])>.1),'Foot rotation not previewed')
      n=await native();assert(n.builds===initialNative.builds,'Foot preview rebuilt the model')
      await capture('feet_editor')
      const preview=await state();button('Save').click();await until(()=>!button('Save'),'Foot save failed')
      const saved=await state();assert(saved.pedals.every(p=>p.hasCalibration),'Edited pedals were not saved')
      assert(JSON.stringify(saved.values)===JSON.stringify(preview.values),'Saved foot pose differs from preview')
      tab('Debug').click();await until(()=>panel.querySelector('.hotw-saved-pedal')?.textContent.includes('These pedals have a saved configuration.'),'Saved pedal status missing from Debug')
      tab('Feet').click();await until(()=>panel.querySelector('[aria-label="Enable foot editing"]'),'Feet tab did not reopen')
      panel.querySelector('[aria-label="Enable foot editing"]').click();await until(()=>!!button('Save'),'Foot reopen failed')
      await choose('Editing pedal','Brake')
      button('Reset this pedal').click();await until(async()=>(await state()).values.brake.rotation.every(x=>x===0),'Reset did not restore this pedal')
      assert(JSON.stringify((await state()).values.throttle)===JSON.stringify(saved.values.throttle),'Reset changed another pedal')
      button('Cancel').click();await until(()=>!button('Save'),'Cancel failed')
      assert(JSON.stringify((await state()).values)===JSON.stringify(saved.values),'Cancel did not restore saved feet')
      panel.querySelector('[aria-label="Enable foot editing"]').click();await until(()=>!!button('Save'),'Reopen failed')
      panel.querySelector('[aria-label="Foot placement grid"]').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}))
      await sleep(400);tab('Hands').click()
      await until(async()=>!(await state()).session,'Leaving Feet kept a preview lease')
      assert(JSON.stringify((await state()).values)===JSON.stringify(saved.values),'Leaving Feet saved an unsaved change')
      tab('Feet').click();await until(()=>panel.querySelector('[aria-label="Enable foot editing"]'),'Feet failed to reopen')
      assert(!panel.querySelector('.icon-not-found'),'Invalid icon after reopening')
      await capture('feet_saved')
      n=await native();assert(n.builds===initialNative.builds,'Foot editing created/reimported a model')
      result.saved=saved;result.native=n;result.vueErrors=errors;assert(!errors.length,'Vue errors: '+errors.join(' / '));result.success=true
    }catch(e){result.success=false;result.error=String(e);result.vueErrors=errors;result.notifications=notifications;result.panelText=panelNow()?.textContent}
    finally{window.removeEventListener('error',onError);window.removeEventListener('unhandledrejection',onError);await window.bngVue.gotoGameState('play')}
    await report(result)
  })
  events.on('HotwManualFeetUIStart',async()=>{
    const result={finished:true}
    try{
      await window.bngVue.gotoGameState('pause');await sleep(700)
      const panelNow=()=>Array.from(document.querySelectorAll('.hotw-panel')).find(visible)
      const globalButton=text=>Array.from(document.querySelectorAll('button')).find(e=>visible(e) && e.textContent.includes(text))
      if(!panelNow()){globalButton('Mods')?.click();await until(()=>panelNow() || globalButton('HOTW Settings'),'Manual Mods page missing')}
      if(!panelNow())globalButton('HOTW Settings')?.click()
      await until(panelNow,'Manual settings panel missing')
      const panel=panelNow()
      assert(panel,'Manual settings panel missing')
      Array.from(panel.querySelectorAll('.hotw-tabs button')).find(e=>e.textContent.trim().endsWith('Feet')).click()
      await until(()=>panel.querySelector('[aria-label="Enable foot editing"]'),'Manual Feet tab missing')
      const before=await state()
      panel.querySelector('[aria-label="Enable foot editing"]').click()
      await until(async()=>!!(await state()).session,'Manual foot editor did not open')
      const control=panel.querySelector('[aria-label="Editing foot"]')
      await until(async()=>(await state()).selected==='clutch','Left foot did not select clutch')
      assert(control.textContent.includes('Left foot'),'Left foot label missing')
      assert(control.querySelector('[data-testid="previous-btn"]').disabled && !control.querySelector('[data-testid="next-btn"]').disabled,'Left foot must be the first option')
      const selector=panel.querySelector('[aria-label="Editing pedal"]')
      assert(selector.textContent.includes('Clutch') && selector.querySelector('[data-testid="next-btn"]').disabled,'Left foot must offer only the clutch')
      panel.querySelector('[aria-label="Foot placement grid"]').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}))
      await until(async()=>Math.abs(difference(cabinPosition(await state(),'clutch'),cabinPosition(before,'clutch'))[0]+.005)<2e-5,'Left-foot grid did not move right in cabin axes')
      const after=await state()
      const delta=difference(cabinPosition(after,'clutch'),cabinPosition(before,'clutch'))
      assert(Math.abs(delta[1])<2e-5 && Math.abs(delta[2])<2e-5,'Left-foot horizontal control leaked into depth/height')
      assert(JSON.stringify(after.values.throttle)===JSON.stringify(before.values.throttle) && JSON.stringify(after.values.brake)===JSON.stringify(before.values.brake),'Left-foot edit changed right-foot poses')
      const n=await native();assert(n.success && n.feet.L.mesh===before.pedals.find(p=>p.value==='clutch').mesh,'Left-foot preview missing')
      Array.from(panel.querySelectorAll('button')).find(e=>e.textContent.trim().endsWith('Cancel')).click()
      await until(async()=>!(await state()).session,'Manual cancel failed')
      result.success=true
    }catch(e){result.success=false;result.error=String(e)}
    finally{await window.bngVue.gotoGameState('play')}
    await lua('extensions.hotwFullBodyTest.manualFootUI(jsonDecode([=['+JSON.stringify(result)+']=]))')
  })
}
