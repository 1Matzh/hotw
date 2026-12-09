// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import {useBridge} from '@/bridge'
import {setFocus} from '@/services/uiNavFocus'
import {eventFirer} from '@/services/uiNav'
const sleep=ms=>new Promise(r=>setTimeout(r,ms))
const assert=(ok,message)=>{if(!ok)throw Error(message)}
async function until(check,message){for(let i=0;i<100;i++){if(check())return;await sleep(80)}throw Error(message)}
export function onLoad(){
 const {api,events}=useBridge()
 const lua=code=>new Promise(resolve=>api.engineLua('(function() '+code+' end)()',resolve))
 events.on('HotwPassengerUITest',async()=>{
  const result={success:false}
  try{
   await window.bngVue.gotoGameState('pause');await sleep(500)
   const button=text=>[...document.querySelectorAll('button')].find(e=>e.getClientRects().length&&e.textContent.includes(text))
   button('Mods')?.click();await until(()=>button('HOTW Settings'),'HOTW menu missing');button('HOTW Settings').click()
   await until(()=>document.querySelector('.hotw-panel'),'HOTW panel missing')
   const host=document.querySelector('.hotw-panel')
   host.querySelector('[data-hotw-tab="character"]').click()
   await until(()=>host.querySelectorAll('.hotw-seat-button').length===4,'Vehicle map missing')
   await until(()=>!host.querySelector('[data-hotw-tab="arms"]').disabled,'Character UI remained busy')
   assert(host.querySelectorAll('.hotw-passenger-choice').length===host.querySelectorAll('.hotw-character-card').length,'Eligibility icons missing')
   const option=host.querySelector('[aria-label="Apply Head physics to passengers"]');assert(option,'Shared passenger animation target missing')
   const main=host.querySelector('[aria-label="Enable head physics"]');assert(main,'Shared head physics toggle missing')
   assert(host.querySelectorAll('[aria-label="Enable head physics"]').length===1,'Duplicated head physics options')
   const height=host.querySelector('[aria-label="Rear passenger height"]');assert(height,'Rear passenger height slider missing')
   height.scrollIntoView({block:'center'});const range=height.matches('input')?height:height.querySelector('input[type="range"]')
   assert(range,'Native height range missing');range.value=-12;range.dispatchEvent(new Event('input',{bubbles:true}));range.dispatchEvent(new Event('change',{bubbles:true}));await sleep(100)
   const heightApply=height.closest('.hotw-setting').querySelector('button');assert(!heightApply.disabled,'Height Apply stayed disabled');heightApply.click();await sleep(350)
   assert(await lua('return extensions.hotw.getPassengers().rearHeight')===-.12,'Height was not saved globally')
   option.click();await sleep(350)
   assert(await lua('return require("hotw/passengers").diagnostics().options.animation.headPhysics')===false,'Passenger target did not disable physics')
   assert(await lua('return require("hotw/uiSettings").get().animation.headPhysics')===true,'Passenger target changed the driver')
   option.click();await sleep(350)
   main.click();await sleep(350)
   assert(option.disabled,'Passenger target remained interactive with main toggle off')
   assert(option.getAttribute('aria-pressed')==='true','Disabling main toggle lost the saved passenger target')
   assert(await lua('return require("hotw/passengers").diagnostics().options.animation.headPhysics')===false,'Main toggle did not disable passenger physics')
   main.click();await sleep(350)
   assert(!option.disabled,'Passenger target did not re-enable')
   const selected=await lua('return extensions.hotw.getCharacters().selected')
   const poolButton=host.querySelector('.hotw-passenger-choice:not(.is-allowed)')
   poolButton.scrollIntoView({block:'center'});poolButton.click()
   await until(()=>poolButton.getAttribute('aria-pressed')==='true','Eligibility did not change')
   assert(await lua('return extensions.hotw.getCharacters().selected')===selected,'Eligibility changed driver character')
   const driver=host.querySelector('.hotw-seat-button.is-driver');assert(driver.disabled,'Driver seat was editable')
   let empty=host.querySelector('.hotw-seat-button:not(.is-driver):not(.is-occupied)')
   assert(empty,'No vacant test seat');empty.scrollIntoView({block:'center'});empty.click()
   await until(()=>empty.getAttribute('aria-pressed')==='true','Seat click did not add passenger')
   events.emit('RecentDevicesChanged',['gamepad0','keyboard0','mouse0']);await sleep(100)
   setFocus(empty,true,false);eventFirer('ok')(1);await sleep(70);eventFirer('ok')(0)
   await until(()=>empty.getAttribute('aria-pressed')==='false','Controller OK did not remove passenger')
   const headings=[...host.querySelectorAll('.hotw-section-links button')].map(e=>e.getAttribute('aria-label'))
   assert(headings.join(',')==='Characters,Passengers,Visibility,Animation,Colors','Shared character sections missing')
   for(const width of [480,320,280]){
    host.style.width=width+'px';host.style.maxWidth=width+'px';await sleep(100)
    const scroll=host.querySelector('.hotw-scroll');assert(scroll.scrollWidth<=scroll.clientWidth+2,'Passenger layout overflow at '+width)
    const entry=host.querySelector('.hotw-character-card.selected')?.closest('.hotw-character-entry')
    if(entry){const a=entry.querySelector('.hotw-passenger-choice').getBoundingClientRect(),b=entry.querySelector('.hotw-character-check').getBoundingClientRect();assert(a.bottom<=b.top||b.bottom<=a.top||a.right<=b.left||b.right<=a.left,'Passenger/equipped badges overlap at '+width)}
   }
   assert(!host.querySelector('.hotw-passengers .icon-not-found'),'Missing passenger icon')
   const badge=host.querySelector('.hotw-passenger-choice.is-allowed');assert(getComputedStyle(badge).backgroundColor==='rgb(255, 102, 0)'||getComputedStyle(badge).backgroundColor==='rgb(255, 109, 0)','Allowed passenger badge does not use orange accent')
   const background=badge.querySelector(':scope > .bng-background');assert(background&&getComputedStyle(background).backgroundColor===getComputedStyle(badge).backgroundColor,'Native badge background hides the active color')
   assert(getComputedStyle(background).borderRadius==='50%','Native passenger badge is not circular')
   const version=await lua('return extensions.hotw.getVersion()')
   assert(version&&host.querySelector('.hotw-version').textContent===`v${version}`,'UI version mismatch')
   host.style.width='480px';host.style.maxWidth='480px';empty.scrollIntoView({block:'center'})
   await lua("screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_passenger_map','png');return true")
   await window.bngVue.gotoGameState('play');await sleep(300)
   result.success=true
  }catch(e){result.error=String(e)}
  await lua('extensions.hotwTabTest.uiResult(jsonDecode('+JSON.stringify(JSON.stringify(result))+'));return true')
 })
}
