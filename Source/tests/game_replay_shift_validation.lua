-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Temporary native regression; never shipped in the normal/video editions.
local M={};M.dependencies={'hotw'}
local request,stage,elapsed,at=nil,0,0,0
local result={finished=false,success=false,checks={}}
local vehicles={{'bolide',false},{'etkc',true},{'utv',false}}
local index,action,liveEvents,replayEvents,paused,pausedAt,pausedPose,file=1,1,0,0,false,0,nil,nil
local actions,seen,signalPid,trace,playStarted
local function nextStage(n)stage=n;at=elapsed;log('I','hotwReplayTest','Stage '..n..' vehicle '..index)end
-- At rest a DCT can reject a requested ratio. Exercise its real HOTW
-- observer with a controlled M1/M2 transition, then leave that packet for
-- the native recorder. Manual and CVT/selector cases use actual controls.
local function paddle(direction)
 local a,b=direction>0 and 1 or 2,direction>0 and 2 or 1
 return "local e=extensions.hotw_shiftEvents;e._testUpdate=e._testUpdate or e.updateGFX;e.onReset();e.renew();local g,n=electrics.values.gearIndex,electrics.values.gear;electrics.values.gearIndex="..a..";electrics.values.gear='M"..a.."';e._testUpdate(0);electrics.values.gearIndex="..b..";electrics.values.gear='M"..b.."';e._testUpdate(0);electrics.values.gearIndex=g;electrics.values.gear=n;e.updateGFX=function()end"
end
local function signal()
 local v=be:getPlayerVehicle(0);local d=core_vehicle_manager.getVehicleData(v:getID()).vdata
 for _,p in pairs(d.props or{})do if p.hotwReplaySignal then return v:getProp(p.pid):getDataValue(),p.pid end end
end
local function nativeHand(side)
 local raw,expected=require('hotw/fullBodyRenderer').getNativeHand(side)
 assert(raw and expected,'Native hand unavailable')
 local p={};for n in raw:gmatch('%S+')do p[#p+1]=tonumber(n)end
 assert(#p==7 and(vec3(p[1],p[2],p[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native hand differs from IK')
end
local function finish(ok,err)
 result.finished=true;result.success=ok;result.error=err;result.stage=stage
 if core_replay.getState()=='recording'then core_replay.cancelRecording()else core_replay.stopAndUnload()end
 if file then FS:removeFile(file);file=nil end
 jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true)
end
function M.onExtensionLoaded()
 request=jsonReadFile('/settings/hotw_hand_anchor_request.json');FS:removeFile('/settings/hotw_hand_anchor_request.json')
 if not request or request.expires<os.time()then request=nil end
end
function M.onUpdate(dt)
 if not request or result.finished then return end
 elapsed=elapsed+(dt or 0)
 local ok,err=pcall(function()
  local shifts=require('hotw/shiftAnimation');local d=shifts.diagnostics();local v=be:getPlayerVehicle(0)
  if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
  elseif stage==1 and elapsed-at>20 and v then core_vehicles.replaceVehicle(vehicles[index][1],index==2 and{config='vehicles/etkc/race_DCT.pc'}or{});nextStage(2)
  elseif stage==2 and elapsed-at>12 then
   assert(require('hotw/fullBodyRenderer').isDrawing(),'Driver unavailable')
   local settings=require('hotw/uiSettings').get();settings.animation.shifting=true
   local _,pid=signal();assert(pid,'Recording signal prop missing');signalPid=pid
   v:queueLuaCommand("controller.mainController.setGearboxMode('realistic');electrics.setIgnitionLevel(0);input.event('parkingbrake',1,1);input.event('brake',1,1);input.event('clutch',1,1);controller.mainController.shiftToGearIndex(0)")
   nextStage(3)
  elseif stage==3 and elapsed-at>2 then
   local r=core_replay.startRecording();assert(r.success,r.message);file=r.filename
   result.files=result.files or{};result.files[#result.files+1]=file
   actions=vehicles[index][2]and{'controller.mainController.shiftToGearIndex(2)','controller.mainController.shiftToGearIndex(0)','controller.mainController.shiftToGearIndex(-1)','controller.mainController.shiftToGearIndex(6)',paddle(1),paddle(-1)}
    or index==3 and{'controller.mainController.shiftToGearIndex(2)','controller.mainController.shiftToGearIndex(0)','controller.mainController.shiftToGearIndex(-1)','controller.mainController.shiftToGearIndex(1)'}
    or{'controller.mainController.shiftToGearIndex(1)','controller.mainController.shiftToGearIndex(2)','controller.mainController.shiftToGearIndex(3)','controller.mainController.shiftToGearIndex(2)'}
   action=1;liveEvents=d.events;seen={};trace={};nextStage(4)
  elseif stage==4 then
   local raw=signal()
   if raw~=trace.last then trace[#trace+1]={t=elapsed-at,value=raw};trace.last=raw end
   if action<=#actions and elapsed-at>action*1.5 then v:queueLuaCommand(actions[action]);action=action+1 end
   if elapsed-at>(#actions+1)*1.5 then
    liveEvents=d.events-liveEvents;assert(liveEvents>=#actions,'Live shifts missing: '..liveEvents..' '..jsonEncode(trace))
    result.checks[#result.checks+1]={model=vehicles[index][1],liveEvents=liveEvents,trace=trace,controlledPaddleSamples=vehicles[index][2],hasPaddles=d.hasPaddles}
    local r=core_replay.stopRecording({autoplayAfterStopping=true});assert(r.success,r.message)
    paused=false;pausedPose=nil;playStarted=false;nextStage(5)
   end
  elseif stage==5 then
   if core_replay.getState()=='playback'and d.replay.playing then
    core_replay.seek(0);core_replay.setSpeed(.5);core_replay.pause(false);nextStage(6)
   end
  elseif stage==6 then
   local t=core_replay.state.framePositionSeconds or 0
   if not playStarted then replayEvents=d.events;seen={};playStarted=true end
   local raw=signal();if raw~=seen.last then seen[#seen+1]={t=t,value=raw};seen.last=raw end
   if d.left or d.right then
    nativeHand('L');nativeHand('R')
    if not paused then core_replay.pause(true);paused=true;pausedAt=elapsed;pausedPose=nil;nextStage(7)end
   end
   if t>core_replay.state.totalSeconds-.15 then
    local count=d.events-replayEvents
    assert(paused and count==liveEvents,'Recorded gestures missing/duplicated: '..count..'/'..liveEvents..' '..jsonEncode(seen)..' '..jsonEncode(d))
    assert(not d.left and not d.right,'Hand did not return at replay end')
    result.checks[#result.checks+1]={model=vehicles[index][1],replayEvents=count,source=d.replay.source,halfSpeed=true,pause=true,trace=seen}
    core_replay.pause(true);replayEvents=d.events;core_replay.seek(.5);nextStage(8)
   end
  elseif stage==7 and not pausedPose and elapsed-pausedAt>.15 then
   pausedPose={weight=d.weight,stage=d.stage,left=d.left,right=d.right}
  elseif stage==7 and elapsed-pausedAt>.5 then
   assert(d.weight==pausedPose.weight and d.stage==pausedPose.stage and d.left==pausedPose.left and d.right==pausedPose.right,'Paused replay advanced a gesture')
   core_replay.pause(false);nextStage(6)
  elseif stage==8 and elapsed-at>.5 then
   assert(d.events==replayEvents,'Seek generated a phantom shift')
   core_replay.seek(.1);nextStage(9)
  elseif stage==9 and elapsed-at>.5 then
   assert(d.events==replayEvents and not d.left and not d.right,'Backward seek retained/triggered a gesture')
   result.checks[#result.checks+1]={model=vehicles[index][1],forwardBackwardSeek=true}
   core_replay.stopAndUnload();if file then FS:removeFile(file);file=nil end
   index=index+1
   if vehicles[index]then core_vehicles.replaceVehicle(vehicles[index][1],index==2 and{config='vehicles/etkc/race_DCT.pc'}or{});nextStage(2)else finish(true)end
  end
  assert(elapsed<300,'Replay regression timed out')
 end)
 if not ok then finish(false,tostring(err))end
end
return M
