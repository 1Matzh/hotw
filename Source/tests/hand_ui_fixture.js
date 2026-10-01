const sleep=ms=>new Promise(r=>setTimeout(r,ms)),clone=x=>JSON.parse(JSON.stringify(x));
const zero=()=>({L:{position:[0,0,0],rotation:[0,0,0]},R:{position:[0,0,0],rotation:[0,0,0]},arms:{position:[0,0,0],rotation:[0,0,0],natural:true,bend:.08}});
let saved=zero(),values=zero(),configured=false,bundled=false,wheelKey='pickup_steeringwheel',lease=0,active=null,calls=[],app;
const errors=[];window.addEventListener('unhandledrejection',e=>errors.push(String(e.reason)));window.addEventListener('error',e=>errors.push(e.message));
const state=()=>({available:true,key:wheelKey,values:clone(values),hasSavedConfiguration:configured,hasDefaultConfiguration:bundled,origin:configured?'Saved':'Default'});
function useBridge(){return {api:{engineLua(code,callback){const name=code.match(/extensions.hotw.(\w+)/)[1],raw=code.match(/jsonDecode\(\[=\[([\s\S]*?)\]=\]\)/)[1],args=JSON.parse(raw);calls.push({name,args});setTimeout(()=>{let result;switch(name){
case 'copySupportLink':result={success:true,url:'https://buymeacoffee.com/1matzh',message:'Link copied! Paste it into your browser to support the project.'};break;
case 'getInterfaceSettings':result={visibility:{hands:true,arms:true},debug:{enabled:false,values:true,targets:true,skeleton:true,wheel:false}};break;
case 'applyInterfaceSettings':result={success:true};break;
case 'setHandEditorView':result={success:args[0]===active};break;
case 'openHandEditor':active=++lease;values=clone(saved);result={...state(),session:active};break;
case 'getWheelSettings':result=state();break;
case 'previewHandEditor':case 'previewArmEditor':if(args[0]!==active)result={success:false,message:'Expired'};else {values=clone(args[1]);result=state()}break;
case 'resetHandEditor':values=zero();result=state();break;
case 'resetArmEditor':values.arms=zero().arms;result=state();break;
case 'closeHandEditor':if(args[0]===active){if(args[1]){saved=clone(values);configured=true}else values=clone(saved);active=null}result=state();break;
default:result={success:false,message:'Unknown fixture call '+name};
}callback?.(result)},name==='previewHandEditor'?180:30)}}}}
function mount(){app=Vue.createApp(Component);app.config.errorHandler=e=>errors.push(String(e));app.mount('#host')}
function button(text){return [...document.querySelectorAll('#host button')].find(b=>b.textContent.trim()===text)}
function assert(ok,text){if(!ok)throw Error(text)}
async function settled(){await sleep(850)}
function pointer(type,x,y){document.querySelector('.hotw-grid').dispatchEvent(new PointerEvent(type,{pointerId:1,clientX:x,clientY:y,button:0,buttons:type==='pointerup'?0:1,bubbles:true}))}
async function runTests(){try{
  await settled();
  const support=document.querySelector('.hotw-copy-link'),image=document.querySelector('.hotw-coffee-logo');
  assert(image.complete && image.naturalWidth===512,'Packaged coffee logo loads');
  assert(document.querySelector('.hotw-support-url').textContent==='https://buymeacoffee.com/1matzh','Support URL is visible beside the logo');
  assert(document.querySelector('.hotw-support-hint').textContent.includes('does not allow this link to open automatically'),'Explain the automatic-opening restriction');
  support.click();await sleep(100);
  assert(calls.filter(c=>c.name==='copySupportLink').length===1,'Support calls the native clipboard endpoint');
  assert(document.querySelector('.hotw-support-result').textContent.includes('Link copied!'),'Support shows confirmed copy feedback');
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
  const edit=document.querySelector('[aria-label="Enable editing"]');edit.checked=true;edit.dispatchEvent(new Event('change',{bubbles:true}));await settled();
  const grid=document.querySelector('.hotw-grid');grid.setPointerCapture=()=>{};grid.focus();await sleep(50);const r=grid.getBoundingClientRect();
  pointer('pointerdown',r.left+r.width*.5,r.top+r.height*.5);
  for(let i=0;i<25;i++)pointer('pointermove',r.left+r.width*(.5+i*.01),r.top+r.height*(.5-i*.008));
  pointer('pointerup',r.left+r.width*.74,r.top+r.height*.308);await settled();
  assert(values.L.position[0]<-.1 && values.L.position[2]>.08,'Diagonal drag directions must match the driver view');
  assert(calls.filter(c=>c.name==='previewHandEditor').length<=2,'Mouse events must be frame-coalesced');
  assert(!configured,'Unsaved preview must not claim saved configuration');
  const slider=document.querySelector('.hotw-slider');slider.value=.08;slider.dispatchEvent(new Event('input',{bubbles:true}));slider.dispatchEvent(new Event('change',{bubbles:true}));await settled();
  assert(Math.abs(values.L.position[1]+.08)<.001,'Depth direction');
  async function select(label,value){const element=document.querySelector('[aria-label="'+label+'"]');element.value=value;element.dispatchEvent(new Event('change',{bubbles:true}));await settled()}
  const rotationViews={front:{axes:[2,0,1],directions:[-1,-1,-1]},side:{axes:[2,1,0],directions:[-1,-1,-1]},top:{axes:[1,0,2],directions:[1,-1,1]}};
  for(const scope of ['L','R','arms']){
    if(scope==='arms'){button('Arms').click();await sleep(50);await select('Arm edit mode','rotation')}
    else{await select('Editing hand',scope);await select('Edit mode','rotation')}
    for(const [view,mapping] of Object.entries(rotationViews)){
      await select(scope==='arms'?'Arm adjustment view':'Adjustment view',view);
      assert(calls.filter(c=>c.name==='setHandEditorView').at(-1).args[1]===view,'View must position the corresponding camera');
      for(const [key,component,direction] of [['ArrowRight',0,1],['ArrowLeft',0,-1],['ArrowUp',1,1],['ArrowDown',1,-1]]){
        const before=[...values[scope].rotation];
        document.querySelector('.hotw-grid').dispatchEvent(new KeyboardEvent('keydown',{key,bubbles:true}));await settled();
        const expected=[...before];expected[mapping.axes[component]]+=2*direction*mapping.directions[component];
        assert(values[scope].rotation.every((n,i)=>Math.abs(n-expected[i])<1e-8),scope+' '+view+' '+key+' rotation direction');
      }
      const twist=document.querySelector('.hotw-slider');twist.value=10;twist.dispatchEvent(new Event('input',{bubbles:true}));await settled();
      assert(values[scope].rotation[mapping.axes[2]]===10*mapping.directions[2],'Twist sign stays unchanged');
    }
  }
  button('Save').click();await settled();button('Debug').click();await sleep(50);
  assert(document.querySelector('.hotw-saved-wheel').textContent.includes('has a saved configuration'),'Save immediately updates Debug');
  assert(errors.length===0,'No Vue errors: '+errors.join(' / '));
  app.unmount();await settled();assert(active===null,'Closing releases editor lease');mount();await settled();button('Debug').click();
  const result='PASS: support image/link, bundled/personal/absent Debug status, grid/depth preview, rotation arrows and twist for both hands/arms in all three views, camera selection, Save and editor lease; no Vue errors.';
  document.querySelector('#results').textContent=result;return result;
}catch(e){document.querySelector('#results').textContent='FAIL: '+e.stack;throw e}}
