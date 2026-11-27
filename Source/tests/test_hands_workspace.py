# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Execute the actual Vue Save handlers: both retained targets persist together."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
main=(root/'mod/ui/ui-vue/mods/hotw/CalibrationMain.vue').read_text(encoding='utf-8')
lever=(root/'mod/ui/ui-vue/mods/hotw/LeverCalibration.vue').read_text(encoding='utf-8')
# Node checks all scripts, including syntax outside the extracted handlers.
for path in (root/'mod/ui/ui-vue/mods/hotw').glob('*.vue'):
    text=path.read_text(encoding='utf-8')
    if '<script setup>' in text:
        script=text.split('<script setup>',1)[1].split('</script>',1)[0]
        subprocess.run(['node','--input-type=module','--check'],input=script,text=True,check=True,capture_output=True)

parent_handlers=main[main.index('async function close(saveChanges)'):main.index('async function reset()')]
lever_close=lever[lever.index('async function close(save,'):lever.index('async function reset()')]
lever_active=lever[lever.index('async function setActive(active)'):lever.index('function startGrid(')]
code=r'''
const vm=require('vm'),assert=require('node:assert/strict');
const calls=[];let failWheel=false;
function ref(v){return {value:v}}
function context(){return {
 session:ref(1),tab:ref('hands'),handTarget:ref('wheel'),leverEditor:ref(null),
 disposed:false,locked:ref(false),busy:ref(false),actionBusy:ref(false),contactBusy:ref(false),finishingHands:ref(false),
 bendPending:ref(false),widthPending:ref(false),extensionPending:ref(false),pending:null,frameRequest:null,inflight:null,
 contactEditors:{},
 accept(){},notify(){},error(e){calls.push('error')},copy:x=>x,
 paintBusy:async()=>{},flush:async()=>{},dropPending(){},cancelAnimationFrame(){},check(data){if(data.success===false)throw Error('failed');return data},
 lua:async(name,id,save)=>{calls.push([name,id,save]);if(name==='closeHandEditor'&&save&&failWheel)return {success:false};return {success:true}},
 props:{},console,Promise
}}
async function scenario(target,fail){
 calls.length=0;failWheel=fail;
 const parent=context(),child=context();parent.handTarget.value=target;
 vm.createContext(parent);vm.createContext(child);
 vm.runInContext(PARENT,parent);vm.runInContext(LEVER,child);vm.runInContext(ACTIVE,child);
 child.session.value=2;
 parent.contactEditors.lever={editor:ref({get session(){return child.session.value},close:child.close})};
 await child.setActive(false);assert.equal(child.session.value,2,'Suspension discarded the lever session');
 assert.deepEqual(calls.shift(),['setLeverEditorActive',2,false]);
 await parent.finishEditing(true);
 const writes=calls.filter(x=>Array.isArray(x)&&x[0].startsWith('close'));
 assert.deepEqual(writes[0],['closeHandEditor',1,true]);
 if(fail){assert.equal(writes.length,1);assert.equal(parent.session.value,1);assert.equal(child.session.value,2)}
 else{assert.deepEqual(writes[1],['closeLeverEditor',2,true]);assert.equal(parent.session.value,null);assert.equal(child.session.value,null)}
 child.session.value=3;child.locked.value=true;await child.close(false,true);assert.equal(child.session.value,null,'Leaving Hands must discard a suspended editor even while the parent is busy');
}
(async()=>{await scenario('wheel',false);await scenario('lever',false);await scenario('lever',true)})().catch(e=>{console.error(e);process.exitCode=1});
'''
import json
code=code.replace('PARENT',json.dumps(parent_handlers)).replace('LEVER',json.dumps(lever_close)).replace('ACTIVE',json.dumps(lever_active))
subprocess.run(['node','-e',code],check=True)
assert "await item.editor.value.setActive(target===value)" in main
assert "await editor.close(save,true)" in main
print('PASS: Vue syntax, retained/suspended lever preview, Save from wheel or lever persists both, failed wheel save retains both sessions.')
