// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import {createApp,nextTick} from 'vue'
import {getComponent} from '@/services/uiMods/compiler'
import {useBridge} from '@/bridge'
const sleep=ms=>new Promise(r=>setTimeout(r,ms))
const assert=(x,message)=>{if(!x)throw Error(message)}
async function until(fn,message){for(let i=0;i<120;i++){if(await fn())return;await sleep(100)}throw Error(message)}
export function onLoad(){
 const {api,events}=useBridge(),lua=code=>new Promise(resolve=>api.engineLua(code,resolve))
 events.on('HotwSizeUITest',async()=>{
  const result={success:false},errors=[];let app,host
  try{
   for(const name of ['ScaleControl','FeetCalibration','LeverCalibration','CalibrationMain']){const c=await getComponent('/ui/ui-vue/mods/hotw/'+name+'.vue');assert(!c.error&&c.component,name+': '+c.error)}
   const c=await getComponent('/ui/ui-vue/mods/hotw/CalibrationMain.vue')
   host=document.createElement('div');host.style.cssText='position:fixed;right:20px;top:20px;width:480px;height:92vh;z-index:10000';document.body.appendChild(host)
   app=createApp(c.component);app.config.errorHandler=e=>errors.push(String(e));app.mount(host)
   const visible=e=>e?.getBoundingClientRect().height>0
   const tab=name=>[...host.querySelectorAll('.hotw-tabs button')].find(b=>b.textContent.trim()===name)
   tab('Body').click();await until(()=>visible(host.querySelector('[aria-label="Body size"]')),'Body size missing')
   const range=host.querySelector('[aria-label="Body size"]');assert(!range.disabled,'Size should work without opening the position editor')
   const bounds=range.closest('.hotw-size').getBoundingClientRect()
   for(const b of range.closest('.hotw-size').querySelectorAll('button')){const r=b.getBoundingClientRect();assert(r.left>=bounds.left&&r.right<=bounds.right+1,'Size button overflows its card')}
   const original=await lua('extensions.hotw.getSizeSettings()');const native=await lua('extensions.hotwHandAnchorTest.verify()')
   range.value=120;range.dispatchEvent(new Event('input',{bubbles:true}));await nextTick();await sleep(250)
   assert((await lua('extensions.hotw.getSizeSettings()')).values.body===original.values.body,'Slider saved before Apply')
   assert(host.textContent.includes('120%'),'Size percentage missing')
   const card=range.closest('.hotw-size');[...card.querySelectorAll('button')].find(b=>b.textContent.trim()==='Apply').click()
   await until(async()=>Math.abs((await lua('extensions.hotw.getSizeSettings()')).values.body-1.2)<1e-6,'Apply did not save size')
   await sleep(1000);assert((await lua('extensions.hotwHandAnchorTest.verify()')).builds===native.builds+1,'Size rebuild was repeated')
   assert(card.querySelectorAll('output').length===1&&card.querySelectorAll('button').length===1,'Size should have one percentage and Apply only')
   assert(!card.textContent.includes('Size saved.'),'Size success text is not part of the interface')
   const posture=host.querySelector('[aria-label="Elbow width"]');assert(!posture.disabled,'Posture is locked without editing mode')
   const postureBefore=await lua('extensions.hotw.getWheelSettings()')
   posture.value=.13;posture.dispatchEvent(new Event('input',{bubbles:true}));await nextTick()
   host.querySelector('[aria-label="Apply elbow width"]').click()
   await until(async()=>Math.abs((await lua('extensions.hotw.getWheelSettings()')).values.arms.elbowWidth-.13)<1e-6,'Posture Apply needs an editor')
   assert(!host.querySelector('[aria-label="Enable editing"]').getAttribute('aria-checked')||host.querySelector('[aria-label="Enable editing"]').getAttribute('aria-checked')!=='true','Posture opened editing')
   const mode=host.querySelector('[aria-label="Body edit mode"]');assert(mode.disabled||mode.getAttribute('aria-disabled')==='true'||mode.closest('fieldset').disabled,'Grid mode must stay locked')
   host.querySelector('[aria-label="Enable editing"]').click();await until(()=>host.querySelector('[aria-label="Body placement grid"]').getAttribute('aria-disabled')==='false','Body editor did not open')
   assert(!range.disabled,'Size was locked by body editing')
   host.querySelector('[aria-label="Enable editing"]').click();await until(()=>host.querySelector('[aria-label="Body placement grid"]').getAttribute('aria-disabled')==='true','Body editor did not close')
   await until(()=>!tab('Hands').disabled,'Body editing did not finish closing')
   tab('Hands').click();await until(()=>visible(host.querySelector('[aria-label="Hand size"]')),'Hand size missing')
   tab('Feet').click();await until(()=>visible(host.querySelector('[aria-label="Foot size"]')),'Foot size missing')
   const state=()=>lua('extensions.hotw.getPedalSettings()');const originalFeet=await state()
   host.querySelector('[aria-label="Enable foot editing"]').click();await until(async()=>!!(await state()).session,'No-pedal editing unavailable')
   await until(()=>!host.querySelector('[aria-label="Foot size"]').disabled,'Size should remain available while placing a foot')
   const grid=host.querySelector('[aria-label="Foot placement grid"]'),beforeMove=await lua('extensions.hotwHandAnchorTest.verify()')
   grid.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}))
   await until(async()=>JSON.stringify((await state()).values)!==JSON.stringify(originalFeet.values),'Resting foot did not move')
   await sleep(250);let moved=await lua('extensions.hotwHandAnchorTest.verify()')
   const delta=(a,b)=>a.map((v,i)=>v-b[i]),close=(a,b)=>a.every((v,i)=>Math.abs(v-b[i])<.001)
   assert(close(delta(moved.feet.L.contact,beforeMove.feet.L.contact),beforeMove.right.map(v=>v*.005)),'Free foot horizontal axis does not match the cabin')
   const beforeUp=moved;grid.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowUp',bubbles:true}));await sleep(350)
   moved=await lua('extensions.hotwHandAnchorTest.verify()')
   assert(close(delta(moved.feet.L.contact,beforeUp.feet.L.contact),beforeUp.up.map(v=>v*.005)),'Free foot vertical axis does not match the cabin')
   const foot=host.querySelector('[aria-label="Editing foot"]');assert(foot.textContent.includes('Left foot'),'Left foot not selectable without a clutch')
   foot.querySelector('[data-testid="next-btn"]').click();await until(()=>foot.textContent.includes('Right foot'),'Right foot missing')
   assert(host.querySelector('[aria-label="Editing pedal"]').textContent.includes('Resting position'),'Resting target label missing')
   const cancel=[...host.querySelectorAll('.hotw-feet footer button')].find(b=>b.textContent.trim()==='Cancel');cancel.click()
   await until(async()=>!(await state()).session,'Cancel left foot editing open')
   assert(JSON.stringify((await state()).values)===JSON.stringify(originalFeet.values),'Cancel changed saved resting feet')
   tab('Body').click();await sleep(350);[...host.querySelectorAll('.hotw-section-links button')].find(b=>b.textContent.trim()==='Setup').click()
   events.emit('toastrClose','hotw-feet-status');events.emit('toastrClose','hotw-editor-status');await lua('extensions.hotwHandAnchorTest.showBody()');await sleep(800)
   await lua("(function() screenshot.doScreenshot(nil,nil,'/settings/hotw_interface_size_ui','png');return true end)()");await sleep(1000)
   assert(errors.length===0,errors.join('; '));result.success=true;result.apply=true;result.noPedalUI=true
  }catch(e){result.error=String(e);result.errors=errors;result.text=host?.textContent?.slice(-2500)}
  finally{app?.unmount();host?.remove()}
  await lua('extensions.hotwHandAnchorTest.uiResult(jsonDecode([=['+JSON.stringify(result)+']=]))')
 })
}
