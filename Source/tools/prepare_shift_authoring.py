# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Sample the shipping HOTW rig/lever IK for an offline Blender authoring scene."""
from pathlib import Path
import json,sys,xml.etree.ElementTree as ET
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(value):
    if isinstance(value,dict):return lua.table_from({k:table(v)for k,v in value.items()})
    if isinstance(value,list):return lua.table_from([table(v)for v in value])
    return value
lua.globals().readFile=lambda p:(ROOT/'mod'/p.lstrip('/')).read_text()
lua.globals().jsonReadFile=lambda p:table(json.loads((ROOT/'mod'/p.lstrip('/')).read_text()))
lua.execute("package.path=.....'/?.lua;'..package.path",str(ROOT/'mod/lua/common').replace('\\','/'))
lua.execute("package.loaded['hotw/calibrationFiles']={get=function()return {wheels={}}end}")
rig=lua.eval("require('hotw/fullBodyRig')")
spec=rig.prepare((ROOT/'mod/hotw/rigged/driver.dae').read_text())
meta=json.loads((ROOT/'mod/hotw/rigged/skeleton.json').read_text())
identity=table(np.eye(4).ravel().tolist())
phase=(meta['neutral']-1)/(meta['frames']-1)
def matrices(values):return [[values[i][n]for n in range(1,17)]for i in range(1,len(meta['bones'])+1)]
_,wheel=rig.pose(spec,phase,identity,None,None,0)
data={'schema':1,'bones':meta['bones'],'sides':[spec.sides[i]for i in range(1,len(meta['bones'])+1)],'scale':spec.scale,'bind':matrices(spec.bind),'wheel':matrices(wheel),'lever':{}}
for side in ('R','L'):
    point=[-.30 if side=='R'else .30,.18,-.28]
    state=table({'L':{},'R':{},'target':point,'up':[0,0,1],'gripRotation':[0,0,0],
        side:{'clip':'lever','duration':1,'time':.5,'posePhase':.5,'weight':1}})
    _,pose=rig.pose(spec,phase,identity,None,None,0,None,None,None,None,state)
    data['lever'][side]={'point':point,'pose':matrices(pose)}

# Verify whether every runtime mesh uses the same skeletal bind reference.
Q=lambda n:'{http://www.collada.org/2005/11/COLLADASchema}'+n
doc=ET.parse(ROOT/'mod/hotw/rigged/fullbody.dae')
ids={node.get('id'):node for node in doc.iter()if node.get('id')}
by_id={b['id']:i for i,b in enumerate(meta['bones'])}
maximum=0
for skin in doc.iter(Q('skin')):
    joints=skin.find(Q('joints'))
    names=ids[joints.find(Q('input')+'[@semantic="JOINT"]').get('source')[1:]].find(Q('Name_array')).text.split()
    inverse=np.fromstring(ids[joints.find(Q('input')+'[@semantic="INV_BIND_MATRIX"]').get('source')[1:]].find(Q('float_array')).text,sep=' ').reshape(-1,4,4)
    inverse[:,:3,:]*=spec.scale
    for name,value in zip(names,inverse):
        maximum=max(maximum,float(np.max(abs(np.asarray(data['bind'][by_id[name]]).reshape(4,4)@value-np.eye(4)))))
data['commonBindDeviation']=maximum
folder=ROOT/'experiments/shift-authoring';folder.mkdir(parents=True,exist_ok=True)
(folder/'poses.json').write_text(json.dumps(data,indent=2))
print(json.dumps({'bindDeviation':maximum,'bones':len(meta['bones']),'scale':spec.scale,'output':str(folder/'poses.json')}))
for i,b in enumerate(meta['bones']):
    if any(part in b['name']for part in ('RIG_Arm','RIG_ForeArm','RIG_HAND')):
        print(b['name'],b['parent'],np.asarray(data['bind'][i]).reshape(4,4)[:3,3].round(3).tolist(),np.asarray(data['wheel'][i]).reshape(4,4)[:3,3].round(3).tolist())
