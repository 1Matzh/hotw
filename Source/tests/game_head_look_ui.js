// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import {nextTick} from 'vue'
import {getComponent} from '@/services/uiMods/compiler'
import {useBridge} from '@/bridge'
const sleep=ms=>new Promise(r=>setTimeout(r,ms))
async function until(check){for(let i=0;i<100;i++){if(check())return;await sleep(100)}throw Error('UI condition timed out')}
export function onLoad(){
  const {api,events}=useBridge()
  events.on('HotwHeadLookUIStart',async()=>{
    const result={success:false};let host,bindings
    try{
      // Open the same pause-menu route used by the player.
      await window.bngVue.gotoGameState('pause');await sleep(700)
      for(const name of ['FeetCalibration','CalibrationMain','CharacterPanel','CharacterColors','ColorWheel']){
        const data=await getComponent('/ui/ui-vue/mods/hotw/'+name+'.vue')
        if(data.error||!data.component)throw Error(name+': '+data.error)
      }
      const visible=e=>e&&e.getBoundingClientRect().height>0&&getComputedStyle(e).visibility!=='hidden'
      const panel=()=>[...document.querySelectorAll('.hotw-panel')].find(visible)
      const globalButton=text=>[...document.querySelectorAll('button')].find(e=>visible(e)&&e.textContent.includes(text))
      if(!panel()){globalButton('Mods')?.click();await until(()=>panel()||globalButton('HOTW Settings'))}
      if(!panel())globalButton('HOTW Settings')?.click()
      result.phase='native mod menu';await until(panel);host=panel()
      result.phase='initial grid';await until(()=>host.querySelector('.hotw-grid'))
      bindings=host.__vueParentComponent?.setupState
      if(!bindings||!('session' in bindings))throw Error('Calibration component bindings missing')
      for(const tab of ['Body','Hands']){
        [...host.querySelectorAll('.hotw-tabs button')].find(b=>b.textContent.trim()===tab).click()
        await nextTick();await sleep(300)
        const copy=()=>[...host.querySelectorAll('.hotw-setting-copy')].find(n=>n.querySelector('strong')?.textContent==='Adjustment')
        if(!copy()?.classList.contains('hotw-disabled')||Number(getComputedStyle(copy()).opacity)>.6)throw Error(tab+' Adjustment is not dimmed')
        // Test rendering states directly. Native editor open/preview/close is
        // exercised by Lua before this UI check; no browser animation-frame
        // scheduling is needed in the hidden validation window.
        bindings[tab==='Body'?'armMode':'mode']='rotation';await nextTick();await sleep(100)
        bindings.session=999999;await nextTick()
        if(copy().classList.contains('hotw-disabled'))throw Error(tab+' active Adjustment remains dimmed')
        const text=host.querySelector('.hotw-editor').textContent
        if(!text.includes('\u00b0')||text.includes('\u00c2')||text.includes('\ufffd'))throw Error(tab+' degree text is corrupted: '+text)
        bindings.session=null;await nextTick()
        if(!copy().classList.contains('hotw-disabled'))throw Error(tab+' disabled Adjustment is not dimmed again')
      }
      result.success=true;result.disabledAdjustment=true;result.degrees=true
    }catch(e){result.error=String(e);result.text=host?.textContent?.slice(0,3000)}
    finally{if(bindings)bindings.session=null;await window.bngVue.gotoGameState('play')}
    api.engineLua('extensions.hotwHandAnchorTest.uiResult(jsonDecode([=['+JSON.stringify(result)+']=]))')
  })
}
