// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import {useBridge} from '@/bridge'
import {getComponent} from '@/services/uiMods/compiler'
const sleep=ms=>new Promise(r=>setTimeout(r,ms))
const assert=(ok,message)=>{if(!ok)throw Error(message)}
async function until(check,message){for(let i=0;i<160;i++){if(check())return;await sleep(100)}throw Error(message)}
export function onLoad(){
 const {api,events}=useBridge()
 const lua=code=>new Promise(resolve=>api.engineLua('(function() '+code+' end)()',resolve))
 events.on('HotwTabNavigationTest',async()=>{
  const result={success:false,nativeTabs:[],domKeydowns:0};let host
  try{
   for(const name of ['HotwIcon','CharacterColors','CharacterPanel','FeetCalibration','LeverCalibration','CalibrationMain']){
    const compiled=await getComponent('/ui/ui-vue/mods/hotw/'+name+'.vue')
    assert(!compiled.error&&compiled.component,name+': '+compiled.error)
   }
   const visible=e=>e&&e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'
   const button=text=>[...document.querySelectorAll('button')].find(e=>visible(e)&&e.textContent.includes(text))
   const panel=()=>[...document.querySelectorAll('.hotw-panel')].find(visible)
   async function open(){
    await window.bngVue.gotoGameState('pause');await sleep(600)
    if(!panel()){button('Mods')?.click();await until(()=>panel()||button('HOTW Settings'),'Mods category missing')}
    if(!panel())button('HOTW Settings').click()
    await until(panel,'HOTW panel missing');host=panel();await sleep(1200)
   }
   await open()
   const selected=()=>host.querySelector('[role="tab"][aria-selected="true"]')?.dataset.hotwTab
   const ready=()=>!host.querySelector('[data-hotw-tab="arms"]').disabled
   const keydown=e=>{if(['q','e'].includes(e.key?.toLowerCase()))result.domKeydowns++}
   window.addEventListener('keydown',keydown,true)
   assert(await lua('return require("hotw/tabInput").isEnabled()'),'Native keyboard map was not activated by the UI')
   async function press(direction,expected){
    await until(ready,'Navigation stayed busy');await sleep(180)
    const action=direction===1?'hotw_tab_next':'hotw_tab_previous'
    await lua('ActionMap.triggerBindingByNameDigital("'+action+'",true,os.clockhp()); ActionMap.triggerBindingByNameDigital("'+action+'",false,os.clockhp()); return true')
    await until(()=>selected()===expected,'Native '+action+' did not select '+expected+'; current='+selected())
    result.nativeTabs.push(expected)
   }
   assert(selected()==='arms','Unexpected initial tab')
   await press(-1,'debug');await press(1,'arms');await press(1,'hands');await press(1,'feet');await press(1,'character')
   await until(()=>host.querySelectorAll('.hotw-section-links button').length===2,'Character categories missing')
   result.categories=[...host.querySelectorAll('.hotw-section-links button')].map(e=>e.getAttribute('aria-label'))
   assert(result.categories.join(',')==='Characters,Colors','Incorrect character categories')
   await press(1,'debug');await press(1,'arms')
   assert(!host.querySelector('.hotw-tabs .hotw-icon'),'Main tabs still have icons')
   result.layouts=[]
   const scroll=host.querySelector('.hotw-scroll')
   for(const width of [480,360,320,280]){
    host.style.width=width+'px';host.style.maxWidth=width+'px';await sleep(180)
    for(const tab of ['arms','hands','feet','debug']){
     host.querySelector('[data-hotw-tab="'+tab+'"]').click();await until(ready,'Layout tab busy');await sleep(180)
     assert(scroll.scrollWidth<=scroll.clientWidth+2,'Horizontal content overflow at '+width+' in '+tab)
     for(const copy of host.querySelectorAll('.hotw-setting-copy'))if(visible(copy)){
      assert(copy.scrollWidth<=copy.clientWidth+2,'Setting text overflow at '+width+' in '+tab)
      const sibling=copy.nextElementSibling
      if(sibling&&visible(sibling)){
       const a=copy.getBoundingClientRect(),b=sibling.getBoundingClientRect()
       assert(a.right<=b.left+1||b.right<=a.left+1||a.bottom<=b.top+1||b.bottom<=a.top+1,'Setting controls overlap at '+width+' in '+tab)
      }
     }
    }
    result.layouts.push(width)
   }
   host.style.width='320px';host.style.maxWidth='320px'
   await lua('extensions.hotw.hotwTestResetCalls={};for _,name in ipairs({"resetArmEditor","resetHandEditor","resetFootEditor","resetLeverEditor"})do local key,original=name,extensions.hotw[name];extensions.hotw[key]=function(...)local counts=extensions.hotw.hotwTestResetCalls;counts[key]=(counts[key]or 0)+1;return original(...)end end;return true')
   result.confirmations=[]
   async function verifyReset(footer,method){
    const popup=()=>[...document.querySelectorAll('.popup')].find(e=>visible(e)&&e.querySelector('.popup-title')?.textContent.startsWith('Reset '))
    const before=await lua('return extensions.hotw.hotwTestResetCalls.'+method+' or 0')
    for(const accepted of [false,true]){
     const reset=[...footer.querySelectorAll('button')].find(e=>visible(e)&&e.textContent.includes('Reset'))
     reset.click();await until(popup,'Native reset confirmation did not open')
     await sleep(150)
     assert(!(await lua('return require("hotw/tabInput").isEnabled()')),'Q/E still captures keys over native confirmation')
     assert((await lua('return extensions.hotw.hotwTestResetCalls.'+method+' or 0'))===before,'Reset ran before confirmation')
     const label=accepted?'Reset':'Cancel'
     ;[...popup().querySelectorAll('button')].find(e=>e.textContent.trim()===label).click()
     await until(()=>!popup(),'Native confirmation did not close');await until(ready,'Reset operation stayed busy')
     await sleep(200)
     assert((await lua('return extensions.hotw.hotwTestResetCalls.'+method+' or 0'))===before+(accepted?1:0),'Reset confirmation was ignored')
     result.confirmations.push(method+':'+label)
    }
   }
   for(const [tab,label]of [['arms','Enable editing'],['hands','Enable editing'],['feet','Enable foot editing']]){
    host.querySelector('[data-hotw-tab="'+tab+'"]').click();await until(ready,'Editing tab busy');await sleep(250)
    const toggle=[...host.querySelectorAll('[aria-label="'+label+'"]')].find(visible)
    assert(toggle,'Editing toggle missing in '+tab);toggle.click();await sleep(600);await until(ready,'Editor stayed busy')
    const footer=host.querySelector('.hotw-editor-footer')
    assert(visible(footer)&&footer.querySelectorAll('button').length===3,'Pinned actions missing in '+tab)
    for(const top of [0,scroll.scrollHeight]){
     scroll.scrollTop=top;await sleep(100)
     const a=footer.getBoundingClientRect(),b=host.getBoundingClientRect()
     assert(a.top>=b.top&&a.bottom<=b.bottom+1&&a.bottom<=innerHeight+1,'Editing footer escaped panel in '+tab)
    }
    await sleep(700);await lua("screenshot.doScreenshot(nil,nil,'/settings/hotw_tab_navigation_"+tab+"_footer','png');return true");await sleep(150)
    host.querySelector('[data-hotw-tab="character"]').click();assert(selected()===tab,'Tab switch discarded '+tab+' editing')
    const guard=await lua('local entry=extensions.ui_router.getCurrent();local gm=require("ge/extensions/ui/router/managers/guardManager");return gm.executeGuards(entry.resolved.exitGuards,{},{}).result')
    assert(guard===false,'Pause exit was not protected in '+tab)
    await sleep(100);assert(!footer.querySelector('[role="alert"]'),'Edit warning is duplicated in the footer')
    const warning=[...document.querySelectorAll('.toast-item--warning')].find(e=>e.textContent.includes('Save or cancel your changes'))
    assert(warning,'Edit warning is not an orange native warning toast')
    await verifyReset(footer,tab==='arms'?'resetArmEditor':tab==='feet'?'resetFootEditor':'resetHandEditor')
    if(tab==='hands'){
     const target=[...host.querySelectorAll('.hotw-placement-target')].find(visible)
     target.querySelector('[aria-label="Next option"]').click()
     await until(()=>[...footer.querySelectorAll('button')].some(e=>visible(e)&&e.textContent.includes('Reset gear lever')),'Gear lever actions did not move into pinned footer')
     await until(ready,'Gear lever switch stayed busy')
     assert([...footer.querySelectorAll('button')].filter(visible).length===3,'Wheel and lever actions overlapped')
     await verifyReset(footer,'resetLeverEditor')
    }
    ;[...footer.querySelectorAll('button')].find(e=>e.textContent.includes('Cancel')).click()
    await until(()=>!visible(footer),'Cancel did not release editor in '+tab)
    await until(ready,'Cancel stayed busy in '+tab)
   }
   host.querySelector('[data-hotw-tab="debug"]').click();await sleep(250)
   result.officialDriver=await lua('local v=be:getPlayerVehicle(0);local id=v:getID();local data=core_vehicle_manager.getVehicleData(id).vdata;local path;for _,seat in ipairs(gameplay_seatOccupants.getSeats(id))do if seat.isDriver then path=seat.partPath;break end end;local meshes={};local driver=require("hotw/officialDriver");driver.restore();for _,list in ipairs({data.flexbodies or {},data.props or {}})do for _,entry in pairs(list)do local kind=entry.originalMesh or entry.mesh;if entry.partPath==path and (kind=="character_head" or kind=="character_torso")then meshes[entry.mesh]=kind;v:setMeshAlpha(0,entry.mesh)end end end;driver.update(v,data,true);extensions.hotw.hotwTestOfficialMeshes=meshes;return {meshes=meshes,nativeEnabled=settings.getValue("enableSeatOccupants",true)}')
   assert(Object.keys(result.officialDriver.meshes).length>=2,'Fixture is missing native driver meshes')
   for(const [label,key]of [['Enable mod','enabled'],['Enable motion blur mask','motionBlurMask']]){
    const toggle=host.querySelector('[aria-label="'+label+'"]');toggle.click();await sleep(400)
    assert(!(await lua('return require("hotw/uiSettings").get().general.'+key)),'Switch did not persist: '+label)
    if(key==='enabled'){
     assert(!(await lua('return require("hotw/fullBodyRenderer").isDrawing()')),'Disabled mod kept rendering')
     result.officialDriver.restored=await lua('local v=be:getPlayerVehicle(0);local values={};for mesh,kind in pairs(extensions.hotw.hotwTestOfficialMeshes)do values[kind]=v:getMeshAlpha(mesh)end;return values')
     assert(result.officialDriver.restored.character_torso>0,'Disabling HOTW did not restore the native driver without resetting the vehicle')
    }
    assert(!(await lua('return require("hotw/motionBlurMask").diagnostics().active')),'Disabled switch kept mask active')
    toggle.click();await sleep(500)
   }
   host.style.width='';host.style.maxWidth=''
   result.editorsProtected=true;result.generalSwitches=true
   host.querySelector('[data-hotw-tab="debug"]').click();await until(ready,'Debug stayed busy');await sleep(200)
   const debugToggle=host.querySelector('[aria-label="Enable debug overlay"]')
   if(debugToggle.classList.contains('bng-switch-on')){debugToggle.click();await sleep(200)}
   const debugGroup=host.querySelector('[data-hotw-section="overlay"]').nextElementSibling
   assert(debugGroup.querySelectorAll('.hotw-disabled[aria-disabled="true"]').length===5,'Debug only disabled the toggles, not their setting cards')
   debugToggle.click();await sleep(200)
   assert(debugGroup.querySelectorAll('.hotw-disabled').length===0,'Debug cards remained dimmed after enabling')
   debugToggle.click();await sleep(200);host.querySelector('[data-hotw-tab="arms"]').click()
   result.debugDisabledCards=true
   const debugBefore=await lua('local s=require("hotw/uiSettings").state();local old=deepcopy(s.debug);s.debug.enabled=true;s.debug.mask=true;assert(require("hotw/uiSettings").apply(s).success);return old')
   await sleep(500)
   result.mask=await lua('local m=require("hotw/motionBlurMask").diagnostics();local f=scenetree.findObject("HOTWMotionBlurCapture");m.captureFormat=f and f:getField("targetFormat",0);return m')
   assert(result.mask.active&&!result.mask.error&&result.mask.captureFormat==='GFXFormatR16G16B16A16F','HDR capture/shader setup failed: '+JSON.stringify(result.mask))
   await lua('local s=require("hotw/uiSettings").state();s.debug=jsonDecode([=['+JSON.stringify(debugBefore)+']=]);return require("hotw/uiSettings").apply(s)')
   // Also exercise a distant pedal contact through the actual renderer, without
   // changing any saved vehicle/body/pedal calibration or rebuilding the actor.
   result.legCases=[]
   for(const distant of [false,true]){
    if(distant)await lua('local p=require("hotw/pedalTargets");local update=p.update;p.hotwTestOriginalUpdate=update;p.update=function(...)local f=deepcopy(update(...));for _,side in ipairs({"L","R"})do if f[side]then f[side].position[2]=f[side].position[2]-.5 end end;return f end;return true')
    const samples=[]
    for(const amount of [0,1,.25,.8,0,1,0]){
    const slider=host.querySelector('input[aria-label="Leg extension"]')
    assert(slider&&!slider.disabled,'Leg extension slider unavailable')
    slider.value=String(amount);slider.dispatchEvent(new Event('input',{bubbles:true}));slider.dispatchEvent(new Event('change',{bubbles:true}))
    await sleep(500)
    const sample=await lua('local d=require("hotw/fullBodyRenderer").diagnostics();local s=require("hotw/uiSettings").state();local raw=require("hotw/fullBodyRenderer").getNativeKnee("R");return {amount=s.animation.legExtension,feet=d.feet,builds=d.builds,native=raw}')
    samples.push(sample)
    assert(Math.abs(sample.amount-amount)<.001,'Leg extension setting did not reach Lua: '+JSON.stringify(sample))
    assert(Math.abs(await lua('return jsonReadFile("/settings/hotw/interface.json").settings.animation.legExtension')-amount)<.001,'Committed extension was not saved')
    }
    result.legCases.push({distant,samples})
    assert(new Set(samples.map(s=>s.builds)).size===1,'Slider rebuilt the character')
    const a=samples[0].feet.R.knee,b=samples[1].feet.R.knee
    assert(Math.hypot(...a.map((v,i)=>v-b[i]))>.005,'Leg extension had no visible effect')
    for(const i of [4,6])assert(Math.hypot(...a.map((v,j)=>v-samples[i].feet.R.knee[j]))<.003,'Leg extension failed to return to original stance')
    if(distant)await lua('local p=require("hotw/pedalTargets");p.update=p.hotwTestOriginalUpdate;p.hotwTestOriginalUpdate=nil;return true')
   }
   assert(result.domKeydowns===0,'Native test unexpectedly depended on DOM keyboard events')
   await until(ready,'Navigation stayed busy')
   for(const hint of host.querySelectorAll('.hotw-tab-hint')){
    assert(hint.tagName==='SPAN'&&hint.tabIndex===-1&&getComputedStyle(hint).pointerEvents==='none','Key hint must be visual only')
    hint.click()
   }
   await sleep(100);assert(selected()==='arms','Clicking a key hint changed the tab')
   result.svgHints=[...host.querySelectorAll('.hotw-tab-hint svg rect')].map(e=>e.getAttribute('fill'))
   assert(result.svgHints.length===2&&result.svgHints.every(x=>x==='#f2f2f2'),'White SVG keycaps missing')
   await lua("screenshot.doScreenshot(nil,nil,'/settings/hotw_tab_navigation','png');return true");await sleep(1800)
   window.removeEventListener('keydown',keydown,true)
   await window.bngVue.gotoGameState('play');await sleep(600)
   assert(!(await lua('return require("hotw/tabInput").isEnabled()')),'Closing HOTW left native Q/E captured')
   result.reopened=[]
   for(let cycle=0;cycle<2;cycle++){
    await lua('core_input_bindings.onVehicleSwitched(be:getPlayerVehicleID(0),be:getPlayerVehicleID(0),0);be:getPlayerVehicle(0):queueLuaCommand("input.event(\'throttle\',0.25,2)");return true')
    await sleep(2500)
    await lua('be:getPlayerVehicle(0):queueLuaCommand("input.event(\'throttle\',0,2);input.event(\'brake\',1,2)");return true')
    await sleep(1200);await open()
    await until(ready,'Reopened menu stayed busy')
    await press(1,'hands');await press(-1,'arms')
    result.reopened.push(cycle+1)
    await window.bngVue.gotoGameState('play');await sleep(600)
    assert(!(await lua('return require("hotw/tabInput").isEnabled()')),'Reopened menu left Q/E captured')
   }
   result.released=true;result.success=true
  }catch(e){result.error=String(e);result.text=host?.textContent?.slice(0,1500)}
  const payload=JSON.stringify(result);let eq='=';while(payload.includes(']'+eq+']'))eq+='='
  api.engineLua('extensions.hotwTabTest.uiResult(jsonDecode(['+eq+'['+payload+']'+eq+']))')
 })
}
