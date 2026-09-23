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
cache = json.loads((source / 'mod/hotw/ac_preview.json').read_text())
assert cache['periodic'] and cache['angles_deg'][0]==-180 and cache['angles_deg'][-1]==180
assert max(abs(a-b) for a,b in zip(cache['frames'][0],cache['frames'][-1]))<.0001
assert len(cache['uvs'])==len(cache['triangles'])
assert len(cache['normals'])==len(cache['frames'])
assert cache['wheel_reference']['node'] == 'STEER_HR'
assert 0.18 < cache['radius_m'] < 0.20, 'Use rim geometry rather than glove spacing'
assert cache['angles_deg'][0] < -45 and cache['angles_deg'][-1] > 45
assert cache['contact_correction']['side'] == 'both'
assert {c['side'] for c in cache['contact_correction']['checks']} == {'L', 'R'}
for check in cache['contact_correction']['checks']:
    assert check['grip_error_m'] < .02, 'Full-turn reach regression'
    assert check['shoulder_error_m'] < 1e-5
    assert check['other_matrix_error'] < 1e-5
    if abs(check['angle_deg']) <= 60:
        assert check['grip_error_m'] < .001
lua.globals().testCache = lua.table_from(cache, recursive=True)
lua.globals().commonPath = str(source / 'mod/lua/common').replace('\\', '/')
lua.execute('''
package.path = commonPath .. '/?.lua;' .. package.path
meshHidden=true
function loadJsonMaterialsFile(path) end
scenetree={MissionGroup={add=function() end}}
function createObject(kind)
  assert(kind=='ProceduralMesh')
  return {setPosition=function() end,registerObject=function() end,
    setHidden=function(_,v) meshHidden=v end,delete=function() meshHidden=true end,
    createMesh=function(_,lods)
      if meshFailure then error('simulated mesh failure') end
      triangles=0
      for _,mesh in ipairs(lods[1]) do
        assert(#mesh.normals==testCache.vertex_count)
        triangles=triangles+#mesh.faces/3
        for _,f in ipairs(mesh.faces) do assert(f.v>=0 and f.v<#mesh.verts and f.u<#mesh.uvs) end
      end
    end}
end
local vector = {}
vector.__index = vector
function vec3(x,y,z)
  if type(x) == 'table' then x,y,z = x[1] or x.x, x[2] or x.y, x[3] or x.z end
  return setmetatable({x=x or 0,y=y or 0,z=z or 0}, vector)
end
vector.__add = function(a,b) return vec3(a.x+b.x,a.y+b.y,a.z+b.z) end
vector.__sub = function(a,b) return vec3(a.x-b.x,a.y-b.y,a.z-b.z) end
vector.__mul = function(a,b) return vec3(a.x*b,a.y*b,a.z*b) end
function vector:dot(b) return self.x*b.x+self.y*b.y+self.z*b.z end
function vector:cross(b) return vec3(self.y*b.z-self.z*b.y,self.z*b.x-self.x*b.z,self.x*b.y-self.y*b.x) end
function vector:length() return math.sqrt(self:dot(self)) end
function vector:normalize() local n=self:length(); self.x=self.x/n; self.y=self.y/n; self.z=self.z/n end
function vector:set(x,y,z) self.x,self.y,self.z=x,y,z end
angle = 0
function quat(q)
  return setmetatable({}, {__mul=function(_,v)
    return vec3(math.cos(angle)*v.x + math.sin(angle)*v.z, v.y,
      -math.sin(angle)*v.x + math.cos(angle)*v.z)
  end})
end
function ColorF(...) return {...} end
color = ColorF
logs, spheres = {}, {}
function log(level, tag, message) table.insert(logs, {level,tag,message}) end
function dump(value) end
function jsonReadFile(path) if path=='/hotw/ac_preview.json' then return testCache end; return testProfiles end
matrix = {getColumn=function() return vec3(1,2,3) end, toQuatF=function() return {} end}
propObject = {getLiveTransformWorld=function() return matrix end}
vehicle = {
  getID=function() return 1 end,
  getPosition=function() return vec3(10,20,30) end,
  getDirectionVector=function() return vec3(0,-1,0) end,
  getDirectionVectorUp=function() return vec3(0,0,1) end,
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
  drawTriSolid=function(_,p,q,r,c) triangles=triangles+1; assert(p.x==p.x and q.y==q.y and r.z==r.z) end,
  drawLine=function() end
}
function frame() spheres = {}; triangles=0; mod.onPreRender(); return #spheres end
function near(a,b) assert(math.abs(a-b)<1e-8, tostring(a)..' != '..tostring(b)) end
''')
lua.globals().mod = lua.execute((source / 'mod/lua/ge/extensions/hotw.lua').read_text())
lua.execute('''
mod.onExtensionLoaded()
assert(frame()==3)
assert(not mod.diagnostics().armsFailed)
assert(triangles==testCache.triangle_count)
near(spheres[1].p.x,11); near(spheres[1].p.y,22); near(spheres[1].p.z,33)
near(spheres[2].p.x,10.81); near(spheres[3].p.x,11.19)
angle=math.pi/2; assert(frame()==3)
assert(triangles==testCache.triangle_count)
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
angle=0; resetProps(); assert(frame()==3); assert(triangles>0)
mod.setArmsEnabled(false); assert(frame()==3); assert(triangles==0)
mod.setArmsEnabled(true); assert(frame()==3); assert(triangles>0)
for _,degrees in ipairs({-60,-50,0,50,60}) do
  angle=math.rad(degrees); frame(); assert(triangles>0)
end
angle=math.rad(61); frame(); assert(triangles>0)
angle=0; frame(); assert(triangles>0)
local playback=require('hotw/posePlayback')
near(playback.unwrap(179,-179,179),181)
near(playback.unwrap(-179,179,-179),-181)
assert(playback.sample(testCache,1000)~=nil)
local a,b,t=playback.sample(testCache,0)
assert(a and b and t>=0 and t<=1)
-- Track steering even outside driver camera; do not wrap full turns to the neutral pose.
camera='orbit'; angle=math.rad(120); frame(); angle=math.rad(240); frame(); angle=math.rad(360); frame()
camera='driver'; frame(); assert(triangles>0); near(mod.diagnostics().preview.angleDeg,360)
-- Returning to center restores the original poses.
angle=math.rad(240); frame(); angle=math.rad(120); frame(); angle=0; frame(); assert(triangles>0)
local draw=debugDrawer.drawTriSolid
meshFailure=true
assert(frame()==3); assert(mod.diagnostics().armsFailed)
meshFailure=false; mod.reload(); assert(frame()==3); assert(triangles>0)
loaded=nil; unloadMode=nil
extensions={load=function(name) loaded=name end}
setExtensionUnloadMode=function(name,mode) assert(name=='hotw'); unloadMode=mode end
''')
lua.execute((source / 'mod/scripts/hotw/modScript.lua').read_text())
lua.execute("assert(loaded=='hotw' and unloadMode=='manual')")
print('PASS: LuaJIT syntax, original pose playback, render, angle unwrap, camera, reset, marker fallback and recovery.')
