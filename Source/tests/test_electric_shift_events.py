# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Direct-drive electric selector transactions without a gearbox device."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.globals().source=(root/'mod/lua/vehicle/extensions/hotw/shiftEvents.lua').read_text(encoding='utf-8')
lua.execute('''
local messages={};local reads=0;local engines=0
powertrain={getDevicesByCategory=function(category)
 reads=reads+1;if category=='engine'then engines=engines+1;return {{type='electricMotor'},{type='electricMotor'}}end;return {}end}
electrics={values={gearIndex=0,gear='P'}}
obj={getID=function()return 42 end,queueGameEngineLua=function(_,s)messages[#messages+1]=s end}
local observer=assert(loadstring(source))()
local function starts()local n=0;for _,s in ipairs(messages)do if s:find("'begin'",1,true)then n=n+1 end end;return n end
observer.renew();observer.updateGFX(.01);assert(starts()==0)
for _,mode in ipairs({'N','D','N','R','P','N'})do
 local before=starts();electrics.values.gear=mode;electrics.values.gearIndex=mode=='D'and 1 or mode=='R'and -1 or 0
 observer.updateGFX(.01);assert(starts()==before+1,'Missing electric selector '..mode)
 assert(messages[#messages]:find("'lever'",1,true),'Electric selector was treated as paddle')
 assert(electrics.values.hotwShiftReplay>0,'Electric transaction not recordable')
 for i=1,30 do observer.updateGFX(.01)end
 assert(starts()==before+1,'Electric selection repeated')
end
observer.renew();electrics.values.gear='D';electrics.values.gearIndex=1;observer.updateGFX(.01)
local before=starts()
for i=1,200 do electrics.values.motorRPM=i*50;electrics.values.regenStrength=i%4;observer.updateGFX(.01)end
assert(starts()==before and reads==2 and engines==1,'Acceleration/regen animates selector or powertrain is repeatedly scanned')
observer.onReset();observer.renew();observer.updateGFX(.01);assert(starts()==before,'Reset generated electric selection')
observer.updateGFX(6);electrics.values.gear='R';electrics.values.gearIndex=-1;observer.updateGFX(.01);assert(starts()==before,'Expired observer emitted')
-- A hybrid with an ordinary gearbox continues using that gearbox exclusively.
powertrain.getDevicesByCategory=function(category)assert(category=='gearbox','Hybrid unnecessarily scanned motors');return {{type='automaticGearbox'}}end
observer.onReset();observer.renew();observer.updateGFX(.01)
''')
print('PASS: electric P/R/N/D including equal-index P/N, recordable lever gestures, no motor/regen phantom shifts, cached discovery, lease/reset and hybrid gearbox priority.')
