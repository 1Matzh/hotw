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
 await page.evaluate(({templates,scripts,bindings,characters})=>{
  Object.assign(window,Vue);window.defineExpose=()=>{};window.controller=ref(false);window.useUINavState=()=>({isControllerUsed:controller});
  window.useScopedNav=()=>({activateScope(){},deactivateScope(){},getScopeForElement(){},isActiveScope(){return false}});window.handleUINavEvent=()=>{};window.vBngOnUiNav={};window.vBngScopedNav={};window.vBngUiNavScroll={};window.calls=[];window.toasts=[];
  let driver='default';
  window.installedCharacterCount=characters.length;
  const catalog=characters.filter(c=>c.id!=='default').map(c=>({...c,sizeBytes:20300000}));
  window.catalogRequest=async (_,operation)=>operation==='catalog'?catalog:null;
  window.useBridge=()=>({api:{engineLua(source,cb){
   const name=source.match(/extensions\.hotw\.(\w+)/)[1];calls.push(name);
   if(name==='selectCharacter')driver=source.match(/\["([a-z0-9_-]+)"\]/)[1];
   if(name==='getCharacters'||name==='selectCharacter')return cb({success:true,characters:characters.slice(0,installedCharacterCount).map(c=>({...c,downloaded:c.id!=='default'})),selected:driver});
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
  const props={HotwIcon:['name'],PassengerToggle:['modelValue','disabled','busy','label'],HotwStickSurface:['disabled'],HotwSlider:['modelValue','value','min','max','step','disabled'],HotwAxes:['vector','axes','directions','extent','step','rotation','disabled','format','label'],ScaleControl:['scope','active','disabled'],ColorWheel:['modelValue','disabled','label','id'],CharacterColors:['character','disabled'],CharacterCatalog:['lua','installed','busy'],CharacterPanel:['disabled']};
  const built={BngButton,BngSwitch,BngSlider,BngBinding,BngIcon,HotwSelect,FeetCalibration,LeverCalibration,DebugValues};
  for(const name of Object.keys(templates)){
   const setup=new Function('properties','context','const defineProps=()=>properties,defineEmits=()=>context.emit,defineExpose=context.expose;'+scripts[name]+';const exposed={};for(const n of '+JSON.stringify(bindings[name])+'){try{exposed[n]=eval(n)}catch{}}return exposed');
   built[name]={template:templates[name],props:props[name]||[],components:{...built},directives:{bngOnUiNav:vBngOnUiNav,bngScopedNav:vBngScopedNav,bngUiNavScroll:vBngUiNavScroll},setup(p,c){const value=setup(p,c);const type=getCurrentInstance().type;for(const n of ['SettingRow','PlacementRow'])if(value[n])type.components[n]=value[n];return value}};
   window[name]=built[name];
  }
  window.app=Vue.createApp(built.CalibrationMain);app.mount('#host');
 },{templates:__TEMPLATES__,scripts:__SCRIPTS__,bindings:__BINDINGS__,characters:__CHARACTERS__});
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
 const badge=page.locator('.hotw-passenger-choice').first();
 assert.equal(await badge.evaluate(e=>getComputedStyle(e).borderRadius),'50%');
 assert.equal(await badge.evaluate(e=>getComputedStyle(e).backgroundColor),'rgb(255, 102, 0)');
 assert.equal(await page.locator('.hotw-version').innerText(),'v0.6.0 beta');
 const previousPage=page.getByRole('button',{name:'Previous character page'});
 const nextPage=page.getByRole('button',{name:'Next character page'});
 const pageNumber=page.locator('.hotw-character-page-number');
 const cards=page.locator('.hotw-character-card');
 const grid=page.locator('.hotw-character-grid');
 const height=()=>grid.evaluate(e=>e.getBoundingClientRect().height);
 for(const width of [480,320]){
  await page.setViewportSize({width,height:850});
  await page.locator('#host').evaluate((e,w)=>e.style.width=w+'px',width);
  assert.equal(await pageNumber.innerText(),'Page 1 of 2');
  assert.equal(await cards.count(),6);
  assert(await previousPage.isDisabled());
  const firstHeight=await height();
  await nextPage.click();
  assert.equal(await pageNumber.innerText(),'Page 2 of 2');
  assert.equal(await cards.count(),4);
  assert.equal(await height(),firstHeight,'Partial page changed the grid height');
  assert(await nextPage.isDisabled());
  assert(await previousPage.evaluate(e=>document.activeElement===e),'Controller focus was lost at the page boundary');
  assert(await page.evaluate(()=>!calls.includes('selectCharacter')),'Changing pages equipped a different driver');
  await previousPage.click();
 }
 await nextPage.click();
 await page.getByRole('button',{name:'Ayrton Senna',exact:true}).click();
 await page.locator('.hotw-character-card[aria-pressed="true"]').waitFor();
 await page.getByRole('tab',{name:'Body',exact:true}).click();
 await page.getByRole('tab',{name:'Character',exact:true}).click();
 assert.equal(await pageNumber.innerText(),'Page 2 of 2');
 assert.equal(await page.locator('.hotw-character-card[aria-pressed="true"]').getAttribute('aria-label'),'Ayrton Senna');
 const badges=await page.locator('.hotw-character-entry:has(.hotw-character-card.selected) .hotw-character-badges').evaluate(e=>[...e.children].map(child=>{
  const {left,top,width,height}=child.getBoundingClientRect(),style=getComputedStyle(child);
  return {left,top,width,height,padding:style.padding,radius:style.borderRadius};
 }));
 assert.equal(badges.length,3);
 assert(badges.every(b=>b.left===badges[0].left&&b.width===22&&b.height===22&&b.radius==='50%'));
 assert.equal(badges[0].padding,badges[2].padding);
 assert.equal(badges[1].top-badges[0].top,badges[2].top-badges[1].top);
 await page.getByRole('button',{name:'Colors',exact:true}).click();
 for(const width of [480,360,320,280]){
  await page.setViewportSize({width:width+30,height:850});await page.locator('#host').evaluate((e,w)=>e.style.width=w+'px',width);
  for(const tab of ['Body','Hands','Character','Settings']){
   await page.getByRole('tab',{name:tab,exact:true}).click();
   for(const h of await headings.all())await h.click();
   const scroll=page.locator('.hotw-scroll');assert(await scroll.evaluate(e=>e.scrollWidth<=e.clientWidth+2),'Overflow at '+width+' in '+tab);
  }
 }
 for(const [installed,slots] of [[2,3],[3,6]]){
  await page.getByRole('tab',{name:'Body',exact:true}).click();
  await page.evaluate(count=>installedCharacterCount=count,installed);
  await page.getByRole('tab',{name:'Character',exact:true}).click();
  await page.getByRole('button',{name:'Download more characters'}).waitFor();
  assert.equal(await grid.locator(':scope > *').count(),slots);
 }
 await page.getByRole('button',{name:'Download more characters'}).click();
 await page.getByRole('heading',{name:'Character Catalog'}).waitFor();
 await page.locator('.hotw-section-links').waitFor({state:'detached'});
 const refresh=page.getByRole('button',{name:'Refresh catalog'});
 const back=page.getByRole('button',{name:'Back',exact:true});
 assert((await refresh.boundingBox()).x>(await back.boundingBox()).x);
 for(const width of [480,280]){
  await page.setViewportSize({width:width+30,height:850});await page.locator('#host').evaluate((e,w)=>e.style.width=w+'px',width);
  const brian=page.locator('.hotw-catalog-card').filter({hasText:"The Fast and The Furious Brian O'Conner"});
  await brian.getByText(/20[.,]3 MB/).waitFor();
  assert(await brian.evaluate(card=>{
   const name=card.querySelector('.hotw-character-name'),author=card.querySelector('.hotw-character-author');
   return name.scrollHeight===name.clientHeight&&author.scrollHeight===author.clientHeight&&
    card.querySelector('.hotw-catalog-card-footer').getBoundingClientRect().top>=author.getBoundingClientRect().bottom;
  }),'Catalog metadata overlapped the download action');
 }
 assert.equal(await page.locator('.hotw-catalog-card').count(),6);
 await back.click();
 await page.getByRole('button',{name:'Passengers',exact:true}).waitFor();
 await page.screenshot({path:__OUTPUT__+'/compact.png'});
 await page.evaluate(()=>controller.value=false);
 assert.equal(await page.locator('.hotw-tab-hint .binding-wrapper').count(),0);
 await page.evaluate(()=>{app.unmount();window.consumed=false;window.addEventListener('keydown',e=>consumed=e.defaultPrevented)});
 await page.keyboard.press('e');assert.equal(await page.evaluate(()=>consumed),false);
 assert.deepEqual(errors,[]);console.log('PASS: open sections, preserved drafts/footer, Q/E and text focus, native slider contract, device hints, vertical native depth slider and visible controller grids, 280–480 px layouts, cleanup.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
