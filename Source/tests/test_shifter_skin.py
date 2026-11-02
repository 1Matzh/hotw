# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Skin actual glove vertices: forearm twist must not collapse the cuff."""
from pathlib import Path
import json,sys,xml.etree.ElementTree as ET
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(value):
    if isinstance(value,dict):return lua.table_from({k:table(v) for k,v in value.items()})
    if isinstance(value,list):return lua.table_from([table(v) for v in value])
    return value
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text(encoding='utf-8')))
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text(encoding='utf-8')
source=(root/'mod/hotw/rigged/driver.dae').read_text(encoding='utf-8')
lua.globals().source=source
lua.execute('''
function deepcopy(v)if type(v)~='table'then return v end;local r={};for k,x in pairs(v)do r[k]=deepcopy(x)end;return r end
package.loaded['hotw/calibrationFiles']={get=function()return {wheels={}}end}
rig=require('hotw/fullBodyRig');maths=require('hotw/clipIK').rigMath;spec=rig.prepare(source)
function skinPose(side,twist)
 local hand=spec.names['DRIVER:RIG_HAND_'..side]
 local state={L={},R={},target=maths.add(maths.pos(spec.rest[hand]),{side=='R'and -.03 or .03,-.04,-.2}),gripRotation={0,twist,0}}
 state[side]={clip='lever',duration=1,time=.5,weight=1,transition=1}
 local _,pose=rig.pose(spec,.5,{1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1},nil,nil,0,nil,nil,nil,nil,state)
 return pose
end
''')
xml=ET.fromstring(source);ns={'c':xml.tag.split('}')[0][1:]}
meta=json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())
geometry={g.attrib['id']:g for g in xml.findall('.//c:geometry',ns)}
skin=next(s for s in xml.findall('.//c:skin',ns) if 'gloves' in s.attrib['source'])
sources={s.attrib['id']:s for s in skin.findall('c:source',ns)}
def input_source(element,semantic):
    return sources[element.find(f'c:input[@semantic="{semantic}"]',ns).attrib['source'][1:]]
joint=skin.find('c:joints',ns)
names=input_source(joint,'JOINT').find('c:Name_array',ns).text.split()
bind=np.array(list(map(float,input_source(joint,'INV_BIND_MATRIX').find('c:float_array',ns).text.split()))).reshape(-1,4,4)
# The native shape exporter bakes the source root scale into inverse binds.
bind[:,:3,:]*=float(lua.globals().spec.scale)
weights=skin.find('c:vertex_weights',ns)
values=np.array(list(map(float,input_source(weights,'WEIGHT').find('c:float_array',ns).text.split())))
inputs=weights.findall('c:input',ns)
ji=int(weights.find('c:input[@semantic="JOINT"]',ns).attrib['offset'])
wi=int(weights.find('c:input[@semantic="WEIGHT"]',ns).attrib['offset'])
counts=list(map(int,weights.find('c:vcount',ns).text.split()))
pairs=np.array(list(map(int,weights.find('c:v',ns).text.split()))).reshape(-1,len(inputs))
influences=[];offset=0
for n in counts:
    influences.append([(int(j[ji]),float(values[j[wi]])) for j in pairs[offset:offset+n] if values[j[wi]]>1e-8]);offset+=n
mesh=geometry[skin.attrib['source'][1:]].find('c:mesh',ns)
vertices_id=mesh.find('c:vertices/c:input[@semantic="POSITION"]',ns).attrib['source'][1:]
positions=np.array(list(map(float,mesh.find(f'c:source[@id="{vertices_id}"]/c:float_array',ns).text.split()))).reshape(-1,3)
positions=np.column_stack([positions,np.ones(len(positions))])
worst=1.;samples=0
for side in ('L','R'):
    bone_ids={b['id'] for b in meta['bones'] if b['name'] in ('DRIVER:RIG_ForeArm_'+side,'DRIVER:RIG_ForeArm_END_'+side)}
    indices=[i for i,p in enumerate(influences) if p and all(names[j] in bone_ids for j,w in p)]
    assert len(indices)>20,'Missing actual cuff skin samples'
    for twist in (-178,-120,-88,0,88,120,178):
        raw=lua.globals().skinPose(side,twist)
        pose=np.array([list(raw[i+1].values()) for i in range(len(meta['bones']))]).reshape(-1,4,4)
        deform=np.array([pose[next(i for i,b in enumerate(meta['bones']) if b['id']==name)]@bind[j] for j,name in enumerate(names)])
        points=[]
        for i in indices:
            transform=sum(w*deform[j] for j,w in influences[i])
            singular=np.linalg.svd(transform[:3,:3],compute_uv=False)
            worst=min(worst,float(min(singular)))
            assert min(singular)>.995,f'{side} {twist}: cuff lost volume under skinning: {singular}'
            points.append((transform@positions[i])[:3]);samples+=1
        # Distances between cuff vertices remain almost rigid through the
        # actual weighted translations too, not merely orthogonal bone axes.
        ref=positions[indices,:3];points=np.array(points)
        before=np.linalg.norm(ref[:,None]-ref[None,:],axis=2)
        after=np.linalg.norm(points[:,None]-points[None,:],axis=2)
        meaningful=before>.015
        ratio=after[meaningful]/before[meaningful]
        assert min(ratio)>.97 and max(ratio)<1.06,f'{side} {twist}: cuff folded or stretched: {min(ratio)}, {max(ratio)}'
print(f'PASS: {samples} actual cuff vertices across both hands and seven twist poses; smallest skin scale {worst:.6f}')
