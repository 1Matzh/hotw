-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local p=require('hotw/passengers')
local stage,time,at,index=0,0,0,1
local cameras={'orbit','occupant.FL','chase','free','orbit'}
local result={success=false,cases={}};local file;local measuring;local validate=false
local function advance(n)stage=n;at=time end
local function camera(name)
 if name=='free'then commands.setFreeCamera()else commands.setGameCamera();core_camera.setByName(0,name,false)end
end
local function meshes()
 local v=be:getPlayerVehicle(0);local b=v and core_vehicle_manager.getVehicleData(v:getID());local data=b and b.vdata
 local out={};if not data then return out end
 for _,list in ipairs({data.props or {},data.flexbodies or {}})do for _,entry in pairs(list)do
  local kind=entry.originalMesh or entry.mesh
  if kind=='character_head'or kind=='character_torso'then out[#out+1]={name=entry.mesh,kind=kind,path=entry.partPath,alpha=v:getMeshAlpha(entry.mesh)}end
 end end
 return out
end
local function start(name,expectedVisible)
 measuring={name=name,state=core_replay.getState(),camera=core_camera.getActiveCamName(0),expectedVisible=expectedVisible==true,frames=0,visibleFrames=0,meshes=meshes()}
end
local function sample()
 if not measuring then return end
 measuring.frames=measuring.frames+1;local visible=false
 for _,entry in ipairs(meshes())do if entry.alpha>0 then visible=true;measuring.leak=entry end end
 if visible then measuring.visibleFrames=measuring.visibleFrames+1 end
end
local function stop()
 if not measuring then return end
 measuring.passengers=p.diagnostics();measuring.driver=require('hotw/fullBodyRenderer').diagnostics();measuring.native=gameplay_seatOccupants.getSeats(be:getPlayerVehicle(0):getID())
 result.cases[#result.cases+1]=measuring;local row=measuring;measuring=nil
 jsonWriteFile('/settings/hotw_replay_visibility_partial.json',result,true)
 if validate then assert(row.frames>10 and(row.expectedVisible and row.visibleFrames==row.frames or not row.expectedVisible and row.visibleFrames==0),'Native occupant visibility mismatch in '..row.name..': '..tostring(row.visibleFrames)..'/'..tostring(row.frames)..' frames')end
end
local function finish(err)
 measuring=nil;result.success=not err;result.error=err and tostring(err);result.finished=true
 if core_replay.getState()=='recording'then core_replay.cancelRecording()else core_replay.stopAndUnload()end
 if file then FS:removeFile(file);file=nil end
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true)
end
function M.onDrawDebug()sample()end
function M.onUpdate(dt)
 if result.finished then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>10 then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>9 then
   local ui=require('hotw/uiSettings').state();ui.general.enabled=true;ui.general.motionBlurMask=false;ui.visibility.officialDriver=false;ui.visibility.head=true;assert(require('hotw/uiSettings').apply(ui).success)
   assert(p.setOptionLink('visibility','officialDriver',true).success)
   for _,seat in ipairs(p.state().seats)do if not seat.driver then assert(p.setSeat(seat.id,true).success)end end
   settings.setValue('enableSeatOccupants',true);camera('orbit');advance(3)
  elseif stage==3 and time-at>2 then start('live_'..cameras[index]);camera(cameras[index]);advance(4)
  elseif stage==4 and time-at>1.2 then
   stop();index=index+1
   if cameras[index]then start('live_'..cameras[index]);camera(cameras[index]);at=time
   else camera('orbit');local ui=require('hotw/uiSettings').state();ui.visibility.officialDriver=true;assert(require('hotw/uiSettings').apply(ui).success);local r=core_replay.startRecording();assert(r.success,r.message);file=r.filename;result.recording=file;advance(5)end
  elseif stage==5 and time-at>6 then local ui=require('hotw/uiSettings').state();ui.visibility.officialDriver=false;assert(require('hotw/uiSettings').apply(ui).success);local r=core_replay.stopRecording({autoplayAfterStopping=true});assert(r.success,r.message);advance(6)
  elseif stage==6 and core_replay.getState()=='playback'and time-at>5 then core_replay.seek(.1);core_replay.pause(false);camera('orbit');start('playing_orbit');advance(10)
  elseif stage==10 and time-at>2 then stop();core_replay.seek(.1);camera('occupant.FL');start('playing_interior');advance(11)
  elseif stage==11 and time-at>2 then stop();index=1;core_replay.pause(true);core_replay.seek(.4);camera('orbit');advance(7)
  elseif stage==7 and time-at>1 then start('replay_'..cameras[index]);camera(cameras[index]);advance(8)
  elseif stage==8 and time-at>1.2 then
   stop();index=index+1
   if cameras[index]then core_replay.seek(index%2==0 and .7 or .2);start('replay_'..cameras[index]);camera(cameras[index]);at=time
   else screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_replay_bob','png');advance(9)end
  elseif stage==9 and time-at>1 then
   local ui=require('hotw/uiSettings').state();ui.visibility.officialDriver=true;assert(require('hotw/uiSettings').apply(ui).success);advance(12)
  elseif stage==12 and time-at>1 then start('shown_replay',true);advance(13)
  elseif stage==13 and time-at>1.2 then stop();local ui=require('hotw/uiSettings').state();ui.visibility.officialDriver=false;assert(require('hotw/uiSettings').apply(ui).success);advance(14)
  elseif stage==14 and time-at>1 then start('hidden_after_replay_toggle');advance(15)
  elseif stage==15 and time-at>1.2 then stop();finish()
  end
  assert(time<120,'Replay visibility regression timed out')
 end)
 if not ok then finish(err)end
end
return M
