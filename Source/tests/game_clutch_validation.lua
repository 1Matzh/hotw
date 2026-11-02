-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Temporary native regression: actual vehicle input, gearbox and driver actor.
local M={dependencies={'hotw'}}
local elapsed,stage,at,index=0,0,0,1
local cases={{model='bolide',config='350'},{model='miramar',side='L'},{model='etkc',config='kc4_250_M'},{model='etkc',config='kc8_ttsport_DCT',automatic=true}}
local result={finished=false,success=false,cases={}}
local baseline,count,check,telemetry
local motionError
local idleStart,idlePrevious,idleHead,idleBuilds
local function head()
 local raw,expected=require('hotw/fullBodyRenderer').getNativeHead()
 assert(raw and expected,'Missing native idle head')
 local values={};for value in raw:gmatch('%S+')do values[#values+1]=tonumber(value)end
 assert(#values==7,'Incomplete native idle head')
 assert((vec3(values[1],values[2],values[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native head did not follow idle')
 return values
end
local function verifyReleasePath()
 local shifts=require('hotw/shiftAnimation');local apply=shifts.apply
 local clips=jsonReadFile('/hotw/rigged/shift-transition.json').clips
 local m=require('hotw/clipIK').rigMath
 shifts.apply=function(spec,out,state,workspace,wheel)
  local witnesses={}
  if check and wheel and state.target then
   for _,side in ipairs({'L','R'})do
    local c=state[side];local p=c.transition
    if c.clip=='lever'and p and p>0 and p<=.2 then
     local h=spec.names['DRIVER:RIG_HAND_'..side];local clip=clips[side]
     local first=m.sample({clip.hand},1,clip.frames,0)
     local pose=m.sample({clip.hand},1,clip.frames,p)
     witnesses[#witnesses+1]={side=side,hand=h,stage=c.stage,
      point=m.add(m.pos(out[h]),m.apply(m.rot(wheel),m.sub(m.pos(pose),m.pos(first)))),
      rotation=m.mul(m.mul(m.rot(out[h]),m.inverse(m.rot(first))),m.rot(pose))}
    end
   end
  end
  apply(spec,out,state,workspace,wheel)
  for _,w in ipairs(witnesses)do
   local ok,err=pcall(function()
    assert(m.length(m.sub(m.pos(out[w.hand]),w.point))<.00001,'Native path reversed the authored wheel withdrawal: '..w.side)
    local rotation=m.rot(out[w.hand])
    for n=1,9 do assert(math.abs(rotation[n]-w.rotation[n])<.00001,'Native wrist orientation crossed the wheel during release')end
    local field=w.stage=='return'and'returnPathSamples'or'releasePathSamples'
    check[field]=(check[field]or 0)+1
   end)
   if not ok then motionError=tostring(err)end
  end
 end
end
local function nextStage(value)stage=value;at=elapsed end
local function command(code)be:getPlayerVehicle(0):queueLuaCommand(code)end
function M.telemetry(value)telemetry=value end
local function sample()
 command("local kind;for _,g in pairs(powertrain.getDevicesByCategory('gearbox'))do kind=g.type end;obj:queueGameEngineLua('extensions.hotwClutchTest.telemetry('..serialize({gear=electrics.values.gearIndex,clutch=electrics.values.clutch_input,kind=kind})..')')")
end
local function hand(side)
 local raw,expected=require('hotw/fullBodyRenderer').getNativeHand(side)
 assert(raw and expected,'Missing native hand')
 local values={};for value in raw:gmatch('%S+')do values[#values+1]=tonumber(value)end
 assert(#values==7,'Incomplete native hand transform')
 local position=vec3(values[1],values[2],values[3])
 assert((position-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native hand did not follow the IK pose')
 return position
end
local function finish()
 result.finished=true;result.success=true
 jsonWriteFile('/settings/hotw_clutch_result.json',result,true);nextStage(99)
end
local function nextCase()
 if not cases[index].automatic then
  assert(check.authoredReach and check.authoredReturn,'Authored intermediate reach/return was not uploaded by the native renderer')
  assert((check.releasePathSamples or 0)>0 and(check.returnPathSamples or 0)>0,'Native wheel departure/arrival path was not sampled')
 end
 result.cases[#result.cases+1]=check;index=index+1
 if cases[index]then core_vehicles.replaceVehicle(cases[index].model,{config=cases[index].config});telemetry=nil;nextStage(2)
 else finish()end
end
function M.onUpdate(dtReal)
 elapsed=elapsed+(dtReal or 0)
 local ok,err=pcall(function()
  local shifts=require('hotw/shiftAnimation')
  assert(not motionError,motionError)
  local current=shifts.diagnostics()
  if check and current.transition and current.transition>0 and current.transition<1 then
   hand(current.leverSide)
   assert(package.loaded['hotw/leverTransition'],'Authored transition module did not load')
   if current.stage=='reach'then check.authoredReach=true
   elseif current.stage=='return'then check.authoredReturn=true end
  end
  if stage==0 and elapsed>4 then
   verifyReleasePath()
   freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
  elseif stage==1 and elapsed-at>15 and be:getPlayerVehicle(0)then
   local prefs=require('hotw/uiSettings').state();prefs.animation.shifting=true
   assert(require('hotw/uiSettings').apply(prefs).success)
   core_vehicles.replaceVehicle(cases[index].model,{config=cases[index].config});nextStage(2)
  elseif stage==2 and elapsed-at>10 then
   assert(require('hotw/fullBodyRenderer').isDrawing(),'Driver did not load')
   command("controller.mainController.setGearboxMode('realistic');electrics.setIgnitionLevel(0);input.event('parkingbrake',1,2);input.event('clutch',0,2)")
   if index==1 then
    local idle=require('hotw/idleAnimation').diagnostics()
    idleStart=idle.phase;idlePrevious=idle.phase;idleHead=head();idleBuilds=require('hotw/fullBodyRenderer').diagnostics().builds
    result.idle={headMotion=0,looped=false};nextStage(20)
   else nextStage(3)end
  elseif stage==20 then
   local idle=require('hotw/idleAnimation').diagnostics();local currentHead=head()
   if idle.phase<idlePrevious then result.idle.looped=true end;idlePrevious=idle.phase
   for n=1,7 do result.idle.headMotion=math.max(result.idle.headMotion,math.abs(currentHead[n]-idleHead[n]))end
   hand('L');hand('R')
   if elapsed-at>11 then
    assert(result.idle.looped and result.idle.headMotion>.001,'Native idle did not animate and loop')
    assert(require('hotw/fullBodyRenderer').diagnostics().builds==idleBuilds,'Idle rebuilt the character actor')
    result.idle.noRebuild=true;nextStage(3)
   end
  elseif stage==3 and elapsed-at>1 then
   local d=shifts.diagnostics();count=d.events
   check={model=cases[index].model,config=cases[index].config,hasClutch=d.hasClutch,leverSide=d.leverSide}
   if cases[index].side then assert(d.leverSide==cases[index].side,'Left-hand gear lever fixture changed')end
   assert(d.target.present,'Expected physical gear lever')
   if not cases[index].automatic then assert(d.hasClutch,'Real clutch pedal not detected');baseline=hand(d.leverSide)end
   command("input.event('clutch',1,2)");nextStage(4)
  elseif stage==4 and elapsed-at>1 then
   local d=shifts.diagnostics();sample()
   if cases[index].automatic then
    assert(not d.preparing and d.events==count,'Automatic/DCT clutch input anticipated a lever shift')
    check.noAutomaticAnticipation=true;command("input.event('clutch',0,2)");nextCase()
   else
    assert(d.preparing and d.stage=='hold'and d.weight==1,'Driver clutch did not anticipate the shift')
    assert(d.events==count+1,'Clutch press generated more than one reach')
    assert(d.contactError and d.contactError<.001,'Prepared palm missed the lever')
    check.handTravel=(hand(d.leverSide)-baseline):length();assert(check.handTravel>.02,'Native actor hand did not move to the lever')
    check.anticipated=true;nextStage(5)
   end
  elseif stage==5 and elapsed-at>6 then
   local d=shifts.diagnostics()
   assert(d.preparing and d.weight==1 and d.events==count+1,'Long clutch hold expired or repeated')
   assert(telemetry and telemetry.clutch>.9,'Actual clutch input never reached the vehicle')
   check.gearWhileWaiting=telemetry.gear;check.gearbox=telemetry.kind;check.longHold=true
   command("input.event('clutch',0,2)");nextStage(6)
  elseif stage==6 and elapsed-at>1 then
   local d=shifts.diagnostics();assert(not d.left and not d.right,'No-shift clutch release left a hand at the lever')
   assert((hand(d.leverSide)-baseline):length()<.004,'Hand did not return to its wheel pose')
   check.cancelledWithoutShift=true;command("input.event('clutch',1,2)");nextStage(7)
  elseif stage==7 and elapsed-at>.5 then
   local d=shifts.diagnostics();assert(d.preparing and d.weight==1,'Second clutch press did not prepare')
   count=d.events;command('controller.mainController.shiftToGearIndex(2)');nextStage(8)
  elseif stage==8 and elapsed-at>1 then
   local d=shifts.diagnostics();sample()
   assert(d.events==count and d.preparing and d.weight==1,'Actual shift repeated the reach or dropped the hand')
   hand(d.leverSide);nextStage(9)
  elseif stage==9 and elapsed-at>.15 then
   assert(telemetry and telemetry.gear==2,'Native manual gearbox did not engage second gear')
   check.actualShift=true;command("input.event('clutch',0,2)");nextStage(10)
  elseif stage==10 and elapsed-at>1.2 then
   local d=shifts.diagnostics();assert(not d.left and not d.right and d.events==count,'Completed shift generated an extra gesture')
   check.singleReturn=true;nextCase()
  elseif stage==99 and elapsed-at>2 then shutdown(0);stage=100 end
  assert(elapsed<230 or result.finished,'Native clutch regression timed out')
 end)
 if not ok then
  result.finished=true;result.error=tostring(err);result.stage=stage;result.case=cases[index]
  jsonWriteFile('/settings/hotw_clutch_result.json',result,true);nextStage(99)
 end
end
return M
