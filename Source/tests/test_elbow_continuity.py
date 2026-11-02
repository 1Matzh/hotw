# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Regression for lowered Bolide body: continuous elbows and exact hand frames."""
from pathlib import Path
import json
import sys
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x) for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x) for x in v])
    return v
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text()))
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
ik=lua.eval("require('hotw/clipIK')");rig=lua.eval("require('hotw/fullBodyRig')")
settings=json.loads((root/'tests/fixtures/bolide_lowered_body.json').read_text())
xml,_=ik.build(table(settings));spec=rig.prepare(xml)
names={str(k):int(v) for k,v in spec.names.items()}
def matrix(v):return np.array([v[i] for i in range(1,17)]).reshape(4,4)
def phase(angle):
    fraction=(abs(angle)%360)/360*(1 if angle>=0 else -1)
    return max(.00001,min(.99999,49/99+fraction*(50/99 if fraction>=0 else 49/99)))
worst=0
cases=[]
for shift in ([0,0,0],settings['arms']['position'],[.02,.07,-.2]):
    body=np.eye(4);body[:3,3]=shift;cases.append(body)
tilted=cases[1].copy();a=np.radians(15)
tilted[:3,:3]=[[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]
cases.append(tilted)
for body in cases:
    shift=body[:3,3].tolist()
    wheel=np.linalg.inv(body);w=table(wheel.ravel().tolist())
    last={}
    for angle in np.arange(-359.5,360,.5):
        _,pose=rig.pose(spec,phase(float(angle)),w,None,None,float(angle),0)
        for side in ('L','R'):
            e=matrix(pose[names['DRIVER:RIG_ForeArm_'+side]])
            h=matrix(pose[names['DRIVER:RIG_HAND_'+side]])
            s=matrix(pose[names['DRIVER:RIG_Arm_'+side]])
            np.testing.assert_allclose(s[:3,3],matrix(spec.rest[names['DRIVER:RIG_Arm_'+side]])[:3,3],atol=1e-9)
            assert np.isfinite(e).all() and np.isfinite(h).all()
            if side in last:
                step=np.linalg.norm(e[:3,3]-last[side][:3,3]);worst=max(worst,step)
                assert step<.02,(shift,float(angle),side,'elbow jump in meters',step)
                # Bone orientation must also remain continuous, not just its pivot.
                cosine=(np.trace(e[:3,:3]@np.linalg.inv(last[side][:3,:3]))-1)/2
                degrees=np.degrees(np.arccos(np.clip(cosine,-1,1)))
                assert degrees<12,(shift,float(angle),side,'elbow rotation jump',degrees)
            last[side]=e
    # Fixed palms/fingers in world space even when the torso is displaced.
    ident=table(np.eye(4).ravel().tolist())
    for angle in (-270,-119,-92,0,68.5,168,270):
        _,moved=rig.pose(spec,phase(angle),w,None,None,angle,0)
        _,base=rig.pose(spec,phase(angle),ident,None,None,angle,0)
        for name,index in names.items():
            if 'HAND_' in name or 'RIG_HAND_' in name:
                np.testing.assert_allclose(body@matrix(moved[index]),matrix(base[index]),atol=2e-7)
    # Resolve the old reach-switch boundaries at finer steering increments.
    if np.array_equal(body,cases[1]):
        for center in (-292.5,-255,-119,-92,68.5,168):
            previous={}
            for angle in np.arange(center-.6,center+.6,.01):
                _,pose=rig.pose(spec,phase(float(angle)),w,None,None,float(angle),0)
                for side in ('L','R'):
                    e=matrix(pose[names['DRIVER:RIG_ForeArm_'+side]])[:3,3]
                    if side in previous:assert np.linalg.norm(e-previous[side])<.001,(center,float(angle),side,'fine elbow step')
                    previous[side]=e
print(f'PASS: Bolide elbow continuity with three body positions and a tilted body, fine reach boundaries, exact palms/fingers; worst 0.5-degree step {worst*1000:.2f} mm.')
