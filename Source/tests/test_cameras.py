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
lua.globals().commonPath = str(root / 'mod/lua/common').replace('\\', '/')
lua.execute('''
package.path=commonPath..'/?.lua;'..package.path
local vector={}; vector.__index=vector
vector.__add=function(a,b) return vec3(a.x+b.x,a.y+b.y,a.z+b.z) end
vector.__sub=function(a,b) return vec3(a.x-b.x,a.y-b.y,a.z-b.z) end
vector.__mul=function(a,b) return vec3(a.x*b,a.y*b,a.z*b) end
function vector:dot(b) return self.x*b.x+self.y*b.y+self.z*b.z end
function vec3(x,y,z)
 if type(x)=='table' then return vec3(x[1] or x.x,x[2] or x.y,x[3] or x.z) end
 return setmetatable({x=x,y=y,z=z},vector)
end
function quat() return setmetatable({}, {__mul=function(_,v) return v end}) end
function log(level,_,message) assert(level~='E',message) end
function jsonReadFile() return {} end
local preview={load=function() end,draw=function(_,_,_,_,_,visible)
 draws=draws+1; lastVisible=visible
end,hide=function() hides=hides+1 end,reset=function() resets=resets+1 end}
package.loaded['hotw/previewRenderer']=preview
local values={L={position={0,0,0}},R={position={0,0,0}}}
package.loaded['hotw/wheelSettings']={register=function() end,keyFor=function() return 'wheel' end,
 currentValues=function() return values end,state=function() return {available=true,key='wheel',values=values} end}
function deepcopy(v)if type(v)~='table'then return v end;local out={}for k,x in pairs(v)do out[k]=deepcopy(x)end;return out end
local interface={general={enabled=true},debug={enabled=false}}
package.loaded['hotw/uiSettings']={get=function() return interface end,state=function()return deepcopy(interface)end,apply=function(value)interface=value;return{success=true}end}
package.loaded['hotw/passengers']={step=function()end}
package.loaded['hotw/debugRenderer']={draw=function() debugDraws=debugDraws+1 end}
package.loaded['hotw/animatedActor']={getFrame=function() return {origin=vec3(0,2,0),rotation=quat()} end}
package.loaded['hotw/clipIK']={neutralHands=function() return {L={-.1,0,0},R={.1,0,0}} end}
local candidate={mesh='wheel',pid=8}
package.loaded['hotw/wheelSelector']={select=function() return candidate end}
local prop={getLiveTransformWorld=function() return {getColumn=function() return vec3(0,0,0) end,toQuatF=function() end} end,
 getDataValue=function() return 0 end}
local vehicle={getID=function() return 42 end,getPosition=function() return vec3(0,0,0) end,getProp=function() return prop end}
playerVehicle=vehicle
be={getPlayerVehicle=function() return playerVehicle end}
core_vehicle_manager={getVehicleData=function() return {vdata={props={candidate}}} end}
settings={getValue=function() return wheelHidden end}
core_camera={getActiveCamName=function() error('Rendering must not depend on camera type') end,
 getPosition=function() return vec3(0,0,0) end,getQuat=function() end,getFovRad=function() return math.pi/2 end}
function ColorF() end
debugDrawer={drawSphere=function() spheres=spheres+1 end,drawCylinder=function() end,drawLine=function()end}
draws,hides,resets,debugDraws,spheres=0,0,0,0,0
''')
lua.globals().mod = lua.execute((root / 'mod/lua/ge/extensions/hotw.lua').read_text())
lua.execute('''
mod.onExtensionLoaded()
local gizmo=require('hotw/handGizmo')
for _,camera in ipairs({'driver','orbit','free','chase','onboard','topDown'}) do
 -- Simulate camera switches while running the real extension and editor gizmo.
 core_camera.getActiveCamName=function() return camera end
 local projected=gizmo.project(16/9,'position')
 assert(projected.available and projected.hands.L.center and projected.hands.R.center,camera)
 local beforeDraws,beforeDebug,beforeSpheres,beforeHides=draws,debugDraws,spheres,hides
 mod.onPreRender()
 assert(draws==beforeDraws+1 and lastVisible==true,camera)
 assert(debugDraws==beforeDebug+1 and spheres==beforeSpheres+2,camera)
 assert(hides==beforeHides,camera)
end
-- A camera API failure must not interrupt rendering when no projection is needed.
core_camera.getActiveCamName=function() error('Unexpected camera gate') end
mod.onPreRender(); assert(lastVisible)
mod.setArmsEnabled(false); mod.onPreRender(); assert(lastVisible==false)
mod.setArmsEnabled(true); mod.onPreRender(); assert(lastVisible)
local previousDraws=draws
mod.setEnabled(false); mod.onPreRender(); assert(hides==1 and draws==previousDraws)
mod.setEnabled(true)
wheelHidden=true; mod.onPreRender(); assert(hides==2 and draws==previousDraws)
wheelHidden=false
local seated=playerVehicle
playerVehicle=nil; mod.onPreRender(); assert(hides==3 and resets==1 and draws==previousDraws)
-- Walking may begin while the original vehicle is still exposed by the engine.
playerVehicle=seated
gameplay_walk={isWalking=function() return true end}
mod.onPreRender(); assert(hides==4 and draws==previousDraws)
gameplay_walk.isWalking=function() return false end
-- Re-entering restores normal rendering without reloading the extension.
mod.onPreRender(); assert(draws==previousDraws+1 and lastVisible)
gameplay_walk=nil
''')
print('PASS: rendering, debug and editor helpers across cameras; explicit visibility and missing vehicle handling.')
