"""Exercise actual mod Lua with simulated BeamNG interfaces; not an in-game test."""
import json
import sys
from pathlib import Path

source = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(source / 'tools' / 'vendor'))
from lupa.luajit21 import LuaRuntime

lua = LuaRuntime(unpack_returned_tuples=True)
profiles = json.loads((source / 'mod/hotw/profiles.json').read_text())
lua.globals().testProfiles = lua.table_from(profiles, recursive=True)
lua.execute('''
local vector = {}
vector.__index = vector
function vec3(x,y,z)
  if type(x) == 'table' then x,y,z = x[1] or x.x, x[2] or x.y, x[3] or x.z end
  return setmetatable({x=x or 0,y=y or 0,z=z or 0}, vector)
end
vector.__add = function(a,b) return vec3(a.x+b.x,a.y+b.y,a.z+b.z) end
vector.__sub = function(a,b) return vec3(a.x-b.x,a.y-b.y,a.z-b.z) end
vector.__mul = function(a,b) return vec3(a.x*b,a.y*b,a.z*b) end
angle = 0
function quat(q)
  return setmetatable({}, {__mul=function(_,v)
    return vec3(math.cos(angle)*v.x + math.sin(angle)*v.z, v.y,
      -math.sin(angle)*v.x + math.cos(angle)*v.z)
  end})
end
function ColorF(...) return {...} end
logs, spheres = {}, {}
function log(level, tag, message) table.insert(logs, {level,tag,message}) end
function dump(value) end
function jsonReadFile(path) return testProfiles end
matrix = {getColumn=function() return vec3(1,2,3) end, toQuatF=function() return {} end}
propObject = {getLiveTransformWorld=function() return matrix end}
vehicle = {
  getID=function() return 1 end,
  getPosition=function() return vec3(10,20,30) end,
  getProp=function(_,pid) assert(pid == 0); return propObject end
}
playerVehicle = vehicle
be = {getPlayerVehicle=function() return playerVehicle end}
camera = 'driver'
core_camera = {getActiveCamName=function() return camera end}
hideWheel = false
settings = {getValue=function() return hideWheel end}
function resetProps()
  bundle = {vdata={props={[0]={func='steering', pid=0, mesh='pickup_steeringwheel'}}}}
end
resetProps()
core_vehicle_manager = {getVehicleData=function() return bundle end}
debugDrawer = {
  drawSphere=function(_,p,r,c) table.insert(spheres, {p=p,r=r}) end,
  drawLine=function() end
}
function frame() spheres = {}; mod.onPreRender(); return #spheres end
function near(a,b) assert(math.abs(a-b)<1e-8, tostring(a)..' != '..tostring(b)) end
''')
lua.globals().mod = lua.execute((source / 'mod/lua/ge/extensions/hotw.lua').read_text())
lua.execute('''
mod.onExtensionLoaded()
assert(frame()==3)
near(spheres[1].p.x,11); near(spheres[1].p.y,22); near(spheres[1].p.z,33)
near(spheres[2].p.x,10.81); near(spheres[3].p.x,11.19)
angle=math.pi/2; assert(frame()==3)
near(spheres[2].p.x,11); near(spheres[2].p.z,33.19)
camera='orbit'; assert(frame()==0)
mod.setAllCameras(true); assert(frame()==3)
mod.setAllCameras(false); camera='driver'
hideWheel=true; assert(frame()==0); hideWheel=false
playerVehicle=nil; assert(frame()==0); playerVehicle=vehicle
bundle=nil; assert(frame()==0); resetProps()
bundle.vdata.props[0].mesh='unknown'; assert(frame()==0)
resetProps(); assert(frame()==3)
bundle.vdata.props[1]=bundle.vdata.props[0]; assert(frame()==0)
resetProps(); bundle.vdata.props[0].hidden=true; assert(frame()==0)
resetProps(); mod.setEnabled(false); assert(frame()==0)
mod.setEnabled(true); assert(frame()==3)
propObject.getLiveTransformWorld=function() error('simulated native failure') end
assert(frame()==0); assert(mod.diagnostics().failed)
local count=#logs; assert(frame()==0); assert(#logs==count)
propObject.getLiveTransformWorld=function() return matrix end
mod.reload(); assert(frame()==3); assert(not mod.diagnostics().failed)
loaded=nil; unloadMode=nil
extensions={load=function(name) loaded=name end}
setExtensionUnloadMode=function(name,mode) assert(name=='hotw'); unloadMode=mode end
''')
lua.execute((source / 'mod/scripts/hotw/modScript.lua').read_text())
lua.execute("assert(loaded=='hotw' and unloadMode=='manual')")
print('PASS: LuaJIT syntax, bootstrap, transforms, camera, missing/ambiguous props, reset, error recovery.')
