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
   for(const name of ['HotwIcon','CharacterColors','CharacterPanel','CalibrationMain']){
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
