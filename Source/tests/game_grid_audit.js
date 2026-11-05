// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import {useBridge} from '@/bridge'
const sleep=ms=>new Promise(r=>setTimeout(r,ms))
const assert=(ok,msg)=>{if(!ok)throw Error(msg)}
const visible=e=>e&&e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'
async function until(f,msg){for(let i=0;i<100;i++){if(f())return;await sleep(80)}throw Error(msg)}
export function onLoad(){
 const {api,events}=useBridge()
 events.on('HotwGridAudit',async()=>{
  const result={success:false,switches:[]}
  try{
   result.torqueApi=await new Promise(resolve=>api.engineLua('(function() local r={} for k,v in pairs(TorqueScriptLua) do r[k]=type(v) end return r end)()',resolve))
   await window.bngVue.gotoGameState('pause');await sleep(650)
   const button=text=>[...document.querySelectorAll('button')].find(e=>visible(e)&&e.textContent.includes(text))
   button('Mods')?.click();await until(()=>button('HOTW Settings'),'HOTW menu missing');button('HOTW Settings').click()
   await until(()=>document.querySelector('.hotw-panel'),'HOTW panel missing')
   const host=document.querySelector('.hotw-panel')
   await until(()=>!host.querySelector('[data-hotw-tab="arms"]').disabled,'Menu busy')
   await until(()=>[...host.querySelectorAll('[aria-label="Enable editing"]')].find(visible),'Body edit toggle missing')
   const toggle=[...host.querySelectorAll('[aria-label="Enable editing"]')].find(visible)
   assert(toggle,'Body edit toggle missing');toggle.click()
   const range=()=>[...host.querySelectorAll('.hotw-axis-track input[type="range"]')].find(visible)
   await until(()=>range()&&!range().disabled,'Body editor did not start')
   const set=value=>{const e=range();e.value=value;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))}
   const mode=()=>host.querySelector('[aria-label="Body edit mode"]')
   set(.04);await sleep(300)
   for(let i=0;i<8;i++){
    const previous=range();mode().querySelector('[data-testid="next-btn"]').click();await sleep(220)
    assert(range()!==previous,'Slider retained the previous unit/range state')
    assert(Number(range().max)===180,'Rotation scale wrong')
    if(i===0){set(24);await sleep(220)}
    assert(Math.abs(Number(range().value)-24)<.001,'Twist value changed during mode switching')
    mode().querySelector('[data-testid="previous-btn"]').click();await sleep(220)
    assert(Math.abs(Number(range().value)-.04)<1e-6,'Depth value changed during mode switching')
    assert(Number(range().max)<1,'Depth retained angular scale')
    const positions=range().style.backgroundPosition
    for(const match of positions.matchAll(/(-?[\d.]+)%/g))assert(Number(match[1])>=-100&&Number(match[1])<=100,'Native marker outside slider: '+positions)
    result.switches.push({value:range().value,background:positions})
   }
   await new Promise(resolve=>api.engineLua('screenshot.doScreenshot(nil,nil,"/settings/hotw_ui_grip_grid_modes","png")',resolve))
   button('Cancel').click();await sleep(250)
   result.success=true
  }catch(e){result.error=String(e.stack||e)}
  api.engineLua('extensions.hotwTabTest.uiResult(jsonDecode('+JSON.stringify(JSON.stringify(result))+'))')
 })
}
