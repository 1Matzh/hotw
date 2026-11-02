# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Real rig sizes: anchor invariance, scaled joints/binds and file ownership."""
from pathlib import Path
import json,sys,xml.etree.ElementTree as E
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(x):
    if isinstance(x,dict):return lua.table_from({k:table(v)for k,v in x.items()})
    if isinstance(x,list):return lua.table_from([table(v)for v in x])
    return x
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text()))
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
lua.execute("function deepcopy(x)if type(x)~='table'then return x end;local t={}for k,v in pairs(x)do t[k]=deepcopy(v)end;return t end")
source=(root/'mod/hotw/rigged/driver.dae').read_text()
lua.globals().source=source
lua.execute('''
rig=require('hotw/fullBodyRig');m=require('hotw/clipIK').rigMath
base=rig.prepare(source);identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
function near(a,b)assert(math.abs(a-b)<1e-6,tostring(a)..' != '..tostring(b))end
function vector(a,b)for i=1,3 do near(a[i],b[i])end end
local reusable=rig.prepare(source)
for _,s in ipairs({{body=.5,hands=.5,feet=.5},{body=1.5,hands=1.5,feet=1.5},{body=1.15,hands=.9,feet=1.2},{body=1,hands=1,feet=1}})do
 local spec=rig.prepare(source,nil,s)
 rig.resize(reusable,s)
 for i=1,55 do for n=1,16 do near(reusable.rest[i][n],spec.rest[i][n]);near(reusable.bind[i][n],spec.bind[i][n])end end
 for _,side in ipairs({'L','R'})do vector(reusable.feet[side].position,spec.feet[side].position)end
 vector(m.pos(spec.rest[1]),m.pos(base.rest[1]))
 for _,side in ipairs({'L','R'})do
  local hand=spec.names['DRIVER:RIG_HAND_'..side]
  local middle=spec.names['DRIVER:HAND_Middle'..(side=='L'and'1'or'4')]
  near(m.length(m.sub(m.pos(spec.rest[middle]),m.pos(spec.rest[hand]))),m.length(m.sub(m.pos(base.rest[middle]),m.pos(base.rest[hand])))*s.hands)
  near(m.length(spec.feet[side].position),m.length(base.feet[side].position)*s.feet)
 end
 for _,phase in ipairs({0,.25,.5,.75,1})do
  local wheel=m.matrix(m.axisAngle({0,0,1},.18),{.05,-.06,.04})
  local _,old=rig.pose(base,phase,wheel,nil,nil,0)
  local pads={L={position={.18,-.5,-.4},normal={0,1,0},forward={0,0,1}},R={position={-.15,-.5,-.4},normal={0,1,0},forward={0,0,1}}}
  local locals,pose=rig.pose(spec,phase,wheel,nil,nil,0,0,pads)
  for _,a in ipairs(locals)do for i=1,16 do assert(a[i]==a[i]and math.abs(a[i])<100)end end
  for _,side in ipairs({'L','R'})do
   local h=spec.names['DRIVER:RIG_HAND_'..side];local offset=base.wheelGrips[side]
   local pivot=m.pos(spec.rest[1]);local contact=m.add(m.pos(old[h]),m.apply(m.rot(old[h]),offset))
   vector(contact,m.add(m.pos(pose[h]),m.apply(m.rot(pose[h]),m.scale(offset,s.hands))))
   local ankle=pose[spec.legs[side].ankle]
   vector(m.add(m.pos(ankle),m.apply(m.rot(ankle),spec.feet[side].position)),pads[side].position)
  end
 end
 local workspace=rig.workspace()
 for _,phase in ipairs({.1,.7,.2})do
  local locals,pose=rig.pose(spec,phase,identity,nil,nil,0,0,nil,nil,workspace)
  local rebuilt={}
  for i,b in ipairs(spec.nodes)do
   rebuilt[i]=b.parent>0 and m.compose(rebuilt[b.parent],locals[i])or locals[i]
   for n=1,16 do near(rebuilt[i][n],pose[i][n])end
  end
 end
 for _,side in ipairs({'L','R'})do
  local shift={L={},R={},target={-.1,-.2,-.15}}
  shift[side]={clip='lever',duration=1,time=.5}
  local _,pose=rig.pose(spec,.5,identity,nil,nil,0,0,nil,nil,nil,shift)
  assert(shift.contactError and shift.contactError<1e-6,'Scaled lever grip left its target')
 end
end
''')
# Check actual vertices and rigid inverse binds. The native importer may
# decompose bind matrices, so testing matrix scale alone missed the old bug.
Q=lambda x:'{http://www.collada.org/2005/11/COLLADASchema}'+x
rig=lua.globals().rig
characters=json.loads((root/'mod/hotw/characters.json').read_text())['characters']
for character in characters:
    before=E.fromstring(rig.shape(character['model'],character.get('nativeReady',False)))
    arrays={a.get('id'):a for a in before.findall('.//'+Q('float_array'))}
    for size in (.5,.69,1.5):
        spec=rig.prepare(source,character['feet'],table({'body':size,'hands':1,'feet':1}))
        after=E.fromstring(rig.shape(character['model'],character.get('nativeReady',False),spec.sizeFactors))
        pivot=np.array([spec.rest[1][i]for i in (4,8,12)])
        for a in after.findall('.//'+Q('float_array')):
            old=np.fromstring(arrays[a.get('id')].text,sep=' ')
            new=np.fromstring(a.text,sep=' ')
            if a.get('id').endswith('_pos_array'):
                assert np.isfinite(new).all()
            elif a.get('id').endswith('_binds_array'):
                old=old.reshape(-1,4,4);new=new.reshape(-1,4,4)
                np.testing.assert_allclose(new[:,:3,:3],old[:,:3,:3],atol=2e-6)
                for r in new[:,:3,:3]:np.testing.assert_allclose(r.T@r,np.eye(3),atol=2e-6)
            else:assert a.text==arrays[a.get('id')].text,'Size changed UVs, normals, weights or animations'
        for skin in after.findall('.//'+Q('skin')):
            geom=skin.get('source')[1:]
            positions=after.find('.//'+Q('float_array')+'[@id="'+geom+'_pos_array"]')
            old=np.fromstring(arrays[geom+'_pos_array'].text,sep=' ').reshape(-1,3)
            new=np.fromstring(positions.text,sep=' ').reshape(-1,3)
            names=skin.find(Q('source')+'/'+Q('Name_array')).text.split()
            counts=list(map(int,skin.find(Q('vertex_weights')+'/'+Q('vcount')).text.split()))
            indices=list(map(int,skin.find(Q('vertex_weights')+'/'+Q('v')).text.split()))
            weights=np.fromstring(next(a.text for a in skin.findall(Q('source')+'/'+Q('float_array'))if a.get('id').endswith('_weights_array')),sep=' ')
            by_id={bone['id']:i+1 for i,bone in enumerate(json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())['bones'])}
            cursor=0;groups={}
            for vertex,count in enumerate(counts):
                if count==1 and weights[indices[cursor+1]]>.99999:groups.setdefault(names[indices[cursor]],[]).append(vertex)
                cursor+=count*2
            for name,vertices in groups.items():
                i=by_id[name]
                before_joint=np.array([spec.sizeFactors.before[i][n]for n in (4,8,12)])
                after_joint=np.array([spec.bind[i][n]for n in (4,8,12)])
                factor=1 if spec.handBones[i] or 'RIG_Hill_' in spec.nodes[i].name else size
                np.testing.assert_allclose(new[vertices]-after_joint,(old[vertices]-before_joint)*factor,atol=3e-6)
        # The complete skinned bind pose, including all seam vertices, must
        # equal the resized geometry; no residual inverse-bind scale allowed.
        nodes={n.get('id'):n for n in after.findall('.//'+Q('node'))}
        for skin in after.findall('.//'+Q('skin')):
            names=skin.find(Q('source')+'/'+Q('Name_array')).text.split()
            binds=next(a for a in skin.findall(Q('source')+'/'+Q('float_array'))if a.get('id').endswith('_binds_array'))
            inverse=np.fromstring(binds.text,sep=' ').reshape(-1,4,4)
            # Resolve parent indices from metadata, whose order is stable.
            meta=json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())['bones'];g=[]
            for bone in meta:
                a=np.fromstring(nodes[bone['id']].find(Q('matrix')).text,sep=' ').reshape(4,4)
                g.append(g[bone['parent']-1]@a if bone['parent'] else a)
            by_id={b['id']:g[i]for i,b in enumerate(meta)}
            for name,inv in zip(names,inverse):np.testing.assert_allclose(by_id[name]@inv,np.eye(4),atol=3e-6)
print('PASS: all nine characters at 50%, 69% and 150%: independent body/hand/foot geometry, rigid binds, intact seams/UVs/normals/weights/animations.')

lua.execute('''
local docs={body={vehicles={original='keep'}},hands={wheels={original='keep'}},feet={poses={original='keep'}}}
local writes=0
package.loaded['hotw/calibrationFiles']={get=function(kind)return docs[kind]end,save=function(kind,value)docs[kind]=deepcopy(value);writes=writes+1;return docs[kind]end}
local data={vehicleDirectory='/vehicles/one/'};local mesh='shared_wheel'
be={getPlayerVehicle=function()return{}end};core_vehicle_manager={getVehicleData=function()return {vdata=data}end}
local v={getID=function()return 1 end};be.getPlayerVehicle=function()return v end
package.loaded['hotw/wheelSettings']={resolve=function()return mesh and {key=mesh}end}
local settings=require('hotw/sizeSettings');local state=settings.state()
assert(state.values.body==1 and state.values.hands==1 and state.values.feet==1)
assert(settings.apply('body',1.2,state.key).success)
assert(settings.apply('hands',.9,state.key).success)
assert(settings.apply('feet',1.1,state.key).success)
assert(docs.body.vehicles.original=='keep'and docs.hands.wheels.original=='keep'and docs.feet.poses.original=='keep')
data={vehicleDirectory='/vehicles/two/'};state=settings.state()
assert(state.values.body==1 and state.values.feet==1 and state.values.hands==.9)
assert(not settings.apply('body',1.3,'stale_vehicle').success)
for _,invalid in ipairs({0,2,math.huge,-math.huge,0/0,'1.2'})do assert(not settings.apply('body',invalid,state.key).success)end
assert(writes==3)
for i=1,1000 do settings.current(v,data,mesh)end;assert(writes==3,'Idle scaling wrote settings')
package.loaded['hotw/sizeSettings']=nil;settings=require('hotw/sizeSettings')
data={vehicleDirectory='/vehicles/one/'};state=settings.state()
assert(state.values.body==1.2 and state.values.hands==.9 and state.values.feet==1.1)
mesh='other_wheel';assert(settings.state().values.hands==1 and settings.state().values.body==1.2)
mesh=nil;state=settings.state();assert(state.available and not state.handsAvailable)
assert(settings.apply('feet',1,state.key).success and not settings.apply('hands',1,state.key).success)
''')
print('PASS: defaults, body/feet vehicle ownership, shared-wheel hand size, reload, preserved calibrations, stale owners and invalid values; no idle writes.')
