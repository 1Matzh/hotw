// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
const assert=require('node:assert/strict');
const {chromium}=require('C:/Users/mathe/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});
 try{
 const page=await browser.newPage({viewport:{width:1000,height:850}}),errors=[];
 page.on('pageerror',e=>errors.push(String(e)));
 await page.setContent('<style>body{background:#131820;color:white;font-family:Arial}#host{width:480px;background:#1e232b}button{font:inherit}</style><input id="outside"><div id="host"></div>');
 await page.addScriptTag({path:'G:/SteamLibrary/steamapps/common/BeamNG.drive/ui/lib/ext/vue3/vue.global.js'});
 await page.addStyleTag({content:__CSS__});
 await page.evaluate(({templates,scripts,bindings})=>{
  Object.assign(window,Vue);window.defineExpose=()=>{};window.controller=ref(false);window.useUINavState=()=>({isControllerUsed:controller});
  window.useScopedNav=()=>({activateScope(){},deactivateScope(){},getScopeForElement(){},isActiveScope(){return false}});window.handleUINavEvent=()=>{};window.vBngOnUiNav={};window.vBngScopedNav={};window.vBngUiNavScroll={};window.calls=[];window.toasts=[];
  window.useBridge=()=>({api:{engineLua(source,cb){
   const name=source.match(/extensions\.hotw\.(\w+)/)[1];calls.push(name);
   if(name==='getCharacters')return cb({success:true,characters:[{id:'default',name:'Original Driver'}],selected:'default'});
   if(name==='getPassengers'||name==='setPassengerCharacterAllowed'||name==='setPassengerOptionLink')return cb({success:true,seats:[{id:'FL',driver:true,enabled:true,available:true,label:'Driver',row:1,column:1},{id:'FR',available:true,label:'Front right',row:1,column:3}],rows:1,allowed:{default:true}});
   if(name==='getCharacterColors')return cb({success:true,character:'default',available:{clothing:true,skin:true},values:{clothing:{hue:0,strength:0,lightness:0},skin:{hue:0,strength:0,lightness:0}}});
   if(name==='getSizeSettings')return cb({success:true,available:true,handsAvailable:true,key:'wheel',values:{body:1,hands:1,feet:1}});
   cb({success:true,available:true,key:'wheel',vehicleKey:'car',session:name==='openHandEditor'?'editing':undefined,values:{}});
  }},events:{emit:(...a)=>toasts.push(a),on(){},off(){}}});
  window.ACCENTS={secondary:'secondary',base:'base'};
  window.icons={peopleOutline:'peopleOutline',seatVArrowIn:'seatVArrowIn',carTop:'carTop'};
  window.BngIcon={props:['type','color'],template:'<span class="icon-base">{{type}}</span>'};
  window.setFocus=e=>{e.focus();e.classList.add('focus-visible')};
  window.openConfirmation=()=>Promise.resolve(false);window.confirmCancelButtons=()=>[];
  window.BngButton={props:['disabled'],template:'<button class="bng-button" :disabled="disabled"><slot/></button>'};
  window.BngSwitch={props:['modelValue','disabled'],emits:['update:modelValue'],template:'<input type="checkbox" :checked="modelValue" :disabled="disabled" @change="$emit(\'update:modelValue\',$event.target.checked)">'};
  window.BngBinding={props:['uiEvent'],template:'<span class="binding-wrapper">{{uiEvent}}</span>'};
  window.BngSlider={props:['modelValue','min','max','step','disabled'],emits:['update:modelValue'],template:'<input class="bng-slider-container" type="range" :value="modelValue" :min="min" :max="max" :step="step" :disabled="disabled" @input="$emit(\'update:modelValue\',Number($event.target.value))">'};
  window.HotwSelect={props:['modelValue','options','disabled'],emits:['update:modelValue'],template:'<select :disabled="disabled" :value="modelValue" @change="$emit(\'update:modelValue\',$event.target.value)"><option v-for="o in options" :value="o.value">{{o.label}}</option></select>'};
  for(const n of ['FeetCalibration','LeverCalibration','DebugValues'])window[n]={template:'<div/>'};
  const props={HotwIcon:['name'],PassengerToggle:['modelValue','disabled','busy','label'],HotwStickSurface:['disabled'],HotwSlider:['modelValue','value','min','max','step','disabled'],HotwAxes:['vector','axes','directions','extent','step','rotation','disabled','format','label'],ScaleControl:['scope','active','disabled'],ColorWheel:['modelValue','disabled','label','id'],CharacterColors:['character','disabled'],CharacterPanel:['disabled']};
  const built={BngButton,BngSwitch,BngSlider,BngBinding,BngIcon,HotwSelect,FeetCalibration,LeverCalibration,DebugValues};
  for(const name of Object.keys(templates)){
   const setup=new Function('properties','context','const defineProps=()=>properties,defineEmits=()=>context.emit,defineExpose=context.expose;'+scripts[name]+';const exposed={};for(const n of '+JSON.stringify(bindings[name])+'){try{exposed[n]=eval(n)}catch{}}return exposed');
   built[name]={template:templates[name],props:props[name]||[],components:{...built},directives:{bngOnUiNav:vBngOnUiNav,bngScopedNav:vBngScopedNav,bngUiNavScroll:vBngUiNavScroll},setup(p,c){const value=setup(p,c);const type=getCurrentInstance().type;for(const n of ['SettingRow','PlacementRow'])if(value[n])type.components[n]=value[n];return value}};
   window[name]=built[name];
  }
  window.app=Vue.createApp(built.CalibrationMain);app.mount('#host');
 },{templates:__TEMPLATES__,scripts:__SCRIPTS__,bindings:__BINDINGS__});
 const selected=()=>page.locator('[role="tab"][aria-selected="true"]').innerText();
 await page.getByRole('tab',{name:'Body',exact:true}).waitFor();
 const headings=page.locator('.hotw-section-links button:visible');
 assert.equal(await headings.count(),3);
 await page.keyboard.press('e');assert.equal((await selected()).trim(),'Hands');
 await page.keyboard.press('q');assert.equal((await selected()).trim(),'Body');
 await page.locator('#outside').focus();await page.keyboard.type('qe');assert.equal(await page.locator('#outside').inputValue(),'qe');
 await page.locator('#outside').evaluate(e=>e.blur());
 await page.getByRole('button',{name:'Arm posture',exact:true}).click();
 const slider=page.locator('[aria-label="Elbow width"]');await slider.fill('0.12');
 assert.equal(await slider.inputValue(),'0.12');
 await page.getByRole('button',{name:'Setup',exact:true}).click();await page.getByRole('button',{name:'Arm posture',exact:true}).click();
 assert.equal(await slider.inputValue(),'0.12','Collapsing discarded a draft');
 const applyButton=page.locator('[aria-label="Apply elbow width"]');
 await applyButton.hover();
 assert.equal(await applyButton.evaluate(e=>getComputedStyle(e).outlineStyle),'none','Custom internal outline still overrides native buttons');
 const handsTab=page.getByRole('tab',{name:'Hands',exact:true});
 await handsTab.hover();
 const hover=await handsTab.evaluate(e=>({background:getComputedStyle(e).backgroundColor,color:getComputedStyle(e).color,outline:getComputedStyle(e).outlineStyle}));
 assert.equal(hover.outline,'none','Tab hover has an extra outline');
 await page.mouse.move(990,840);
 await page.evaluate(()=>controller.value=true);
 await handsTab.evaluate(e=>{e.focus();e.classList.add('focus-visible')});
 assert.deepEqual(await handsTab.evaluate(e=>({background:getComputedStyle(e).backgroundColor,color:getComputedStyle(e).color,outline:getComputedStyle(e).outlineStyle})),hover,'Controller tab does not match the original mouse hover');
 await handsTab.evaluate(e=>{e.blur();e.classList.remove('focus-visible')});
 await page.evaluate(()=>controller.value=false);
 await page.locator('[aria-label="Apply elbow width"]').click();
 assert(await page.evaluate(()=>calls.includes('applyBodyPosture')));
 await page.getByRole('button',{name:'Position',exact:true}).click();
 await page.locator('[aria-label="Enable editing"]:visible').check();
 await page.locator('.hotw-editor-footer:visible').waitFor();
 await page.getByRole('button',{name:'Position',exact:true}).click();
 assert(await page.locator('.hotw-editor-footer').isVisible(),'Collapse hid editing actions');
 await page.getByRole('tab',{name:'Character',exact:true}).click();assert.equal((await selected()).trim(),'Body');
 await page.locator('.hotw-editor-footer').getByRole('button',{name:'Cancel',exact:true}).click();
 await page.locator('.hotw-editor-footer').waitFor({state:'hidden'});
 await page.evaluate(()=>controller.value=true);
 assert.equal(await page.locator('.hotw-tab-hint .binding-wrapper').count(),2);
 assert(await page.locator('.hotw-tab-hint').evaluateAll(xs=>xs.every(e=>getComputedStyle(e).pointerEvents==='none')));
 await page.getByRole('button',{name:'Position',exact:true}).click();
 assert.equal(await page.locator('.hotw-axes:visible .hotw-axis').count(),1);assert(await page.locator('.hotw-grid:visible').isVisible());
 await page.getByRole('tab',{name:'Character',exact:true}).click();
 assert.deepEqual(await headings.evaluateAll(xs=>xs.map(e=>e.getAttribute('aria-label'))),['Characters','Passengers','Visibility','Animation','Colors']);
 assert.equal(await page.locator('[aria-label="Enable head physics"]:visible').count(),1,'Head option was duplicated');
 assert.equal(await page.locator('[aria-label="Apply Head physics to passengers"]:visible').count(),1);
 const badge=page.locator('.hotw-passenger-choice');
 assert.equal(await badge.evaluate(e=>getComputedStyle(e).borderRadius),'50%');
 assert.equal(await badge.evaluate(e=>getComputedStyle(e).backgroundColor),'rgb(255, 102, 0)');
 assert.equal(await page.locator('.hotw-version').innerText(),'v0.5.0 beta');
 await page.getByRole('button',{name:'Colors',exact:true}).click();
 for(const width of [480,360,320,280]){
  await page.setViewportSize({width:width+30,height:850});await page.locator('#host').evaluate((e,w)=>e.style.width=w+'px',width);
  for(const tab of ['Body','Hands','Character','Settings']){
   await page.getByRole('tab',{name:tab,exact:true}).click();
   for(const h of await headings.all())await h.click();
   const scroll=page.locator('.hotw-scroll');assert(await scroll.evaluate(e=>e.scrollWidth<=e.clientWidth+2),'Overflow at '+width+' in '+tab);
  }
 }
 await page.screenshot({path:__OUTPUT__+'/compact.png'});
 await page.evaluate(()=>controller.value=false);
 assert.equal(await page.locator('.hotw-tab-hint .binding-wrapper').count(),0);
 await page.evaluate(()=>{app.unmount();window.consumed=false;window.addEventListener('keydown',e=>consumed=e.defaultPrevented)});
 await page.keyboard.press('e');assert.equal(await page.evaluate(()=>consumed),false);
 assert.deepEqual(errors,[]);console.log('PASS: open sections, preserved drafts/footer, Q/E and text focus, native slider contract, device hints, vertical native depth slider and visible controller grids, 280–480 px layouts, cleanup.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
