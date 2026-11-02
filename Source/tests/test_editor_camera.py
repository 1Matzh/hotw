# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools/vendor'))
from lupa.luajit21 import LuaRuntime

lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path", str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local v={}; v.__index=v
v.__add=function(a,b) return vec3(a.x+b.x,a.y+b.y,a.z+b.z) end
v.__unm=function(a) return vec3(-a.x,-a.y,-a.z) end
function vec3(x,y,z)
 if type(x)=='table' then return vec3(x[1] or x.x,x[2] or x.y,x[3] or x.z) end
 return setmetatable({x=x,y=y,z=z},v)
end
local rotated=false
function quat() return setmetatable({}, {__mul=function(_,p)
 return rotated and vec3(-p.y,p.x,p.z) or vec3(p)
end}) end
function quatFromDir(direction,up) return {direction=direction,up=up} end
local vehicle={getID=function() return 42 end,getPosition=function() return vec3(10,20,30) end}
local prop={getLiveTransformWorld=function() return {getColumn=function() return vec3(1,2,3) end,toQuatF=function() end} end}
function vehicle:getProp(pid) assert(pid==7); return prop end
local key='wheel'
local data={props={{mesh='hotw_arms_prop',pid=7,hotwSteeringAxis={0,1,0}}}}
package.loaded['hotw/wheelSettings']={resolve=function()
 return {key=key,mesh=key,vehicleId=42},{},data,vehicle
end}
package.loaded['hotw/wheelFrame']={rotation=function() return quat() end}
function jsonReadFile() return {} end
be={getPlayerVehicle=function() return vehicle end}
local camera='orbit'
local saved={cam='orbit',data={distance=4},fov=65}
local snapshots,restores=0,0
core_camera={
 getActiveCamName=function() return camera end,
 getContextCameraState=function(id) assert(id=='main'); snapshots=snapshots+1; return saved end,
 setContextCameraState=function(id,state) assert(id=='main' and state==saved); camera=state.cam; restores=restores+1 end,
 setByName=function(_,name,transition) camera=name; assert(not transition) end,
 setPosition=function(_,p) position=p end,setRotation=function(_,q) rotation=q end,setFOV=function(_,f) fov=f end
}
local m=require('hotw/editorCamera')
local function near(a,b) assert(math.abs(a-b)<1e-8) end
m.start(1,key,42,'front')
near(position.x,11); near(position.y,22.55); near(position.z,33)
near(rotation.direction.y,-.55); near(rotation.up.z,1); assert(fov==50)
m.start(1,key,42,'side')
near(position.x,10.45); near(position.y,22)
near(rotation.direction.x,.55); near(rotation.up.z,1)
m.start(1,key,42,'top')
near(position.z,33.45); near(rotation.direction.z,-.45); near(rotation.up.y,-1); assert(fov==55)
assert(snapshots==1,'Changing view must retain the original camera snapshot')
rotated=true
m.start(1,key,42,'side')
near(position.x,11); near(position.y,21.45)
near(rotation.direction.y,.55)
m.stop(true); assert(camera=='orbit' and restores==1)
m.stop(true); assert(restores==1)
assert(not pcall(m.start,2,key,42,'invalid') and camera=='orbit')
m.start(2,key,42,'front'); camera='driver'; m.update(); m.stop(true)
assert(camera=='driver' and restores==1,'Do not override a camera chosen manually')
m.start(3,key,42,'front'); key='another'; m.update(); m.stop(true)
assert(restores==1,'A vehicle/wheel change must release the camera without restoring stale state')
key='wheel'
m.start(4,key,42,'front'); gameplay_walk={isWalking=function() return true end}; m.stop(true)
assert(restores==1,'Do not replace the walking camera when leaving a vehicle')
''')
print('PASS: front/side/top wheel cameras, vehicle orientation, snapshot restore and release on manual camera/wheel/walking changes.')
