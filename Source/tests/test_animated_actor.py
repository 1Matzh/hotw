# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.globals().commonPath=str(root/'mod/lua/common').replace('\\','/')
lua.execute('''
package.path=commonPath..'/?.lua;'..package.path
local vector={}
vector.__index=vector
vector.__add=function(a,b) return vec3(a.x+b.x,a.y+b.y,a.z+b.z) end
vector.__mul=function(a,b) return vec3(a.x*b,a.y*b,a.z*b) end
function vector:dot(b) return self.x*b.x+self.y*b.y+self.z*b.z end
function vec3(x,y,z)
 if type(x)=='table' then return vec3(x[1] or x.x,x[2] or x.y,x[3] or x.z) end
 return setmetatable({x=x,y=y,z=z},vector)
end
function quat() return setmetatable({}, {__mul=function(_,v) return v end}) end
local threadPositions={}
local meshHidden={}
local files={}
local editorPending,editorReady=false,false
local expectsEditor=false
local actor={playThread=function()
 assert(not editorPending or editorReady,'Editor sequences must be configured before starting threads')
 return true
end,setThreadTimeScale=function() end,
 setMeshHidden=function(_,name,value) meshHidden[name]=value end,
 setThreadPosition=function(_,slot,v) threadPositions[slot]=v;if slot==0 then clip=v end end,setHidden=function(_,v) hidden=v end,
 setTransform=function(_,v) world=v:getColumn(3) end,
 setPosition=function(_,v) committed=v end,delete=function() deleted=true end}
scenetree={findObject=function(name) return name=='hotwRigActor' and actor or {delete=function() end} end}
TorqueScriptLua={exec=function(path)
 if path=='/hotw/rigged/actor.cs' then return end
 assert(path:match('_actor%.cs$'),'Only the actor bootstrap should execute during creation')
 local script=assert(files[path])
 local shape=assert(script:match('shapeFile="([^"]+)"'))
 local sidecar=shape:gsub('%.cdae$','.cs')
 assert(not files[sidecar] and not files[sidecar..'.dso'],'Shape must load without an imposter constructor sidecar')
 local loaded=assert(script:find('new StaticShape(hotwRigActor)',1,true))
 if not expectsEditor then
  assert(not script:find('TSShapeConstructor',1,true),'Cached playback needs no editor constructor')
  return
 end
 local callback=assert(script:find('function hotwRigConstructor',1,true))
 local registered=assert(script:find('singleton TSShapeConstructor',1,true))
 assert(loaded<callback and callback<registered,'Register the callback and constructor after loading the actor')
 assert(script:find('baseShape="'..shape..'"',1,true),'Constructor must bind the loaded binary')
 editorReady=true
end}
function loadJsonMaterialsFile() end
function jsonReadFile() return {neutral_frame=50,frame_count=100,degrees_per_frame=6} end
function writeFile(path,data) files[path]=data return true end
function readFile(path) return files[path] end
package.loaded['hotw/rigCache']={owned=function(path) return path=='/settings/hotw/cache/editor.dae' end,clean=function() end,nativeShape=function(path)
 editorPending,editorReady=expectsEditor,false
 return path:gsub('%.dae$','_native.cdae')
end}
local prop={getLiveTransformWorld=function()
 local p=vec3(1,2,3)
 return {getColumn=function() return p end,setColumn=function(_,_,v) p=v end,toQuatF=function() end}
end}
local vehicle={getPosition=function() return vec3(100,200,300) end}
local profile={lateral_axis={1,0,0}}
local mod=require('hotw/animatedActor')
local function draw(degrees)
 local wheel=setmetatable({}, {__mul=function(_,v)
  local a=math.rad(degrees)
  return vec3(v.x*math.cos(a),0,-v.x*math.sin(a))
 end})
 return mod.draw(vehicle,prop,wheel,profile,true,{value=degrees,lock=720})
end
local p,a=draw(0)
assert(math.abs(p-49/99)<1e-8 and a==0 and hidden==false)
assert(world.x==101 and committed.y==202 and committed.z==303)
-- Explicit quarter/half/three-quarter samples: no reset at 180 degrees.
local neutral=49/99
for _,sample in ipairs({{0,0},{90,.25},{180,.5},{270,.75},{359,359/360},
 {360,0},{450,.25},{540,.5},{630,.75},{720,0},
 {-90,-.25},{-180,-.5},{-270,-.75},{-360,0},{-540,-.5},{-720,0},
 {540,.5},{180,.5},{0,0}}) do
 local angle,fraction=sample[1],sample[2]
 p,a=draw(angle)
 local expected=neutral+fraction*(fraction>=0 and 50/99 or neutral)
 assert(math.abs(p-expected)<1e-8 and a==angle and not hidden)
end
-- Additional complete revolutions repeat the same directional clip, including
-- reversal across each revolution boundary; lock does not cap the mapping.
for turns=0,20 do
 for _,direction in ipairs({-1,1}) do
  for _,phase in ipairs({0,.01,45,90,180,270,359.99}) do
   local angle=direction*(turns*360+phase)
   local position,absolute=draw(angle)
   local fraction=direction*phase/360
   local expected=neutral+fraction*(fraction>=0 and 50/99 or neutral)
   expected=math.max(.00001,math.min(.99999,expected))
   assert(math.abs(position-expected)<1e-8 and absolute==angle and not hidden,'Multiple revolutions must repeat without an angle limit')
  end
 end
end
draw(0)
local before=mod.diagnostics()
for i=1,120 do draw(0) end
local after=mod.diagnostics()
assert(after.creates==before.creates and after.poseUpdates==before.poseUpdates)
assert(after.visibilityChanges==before.visibilityChanges and after.meshUploads==0)
-- Menu controls must still hide each part independently, or the whole actor.
local visibility=require('hotw/uiSettings').get().visibility
local animation=require('hotw/uiSettings').get().animation
animation.steering=false
local still,angle=draw(150);assert(angle==0 and math.abs(still-49/99)<1e-8,'Disabled steering still animated')
animation.steering=true
local moving,angle=draw(150);assert(angle==150 and math.abs(moving-still)>.1,'Steering did not resume')
for _,options in ipairs({{false,true},{true,false},{false,false},{true,true}}) do
 visibility.hands,visibility.arms=options[1],options[2]
 draw(0)
 assert(meshHidden.rig_hotw_ac_gloves0==not options[1])
 assert(meshHidden.rig_hotw_ac_sleeves0==not options[2])
 assert(hidden==(not options[1] and not options[2]))
end
mod.hide(); assert(hidden)
mod.clear(); assert(deleted)
p,a=draw(0); assert(a==0 and math.abs(p-49/99)<1e-8)
mod.clear()
local edit={side='L',field='position',values={L={position={0,0,0}}},
 steering={name='hotw_steer',neutral=49},clips={
  {name='hotw_edit_L_position_1',axis=1,min=-.5,max=.5},
  {name='hotw_edit_L_position_2',axis=2,min=-.5,max=.5},
  {name='hotw_edit_L_position_3',axis=3,min=-.5,max=.5}}}
expectsEditor=true
mod.setAsset('/settings/hotw/cache/editor.dae',edit)
local declaration=files['/settings/hotw/cache/editor_actor.cs']
assert(declaration and declaration:find('setSequenceBlend%("hotw_edit_L_position_1",true,"hotw_steer",49%)'))
assert(declaration:find('function hotwRigConstructor')<declaration:find('singleton TSShapeConstructor'))
assert(declaration:find('setSequenceCyclic%("hotw_steer",false%)'))
assert(not files['/settings/hotw/cache/editor_native.cs'])
assert(declaration:find('baseShape="/settings/hotw/cache/editor_native.cdae"',1,true))
assert(declaration:find('setSequencePriority%("hotw_edit_L_position_1",39%)'))
assert(declaration:find('setSequencePriority%("hotw_edit_L_position_2",38%)'))
assert(declaration:find('setSequencePriority%("hotw_edit_L_position_3",37%)'))
assert(mod.diagnostics().editorActive and mod.diagnostics().editorSide=='L')
assert(math.abs(threadPositions[1]-.5)<1e-8 and math.abs(threadPositions[2]-.5)<1e-8 and math.abs(threadPositions[3]-.5)<1e-8)
mod.setEditorValues({L={position={.1,0,0}}})
assert(math.abs(threadPositions[1]-.6)<1e-8 and math.abs(threadPositions[2]-.5)<1e-8 and math.abs(threadPositions[3]-.5)<1e-8)
mod.clear()
expectsEditor=false
p,a=draw(0)
assert(math.abs(p-49/99)<1e-8 and not mod.diagnostics().editorActive,'Cached non-editor playback must still work')
mod.clear()
''')
print('PASS: native actor clip mapping through 20 revolutions, sidecar-free constructor ordering, editor blend/scrubbing, visibility and reset.')
