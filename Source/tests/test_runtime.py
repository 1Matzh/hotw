# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.globals().commonPath=str(root/'mod/lua/common').replace('\\','/')
lua.execute('''
package.path=commonPath..'/?.lua;'..package.path
reportWrites=0
function jsonWriteFile(path,value) report=value; reportWrites=reportWrites+1 end
function jsonReadFile(path) return report end
function log() end
function deepcopy(t) if type(t)~='table' then return t end local c={} for k,v in pairs(t) do c[k]=deepcopy(v) end return c end
function loadJsonMaterialsFile() end
FS={findFiles=function() return {} end,directoryExists=function() return false end}
wheel={mesh='pickup_steeringwheel',func='steering',idRef=1,idX=2,idY=3,baseRotation={x=-90,y=-90,z=0},rotation={x=0,y=1,z=0},translation={x=0,y=0,z=0},baseTranslation={x=-.05,y=0,z=0}}
local directories={'/vehicles/pickup/','/vehicles/common/'}
ioCtx={preloadedDirs=directories}
data={props={[0]=wheel},directoriesLoaded=directories}
visible=false
prop={setAlpha=function(_,v) alpha=v end,setVisible=function(_,v) visible=v end}
copiedAnchor=nil
prop.setBaseTranslationGlobal=function(_,v) copiedAnchor=v end
prop.update=function() end
wheel.pid=8
local nativeWheel={getBaseTranslationGlobal=function() return 'native wheel mesh pivot' end}
vehicle={getID=function() return 42 end,getProp=function(_,id) if id==8 then return nativeWheel end assert(id==7); return prop end}
be={getObjectByID=function(_,id) assert(id==42); return vehicle end}
''')
lua.globals().mod=lua.execute((root/'mod/lua/common/hotw/previewRenderer.lua').read_text())
lua.execute('''
mod.load(); mod.inject(nil,42,data)
local arms=data.props[1]
assert(arms.mesh=='hotw_arms_prop' and arms.idRef==wheel.idRef)
assert(arms.baseTranslation.x==-.05 and arms.baseRotation.y==-90)
assert(arms.rotation.y==0 and wheel.rotation.y==1)
assert(data.directoriesLoaded[3]=='/hotw/')
assert(#ioCtx.preloadedDirs==2 and ioCtx.preloadedDirs~=data.directoriesLoaded,'Mesh paths must not mutate the JBeam context')
assert(data.props[2].hotwReplaySignal==1)
mod.inject(nil,42,data); assert(data.props[3]==nil and #data.directoriesLoaded==3)
arms.pid=7
for i=1,200 do mod.draw(vehicle,data,nil,nil,nil,true) end
assert(reportWrites==0,'Normal rendering must not write obsolete capability reports')
assert(not visible and alpha==0)
assert(copiedAnchor=='native wheel mesh pivot','Copy the source mesh pivot rather than the neutral mesh origin')
mod.hide(); assert(not visible)
mod.draw(vehicle,data,nil,nil,nil,false); assert(not visible)
-- Traffic resets must not invalidate the current vehicle binding.
local clears=0
local actor=require('hotw/animatedActor')
local originalClear=actor.clear
actor.clear=function() clears=clears+1; originalClear() end
local before=mod.diagnostics().status
for i=100,200 do mod.reset(i); mod.vehicleSwitched(i,i+1,1) end
assert(mod.diagnostics().status==before and clears==0)
mod.reset(42); assert(clears==0,'Reset must reuse the loaded scene model'); mod.clear(); assert(clears==1)
local custom={props={[0]={mesh='unknown',func='steering'}}}
mod.inject(nil,43,custom); assert(custom.props[1].mesh=='hotw_arms_prop')
local ambiguous={props={[0]=wheel,[1]=deepcopy(wheel)}}
mod.inject(nil,44,ambiguous); assert(ambiguous.props[2].mesh=='hotw_arms_prop','Duplicate wheel props must not block injection')
local multi={props={[0]={mesh='etk800_paddles',func='steering',idRef=99},[1]={mesh='etk800_steer',func='steering',idRef=17}}}
mod.inject(nil,45,multi); assert(multi.props[2].idRef==17,'Bind the wheel, not its paddle shifters')
local shaft={props={[0]={mesh='sunburst2_steering_column',func='steering'}}}
mod.inject(nil,46,shaft); assert(shaft.props[1]==nil,'A column alone is not a wheel')
''')
print('PASS: native cabin-node binding, idempotent injection, unchanged steering, helper suppression and lifecycle.')

