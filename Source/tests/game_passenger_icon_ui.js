// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import {useBridge} from '@/bridge'
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms))
const assert=(ok,message)=>{if(!ok)throw Error(message)}
async function until(check,message){for(let i=0;i<100;i++){if(check())return;await sleep(80)}throw Error(message)}
export function onLoad(){
 const {api,events}=useBridge()
 events.on('HotwPassengerIconReview',async()=>{
  const result={success:false,checks:[]},original=api.engineLua
  try{
   await window.bngVue.gotoGameState('pause');await sleep(600)
   const button=text=>[...document.querySelectorAll('button')].find(e=>e.getClientRects().length&&e.textContent.includes(text))
   button('Mods')?.click();await until(()=>button('HOTW Settings'),'HOTW menu missing');button('HOTW Settings').click()
   await until(()=>document.querySelector('.hotw-panel'),'HOTW panel missing')
   const host=document.querySelector('.hotw-panel')
   await until(()=>!host.querySelector('[data-hotw-tab="character"]').disabled,'Menu busy')
   host.querySelector('[data-hotw-tab="character"]').click()
   await until(()=>host.querySelector('[aria-label="Apply Head physics to passengers"]'),'Passenger options missing')
   const icons=()=>[...host.querySelectorAll('.hotw-option-controls .hotw-passenger-toggle')]
   const appearance=e=>{const s=getComputedStyle(e),bg=e.querySelector(':scope > .bng-background');return [e.disabled,s.opacity,s.backgroundColor,bg&&getComputedStyle(bg).backgroundColor].join('|')}
   // Hold only the result callback, so the real saved Lua change and native Vue
   // controls are exercised while the pending style remains observable.
   api.engineLua=function(code,callback,...rest){return original.call(this,code,code.includes('setPassengerOptionLink')?data=>setTimeout(()=>callback(data),450):callback,...rest)}
   for(const label of ['Apply Head physics to passengers','Apply Head to passengers','Apply Look straight ahead to passengers','Apply Head tilt to passengers']){
    const target=host.querySelector('[aria-label="'+label+'"]');assert(target&&!target.disabled,'Test target disabled: '+label)
    const others=icons().filter(e=>e!==target),before=others.map(appearance),nodes=others.map(e=>e.querySelector('.hotw-icon'))
    target.scrollIntoView({block:'center'});target.click();await sleep(100)
    assert(target.getAttribute('aria-busy')==='true','No pending state')
    assert(getComputedStyle(target).opacity==='1','Saving icon faded')
    for(let i=0;i<others.length;i++){assert(appearance(others[i])===before[i],'Other icon blinked: '+others[i].getAttribute('aria-label'));assert(nodes[i]===others[i].querySelector('.hotw-icon'),'Other icon recreated')}
    await until(()=>target.getAttribute('aria-busy')!=='true','Save never completed')
    result.checks.push(label)
   }
   const main=host.querySelector('[aria-label="Enable head physics"]'),target=host.querySelector('[aria-label="Apply Head physics to passengers"]')
   main.click();await sleep(200);assert(target.disabled,'Master toggle no longer disables passenger target')
   main.click();await sleep(200);assert(!target.disabled,'Master toggle did not restore passenger target')
   await new Promise(resolve=>original.call(api,'screenshot.doScreenshot(nil,nil,"/settings/hotw_ui_grip_passenger_icons","png")',resolve))
   await window.bngVue.gotoGameState('play');result.success=true
  }catch(e){result.error=String(e.stack||e)}
  finally{api.engineLua=original}
  original.call(api,'extensions.hotwTabTest.uiResult(jsonDecode('+JSON.stringify(JSON.stringify(result))+'))')
 })
}
