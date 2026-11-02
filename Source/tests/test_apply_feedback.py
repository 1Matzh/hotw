# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Execute size/posture Apply handlers and check saved/preview/error feedback."""
from pathlib import Path
import json
import subprocess

root = Path(__file__).resolve().parents[1]
scale = (root/'mod/ui/ui-vue/mods/hotw/ScaleControl.vue').read_text(encoding='utf8')
main = (root/'mod/ui/ui-vue/mods/hotw/CalibrationMain.vue').read_text(encoding='utf8')
handlers = scale[scale.index('function accept('):scale.index('async function refresh(')]
handlers += scale[scale.index('async function apply('):scale.index('watch(()=>props.active')]
posture = main[main.index('async function applyPosture('):main.index('function armOptionChanged(')]
code = r'''
const vm=require('node:vm'),assert=require('node:assert/strict');
const ref=value=>({value});
async function size(scope,fail=false){
 const events=[];const names={body:'Body size',hands:'Hand size',feet:'Foot size'};
 const c={props:{scope,disabled:false},disposed:false,busy:ref(false),pending:ref(true),
  draft:ref(120),saved:ref(100),state:ref({key:'vehicle|wheel'}),title:ref(names[scope]),
  emit:(...a)=>events.push(a),events:{emit:(...a)=>events.push(a)},
  lua:async(name,s,v,key)=>{assert.equal(name,'applySizeSettings');assert.equal(s,scope);assert.equal(v,1.2);assert.equal(key,'vehicle|wheel');return fail?{success:false,message:'Write failed'}:{success:true,available:true,handsAvailable:true,key,values:{body:1.2,hands:1.2,feet:1.2}}}};
 vm.createContext(c);vm.runInContext(SCALE,c);await c.apply();
 const notices=events.filter(x=>x[0]==='toastrMsg').map(x=>x[1]);
 assert.equal(notices.length,1);assert.equal(notices[0].type,fail?'error':'success');
 assert.equal(notices[0].title,'Hands on the Wheel: '+(fail?'Error':'Success'));
 assert.equal(notices[0].msg,fail?'Write failed':names[scope]+' applied.');
 assert.equal(c.busy.value,false);assert.deepEqual(events.at(-1),['busy',false]);
 if(!fail)assert.equal(c.saved.value,120);
}
async function posture(editing,fail=false){
 const notices=[];const c={disposed:false,locked:ref(false),actionBusy:ref(false),
  session:ref(editing?1:null),state:ref({key:'wheel',vehicleKey:'vehicle',vehicleId:2}),
  widthPending:ref(true),bendPending:ref(true),flush:async()=>{},
  paintBusy:()=>{throw Error('Apply must not insert a loading delay')},
  lua:async(name,owner,field,value)=>{assert.equal(name,'applyBodyPosture');assert.equal(owner,'wheel|vehicle|2');return {success:!fail}},
  check:d=>{if(!d.success)throw Error('Write failed');return d},accept:()=>{},
  notify:(...args)=>notices.push(args),error:()=>notices.push(['error','error']),refresh:async()=>{}};
 vm.createContext(c);vm.runInContext(POSTURE,c);await c.applyPosture('elbowWidth',.1);
 assert.equal(c.actionBusy.value,false);assert.equal(notices.length,1);
 assert.equal(notices[0][1],fail?'error':editing?'info':'success');
}
(async()=>{for(const scope of ['body','hands','feet']){await size(scope);await size(scope,true)}
for(const editing of [false,true]){await posture(editing);await posture(editing,true)}})().catch(e=>{console.error(e);process.exitCode=1});
'''
subprocess.run(['node','-e',code.replace('SCALE',json.dumps(handlers)).replace('POSTURE',json.dumps(posture))],check=True)
print('PASS: size success/error notices for body/hands/feet; posture saved vs editing status; no loading delay; Apply unlocks after errors.')
