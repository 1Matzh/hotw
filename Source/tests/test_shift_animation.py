# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Shift clips, masks, continuity, driver events and lifecycle without the game."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict): return lua.table_from({k:table(x) for k,x in v.items()})
    if isinstance(v,list): return lua.table_from([table(x) for x in v])
    return v
lua.globals().jsonReadFile=lambda p:table(json.loads((ROOT/'mod'/p.lstrip('/')).read_text(encoding='utf-8')))
lua.globals().readFile=lambda p:(ROOT/'mod'/p.lstrip('/')).read_text(encoding='utf-8')
lua.execute("package.path=.....'/?.lua;'..package.path",str(ROOT/'mod/lua/common').replace('\\','/'))
lua.globals().source=(ROOT/'mod/hotw/motion/driver.dae').read_text(encoding='utf-8')
lua.execute('''
function deepcopy(v)if type(v)~='table' then return v end;local r={};for k,x in pairs(v)do r[k]=deepcopy(x)end;return r end
package.loaded['hotw/calibrationFiles']={get=function()return {schema=1,wheels={}}end}
local rig=require('hotw/fullBodyRig');local shifts=require('hotw/shiftAnimation')
local spec=rig.prepare(source)
local identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
for _,kind in ipairs({'up','down','lever'}) do
  for _,side in ipairs(kind=='lever' and {'L','R'} or {kind=='up' and 'R' or 'L'}) do
    local state={L={},R={}};state[side]={clip=kind,duration=1,time=0}
    local maxChange=0;local last
    for f=0,100 do
      local phase=.49+.05*math.sin(f*.01)
      local _,base=rig.pose(spec,phase,identity)
      state[side].time=f/100
      local _,pose=rig.pose(spec,phase,identity,nil,nil,0,nil,nil,nil,nil,state)
      for i,b in ipairs(spec.nodes) do
        for n=1,16 do
          assert(pose[i][n]==pose[i][n] and math.abs(pose[i][n])<10,'Invalid transform')
          local d=math.abs(pose[i][n]-base[i][n])
          if spec.sides[i]~=side then assert(d<1e-9,'Other limb moved') end
          if f==0 or f==100 then assert(d<1e-8,'Transition does not return to live steering') end
          maxChange=math.max(maxChange,d)
        end
        if kind~='lever' and b.name=='motion.hand.'..side then
          for n=1,16 do assert(math.abs(pose[i][n]-base[i][n])<1e-8,'Paddle moved wrist off wheel') end
        end
      end
      last=pose
    end
    assert(maxChange>.01,'Clip has no motion')
  end
end
print('Shift pose masks, finite transforms, wrist contacts and endpoints: passed')
''')
lua.globals().bridgeSource=(ROOT/'mod/lua/vehicle/extensions/hotw/shiftEvents.lua').read_text(encoding='utf-8')
lua.execute('''
local events={};local device={type='manualGearbox'}
powertrain={getDevicesByCategory=function()return {device}end}
electrics={values={gearIndex=1,gear='1'}}
obj={getID=function()return 42 end,queueGameEngineLua=function(_,s)if s:find("onShiftEvent",1,true)then events[#events+1]=s end end}
local bridge=assert(loadstring(bridgeSource))();bridge.renew();bridge.updateGFX(.01)
assert(#events==0,'Spawn generated a shift')
electrics.values.gearIndex=2;bridge.updateGFX(.01);assert(#events==1 and events[1]:find("'lever',1",1,true))
bridge.updateGFX(.01);assert(#events==1,'Repeated event for unchanged gear')
electrics.values.gearIndex=0;bridge.updateGFX(.01);assert(#events==1,'Neutral double-trigger')
device.type='dctGearbox';bridge.onReset();electrics.values.gearIndex=1;electrics.values.gear='D';bridge.updateGFX(.01)
electrics.values.gearIndex=2;bridge.updateGFX(.01);assert(#events==1,'Automatic shift moved hands')
electrics.values.gear='M2';bridge.updateGFX(.01);assert(#events==2 and events[2]:find("'lever'",1,true),'D to M selector')
electrics.values.gear='M1';electrics.values.gearIndex=1;bridge.updateGFX(.01);assert(#events==3 and events[3]:find("'paddle',-1",1,true))
for _,mode in ipairs({'N','D','N','R','P','N'}) do
  local count=#events;electrics.values.gear=mode;electrics.values.gearIndex=mode=='R' and -1 or mode=='D' and 1 or 0
  bridge.updateGFX(.01);assert(#events==count+1 and events[#events]:find("'lever'",1,true),'Selector transition missing: '..mode)
  bridge.updateGFX(.01);assert(#events==count+1,'Duplicate selector event')
end
local count=#events;bridge.updateGFX(6);electrics.values.gearIndex=3;bridge.updateGFX(.01);assert(#events==count,'Expired observer still sends')
device.type='sequentialGearbox';bridge.onReset();bridge.renew()
electrics.values.gearIndex=1;electrics.values.gear='1';bridge.updateGFX(.01)
electrics.values.gearIndex=2;bridge.updateGFX(.01);assert(events[#events]:find("'sequential',1",1,true),'Sequential event lost')
print('Vehicle shift events, automatic suppression, neutral/reset/lease: passed')
''')

lua.execute('''
local events={};local device={type='manualGearbox'}
powertrain={getDevicesByCategory=function()return {device}end}
electrics={values={gearIndex=1,gear='1',isShifting=false,hPatternAxisX=0,hPatternAxisY=0}}
obj={getID=function()return 42 end,queueGameEngineLua=function(_,s)if s:find("onShiftEvent",1,true)then events[#events+1]=s end end}
local bridge=assert(loadstring(bridgeSource))();bridge.renew();bridge.updateGFX(.01)
electrics.values.isShifting=true;bridge.updateGFX(.01)
assert(#events==1 and events[1]:find("'begin'",1,true),'No anticipation during clutch-in')
for i=1,10 do bridge.updateGFX(.01)end
electrics.values.gearIndex=0;bridge.updateGFX(.01)
electrics.values.gearIndex=2;bridge.updateGFX(.01)
electrics.values.isShifting=false
for i=1,10 do electrics.values.hPatternAxisY=i*.01;bridge.updateGFX(.01)end
for i=1,25 do bridge.updateGFX(.01)end
local starts,ends=0,0
for _,event in ipairs(events)do
 if event:find("'begin'",1,true)then starts=starts+1 end
 if event:find("'end'",1,true)then ends=ends+1 end
 assert(event:find(",1,'",1,true),'Transaction token changed mid-shift')
end
assert(starts==1 and ends==1,'One manual shift generated a second gesture')
device.type='sequentialGearbox';device.targetGearIndex=2;bridge.onReset();bridge.updateGFX(.01)
local count=#events;device.targetGearIndex=3;bridge.updateGFX(.01)
assert(#events==count+1 and events[#events]:find("'begin'",1,true),'Sequential target not anticipated')
electrics.values.gearIndex=3;bridge.updateGFX(.01)
assert(#events==count+1,'Sequential completion generated duplicate reach')
print('Early manual clutch/sequence target, prop-motion hold, neutral/completion deduplication and one release: passed')
-- Neutral is a real sequential selection; transient neutral between forward
-- gears must not restart the hand motion or reverse its direction.
for _,predicted in ipairs({true,false})do
 device.type='sequentialGearbox';device.targetGearIndex=1
 bridge.onReset();bridge.renew();electrics.values.gearIndex=1;electrics.values.isShifting=false;bridge.updateGFX(.01)
 local count=#events
 if predicted then device.targetGearIndex=0;electrics.values.isShifting=true;bridge.updateGFX(.01)else device.targetGearIndex=nil end
 electrics.values.gearIndex=0;bridge.updateGFX(.01)
 assert(#events==count+1 and events[#events]:find("'sequential',-1",1,true),'Sequential neutral missing or duplicated')
end
device.targetGearIndex=1;bridge.onReset();bridge.renew();electrics.values.gearIndex=1;electrics.values.isShifting=false;bridge.updateGFX(.01)
local count=#events;device.targetGearIndex=2;electrics.values.isShifting=true;bridge.updateGFX(.01)
electrics.values.gearIndex=0;bridge.updateGFX(.01)
electrics.values.gearIndex=2;bridge.updateGFX(.01)
assert(#events==count+1,'Transient sequential neutral generated a second gesture')
''')

lua.execute('''
local shifts=require('hotw/shiftAnimation')
local V={};V.__index=V
local function v(x,y,z)return setmetatable({x=x,y=y,z=z},V)end
function V.__add(a,b)return v(a.x+b.x,a.y+b.y,a.z+b.z)end
function V.__sub(a,b)return v(a.x-b.x,a.y-b.y,a.z-b.z)end
function V.__mul(a,b)return v(a.x*b,a.y*b,a.z*b)end
function V:dot(b)return self.x*b.x+self.y*b.y+self.z*b.z end
function V:cross(b)return v(self.y*b.z-self.z*b.y,self.z*b.x-self.x*b.z,self.x*b.y-self.y*b.x)end
local commands=0;local lever=v(.3,0,0)
local vehicle={getID=function()return 42 end,getDirectionVector=function()return v(0,1,0)end,
 getDirectionVectorUp=function()return v(0,0,1)end,getPosition=function()return v(0,0,0)end,
 queueLuaCommand=function()commands=commands+1 end,
 getProp=function()return {getLiveTransformWorld=function()return {getColumn=function(_,i)if i==3 then return lever end;return v(i==0 and 1 or 0,i==1 and 1 or 0,i==2 and 1 or 0)end}end}end}
for _,side in ipairs({'L','R'}) do
 lever=v(side=='L' and -.3 or .3,0,0)
 local data={props={{mesh='test_shifter',pid=0,func='hPatternAxisX'}}}
 shifts.bind(vehicle,data,v(0,0,0));shifts.event(42,'lever',1)
 assert(shifts.diagnostics().leverSide==side,'Wrong lever side')
 assert(shifts.step(0,false)[side].clip=='lever')
 for i=1,20 do shifts.event(42,'lever',1) end
 for i=1,20 do shifts.step(.1,false) end
 assert(not shifts.diagnostics().left and not shifts.diagnostics().right,'Unbounded shift queue')
 shifts.event(99,'lever',1);assert(not shifts.diagnostics().left and not shifts.diagnostics().right,'Other vehicle animated player')
 shifts.event(42,'lever',1);shifts.step(0,true)
 assert(not shifts.diagnostics().left and not shifts.diagnostics().right,'Editing did not cancel')
 local previous=0
 for i=1,12 do
  local c=shifts.step(.05,false,true,true)[side]
  assert(c.clip=='lever'and c.stage=='relaxed'and c.weight>=previous and c.weight-previous<.2,'Relaxed entry snapped')
  previous=c.weight
 end
 assert(previous>.999,'Resting hand did not reach lever')
 shifts.event(42,'lever',1,1000,'begin')
 assert(shifts.step(.05,false,true,true)[side].weight>.999,'Shift detached resting hand')
 for i=1,16 do shifts.step(.05,false,true,true)end
 assert(shifts.diagnostics().stage=='relaxed','Shift did not resume relaxed pose')
 previous=1
 for i=1,8 do
  local c=shifts.step(.05,false,true,false)[side]
  if c.clip then assert(c.weight<=previous,'Relaxed exit reversed');previous=c.weight end
 end
 assert(not shifts.diagnostics().left and not shifts.diagnostics().right,'Relaxed mode did not release')
 local paused=shifts.step(0,false,true,true)[side]
 assert(paused.stage=='relaxed'and paused.weight==1 and paused.transition==1,'Paused preference did not enter the resting pose immediately')
 assert(shifts.step(0,false,true,true)[side].weight==1,'Paused pose changed without input')
 assert(not shifts.step(0,false,true,false)[side].clip,'Paused preference did not return to the wheel immediately')
 local moving=shifts.step(.05,false,true,true)[side];local frozen=moving.weight
 assert(frozen>0 and frozen<1,'Running transition lost its smoothing')
 assert(shifts.step(0,false,true,true)[side].weight==frozen,'Pausing an unchanged animation advanced it')
 shifts.step(0,false,true,false)
 simTimeAuthority={getPause=function()return true end}
 assert(shifts.step(.033,false,true,true)[side].weight==1,'Last simulation frame prevented paused preview')
 assert(not shifts.step(.033,false,true,false)[side].clip,'Last simulation frame prevented paused release')
 simTimeAuthority=nil
end
shifts.reset();assert(not shifts.diagnostics().vehicleId)
shifts.bind(vehicle,{props={{mesh='test_shifter',pid=0,func='hPatternAxisX'}}},v(0,0,0))
local function advance(seconds)
 while seconds>1e-9 do local dt=math.min(.01,seconds);shifts.step(dt,false);seconds=seconds-dt end
end
shifts.event(42,'lever',1,100,'begin')
advance(.11)
assert(math.abs(shifts.diagnostics().transition-.5)<1e-8,'Authored reach does not advance linearly through user keyframes')
advance(.12);assert(shifts.diagnostics().weight==1 and shifts.diagnostics().transition==1,'Lever contact was late')
for i=1,12 do shifts.event(42,'lever',1,100,'hold');shifts.step(.06,false)end
assert(shifts.diagnostics().stage=='hold','Hand left moving lever')
local count=shifts.diagnostics().events
shifts.event(42,'lever',1,100,'begin');assert(shifts.diagnostics().events==count,'Duplicate begin was replayed')
shifts.event(42,'lever',1,100,'end')
advance(.13)
assert(shifts.diagnostics().stage=='return','Release did not start returning')
local beforeReturn=shifts.diagnostics().transition
advance(.14)
assert(math.abs(shifts.diagnostics().transition-(beforeReturn-.5))<1e-8,'Return rushed or skipped the authored poses')
advance(.22)
assert(not shifts.diagnostics().right,'Gesture did not release')
shifts.event(42,'lever',1,100,'hold');shifts.step(.01,false)
assert(not shifts.diagnostics().right,'Late heartbeat resurrected gesture')
shifts.event(42,'lever',1,101,'begin');advance(.23)
for i=1,30 do shifts.step(.01,false)end
local weight=shifts.diagnostics().weight
local transition=shifts.diagnostics().transition
assert(shifts.diagnostics().stage=='return','Rapid repeat fixture did not reach return')
shifts.event(42,'lever',1,102,'begin');shifts.step(0,false)
assert(shifts.diagnostics().weight==weight,'Rapid next shift snapped return to wheel')
assert(shifts.diagnostics().transition==transition,'Rapid next shift restarted the authored animation')
shifts.reset()
shifts.bind(vehicle,{props={{mesh='test_shifter',pid=0,func='hPatternAxisX'},{mesh='steer_paddle_right',pid=1}}},v(0,0,0))
shifts.event(42,'lever',1,103,'begin');advance(.23)
shifts.event(42,'paddle',1,104,'begin');local paddles=0;local prior
for i=1,120 do
 local c=shifts.step(.01,false).R
 if c.clip=='up'and prior~='up'then paddles=paddles+1 end;prior=c.clip
 if c.clip=='up'then assert(not c.weight and not c.posePhase,'Paddle inherited lever weight')end
end
assert(paddles==1 and not shifts.diagnostics().right,'Selector-to-paddle transition lost/replayed gesture')
shifts.reset()
shifts.bind(vehicle,{controller={{fileName='propAnimation/sequentialLever'}},props={{mesh='test_shifter',pid=0,func='sequentialLeverY'}}},v(0,0,0))
shifts.event(42,'sequential',1);assert(shifts.diagnostics().right=='lever','Sequential lever must use arm gesture')
shifts.reset()
shifts.bind(vehicle,{props={{mesh='steer_paddle_right',pid=0}}},v(0,0,0))
shifts.event(42,'sequential',-1);assert(shifts.diagnostics().left=='down','Sequential paddles must stay paddles')
shifts.reset()
shifts.bind(vehicle,{props={{mesh='etkc_shifter_A',pid=0,func='dualAxisY'}}},v(0,0,0))
shifts.event(42,'paddle',1);assert(shifts.diagnostics().right=='lever','DCT without paddles must use its physical selector')
shifts.reset()
shifts.bind(vehicle,{},v(0,0,0));shifts.event(42,'lever',1)
assert(not shifts.diagnostics().right and not shifts.diagnostics().left,'Lever gesture without physical lever')
shifts.event(42,'sequential',1)
assert(not shifts.diagnostics().right,'Sequential lever gesture without physical lever')
shifts.event(42,'paddle',1)
assert(shifts.diagnostics().right=='up','Paddle should not require lever')
assert(shifts.step(0,false).R.duration>=.4,'Paddle event still uses the abrupt old duration')
shifts.step(.01,false,false)
assert(not shifts.diagnostics().right and not shifts.diagnostics().left,'Disabling left an active gesture')
for _,kind in ipairs({'lever','paddle','sequential'})do shifts.event(42,kind,1,501,'begin')end
assert(not shifts.diagnostics().right and not shifts.diagnostics().left,'Disabled gestures were queued')
shifts.step(.01,false,true);shifts.event(42,'paddle',1,502,'begin')
assert(shifts.diagnostics().right=='up','Gestures did not resume after enabling')
shifts.reset()
local target=require('hotw/shifterTarget')
local data={nodes={[7]={cid=7,group={'shifter_lever'},pos={x=0,y=0,z=.5}},[8]={cid=8,group={'shifter_lever'},pos={x=0,y=0,z=.7}},[9]={cid=9,group={'shifter_body'},pos={x=0,y=0,z=2}}}}
vehicle.getNodePosition=function(_,id)return v(id,.2,.7)end
target.bind(data);assert(target.diagnostics().node==8,'Did not choose top lever node')
assert(target.position(vehicle).x==8,'Live node not followed')
for _,n in pairs(data.nodes) do n.group=nil end
data.flexbodies={{mesh='bolide_shifter_M',_group_nodes={7,8}},{mesh='bolide_shifter_M_gates',_group_nodes={9}}}
target.reset();target.bind(data);assert(target.diagnostics().node==8,'Cleaned runtime flexbody nodes not resolved')
target.bind({props={{mesh='grp_shifter_knob_a',pid=0,func='sequentialLeverY'}}})
assert(target.diagnostics().prop==0 and not target.diagnostics().node,'Prop fallback not resolved')
assert(target.position(vehicle).x==lever.x)
assert(target.position(vehicle).z>lever.z+.14,'Knob centre offset not applied')
target.bind({});assert(not target.position(vehicle),'Unknown target must not fabricate contact')
print('Lever side, unrelated vehicles, coalescing, editing and reset: passed')
''')

lua.execute('''
local rig=require('hotw/fullBodyRig');local m=require('hotw/clipIK').rigMath
local shifts=require('hotw/shiftAnimation');local spec=rig.prepare(source)
local wheel={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
for _,side in ipairs({'L','R'}) do
 local h=spec.names['motion.hand.'..side];local u=spec.names['motion.upper_arm.'..side]
 local state={L={},R={}};state[side]={clip='lever',time=.5,duration=1}
 for k=1,30 do
  state.target=m.add(m.pos(spec.rest[h]),{.1*math.sin(k),.1*math.cos(k),-.15})
  local _,pose=rig.pose(spec,.5,wheel,nil,nil,0,nil,nil,nil,nil,state)
  local grip=m.add(m.pos(pose[h]),m.apply(m.rot(pose[h]),shifts.gripOffset(spec,side)))
  assert(m.length(m.sub(grip,state.target))<1e-8,'Palm missed moving target')
  assert(m.length(m.sub(m.pos(pose[u]),m.pos(spec.rest[u])))<1e-8,'IK displaced shoulder')
  local elbow=m.pos(pose[spec.names['motion.forearm.'..side]])
  assert(elbow[3]<spec.rest[u][12]+.02,'Lever elbow raised above shoulder')
  local finger=m.apply(m.rot(pose[h]),shifts.gripOffset(spec,side))
  local forearm=m.sub(m.pos(pose[h]),elbow)
  local cosine=(finger[1]*forearm[1]+finger[2]*forearm[2]+finger[3]*forearm[3])/(m.length(finger)*m.length(forearm))
  assert(cosine>.85,'Wrist bends away from forearm')
 end
 state[side].time=0
 local _,a=rig.pose(spec,.5,wheel,nil,nil,0,nil,nil,nil,nil,state)
 local _,b=rig.pose(spec,.5,wheel)
 for i=1,#spec.nodes do for n=1,16 do assert(math.abs(a[i][n]-b[i][n])<1e-8,'IK entry discontinuity') end end
end
local live=shifts.step(0,false);live.contactError=0;live.target={0,0,0}
shifts.step(.01,false);shifts.reset();assert(not shifts.diagnostics().contactError)
print('IK: 60 moving palm targets, both arms, fixed shoulders, smooth entry and metadata lifecycle passed')
''')

lua.execute('''
local rig=require('hotw/fullBodyRig');local m=require('hotw/clipIK').rigMath
local shifts=require('hotw/shiftAnimation');local spec=rig.prepare(source)
local wheel={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local function dot(a,b)return a[1]*b[1]+a[2]*b[2]+a[3]*b[3]end
local function unit(v)return m.scale(v,1/m.length(v))end
for _,side in ipairs({'L','R'})do
 local h=spec.names['motion.hand.'..side];local f=spec.names['motion.forearm.'..side]
 local upper=spec.names['motion.upper_arm.'..side]
 local localAxis=m.apply(m.inverse(m.rot(spec.bind[f])),m.sub(m.pos(spec.bind[h]),m.pos(spec.bind[f])))
 local target=m.add(m.pos(spec.rest[h]),{side=='R'and -.03 or .03,-.04,-.2})
 local state={L={},R={},target=target,up={0,0,1}};state[side]={clip='lever',duration=1,time=.5}
 local previous
 for twist=-180,180,2 do
  state.gripRotation={0,twist,0}
  local _,pose=rig.pose(spec,.5,wheel,nil,nil,0,nil,nil,nil,nil,state)
  local hand,fore=m.rot(pose[h]),m.rot(pose[f])
  local grip=m.add(m.pos(pose[h]),m.apply(hand,shifts.gripOffset(spec,side)))
  assert(m.length(m.sub(grip,target))<1e-8,'Twisted palm lost contact')
  local axis=unit(m.sub(m.pos(pose[h]),m.pos(pose[f])))
  assert(dot(unit(m.apply(fore,localAxis)),axis)>.999999,'Forearm no longer aims at wrist')
  local desired=m.mul(hand,m.rot(m.relative(spec.bind[h],spec.bind[f])))
  desired=m.mul(m.between(m.apply(desired,localAxis),axis),desired)
  for i=1,9 do assert(math.abs(fore[i]-desired[i])<1e-6,'Twist left concentrated at wrist')end
  local helper=m.mul(fore,m.rot(m.relative(spec.bind[f],spec.bind[h-1])))
  for i=1,9 do assert(math.abs(m.rot(pose[h-1])[i]-helper[i])<1e-6,'Mid-forearm bone inherited wrist bend')end
  local fraction=m.length(m.sub(m.pos(spec.bind[h-1]),m.pos(spec.bind[f])))/m.length(localAxis)
  assert(math.abs(m.length(m.sub(m.pos(pose[h-1]),m.pos(pose[f])))/m.length(m.sub(m.pos(pose[h]),m.pos(pose[f])))-fraction)<1e-7,'Helper position broke forearm continuity')
  for _,index in ipairs({upper,f,h-1,h})do
   local r=m.rot(pose[index]);local unitR=m.mul(r,m.inverse(r))
   for i=1,9 do assert(math.abs(unitR[i]-((i==1 or i==5 or i==9)and 1 or 0))<1e-6,'Invalid wrist transform')end
   if previous then for i=1,16 do assert(math.abs(pose[index][i]-previous[index][i])<.06,'Twist discontinuity at '..twist)end end
  end
  previous=pose
 end
end
local forward={0,0,-1}
local up=m.apply(shifts.gripRotation({10,0,0}),forward)
assert(up[2]>0,'Positive pitch does not raise fingers')
local right=m.apply(shifts.gripRotation({0,0,-10}),forward)
assert(right[1]>0,'Right grid input must turn toward grip right')
print('IK: 362 full-range twist poses, both hands, stable contacts, continuous cuff transforms and forearm roll passed')
''')

lua.execute('''
local rig=require('hotw/fullBodyRig');local shifts=require('hotw/shiftAnimation');local m=require('hotw/clipIK').rigMath
local spec=rig.prepare(source)
local raw=readFile('/lua/common/hotw/shiftAnimation.lua')
raw=raw:gsub('        closeGrip%(spec,out,side,weight%)','        -- ablation: extra finger curl disabled')
local baseline=assert(loadstring(raw))().apply
local current=shifts.apply
local wheel={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
for _,side in ipairs({'L','R'})do
 local hand=spec.names['motion.hand.'..side]
 local state={L={},R={},target=m.add(m.pos(spec.rest[hand]),{0,-.05,-.18}),up={0,0,1}}
 state[side]={clip='lever',time=.5,duration=1}
 shifts.apply=baseline
 local _,open=rig.pose(spec,.5,wheel,nil,nil,0,nil,nil,nil,nil,state);open=deepcopy(open)
 shifts.apply=current
 local _,closed=rig.pose(spec,.5,wheel,nil,nil,0,nil,nil,nil,nil,state)
 local center=state.target
 local improvement=0
 for _,chain in ipairs(spec.fingerChains[side])do
  local index=chain[3]
  local function tip(p)return m.add(m.pos(p[index]),m.apply(m.rot(p[index]),chain.tip))end
  improvement=improvement+m.length(m.sub(tip(open),center))-m.length(m.sub(tip(closed),center))
  for j=2,3 do
   local a,b=chain[j-1],chain[j]
   assert(math.abs(m.length(m.sub(m.pos(open[a]),m.pos(open[b])))-m.length(m.sub(m.pos(closed[a]),m.pos(closed[b]))))<1e-8,'Curl changed finger length')
  end
 end
 assert(improvement>.005,'Fingers did not close around knob: '..improvement)
 for i,node in ipairs(spec.nodes)do
  if node.name:find('Thumb',1,true)then for n=1,16 do assert(math.abs(open[i][n]-closed[i][n])<1e-8,'Curl displaced thumb')end end
 end
end
shifts.apply=current
print('Additional grip curl: both hands close around knob, preserve segment lengths and thumb pose')
''')
