# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Recorded transactions and legacy prop motion, using the actual Lua modules."""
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
package.loaded['hotw/paddleMeshes']={prepare=function()return false end}
package.loaded['hotw/leverSettings']={detach=function()end,bind=function()end,editing=function()return false end}
package.loaded['hotw/shifterTarget']={reset=function()end,bind=function()end,position=function()end,key=function()return 'test' end,isPresent=function()return true end,diagnostics=function()return{}end}
local vec={cross=function(self)return self end,dot=function()return 1 end}
setmetatable(vec,{__sub=function()return vec end})
local raw=0;local native={getDataValue=function()return raw end,getLiveTransformWorld=function()return{getColumn=function()return vec end}end}
local owner={getID=function()return 42 end,getDirectionVector=function()return vec end,getDirectionVectorUp=function()return vec end,getPosition=function()return vec end,getProp=function()return native end,queueLuaCommand=function()end}
local replay=require('hotw/replayShifts');local shifts=require('hotw/shiftAnimation')
local data={props={{hotwReplaySignal=1,pid=0,func='hotwShiftReplay'},{mesh='paddle_right',pid=1},{mesh='paddle_left',pid=2}}}
shifts.bind(owner,data,vec)
core_replay={state={state='playback',loadedFile='test',framePositionSeconds=0}}
shifts.step(.01,false,true)
local function tick(dt)core_replay.state.framePositionSeconds=core_replay.state.framePositionSeconds+dt;return shifts.step(.01,false,true)end
local function code(id,kind,direction,phase)return id*32+kind*8+(direction>0 and 4 or 0)+phase end
local count=shifts.diagnostics().events
raw=4194304;tick(.01);assert(shifts.diagnostics().events==count,'Legacy mode flag generated a shift')
assert(shifts.diagnostics().events==count,'Grip mode flag generated a shift')
raw=4194304+code(9,2,1,1);tick(.01);assert(shifts.diagnostics().right=='up','Mode flag corrupted recorded transaction')
for i=1,30 do tick(.02)end
raw=0;tick(.01);assert(not shifts.diagnostics().right,'Legacy flag release left a gesture active')
count=shifts.diagnostics().events
raw=code(1,1,1,1);tick(.01)
assert(shifts.diagnostics().right=='lever','Recorded lever begin missing')
shifts.event(42,'lever',1,99,'begin');assert(shifts.diagnostics().events==count+1,'Live event leaked into replay')
raw=code(1,1,1,2)
for i=1,20 do tick(.02)end
assert(shifts.diagnostics().weight==1 and shifts.diagnostics().stage=='hold','Recorded hold lost')
local before=shifts.diagnostics().weight
core_replay.state.paused=true
for i=1,50 do shifts.step(.1,false,true)end
assert(shifts.diagnostics().weight==before and shifts.diagnostics().stage=='hold','Pause advanced gesture')
core_replay.state.paused=false;raw=code(1,1,1,3)
for i=1,40 do tick(.02)end
assert(not shifts.diagnostics().right and shifts.diagnostics().events==count+1,'Release repeated gesture')
for _,case in ipairs({{2,2,1,'R','up'},{3,2,-1,'L','down'},{4,3,1,'R','up'}})do
 raw=code(case[1],case[2],case[3],1);local c=tick(.01)
 assert(c[case[4]].clip==case[5],'Recorded paddle/sequential routing wrong')
 for i=1,30 do tick(.02)end
 assert(not shifts.diagnostics().left and not shifts.diagnostics().right,'Paddle did not finish')
end
local count=shifts.diagnostics().events
core_replay.state.framePositionSeconds=0;raw=code(1,1,1,1);shifts.step(.01,false,true)
raw=code(1,1,1,2);tick(.01)
assert(shifts.diagnostics().events==count and not shifts.diagnostics().right,'Backward seek resurrected old transaction')
core_replay.state.framePositionSeconds=100;raw=code(7,1,1,1);shifts.step(.01,false,true)
raw=code(7,1,1,2);tick(.01);assert(shifts.diagnostics().events==count,'Forward seek generated a gesture')
core_replay.state.loadedFile='other';raw=code(8,1,1,1);tick(.01)
assert(shifts.diagnostics().events==count,'File change replayed old transaction')
raw=code(9,1,1,1);tick(.01)
assert(shifts.diagnostics().events==count+1,'New transaction after seek missing')
raw=code(10,1,1,3);tick(.01)
assert(shifts.diagnostics().events==count+2,'Fast playback lost a transaction whose first sampled packet was its release')
shifts.step(.01,false,false);raw=code(11,1,1,1);core_replay.state.framePositionSeconds=core_replay.state.framePositionSeconds+.01;shifts.step(.01,false,false)
assert(not shifts.diagnostics().left and not shifts.diagnostics().right,'Disabled animation played')
core_replay.state.state='idle';shifts.step(.01,false,true)
assert(not shifts.diagnostics().right,'Leaving replay retained gesture')
shifts.event(42,'paddle',1,11,'begin');assert(shifts.diagnostics().right=='up','Live shifts failed after replay')

-- Exercise the complete observer -> native prop -> playback codec for every
-- gearbox path, including CVT P/N sharing a numeric gear index.
local messages={};local device={type='manualGearbox'}
powertrain={getDevicesByCategory=function(category)if device.type=='electricMotor'and category=='gearbox'then return {}end;return{device}end}
electrics={values={gearIndex=1,gear='1'}}
obj={getID=function()return 42 end,queueGameEngineLua=function(_,s)messages[#messages+1]=s end}
local observer=assert(loadstring(observerSource))()
for _,kind in ipairs({'manualGearbox','sequentialGearbox','dctGearbox','automaticGearbox','cvtGearbox','electricMotor'})do
 device.type=kind;observer.onReset();observer.renew()
 electrics.values.gearIndex=1;electrics.values.gear=kind=='manualGearbox'and'1'or kind=='sequentialGearbox'and'1'or'N'
 observer.updateGFX(.01)
 electrics.values.gearIndex=2;electrics.values.gear=kind=='manualGearbox'and'2'or kind=='sequentialGearbox'and'2'or'D'
 observer.updateGFX(.01);raw=electrics.values.hotwShiftReplay
 assert(raw>0 and raw==math.floor(raw),'Missing recordable transaction')
 local events={};replay.reset();replay.bind(owner,data)
 core_replay.state={state='playback',loadedFile=kind,framePositionSeconds=0}
 local saved=raw;raw=0;replay.update(.01,function()error('Baseline emitted')end);raw=saved
 core_replay.state.framePositionSeconds=.01
 replay.update(.01,function(k,d,t,p)events[#events+1]={k,d,t,p}end)
 assert(#events==1 and events[1][4]=='begin','Codec lost '..kind)
 for i=1,40 do observer.updateGFX(.01)end
 raw=electrics.values.hotwShiftReplay;core_replay.state.framePositionSeconds=.02
 replay.update(.01,function(k,d,t,p)events[#events+1]={k,d,t,p}end)
 assert(#events==2 and events[2][4]=='end'and events[1][3]==events[2][3],'Codec release/token mismatch '..kind)
end

-- Older files have no invisible transaction channel. Native lever values
-- still deliver consecutive reaches without treating the return as a shift.
replay.reset();raw=0;replay.bind(owner,{props={{pid=0,mesh='shifter',func='dualAxisY'}}})
core_replay.state={state='playback',loadedFile='legacy',framePositionSeconds=0}
local events={};local function emit(k,d,t,p)events[#events+1]={k,d,t,p}end
replay.update(.01,emit)
for n=1,2 do
 raw=n;core_replay.state.framePositionSeconds=core_replay.state.framePositionSeconds+.01;replay.update(.01,emit)
 for i=1,22 do core_replay.state.framePositionSeconds=core_replay.state.framePositionSeconds+.01;replay.update(.01,emit)end
end
local starts=0;local tokens={}
for _,e in ipairs(events)do if e[4]=='begin'then starts=starts+1;assert(not tokens[e[3]],'Legacy reused token');tokens[e[3]]=true end end
assert(starts==2,'Legacy missed/repeated a shift')

replay.reset();raw=0;replay.bind(owner,{props={{pid=0,mesh='wheel_paddle_right',func='paddleUp'}}})
events={};core_replay.state.framePositionSeconds=0;replay.update(.01,emit)
for _,v in ipairs({.1,.4,.8,1,.6,0,.1,.5,1,0})do
 raw=v;core_replay.state.framePositionSeconds=core_replay.state.framePositionSeconds+.01;replay.update(.01,emit)
end
assert(#events==2 and events[1][1]=='paddle'and events[1][2]==1,'Legacy paddle rise/return repeated a press')
replay.reset();raw=0;replay.bind(owner,{props={{pid=0,mesh='wheel_paddle_right',func='steering'}}})
events={};replay.update(.01,emit);raw=1;core_replay.state.framePositionSeconds=core_replay.state.framePositionSeconds+.01;replay.update(.01,emit)
assert(#events==0,'Steering wheel motion was mistaken for a paddle press')

-- Injection adds exactly one neutral anchor and two zero-motion telemetry
-- props; repeated phase-2 callbacks must never add a duplicate helper.
function deepcopy(v)if type(v)~='table'then return v end;local r={};for k,x in pairs(v)do r[k]=deepcopy(x)end;return r end
package.loaded['hotw/animatedActor']={}
package.loaded['hotw/fullBodyRenderer']={}
package.loaded['hotw/shifterTarget'].prepare=function()end
package.loaded['hotw/wheelSelector']={select=function(props)return props[0]end}
loadJsonMaterialsFile=function()end
local preview=require('hotw/previewRenderer')
local vehicleData={props={[0]={mesh='wheel',func='steering',pid=99,rotation={x=0,y=1,z=0},translation={x=0,y=0,z=0},min=-1000,max=1000,multiplier=1}}}
preview.inject(nil,42,vehicleData)
assert(vehicleData.props[1].func=='hotw_neutral'and not vehicleData.props[1].hotwReplaySignal,'Neutral anchor replaced by signal')
local p=vehicleData.props[2]
assert(p.hotwReplaySignal==1 and p.func=='hotwShiftReplay'and p.hidden and p.pid==nil and p.cid==2,'Invalid native recording helper')
assert(p.min==0 and p.max==0 and p.multiplier==0 and p.rotation.x==0 and p.rotation.y==0 and p.rotation.z==0,'Signal moves geometry')
local horn=vehicleData.props[3]
assert(horn.hotwHornSignal==1 and horn.func=='horn'and horn.hidden and not horn.hotwReplaySignal,'Horn signal missing')
assert(horn.rotation.x==0 and horn.rotation.y==0 and horn.rotation.z==0 and horn.multiplier==0,'Horn signal moves geometry')
local brake,held=vehicleData.props[4],vehicleData.props[5]
assert(brake.hotwHandbrakeSignal==1 and brake.func=='parkingbrake' and brake.hidden,'Parking brake signal missing')
assert(held.hotwHandbrakeSignal==2 and held.func=='hotwHandbrakeHeld' and held.hidden,'Handbrake button signal missing')
preview.inject(nil,42,vehicleData);assert(vehicleData.props[6]==nil,'Duplicate helper injection')
''')
print('PASS: replay lever/paddles, 6 powertrain paths, transaction codec, hold/release, pause/slow motion, seek/file/reset, live-event isolation, disabled gestures and legacy props')
