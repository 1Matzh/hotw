// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import {createApp,nextTick} from 'vue'
import {getComponent} from '@/services/modManager/compiler'
import {useBridge} from '@/bridge'
const sleep=ms=>new Promise(r=>setTimeout(r,ms))
export function onLoad(){
  const {api,events}=useBridge()
  events.on('HotwCharacterColorsUIStart',async()=>{
    const result={success:false},errors=[],notices=[];let app,host
    const notification=value=>{if(value?.label==='hotw-color-status')notices.push(value)}
    events.on('toastrMsg',notification)
    try{
      for(const name of ['ColorWheel','CharacterColors','CharacterPanel','CalibrationMain']){
        const data=await getComponent('/ui/ui-vue/mods/hotw/'+name+'.vue')
        if(data.error || !data.component)throw Error(name+': '+data.error)
      }
      const data=await getComponent('/ui/ui-vue/mods/hotw/CharacterColors.vue')
      host=document.createElement('div');host.className='hotw-panel';host.style.cssText='position:fixed;left:20px;top:20px;width:420px;height:90vh;overflow:auto;z-index:10000'
      document.body.appendChild(host);app=createApp(data.component,{character:'brian'})
      app.config.errorHandler=e=>errors.push(String(e));app.mount(host)
      for(let i=0;i<100&&!host.querySelector('.hotw-color-disc');i++)await sleep(100)
      await sleep(400);await nextTick()
      const wheels=host.querySelectorAll('.hotw-color-disc')
      if(wheels.length!==2)throw Error('Both color groups must have a wheel')
      const dot=wheels[0].querySelector('.hotw-color-dot'),before=dot.style.cssText
      wheels[0].dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}))
      await nextTick()
      wheels[0].dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowUp',bubbles:true}));await nextTick()
      if(dot.style.cssText===before)throw Error('Keyboard did not move color selection')
      const range=host.querySelector('[aria-label="Clothing & accessories brightness"]')
      range.value=.25;range.dispatchEvent(new Event('input',{bubbles:true}));await nextTick()
      if(!host.textContent.includes('25%'))throw Error('Lightness control did not update')
      if(host.querySelector('[aria-label="Apply Clothing & accessories color"]').disabled)throw Error('Changed color did not enable Apply')
      if(!host.querySelector('[aria-label="Skin & hair brightness"]'))throw Error('Independent skin color control missing')
      if(host.querySelector('.hotw-color-effect')||/Hue shift|Colorize|Intensity/.test(host.textContent))throw Error('Technical color options are still visible')
      host.querySelector('[aria-label="Apply Clothing & accessories color"]').click()
      const state=()=>new Promise(resolve=>api.engineLua('extensions.hotw.getCharacterColors()',resolve))
      let saved
      for(let i=0;i<50;i++){await sleep(150);saved=await state();if(!saved.busy&&saved.values.clothing.lightness===.25)break}
      result.saved=saved;result.notices=notices
      if(saved.busy||saved.error||saved.values.clothing.mode!=='colorize'||saved.values.clothing.lightness!==.25||saved.values.skin.strength!==0)throw Error('Apply did not save the requested group independently with the selected color')
      if(errors.length)throw Error(errors.join('; '))
      result.success=true;result.wheels=2;result.keyboard=true;result.lightness=true;result.independentGroups=true;result.apply=true
    }catch(e){result.error=String(e)}
    finally{app?.unmount();host?.remove();events.off('toastrMsg',notification)}
    api.engineLua('extensions.hotwCharacterColorsTest.uiResult(jsonDecode([=['+JSON.stringify(result)+']=]))')
  })
}
