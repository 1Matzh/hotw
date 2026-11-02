// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import { getComponent } from '@/services/modManager/compiler'
import { useBridge } from '@/bridge'

const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms))
const assert=(condition,message)=>{if(!condition)throw Error(message)}
async function until(predicate,message){
  for(let n=0;n<180;n++){if(predicate())return;await sleep(150)}
  throw Error(message)
}
const visible=element=>!!element && element.getBoundingClientRect().height>0 && getComputedStyle(element).visibility!=='hidden'
const panelNow=()=>Array.from(document.querySelectorAll('.hotw-panel')).find(visible)
const globalButton=text=>Array.from(document.querySelectorAll('button')).find(element=>visible(element)&&element.textContent.includes(text))

export async function onLoad(){
  const {api,events}=useBridge()
  const lua=code=>new Promise(resolve=>api.engineLua(code,resolve))
  const capture=async name=>{
    await sleep(700)
    await lua("(function() screenshot.doScreenshot(nil,nil,'/settings/hotw_beta_"+name+"','png'); return true end)()")
    await sleep(1500)
  }
  const compiled=await getComponent('/ui/ui-vue/mods/hotw/CalibrationMain.vue')
  await lua('extensions.hotw.calibrationTestUI('+(!compiled.error&&!!compiled.component)+')')
  let blurBefore,interfaceBefore,toasts=0,status=[]
  events.on('toastrMsg',value=>{if(value?.label==='hotw-editor-status')status.push(value);if(value?.title==='Hands on the Wheel: Warnings'&&value.msg?.startsWith("Motion blur can blur the driver's hands"))toasts++})
  blurBefore=await lua("{enabled=settings.getValue('PostFXMotionBlurEnabled'),strength=settings.getValue('PostFXMotionBlurStrength')}")
  await lua("(function() settings.setValue('PostFXMotionBlurEnabled',true); settings.setValue('PostFXMotionBlurStrength',.3); return true end)()")

  events.on('HotwTestUIStart',async()=>{
    const result={finished:true},errors=[]
    const mark=phase=>api.engineLua('extensions.hotw.calibrationTestUI(jsonDecode([=['+JSON.stringify({finished:false,phase})+']=]))')
    const onError=event=>errors.push(event.message||String(event.reason||event.error))
    window.addEventListener('error',onError);window.addEventListener('unhandledrejection',onError)
    try{
      mark('opening beta menu')
      await window.bngVue.gotoGameState('pause');await sleep(700)
      if(!panelNow()){globalButton('Mods')?.click();await until(()=>panelNow()||globalButton('HOTW Settings'),'Mods page missing')}
      if(!panelNow())globalButton('HOTW Settings')?.click()
      await until(panelNow,'Mod panel missing')
      const panel=panelNow(),button=text=>Array.from(panel.querySelectorAll('button')).find(element=>element.textContent.trim().endsWith(text))
      interfaceBefore=await lua('extensions.hotw.getInterfaceSettings()')
      assert(Array.from(panel.querySelectorAll('.hotw-tabs button')).map(element=>element.lastElementChild.textContent.trim()).join('|')==='Body|Hands|Feet|Debug','Tab order')
      assert(panel.querySelector('.hotw-tabs .active').textContent.trim().endsWith('Body'),'Default tab')
      assert(panel.querySelector('.hotw-grid').getAttribute('tabindex')==='-1','Disabled grid focus')
      assert(panel.querySelector('.hotw-options.hotw-disabled')&&panel.querySelector('[aria-label="Elbow bend"]').disabled,'Calibration must be gray and disabled')
      const buildsBefore=await lua('extensions.hotw.betaBuildCount()')
      panel.querySelector('[aria-label="Natural elbows"]').click();await sleep(300)
      assert(await lua('extensions.hotw.betaBuildCount()')===buildsBefore,'Disabled switch changed the animation')
      assert(!panel.querySelector('.hotw-warning'),'Motion blur should use only the native toast')
      assert(toasts===0,'Obsolete motion blur warning appeared')
      await sleep(1500);assert(toasts===1,'Duplicate toast')
      await capture('disabled')

      mark('enabling editing')
      panel.querySelector('[aria-label="Enable editing"]').click()
      await until(()=>status.some(value=>value.msg==='Loading, please wait...'),'Loading notification missing');assert(!panel.querySelector('.hotw-loading,.hotw-message'),'Transient menu notice remains')
      await until(()=>button('Save')&&panel.getAttribute('aria-busy')!=='true','Editor did not finish loading')
      assert(!panel.querySelector('.icon-not-found'),'Body contains an invalid icon')
      for(let element=panel;element;element=element.parentElement)element.scrollTop=0
      await capture('body_ui')
      const original=await lua('extensions.hotw.getWheelSettings()')
      if(original.values.arms.natural===false){panel.querySelector('[aria-label="Natural elbows"]').click();await until(()=>panel.getAttribute('aria-busy')!=='true','Natural elbows did not finish')}
      const before=await lua('extensions.hotw.betaBuildCount()')
      const bend=panel.querySelector('[aria-label="Elbow bend"]'),chosen=original.values.arms.bend===-.15?-.2:-.15
      for(let i=0;i<20;i++){bend.value=String(chosen);bend.dispatchEvent(new Event('input',{bubbles:true}))}
      await sleep(800)
      assert(await lua('extensions.hotw.betaBuildCount()')===before,'Elbow slider rebuilt the animation')
      assert(button('Save').disabled,'Save accepted an unapplied bend')
      mark('applying elbow bend')
      panel.querySelector('[aria-label="Apply elbow bend"]').click()
      await until(()=>status.at(-1)?.msg==='Applying elbow bend, please wait...','Apply notification missing')
      await until(()=>panel.getAttribute('aria-busy')!=='true'&&!button('Save').disabled,'Apply did not finish')
      const after=await lua('extensions.hotw.getWheelSettings()')
      assert(Math.abs(after.values.arms.bend-chosen)<1e-6,'Applied bend does not match slider')
      assert(await lua('extensions.hotw.betaBuildCount()')===before+1,'Apply must rebuild once')
      result.elbow={before:original.values.arms.bend,after:after.values.arms.bend,builds:1}
      for(let element=bend;element;element=element.parentElement)element.scrollTop=element.scrollHeight
      await sleep(200)
      await capture('applied')
      button('Cancel').click();await until(()=>!button('Save'),'Cancel failed')
      const cancelled=await lua('extensions.hotw.getWheelSettings()')
      assert(Math.abs(cancelled.values.arms.bend-original.values.arms.bend)<1e-6,'Cancel did not restore saved bend')
      for(const tab of ['Hands','Debug']){
        Array.from(panel.querySelectorAll('.hotw-tabs button')).find(element=>element.textContent.trim().endsWith(tab)).click()
        await sleep(250)
        assert(!panel.querySelector('.icon-not-found'),tab+' contains an invalid icon')
        await capture(tab.toLowerCase()+'_ui')
      }
      await lua("(function() settings.setValue('PostFXMotionBlurEnabled',false); return true end)()")
      assert(status.some(value=>value.msg==='Editing mode is ready.'&&value.type==='success'),'Ready notification missing');assert(status.some(value=>value.msg==='Elbow bend applied.'&&value.type==='success'),'Applied notification missing');result.toasts=toasts;result.status=status;result.success=true
      assert(errors.length===0,'Vue errors: '+errors.join(' / '))
    }catch(error){result.success=false;result.error=String(error);result.panelText=panelNow()?.textContent;result.vueErrors=errors}
    finally{
      window.removeEventListener('error',onError);window.removeEventListener('unhandledrejection',onError)
      try{await window.bngVue.gotoGameState('play')}catch(error){}
      if(interfaceBefore)await lua('extensions.hotw.applyInterfaceSettings(jsonDecode([=['+JSON.stringify(interfaceBefore)+']=]))')
      if(blurBefore)await lua('(function() local s=jsonDecode([=['+JSON.stringify(blurBefore)+']=]); settings.setValue("PostFXMotionBlurEnabled",s.enabled); settings.setValue("PostFXMotionBlurStrength",s.strength); return true end)()')
    }
    await lua('extensions.hotw.calibrationTestUI(jsonDecode([=['+JSON.stringify(result)+']=]))')
  })
}
