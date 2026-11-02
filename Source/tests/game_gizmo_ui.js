// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import { createApp } from 'vue'
import { getComponent } from '@/services/modManager/compiler'
import { useBridge } from '@/bridge'

const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms))
async function until(predicate,message='UI action timed out'){
  for(let attempt=0;attempt<100;attempt++){
    if(predicate())return
    await sleep(200)
  }
  throw Error(message)
}

export async function onLoad(){
  const {api,events}=useBridge()
  const lua=code=>new Promise(resolve=>api.engineLua(code,resolve))
  const data=await getComponent('/ui/ui-vue/mods/hotw/CalibrationMain.vue')
  await lua('extensions.hotw.calibrationTestUI('+(!data.error && !!data.component)+')')

  events.on('HotwTestUIStart',async()=>{
    const result={finished:true}
    const errors=[]
    let fixture,app
    const onError=event=>errors.push(event.message || String(event.error || event))
    const onRejection=event=>errors.push(String(event.reason))
    const mark=phase=>api.engineLua('extensions.hotw.calibrationTestUI(jsonDecode([=['+JSON.stringify({finished:false,phase})+']=]))')
    window.addEventListener('error',onError)
    window.addEventListener('unhandledrejection',onRejection)

    try{
      mark('mounting native BeamNG component')
      fixture=document.createElement('div')
      fixture.style.cssText='position:fixed;left:20px;top:70px;width:410px;z-index:901'
      document.body.appendChild(fixture)
      app=createApp(data.component)
      app.config.errorHandler=error=>errors.push(String(error))
      app.mount(fixture)

      await until(()=>fixture.querySelector('.hotw-grid') && !fixture.textContent.includes('Preparing'),'Hand placement panel did not open')
      const before=await lua('extensions.hotw.getWheelSettings()')
      const grid=fixture.querySelector('.hotw-grid')
      // The isolated in-game fixture does not inherit the pause card's sizing.
      // Give the editor the same concrete space it receives inside that card.
      grid.style.width='320px'
      grid.style.height='320px'
      grid.setPointerCapture=()=>{}
      const rect=grid.getBoundingClientRect()
      result.gridRect={width:rect.width,height:rect.height}
      if(rect.width<100 || rect.height<100)throw Error('In-game grid did not receive a usable size')
      const pointer=(type,x,y)=>grid.dispatchEvent(new PointerEvent(type,{pointerId:71,clientX:x,clientY:y,button:0,buttons:type==='pointerup'?0:1,bubbles:true}))

      mark('dragging grid on two axes')
      pointer('pointerdown',rect.left+rect.width*.5,rect.top+rect.height*.5)
      pointer('pointermove',rect.left+rect.width*.68,rect.top+rect.height*.34)
      pointer('pointerup',rect.left+rect.width*.68,rect.top+rect.height*.34)
      await sleep(350)
      await until(()=>!fixture.textContent.includes('Updating preview'),'Grid preview did not finish')
      const afterGrid=await lua('extensions.hotw.getWheelSettings()')
      const gridDelta=afterGrid.values.L.position.map((value,index)=>value-before.values.L.position[index])
      if(Math.abs(gridDelta[0])<.001 || Math.abs(gridDelta[2])<.001)throw Error('Diagonal grid drag did not change both visible axes')

      mark('moving depth slider')
      const slider=fixture.querySelector('.hotw-slider')
      const target=Math.max(-.2,Math.min(.2,before.values.L.position[1]+.035))
      slider.value=String(target)
      slider.dispatchEvent(new Event('input',{bubbles:true}))
      slider.dispatchEvent(new Event('change',{bubbles:true}))
      await sleep(350)
      await until(()=>!fixture.textContent.includes('Updating preview'),'Depth preview did not finish')
      const afterDepth=await lua('extensions.hotw.getWheelSettings()')
      if(Math.abs(afterDepth.values.L.position[1]-target)>.001)throw Error('Depth slider did not change the third axis')

      result.gridDelta=gridDelta
      result.depthDelta=afterDepth.values.L.position[1]-before.values.L.position[1]
      await lua("(function() screenshot.doScreenshot(nil,nil,'/settings/hotw_calibration_ui','png'); return true end)()")

      mark('canceling and closing')
      const cancel=Array.from(fixture.querySelectorAll('button')).find(button=>button.textContent.trim().startsWith('Cancel'))
      if(!cancel)throw Error('Native Cancel button was not rendered')
      cancel.click()
      await until(()=>fixture.textContent.includes('Adjust again') && !fixture.textContent.includes('Preparing'),'Cancel did not close the editor')
      const canceled=await lua('extensions.hotw.getWheelSettings()')
      for(let index=0;index<3;index++){
        if(Math.abs(canceled.values.L.position[index]-before.values.L.position[index])>1e-7)throw Error('Cancel did not restore the saved pose')
      }

      app.unmount()
      app=null
      fixture.remove()
      fixture=null
      await sleep(1200)
      if(errors.length)throw Error('Vue errors after close: '+errors.join(' / '))
      result.success=true
    }catch(error){
      result.success=false
      result.error=String(error)
      result.uiText=fixture?.textContent
      result.vueErrors=errors
    }finally{
      try{app?.unmount()}catch(error){errors.push(String(error))}
      fixture?.remove()
      window.removeEventListener('error',onError)
      window.removeEventListener('unhandledrejection',onRejection)
    }

    await lua('extensions.hotw.calibrationTestUI(jsonDecode([=['+JSON.stringify(result)+']=]))')
  })
}
