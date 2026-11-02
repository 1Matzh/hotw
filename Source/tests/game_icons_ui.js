// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import {createApp,h,nextTick} from 'vue'
import {getComponent} from '@/services/modManager/compiler'
import {useBridge} from '@/bridge'

export async function onLoad(){
  const {api,events}=useBridge()
  events.on('HotwIconsTestStart',async()=>{
    const result={success:false},errors=[]
    let app,host
    try{
      const components={}
      for(const name of ['HotwIcon','HotwSelect','FeetCalibration','CharacterPanel','CalibrationMain']){
        const compiled=await getComponent('/ui/ui-vue/mods/hotw/'+name+'.vue')
        if(compiled.error || !compiled.component)throw Error(name+': '+compiled.error)
        components[name]=compiled.component
      }
      host=document.createElement('div')
      host.style.cssText='position:fixed;left:20px;top:20px;z-index:10000;color:#f60;font-size:24px'
      document.body.appendChild(host)
      let value='first'
      app=createApp({render:()=>h('div',[
        ...['hand','feet','body','character','wheel','pedal'].map(name=>h(components.HotwIcon,{name})),
        h(components.HotwSelect,{modelValue:value,options:['first','second'],config:{value:x=>x,label:x=>x},'onUpdate:modelValue':v=>value=v})
      ])})
      app.config.errorHandler=error=>errors.push(String(error))
      app.mount(host);await nextTick()
      if(host.querySelectorAll('svg.hotw-icon').length!==8)throw Error('Missing original icons or selector arrows')
      for(const svg of host.querySelectorAll('svg')){
        if(!svg.querySelector('path[d]') || svg.getBoundingClientRect().width<10)throw Error('SVG did not render')
      }
      if(host.querySelector('.bng-icon,.icon-not-found'))throw Error('Selector still displays game icons')
      host.querySelector('[data-testid="next-btn"]').click();await nextTick()
      if(value!=='second')throw Error('Custom selector arrow did not change selection')
      if(errors.length)throw Error(errors.join('; '))
      result.success=true;result.compiled=Object.keys(components);result.svgCount=8;result.selectorWorks=true
    }catch(error){result.error=String(error)}
    finally{app?.unmount();host?.remove()}
    api.engineLua('extensions.hotwPedalLoadingTest.iconResult(jsonDecode([=['+JSON.stringify(result)+']=]))')
  })
}
