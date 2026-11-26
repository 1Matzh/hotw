# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Driver clutch -> live hand state -> native replay codec, with real Lua modules."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.globals().observerSource=(root/'mod/lua/vehicle/extensions/hotw/shiftEvents.lua').read_text()
lua.execute('''
package.loaded['hotw/clipIK']={rigMath={}}
local editing,present,dot=false,true,1
package.loaded['hotw/leverSettings']={detach=function()end,bind=function()end,editing=function()return editing end}
package.loaded['hotw/shifterTarget']={reset=function()end,bind=function()end,position=function()end,key=function()return 'lever'end,isPresent=function()return present end,diagnostics=function()return {}end}
local vec={cross=function(self)return self end,dot=function()return dot end}
setmetatable(vec,{__sub=function()return vec end})
local raw,commands,messages=0,{},{}
local owner={getID=function()return 42 end,getDirectionVector=function()return vec end,getDirectionVectorUp=function()return vec end,getPosition=function()return vec end,
 queueLuaCommand=function(_,code)commands[#commands+1]=code end,getProp=function()return {getDataValue=function()return raw end}end}
local shifts=require('hotw/shiftAnimation');local replay=require('hotw/replayShifts')
extensions={hotw={onShiftEvent=shifts.event}}
obj={getID=function()return 42 end,queueGameEngineLua=function(_,code)messages[#messages+1]=code;assert(loadstring(code))()end}
local device,observer
local function setup(kind,clutch)
 core_replay={state={state='idle'}};present=true;editing=false
 device={type=kind or'manualGearbox'};powertrain={getDevicesByCategory=function()return {device}end}
 electrics={values={gearIndex=1,gear='1',clutch_input=0,isShifting=false}}
 shifts.reset();shifts.bind(owner,{},vec,clutch~=false);shifts.step(0,false,true)
 observer=assert(loadstring(observerSource))();observer.renew(clutch~=false);observer.updateGFX(.01)
 messages={}
end
local function tick(dt,n)
 for i=1,n or 1 do observer.renew();observer.updateGFX(dt);shifts.step(dt,false,true)end
end
local function starts()
 local count=0;for _,code in ipairs(messages)do if code:find("'prepare'",1,true)or code:find("'begin'",1,true)then count=count+1 end end
 return count
end
for _,side in ipairs({'R','L'})do
 dot=side=='R'and 1 or -1;setup()
 assert(commands[#commands]:find('renew(true,false)',1,true),'Renderer did not supply physical pedal availability')
 local count=shifts.diagnostics().events
 electrics.values.clutch_input=.7;tick(.03,9)
 local d=shifts.diagnostics();assert(d.leverSide==side and d.stage=='hold'and d.weight==1 and d.preparing,'Clutch did not reach the lever before the gear changed')
 -- Longer than both the old shift timeout and a complete observer lease.
 tick(.05,160);assert(shifts.diagnostics().stage=='hold'and shifts.diagnostics().weight==1,'A held clutch returned the hand early')
 assert(shifts.diagnostics().events==count+1,'Preparation generated repeated reaches')
 electrics.values.clutch_input=0;tick(.01,50)
 assert(not shifts.diagnostics().left and not shifts.diagnostics().right,'Clutch release without a shift did not return the hand')
 -- A real shift uses the same transaction/pose as the clutch preparation.
 electrics.values.clutch_input=1;tick(.03,4);count=shifts.diagnostics().events
 electrics.values.isShifting=true;electrics.values.gearIndex=0;tick(.02,3)
 electrics.values.gearIndex=2;tick(.02,3);electrics.values.isShifting=false;tick(.05,15)
 assert(shifts.diagnostics().events==count and shifts.diagnostics().weight==1,'Actual shift repeated the reach or dropped the grip')
 electrics.values.clutch_input=0;tick(.01,60)
 assert(not shifts.diagnostics().left and not shifts.diagnostics().right,'Completed clutch shift failed to release')
 tick(.05,40);assert(shifts.diagnostics().events==count,'Late completion produced a second gesture')
end
dot=1;setup();local count=shifts.diagnostics().events
for _,value in ipairs({0,.05,.15,.24,.2,0})do electrics.values.clutch_input=value;tick(.01)end
assert(shifts.diagnostics().events==count,'Resting foot/noise triggered preparation')
electrics.values.clutch_input=.3;tick(.03,4)
for _,value in ipairs({.24,.18,.12,.11})do electrics.values.clutch_input=value;tick(.05)end
assert(shifts.diagnostics().preparing,'Clutch threshold chattered')
electrics.values.clutch_input=.09;tick(.01,50);assert(not shifts.diagnostics().right)
for _,kind in ipairs({'manualGearbox','sequentialGearbox','automaticGearbox','dctGearbox','cvtGearbox'})do
 setup(kind,kind~='manualGearbox');count=shifts.diagnostics().events
 electrics.values.clutch=1;tick(.05,5);assert(shifts.diagnostics().events==count,'Auto-clutch triggered preparation')
 electrics.values.clutch_input=1;tick(.05,5);assert(shifts.diagnostics().events==count,'Nonmanual/missing clutch pedal triggered preparation')
end
setup();present=false;electrics.values.clutch_input=1;tick(.05,5);assert(not shifts.diagnostics().right,'Missing lever still animated')
setup();electrics.values.clutch_input=1;tick(.03,4);observer.onReset();tick(.01,60);assert(not shifts.diagnostics().right,'Reset left a prepared hand stuck')
setup();electrics.values.clutch_input=1;tick(.03,4)
for i=1,60 do shifts.step(.01,false,true)end
assert(not shifts.diagnostics().right,'Lost observer heartbeat left the hand stuck')
setup();electrics.values.clutch_input=1;tick(.03,4);shifts.step(.01,true,true)
tick(.05,10);assert(not shifts.diagnostics().right,'Clutch heartbeat resurrected a gesture cancelled by editing')
setup();electrics.values.clutch_input=1;tick(.03,4);shifts.step(.01,false,false)
observer.updateGFX(.1);assert(not shifts.diagnostics().right,'Disabled animation played preparation')

-- A recorded prepare packet stays on the lever for the full clutch press,
-- including pause, then returns on release. Seeking baselines old gestures.
setup();electrics.values.clutch_input=1;tick(.02)
local prepare=electrics.values.hotwShiftReplay
assert(prepare%4==0 and prepare>32,'Preparation was not recorded in the existing prop')
electrics.values.clutch_input=0;tick(.02);local released=electrics.values.hotwShiftReplay
assert(released%4==3,'Clutch release was not recorded')
shifts.reset();shifts.bind(owner,{props={{hotwReplaySignal=1,pid=0}}},vec,true)
core_replay.state={state='playback',loadedFile='clutch',framePositionSeconds=0};raw=0;shifts.step(.01,false,true)
local function playback(dt)core_replay.state.framePositionSeconds=core_replay.state.framePositionSeconds+dt;shifts.step(.01,false,true)end
raw=prepare;playback(.02)
count=shifts.diagnostics().events
for i=1,200 do playback(.04)end
assert(shifts.diagnostics().preparing and shifts.diagnostics().weight==1 and shifts.diagnostics().events==count,'Replay preparation expired/repeated')
for i=1,20 do
 core_replay.state.framePositionSeconds=core_replay.state.framePositionSeconds+.35;shifts.step(.1,false,true)
 assert(shifts.diagnostics().preparing and shifts.diagnostics().weight==1,'Fast replay expired a valid preparation heartbeat')
end
core_replay.state.paused=true;for i=1,60 do shifts.step(.1,false,true)end
assert(shifts.diagnostics().preparing and shifts.diagnostics().weight==1,'Paused replay advanced preparation')
core_replay.state.paused=false;raw=released;for i=1,40 do playback(.02)end
assert(not shifts.diagnostics().right,'Replay clutch release did not return the hand')
raw=prepare;core_replay.state.framePositionSeconds=0;shifts.step(.01,false,true)
for i=1,30 do playback(.02)end
assert(not shifts.diagnostics().right and shifts.diagnostics().events==count,'Seeking resurrected an old preparation')
raw=prepare+32;playback(.02);assert(shifts.diagnostics().events==count+1,'New clutch gesture after seek was lost')
''')
print('PASS: both lever sides, driver-input/clutch/lever gating, long hold, actual shift coalescing, no-shift release, analog hysteresis, reset/edit/disable/lost-heartbeat cleanup, and recorded preparation/pause/seek.')
