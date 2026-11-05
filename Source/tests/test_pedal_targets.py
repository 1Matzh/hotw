# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Direct native targets, custom mesh IDs, input aliases, late handles and no clutch."""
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
function jsonReadFile(path) if path:match('^/settings/') then return nil end;return {pedals={}} end
package.preload['hotw/pedalGeometry']=function() error('Runtime may not load geometry discovery') end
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
assert(not first.L and first.R.mesh=='custom_gas' and first.R.position[3]==.2 and not first.hasClutch,'Unknown prop must work without mesh measurements')
data.props[1].hotwPedalContact=contact;data.props[2].hotwPedalContact=contact;targets.reset()
local ready=targets.update(vehicle,data,vec3(),rotation,.2)
assert(ready.R.mesh=='custom_gas' and ready.R.position[3]==0)
for i=1,100 do targets.update(vehicle,data,vec3(),rotation,.02) end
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
-- A native handle can arrive after vdata. Wait cheaply, then bind its frame.
props[1]=nil;targets.reset();targets.update(vehicle,data,vec3(),rotation,.2)
for i=1,100 do targets.update(vehicle,data,vec3(),rotation,.02) end
props[1]=native(-.1,0)
assert(targets.update(vehicle,data,vec3(),rotation,.25).R.mesh=='custom_gas','Late native prop did not become usable')
-- Heel-and-toe uses both native inputs, holding the brake toe and clutch.
data.props[3]={mesh='custom_clutch',func='clutch',pid=3,hotwPedalContact=contact}
props[3]=native(.2,1);targets.reset()
props[2]=native(.05,1)
targets.update(vehicle,data,vec3(),rotation,.25)
props[1]=native(-.1,1)
local previous=0
for i=1,9 do
  local feet=targets.update(vehicle,data,vec3(),rotation,.02)
  local h=assert(feet.R.heelToe)
  assert(h.weight>previous and h.weight<=1);previous=h.weight
  assert(feet.R.position[1]==.05 and h.position[1]==-.1,'Toe must remain at brake while heel aims at throttle')
  assert(feet.L.position[1]==.2 and not feet.L.heelToe,'Clutch must remain independent')
end
assert(math.abs(previous-1)<1e-9)
props[1]=native(-.1,.02)
assert(targets.update(vehicle,data,vec3(),rotation,.02).R.heelToe.weight==1,'Input hysteresis')
props[1]=native(-.1,0)
local returning=targets.update(vehicle,data,vec3(),rotation,.08).R.heelToe.weight
assert(returning>0 and returning<1)
props[1]=native(-.1,1)
assert(targets.update(vehicle,data,vec3(),rotation,0).R.heelToe.weight==returning,'Reversal must be continuous')
targets.update(vehicle,data,vec3(),rotation,.25)
-- Paused replay must hold the heel rotation, including real time advancing.
core_replay={state={state='playback',loadedFile='heeltoe',positionSeconds=1}}
targets.update(vehicle,data,vec3(),rotation,.02)
core_replay.state.positionSeconds=1.08
local paused=targets.update(vehicle,data,vec3(),rotation,.02).R.heelToe.weight
assert(targets.update(vehicle,data,vec3(),rotation,.1,.1).R.heelToe.weight==paused)
core_replay.state.positionSeconds=.5
local sought=targets.update(vehicle,data,vec3(),rotation,0).R
assert(sought.mesh=='custom_brake' and not sought.heelToe,'Seek must clear the previous transition')
core_replay=nil
targets.update(vehicle,data,vec3(),rotation,.25)
local settings=require('hotw/pedalSettings');local selected=settings.selected
settings.selected=function()return 'brake'end
assert(not targets.update(vehicle,data,vec3(),rotation,.25).R.heelToe,'Editing must show the independent pedal pose')
settings.selected=selected
targets.update(vehicle,data,vec3(),rotation,.25)
props[2]=nil
assert(not targets.update(vehicle,data,vec3(),rotation,.02).R.heelToe,'Missing brake must not rotate an accelerator-only foot')
props[2]=native(.05,1);targets.update(vehicle,data,vec3(),rotation,.25)
props[1]=native(-.1,0)
assert(not targets.update(vehicle,data,vec3(),rotation,.25).R.heelToe,'Brake-only pose must be restored')
props[1]=native(-.1,1);props[2]=native(.05,0)
local gas=targets.update(vehicle,data,vec3(),rotation,.25).R
assert(gas.mesh=='custom_gas' and not gas.heelToe,'Throttle-only pose must be restored')
-- Calibrating a diagonal accelerator stance must not rotate the physical
-- pedal axis used by heel-and-toe. Cover a saved contact as well as Euler.
local originalCalibration=settings.calibration
settings.calibration=function(key)
  if key=='custom_gas::throttle' then
    return {position={0,0,0},rotation={0,0,40},contact={position={0,0,-.2},normal={0,1,0},forward={.6,0,.8}}}
  end
  return originalCalibration(key)
end
targets.reset();props[2]=native(.05,1)
local combined=targets.update(vehicle,data,vec3(),rotation,.25)
assert(math.abs(combined.pads.throttle.forward[1])>.1,'Fixture needs a rotated accelerator foot')
assert(math.abs(combined.R.heelToe.forward[1])<1e-9 and combined.R.heelToe.forward[3]==1,
  'Heel contact must use the physical pedal axis, independent of saved shoe rotation')
settings.calibration=originalCalibration
-- A binary clutch prop jump is eased, including release and rapid reversal.
local samples={}
for _,fps in ipairs({30,60,144})do
 targets.reset();props[3]=native(.2,0)
 local first=targets.update(vehicle,data,vec3(),rotation,0).L.position[1]
 props[3]=native(.35,1)
 assert(targets.update(vehicle,data,vec3(),rotation,0).L.position[1]==first,'Zero simulation time advanced clutch')
 local previous=first
 for i=1,fps/2 do
  local x=targets.update(vehicle,data,vec3(),rotation,1/fps).L.position[1]
  assert(x>=previous and x<.350001,'Clutch overshot or moved backwards')
  if i==1 then assert(x>.2 and x<.27,'Clutch still snaps on the first frame')end
  previous=x
 end
 samples[#samples+1]=previous
 assert(math.abs(previous-.35)<1e-6,'Clutch did not reach the live pedal')
 props[3]=native(.2,0)
 local mid=targets.update(vehicle,data,vec3(),rotation,.04).L.position[1]
 assert(mid>.2 and mid<.35,'Clutch release snapped')
 props[3]=native(.35,1)
 assert(targets.update(vehicle,data,vec3(),rotation,0).L.position[1]==mid,'Clutch reversal snapped')
end
assert(math.abs(samples[1]-samples[3])<1e-10,'Clutch response depends on frame rate')
-- Vehicle translation is not part of the smoothing state.
local before=targets.update(vehicle,data,vec3(),rotation,0).L.position[1]
local getPosition=vehicle.getPosition
vehicle.getPosition=function()return vec3(100,30,4)end
assert(math.abs(targets.update(vehicle,data,vec3(100,30,4),rotation,0).L.position[1]-before)<1e-10,'Clutch lagged behind vehicle motion')
vehicle.getPosition=getPosition
settings.selected=function()return 'clutch'end;props[3]=native(.2,0)
assert(targets.update(vehicle,data,vec3(),rotation,.02).L.position[1]==.2,'Clutch smoothing interferes with calibration')
settings.selected=selected
''')
print('PASS: native targets, transfers, heel-and-toe, replay/editor isolation, late handles and physical pedal axes independent of saved shoe calibration.')
