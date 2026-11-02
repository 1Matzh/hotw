# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Sample the current wheel grip and both authored lever endpoints for posing."""
from pathlib import Path
import json, sys
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(value):
    if isinstance(value,dict):return lua.table_from({k:table(v)for k,v in value.items()})
    if isinstance(value,list):return lua.table_from([table(v)for v in value])
    return value
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text()))
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
rig=lua.eval("require('hotw/fullBodyRig')")
spec=rig.prepare((root/'mod/hotw/rigged/driver.dae').read_text())
meta=json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())
identity=table(np.eye(4).ravel().tolist())
phase=(meta['neutral']-1)/(meta['frames']-1)
def matrices(pose):return [[pose[i][n]for n in range(1,17)]for i in range(1,len(meta['bones'])+1)]
_,wheel=rig.pose(spec,phase,identity,None,None,0)
data={'schema':1,'bones':meta['bones'],'sides':[spec.sides[i]for i in range(1,56)],'poses':{'wheel':matrices(wheel)}}
for side in ('R','L'):
    state={'L':{},'R':{},'target':[-.30 if side=='R'else .30,.18,-.28],'up':[0,0,1],
           side:{'clip':'lever','duration':1,'time':.5,'posePhase':.5,'weight':1,'transition':1}}
    _,pose=rig.pose(spec,phase,identity,None,None,0,None,None,None,None,table(state))
    data['poses']['lever_'+side]=matrices(pose)
folder=root/'experiments/hand-pose-authoring';folder.mkdir(parents=True,exist_ok=True)
(folder/'reference-poses.json').write_text(json.dumps(data,separators=(',',':')),encoding='utf-8')
print('Prepared wheel and both authored lever reference poses using the current runtime rig.')
