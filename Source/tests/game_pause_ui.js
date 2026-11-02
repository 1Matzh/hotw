// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import { getComponent } from '@/services/modManager/compiler'
import { useBridge } from '@/bridge'

const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms))
async function until(predicate,message='UI action timed out'){
  for(let attempt=0;attempt<120;attempt++){
    if(predicate())return
    await sleep(200)
  }
  throw Error(message)
}
async function readUntil(lua,predicate,message){
  let value
  for(let attempt=0;attempt<80;attempt++){
    value=await lua('extensions.hotw.getWheelSettings()')
    if(predicate(value))return value
    await sleep(50)
  }
  throw Error(message)
}

const visible=element=>{
  if(!element)return false
  const rect=element.getBoundingClientRect()
  const style=getComputedStyle(element)
  return rect.width>0 && rect.height>0 && style.display!=='none' && style.visibility!=='hidden'
}
const visibleButton=text=>Array.from(document.querySelectorAll('button')).find(button=>visible(button) && button.textContent.trim().includes(text))
const visiblePanel=()=>Array.from(document.querySelectorAll('.hotw-panel')).find(visible)

async function openActualPanel(){
  await window.bngVue.gotoGameState('pause')
  await sleep(700)
  if(visiblePanel())return visiblePanel()
  const mods=visibleButton('Mods')
  if(mods){mods.click();await until(()=>visiblePanel()||visibleButton('HOTW Settings'),'Mods page did not open')}
  if(visiblePanel())return visiblePanel()
  const hotw=visibleButton('HOTW Settings')
  if(hotw){hotw.click();await sleep(700)}
  await until(()=>visiblePanel(),'HOTW Settings was not available in the actual pause menu')
  return visiblePanel()
}

export async function onLoad(){
  const {api,events}=useBridge()
  const lua=code=>new Promise(resolve=>api.engineLua(code,resolve))
  const data=await getComponent('/ui/ui-vue/mods/hotw/CalibrationMain.vue')
  await lua('extensions.hotw.calibrationTestUI('+(!data.error && !!data.component)+')')

  events.on('HotwTestUIStart',async()=>{
    const result={finished:true}
    let interfaceBefore
    const errors=[]
    const onError=event=>errors.push(event.message || String(event.error || event))
    const onRejection=event=>errors.push(String(event.reason))
    const mark=phase=>api.engineLua('extensions.hotw.calibrationTestUI(jsonDecode([=['+JSON.stringify({finished:false,phase})+']=]))')
    window.addEventListener('error',onError)
    window.addEventListener('unhandledrejection',onRejection)

    try{
      mark('opening actual pause menu')
      const panel=await openActualPanel()
      interfaceBefore=await lua('extensions.hotw.getInterfaceSettings()')
      const actorAtPanelOpen=await lua("require('hotw/animatedActor').diagnostics()")
      if(actorAtPanelOpen.editorActive)throw Error('Opening Mods activated the heavy editor before user confirmation')
      const enableEditing=panel.querySelector('[aria-label="Enable editing"]')
      if(!enableEditing)throw Error('Enable editing toggle was not available')
      enableEditing.click()
      await until(()=>panel.getAttribute('aria-busy')!=='true'&&visibleButton('Save'),'Editor did not start after Enable editing')
      const actorAfterEnable=await lua("require('hotw/animatedActor').diagnostics()")
      if(!actorAfterEnable.editorActive)throw Error('Enable editing did not activate the editor actor')
      if(actorAfterEnable.editorPositions.some(value=>Math.abs(value-.5)>.0001))throw Error('Editor additive axes did not start at the saved pose')
      result.lazyEditor={before:actorAtPanelOpen,after:actorAfterEnable}
      enableEditing.click()
      await until(()=>!visibleButton('Save')&&panel.getAttribute('aria-busy')!=='true','Editing toggle did not turn the editor off')
      const actorAfterDisable=await lua("require('hotw/animatedActor').diagnostics()")
      if(actorAfterDisable.editorActive)throw Error('Editing toggle left the editor actor active')
      enableEditing.click()
      await until(()=>panel.getAttribute('aria-busy')!=='true'&&visibleButton('Save'),'Editing toggle did not turn the editor on again')
      result.editToggle={enabled:actorAfterEnable,disabled:actorAfterDisable}
      const handsTab=Array.from(panel.querySelectorAll('button')).find(button=>button.textContent.trim().endsWith('Hands'))
      if(!handsTab)throw Error('Hands submenu was not available')
      handsTab.click()
      await until(()=>panel.querySelector('[aria-label="Editing hand"]'),'Hands submenu did not open')
      await until(()=>panel.querySelector('.hotw-grid') && panel.getAttribute('aria-busy')!=='true','Actual hand editor did not open')
      for(let element=panel;element;element=element.parentElement)element.scrollTop=0
      await lua("(function() screenshot.doScreenshot(nil,nil,'/settings/hotw_calibration_hands','png'); return true end)()")
      await sleep(400)
      const before=await lua('extensions.hotw.getWheelSettings()')
      const actorBefore=await lua("require('hotw/animatedActor').diagnostics()")
      panel.style.visibility='hidden'
      await sleep(100)
      await lua("(function() screenshot.doScreenshot(nil,nil,'/settings/hotw_hand_mesh_before','png'); return true end)()")
      panel.style.visibility=''
      await sleep(300)
      const grid=panel.querySelector('.hotw-grid')
      grid.setPointerCapture=()=>{}
      const rect=grid.getBoundingClientRect()
      result.gridRect={width:rect.width,height:rect.height}
      if(rect.width<100 || rect.height<100)throw Error('Actual pause-menu grid did not receive a usable size')
      const pointer=(type,x,y)=>grid.dispatchEvent(new PointerEvent(type,{pointerId:73,clientX:x,clientY:y,button:0,buttons:type==='pointerup'?0:1,bubbles:true}))

      mark('dragging actual grid')
      pointer('pointerdown',rect.left+rect.width*.5,rect.top+rect.height*.5)
      for(let index=1;index<=12;index++){
        pointer('pointermove',rect.left+rect.width*(.5+.18*index/12),rect.top+rect.height*(.5-.16*index/12))
        await sleep(24)
      }
      pointer('pointerup',rect.left+rect.width*.68,rect.top+rect.height*.34)
      const afterGrid=await readUntil(lua,value=>value.values.L.position.some((number,index)=>Math.abs(number-before.values.L.position[index])>.01),'Grid preview did not reach the game state')
      const actorAfterGrid=await lua("require('hotw/animatedActor').diagnostics()")
      const gridDelta=afterGrid.values.L.position.map((value,index)=>value-before.values.L.position[index])
      if(gridDelta[0]>=-.01)throw Error('Grid left/right direction is inverted')
      if(actorAfterGrid.creates!==actorBefore.creates)throw Error('Live grid adjustment recreated the actor')
      if(actorAfterGrid.poseUpdates<=actorBefore.poseUpdates)throw Error('Live grid adjustment did not scrub the native animation')

      mark('moving actual depth slider')
      const slider=panel.querySelector('.hotw-slider')
      const controlTarget=.06
      slider.value=String(controlTarget)
      slider.dispatchEvent(new Event('input',{bubbles:true}))
      slider.dispatchEvent(new Event('change',{bubbles:true}))
      const afterDepth=await readUntil(lua,value=>Math.abs(value.values.L.position[1]+controlTarget)<.001,'Depth preview did not reach the game state')
      const actorAfterDepth=await lua("require('hotw/animatedActor').diagnostics()")
      if(Math.abs(afterDepth.values.L.position[1]+controlTarget)>.001)throw Error('Up on depth did not move the hand forward')
      if(actorAfterDepth.creates!==actorBefore.creates)throw Error('Live depth adjustment recreated the actor')
      panel.style.visibility='hidden'
      await sleep(100)
      await lua("(function() screenshot.doScreenshot(nil,nil,'/settings/hotw_hand_mesh_after','png'); return true end)()")
      panel.style.visibility=''
      await sleep(300)
      result.gridDelta=gridDelta
      result.depthDelta=afterDepth.values.L.position[1]-before.values.L.position[1]
      result.liveActor={before:actorBefore,afterGrid:actorAfterGrid,afterDepth:actorAfterDepth}

      mark('testing arms submenu')
      const armsTab=Array.from(panel.querySelectorAll('button')).find(button=>button.textContent.trim().endsWith('Body'))
      if(!armsTab)throw Error('Arms submenu was not available')
      armsTab.click()
      await until(()=>panel.querySelector('[aria-label="Body placement grid"]'),'Arms submenu did not open')
      for(let element=panel;element;element=element.parentElement)element.scrollTop=0
      await lua("(function() screenshot.doScreenshot(nil,nil,'/settings/hotw_calibration_arms','png'); return true end)()")
      await sleep(400)
      const armBefore=await lua('extensions.hotw.getWheelSettings()')
      const armActorBefore=await lua("require('hotw/animatedActor').diagnostics()")
      const armGrid=panel.querySelector('.hotw-grid'),armRect=armGrid.getBoundingClientRect()
      const armPointer=(type,x,y)=>armGrid.dispatchEvent(new PointerEvent(type,{pointerId:74,clientX:x,clientY:y,button:0,buttons:type==='pointerup'?0:1,bubbles:true}))
      armGrid.setPointerCapture=()=>{}
      armPointer('pointerdown',armRect.left+armRect.width*.5,armRect.top+armRect.height*.5)
      armPointer('pointermove',armRect.left+armRect.width*.58,armRect.top+armRect.height*.45)
      armPointer('pointerup',armRect.left+armRect.width*.58,armRect.top+armRect.height*.45)
      const armAfter=await readUntil(lua,value=>value.values.arms.position.some((number,index)=>Math.abs(number-armBefore.values.arms.position[index])>.01),'Arm alignment did not reach the game state')
      const armActorAfter=await lua("require('hotw/animatedActor').diagnostics()")
      if(armActorAfter.creates!==armActorBefore.creates)throw Error('Arm alignment recreated the actor')
      result.armDelta=armAfter.values.arms.position.map((value,index)=>value-armBefore.values.arms.position[index])
      result.armActor={before:armActorBefore,after:armActorAfter}

      mark('testing visibility controls')
      const switches=Array.from(panel.querySelectorAll('[aria-label="Show hands"],[aria-label="Show arms"]'))
      if(switches.length<2)throw Error('Hand and arm visibility controls were not available')
      switches[1].click()
      for(let attempt=0;attempt<40;attempt++){const prefs=await lua('extensions.hotw.getInterfaceSettings()');if(prefs.visibility.arms===false)break;await sleep(50)}
      await sleep(100)
      const hiddenArms=await lua("require('hotw/animatedActor').diagnostics()")
      if(hiddenArms.partVisibility.arms!==false||!hiddenArms.meshVisibilitySupported)throw Error('Arm mesh visibility was not applied by the native actor')
      switches[1].click()
      await sleep(100)
      const resetArms=Array.from(panel.querySelectorAll('button')).find(button=>button.textContent.trim().endsWith('Reset body'))
      if(resetArms){resetArms.click();await sleep(300)}

      handsTab.click()
      await until(()=>panel.querySelector('[aria-label="Editing hand"]'),'Hands submenu did not reopen')
      const resetHands=Array.from(panel.querySelectorAll('button')).find(button=>button.textContent.trim().endsWith('Reset hands'))
      if(resetHands){resetHands.click();await sleep(300)}

      mark('testing debug submenu')
      const debugTab=Array.from(panel.querySelectorAll('button')).find(button=>button.textContent.trim().endsWith('Debug'))
      if(!debugTab)throw Error('Debug submenu was not available')
      debugTab.click()
      await until(()=>panel.textContent.includes('Debug overlay'),'Debug submenu did not open')
      const debugSwitch=panel.querySelector('.hotw-body .bng-switch')
      if(!debugSwitch)throw Error('Debug enable control was not available')
      if(!debugSwitch.classList.contains('bng-switch-on'))debugSwitch.click()
      await sleep(250)
      for(let element=panel;element;element=element.parentElement)element.scrollTop=0
      await lua("(function() screenshot.doScreenshot(nil,nil,'/settings/hotw_calibration_debug','png'); return true end)()")
      await sleep(400)
      const debugSettings=await lua('extensions.hotw.getInterfaceSettings()')
      if(!debugSettings.debug.enabled)throw Error('Debug overlay setting did not reach the game')
      result.debugSettings=debugSettings.debug
      mark('testing live steering debug')
      await lua(`(function()
        simTimeAuthority.pause(false)
        local vehicle=be:getPlayerVehicle(0)
        if vehicle then vehicle:queueLuaCommand("input.event('steering',0.4,1)") end
        return true
      end)()`)
      let steeringDebug
      for(let attempt=0;attempt<80;attempt++){
        steeringDebug=await lua("require('hotw/animatedActor').diagnostics()")
        if(Math.abs(steeringDebug.steeringAngle||0)>5)break
        await sleep(50)
      }
      if(Math.abs(steeringDebug?.steeringAngle||0)<=5)throw Error('Debug skeleton did not receive live steering angle')
      await lua("(function() screenshot.doScreenshot(nil,nil,'/settings/hotw_calibration_debug_steering','png'); return true end)()")
      await lua(`(function()
        local vehicle=be:getPlayerVehicle(0)
        if vehicle then vehicle:queueLuaCommand("input.event('steering',0,1)") end
        simTimeAuthority.pause(true)
        return true
      end)()`)
      await sleep(300)
      result.debugSteering=steeringDebug
      result.buttonLabels=Array.from(document.querySelectorAll('button')).filter(visible).map(button=>button.textContent.trim()).filter(Boolean)
      await lua("(function() screenshot.doScreenshot(nil,nil,'/settings/hotw_calibration_ui','png'); return true end)()")

      mark('closing actual pause menu')
      await window.bngVue.gotoGameState('play')
      await sleep(1800)
      const closed=await lua('extensions.hotw.getWheelSettings()')
      for(let index=0;index<3;index++){
        if(Math.abs(closed.values.L.position[index]-before.values.L.position[index])>1e-7)throw Error('Closing the menu did not discard unsaved placement')
      }
      if(visiblePanel())throw Error('Hand placement panel remained visible after closing the pause menu')
      if(errors.length)throw Error('Vue errors after close: '+errors.join(' / '))

      mark('reopening actual pause menu')
      const reopened=await openActualPanel()
      const actorAtReopen=await lua("require('hotw/animatedActor').diagnostics()")
      if(actorAtReopen.editorActive)throw Error('Reopening Mods activated the editor without confirmation')
      const enableAgain=reopened.querySelector('[aria-label="Enable editing"]')
      if(!enableAgain)throw Error('Enable editing toggle was not available after reopening')
      enableAgain.click()
      await until(()=>reopened.querySelector('.hotw-grid')&&reopened.getAttribute('aria-busy')!=='true'&&visibleButton('Save'),'Hand editor did not reopen after confirmation')
      await window.bngVue.gotoGameState('play')
      await sleep(1200)
      if(errors.length)throw Error('Vue errors after reopen: '+errors.join(' / '))
      result.success=true
    }catch(error){
      result.success=false
      result.error=String(error)
      result.hotwDiagnostics=window.__hotwDiagnostics
      result.panelText=visiblePanel()?.textContent
      result.vueErrors=errors
      result.buttonLabels=Array.from(document.querySelectorAll('button')).filter(visible).map(button=>button.textContent.trim()).filter(Boolean)
      result.route=window.location.hash
    }finally{
      window.removeEventListener('error',onError)
      window.removeEventListener('unhandledrejection',onRejection)
      try{await window.bngVue.gotoGameState('play')}catch(error){}
      if(interfaceBefore)try{await lua('extensions.hotw.applyInterfaceSettings(jsonDecode([=['+JSON.stringify(interfaceBefore)+']=]))')}catch(error){}
    }

    await lua('extensions.hotw.calibrationTestUI(jsonDecode([=['+JSON.stringify(result)+']=]))')
  })
}
