# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Migration, rollback, independent saves and model/wheel ownership."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
function deepcopy(v) if type(v)~='table' then return v end local t={} for k,x in pairs(v) do t[k]=deepcopy(x) end return t end
local files,writes,fail={},0,nil
function jsonReadFile(p) return deepcopy(files[p]) end
function jsonWriteFile(p,v) writes=writes+1;if p==fail then error('simulated write failure') end;files[p]=deepcopy(v) end
FS={directoryCreate=function() end,removeFile=function(_,p) files[p]=nil end}
local store=require('hotw/calibrationFiles')
local root='/settings/hotw/'
local hand={position={.01,.02,.03},rotation={1,2,3}}
local body={position={.02,.03,-.1},rotation={2,-3,4},natural=true,bend=.12,elbowWidth=.05}
local legacy={schema=3,wheels={known={L=hand,R=hand,arms=body},shared={L=hand,R=hand,arms=body}},custom='keep'}
files['/hotw/wheelCatalog.json']={wheels={{key='known',vehicles={'carA'}},{key='shared',vehicles={'carA','carB'}}}}
files[root..'wheels.json']=deepcopy(legacy)
local feet={poses={custom={position={.1,0,0},rotation={1,2,3}}},surfaces={legacy='keep'},custom=123}
files[root..'pedals.json']=deepcopy(feet)
local hands=store.get('hands');assert(not hands.wheels.known.arms and hands.custom=='keep')
assert(store.same(store.get('body').vehicles['/vehicles/carA/'],body))
assert(store.same(store.get('feet'),feet))
assert(store.same(files[root..'migration-backup/wheels.json'],legacy))
assert(store.same(files[root..'migration-backup/pedals.json'],feet))
assert(not files[root..'wheels.json'] and not files[root..'pedals.json'])
local count=writes;store.clear();store.get('hands');store.get('feet');assert(writes==count,'Migration repeated')
assert(store.same(store.bodyFor('/vehicles/carB/','shared'),body))
local bound=writes;store.bodyFor('/vehicles/carB/','other');assert(writes==bound,'Switching wheels may not write body settings')
local before=deepcopy(files[root..'hands.json']);local next=deepcopy(store.get('body'))
next.vehicles['/vehicles/carB/'].position[3]=-.2;store.save('body',next)
assert(store.same(files[root..'hands.json'],before),'Body save changed hands')
assert(store.get('body').vehicles['/vehicles/carA/'].position[3]==-.1,'Body changed another model')
local current=deepcopy(files[root..'body.json']);fail=root..'body.json'
next.vehicles['/vehicles/carB/'].position[3]=-.3
assert(not pcall(store.save,'body',next));assert(store.same(files[root..'body.json'],current),'Save failure lost the previous file')
fail=nil
-- Partial migration must roll back all replacements and retain both sources.
files={[root..'wheels.json']=deepcopy(legacy),[root..'pedals.json']=deepcopy(feet)}
store.clear();fail=root..'body.json';store.get('hands')
assert(not files[root..'hands.json'] and not files[root..'body.json'])
assert(store.same(files[root..'wheels.json'],legacy) and store.same(files[root..'pedals.json'],feet))
fail=nil;store.save('hands',deepcopy(store.get('hands')))
assert(files[root..'hands.json'] and files[root..'body.json'] and files[root..'feet.json'])
assert(not files[root..'wheels.json'] and not files[root..'pedals.json'])
-- A new-format profile wins when an old file is restored alongside it.
files[root..'wheels.json']=deepcopy(legacy);files[root..'hands.json'].wheels.known.L.position[1]=.09
store.clear();assert(store.get('hands').wheels.known.L.position[1]==.09)
-- The same pedal keeps one calibration across vehicle models. An explicit
-- shared-pedal edit wins over old car-specific aliases during migration.
files={[root..'pedals.json']={poses={
  ['/vehicles/carA/::gas::throttle']={position={.01,0,0},rotation={0,0,0}},
  ['/vehicles/carB/::gas::throttle']={position={.02,0,0},rotation={0,0,0}},
  ['gas::throttle']={position={.03,0,0},rotation={0,0,0}}
},custom='keep'}}
store.clear();local shared=store.get('feet')
assert(shared.poses['gas::throttle'].position[1]==.03 and shared.custom=='keep')
assert(not shared.poses['/vehicles/carA/::gas::throttle'] and not shared.poses['/vehicles/carB/::gas::throttle'])
assert(files[root..'migration-backup/pedals.json'].poses['/vehicles/carA/::gas::throttle'])
-- Also upgrade a feet.json created by an interim build, once.
files={[root..'feet.json']={poses={['/vehicles/carA/::brake::brake']={position={.04,0,0},rotation={0,0,0}}}}}
store.clear();assert(store.get('feet').poses['brake::brake'].position[1]==.04)
assert(files[root..'feet.json'] and files[root..'migration-backup/feet-vehicle-keys.json'])
local once=writes;store.clear();store.get('feet');assert(writes==once)
''')
print('PASS: verified migration/backups, no repeat writes, shared-wheel association, per-car bodies, separate saves, rollback and existing-file priority.')
