// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
const sleep=ms=>new Promise(r=>setTimeout(r,ms)),clone=x=>JSON.parse(JSON.stringify(x));
const zero=()=>({L:{position:[0,0,0],rotation:[0,0,0]},R:{position:[0,0,0],rotation:[0,0,0]},arms:{position:[0,0,0],rotation:[0,0,0],natural:true,bend:.08,elbowWidth:0}});
let saved=zero(),values=zero(),configured=false,bundled=false,wheelKey='pickup_steeringwheel',lease=0,active=null,calls=[],app,failBend=false;
const notifications=[];const errors=[];window.addEventListener('unhandledrejection',e=>errors.push(String(e.reason)));window.addEventListener('error',e=>errors.push(e.message));
const state=()=>({available:true,key:wheelKey,values:clone(values),hasSavedConfiguration:configured,hasDefaultConfiguration:bundled,origin:configured?'Saved':'Default'});
const feetZero=()=>({throttle:{position:[0,0,0],rotation:[0,0,0]},brake:{position:[0,0,0],rotation:[0,0,0]}});
let footValues=feetZero(),footSaved=feetZero(),footLease=null,selectedPedal='throttle',footConfigured=false;
const footState=()=>({success:true,available:true,key:'fixture-pedals',hasSavedConfiguration:footConfigured,values:clone(footValues),session:footLease,selected:selectedPedal,pedals:[{value:'throttle',label:'Accelerator',mesh:'gas',automatic:true,hasCalibration:footConfigured},{value:'brake',label:'Brake',mesh:'brake',automatic:true,hasCalibration:footConfigured}]});
function useBridge(){return {events:{emit(name,value){notifications.push({name,value})}},api:{engineLua(code,callback){const name=code.match(/extensions.hotw.(\w+)/)[1],raw=code.match(/jsonDecode\(\[=\[([\s\S]*?)\]=\]\)/)[1],args=JSON.parse(raw);calls.push({name,args});setTimeout(()=>{let result;switch(name){
case 'copySupportLink':result={success:true,url:'https://buymeacoffee.com/1matzh',message:'Link copied! Paste it into your browser to support the project.'};break;
case 'getCharacterColors':result={success:true,character:window.fixtureSelectedCharacter||'default',values:window.fixtureColors||{clothing:{hue:0,strength:0,lightness:0,mode:'hue'},skin:{hue:0,strength:0,lightness:0,mode:'hue'}},available:{clothing:true,skin:true},busy:false,progress:1};break;
case 'applyCharacterColor':window.fixtureColors=window.fixtureColors||{clothing:{hue:0,strength:0,lightness:0,mode:'hue'},skin:{hue:0,strength:0,lightness:0,mode:'hue'}};window.fixtureColors[args[0]]=args[1];result={success:true};break;
case 'getCharacters':result={success:true,selected:window.fixtureSelectedCharacter||'default',characters:fixtureCharacterCatalog};break;
case 'selectCharacter':window.fixtureSelectedCharacter=args[0];result={success:true,selected:args[0],characters:fixtureCharacterCatalog};break;
case 'getInterfaceSettings':result={visibility:{hands:true,arms:true},debug:{enabled:false,values:true,targets:true,skeleton:true,wheel:false}};break;
case 'applyInterfaceSettings':result={success:true};break;
case 'setHandEditorView':throw Error('The editor must leave the game camera unchanged');
case 'openHandEditor':active=++lease;values=clone(saved);result={...state(),session:active};break;
case 'getWheelSettings':result=state();break;
case 'getPedalSettings':result=footState();break;
case 'openFootEditor':footLease=++lease;selectedPedal='throttle';footValues=clone(footSaved);result=footState();break;
case 'previewFootEditor':if(args[0]!==footLease)result={success:false,message:'Expired'};else {footValues=clone(args[1]);selectedPedal=args[2];result=footState()}break;
case 'resetFootEditor':footValues[args[1]]=feetZero()[args[1]];selectedPedal=args[1];result=footState();break;
case 'closeFootEditor':if(args[0]===footLease){if(args[1]){footSaved=clone(footValues);footConfigured=true}else footValues=clone(footSaved);footLease=null}result=footState();break;
case 'previewHandEditor':case 'previewArmEditor':if(args[0]!==active)result={success:false,message:'Expired'};else if(name==='previewArmEditor'&&failBend){failBend=false;result={success:false,message:'Fixture rebuild failed'}}else {values=clone(args[1]);result=state()}break;
case 'resetHandEditor':values=zero();result=state();break;
case 'resetArmEditor':values.arms=zero().arms;result=state();break;
case 'closeHandEditor':if(args[0]===active){if(args[1]){saved=clone(values);configured=true}else values=clone(saved);active=null}result=state();break;
default:result={success:false,message:'Unknown fixture call '+name};
}callback?.(result)},name==='openHandEditor'||name==='previewArmEditor'?300:name==='previewHandEditor'?180:30)}}}}
function mount(){app=Vue.createApp(Component);app.config.errorHandler=e=>errors.push(String(e));app.mount('#host')}
function button(text){return [...document.querySelectorAll('#host button')].find(b=>b.textContent.trim()===text)}
function assert(ok,text){if(!ok)throw Error(text)}
async function settled(){
  // Background browser tabs can throttle requestAnimationFrame. Wait for the
  // visible operation to finish rather than assuming a fixed frame rate.
  await sleep(1100);
  for(let attempt=0;attempt<100;attempt++){
    if(document.querySelector('.hotw-panel')?.getAttribute('aria-busy')!=='true'){await sleep(100);return}
    await sleep(100);
  }
  throw Error('Preview remained busy');
}
function pointer(type,x,y){document.querySelector('.hotw-grid').dispatchEvent(new PointerEvent(type,{pointerId:1,clientX:x,clientY:y,button:0,buttons:type==='pointerup'?0:1,bubbles:true}))}
async function runTests(){try{
  await settled();
  assert([...document.querySelectorAll('.hotw-tabs button')].map(b=>b.textContent.trim()).join('|')==='Body|Hands|Feet|Character|Debug','Body is the first tab');
  assert(document.querySelector('.hotw-tabs button.active').textContent==='Body','Body opens first');
  assert(document.querySelector('.hotw-version').textContent==='v0.3.0 beta','UI shows the release version');
  assert(document.querySelector('[aria-label="Elbow width"]').disabled,'Width is disabled before editing');
  assert(document.querySelector('[aria-label="Body edit mode"]').disabled && document.querySelector('[aria-label="Elbow bend"]').disabled,'Calibration controls are disabled before editing');
  assert(document.querySelector('.hotw-grid').getAttribute('tabindex')==='-1','Disabled grid cannot receive keyboard focus');
  assert(document.querySelector('.hotw-options.hotw-disabled'),'Disabled calibration is visibly gray');
  assert(!document.querySelector('[aria-label="Show hands"]').disabled,'Visibility does not require editing');
  assert(!document.querySelector('.hotw-warning'),'Motion blur uses only the in-game notification');
  const support=document.querySelector('.hotw-copy-link'),image=document.querySelector('.hotw-coffee-logo');
  assert(image.complete && image.naturalWidth===512,'Packaged coffee logo loads');
  assert(document.querySelector('.hotw-support-url').textContent==='https://buymeacoffee.com/1matzh','Support URL is visible beside the logo');
  support.click();await sleep(100);
  assert(calls.filter(c=>c.name==='copySupportLink').length===1,'Support calls the native clipboard endpoint');
  assert(!document.querySelector('.hotw-support-hint,.hotw-support-result'),'Copying the link adds no notice or confirmation text');
  assert(document.querySelector('.hotw-support').textContent.includes('support the project and its development'),'Support explains the donation');
  button('Debug').click();await sleep(50);
  assert(document.querySelector('.hotw-saved-wheel').textContent.includes('has no configuration'),'Unconfigured status must be explicit');
  bundled=true;await sleep(1150);
  assert(document.querySelector('.hotw-saved-wheel').textContent.includes('included with the mod'),'Bundled status updates without changing wheels');
  configured=true;await sleep(1150);
  assert(document.querySelector('.hotw-saved-wheel').textContent.includes('has a saved configuration'),'Polling updates saved status without changing wheels');
  wheelKey='steer_01a';await sleep(1150);
  assert(document.querySelector('.hotw-saved-wheel').textContent.includes('has a saved configuration'),'Shared saved wheel remains configured');
  wheelKey='etk800_steer';configured=false;bundled=false;await sleep(1150);
  assert(document.querySelector('.hotw-saved-wheel').textContent.includes('has no configuration'),'Changing to another wheel updates configured status');
  button('Hands').click();await sleep(50);
  assert(!document.querySelector('.hotw-saved-wheel'),'Wheel status belongs only in Debug');
  const edit=document.querySelector('[aria-label="Enable editing"]');edit.checked=true;edit.dispatchEvent(new Event('change',{bubbles:true}));await sleep(100);assert(notifications.some(n=>n.value?.msg==='Loading, please wait...'),'Loading appears as a notification');assert(!document.querySelector('.hotw-loading,.hotw-message'),'No transient menu notices');await settled();
  const grid=document.querySelector('.hotw-grid');grid.setPointerCapture=()=>{};grid.focus();await sleep(50);const r=grid.getBoundingClientRect();
  pointer('pointerdown',r.left+r.width*.5,r.top+r.height*.5);
  for(let i=0;i<25;i++)pointer('pointermove',r.left+r.width*(.5+i*.01),r.top+r.height*(.5-i*.008));
  pointer('pointerup',r.left+r.width*.74,r.top+r.height*.308);await settled();
  assert(values.L.position[0]<-.1 && values.L.position[2]>.08,'Diagonal drag directions must match the driver view: '+JSON.stringify(values.L.position));
  assert(calls.filter(c=>c.name==='previewHandEditor').length<=2,'Mouse events must be frame-coalesced');
  assert(!configured,'Unsaved preview must not claim saved configuration');assert(notifications.filter(n=>n.value?.msg==='Updating preview, please wait...').length===0,'Grid dragging does not flood notifications');
  const slider=document.querySelector('.hotw-slider');slider.value=.08;slider.dispatchEvent(new Event('input',{bubbles:true}));slider.dispatchEvent(new Event('change',{bubbles:true}));await settled();
  assert(Math.abs(values.L.position[1]+.08)<.001,'Depth direction');
  async function select(label,value){const element=document.querySelector('[aria-label="'+label+'"]');element.value=value;element.dispatchEvent(new Event('change',{bubbles:true}));await settled()}
  const mapping={axes:[2,0,1],directions:[-1,-1,-1]};
  assert(!document.querySelector('[aria-label="Adjustment view"],[aria-label="Arm adjustment view"]'),'View selectors are removed');
  for(const scope of ['L','R','arms']){
    if(scope==='arms'){button('Body').click();await sleep(50);await select('Body edit mode','rotation')}
    else{await select('Editing hand',scope);await select('Edit mode','rotation')}

    for(const [key,component,direction] of [['ArrowRight',0,1],['ArrowLeft',0,-1],['ArrowUp',1,1],['ArrowDown',1,-1]]){
      const before=[...values[scope].rotation];
      document.querySelector('.hotw-grid').dispatchEvent(new KeyboardEvent('keydown',{key,bubbles:true}));await settled();
      const expected=[...before];expected[mapping.axes[component]]+=2*direction*mapping.directions[component];
      assert(values[scope].rotation.every((n,i)=>Math.abs(n-expected[i])<1e-8),scope+' '+key+' rotation direction');
    }
    const twist=document.querySelector('.hotw-slider');twist.value=10;twist.dispatchEvent(new Event('input',{bubbles:true}));await settled();
    assert(values[scope].rotation[mapping.axes[2]]===10*mapping.directions[2],'Twist sign stays unchanged');
  }
  const width=document.querySelector('[aria-label="Elbow width"]');
  const widthApply=()=>document.querySelector('[aria-label="Apply elbow width"]');
  const bendApply=()=>document.querySelector('[aria-label="Apply elbow bend"]');
  assert(width.parentElement.querySelector('output').textContent==='0%','Width starts at an integer percentage without a plus sign');
  for(const chosen of [.15,-.1]){
    const previous=values.arms.elbowWidth,beforeWidthCalls=calls.filter(c=>c.name==='previewArmEditor').length;
    width.value=chosen;width.dispatchEvent(new Event('input',{bubbles:true}));await settled();
    assert(values.arms.elbowWidth===previous && calls.filter(c=>c.name==='previewArmEditor').length===beforeWidthCalls,'Dragging width does not apply itself');
    assert(width.parentElement.querySelector('output').textContent===Math.round(chosen*100)+'%','Width shows integer percentages without a plus sign');
    assert(button('Save').disabled && !widthApply().disabled,'Pending width requires Apply before saving');
    document.querySelector('.hotw-grid').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}));await settled();
    assert(Number(width.value)===chosen && values.arms.elbowWidth===previous,'Other previews preserve the unapplied width draft');
    widthApply().click();await settled();
    assert(values.arms.elbowWidth===chosen && !button('Save').disabled,'Apply accepts both width signs');
  }
  width.value=.07;width.dispatchEvent(new Event('input',{bubbles:true}));await settled();
  const elbow=document.querySelector('[aria-label="Elbow bend"]');
  const beforeBendCalls=calls.filter(c=>c.name==='previewArmEditor').length;
  for(let i=9;i<=20;i++){elbow.value=i/100;elbow.dispatchEvent(new Event('input',{bubbles:true}))}await settled();
  assert(calls.filter(c=>c.name==='previewArmEditor').length===beforeBendCalls && values.arms.bend===.08,'Dragging elbow bend performs no backend rebuild');
  assert(button('Save').disabled,'Pending elbow bend must be applied before saving');
  // Other previews must not apply the unconfirmed value or erase it.
  document.querySelector('.hotw-grid').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}));await settled();
  assert(Number(elbow.value)===.2 && values.arms.bend===.08,'Other previews preserve the unapplied elbow draft');
  failBend=true;bendApply().click();await settled();assert(bendApply()&&!bendApply().disabled && values.arms.bend===.08,'Failed apply keeps the draft available to retry');assert(notifications.at(-1).value?.type==='error'&&notifications.at(-1).value?.title==='Hands on the Wheel: Warnings','Rebuild error appears as a notification');
  const applyCalls=calls.filter(c=>c.name==='previewArmEditor').length;
  bendApply().click();await sleep(100);assert(notifications.at(-1).value?.msg==='Applying elbow bend, please wait...','Apply sends a progress notification');await settled();
  assert(values.arms.bend===.2 && calls.filter(c=>c.name==='previewArmEditor').length===applyCalls+1,'Apply rebuilds once with the chosen elbow value');
  assert(button('Save').disabled && bendApply().disabled && Number(width.value)===.07 && values.arms.elbowWidth===-.1,'Applying bend preserves pending width');
  elbow.value=-.15;elbow.dispatchEvent(new Event('input',{bubbles:true}));await settled();
  widthApply().click();await settled();
  assert(values.arms.elbowWidth===.07 && values.arms.bend===.2 && Number(elbow.value)===-.15 && button('Save').disabled,'Applying width preserves pending bend');
  assert(values.arms.bend===.2 && Number(elbow.value)===-.15,'Negative draft does not apply itself');
  bendApply().click();await settled();assert(values.arms.bend===-.15,'Apply accepts negative bend');
  elbow.value=.1;elbow.dispatchEvent(new Event('input',{bubbles:true}));await sleep(30);button('Cancel').click();await settled();
  assert(values.arms.bend===.08,'Cancel restores the previous elbow configuration');
  assert(values.arms.elbowWidth===0,'Cancel restores width');
  document.querySelector('[aria-label="Enable editing"]').click();await settled();
  const savedWidth=document.querySelector('[aria-label="Elbow width"]');savedWidth.value=.12;savedWidth.dispatchEvent(new Event('input',{bubbles:true}));await settled();
  widthApply().click();await settled();
  button('Save').click();await settled();button('Debug').click();await sleep(50);
  assert(saved.arms.elbowWidth===.12,'Save keeps width');
  assert(document.querySelector('.hotw-saved-wheel').textContent.includes('has a saved configuration'),'Save immediately updates Debug');
  assert(!calls.some(call=>call.name==='setHandEditorView'),'Editing and changing tabs never reposition the camera');
  button('Character').click();await settled();
  const skinCards=()=>[...document.querySelectorAll('.hotw-character-card')];
  assert(skinCards().length===7,'All seven character cards are present');
  assert(skinCards().filter(card=>card.querySelector('.hotw-character-author')?.textContent==='by taikoro3').length===6,'Each additional character has its own author credit');
  assert(skinCards().every(card=>card.querySelector('img').naturalWidth===256),'All model thumbnails load');
  skinCards().find(card=>card.getAttribute('aria-label')==='007 James Bond').click();await settled();
  assert(document.querySelector('.hotw-character-card[aria-pressed="true"]').textContent.includes('007 James Bond'),'Selected character is highlighted');
  const skinCalls=calls.filter(call=>call.name==='selectCharacter').length;
  button('Body').click();button('Character').click();await settled();
  assert(calls.filter(call=>call.name==='selectCharacter').length===skinCalls,'Changing tabs does not reload the character');
  skinCards().find(card=>card.getAttribute('aria-label')==='Original Driver').click();await settled();
  assert(document.querySelector('.hotw-character-card[aria-pressed="true"]').textContent.includes('Original Driver'),'Original driver can be restored');
  assert(errors.length===0,'No Vue errors: '+errors.join(' / '));
  app.unmount();await settled();assert(active===null,'Closing releases editor lease');assert(notifications.at(-1).name==='toastrClose','Closing the menu dismisses its notification');mount();await settled();button('Debug').click();
  const result='PASS: beta layout, disabled editing, progress/error notifications, deferred elbow Apply/retry/Cancel, support link, character cards/selection, wheel status, hand/sit grid and rotation, Save and editor lease; no Vue errors.';
  document.querySelector('#results').textContent=result;return result;
}catch(e){document.querySelector('#results').textContent='FAIL: '+e.stack;throw e}}
