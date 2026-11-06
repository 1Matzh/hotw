-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local p=require('hotw/passengers')
local stage,time,at=0,0,0
local result={success=false,cases={}};local file;local startPosition;local first,second
local function advance(n)stage=n;at=time end
local function interface(enabled,official)
 local ui=require('hotw/uiSettings').state();ui.general.enabled=enabled;ui.general.motionBlurMask=false
 ui.visibility.head=true;ui.visibility.officialDriver=official;ui.animation.headPhysics=true
 assert(require('hotw/uiSettings').apply(ui).success);assert(p.setOptionLink('visibility','officialDriver',true).success)
end
local function check(name,shown,disabled)
 local v=be:getPlayerVehicle(0);local id=v:getID();local data=core_vehicle_manager.getVehicleData(id).vdata
 local native=gameplay_seatOccupants.getSeats(id);local presence=gameplay_seatOccupants.getPlayerPresence(0)
 local row={name=name,model=v:getJBeamFilename(),native=native,presence=presence,camera=core_camera.getActiveCamName(0),passengers=p.diagnostics(),driver=require('hotw/fullBodyRenderer').diagnostics(),meshes={}}
 assert(presence and presence.vehicleId==id,'Local player detached from vehicle')
 if not disabled then
  assert(not presence.seatId and(presence.permissionMode=='driver'or presence.permissionMode=='unrestricted'),'Unseated player lost driving permission')
  assert(row.driver.drawing and row.passengers.visible==3,'HOTW characters disappeared')
  for _,seat in ipairs(native)do assert(seat.occupied==shown,'Unexpected native occupancy in '..name..' '..seat.seatId);if shown then assert(seat.occupantType=='dummy','Expected only explicit official dummies')end end
 else
  assert(presence.seatId and row.passengers.visible==0,'Disable did not restore seated player')
  for _,seat in ipairs(native)do assert(seat.occupied==seat.isDriver,'Disable left native HOTW dummies')end
 end
 for _,list in ipairs({data.props or {},data.flexbodies or {}})do for _,entry in pairs(list)do
  local kind=entry.originalMesh or entry.mesh
  if kind=='character_head'or kind=='character_torso'then
   local alpha=v:getMeshAlpha(entry.mesh);row.meshes[#row.meshes+1]={name=entry.mesh,alpha=alpha}
   if not shown and not disabled then local ok,hidden=pcall(function()return v:getMeshHiddenInRenderView(entry.mesh,0)end);row.renderViewGetter=ok;row.renderViewResult=tostring(hidden);if ok then assert(hidden,'Empty native occupant was not masked: '..name)end end
  end
 end end
 result.cases[#result.cases+1]=row;jsonWriteFile('/settings/hotw_empty_native_partial.json',result,true)
end
local function camera(name)
 if name=='free'then commands.setFreeCamera()else commands.setGameCamera();core_camera.setByName(0,name,false)end
end
local function finish(err)
 result.success=not err;result.error=err and tostring(err);result.finished=true
 if core_replay.getState()=='recording'then core_replay.cancelRecording()elseif core_replay.getState()=='playback'then core_replay.stopAndUnload()end
 if file then FS:removeFile(file);file=nil end
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true)
end
function M.onUpdate(dt)
 if result.finished then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>10 then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>9 then
   interface(true,false);for _,seat in ipairs(p.state().seats)do if not seat.driver then assert(p.setSeat(seat.id,true).success)end end
   camera('orbit');first=be:getPlayerVehicle(0):getID();advance(3)
  elseif stage==3 and time-at>2 then check('empty_default',false);camera('occupant.FL');advance(4)
  elseif stage==4 and time-at>2 then
   check('empty_interior',false);startPosition=be:getPlayerVehicle(0):getPosition()
   be:getPlayerVehicle(0):queueLuaCommand([[electrics.setIgnitionLevel(2);input.event('parkingbrake',0,1);controller.mainController.setState({grb_bhv='arcade',grb_mde='D'});input.event('throttle',.5,1)]]);advance(5)
  elseif stage==5 and time-at>5 then
   result.distance=(be:getPlayerVehicle(0):getPosition()-startPosition):length();assert(result.distance>3,'Empty-seat driving was blocked')
   check('empty_driving',false);be:getPlayerVehicle(0):queueLuaCommand([[input.event('throttle',0,1);input.event('brake',1,1)]]);interface(true,true);camera('orbit');advance(6)
  elseif stage==6 and time-at>2 then check('official_enabled',true);interface(true,false);advance(7)
  elseif stage==7 and time-at>2 then check('official_disabled',false);interface(false,false);advance(8)
  elseif stage==8 and time-at>2 then check('mod_disabled',false,true);interface(true,false);advance(9)
  elseif stage==9 and time-at>2 then check('mod_reenabled',false);core_vehicles.spawnNewVehicle('legran',{autoEnterVehicle=true,pos=be:getPlayerVehicle(0):getPosition()+vec3(10,0,.5)});advance(10)
  elseif stage==10 and time-at>9 then second=be:getPlayerVehicle(0):getID();check('second_vehicle_empty',false);extensions.core_input_vehicleSwitching.switchCycleVehicle(0,1);advance(11)
  elseif stage==11 and time-at>2 then assert(be:getPlayerVehicle(0):getID()==first);check('tab_back_empty',false);interface(true,true);camera('orbit');local r=core_replay.startRecording();assert(r.success,r.message);file=r.filename;result.recording=file;advance(12)
  elseif stage==12 and time-at>5 then interface(true,false);local r=core_replay.stopRecording({autoplayAfterStopping=true});assert(r.success,r.message);advance(13)
  elseif stage==13 and core_replay.getState()=='playback'and time-at>5 then core_replay.seek(.1);core_replay.pause(false);camera('orbit');advance(19)
  elseif stage==19 and time-at>2 then check('replay_empty_playing',false);core_replay.pause(true);core_replay.seek(.4);camera('occupant.FL');advance(14)
  elseif stage==14 and time-at>2 then check('replay_empty_interior',false);core_replay.seek(.7);camera('free');advance(15)
  elseif stage==15 and time-at>2 then check('replay_empty_free',false);interface(true,true);camera('orbit');advance(16)
  elseif stage==16 and time-at>2 then check('replay_official_enabled',true);interface(true,false);core_replay.seek(.2);advance(17)
  elseif stage==17 and time-at>2 then check('replay_official_disabled',false);screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_empty_native','png');advance(18)
  elseif stage==18 and time-at>1 then finish()
  end
  assert(time<145,'Empty-seat integration timed out')
 end)
 if not ok then finish(err)end
end
return M
