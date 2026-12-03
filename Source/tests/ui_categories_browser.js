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
 page.on('pageerror',e=>{errors.push(String(e));console.error(String(e))});
 await page.setContent('<style>body{background:#131820;color:white;font-family:Arial}#host{width:480px;background:#1e232b}button{font:inherit}</style><input id="outside"><div id="host"></div>');
 await page.addScriptTag({path:'G:/SteamLibrary/steamapps/common/BeamNG.drive/ui/lib/ext/vue3/vue.global.js'});
 await page.addStyleTag({content:__CSS__});
 await page.evaluate(({templates,scripts,bindings,characters})=>{
  const {inject:vueInject,...globals}=Vue;
  Object.assign(window,globals);window.defineExpose=()=>{};window.controller=ref(false);window.useUINavState=()=>({isControllerUsed:controller});
  window.languageData=__LANGUAGES__;window.currentLanguage=ref({selected:'auto',locale:'en-US',languages:languageData.languages,messages:{}});
  window.useHotwLanguage=()=>currentLanguage;window.setHotwLanguage=value=>{if(value?.messages)currentLanguage.value=value};
  window.formatAuthors=new Function('language',__AUTHORFORMAT__+';return formatAuthors')(currentLanguage);
  characters[0].authors=['Zenkay','Neitancrost'];
  window.t=(text,params)=>{const value=currentLanguage.value.messages[text]||text;return typeof value==='string'&&params?value.replace(/\{(\w+)\}/g,(m,k)=>params[k]??m):value};
  window.useScopedNav=()=>({activateScope(){},deactivateScope(){},getScopeForElement(){},isActiveScope(){return false}});window.handleUINavEvent=()=>{};window.vBngOnUiNav={};window.vBngScopedNav={};window.vBngUiNavScroll={};window.calls=[];window.toasts=[];window.requests=[];
  let driver='default';
  window.splitPlayers=[];
  let wheelValues={L:{position:[0,0,0],rotation:[0,0,0],closure:0},R:{position:[0,0,0],rotation:[0,0,0],closure:0}};
  let leverValues={lever:{position:[0,0,0],rotation:[0,0,0],gripRotation:[0,0,0],closure:0}};
  let handbrakeValues={handbrake:{position:[0,0,0],rotation:[0,0,0],gripRotation:[0,0,0],closure:0}};
  let handbrakeSession=null;
  let handbrakeSaved=false;
  window.availableContacts={gear:true,handbrake:true};
  let hornValues={horn:{position:[0,0,0],rotation:[0,0,0],gripRotation:[0,0,0]}};
  const handlers=new Map();
  window.triggerGameEvent=name=>{for(const handler of [...(handlers.get(name)||[])])handler()};
  window.installedCharacterCount=characters.length;
  window.hubAddonInstalled=true;
  window.passengerHeights={frontHeight:0,rearHeight:0};
  window.useBridge=()=>({api:{engineLua(source,cb){
   let name=source.match(/extensions\.hotw\.(\w+)/)[1],player=0;
   const payload=source.match(/jsonDecode\(\[(=*)\[(.*?)\]\1\]\)/);
   const args=payload?JSON.parse(payload[2]):[];
   if(name==='menuCommand'){player=args.shift();name=args.shift();}
   calls.push(name);requests.push({name,args,player});
   if(name==='getMenuPlayers')return cb(splitPlayers.map(({character,...entry})=>entry));
   if(name==='openTargetPicker')return cb({success:true,session:12,selected:'',options:[{value:'',label:'Automatic'},{value:'p1',label:'brake handle'},{value:'p2',label:'shifter'}]});
   if(['previewTargetPicker','closeTargetPicker','finishTargetOnly'].includes(name))return cb({success:true});
   if(['getPedalSettings','openFootEditor','previewFootEditor','closeFootEditor'].includes(name)){
    const pedals=[{value:'throttle',label:'Accelerator'},{value:'brake',label:'Brake'},{value:'clutch',label:'Clutch'}];
    return cb({success:true,available:true,key:'pedals',selected:args[2]||'clutch',session:name==='openFootEditor'?'feet-editing':undefined,pedals,values:Object.fromEntries(pedals.map(({value})=>[value,{position:[0,0,0],rotation:[0,0,0]}]))});
   }
   if(name==='previewHandEditor')wheelValues=args[1];
   if(name==='applyBodyPosture'){
    wheelValues.arms={position:[0,0,0],rotation:[0,0,0],natural:true,bend:.08,elbowWidth:0,legExtension:0,...wheelValues.arms};wheelValues.arms[args[1]]=args[2];
    return cb({success:true,available:true,key:'wheel',vehicleKey:'car',values:wheelValues});
   }
   if(name==='previewLeverEditor')leverValues=args[1];
   if(name==='openHandbrakeEditor')handbrakeSession='handbrake-editing';
   if(name==='previewHandbrakeEditor')handbrakeValues=args[1];
   if(name==='closeHandbrakeEditor'){handbrakeSession=null;handbrakeSaved=handbrakeSaved||args[1]===true;}
   if(name.includes('Handbrake'))return cb(availableContacts.handbrake?{success:true,available:true,key:'handbrake',side:'R',vehicleId:1,selected:'handbrake',hasSavedConfiguration:handbrakeSaved,pedals:[{value:'handbrake',label:'Handbrake'}],session:handbrakeSession,values:handbrakeValues}:{success:true,available:false,message:'No handbrake lever found in this vehicle.'});
   if(name==='previewHornEditor')hornValues=args[1];
   if(['getHornSettings','openHornEditor','previewHornEditor','setHornEditorActive','closeHornEditor'].includes(name))return cb({success:true,available:true,key:'wheel',side:'R',vehicleId:1,selected:'horn',pedals:[{value:'horn',label:'Horn'}],session:name==='openHornEditor'?'horn-editing':undefined,values:hornValues});
   if(name==='getInterfaceSettings'||name==='applyInterfaceSettings')return cb({success:true,...(args[0]||{}),localization:{selected:args[0]?.general?.language||'auto',locale:args[0]?.general?.language==='pt_BR'?'pt_BR':'en-US',languages:languageData.languages,messages:args[0]?.general?.language==='pt_BR'?languageData.messages.pt_BR:{}}});
   if(['getLeverSettings','openLeverEditor','previewLeverEditor','setLeverEditorActive','closeLeverEditor'].includes(name))return cb(availableContacts.gear?{success:true,available:true,key:'lever',side:'R',vehicleId:1,selected:'lever',pedals:[{value:'lever',label:'Gear lever'}],session:name==='openLeverEditor'?'lever-editing':undefined,values:leverValues}:{success:true,available:false,message:'No gear lever found in this vehicle.'});
   if(['getWheelSettings','openHandEditor','previewHandEditor','closeHandEditor'].includes(name))return cb({success:true,available:true,key:player?'secondary-wheel':'wheel',vehicleKey:player?'secondary-car':'car',vehicleId:player+1,session:name==='openHandEditor'?'editing':undefined,values:wheelValues});
   if(name==='selectCharacter'){
    if(!player)driver=args[0];
    else splitPlayers.find(entry=>entry.player===player).character=args[0];
   }
   if(['getCharacters','selectCharacter','refreshCharacterDownloads'].includes(name))return cb({success:true,hubAvailable:hubAddonInstalled,characters:characters.slice(0,installedCharacterCount).map(c=>({...c,downloaded:c.id!=='default'})),selected:driver,players:splitPlayers.length?splitPlayers.map(player=>({...player,character:player.player===0?driver:player.character})):undefined});
   if(name==='getCharacterHubInfo')return cb({success:true,url:'http://127.0.0.1:8080/hub/',path:'C:\\BeamNG.drive\\current\\hotw\\characters'});
   if(name==='openCharacterHub')return cb({success:true,opened:false,url:'http://127.0.0.1:8080/hub/'});
   if(name==='setFrontPassengerHeight'||name==='setRearPassengerHeight'){
    const value=JSON.parse(source.match(/jsonDecode\(\[(=*)\[(.*?)\]\1\]\)/)[2])[0];
    passengerHeights[name==='setFrontPassengerHeight'?'frontHeight':'rearHeight']=value;
   }
   if(['getPassengers','setPassengerCharacterAllowed','setPassengerOptionLink','setFrontPassengerHeight','setRearPassengerHeight'].includes(name))return cb({success:true,seats:[{id:'FL',driver:true,enabled:true,available:true,label:'Driver',row:1,column:1},{id:'FR',available:true,label:'Front right',row:1,column:3}],rows:1,allowed:{default:true},...passengerHeights});
   if(name==='getCharacterColors')return cb({success:true,character:'default',available:{clothing:true,skin:true},values:{clothing:{hue:0,strength:0,lightness:0},skin:{hue:0,strength:0,lightness:0}}});
   if(name==='getSizeSettings')return cb({success:true,available:true,handsAvailable:true,key:'wheel',values:{body:1,hands:1,feet:1}});
   cb({success:true,available:true,key:'wheel',vehicleKey:'car',session:name==='openHandEditor'?'editing':undefined,values:{}});
  }},events:{emit:(...a)=>toasts.push(a),on(name,callback){if(!handlers.has(name))handlers.set(name,new Set());handlers.get(name).add(callback)},off(name,callback){handlers.get(name)?.delete(callback)}}});
  window.ACCENTS={secondary:'secondary',base:'base'};
  window.icons={peopleOutline:'peopleOutline',seatVArrowIn:'seatVArrowIn',carTop:'carTop'};
  window.BngIcon={props:['type','color'],template:'<span class="icon-base">{{type}}</span>'};
  window.setFocus=e=>{e.focus();e.classList.add('focus-visible')};
  window.openConfirmation=(title,message,buttons)=>{
   window.popup={title,message,buttons};
   return Promise.resolve(window.popupChoices?.shift()??window.popupChoice??false)
  };
  window.confirmCancelButtons=options=>[{label:options.cancelLabel,value:false},{label:options.confirmLabel,value:true}];
  window.BngButton={props:['disabled'],template:'<button class="bng-button" :disabled="disabled"><slot/></button>'};
  window.BngSwitch={props:['modelValue','disabled'],emits:['update:modelValue'],template:'<input type="checkbox" :checked="modelValue" :disabled="disabled" @change="$emit(\'update:modelValue\',$event.target.checked)">'};
  window.BngBinding={props:['uiEvent'],template:'<span class="binding-wrapper">{{uiEvent}}</span>'};
  window.BngSlider={props:['modelValue','min','max','step','disabled'],emits:['update:modelValue'],template:'<input class="bng-slider-container" type="range" :value="modelValue" :min="min" :max="max" :step="step" :disabled="disabled" @input="$emit(\'update:modelValue\',Number($event.target.value))">'};
  window.HotwSelect={props:['modelValue','options','disabled'],emits:['update:modelValue'],template:'<select :disabled="disabled" :value="modelValue" @change="$emit(\'update:modelValue\',$event.target.value)"><option v-for="o in options" :value="o.value">{{o.label}}</option></select>'};
  window.BngSelect={props:['modelValue','options','config','disabled'],emits:['update:modelValue'],template:'<select :disabled="disabled" :value="modelValue" @change="$emit(\'update:modelValue\',$event.target.value)"><option v-for="o in options" :value="o.value">{{config.label(o)}}</option></select>'};
  window.DebugValues={template:'<div/>'};
  const props={HotwIcon:['name'],PassengerToggle:['modelValue','disabled','busy','label'],HotwStickSurface:['disabled'],HotwSlider:['modelValue','value','min','max','step','disabled'],HotwAxes:['vector','axes','directions','extent','step','rotation','disabled','format','label'],ScaleControl:['scope','active','disabled'],ColorWheel:['modelValue','disabled','label','id'],CharacterColors:['character','disabled'],CharacterPanel:['disabled'],LeverCalibration:['disabled','confirmReset']};
  props.HotwSelect=['modelValue','options','config','disabled'];
  props.TargetPicker={kind:String,side:String,editor:[Number,String],disabled:Boolean};
  props.FeetCalibration={active:Boolean,footerTarget:Object,confirmReset:Function};
  props.LeverCalibration.push('targetOnly');
  const built={BngButton,BngSwitch,BngSlider,BngBinding,BngIcon,BngSelect,HotwSelect,DebugValues};
  for(const name of Object.keys(templates)){
   const setup=new Function('properties','context','const defineProps=()=>properties,defineEmits=()=>context.emit,defineExpose=context.expose;'+scripts[name]+';const exposed={};for(const n of '+JSON.stringify(bindings[name])+'){try{exposed[n]=eval(n)}catch{}}return exposed');
   built[name]={template:templates[name],props:name==='LeverCalibration'?{...Object.fromEntries(props[name].map(key=>[key,{}])),kind:{type:String,default:'lever'}}:props[name]||[],components:{...built},directives:{bngOnUiNav:vBngOnUiNav,bngScopedNav:vBngScopedNav,bngUiNavScroll:vBngUiNavScroll},setup(p,c){const value=setup(p,c);const type=getCurrentInstance().type;for(const n of ['SettingRow','PlacementRow'])if(value[n])type.components[n]=value[n];return value}};
   window[name]=built[name];
  }
  window.app=Vue.createApp(built.CalibrationMain);window.vm=app.mount('#host');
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
 await page.waitForFunction(()=>requests.some(r=>r.name==='setTabInput'&&r.args[1]===true));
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
 await page.getByLabel('Hand placement target',{exact:true}).filter({visible:true}).selectOption('handbrake');
 const handbrakeEditor=page.locator('.hotw-lever:visible');
 await handbrakeEditor.getByLabel('Hand edit mode',{exact:true}).selectOption('rotation');
 const handbrakeGrid=handbrakeEditor.locator('.hotw-grid');
 await handbrakeGrid.scrollIntoViewIfNeeded();
 const brakeGridBox=await handbrakeGrid.boundingBox();
 await page.mouse.move(brakeGridBox.x+brakeGridBox.width*.7,brakeGridBox.y+brakeGridBox.height*.3);
 await page.mouse.down();await page.mouse.up();
 await page.waitForFunction(()=>requests.some(r=>r.name==='previewHandbrakeEditor'&&r.args[1].handbrake.gripRotation[0]>60&&r.args[1].handbrake.gripRotation[2]<-60));
 const gridAngles=await page.evaluate(()=>requests.findLast(r=>r.name==='previewHandbrakeEditor').args[1].handbrake.gripRotation);
 await handbrakeGrid.focus();await page.keyboard.press('ArrowLeft');await page.keyboard.press('ArrowDown');
 await page.waitForFunction(([pitch,,yaw])=>requests.some(r=>{
  if(r.name!=='previewHandbrakeEditor')return false;
  const angles=r.args[1].handbrake.gripRotation;
  return Math.abs(angles[0]-pitch+2)<.001&&Math.abs(angles[2]-yaw-2)<.001;
 }),gridAngles);
 for(const twist of ['-178','-92','92','178']){
  await handbrakeEditor.locator('.hotw-axes input').fill(twist);
  await page.waitForFunction(angle=>requests.some(r=>r.name==='previewHandbrakeEditor'&&r.args[1].handbrake.gripRotation[1]===angle),-Number(twist));
 }
 await handbrakeEditor.getByRole('slider',{name:'Lever hand closure',exact:true}).fill('40');
 await page.waitForFunction(()=>requests.some(r=>r.name==='previewHandbrakeEditor'&&r.args[1].handbrake.closure===.4));
 await page.screenshot({path:__OUTPUT__+'/hotw-handbrake-rotation.png'});
 await page.getByRole('button',{name:'Save',exact:true}).filter({visible:true}).click();
 await page.waitForFunction(()=>requests.some(r=>r.name==='closeHandbrakeEditor'&&r.args[1]===true));
 assert(await page.evaluate(()=>requests.some(r=>r.name==='closeLeverEditor'&&r.args[1]===true)),'Saving skipped the paused gear lever draft');
 await handbrakeEditor.getByLabel('Enable hand editing',{exact:true}).check();
 await page.waitForFunction(()=>requests.filter(r=>r.name==='openHandbrakeEditor').length===2);
 assert.equal(await handbrakeEditor.locator('.hotw-axes input').inputValue(),'178');
 assert.equal(await handbrakeEditor.getByRole('slider',{name:'Lever hand closure',exact:true}).inputValue(),'40');
 await page.getByLabel('Hand placement target',{exact:true}).filter({visible:true}).selectOption('horn');
 await page.waitForFunction(()=>calls.includes('openHornEditor'));
 assert.equal(await page.locator('.hotw-lever:visible').getByRole('slider',{name:'Lever hand closure',exact:true}).count(),0,'Horn editor overwrote authored fingers');
 const hornDepth=page.locator('.hotw-lever:visible .hotw-axes input');
 await hornDepth.fill('0.04');
 await page.waitForFunction(()=>requests.some(r=>r.name==='previewHornEditor'&&r.args[1].horn.position.some(v=>Math.abs(v)===.04)));
 await page.getByLabel('Hand edit mode',{exact:true}).filter({visible:true}).selectOption('rotation');
 const hornGrid=page.locator('.hotw-lever:visible .hotw-grid');
 await hornGrid.focus();await page.keyboard.press('ArrowUp');await page.keyboard.press('ArrowRight');
 await page.waitForFunction(()=>requests.some(r=>r.name==='previewHornEditor'&&r.args[1].horn.gripRotation[0]===-2&&r.args[1].horn.gripRotation[2]===-2));
 await hornDepth.fill('20');
 await page.waitForFunction(()=>requests.some(r=>r.name==='previewHornEditor'&&r.args[1].horn.gripRotation[1]===-20));
 await page.screenshot({path:__OUTPUT__+'/hotw-horn-adjustment.png'});
 await page.locator('.hotw-editor-footer').getByRole('button',{name:'Cancel',exact:true}).click();
 await page.locator('.hotw-editor-footer').waitFor({state:'hidden'});
 assert.deepEqual(await headings.evaluateAll(xs=>xs.map(e=>e.getAttribute('aria-label'))),['Rotation','Setup']);
 const editingTarget=page.getByLabel('Hand placement target',{exact:true}).filter({visible:true});
 const actionFooter=page.locator('.hotw-editor-footer');
 await page.evaluate(()=>{availableContacts.gear=false;availableContacts.handbrake=false;});
 await page.waitForFunction(()=>vm.leverStatus?.available===false&&vm.handbrakeStatus?.available===false);
 for(const [target,action,message] of [
  ['lever','Save','No gear lever found in this vehicle.'],
  ['handbrake','Cancel','No handbrake lever found in this vehicle.'],
 ]){
  await editingTarget.selectOption('wheel');
  await page.getByLabel('Enable editing',{exact:true}).filter({visible:true}).check();
  const before=await page.evaluate(()=>requests.filter(r=>r.name==='closeHandEditor').length);
  await editingTarget.selectOption(target);
  await page.getByText(message,{exact:true}).waitFor();
  await page.waitForFunction(()=>!vm.switchingHandTarget);
  assert(await actionFooter.getByRole('button',{name:/Reset/}).isDisabled());
  assert(await actionFooter.getByRole('button',{name:'Save',exact:true}).isEnabled());
  assert(await actionFooter.getByRole('button',{name:'Cancel',exact:true}).isEnabled());
  await actionFooter.getByRole('button',{name:action,exact:true}).click();
  await actionFooter.waitFor({state:'hidden'});
  await page.waitForFunction(([count,save])=>{
   const closes=requests.filter(r=>r.name==='closeHandEditor');
   return closes.length===count+1&&closes.at(-1).args[1]===save;
  },[before,action==='Save']);
  await editingTarget.locator('xpath=self::*[not(@disabled)]').waitFor();
 }
 assert.equal(await page.getByRole('button',{name:'Change target',exact:true}).filter({visible:true}).count(),0);
 await page.locator('.hotw-lever:visible').getByLabel('Enable hand editing',{exact:true}).check();
 const targetButton=actionFooter.getByRole('button',{name:'Change target',exact:true});
 assert(await targetButton.evaluate(button=>Math.abs(button.getBoundingClientRect().width-button.parentElement.getBoundingClientRect().width)<1));
 await targetButton.click();
 await page.waitForFunction(()=>requests.some(r=>r.name==='openTargetPicker'&&r.args[0]==='handbrake'&&r.args[1]===0));
 const vehiclePoint=page.getByLabel('Vehicle point',{exact:true});
 assert.deepEqual(await vehiclePoint.locator('option').allTextContents(),['Automatic','brake handle','shifter']);
 assert.equal(await actionFooter.locator('.target-picker input').count(),0);
 assert.equal(await actionFooter.locator('.target-picker button').filter({hasText:'Show points'}).count(),0);
 await vehiclePoint.selectOption('p1');
 await page.waitForFunction(()=>requests.some(r=>r.name==='previewTargetPicker'&&r.args[1]==='p1'));
 await actionFooter.getByRole('button',{name:'Save',exact:true}).click();
 await page.waitForFunction(()=>requests.some(r=>r.name==='finishTargetOnly'&&r.args[0]==='handbrake'&&r.args[1]===true));
 await actionFooter.waitFor({state:'hidden'});
 await editingTarget.selectOption('wheel');
 await page.getByLabel('Enable editing',{exact:true}).filter({visible:true}).check();
 await page.getByLabel('Editing hand',{exact:true}).selectOption('R');
 await actionFooter.getByRole('button',{name:'Change target',exact:true}).click();
 await page.waitForFunction(()=>requests.some(r=>r.name==='openTargetPicker'&&r.args.join(',')==='wheel,editing,R'));
 await page.getByLabel('Editing hand',{exact:true}).selectOption('L');
 await vehiclePoint.waitFor({state:'hidden'});
 await actionFooter.getByRole('button',{name:'Change target',exact:true}).click();
 await page.waitForFunction(()=>requests.some(r=>r.name==='openTargetPicker'&&r.args.join(',')==='wheel,editing,L'));
 await actionFooter.getByRole('button',{name:'Cancel',exact:true}).click();
 await actionFooter.waitFor({state:'hidden'});
 await page.getByRole('tab',{name:'Feet',exact:true}).click();
 await page.getByLabel('Enable foot editing',{exact:true}).check();
 await page.getByLabel('Editing foot',{exact:true}).selectOption('R');
 await page.getByLabel('Editing pedal',{exact:true}).selectOption('brake');
 await actionFooter.getByRole('button',{name:'Change target',exact:true}).click();
 await page.waitForFunction(()=>requests.some(r=>r.name==='openTargetPicker'&&r.args.join(',')==='brake,feet-editing'));
 await actionFooter.getByRole('button',{name:'Cancel',exact:true}).click();
 await page.waitForFunction(()=>requests.some(r=>r.name==='closeFootEditor'&&r.args[1]===false));
 await page.getByRole('tab',{name:'Settings',exact:true}).click();
 const handbrakeStatus=page.locator('.hotw-lever-status').filter({hasText:'Handbrake'});
 assert.equal(await handbrakeStatus.locator('.hotw-config-badge').innerText(),'Not found');
 await page.evaluate(()=>{availableContacts.gear=true;availableContacts.handbrake=true;});
 await handbrakeStatus.getByText('Saved',{exact:true}).waitFor();
 await page.getByRole('tab',{name:'Body',exact:true}).click();
 await page.evaluate(()=>controller.value=true);
 assert.equal(await page.locator('.hotw-tab-hint .binding-wrapper').count(),2);
 assert(await page.locator('.hotw-tab-hint').evaluateAll(xs=>xs.every(e=>getComputedStyle(e).pointerEvents==='none')));
 await page.getByRole('button',{name:'Position',exact:true}).click();
 assert.equal(await page.locator('.hotw-axes:visible .hotw-axis').count(),1);assert(await page.locator('.hotw-grid:visible').isVisible());
 await page.getByRole('tab',{name:'Character',exact:true}).click();
 await page.locator('.hotw-character-grid').waitFor();
 await page.waitForFunction(()=>vm.sections[0]?.id==='characters');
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
 assert.equal(await page.locator('.hotw-version').innerText(),'v1.0.0');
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
  const credit=page.locator('.hotw-character-author').filter({hasText:'by Zenkay and Neitancrost'});
  assert.equal(await credit.innerText(),'by Zenkay and Neitancrost');
  assert(await credit.evaluate(e=>getComputedStyle(e).webkitLineClamp==='none'&&e.scrollHeight<=e.clientHeight+1&&e.getBoundingClientRect().bottom<=e.closest('.hotw-character-card').getBoundingClientRect().bottom),'Full author credit was clipped');
  assert(await previousPage.isDisabled());
  const firstHeight=await height();
  await nextPage.click();
  assert.equal(await pageNumber.innerText(),'Page 2 of 2');
  assert.equal(await cards.count(),await page.evaluate(()=>installedCharacterCount)-5);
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
 await page.evaluate(()=>{hubAddonInstalled=false;triggerGameEvent('HotwCharactersChanged')});
 const addonNotice=page.locator('.hotw-character-notice');
 await addonNotice.getByText('Download and install the addon to get more characters.').waitFor();
 assert.equal(await grid.getByRole('button',{name:/download more characters|addon required/i}).count(),0);
 assert.equal(await addonNotice.locator('a,button,[tabindex]').count(),0);
 assert(!await page.evaluate(()=>calls.includes('openCharacterHub')||calls.includes('openHubAddonReleases')));
 await page.evaluate(()=>{hubAddonInstalled=true;triggerGameEvent('HotwCharactersChanged');window.popupChoices=['folder']});
 await page.getByRole('button',{name:'Download more characters'}).click();
 await page.waitForFunction(()=>calls.includes('openCharacterFolder'));
 assert(await page.evaluate(()=>{
  const content=popup.message.component.render().children;
  return content[1].children[2].children==='http://127.0.0.1:8080/hub/'&&
   content[5].children[2].children==='C:\\BeamNG.drive\\current\\hotw\\characters'&&
   popup.buttons.some(button=>button.value==='folder'&&button.label==='Open characters folder')&&
   content[0].children.includes('temporary connection')&&
   content[2].children.includes('paste the link into the address bar')&&
   content[3].children.includes('Keep BeamNG.drive open')&&
   content[4].children.includes('only manages HOTW character files')&&
   content[6].children.includes('appear in the mod automatically');
 }));
 await page.evaluate(()=>window.popupChoices=[true]);
 await page.getByRole('button',{name:'Download more characters'}).click();
 await page.waitForFunction(()=>calls.includes('copyCharacterHubLink'));
 assert(await page.evaluate(()=>!calls.includes('openCharacterHub')&&
  popup.buttons.some(button=>button.value===true&&button.label==='Copy connection link')&&
  !popup.buttons.some(button=>button.label==='Open HOTW Hub')));
 const reads=await page.evaluate(()=>calls.filter(name=>name==='refreshCharacterDownloads').length);
 assert.equal(await page.getByRole('button',{name:'Refresh installed characters'}).count(),0);
 assert.equal(await page.locator('.hotw-character-remove').count(),0);
 await page.evaluate(()=>{installedCharacterCount=4;triggerGameEvent('HotwCharactersChanged')});
 await page.getByRole('button',{name:'Dummy Robot',exact:true}).waitFor();
 assert.equal(await page.evaluate(()=>calls.filter(name=>name==='refreshCharacterDownloads').length),reads);
 const players=page.getByRole('group',{name:'Choose a player'});
 const checkmark=card=>card.locator('..').locator('.hotw-character-check');
 const hotwDriver=page.getByRole('button',{name:'HOTW Driver',exact:true});
 const dummyDriver=page.getByRole('button',{name:'Dummy Robot',exact:true});
 await hotwDriver.click();
 await checkmark(hotwDriver).waitFor();
 assert.equal(await players.count(),0);
 assert.equal(await checkmark(hotwDriver).getAttribute('style'),null);
 await page.evaluate(()=>{
  splitPlayers=[{player:0,label:'Jogador 1',color:'#c04136',icon:'peopleOutline'},
   {player:1,label:'Rafa',color:'#3b61b8',character:'default',icon:'seatVArrowIn'},
   {player:2,label:'Player 3',color:'#497f51',character:'dummy_robot'}];
  triggerGameEvent('HotwSplitScreenChanged');
 });
 await players.getByRole('button',{name:'Rafa'}).click();
 assert.match(await checkmark(hotwDriver).evaluate(e=>getComputedStyle(e).backgroundImage),/192, 65, 54.*50%.*59, 97, 184/);
 await dummyDriver.click();
 await page.waitForFunction(()=>requests.some(r=>r.name==='selectCharacter'&&r.args[0]==='dummy_robot'&&r.player===1));
 await page.getByRole('img',{name:'Rafa, Player 3',exact:true}).waitFor();
 assert.equal(await checkmark(hotwDriver).evaluate(e=>getComputedStyle(e).backgroundColor),'rgb(192, 65, 54)');
 await page.getByRole('tab',{name:'Body',exact:true}).click();
 assert.equal(await players.getByRole('button',{name:'Rafa'}).getAttribute('aria-pressed'),'true');
 assert.equal(await page.getByRole('tablist').evaluate(nav=>nav.parentElement.nextElementSibling?.className),'hotw-menu-players');
 await page.getByRole('button',{name:'Position',exact:true}).click();
 await page.locator('[aria-label="Enable editing"]:visible').check();
 await page.waitForFunction(()=>requests.some(r=>r.name==='openHandEditor'&&r.player===1));
 assert(await players.getByRole('button',{name:'Jogador 1'}).isDisabled());
 await page.locator('.hotw-editor-footer').getByRole('button',{name:'Save',exact:true}).click();
 await page.waitForFunction(()=>requests.some(r=>r.name==='closeHandEditor'&&r.player===1&&r.args[1]===true));
 await page.getByRole('tab',{name:'Hands',exact:true}).click();
 await editingTarget.selectOption('wheel');
 await page.getByLabel('Enable editing',{exact:true}).filter({visible:true}).check();
 await page.getByLabel('Editing hand',{exact:true}).selectOption('R');
 await actionFooter.getByRole('button',{name:'Change target',exact:true}).click();
 await page.waitForFunction(()=>requests.some(r=>r.name==='openTargetPicker'&&r.player===1&&r.args.join(',')==='wheel,editing,R'));
 await actionFooter.getByRole('button',{name:'Cancel',exact:true}).click();
 await actionFooter.waitFor({state:'hidden'});
 await page.getByRole('tab',{name:'Character',exact:true}).click();
 await players.getByRole('button',{name:'Player 3'}).click();
 await checkmark(hotwDriver).waitFor();
 await hotwDriver.click();
 await page.getByRole('img',{name:'Jogador 1, Player 3',exact:true}).waitFor();
 await players.getByRole('button',{name:'Rafa'}).click();
 await checkmark(hotwDriver).waitFor();
 await hotwDriver.click();
 await page.getByRole('img',{name:'Jogador 1, Rafa, Player 3',exact:true}).waitFor();
 assert.match(await checkmark(hotwDriver).evaluate(e=>getComputedStyle(e).backgroundImage),/33\.3333%.*66\.6667%/);
 await page.getByRole('tab',{name:'Body',exact:true}).click();
 await page.getByRole('button',{name:'Position',exact:true}).click();
 await page.locator('[aria-label="Enable editing"]:visible').check();
 await page.locator('.hotw-editor-footer').waitFor();
 await page.evaluate(()=>{splitPlayers=splitPlayers.filter(player=>player.player!==1);triggerGameEvent('HotwSplitScreenChanged')});
 await page.waitForFunction(()=>requests.some(r=>r.name==='closeHandEditor'&&r.player===1&&r.args[1]===false));
 await page.locator('.hotw-editor-footer').waitFor({state:'hidden'});
 assert.equal(await players.getByRole('button',{name:'Jogador 1'}).getAttribute('aria-pressed'),'true');
 await page.getByRole('tab',{name:'Character',exact:true}).click();
 await page.evaluate(()=>{splitPlayers=[];triggerGameEvent('HotwSplitScreenChanged')});
 await players.waitFor({state:'detached'});
 assert.equal(await checkmark(hotwDriver).getAttribute('style'),null);
 const heading=page.locator('.hotw-section-title').first();
 assert(await heading.evaluate(h=>getComputedStyle(h,'::before').content==='none'&&getComputedStyle(h.querySelector('.hotw-icon')).color===getComputedStyle(h).color));
 await page.screenshot({path:__OUTPUT__+'/compact.png'});
 await page.evaluate(()=>controller.value=false);
 assert.equal(await page.locator('.hotw-tab-hint .binding-wrapper').count(),0);
 await page.getByRole('tab',{name:'Settings',exact:true}).click();
 assert.deepEqual(await page.locator('[data-hotw-section="general"]+fieldset .hotw-setting-copy strong').allTextContents(),['Enable mod','Language','Limit limb stretching']);
 assert.equal(await page.getByLabel('Language',{exact:true}).locator('option').first().textContent(),'Automatic');
 await page.getByLabel('Language',{exact:true}).selectOption('pt_BR');
 await page.getByRole('tab',{name:'Configura\u00e7\u00f5es',exact:true}).waitFor();
 await page.getByRole('tab',{name:'M\u00e3os',exact:true}).click();
 assert.equal(await page.getByText('Dire\u00e7\u00e3o com uma m\u00e3o',{exact:true}).count(),0);
 await page.getByRole('tab',{name:'Personagem',exact:true}).click();
 await page.getByText('Dire\u00e7\u00e3o com uma m\u00e3o',{exact:true}).waitFor();
 assert(await page.getByRole('checkbox',{name:'Anima\u00e7\u00e3o do freio de m\u00e3o',exact:true}).isChecked());
 await page.screenshot({path:__OUTPUT__+'/hotw-mod-hands-pt.png'});
 await page.getByRole('tab',{name:'Configura\u00e7\u00f5es',exact:true}).click();
 await page.getByLabel('Idioma',{exact:true}).selectOption('en-US');
 await page.getByRole('tab',{name:'Settings',exact:true}).waitFor();
 assert.equal(await page.evaluate(()=>formatAuthors({authors:['Zenkay','Neitancrost']})),'Zenkay and Neitancrost');
 await page.evaluate(()=>{app.unmount();window.consumed=false;window.addEventListener('keydown',e=>consumed=e.defaultPrevented)});
 await page.waitForFunction(()=>requests.filter(r=>r.name==='setTabInput').at(-1).args[0]===false);
 await page.keyboard.press('e');assert.equal(await page.evaluate(()=>consumed),false);
 assert.deepEqual(errors,[]);console.log('PASS: mod navigation, handbrake rotation/save, horn axes, one-handed Character settings, localization, paging and Hub connection dialog.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
