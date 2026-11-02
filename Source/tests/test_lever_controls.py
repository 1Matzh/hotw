# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Real Vue handlers retain twist through +/-90 and use anatomical grip axes."""
from pathlib import Path
import subprocess,json,sys
root=Path(__file__).resolve().parents[1]
vue=(root/'mod/ui/ui-vue/mods/hotw/LeverCalibration.vue').read_text(encoding='utf-8')
code='''
const computed=f=>({get value(){return f()}}),draft={value:{lever:{position:[0,0,0],rotation:[14,-30,27],gripRotation:[0,0,0]}}};
const pedal={value:'lever'},mode={value:'rotation'},step={value:2},session={value:1},busy={value:false},locked={value:false},disposed=false;
let gesture=null;function schedule(){};const clamp=(v,m)=>Math.max(-m,Math.min(m,v));
'''
for line in vue.splitlines():
    if line.startswith(('const vector=computed(','const axes=computed(','const directions=computed(','const extent=computed(','function setVector(','function keyDown(','function depthInput(','function moveGrid(')):
        code+=line+'\n'
code+='''
const results=[];
for(const angle of [-180,-179,-120,-92,-90,-88,-60,0,60,88,90,92,120,179,180]){
 depthInput({target:{value:angle}});if(vector.value[1]!==-angle)throw Error('Twist folded at '+angle);
 if(vector.value[0]!==0||vector.value[2]!==0)throw Error('Twist changed other controls');
 results.push([...vector.value]);
}
draft.value.lever.gripRotation=[0,0,0];
for(const key of ['ArrowUp','ArrowDown','ArrowLeft','ArrowRight']){
 draft.value.lever.gripRotation=[0,0,0];keyDown({key,preventDefault(){},stopPropagation(){}});
 results.push([...vector.value]);
}
if(JSON.stringify(draft.value.lever.rotation)!=='[14,-30,27]')throw Error('Legacy saved base changed');
process.stdout.write(JSON.stringify(results));
'''
node='C:/Users/mathe/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe'
result=json.loads(subprocess.run([node,'-'],input=code,text=True,capture_output=True,check=True).stdout)
assert result[-4:]==[[2,0,0],[-2,0,0],[0,0,2],[0,0,-2]]
print('PASS: actual Vue rotation keys and full +/-180 twist, no Euler folds or legacy calibration changes')
