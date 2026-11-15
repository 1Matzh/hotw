# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Shifter calibration leases, verified persistence and shared hands ownership."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
function deepcopy(v)if type(v)~='table' then return v end;local r={};for k,x in pairs(v)do r[k]=deepcopy(x)end;return r end
local root='/settings/hotw/'
local files={[root..'hands.json']={schema=1,wheels={shared={custom=17}},custom='preserve'},
 [root..'body.json']={vehicles={car={position={0,0,-.1}}}}}
local writes,fail=0,false
function jsonReadFile(p)return deepcopy(files[p])end
function jsonWriteFile(p,v)if fail then return false end;writes=writes+1;files[p]=deepcopy(v)end
FS={directoryCreate=function()end,removeFile=function(_,p)files[p]=nil end}
local vehicle={getID=function()return 7 end}
be={getPlayerVehicle=function()return vehicle end}
local store=require('hotw/calibrationFiles');local settings=require('hotw/leverSettings')
assert(not settings.state().available)
settings.bind('console_knob',7,'R')
assert(settings.state().available and not settings.state().hasSavedConfiguration and writes==0)
local id=settings.open().session;assert(id and settings.editing())
local shifts=require('hotw/shiftAnimation')
assert(shifts.step(0,false,false).R.clip=='lever','Disabled driving gestures blocked manual lever preview')
assert(settings.setActive(id,false).success and not settings.editing()and settings.state().session==id)
assert(not shifts.step(0,false,false).R.clip,'Suspended lever preview kept controlling the hand')
assert(settings.setActive(id,true).success and settings.editing(),'Suspended editor could not resume')
local pose={position={.01,-.02,.03},rotation={5,-6,7},closure=.35}
assert(settings.preview(id,{lever=pose}).success)
assert(settings.open().session==id,'Reopening replaced the rollback snapshot')
assert(settings.close(id,false).success and settings.current().position[1]==0 and writes==0)
id=settings.open().session;settings.preview(id,{lever=pose})
-- A wheel save performed while the lever editor is open must survive.
files[root..'hands.json'].wheels.second={custom=18}
assert(settings.close(id,true).success)
local doc=files[root..'hands.json']
assert(doc.custom=='preserve' and doc.wheels.shared.custom==17 and doc.wheels.second.custom==18)
assert(store.same(doc.shifters.console_knob.R,pose) and not doc.shifters.console_knob.L)
assert(files[root..'body.json'].vehicles.car.position[3]==-.1 and not files[root..'feet.json'])
local count=writes
settings.detach();store.clear();settings.bind('console_knob',7,'L')
assert(not settings.state().hasSavedConfiguration and settings.current().position[1]==0 and writes==count,'Right-hand grip leaked into left hand')
local left={position={-.04,.05,.06},rotation={-7,8,-9},closure=-.6}
local leftId=settings.open().session;settings.preview(leftId,{lever=left});settings.close(leftId,true)
assert(store.same(files[root..'hands.json'].shifters.console_knob.R,pose),'Left save overwrote right hand')
settings.detach();store.clear();settings.bind('console_knob',7,'L')
assert(settings.state().hasSavedConfiguration and store.same(settings.current(),left))
settings.bind('console_knob',7,'R');assert(store.same(settings.current(),pose))
assert(not settings.preview(id,{lever=pose}).success,'Old session remained valid')
id=settings.open().session;assert(settings.reset(id).success)
settings.close(id,false);assert(store.same(settings.current(),pose),'Cancel did not restore saved grip')
id=settings.open().session
local opened=deepcopy(settings.current())
local invalid={position={0/0,0,0},rotation={0,0,0}}
assert(not settings.preview(id,{lever=invalid}).success and store.same(settings.current(),opened))
invalid.position={.6,0,0};assert(not settings.preview(id,{lever=invalid}).success)
settings.reset(id);fail=true;assert(not settings.close(id,true).success and settings.editing())
fail=false;settings.close(id,false);assert(store.same(files[root..'hands.json'].shifters.console_knob.R,pose))
-- Preserve an early unlabelled grip on the right; a left save migrates it
-- without writing or applying the old pose when the left hand first loads.
files[root..'hands.json'].shifters.old_knob=deepcopy(pose);store.clear()
local previousWrites=writes
settings.bind('old_knob',7,'L');assert(not settings.state().hasSavedConfiguration and writes==previousWrites)
id=settings.open().session;settings.preview(id,{lever=left});settings.close(id,true)
local migrated=files[root..'hands.json'].shifters.old_knob
assert(store.same(migrated.R,pose) and store.same(migrated.L,left) and not migrated.position)
settings.bind('old_knob',7,'R');assert(settings.state().hasSavedConfiguration and store.same(settings.current(),pose))
id=settings.open().session;settings.bind('different_knob',7,'R')
assert(not settings.editing() and not settings.close(id,true).success and settings.current().position[1]==0)
id=settings.open().session;vehicle=nil
assert(not settings.preview(id,{lever=pose}).success and not settings.state().available)
settings.detach()
''')
print('PASS: shared shifter identity, save/reload, wheel preservation, cancel/reset, invalid/stale edits and save failure rollback')

lua.execute('''
local settings=require('hotw/leverSettings')
local p={position={0,0,0},rotation={10,-30,20},gripRotation={25,-179,-15}}
local clean=settings.validate(p)
assert(clean.rotation[2]==-30 and clean.gripRotation[2]==-179,'Legacy base/local grip not preserved')
be={getPlayerVehicle=function()return {getID=function()return 7 end}end}
settings.bind('grip_roundtrip',7,'R')
local id=settings.open().session;assert(settings.preview(id,{lever=p}).success)
assert(settings.close(id,true).success)
settings.detach();require('hotw/calibrationFiles').clear();settings.bind('grip_roundtrip',7,'R')
assert(settings.current().gripRotation[2]==-179 and settings.current().rotation[2]==-30,'Saved local grip did not reload')
p.gripRotation[2]=-181
assert(not pcall(settings.validate,p),'Invalid local grip accepted')
''')

lua.execute('''
local s=require('hotw/leverSettings')
s.bind('pickup_shifter_T',7,'R')
local id=s.open().session
local old={position={.007886990034982,.015,.025522816932876},rotation={0,88,0}}
assert(s.preview(id,{lever=old}).success and s.close(id,true).success)
s.detach();require('hotw/calibrationFiles').clear();s.bind('pickup_shifter_T',7,'R')
assert(s.current().rotation[2]==88,'Read-only bind modified stored calibration')
local shown=s.state().values.lever
assert(shown.rotation[2]==0 and shown.gripRotation[2]==88 and shown.position[3]==old.position[3],'Legacy twist not exposed on anatomical control')
id=s.open().session;assert(s.current().rotation[2]==0 and s.current().gripRotation[2]==88)
assert(s.close(id,false).success and s.current().rotation[2]==88,'Cancel did not preserve original representation')
id=s.open().session;assert(s.close(id,true).success)
s.detach();require('hotw/calibrationFiles').clear();s.bind('pickup_shifter_T',7,'R')
assert(s.current().rotation[2]==0 and s.current().gripRotation[2]==88,'Migrated twist did not persist')
print('PASS: saved pickup 88-degree twist, visible control, non-destructive read/cancel and explicit-save migration')
''')

lua.execute('''
local s=require('hotw/leverSettings');local store=require('hotw/calibrationFiles')
local read=jsonReadFile;local writes=jsonWriteFile
local grip={position={.02,.03,.04},rotation={0,0,0},gripRotation={10,90,20},closure=0}
function jsonReadFile(p)
 if p=='/hotw/handsDefaults.json' then return {schema=1,wheels={},shifters={bundled_knob={L=deepcopy(grip)}}}end
 return read(p)
end
package.loaded['hotw/leverSettings']=nil;s=require('hotw/leverSettings')
s.bind('bundled_knob',7,'L')
assert(s.state().hasDefaultConfiguration and not s.state().hasSavedConfiguration and store.same(s.current(),grip))
s.bind('bundled_knob',7,'R');assert(not s.state().hasDefaultConfiguration and s.current().position[1]==0)
s.bind('bundled_knob',7,'L');local id=s.open().session
local custom=deepcopy(grip);custom.position[1]=.07;s.preview(id,{lever=custom});s.close(id,true)
s.detach();store.clear();s.bind('bundled_knob',7,'L')
assert(s.state().hasSavedConfiguration and store.same(s.current(),custom),'Player override did not beat included grip')
''')
print('PASS: included shifter grips are hand-specific, read-only and overridden by player saves')

lua.execute('''
local read=jsonReadFile
local reference={position={.1,-.2,.3},rotation={0,0,0},gripRotation={20,75,-10},closure=0}
function jsonReadFile(p)
 if p=='/hotw/handsDefaults.json' then return {shifters={etkc_shifter_A={R=deepcopy(reference)},configured={L=deepcopy(reference)}}}end
 return read(p)
end
package.loaded['hotw/leverSettings']=nil
local s=require('hotw/leverSettings');local store=require('hotw/calibrationFiles')
s.bind('unconfigured_knob',7,'R')
assert(not s.state().hasSavedConfiguration and not s.state().hasDefaultConfiguration)
local right=s.current()
for i=1,3 do assert(right.position[i]==0 and right.rotation[i]==0)end
assert(right.gripRotation==nil,'Unknown lever borrowed ETK orientation')
s.bind('unconfigured_knob',7,'L')
assert(s.current().gripRotation==nil,'Unknown left lever borrowed mirrored ETK orientation')
local id=s.open().session;local custom=deepcopy(s.current());custom.position[1]=.123
assert(s.preview(id,{lever=custom}).success)
assert(s.reset(id).values.lever.position[1]==0 and s.current().gripRotation==nil)
assert(s.preview(id,{lever=custom}).success and s.close(id,true).success)
s.detach();store.clear();s.bind('unconfigured_knob',7,'L')
assert(s.state().hasSavedConfiguration and store.same(s.current(),custom),'Unconfigured grip replaced saved left calibration')
s.bind('configured',7,'L')
assert(s.state().hasDefaultConfiguration and store.same(s.current(),reference),'Automatic grip replaced shipped calibration')
id=s.open().session;s.preview(id,{lever=custom});s.reset(id)
assert(store.same(s.current(),reference),'Reset lost the included lever contact')
s.close(id,false)
''')
print('PASS: unknown levers retain unadjusted orientation on both hands, reset and shipped/user precedence.')
