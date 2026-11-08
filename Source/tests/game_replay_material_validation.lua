-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local p=require('hotw/passengers');local r=require('hotw/fullBodyRenderer');local ui=require('hotw/uiSettings')
local stage,time,at,index=0,0,0,1;local result={success=false,cases={}};local window,vehicle,freeView
local file
local recordOriginal=true
-- Record the real Bob meshes, then reopen that recording with the replacement.
-- This exercises existing replay topology rather than only clean new recordings.
function M.onJbeamLoadingPhase2(_,id,data)
 if not recordOriginal then return end
 for _,entry in pairs(data.props or {})do if entry.mesh=='hotw_native_occupant_empty'then entry.mesh='character_head'end end
 for _,entry in pairs(data.flexbodies or {})do if entry.mesh=='hotw_native_occupant_empty'then entry.mesh='character_torso'end end
end
local cases={{name='playing'},{name='paused',paused=true},{name='resumed'},{name='seek',seek=.6},
 {name='driver_camera',camera='occupant.FL'},{name='passenger_camera',camera='occupant.FR'},{name='rear_camera',camera='occupant.RL'},
 {name='seat_menu_paused',menu=true,paused=true},{name='seat_menu_resumed',menu=true},{name='after_seat_menu'},
 {name='slow',speed=.5},{name='fast',speed=2},{name='mask_disabled',mask=false},{name='mod_disabled',disabled=true}}
local function advance(n)stage=n;at=time end
local function finish(err)
 result.success=not err;result.error=err and tostring(err);result.finished=true;stage=99
 if ui_pause_vehicleConfigurationOccupants then ui_pause_vehicleConfigurationOccupants.endSession()end
 core_replay.stopAndUnload()
 if file then FS:removeFile(file);if FS:fileExists(file..'.rplMeta.json')then FS:removeFile(file..'.rplMeta.json')end end
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true)
end
local function configure()
 local c=cases[index];vehicle=assert(be:getPlayerVehicle(0));core_replay.pause(true);core_replay.seek(c.seek or .1);core_replay.setSpeed(c.speed or 1)
 local settings=ui.state();settings.general.enabled=not c.disabled;settings.general.motionBlurMask=c.mask~=false;assert(ui.apply(settings).success)
 if c.menu then extensions.load('ui_pause_vehicleConfigurationOccupants');ui_pause_vehicleConfigurationOccupants.beginSession(false);ui_pause_vehicleConfigurationOccupants.setOccupantTabActive(true)
 elseif ui_pause_vehicleConfigurationOccupants then ui_pause_vehicleConfigurationOccupants.endSession()end
 freeView=not c.camera
 if freeView then commands.setFreeCamera()else commands.setGameCamera();core_camera.setByName(0,c.camera,false)end
 core_replay.pause(c.paused==true);advance(4)
end
function M.onPreRender()
 if freeView and vehicle then
  local up,front=vehicle:getDirectionVectorUp(),vehicle:getDirectionVector()
  local target=vehicle:getPosition()+up*1.15;local camera=target+front*3.5+up*.1
  core_camera.setPosition(0,camera);core_camera.setRotation(0,quatFromDir(target-camera,up));core_camera.setFOV(0,48)
 end
end
function M.onDrawDebug()
 if not window then return end
 local data=core_vehicle_manager.getVehicleData(vehicle:getID()).vdata;local c=cases[index]
 window.frames=window.frames+1
 for _,list in ipairs({data.props or {},data.flexbodies or {}})do for _,e in pairs(list)do
  local kind=e.originalMesh or e.mesh
  if kind=='character_head'or kind=='character_torso'then window.positiveAlphaSamples=window.positiveAlphaSamples+1 end
 end end
end
function M.onUpdate(dt)
 if result.finished then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>8 and scenetree.MissionGroup then core_vehicles.replaceVehicle('sunburst2',{});advance(2)
  elseif stage==2 and time-at>8 and be:getPlayerVehicle(0)then
   vehicle=be:getPlayerVehicle(0);local settings=ui.state();settings.general.enabled=true;assert(ui.apply(settings).success)
   for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id=='ada').success)end
   for _,seat in ipairs(p.state().seats)do if not seat.driver then assert(p.setSeat(seat.id,true).success)end end
   for _,seat in ipairs(gameplay_seatOccupants.getSeats(vehicle:getID()))do if not seat.isDriver then assert(gameplay_seatOccupants.setDummyOccupant(vehicle:getID(),seat.seatId))end end
   advance(20)
  elseif stage==20 and time-at>2 then
   local recording=core_replay.startRecording();assert(recording.success,recording.message);file=recording.filename;result.recording=file;advance(21)
  elseif stage==21 and time-at>4 then
   assert(core_replay.stopRecording({autoplayAfterStopping=false}).success)
   recordOriginal=false
   require('jbeam/io').onFileChanged('/vehicles/common/passengers/occupant_generic.jbeam','modified')
   require('jbeam/loader').onFileChanged('/vehicles/common/passengers/occupant_generic.jbeam','modified')
   -- Playback can reuse the active vehicle in the same level. Remove the
   -- fixture car so it rebuilds the recorded configuration with the mounted part.
   assert(vehicle:getJBeamFilename()=='sunburst2')
   vehicle:delete();vehicle=nil
   local settings=ui.state();assert(ui.apply(settings).success)
   assert(core_replay.loadFile(file,true).success);advance(3)
  elseif stage==3 and time-at>5 and core_replay.getState()=='playback'then configure()
  elseif stage==4 and time-at>.8 then
   window={name=cases[index].name,frames=0,positiveAlphaSamples=0}
   for _,s in ipairs(gameplay_seatOccupants.getSeats(vehicle:getID()))do if s.isDriver then window.driverPath=s.partPath end end
   advance(5)
  elseif stage==5 and time-at>1.5 then
   local row=window;window=nil;row.native=gameplay_seatOccupants.getSeats(vehicle:getID());row.drawing=r.isDrawing();local actors=p.diagnostics();row.passengers=actors.visible
   row.passengerPositions=actors.seats
   row.camera=core_camera.getActiveCamName(0)
   local expectedCamera=cases[index].camera
   if expectedCamera then assert(row.camera==expectedCamera,'Requested '..expectedCamera..', got '..tostring(row.camera))end
   for _,actor in ipairs(actors.seats)do if actor.visible then assert((vec3(unpack(actor.position))-vehicle:getPosition()):length()<4,'Passenger replay transform is outside the car')end end
   if row.drawing then assert((r.getPresentationFrame().origin-vehicle:getPosition()):length()<4,'Driver replay transform is outside the car')end
   row.renderedNative={};row.meshNames=vehicle:getMeshNames()
   for _,kind in ipairs({'prop','flex'})do
    local count=kind=='prop'and vehicle:getPropCount()or vehicle:getFlexmeshCount()
    for id=0,count-1 do
     local object=kind=='prop'and vehicle:getProp(id)or vehicle:getFlexmesh(id)
     if object then local name=object:getMeshName()
      assert(not name:match('^character_'),'Rendered Bob geometry remains loaded: '..name)
      if name:find('hotw_native_occupant_empty',1,true)then row.renderedNative[#row.renderedNative+1]={kind=kind,id=id,name=name,alpha=object:getAlpha(),namedAlpha=vehicle:getMeshAlpha(name)}end
     end
    end
   end
   result.cases[#result.cases+1]=row
   assert(row.frames>10,'No frames')
   assert(row.drawing==not cases[index].disabled,'Driver activation mismatch')
   if cases[index].disabled then assert(row.passengers==0,'HOTW passengers remained after disabling')else assert(row.passengers==3,'HOTW passengers disappeared')end
   screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_finalmaterial_'..row.name,'png')
   advance(6)
  elseif stage==6 and time-at>.4 then index=index+1;if cases[index]then configure()else finish()end
  end
  assert(time<175,'Native occupant replacement validation timed out')
 end)
 if not ok then finish(err)end
end
return M
