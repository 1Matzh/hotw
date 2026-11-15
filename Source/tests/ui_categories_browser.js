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
  window.useScopedNav=()=>({activateScope(){},deactivateScope(){},getScopeForElement(){},isActiveScope(){return false}});window.handleUINavEvent=()=>{};window.vBngOnUiNav={};window.vBngScopedNav={};window.vBngUiNavScroll={};window.calls=[];window.toasts=[];window.requests=[];
  let driver='default';
  let wheelValues={L:{position:[0,0,0],rotation:[0,0,0],closure:0},R:{position:[0,0,0],rotation:[0,0,0],closure:0}};
  let leverValues={lever:{position:[0,0,0],rotation:[0,0,0],gripRotation:[0,0,0],closure:0}};
  const handlers=new Map();
  window.triggerGameEvent=name=>handlers.get(name)?.();
  window.installedCharacterCount=characters.length;
  window.passengerHeights={frontHeight:0,rearHeight:0};
  window.useBridge=()=>({api:{engineLua(source,cb){
   const name=source.match(/extensions\.hotw\.(\w+)/)[1];calls.push(name);
   const payload=source.match(/jsonDecode\(\[(=*)\[(.*?)\]\1\]\)/);
   const args=payload?JSON.parse(payload[2]):[];requests.push({name,args});
   if(name==='previewHandEditor')wheelValues=args[1];
   if(name==='applyBodyPosture'){
    wheelValues.arms={position:[0,0,0],rotation:[0,0,0],natural:true,bend:.08,elbowWidth:0,legExtension:0,...wheelValues.arms};wheelValues.arms[args[1]]=args[2];
    return cb({success:true,available:true,key:'wheel',vehicleKey:'car',values:wheelValues});
   }
   if(name==='previewLeverEditor')leverValues=args[1];
   if(['getLeverSettings','openLeverEditor','previewLeverEditor','setLeverEditorActive','closeLeverEditor'].includes(name))return cb({success:true,available:true,key:'lever',side:'R',vehicleId:1,selected:'lever',pedals:[{value:'lever',label:'Gear lever'}],session:name==='openLeverEditor'?'lever-editing':undefined,values:leverValues});
   if(['getWheelSettings','openHandEditor','previewHandEditor','closeHandEditor'].includes(name))return cb({success:true,available:true,key:'wheel',vehicleKey:'car',session:name==='openHandEditor'?'editing':undefined,values:wheelValues});
   if(name==='selectCharacter')driver=source.match(/\["([a-z0-9_-]+)"\]/)[1];
   if(['getCharacters','selectCharacter','refreshCharacterDownloads'].includes(name))return cb({success:true,characters:characters.slice(0,installedCharacterCount).map(c=>({...c,downloaded:c.id!=='default'})),selected:driver});
   if(name==='setFrontPassengerHeight'||name==='setRearPassengerHeight'){
    const value=JSON.parse(source.match(/jsonDecode\(\[(=*)\[(.*?)\]\1\]\)/)[2])[0];
    passengerHeights[name==='setFrontPassengerHeight'?'frontHeight':'rearHeight']=value;
   }
   if(['getPassengers','setPassengerCharacterAllowed','setPassengerOptionLink','setFrontPassengerHeight','setRearPassengerHeight'].includes(name))return cb({success:true,seats:[{id:'FL',driver:true,enabled:true,available:true,label:'Driver',row:1,column:1},{id:'FR',available:true,label:'Front right',row:1,column:3}],rows:1,allowed:{default:true},...passengerHeights});
   if(name==='getCharacterColors')return cb({success:true,character:'default',available:{clothing:true,skin:true},values:{clothing:{hue:0,strength:0,lightness:0},skin:{hue:0,strength:0,lightness:0}}});
   if(name==='getSizeSettings')return cb({success:true,available:true,handsAvailable:true,key:'wheel',values:{body:1,hands:1,feet:1}});
   cb({success:true,available:true,key:'wheel',vehicleKey:'car',session:name==='openHandEditor'?'editing':undefined,values:{}});
  }},events:{emit:(...a)=>toasts.push(a),on(name,callback){handlers.set(name,callback)},off(name){handlers.delete(name)}}});
  window.ACCENTS={secondary:'secondary',base:'base'};
  window.icons={peopleOutline:'peopleOutline',seatVArrowIn:'seatVArrowIn',carTop:'carTop'};
  window.BngIcon={props:['type','color'],template:'<span class="icon-base">{{type}}</span>'};
  window.setFocus=e=>{e.focus();e.classList.add('focus-visible')};
  window.openConfirmation=(title,message,buttons)=>{window.popup={title,message,buttons};return Promise.resolve(window.popupChoice||false)};window.confirmCancelButtons=()=>[];
  window.BngButton={props:['disabled'],template:'<button class="bng-button" :disabled="disabled"><slot/></button>'};
  window.BngSwitch={props:['modelValue','disabled'],emits:['update:modelValue'],template:'<input type="checkbox" :checked="modelValue" :disabled="disabled" @change="$emit(\'update:modelValue\',$event.target.checked)">'};
  window.BngBinding={props:['uiEvent'],template:'<span class="binding-wrapper">{{uiEvent}}</span>'};
  window.BngSlider={props:['modelValue','min','max','step','disabled'],emits:['update:modelValue'],template:'<input class="bng-slider-container" type="range" :value="modelValue" :min="min" :max="max" :step="step" :disabled="disabled" @input="$emit(\'update:modelValue\',Number($event.target.value))">'};
  window.HotwSelect={props:['modelValue','options','disabled'],emits:['update:modelValue'],template:'<select :disabled="disabled" :value="modelValue" @change="$emit(\'update:modelValue\',$event.target.value)"><option v-for="o in options" :value="o.value">{{o.label}}</option></select>'};
  for(const n of ['FeetCalibration','DebugValues'])window[n]={template:'<div/>'};
  const props={HotwIcon:['name'],PassengerToggle:['modelValue','disabled','busy','label'],HotwStickSurface:['disabled'],HotwSlider:['modelValue','value','min','max','step','disabled'],HotwAxes:['vector','axes','directions','extent','step','rotation','disabled','format','label'],ScaleControl:['scope','active','disabled'],ColorWheel:['modelValue','disabled','label','id'],CharacterColors:['character','disabled'],CharacterPanel:['disabled'],LeverCalibration:['active','disabled','keepSession','beforeSave','footerTarget','confirmReset']};
  const built={BngButton,BngSwitch,BngSlider,BngBinding,BngIcon,HotwSelect,FeetCalibration,DebugValues};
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
 assert.equal(await headings.count(),4);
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
 await page.getByRole('button',{name:'Leg posture',exact:true}).click();
 const extension=page.getByRole('slider',{name:'Leg extension',exact:true});
 const categoryIcon=page.locator('[data-hotw-section="legs"] svg path').first();
 const optionIcon=page.locator('.hotw-setting').filter({has:extension}).locator('strong svg path').first();
 assert.notEqual(await categoryIcon.getAttribute('d'),await optionIcon.getAttribute('d'),'Leg category and extension icons are not distinct');
 await extension.fill('0.65');await page.getByRole('button',{name:'Apply leg extension',exact:true}).click();
 await page.waitForFunction(()=>requests.some(r=>r.name==='applyBodyPosture'&&r.args[1]==='legExtension'&&r.args[2]===.65));
 await page.getByRole('button',{name:'Position',exact:true}).click();
 await page.locator('[aria-label="Enable editing"]:visible').check();
 await page.locator('.hotw-editor-footer:visible').waitFor();
 await page.getByRole('button',{name:'Position',exact:true}).click();
 assert(await page.locator('.hotw-editor-footer').isVisible(),'Collapse hid editing actions');
 await page.getByRole('tab',{name:'Character',exact:true}).click();assert.equal((await selected()).trim(),'Body');
 await page.locator('.hotw-editor-footer').getByRole('button',{name:'Cancel',exact:true}).click();
 await page.locator('.hotw-editor-footer').waitFor({state:'hidden'});
 await handsTab.click();
 const wheelClosure=page.getByRole('slider',{name:'Wheel hand closure',exact:true});
 assert(await wheelClosure.isDisabled(),'Wheel closure is editable outside the edit session');
 await page.locator('[aria-label="Enable editing"]:visible').check();
 await wheelClosure.fill('65');
 await page.waitForFunction(()=>requests.some(r=>r.name==='previewHandEditor'&&r.args[1].L.closure===.65));
 await page.getByLabel('Editing hand',{exact:true}).selectOption('R');
 assert.equal(await wheelClosure.inputValue(),'0','Right hand inherited the left closure');
 await wheelClosure.fill('-35');
 await page.waitForFunction(()=>requests.some(r=>r.name==='previewHandEditor'&&r.args[1].R.closure===-.35&&r.args[1].L.closure===.65));
 await page.getByLabel('Hand placement target',{exact:true}).filter({visible:true}).selectOption('lever');
 const leverClosure=page.getByRole('slider',{name:'Lever hand closure',exact:true});
 await leverClosure.fill('75');
 await page.waitForFunction(()=>requests.some(r=>r.name==='previewLeverEditor'&&r.args[1].lever.closure===.75));
 assert.equal(await leverClosure.inputValue(),'75');
 await page.screenshot({path:__OUTPUT__+'/hand-closure.png'});
 await page.locator('.hotw-editor-footer').getByRole('button',{name:'Cancel',exact:true}).click();
 await page.locator('.hotw-editor-footer').waitFor({state:'hidden'});
 await page.getByRole('tab',{name:'Body',exact:true}).click();
 await page.evaluate(()=>controller.value=true);
 assert.equal(await page.locator('.hotw-tab-hint .binding-wrapper').count(),2);
 assert(await page.locator('.hotw-tab-hint').evaluateAll(xs=>xs.every(e=>getComputedStyle(e).pointerEvents==='none')));
 await page.getByRole('button',{name:'Position',exact:true}).click();
 assert.equal(await page.locator('.hotw-axes:visible .hotw-axis').count(),1);assert(await page.locator('.hotw-grid:visible').isVisible());
 await page.getByRole('tab',{name:'Character',exact:true}).click();
 assert.equal(await page.getByRole('slider',{name:'Leg extension',exact:true}).count(),0,'Global leg extension still appears in Character');
 assert.deepEqual(await headings.evaluateAll(xs=>xs.map(e=>e.getAttribute('aria-label'))),['Characters','Passengers','Visibility','Animation','Colors']);
 assert.equal(await page.locator('[aria-label="Enable head physics"]:visible').count(),1,'Head option was duplicated');
 assert.equal(await page.locator('[aria-label="Apply Head physics to passengers"]:visible').count(),1);
 const viewFollow=page.getByLabel('Follow first-person view',{exact:true});
 const cameraFollow=page.getByLabel('Head follows camera',{exact:true});
 assert.equal(await viewFollow.count(),1);
 assert(await viewFollow.isChecked(),'First-person follow is not enabled by default');
 assert.equal(await viewFollow.locator('xpath=ancestor::*[contains(@class,"hotw-setting")][1]').locator('.hotw-passenger-choice').count(),0,'First-person view was offered to passengers');
 await viewFollow.check();assert(await viewFollow.isChecked());assert(!(await cameraFollow.isChecked()),'First-person choice enabled camera follow');
 await cameraFollow.check();await viewFollow.uncheck();assert(await cameraFollow.isChecked(),'First-person choice changed external camera follow');
 const frontHeight=page.getByRole('slider',{name:'Front passenger height',exact:true});
 const rearHeight=page.getByRole('slider',{name:'Rear passenger height',exact:true});
 const frontHeightApply=page.locator('.hotw-setting').filter({has:frontHeight}).getByRole('button',{name:'Apply',exact:true});
 const rearHeightApply=page.locator('.hotw-setting').filter({has:rearHeight}).getByRole('button',{name:'Apply',exact:true});
 assert(await frontHeightApply.isDisabled());
 await rearHeight.evaluate(node=>{node.value=-12;node.dispatchEvent(new Event('input',{bubbles:true}))});
 await frontHeight.evaluate(node=>{node.value=8;node.dispatchEvent(new Event('input',{bubbles:true}))});
 await frontHeightApply.click();
 await page.waitForFunction(()=>passengerHeights.frontHeight===.08);
 assert.equal(await rearHeight.inputValue(),'-12','Applying front height discarded the rear draft');
 assert.equal(await page.evaluate(()=>passengerHeights.rearHeight),0);
 await rearHeightApply.click();
 await page.waitForFunction(()=>passengerHeights.rearHeight===-.12);
 assert.equal(await frontHeight.inputValue(),'8');
 assert(await frontHeightApply.isDisabled());
 assert(await rearHeightApply.isDisabled());
 await page.screenshot({path:__OUTPUT__+'/hotw-front-passenger-height.png'});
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
  return {left,top,width,height,padding:style.padding,radius:style.borderRadius,equipped:child.classList.contains('hotw-character-check')};
 }));
 assert.equal(badges.length,2);
 assert(badges.every(b=>b.left===badges[0].left&&b.width===22&&b.height===22&&b.radius==='50%'));
 assert(badges[0].equipped,'The equipped badge must be at the top');
 assert(badges[1].top>badges[0].top);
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
 await page.evaluate(()=>window.popupChoice=true);
 await page.getByRole('button',{name:'Download more characters'}).click();
 await page.waitForFunction(()=>calls.includes('openCharacterHubFolder'));
 assert(await page.evaluate(()=>popup.message.includes('Steam Deck')&&popup.message.includes('hotw-hub')));
 await page.evaluate(()=>window.popupChoice='copy');
 await page.getByRole('button',{name:'Download more characters'}).click();
 await page.waitForFunction(()=>calls.includes('copyCharacterHubLink'));
 const reads=await page.evaluate(()=>calls.filter(name=>name==='refreshCharacterDownloads').length);
 assert.equal(await page.getByRole('button',{name:'Refresh installed characters'}).count(),0);
 assert.equal(await page.locator('.hotw-character-remove').count(),0);
 await page.evaluate(()=>{installedCharacterCount=4;triggerGameEvent('HotwCharactersChanged')});
 await page.getByRole('button',{name:'Dummy Robot',exact:true}).waitFor();
 assert.equal(await page.evaluate(()=>calls.filter(name=>name==='refreshCharacterDownloads').length),reads);
 const heading=page.locator('.hotw-section-title').first();
 assert(await heading.evaluate(h=>getComputedStyle(h,'::before').content==='none'&&getComputedStyle(h.querySelector('.hotw-icon')).color===getComputedStyle(h).color));
 await page.screenshot({path:__OUTPUT__+'/compact.png'});
 await page.evaluate(()=>controller.value=false);
 assert.equal(await page.locator('.hotw-tab-hint .binding-wrapper').count(),0);
 await page.evaluate(()=>{app.unmount();window.consumed=false;window.addEventListener('keydown',e=>consumed=e.defaultPrevented)});
 await page.keyboard.press('e');assert.equal(await page.evaluate(()=>consumed),false);
 await page.setViewportSize({width:960,height:660});
 await page.setContent(__HUB_HTML__);
 await page.evaluate(characters=>{
   const sizes={ada:120296931,brian:3614536,dummy_robot:7800000,james_bond:9200000,rinoa:81000000,'t-800':38500000};
   const catalog=characters.filter(c=>c.id!=='default').map((c,index)=>({...c,sizeBytes:sizes[c.id]||20300000,
     createdAt:new Date(Date.now()-(10+index)*86400000).toISOString(),
     updatedAt:new Date(Date.now()-(index===1?5:10+index)*86400000).toISOString()}));
   window.extraCharacters=[];
   const old={id:'old',name:'Unpublished driver',author:'Tester'};
   let installed=[old];
   window.hubProfile=null;
   const snapshot=()=>window.hubProfile
     ? {profile:window.hubProfile,catalog:[...catalog,...window.extraCharacters].map(c=>({...c,installed:installed.some(i=>i.id===c.id)})),installed:window.emptyInstalled?[]:installed}
     : {profile:null,catalog:[],installed:[]};
   window.pywebview={api:{
     initialize:async()=>snapshot(),installed_characters:async()=>snapshot(),refresh:async()=>{
       window.catalogReads=(window.catalogReads||0)+1;
       if(window.holdCatalog)await new Promise(resolve=>window.finishCatalog=resolve);
       if(window.rejectCatalog)throw Error('Could not load the catalog.');
       return snapshot();
     },check_update:async()=>'v0.2.0',
     begin_resize:async()=>({width:innerWidth,height:innerHeight,scaleX:1,scaleY:1,minWidth:570,minHeight:480}),
     resize_window:async(width,height,edge)=>{window.lastResize={width,height,edge}},
     choose_profile:async()=>{
       if(window.holdPicker)await new Promise(resolve=>window.finishPicker=resolve);
       if(window.rejectFolder)throw Error('Select the active BeamNG user folder containing settings.');
       if(!window.selectedFolder)return null;
       window.hubProfile=window.selectedFolder;
       return snapshot();
     },
     portrait:async id=>catalog.find(c=>c.id===id)?.portrait||'',
     window_action:async action=>{window.lastWindowAction=action;if(action==='maximize')window.dispatchEvent(new CustomEvent('hotw-window-state',{detail:true}))},
     download_progress:async()=>({received:window.received||1000000,total:3614536,phase:window.appUpdatePhase}),
     update_app:async()=>{
       window.appUpdateCalls=(window.appUpdateCalls||0)+1;
       await new Promise(resolve=>window.finishAppUpdate=resolve);
       if(window.failAppUpdate)throw Error('Update verification failed. Please try again.');
     },
     change:async(id,action)=>{
       if(action==='download'){
         await new Promise(resolve=>window.finishDownload=resolve);
         installed.push(catalog.find(c=>c.id===id));
       }
       if(action==='remove')installed=installed.filter(c=>c.id!==id);
       return snapshot();
     }
   }};
   window.dispatchEvent(new Event('pywebviewready'));
 },__CHARACTERS__);
 await page.getByRole('button',{name:'Get update v0.2.0'}).waitFor();
 await page.getByRole('button',{name:'Choose BeamNG folder',exact:true}).waitFor({state:'visible'});
 await page.waitForFunction(()=>!document.querySelector('#choose-setup').disabled);
 assert(await page.locator('#main-view').isHidden());
 assert(await page.locator('#navigation').isHidden());
 assert.equal(await page.locator('.brand-version').textContent(),__HUB_VERSION__);
 assert.equal(await page.locator('#title-drag').textContent(),'');
 assert.equal(await page.locator('.rail').evaluate(node=>getComputedStyle(node).borderRightWidth),'1px');
 assert.equal(await page.locator('.titlebar').evaluate(node=>getComputedStyle(node).borderBottomWidth),'1px');
 assert.equal(await page.locator('.window-controls .window-glyph:visible').count(),3);
 for(const glyph of await page.locator('.window-controls .window-glyph:visible').all()){
   const box=await glyph.boundingBox();assert.equal(box.width,12);assert.equal(box.height,12);
   assert.equal(await glyph.evaluate(node=>getComputedStyle(node).strokeWidth),'1px');
 }
 assert.equal(await page.locator('.window-resize').count(),8);
 for(const edge of ['e','w','s','n','se','sw','ne','nw']){
   const handle=page.locator(`.window-resize[data-edge="${edge}"]`),box=await handle.boundingBox();
   await page.mouse.move(box.x+box.width/2,box.y+box.height/2);
   await page.mouse.down();await page.waitForTimeout(40);
   await page.mouse.move(box.x+box.width/2+(edge.includes('w')?-20:edge.includes('e')?20:0),box.y+box.height/2+(edge.includes('n')?-15:edge.includes('s')?15:0));
   await page.mouse.up();
   await page.waitForFunction(edge=>window.lastResize?.edge===edge,edge);
   const resized=await page.evaluate(()=>lastResize);
   assert.equal(resized.width,edge.includes('e')||edge.includes('w')?980:960);
   assert.equal(resized.height,edge.includes('n')||edge.includes('s')?675:660);
 }
 await page.evaluate(()=>dispatchEvent(new CustomEvent('hotw-window-state',{detail:true})));
 assert(await page.locator('.window-resize').first().isHidden());
 assert(await page.locator('.restore-glyph').isVisible());
 assert(await page.locator('.maximize-glyph').isHidden());
 await page.evaluate(()=>dispatchEvent(new CustomEvent('hotw-window-state',{detail:false})));
 assert.equal(await page.locator('#release [data-icon]').getAttribute('data-icon'),'arrow-up-circle');
 const setupLayout=await page.locator('.setup-content').boundingBox(),chooseBox=await page.locator('#choose-setup').boundingBox();
 assert(Math.abs(setupLayout.x+setupLayout.width-chooseBox.x-chooseBox.width)<2);
 assert.equal(await page.locator('.setup-icon,.setup-caption,.setup-hint').count(),0);
 const updateBox=await page.locator('#release').boundingBox(),sourceBox=await page.locator('#source').boundingBox();
 assert(updateBox.y+updateBox.height<sourceBox.y);
 await page.evaluate(()=>window.failAppUpdate=true);
 await page.locator('#release').click();
 await page.getByText('Downloading HOTW Hub…',{exact:true}).waitFor();
 assert(await page.locator('#release').isDisabled());
 await page.evaluate(()=>finishAppUpdate());
 await page.locator('#setup-status.error').waitFor({state:'visible'});
 await page.waitForFunction(()=>!document.querySelector('#release').disabled);
 await page.evaluate(()=>{window.failAppUpdate=false;window.appUpdatePhase='restart'});
 await page.locator('#release').click();
 await page.getByText('Restarting HOTW Hub…',{exact:true}).waitFor();
 await page.evaluate(()=>{window.appUpdatePhase=null;finishAppUpdate()});
 await page.locator('#transfer').waitFor({state:'hidden'});
 assert.equal(await page.evaluate(()=>appUpdateCalls),2);
 await page.screenshot({path:__OUTPUT__+'/hotw-hub-setup.png'});
 await page.setViewportSize({width:960,height:625});
 await page.screenshot({path:__OUTPUT__+'/hotw-hub-setup-reference.png'});
 await page.setViewportSize({width:960,height:660});
 await page.evaluate(()=>window.holdPicker=true);
 await page.locator('#choose-setup').click();
 await page.waitForFunction(()=>Boolean(window.finishPicker));
 assert(await page.locator('#setup-status').isHidden());
 await page.evaluate(()=>{window.holdPicker=false;finishPicker()});
 await page.waitForFunction(()=>!document.querySelector('#choose-setup').disabled);
 assert(await page.locator('#setup').isVisible());
 await page.evaluate(()=>window.rejectFolder=true);
 await page.locator('#choose-setup').click();
 await page.locator('#setup-status.error').waitFor({state:'visible'});
 assert(await page.locator('#main-view').isHidden());
 await page.evaluate(()=>{window.rejectFolder=false;window.selectedFolder='BeamNG/current';window.holdCatalog=true});
 await page.locator('#choose-setup').click();
 await page.locator('#main-view').waitFor({state:'visible'});
 assert(await page.locator('#setup').isHidden());
 assert.equal(await page.locator('#catalog-tab svg path').count(),1);
 await page.getByRole('status',{name:'Loading catalog',exact:true}).waitFor({state:'visible'});
 assert(await page.locator('#shelf').isHidden());
 assert(await page.locator('#status').isHidden());
 assert.equal(await page.getByText('Loading the catalog…',{exact:true}).count(),0);
 assert.equal(await page.locator('#main-view').getAttribute('aria-busy'),'true');
 const loadingBox=await page.locator('#catalog-loading').boundingBox(),spinnerBox=await page.locator('.spinner').boundingBox();
 assert(Math.abs(spinnerBox.x+spinnerBox.width/2-loadingBox.x-loadingBox.width/2)<2);
 assert(Math.abs(spinnerBox.y+spinnerBox.height/2-loadingBox.y-loadingBox.height/2)<2);
 await page.screenshot({path:__OUTPUT__+'/hotw-hub-catalog-loading.png'});
 await page.evaluate(()=>{window.holdCatalog=false;finishCatalog()});
 await page.getByRole('button',{name:'Download',exact:true}).first().waitFor();
 await page.locator('.card img[src]').first().waitFor();
 assert.equal(await page.locator('.card').count(),6);
 assert(await page.locator('#catalog-loading').isHidden());
 assert.equal(await page.locator('#main-view').getAttribute('aria-busy'),'false');
 assert.equal(await page.locator('.card-updated').count(),6);
 assert.equal(await page.locator('.card-published').count(),6);
 assert.equal(await page.locator('.card-size svg').count(),6);
 assert(await page.locator('.card').evaluateAll(cards=>cards.every(card=>{
   const outer=card.getBoundingClientRect(),separator=card.querySelector('.card-meta').getBoundingClientRect();
   return Math.abs(separator.x-outer.x-1)<1&&Math.abs(separator.right-outer.right+1)<1;
 })),'The author/date separator must span the card between its outer borders');
 assert(await page.locator('.card h2').evaluateAll(nodes=>nodes.every(node=>node.scrollHeight<=node.clientHeight+1)));
 assert.equal(await page.locator('#refresh,#pagination,#view-caption').count(),0);
 assert.equal(await page.locator('.card h2').first().textContent(),'Resident Evil 5 Movie Ada Wong');
 await page.getByRole('button',{name:'Updated',exact:true}).click();
 assert.equal(await page.locator('.card h2').first().textContent(),"The Fast and The Furious Brian O'Conner");
 assert.equal((await page.locator('.card-updated').first().textContent()).trim(),'5 days ago');
 await page.locator('.card').first().screenshot({path:__OUTPUT__+'/hotw-hub-character-card.png'});
 assert.equal(await page.locator('#sort-updated').getAttribute('aria-pressed'),'true');
 await page.getByRole('button',{name:'New',exact:true}).click();
 await page.evaluate(()=>window.rejectCatalog=true);
 await page.getByRole('button',{name:'Installed',exact:true}).click();
 await page.getByRole('button',{name:'Catalog',exact:true}).click();
 await page.locator('#status.error').waitFor({state:'visible'});
 assert(await page.locator('#catalog-loading').isHidden());
 assert.equal(await page.locator('#main-view').getAttribute('aria-busy'),'false');
 await page.evaluate(()=>window.rejectCatalog=false);
 await page.getByRole('button',{name:'Installed',exact:true}).click();
 await page.getByRole('button',{name:'Catalog',exact:true}).click();
 await page.getByRole('button',{name:'Download',exact:true}).first().waitFor({state:'visible'});
 const beforeInstalledReads=await page.evaluate(()=>catalogReads);
 await page.evaluate(()=>window.emptyInstalled=true);
 await page.getByRole('button',{name:'Installed',exact:true}).click();
 await page.getByRole('heading',{name:'No characters installed',exact:true}).waitFor();
 assert.equal(await page.locator('.card').count(),0);
 assert.equal(await page.evaluate(()=>catalogReads),beforeInstalledReads);
 assert(await page.locator('#catalog-filters').isHidden());
 const emptyBox=await page.locator('#empty-state').boundingBox();
 assert(emptyBox.width>500&&emptyBox.height>350);
 await page.screenshot({path:__OUTPUT__+'/hotw-hub-installed-empty.png'});
 await page.setViewportSize({width:570,height:480});
 const browseBox=await page.getByRole('button',{name:'Browse catalog',exact:true}).boundingBox();
 assert(browseBox.y>=0&&browseBox.y+browseBox.height<=480);
 await page.screenshot({path:__OUTPUT__+'/hotw-hub-installed-empty-small.png'});
 await page.setViewportSize({width:960,height:660});
 await page.evaluate(()=>window.emptyInstalled=false);
 await page.getByRole('button',{name:'Browse catalog',exact:true}).click();
 await page.waitForFunction(()=>document.querySelectorAll('.card').length===6&&!document.querySelector('#sort-new').disabled);
 assert(await page.evaluate(async()=>{await document.fonts.ready;return [...document.fonts].some(font=>font.family==='Inter'&&font.status==='loaded')}));
 await page.getByRole('button',{name:'Maximize'}).click();
 await page.getByRole('button',{name:'Restore'}).waitFor();
 assert.equal(await page.evaluate(()=>lastWindowAction),'maximize');
 await page.getByRole('button',{name:'Settings',exact:true}).click();
 await page.getByRole('dialog').getByText('BeamNG/current').waitFor();
 await page.getByRole('dialog').getByRole('button',{name:'Close',exact:true}).click();
 const originalFirst=await page.locator('.card').first().elementHandle();
 const beforeScrollReads=await page.evaluate(()=>catalogReads);
 await page.locator('.workspace').evaluate(node=>node.scrollTop=node.scrollHeight);
 await page.waitForFunction(()=>document.querySelectorAll('.card').length===8);
 assert(await originalFirst.evaluate(node=>node.isConnected));
 assert.equal(await page.evaluate(()=>catalogReads),beforeScrollReads);
 await page.locator('.workspace').evaluate(node=>node.scrollTop=0);
 await page.locator('.card').filter({hasText:'Brian O\'Conner'}).getByRole('button',{name:'Download',exact:true}).click();
 await page.waitForFunction(()=>document.querySelector('#download-progress').value>0);
 const notification=await page.locator('#transfer').boundingBox();
 assert(notification.x>500&&notification.y<100&&notification.x+notification.width<=960);
 assert.equal(await page.locator('#transfer').evaluate(node=>getComputedStyle(node).position),'fixed');
 await page.screenshot({path:__OUTPUT__+'/hotw-hub-download.png'});
 await page.evaluate(()=>window.received=3614536);
 await page.getByText(/Verifying and installing/).waitFor();
 await page.evaluate(()=>finishDownload());
 await page.locator('#transfer').waitFor({state:'hidden'});
 await page.waitForFunction(()=>document.querySelector('#installed-tab').title==='Installed (2)');
 await page.getByRole('button',{name:'Installed',exact:true}).click();
 await page.locator('.card').filter({hasText:'Unpublished driver'}).getByRole('button',{name:'Remove',exact:true}).click();
 const dialog=page.getByRole('dialog');
 await dialog.getByRole('button',{name:'Remove',exact:true}).click();
 await page.waitForFunction(()=>document.querySelector('#installed-tab').title==='Installed (1)');
 await page.getByRole('button',{name:'Catalog',exact:true}).click();
 await page.locator('.card img[src]').first().waitFor();
 await page.locator('#release').evaluate(button=>button.hidden=true);
 await page.locator('#view-label').click();
 await page.screenshot({path:__OUTPUT__+'/hotw-hub.png'});
 const standardCard=await page.locator('.card').first().boundingBox();
 const standardPortrait=await page.locator('.portrait').first().boundingBox();
 await page.setViewportSize({width:1920,height:1080});
 assert((await page.locator('#cards').boundingBox()).width>1700);
 assert.equal((await page.locator('.card').first().boundingBox()).width,standardCard.width);
 assert.equal((await page.locator('.portrait').first().boundingBox()).height,standardPortrait.height);
 const leftAligned=await page.locator('#cards').evaluate(node=>{
   const parent=node.getBoundingClientRect(),rows=new Map();
   for(const card of node.children){const box=card.getBoundingClientRect();const row=rows.get(box.y)||[];row.push(box);rows.set(box.y,row)}
   return [...rows.values()].every(row=>Math.abs(row[0].x-parent.x)<2);
 });
 assert(leftAligned,'Character rows must start at the left edge, including the partial last row');
 assert(await page.evaluate(()=>document.documentElement.scrollWidth===window.innerWidth));
 await page.screenshot({path:__OUTPUT__+'/hotw-hub-wide.png'});
 await page.setViewportSize({width:570,height:480});
 assert(await page.evaluate(()=>document.documentElement.scrollWidth===window.innerWidth));
 assert(await page.getByRole('button',{name:'Settings',exact:true}).isVisible());
 assert((await page.getByRole('button',{name:'GitHub',exact:true}).boundingBox()).y<480);
 await page.evaluate(()=>window.extraCharacters=Array.from({length:30},(_,index)=>({id:'extra-'+index,name:'Extra '+index,author:'Tester',sizeBytes:1000})));
 await page.getByRole('button',{name:'Installed',exact:true}).click();
 await page.getByRole('button',{name:'Catalog',exact:true}).click();
 await page.waitForFunction(()=>document.querySelectorAll('.card').length===6);
 const firstBatch=await page.locator('.card').count();
 const infiniteReads=await page.evaluate(()=>catalogReads);
 await page.locator('.workspace').evaluate(node=>node.scrollTop=node.scrollHeight);
 await page.waitForFunction(count=>document.querySelectorAll('.card').length>count,firstBatch);
 assert.equal(await page.evaluate(()=>catalogReads),infiniteReads);
 assert.equal(await page.locator('.card').count(),await page.locator('.card img').evaluateAll(images=>new Set(images.map(image=>image.dataset.character)).size));
 assert.deepEqual(errors,[]);console.log('PASS: game file-event refresh, Hub setup, New/Updated sorting, fixed cards, infinite scroll, app updates, download notification and removal.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
