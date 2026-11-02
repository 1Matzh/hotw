# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Continuous full-body IK: fixed shoulders, original palms and seamless skin."""
from pathlib import Path
import sys,json,xml.etree.ElementTree as E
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
ik=lua.eval("require('hotw/clipIK')"); rig=lua.eval("require('hotw/fullBodyRig')")
settings={s:{'position':[.025,-.015,0],'rotation':[3,-2,4]} for s in ('L','R')}
settings['arms']={'natural':True,'bend':.08}
calibrated,_=ik.build(table(settings)); spec=rig.prepare(calibrated)
meta=json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
doc=E.fromstring(calibrated)
poses=[np.fromstring(doc.find(f'.//c:float_array[@id="{b["id"]}_anim_pose_array"]',ns).text,sep=' ').reshape(-1,4,4) for b in meta['bones']]
def matrix(v):return np.array([v[i] for i in range(1,17)]).reshape(4,4)
def globals_at(frame):
    out=[]
    for i,b in enumerate(meta['bones']):out.append(out[b['parent']-1]@poses[i][frame] if b['parent'] else poses[i][frame])
    return out
neutral=globals_at(49); names={b['name']:i for i,b in enumerate(meta['bones'])}
scale=float(spec.scale)
def normalized(a):
    a=a.copy(); a[:3,:3]/=scale; return a
neutral=[normalized(a) for a in neutral]
for frame in (0,10,25,49,60,75,90,99):
    authored=[normalized(a) for a in globals_at(frame)]
    for angle in (0,.3,-.7,1.8):
        c,s=np.cos(angle),np.sin(angle)
        wheel=np.array([[c,0,s,.4],[0,1,0,-.2],[-s,0,c,.3],[0,0,0,1]])
        for shift in ([0,0,0],[.4,-.2,.3],[-1.8,.75,-.3],[0,0,3]):
            wheel[:3,3]=shift
            locals_,world=rig.pose(spec,frame/99,table(wheel.ravel().tolist()),None,None,0)
            recomposed=[]
            for i,b in enumerate(meta['bones']):
                actual=matrix(world[i+1]); local=matrix(locals_[i+1])
                recomposed.append(recomposed[b['parent']-1]@local if b['parent'] else local)
                np.testing.assert_allclose(recomposed[-1],actual,atol=2e-7)
                if not spec.sides[i+1]:np.testing.assert_allclose(actual,neutral[i],atol=2e-7)
                if 'RIG_HAND_' in b['name'] or 'HAND_' in b['name'] or 'RIG_ForeArm_END_' in b['name']:
                    np.testing.assert_allclose(actual,wheel@authored[i],atol=2e-7)
            for side in ('L','R'):
                i=names['DRIVER:RIG_Arm_'+side]
                np.testing.assert_allclose(matrix(world[i+1])[:3,3],neutral[i][:3,3],atol=2e-7)
ident=table(np.eye(4).ravel().tolist())
# Width moves both elbows along the seated driver's lateral axis, independent
# of wheel rotation/translation. Body, shoulders, palms and fingers stay fixed.
lateral=np.array([spec.lateral[n] for n in range(1,4)])
for frame in range(0,100,5):
    for shift in (0,.5,3):
        wheel=np.array([[0,-1,0,0],[1,0,0,-shift],[0,0,1,shift*.2],[0,0,0,1]])
        wheel_arg=table(wheel.ravel().tolist())
        _,base=rig.pose(spec,frame/99,wheel_arg,None,None,0)
        for width in (-.25,-.1,0,.15,.25):
            locals_,widened=rig.pose(spec,frame/99,wheel_arg,None,None,0,width)
            for side,sign in (('L',1),('R',-1)):
                e=names['DRIVER:RIG_ForeArm_'+side]+1
                delta=matrix(widened[e])[:3,3]-matrix(base[e])[:3,3]
                np.testing.assert_allclose(delta,lateral*width*sign,atol=2e-7)
                for name in ('DRIVER:RIG_Arm_','DRIVER:RIG_HAND_'):
                    i=names[name+side]+1
                    np.testing.assert_allclose(matrix(widened[i])[:3,3],matrix(base[i])[:3,3],atol=2e-7)
            for i,b in enumerate(meta['bones']):
                actual=matrix(widened[i+1]); assert np.isfinite(actual).all()
                if not spec.sides[i+1] or 'HAND_' in b['name'] or 'RIG_ForeArm_END_' in b['name']:
                    np.testing.assert_allclose(actual,matrix(base[i+1]),atol=2e-7)
                parent=matrix(widened[b['parent']]) if b['parent'] else np.eye(4)
                np.testing.assert_allclose(parent@matrix(locals_[i+1]),actual,atol=2e-7)
_,a=rig.pose(spec,49.4999/99,ident,None,None,0); _,b=rig.pose(spec,49.5001/99,ident,None,None,0)
for side in ('L','R'):
    i=names['DRIVER:RIG_HAND_'+side]+1
    assert np.linalg.norm(matrix(a[i])-matrix(b[i]))<.001
edit_xml,_,edit=ik.buildEditor(table(settings),'L','position'); edit['values']=table(settings)
positions=ik.editorPositions(edit,table(settings),48); edited=rig.prepare(edit_xml)
_,actual=rig.pose(edited,.55,ident,edit,positions,48); expected=ik.debugEditorSkeleton(edit,positions,48).globals
for side in ('L','R'):
    i=names['DRIVER:RIG_HAND_'+side]+1
    np.testing.assert_allclose(matrix(actual[i]),normalized(matrix(expected[i])),atol=2e-7)
# Editor pose reuse must invalidate when a slider or steering changes.
positions[1]=positions[1]+.015
for angle in (48,83):
    _,actual=rig.pose(edited,.55,ident,edit,positions,angle)
    expected=ik.debugEditorSkeleton(edit,positions,angle).globals
    for side in ('L','R'):
        i=names['DRIVER:RIG_HAND_'+side]+1
        np.testing.assert_allclose(matrix(actual[i]),normalized(matrix(expected[i])),atol=2e-7)
shape=E.fromstring(rig.shape())
# Native node setters omit scale. Baking it into inverse binds must preserve
# the complete skin deformation, including vertices shared at the shoulders.
source=E.parse(root/'mod/hotw/rigged/fullbody.dae')
def bind_globals(document):
    out=[]
    native_bones=meta['bones']
    for b in native_bones:
        a=np.fromstring(document.find(f'.//c:node[@id="{b["id"]}"]/c:matrix',ns).text,sep=' ').reshape(4,4)
        out.append(out[b['parent']-1]@a if b['parent'] else a)
    return out
before,after=bind_globals(source),bind_globals(shape)
for skin in source.findall('.//c:skin',ns):
    joints=skin.find('c:source/c:Name_array',ns).text.split()
    for array in skin.findall('c:source/c:float_array',ns):
        if not array.attrib['id'].endswith('_binds_array'):continue
        converted=shape.find(f'.//c:float_array[@id="{array.attrib["id"]}"]',ns)
        old=np.fromstring(array.text,sep=' ').reshape(-1,4,4)
        new=np.fromstring(converted.text,sep=' ').reshape(-1,4,4)
        assert len(old)==len(joints)
        native_bones=meta['bones']
        ids={b['id']:i for i,b in enumerate(native_bones)}
        for n,name in enumerate(joints):
            i=ids[name]
            np.testing.assert_allclose(after[i]@new[n],before[i]@old[n],atol=2e-6)
assert len(shape.findall('.//c:channel',ns))==1
assert shape.find('.//c:channel',ns).attrib['target']=='hotw_pose_clock/transform'
assert json.loads((root/'mod/hotw/rigged/fullbody.json').read_text())['armSeamTrianglesDropped']==0
print('PASS: 128 steering cases and 300 elbow-width cases; fixed body/shoulders, exact palms/fingers, continuous pose/editor and intact seams.')

# Exercise the renderer's public create path separately from the numerical rig.
# All generated files and native objects stay in memory; no game is required.
renderer=LuaRuntime(unpack_returned_tuples=True)
renderer.globals().commonPath=str(root/'mod/lua/common').replace('\\','/')
renderer.execute('''
package.path=commonPath..'/?.lua;'..package.path
local files,objects={},{}
local character={id='default',model='/model.dae',nativeReady=true,materials='/materials.json',meshes='/meshes.json'}
local shapeLoaded,constructorReady=false,false
local creates,cleans,deleted=0,0,{}
local poseReads,resizes,colorDetaches=0,0,0
local sizes={body=1,hands=1,feet=1,key='1:1:1'}
local function object(name)
 local value={delete=function() deleted[#deleted+1]=name;objects[name]=nil end}
 objects[name]=value
 return value
end
local actor
FS={directoryCreate=function() end}
function writeFile(path,data) files[path]=data;return true end
function readFile(path)if path=='/source.dae'then poseReads=poseReads+1 end;return files[path] or 'source pose' end
function loadJsonMaterialsFile(path) assert(path==character.materials) end
function jsonReadFile(path) assert(path==character.meshes);return {meshes={}} end
function hptimer() return {stopAndReset=function() end} end
function quat() return {} end
scenetree={findObject=function(name) return objects[name] end}
package.loaded['hotw/fullBodyRig']={prepare=function() return {} end,resize=function()resizes=resizes+1 end,shape=function(model,nativeReady)
 assert(model==character.model and nativeReady==true);return 'compiled rig source'
end}
package.loaded['hotw/clipIK']={rigMath={}}
package.loaded['hotw/seatAnchor']={update=function() return nil end,clear=function() end}
package.loaded['hotw/pedalTargets']={reset=function() end,clear=function() end}
package.loaded['hotw/headLook']={reset=function() end}
package.loaded['hotw/shiftAnimation']={reset=function() end}
package.loaded['hotw/officialDriver']={restore=function() end}
package.loaded['hotw/characterColors']={attach=function() end,detach=function()colorDetaches=colorDetaches+1 end}
package.loaded['hotw/characters']={current=function() return character end}
package.loaded['hotw/sizeSettings']={current=function()return sizes end}
package.loaded['hotw/wheelSettings']={currentKey=function()return 'test_wheel'end}
package.loaded['hotw/animatedActor']={getFrame=function() return {} end}
package.loaded['hotw/wheelFrame']={rotation=function() return {} end}
package.loaded['hotw/rigCache']={cleanFullBody=function()
 cleans=cleans+1;files={};shapeLoaded,constructorReady=false,false
end,nativeShape=function(asset)
 assert(files[asset]=='compiled rig source')
 local binary=asset:gsub('%.dae$','_native.cdae');files[binary]='binary';return binary
end}
TorqueScriptLua={exec=function(path)
 assert(path:match('_actor%.cs$'),'Only the actor bootstrap should execute during creation')
 local script=assert(files[path])
 local binary=assert(script:match('shapeFile="([^"]+)"'))
 assert(files[binary]=='binary')
 local sidecar=binary:gsub('%.cdae$','.cs')
 assert(not files[sidecar] and not files[sidecar..'.dso'],'Binary must load without a matching constructor sidecar')
 local loaded=assert(script:find('new StaticShape(hotwFullBodyDriver)',1,true))
 local name=assert(script:match('singleton TSShapeConstructor%(([%w_]+)%)'))
 local callback=assert(script:find('function '..name..'::onLoad',1,true))
 local registered=assert(script:find('singleton TSShapeConstructor',1,true))
 assert(loaded<callback and callback<registered,'Constructor onAdd needs an already loaded shape and its callback')
 assert(script:find('baseShape="'..binary..'"',1,true))
 assert(script:find('setSequenceCyclic("hotw_pose",false)',1,true))
 assert(script:find('%shape.setNodeTransform',1,true) and script:find('%shape.getNodeTransform',1,true))
 shapeLoaded=true;object('hotwFullBodyDefinition');actor=object('hotwFullBodyDriver')
 actor.setHidden=function() end
 actor.playThread=function(_,slot,sequence)
  assert(shapeLoaded and constructorReady and slot==0 and sequence=='hotw_pose');return true
 end
 actor.setThreadTimeScale=function(_,slot,scale) assert(slot==0 and scale==0) end
 object(name);constructorReady=true;creates=creates+1
end}
local mod=require('hotw/fullBodyRenderer')
local wheel={toQuatF=function() end,getColumn=function() return 0 end}
local prop={getLiveTransformWorld=function() return wheel end}
local vehicle={getPosition=function() return 0 end}
local function draw() assert(mod.draw(vehicle,{},prop,nil,'/source.dae')==false) end
draw();assert(creates==1 and constructorReady and mod.diagnostics().builds==1)
local firstActor=actor
local helpers=0
for path,script in pairs(files) do
 if path:match('_pose%.cs$') then helpers=helpers+1;assert(script:match('^hotwApplyDriverPose%(hotwFullBodyConstructor')) end
 if path:match('_inspect%.cs$') then helpers=helpers+1;assert(script:match('^hotwInspectDriverPose%(hotwFullBodyConstructor')) end
end
assert(helpers==2,'Pose application and inspection scripts must both remain available')
draw();assert(creates==1 and actor==firstActor,'Repeated draw must reuse the native actor')
mod.clear();assert(#deleted==3 and deleted[1]=='hotwFullBodyDriver' and deleted[2]=='hotwFullBodyDefinition')
assert(next(files)==nil and next(objects)==nil,'Clear must release the actor, constructor and temporary generation')
draw();assert(creates==2 and actor~=firstActor and constructorReady and cleans==3)
mod.clear()
draw();local reads,detaches=poseReads,colorDetaches
for _,group in ipairs({'body','hands','feet'})do
 sizes[group]=1.2;sizes.key=group;draw()
 assert(poseReads==reads,'Size Apply reparsed the steering asset')
 assert(colorDetaches==detaches,'Size Apply regenerated character colors')
end
assert(resizes==3,'Every size group must reuse the already prepared rig')
mod.clear()
''')
print('PASS: full-body sidecar-free constructor binding before playback, retained pose helpers, actor reuse and recreation/cleanup.')
