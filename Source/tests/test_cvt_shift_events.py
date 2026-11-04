# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""CVT selector gestures, including P/N with the same numeric gear index."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.globals().observerSource=(root/'mod/lua/vehicle/extensions/hotw/shiftEvents.lua').read_text(encoding='utf-8')
lua.execute('''
local events,calls={},0
local gearbox={type='cvtGearbox',gearRatio=3.5}
powertrain={getDevicesByCategory=function()calls=calls+1;return {gearbox}end}
electrics={values={gearIndex=0,gear='N'}}
obj={getID=function()return 42 end,queueGameEngineLua=function(_,code)if code:find("onShiftEvent",1,true)then events[#events+1]=code end end}
local observer=assert(loadstring(observerSource))()
local function countStarts()
 local n=0;for _,code in ipairs(events)do if code:find("'begin'",1,true)then n=n+1 end end;return n
end
observer.renew();observer.updateGFX(.01);assert(#events==0,'Spawn moved the hand')
for _,mode in ipairs({'D','S','D','N','R','P','N','D','P'})do
 local before=countStarts()
 electrics.values.gear=mode;electrics.values.gearIndex=(mode=='D'or mode=='S')and 1 or mode=='R'and -1 or 0
 observer.updateGFX(.01)
 assert(countStarts()==before+1,'CVT selector did not animate: '..mode)
 assert(events[#events]:find("'lever'",1,true),'CVT selector used paddles')
 for i=1,40 do observer.updateGFX(.01)end
 assert(countStarts()==before+1,'CVT selection generated a repeated reach')
end
observer.renew();electrics.values.gear='D';electrics.values.gearIndex=1;observer.updateGFX(.01)
local before=countStarts()
for i=1,200 do
 gearbox.gearRatio=1+i*.01;electrics.values.cvtRatio=gearbox.gearRatio
 observer.updateGFX(.01)
end
assert(countStarts()==before,'Continuous CVT ratio changes moved the hand')
assert(calls==1,'Gearbox discovery repeated during driving')
electrics.values.gear='S1';electrics.values.gearIndex=2;observer.updateGFX(.01)
before=countStarts()
for i=2,6 do
 electrics.values.gear='S'..i;electrics.values.gearIndex=i+1;observer.updateGFX(.01)
end
assert(countStarts()==before,'CVT Sport simulated ratios generated paddle/lever gestures')
observer.onReset();observer.renew();observer.updateGFX(.01)
assert(countStarts()==before,'Reset moved the hand')
observer.updateGFX(6);electrics.values.gear='R';electrics.values.gearIndex=-1;observer.updateGFX(.01)
assert(countStarts()==before,'Expired observer still animates')
observer.renew();observer.updateGFX(.01)
assert(countStarts()==before,'Resuming the observer replayed an old selector change')
''')
print('PASS: CVT P/R/N/D/S, equal-index P/N, one gesture per selection, continuous and Sport ratio suppression, reset/lease and single discovery')
