# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Stationary passengers skip redundant native world transforms without losing animation."""
from pathlib import Path
import json,sys
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x)for x in v])
    return v
def read(p):
    f=root/'mod'/p.lstrip('/')
    return f.read_text()if f.exists()else None
lua.globals().readFile=read
lua.globals().jsonReadFile=lambda p:table(json.loads(read(p)))if read(p)else None
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute(Path('G:/SteamLibrary/steamapps/common/BeamNG.drive/lua/common/mathlib.lua').read_text())
lua.execute(r'''
function deepcopy(v)if type(v)~='table'then return v end local out={}for k,x in pairs(v)do out[k]=deepcopy(x)end return out end
local cache={};local realRead=readFile
readFile=function(path)return cache[path]or realRead(path)or 'compiled' end
writeFile=function(path,value)cache[path]=value;return true end
FS={directoryCreate=function()end}
loadJsonMaterialsFile=function()end
package.loaded['hotw/rigCache']={nativeShape=function(path)return path..'.cdae'end,
 passengerDirectory=function()return '/temp/hotw/passengers/'end,
 removePassenger=function(path)assert(path:match('^/temp/hotw/passengers/passenger%-%d+%-%d+$'))end}
require('hotw/fullBodyRig').shape=function()return 'test shape'end
function MatrixF()
 local rows={}
 return {setColumn=function(_,i,v)rows[i]={v.x,v.y,v.z}end,toQuatF=function()return quat()end,rows=rows}
end
TorqueScriptLua={exec=function()end}
local obj={fields={},collisionCalls=0,writes=0}
function obj:disableCollision()self.collisionCalls=self.collisionCalls+1 end
function obj:setHidden(v)self.hidden=v end
function obj:playThread()return true end
function obj:setThreadTimeScale()end
function obj:setThreadPosition()end
function obj:setMeshHidden(name,value)self.meshes=self.meshes or {};self.meshes[name]=value end
function obj:setField(k,_,v)self.fields[k]=v end
function obj:getField(k)return self.fields[k]end
function obj:setTransform(m)
 self.writes=self.writes+1;self.world=deepcopy(m.rows)
end
function obj:setPosition(v)self.committed=vec3(v)end
function obj:delete()end
scenetree={findObject=function()return obj end}
TorqueScript={eval=function()obj.fields.hotwPoseValid='1'end}
local cameraName='orbit';core_camera={getPosition=function()return vec3(2,1,2)end,getActiveCamName=function()return cameraName end}
local pos=vec3(3,4,1);local rotation=quatFromEuler(0,0,0)
local v={getID=function()return 1 end,getPosition=function()return pos end,getVelocity=function()return vec3()end,
 getDirectionVector=function()return vec3(0,-1,0)end,getDirectionVectorUp=function()return vec3(0,0,1)end}
local actors=require('hotw/passengerActors');local c=jsonReadFile('/hotw/characters.json').characters[1]
local actor=actors.create(c,{id='RL'})
local options=require('hotw/uiSettings').validate({animation={headPhysics=false,headMovement=false}})
local seat={id='FR'};local function draw()actors.draw(actor,pos,rotation,v,{},seat,options,1/60,1/60)end
local function matches()
 for i=0,2 do
  local expected=rotation*vec3(i==0 and 1 or 0,i==1 and 1 or 0,i==2 and 1 or 0)
  assert((vec3(obj.world[i])-expected):length()<1e-8,'Rotation columns are transposed')
 end
 assert((vec3(obj.world[3])-pos):length()<.00018,'Native world origin is wrong')
 assert((obj.committed-pos):length()<.00018,'Render position was not committed')
end
draw();assert(obj.collisionCalls==0 and obj.writes==1);matches()
for i=1,120 do draw()end
assert(obj.writes==1 and actor.transformWrites==1,'Stationary actor churned world transforms')
for i=1,30 do
 pos=vec3(i*.03,i*-.07,i*.02);rotation=quatFromEuler(i*.1,i*-.02,i*.04)
 draw();matches()
end
local writes=obj.writes;rotation=-rotation;draw();matches()
assert(obj.writes==writes,'Quaternion sign flip changed the same world transform')
for i=1,5 do pos.x=pos.x+.00001;draw();matches()end
assert(obj.writes==writes,'Sub-pixel jitter invalidated scene bounds')
pos.x=pos.x+.0001;draw();matches();writes=writes+1;assert(obj.writes==writes,'Small motion did not accumulate')
actors.hide(actor);draw();assert(not obj.hidden and obj.writes==writes)
assert(obj.collisionCalls==0,'Visual optimization altered scene collision state')
assert(actor.updates>1,'Idle pose updates stopped with stationary world transforms')
seat.localPlayer=false;cameraName='occupant.FR';draw()
for name,hidden in pairs(obj.meshes)do if name:find('head_',1,true)then assert(hidden,'Local passenger head clipped own camera')end end
cameraName='orbit';draw()
for name,hidden in pairs(obj.meshes)do if name:find('head_',1,true)then assert(not hidden,'Passenger head did not return in external camera')end end
actors.remove(actor)
''')
print('PASS: 120 stationary frames skip native world transforms; native/render origins and rotation match; quaternion sign, hide/show and animated pose preserved; collision state untouched.')
