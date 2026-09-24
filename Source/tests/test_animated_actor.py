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
local actor={playThread=function() return true end,setThreadTimeScale=function() end,
 setThreadPosition=function(_,_,v) clip=v end,setHidden=function(_,v) hidden=v end,
 setTransform=function(_,v) world=v:getColumn(3) end,
 setPosition=function(_,v) committed=v end,delete=function() deleted=true end}
scenetree={findObject=function(name) return name=='hotwRigActor' and actor or {delete=function() end} end}
TorqueScriptLua={exec=function() end}
function loadJsonMaterialsFile() end
function jsonReadFile() return {neutral_frame=50,frame_count=100,degrees_per_frame=6} end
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
local before=mod.diagnostics()
for i=1,120 do draw(0) end
local after=mod.diagnostics()
assert(after.creates==before.creates and after.poseUpdates==before.poseUpdates)
assert(after.visibilityChanges==before.visibilityChanges and after.meshUploads==0)
mod.hide(); assert(hidden)
mod.clear(); assert(deleted)
p,a=draw(0); assert(a==0 and math.abs(p-49/99)<1e-8)
mod.clear()
''')
print('PASS: native actor clip mapping, absolute steering full-lock/return, world/render position, visibility and reset.')
