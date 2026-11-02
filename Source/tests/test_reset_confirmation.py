# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Actual reset handlers: no mutations before confirmation, cancellation and stale owners."""
from pathlib import Path
import json,subprocess
root=Path(__file__).resolve().parents[1]
ui=root/'mod/ui/ui-vue/mods/hotw'
def function(source,name):
    start=source.index('function '+name+'(')
    if source[max(0,start-6):start]=='async ':start-=6
    opening=source.index('{',start);depth=0
    for index in range(opening,len(source)):
        depth+=(source[index]=='{')-(source[index]=='}')
        if depth==0:return source[start:index+1]
sources={name:(ui/(name+'.vue')).read_text()for name in ('CalibrationMain','FeetCalibration','LeverCalibration','CharacterPanel','CharacterColors')}
functions={name:{key:function(source,key)for key in ('reset','notify')if 'function '+key+'('in source}for name,source in sources.items()}
functions['CalibrationMain']['confirmReset']=function(sources['CalibrationMain'],'confirmReset')
code=r'''
const vm=require('vm'),assert=require('node:assert/strict');
const ref=value=>({value});
function context(){
 const prompts=[],calls=[],toasts=[];
 const c={ref,console,Promise,disposed:false,confirming:ref(false),confirmation:null,locked:ref(false),session:ref(7),tab:ref('arms'),pedal:ref('clutch'),
  actionBusy:ref(false),busy:ref(false),working:ref(false),props:{character:'ada'},pending:{draft:true},frameRequest:1,inflight:null,
  bendPending:ref(false),widthPending:ref(false),previewError:null,
  draft:ref({skin:{strength:1}}),groups:[{id:'skin',label:'Skin & hair'}],base:()=>({strength:0}),
  openConfirmation(...args){let resolve;const promise=new Promise(r=>resolve=r);promise.close=resolve;prompts.push({args,resolve});return promise},
  confirmCancelButtons:options=>[{value:false,extras:{default:true}},{value:true,extras:{destructive:options.destructive}}],
  error:e=>{throw e},notify(){},dropPending(){c.pending=null},paintBusy:async()=>{},cancelAnimationFrame(){},
  check:x=>x,accept(){},apply:async group=>calls.push(['applyColor',group]),
  lua:async(...args)=>{calls.push(args);return {success:true}},events:{emit:(...x)=>toasts.push(x)}
 };
 vm.createContext(c);vm.runInContext(FUNCTIONS.CalibrationMain.confirmReset,c);
 return {c,prompts,calls,toasts};
}
async function tick(){for(let i=0;i<5;i++)await Promise.resolve()}
(async()=>{
 for(const name of ['CalibrationMain','FeetCalibration','LeverCalibration','CharacterColors']){
  for(const decision of [false,true]){
   const {c,prompts,calls}=context();c.props.confirmReset=c.confirmReset;
   vm.runInContext(FUNCTIONS[name].reset,c);
   const original=c.pending;const run=c.reset('skin');await tick();
   assert.equal(prompts.length,1);assert.equal(c.confirming.value,true);
   assert.equal(c.pending,original,'Reset dropped pending edits before approval');assert.equal(calls.length,0,'Reset ran before approval');
   assert.equal(await c.confirmReset('another target'),false,'Duplicate confirmation opened');
   assert.equal(prompts[0].args[2][0].value,false,'Cancel is not the first choice');
   prompts[0].resolve(decision);await run;
   assert.equal(c.confirming.value,false);assert.equal(calls.length,decision?1:0,name+' ignored confirmation');
   if(!decision){assert.equal(c.pending,original);assert.equal(c.draft.value.skin.strength,1)}
  }
  const {c,prompts,calls}=context();c.props.confirmReset=c.confirmReset;vm.runInContext(FUNCTIONS[name].reset,c);
  const run=c.reset('skin');await tick();c.session.value=99;c.props.character='senna';prompts[0].resolve(true);await run;
  assert.equal(calls.length,0,'Stale confirmation reset a different editor/character');
 }
 for(const name of Object.keys(FUNCTIONS)){
  const {c,toasts}=context();vm.runInContext(FUNCTIONS[name].notify,c);
  for(const [type,title]of [['success','Success'],['warning','Warning'],['info','Status'],['error','Error']]){
   c.notify('test',type);const event=toasts.at(-1);assert.equal(event[0],'toastrMsg');assert.equal(event[1].type,type);assert.equal(event[1].title,'Hands on the Wheel: '+title);
  }
 }
})().catch(e=>{console.error(e);process.exitCode=1});
'''.replace('FUNCTIONS',json.dumps(functions))
subprocess.run(['node'],input=code,text=True,check=True)
assert 'hotw-edit-warning'not in sources['CalibrationMain']
assert 'editWarning'not in sources['CalibrationMain']
assert 'if(!confirming.value&&editing.value' in sources['CalibrationMain'],'Native modal clicks are blocked by outside guard'
print('PASS: confirmation before every reset, cancellation keeps edits, stale owner checks, native toast types/titles, notification-only edit warning.')
