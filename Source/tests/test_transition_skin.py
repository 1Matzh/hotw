# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Compare runtime skin against Blender in the hand's own coordinate frame."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x)for x in v])
    return v
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text()))
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.globals().source=(root/'mod/hotw/rigged/driver.dae').read_text()
lua.execute('''
package.loaded['hotw/calibrationFiles']={get=function()return{wheels={}}end}
local rig=require('hotw/fullBodyRig');spec=rig.prepare(source)
function poseAt(side,p,twist,limited)
 local state={L={},R={},target={side=='R'and-.3 or .3,.18,-.28},up={0,0,1},gripRotation={0,twist or 0,0}}
 state[side]={clip='lever',transition=p,weight=p,duration=1,time=.5}
 local _,pose=rig.pose(spec,(spec.neutral-1)/(spec.frames-1),{1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1},nil,nil,0,nil,nil,nil,nil,state,nil,nil,limited)
 return pose
end
''')
reference=json.loads((root/'experiments/shift-skin/blender.json').read_text())
assert reference['sourceHash']==hashlib.sha256((root.parent/'Animation/HOTW_Shift_Transition/HOTW_Shift_Transition_Both_Hands.blend').read_bytes()).hexdigest(),'Refresh the Blender reference after editing the animation'
indices={n:i for i,n in enumerate(reference['names'])}
inverse_bind=np.linalg.inv(np.array(reference['bind']).reshape(-1,4,4))
report={};worst_scale=1
for side,data in reference['sides'].items():
    vertices=np.column_stack((np.array(data['vertices']),np.ones(len(data['vertices']))))
    weights=np.zeros((len(vertices),len(indices)))
    for row,groups in enumerate(data['weights']):
        for name,weight in groups:weights[row,indices[name]]=weight
    h=indices['DRIVER:RIG_HAND_'+side]
    hand_names=[name for name in indices if name.startswith('DRIVER:HAND_'+side+'_')or name.startswith('DRIVER:HAND_')and name[-1]in('456'if side=='R'else'123')and'_Thumb'not in name]
    hand_bones=[h,*[indices[name]for name in hand_names]]
    pure=weights[:,hand_bones].sum(axis=1)>.999
    def skin(pose):
        deform=pose@inverse_bind
        points=np.einsum('vb,bij,vj->vi',weights,deform,vertices)
        return (np.linalg.inv(pose[h])@points.T).T[:,:3]
    report[side]={}
    for phase,frame in data['poses'].items():
        expected=np.array(frame['points']);authored=np.array(frame['bones']).reshape(-1,4,4)
        assert np.max(np.linalg.norm(skin(authored)-expected,axis=1))<.00001,'Reference skin differs from Blender'
        raw=lua.globals().poseAt(side,float(phase),0)
        pose=np.array([[raw[i+1][j+1]for j in range(16)]for i in range(len(indices))]).reshape(-1,4,4)
        actual=skin(pose);error=np.linalg.norm(actual-expected,axis=1)
        assert error[pure].max()<.0001,'Authored fingers changed under skinning'
        assert error.max()<.01,'Transition distorted the wrist/palm by more than 1 cm'
        palm=(weights[:,hand_bones].sum(axis=1)>.1)&(np.linalg.norm(expected,axis=1)<.1)
        report[side][phase]={'max_mm':float(error.max()*1000),'palm_max_mm':float(error[palm].max()*1000),'pure_hand_max_mm':float(error[pure].max()*1000),'pure_hand_rms_mm':float(np.sqrt(np.mean(error[pure]**2))*1000)}
        if .1<=float(phase)<=.9:
            for twist in (-170,-90,-80,0,80,90,170):
                for limited in (False,True):
                    raw=lua.globals().poseAt(side,float(phase),twist,limited)
                    rotated=np.array([[raw[i+1][j+1]for j in range(16)]for i in range(len(indices))]).reshape(-1,4,4)
                    deform=np.einsum('vb,bij->vij',weights,rotated@inverse_bind)
                    assert np.max(np.linalg.norm(skin(rotated)[pure]-expected[pure],axis=1))<.0001,'Saved twist changed the authored finger shape'
                    scale=float(np.linalg.svd(deform[:,:3,:3],compute_uv=False).min())
                    worst_scale=min(worst_scale,scale)
                    assert scale>.7,f'{side} {phase} {twist} limit={limited}: transition collapsed the glove: {scale}'
print('PASS: Blender/runtime glove skin agrees through both transitions; maximum difference %.2f mm, minimum skin scale %.4f.'%(max(v['max_mm']for side in report.values()for v in side.values()),worst_scale))
(root/'experiments/shift-skin/comparison.json').write_text(json.dumps(report,indent=2))
