"""Wheel identity, storage, validation and switching; no game/filesystem mutation."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute(r'''
function deepcopy(t) if type(t)~='table' then return t end local r={} for k,v in pairs(t) do r[k]=deepcopy(v) end return r end
local disk={}
function jsonReadFile(p) return deepcopy(disk[p]) end
function jsonWriteFile(p,v) disk[p]=deepcopy(v) end
function readFile(p) return disk[p] end
function writeFile(p,v) disk[p]=v end
FS={directoryCreate=function() end}
local wheel={func='steering',pid=1,partOrigin='shared_wheel',mesh='wheel_mesh'}
local vehicle=1
be={getPlayerVehicle=function() return {getID=function() return vehicle end} end}
core_vehicle_manager={getVehicleData=function() return {vdata={props={wheel}}} end}
local builds=0
package.loaded['hotw/clipIK']={build=function(c) builds=builds+1; return '<dae>'..builds..'</dae>',{maxReachError=0} end}
local selected
package.loaded['hotw/animatedActor']={setAsset=function(a) selected=a end}
local m=require('hotw/wheelSettings')
local initial=m.state(); assert(initial.available)
local key=initial.key
local cfg=deepcopy(initial.values); cfg.L.position[1]=.02; cfg.R.rotation[3]=5
assert(m.apply(key,cfg,true).success)
assert(m.state().values.L.position[1]==.02)
vehicle=99; assert(m.state().key==key,'Identity must not depend on vehicle ID')
local b=builds; m.activate(key); m.activate(key); assert(builds==b,'No rebake during render')
local saved=disk['/settings/hotw/wheels.json']; assert(saved.wheels[key].R.rotation[3]==5)
wheel.partOrigin='other_wheel'; wheel.mesh='other_mesh'
local other=m.state(); assert(other.key~=key and other.values.L.position[1]==0)
assert(not m.apply(key,cfg,true).success,'Reject stale menu')
local bad=deepcopy(cfg); bad.L.position[1]=math.huge
assert(not m.apply(other.key,bad,true).success)
assert(not disk['/settings/hotw/wheels.json'].wheels[other.key])
assert(m.apply(other.key,cfg,true).success)
assert(disk['/settings/hotw/wheels.json'].wheels[key],'Keep other wheel profiles')
-- Simulate extension/session restart, then a different vehicle with the same wheel.
package.loaded['hotw/wheelSettings']=nil; m=require('hotw/wheelSettings')
wheel.partOrigin='shared_wheel'; wheel.mesh='wheel_mesh'
assert(m.state().values.L.position[1]==.02,'Restore saved values')
assert(m.restore(key).success and m.state().values.L.position[1]==0)
assert(disk['/settings/hotw/wheels.json'].wheels[key].L.position[1]==.02,'Preview reset must not overwrite saved profile')
''')
print('PASS: wheel identity, independent profiles, persistence, stale-menu rejection, numeric limits and no per-frame bake.')
