// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import {useBridge} from '@/bridge'
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms))
const assert=(ok,message)=>{if(!ok)throw Error(message)}
async function until(check,message){for(let i=0;i<100;i++){if(await check())return;await sleep(80)}throw Error(message)}
export function onLoad(){
 const {api,events}=useBridge()
 const engine=code=>new Promise(resolve=>api.engineLua(code,resolve))
 events.on('HotwEyeToggleTest',async()=>{
  const result={success:false}
  try{
   await window.bngVue.gotoGameState('pause');await sleep(600)
   const button=text=>[...document.querySelectorAll('button')].find(e=>e.getClientRects().length&&e.textContent.includes(text))
   button('Mods')?.click();await until(()=>button('HOTW Settings'),'HOTW menu missing');button('HOTW Settings').click()
   await until(()=>document.querySelector('.hotw-panel'),'HOTW panel missing')
   const host=document.querySelector('.hotw-panel')
   await until(()=>!host.querySelector('[data-hotw-tab="character"]').disabled,'Menu busy')
   host.querySelector('[data-hotw-tab="character"]').click()
   const main=()=>host.querySelector('[aria-label="Enable eye animation"]')
   const passenger=()=>host.querySelector('[aria-label="Apply Eye animation to passengers"]')
   await until(()=>main()&&passenger(),'Eye option missing')
   const saved=()=>engine("require('hotw/uiSettings').get().animation.eyes")
   await until(async()=>await saved()===true,'Eye setting not initially enabled')
   main().scrollIntoView({block:'center'});main().click()
   await until(async()=>await saved()===false&&passenger().disabled,'Main toggle failed to save or disable passenger button')
   await sleep(200)
   const disabled=await engine("{driver=require('hotw/fullBodyRenderer').diagnostics().eyes,passengers=require('hotw/passengers').diagnostics()}")
   assert(disabled.driver.enabled===false,'UI did not disable driver eye animation')
   for(const seat of disabled.passengers.seats)if(seat.visible)assert(seat.eyes.enabled===false,'UI did not disable passenger eyes')
   main().click();await until(async()=>await saved()===true&&!passenger().disabled,'Main toggle failed to re-enable')
   passenger().click()
   await until(async()=>await engine("require('hotw/passengers').diagnostics().options.animation.eyes")===false,'Passenger opt-out did not save')
   await sleep(200)
   assert(await engine("require('hotw/fullBodyRenderer').diagnostics().eyes.enabled")===true,'Passenger opt-out disabled driver eyes')
   passenger().click()
   await until(async()=>await engine("require('hotw/passengers').diagnostics().options.animation.eyes")===true,'Passenger opt-in did not save')
   await engine('screenshot.doScreenshot(nil,nil,"/settings/hotw_ui_grip_eye_toggle","png")')
   await window.bngVue.gotoGameState('play');result.success=true
   result.mainToggle=true;result.passengerLink=true;result.nativeEyes=true
  }catch(e){result.error=String(e.stack||e)}
  api.engineLua('extensions.hotwTabTest.uiResult(jsonDecode('+JSON.stringify(JSON.stringify(result))+'))')
 })
}
