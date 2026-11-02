# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Edited paddle poses retain Blender shape, live steering and exact wrists."""
from pathlib import Path
import hashlib, json, sys
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
candidate=json.loads((root/'experiments/paddle-authoring/export-candidate.json').read_text())
assert candidate==json.loads((root/'mod/hotw/rigged/shifts.json').read_text()), 'Runtime asset differs from the validated Blender export'
def table(value):
    if isinstance(value,dict):return lua.table_from({k:table(v)for k,v in value.items()})
    if isinstance(value,list):return lua.table_from([table(v)for v in value])
    return value

def read_json(path):
    if path=='/hotw/rigged/shifts.json':return table(candidate)
    return table(json.loads((root/'mod'/path.lstrip('/')).read_text()))
lua.globals().jsonReadFile=read_json
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
rig=lua.eval("require('hotw/fullBodyRig')")
m=lua.eval("require('hotw/clipIK').rigMath")
source=(root/'mod/hotw/rigged/driver.dae').read_text()
spec=rig.prepare(source);identity=table(np.eye(4).ravel().tolist())
def matrix(value):return np.array([value[n]for n in range(1,17)]).reshape(4,4)
def pose(phase,state=None,wheel=identity,spec=spec):
    return rig.pose(spec,float(phase),wheel,None,None,0,None,None,None,None,table(state)if state else None)[1]
def state(side,kind,phase):return {'L':{},'R':{},side:{'clip':kind,'duration':.24,'time':float(phase)*.24}}
expected=json.loads((root/'experiments/paddle-authoring/export-poses.json').read_text())
report=json.loads((root/'experiments/paddle-authoring/export-report.json').read_text())
actual_hash=hashlib.sha256((root/'animations/HOTW_Paddle_Shift/HOTW_Paddle_Shift_Both_Hands.blend').read_bytes()).hexdigest()
assert report['sourceHash']==actual_hash
maximum=0
for side,kind in (('R','up'),('L','down')):
    clip=candidate['clips'][kind]
    assert len(clip['joints'])==15 and clip['envelope']=='baked' and clip['sourceHash']==actual_hash
    for sample,reference in enumerate(expected['clips'][side]):
        phase=sample/(clip['frames']-1)
        result=pose(49/99,state(side,kind,phase))
        for i in range(1,56):
            error=np.max(abs(matrix(result[i])-np.array(reference[i-1]).reshape(4,4)))
            maximum=max(maximum,error)
            assert error<.00005,(side,sample,i,error)

# Deltas must stay in each phalanx's local frame while the wheel turns,
# including different hand sizes, inclined wheels and concurrent shifts.
samples=0
for sizes in ({'body':1,'hands':1,'feet':1},{'body':.8,'hands':1.13,'feet':1},{'body':1.2,'hands':.7,'feet':1}):
    sized=rig.prepare(source,None,table(sizes))
    workspace=rig.workspace()
    wheel=table([.98006658,-.19866933,0,.1,.19866933,.98006658,0,-.03,0,0,1,.02,0,0,0,1])
    for steering in (0,.25,49/99,.75,1):
        base=pose(steering,wheel=wheel,spec=sized)
        for phase in (0,.1,.3,.5,.8,1):
            simultaneous={'L':{'clip':'down','time':phase*.24,'duration':.24},'R':{'clip':'up','time':phase*.24,'duration':.24}}
            _,both=rig.pose(sized,steering,wheel,None,None,0,None,None,None,workspace,table(simultaneous))
            for side,kind in (('R','up'),('L','down')):
                result=pose(steering,state(side,kind,phase),wheel,sized)
                for i,bone in enumerate(sized.nodes.values(),1):
                    name=bone.name;parent=bone.parent
                    if sized.sides[i]!=side or name=='DRIVER:RIG_HAND_'+side:
                        np.testing.assert_allclose(matrix(result[i]),matrix(base[i]),atol=1e-7)
                    if name in candidate['clips'][kind]['joints']:
                        track=table([candidate['clips'][kind]['joints'][name]])
                        delta=matrix(m.sample(track,1,candidate['clips'][kind]['frames'],phase))
                        local=np.linalg.inv(matrix(base[parent]))@matrix(base[i])
                        actual=np.linalg.inv(matrix(result[parent]))@matrix(result[i])
                        np.testing.assert_allclose(actual,local@delta,atol=1e-7)
                        np.testing.assert_allclose(matrix(both[i]),matrix(result[i]),atol=1e-7)
                    if phase in (0,1):np.testing.assert_allclose(matrix(result[i]),matrix(base[i]),atol=1e-7)
                samples+=1
print(f'PASS: 122 Blender/game poses (max error {maximum:.8f}); {samples} turning/sized/simultaneous paddle cases, exact wrists and unchanged other limbs.')
