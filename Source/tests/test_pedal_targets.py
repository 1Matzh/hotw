"""Late geometry, custom mesh IDs, input aliases, cache reuse and no clutch."""
from pathlib import Path
import sys,json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local vector={};vector.__index=vector
function vec3(x,y,z) if type(x)=='table' then x,y,z=x[1],x[2],x[3] end;return setmetatable({x=x or 0,y=y or 0,z=z or 0},vector) end
function vector.__add(a,b) return vec3(a.x+b.x,a.y+b.y,a.z+b.z) end
function vector.__sub(a,b) return vec3(a.x-b.x,a.y-b.y,a.z-b.z) end
function vector.__unm(a) return vec3(-a.x,-a.y,-a.z) end
function vector:squaredLength() return self.x^2+self.y^2+self.z^2 end
rotation=setmetatable({}, {__mul=function(_,v) return v end})
function rotation:inversed() return self end
function quat() return rotation end
function quatFromDir() return rotation end
FS={fileExists=function() return false end}
function jsonReadFile() return {pedals={}} end
local discovered,revision,requests={},0,0
package.loaded['hotw/pedalGeometry']={request=function(data,wanted) requests=requests+1;assert(wanted.custom_gas and wanted.custom_brake);return discovered end,revision=function() return revision end,clear=function() end}
local targets=require('hotw/pedalTargets')
local contact={position={0,0,-.2},normal={0,1,0},forward={0,0,1}}
local function native(x,value)
  local matrix={getColumn=function() return vec3(x,-.4,.2) end,toQuatF=function() return {} end}
  return {getLiveTransformWorld=function() return matrix end,getDataValue=function() return value end}
end
local props={native(-.1,0),native(.05,0)}
local vehicle={getID=function() return 1 end,getPosition=function() return vec3(0,0,0) end,getProp=function(_,id) return props[id] end,getDirectionVector=function() return vec3(0,-1,0) end,getDirectionVectorUp=function() return vec3(0,0,1) end}
local data={vehicleDirectory='/vehicles/custom/',props={{mesh='custom_gas',func='throttle_input',pid=1},{mesh='custom_brake',func='brake',pid=2},{mesh='brake_light',func='brake',pid=3},{mesh='clutch_pedal',func='clutch',pid=4,hidden=true}}}
assert(targets.candidate(data.props[3])==nil)
local first=targets.update(vehicle,data,vec3(),rotation,.02)
assert(not first.L and not first.R and not first.hasClutch)
discovered.custom_gas=contact;discovered.custom_brake=contact;revision=1
local ready=targets.update(vehicle,data,vec3(),rotation,.2)
assert(ready.R.mesh=='custom_gas' and ready.R.position[3]==0)
local count=requests
for i=1,100 do targets.update(vehicle,data,vec3(),rotation,.02) end
assert(requests==count,'Normal rendering rescanned custom meshes')
props[2]=native(.05,1)
local previous=ready.R.position[1]
local samples={}
for i=1,12 do
  local foot=targets.update(vehicle,data,vec3(),rotation,.02).R
  assert(foot.position[1]>=previous and foot.position[1]<=.05)
  samples[i]=foot.position[1]-previous;previous=foot.position[1]
end
assert(samples[1]<samples[6] and samples[12]<samples[6],'Transfer must ease in and out')
assert(targets.update(vehicle,data,vec3(),rotation,.02).R.mesh=='custom_brake')
props[2]=native(.05,0)
assert(targets.update(vehicle,data,vec3(),rotation,.25).R.mesh=='custom_gas')
-- Rapid reversal starts at the current pose, rather than snapping endpoints.
props[2]=native(.05,1)
local mid=targets.update(vehicle,data,vec3(),rotation,.1).R.position[1]
props[2]=native(.05,0)
local reversed=targets.update(vehicle,data,vec3(),rotation,0).R.position[1]
assert(math.abs(mid-reversed)<1e-9)
assert(targets.update(vehicle,data,vec3(),rotation,.25).R.mesh=='custom_gas')
-- A paused replay holds its phase; seeking initializes at the recorded pedal.
core_replay={state={state='playback',loadedFile='test',positionSeconds=1}}
targets.update(vehicle,data,vec3(),rotation,.02)
props[2]=native(.05,1);core_replay.state.positionSeconds=1.1
local paused=targets.update(vehicle,data,vec3(),rotation,.02).R.position[1]
assert(targets.update(vehicle,data,vec3(),rotation,.1).R.position[1]==paused)
core_replay.state.positionSeconds=4
assert(targets.update(vehicle,data,vec3(),rotation,.02).R.mesh=='custom_brake')
core_replay=nil;props[2]=native(.05,0)
targets.reset()
assert(targets.update(vehicle,data,vec3(),rotation,.2).R.mesh=='custom_gas')
assert(requests==count+1,'Reset did not reuse the existing contact cache')
''')
print('PASS: custom props, discovery arriving later, brake/return, hidden clutch and cached reset.')
