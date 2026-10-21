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
local pose={position={.01,-.02,.03},rotation={5,-6,7}}
assert(settings.preview(id,{lever=pose}).success)
assert(settings.open().session==id,'Reopening replaced the rollback snapshot')
assert(settings.close(id,false).success and settings.current().position[1]==0 and writes==0)
id=settings.open().session;settings.preview(id,{lever=pose})
-- A wheel save performed while the lever editor is open must survive.
files[root..'hands.json'].wheels.second={custom=18}
assert(settings.close(id,true).success)
local doc=files[root..'hands.json']
assert(doc.custom=='preserve' and doc.wheels.shared.custom==17 and doc.wheels.second.custom==18)
assert(store.same(doc.shifters.console_knob,pose))
assert(files[root..'body.json'].vehicles.car.position[3]==-.1 and not files[root..'feet.json'])
local count=writes
settings.detach();store.clear();settings.bind('console_knob',7,'L')
assert(settings.state().hasSavedConfiguration and store.same(settings.current(),pose) and writes==count)
assert(not settings.preview(id,{lever=pose}).success,'Old session remained valid')
id=settings.open().session;assert(settings.reset(id).success)
settings.close(id,false);assert(store.same(settings.current(),pose),'Cancel did not restore saved grip')
id=settings.open().session
local invalid={position={0/0,0,0},rotation={0,0,0}}
assert(not settings.preview(id,{lever=invalid}).success and store.same(settings.current(),pose))
invalid.position={.6,0,0};assert(not settings.preview(id,{lever=invalid}).success)
settings.reset(id);fail=true;assert(not settings.close(id,true).success and settings.editing())
fail=false;settings.close(id,false);assert(store.same(files[root..'hands.json'].shifters.console_knob,pose))
id=settings.open().session;settings.bind('different_knob',7,'R')
assert(not settings.editing() and not settings.close(id,true).success and settings.current().position[1]==0)
id=settings.open().session;vehicle=nil
assert(not settings.preview(id,{lever=pose}).success and not settings.state().available)
settings.detach()
''')
print('PASS: shared shifter identity, save/reload, wheel preservation, cancel/reset, invalid/stale edits and save failure rollback')
