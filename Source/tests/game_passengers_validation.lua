-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local stage,time,at=0,0,0
local result={success=false,finished=false,legacy={}}
local models={'jagftype15kene','bmwm8f92','ew213'}
local modelIndex=1
local function replaceLegacy()
 core_vehicles.replaceVehicle(models[modelIndex],modelIndex==3 and {config='/vehicles/ew213/e63.pc'}or nil)
end
local function closeCamera(vehicle)
 local q=quatFromDir(-vehicle:getDirectionVector(),vehicle:getDirectionVectorUp())
 local position=vehicle:getPosition()+q*vec3(-2.2,.3,1.5)
 local target=vehicle:getPosition()+q*vec3(0,.5,1)
 local rotation=quatFromDir(target-position,vehicle:getDirectionVectorUp())
 commands.setFreeCamera()
 core_camera.setPosRot(0,position.x,position.y,position.z,rotation.x,rotation.y,rotation.z,rotation.w)
end
local p=require('hotw/passengers')
local function finish(err)
  result.success=not err;result.error=err and tostring(err);result.finished=true
  jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true);stage=99
end
function M.uiResult(value)
  result.ui=value
  if not value.success then finish(value.error);return end
  stage=6;at=time
end
function M.onUpdate(dt)
 time=time+dt
 local ok,err=pcall(function()
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');stage=1;at=time
  elseif stage==1 and time-at>15 and be:getPlayerVehicle(0)then core_vehicles.replaceVehicle('etk800');stage=2;at=time
  elseif stage==2 and time-at>10 then
   p.clear()
   local ui=require('hotw/uiSettings');local interface=ui.state()
   interface.animation.headPhysics=true;interface.animation.headStraight=true;interface.visibility.officialDriver=false
   assert(ui.apply(interface).success);assert(p.setOptionLink('animation','headPhysics',true).success)
   local state=p.state();result.seats=state;assert(#state.seats==4,'ETK seat discovery failed')
   assert(require('hotw/seatAnchor').diagnostics().kind=='seat nodes','Driver not anchored to its physical seat')
   local characters=require('hotw/characters').state().characters
   for _,c in ipairs(characters)do assert(p.setAllowed(c.id,c.id=='default').success)end
   assert(gameplay_seatOccupants.setDummyOccupant(be:getPlayerVehicle(0):getID(),'FR',89),'Pre-existing native passenger setup failed')
   for _,seat in ipairs(state.seats)do if not seat.driver then
     assert(seat.available,'Physical seat unavailable: '..seat.id)
     assert(p.setSeat(seat.id,true).success,'Passenger create failed: '..seat.id)
   end end
   assert(not p.setSeat('FL',true).success,'Driver seat was overwritten')
   p.presenceChanged();p.step(0,0)
   for _,entry in ipairs(gameplay_seatOccupants.getSeats(be:getPlayerVehicle(0):getID()))do
    if not entry.isDriver then assert(entry.occupied and entry.occupantType=='dummy','HOTW passenger physics placeholder missing')end
   end
   local vehicle=be:getPlayerVehicle(0);local data=core_vehicle_manager.getVehicleData(vehicle:getID()).vdata
   local nativePath;for _,entry in ipairs(gameplay_seatOccupants.getSeats(vehicle:getID()))do if entry.seatId=='FR'then nativePath=entry.partPath end end
   for _,list in ipairs({data.props or {},data.flexbodies or {}})do for _,mesh in pairs(list)do
    if mesh.partPath==nativePath and(mesh.originalMesh=='character_head'or mesh.originalMesh=='character_torso')then assert(vehicle:getMeshAlpha(mesh.mesh)==0,'Native passenger overlaps HOTW')end
   end end
   result.before=p.diagnostics();assert(result.before.actors==3 and result.before.visible==3 and result.before.models==1,'Shared passenger models failed')
   core_camera.setByName(0,'orbit');stage=3;at=time
  elseif stage==3 and time-at>2 then
   screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_passengers','png')
   local vehicle=be:getPlayerVehicle(0);vehicle:queueLuaCommand('electrics.setIgnitionLevel(2);input.event("parkingbrake",0,1);controller.mainController.setState({grb_bhv="arcade",grb_mde="D"});input.event("throttle",0.5,1)')
   stage=4;at=time
  elseif stage==4 and time-at>3 then
   local diag=p.diagnostics();assert(diag.actors==3 and diag.models==1 and diag.visible==3,'Driving rebuilt or lost passengers')
   local v=be:getPlayerVehicle(0);local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
   local seats=require('hotw/seatBindings').discover(v,data)
   local driver;for _,s in ipairs(seats)do if s.driver then driver=s end end
   local dp,dr=require('hotw/seatBindings').world(v,driver)
   local frame=require('hotw/fullBodyRenderer').getPresentationFrame()
   result.driver=require('hotw/fullBodyRenderer').diagnostics()
   local offset=dr:inversed()*(frame.origin-dp)
   result.velocity=v:getVelocity():length();assert(result.velocity>.5,'Driving test did not move the vehicle')
   for _,a in ipairs(diag.seats)do
    for _,seat in ipairs(seats)do if a.seat==seat.id then
     local expected,rotation=require('hotw/seatBindings').world(v,seat);expected=expected+rotation*offset
     assert((vec3(a.position)-expected):length()<.04,'Passenger did not follow seat while driving')
     assert((vec3(a.up)-frame.rotation*vec3(0,0,1)):length()<.05,'Passenger up axis differs from calibrated driver')
     assert((vec3(a.forward)-frame.rotation*vec3(0,-1,0)):length()<.05,'Passenger faces away from calibrated driver')
     local values={};for n in (a.nativeHead or ''):gmatch('%S+')do values[#values+1]=tonumber(n)end
     assert(#values==7,'Passenger native pose inspection missing')
     assert(a.physics.source=='native occupant','Passenger head is not using its native physics')
     assert(a.baseLegError==0,'Passenger legs differ from driver base')
     for _,old in ipairs(result.before.seats)do if old.seat==a.seat then
      for side,chain in pairs(a.legs)do for i,matrix in ipairs(chain)do for n=1,16 do
       assert(math.abs(matrix[n]-old.legs[side][i][n])<1e-10,'Passenger legs moved while driver pedals moved')
      end end end
     end end
    end end
   end
   v:queueLuaCommand('input.event("throttle",0,1);input.event("brake",1,1)')
   assert(p.setSeat('RL',false).success);assert(p.diagnostics().actors==2,'Passenger remove failed')
   result.afterDriving=diag
   guihooks.trigger('HotwPassengerUITest');stage=5;at=time
  elseif stage==5 and time-at>80 then error('Passenger UI timed out')
  elseif stage==6 and time-at>1 then
   local state=p.state();for _,seat in ipairs(state.seats)do if not seat.driver then assert(p.setSeat(seat.id,false).success)end end
   assert(p.diagnostics().actors==0,'Passengers remain after removal')
   for _,entry in ipairs(gameplay_seatOccupants.getSeats(be:getPlayerVehicle(0):getID()))do if not entry.isDriver then
     assert(entry.occupied==(entry.seatId=='FR'),'Native cleanup removed an existing dummy or left an owned one')
   end end
   core_vehicles.replaceVehicle('covet');stage=7;at=time
  elseif stage==7 and time-at>9 then
   local state=p.state();result.secondVehicle=state
   assert(#state.seats>=2,'Second vehicle seat discovery failed')
   for _,seat in ipairs(state.seats)do if not seat.driver then assert(not seat.enabled,'Other vehicle inherited passengers')end end
   for _,seat in ipairs(state.seats)do if not seat.driver then assert(p.setSeat(seat.id,true).success)end end
   p.step(1/60,1/60)
   result.covet=p.diagnostics()
   for _,actor in ipairs(result.covet.seats)do assert(actor.baseLegError==0,'Covet passenger leg pose changed')end
   p.clear();assert(p.diagnostics().actors==0 and p.diagnostics().models==0,'Passenger cleanup leaked objects')
   replaceLegacy();stage=8;at=time
  elseif stage==8 and time-at>12 then
   p.clear()
   local v=be:getPlayerVehicle(0);local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
   assert(v:getJBeamFilename()==models[modelIndex],'Modded vehicle did not load: '..models[modelIndex])
   local seats=require('hotw/seatBindings').discover(v,data)
   local entry={model=models[modelIndex],state=p.state(),seats={},initialPosition=v:getPosition():toTable()}
   result.legacy[modelIndex]=entry
   for _,seat in ipairs(seats)do
    entry.seats[#entry.seats+1]={id=seat.id,legacy=seat.legacy,driver=seat.driver,position=seat.position:toTable(),reference=seat.reference.kind}
   end
   local expected=modelIndex==1 and 2 or 4
   assert(#seats==expected,'Legacy seat count: '..models[modelIndex]..' expected '..expected..', found '..#seats)
   for _,seat in ipairs(seats)do
    assert(seat.legacy and seat.available,'Legacy seat binding missing')
    if not seat.driver then local changed=p.setSeat(seat.id,true);assert(changed.success,changed.message)end
   end
   p.step(1/60,1/60);entry.before=p.diagnostics()
   assert(entry.before.visible==expected-1,'Legacy passenger did not render')
   closeCamera(v)
   v:queueLuaCommand('electrics.setIgnitionLevel(2);input.event("parkingbrake",0,1);controller.mainController.setState({grb_bhv="arcade",grb_mde="D"});input.event("throttle",0.5,1)')
   simTimeAuthority.pause(false)
   local velocity=v:getDirectionVector()*6
   v:applyClusterVelocityScaleAdd(v:getRefNodeId(),1,velocity.x,velocity.y,velocity.z)
   stage=9;at=time
  elseif stage==9 and time-at>3 then
   screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_legacy_'..modelIndex,'png')
   local entry=result.legacy[modelIndex];entry.after=p.diagnostics()
   local v=be:getPlayerVehicle(0);local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
   entry.velocity=v:getVelocity():length();entry.displacement=(v:getPosition()-vec3(entry.initialPosition)):length()
   assert(entry.displacement>.5,'Legacy vehicle did not move: '..entry.model)
   local seats=require('hotw/seatBindings').discover(v,data);local driver
   for _,seat in ipairs(seats)do if seat.driver then driver=seat end end
   local dp,dr=require('hotw/seatBindings').world(v,driver)
   local body=require('hotw/fullBodyRenderer').getPresentationFrame()
   local offset=dr:inversed()*(body.origin-dp)
   for _,actor in ipairs(entry.after.seats)do for _,seat in ipairs(seats)do if actor.seat==seat.id then
    local position,rotation=require('hotw/seatBindings').world(v,seat)
    assert((vec3(actor.position)-(position+rotation*offset)):length()<.04,'Legacy passenger slid off seat')
    local expectedRotation=body.rotation*dr:inversed()*rotation
    actor.seatPositionError=(vec3(actor.position)-(position+rotation*offset)):length()
    actor.seatRotationError=(vec3(actor.up)-expectedRotation*vec3(0,0,1)):length()
    assert(actor.seatRotationError<.05,'Legacy passenger orientation differs from seat-calibrated driver')
    assert((vec3(actor.forward)-expectedRotation*vec3(0,-1,0)):length()<.05,'Legacy passenger faces away from seat-calibrated driver')
   end end end
   assert(entry.after.visible==entry.before.visible,'Legacy passenger disappeared while driving')
   for _,actor in ipairs(entry.after.seats)do
    assert(actor.baseLegError==0,'Legacy passenger leg pose changed')
    assert(actor.physics.source=='inertia','Legacy passenger borrowed an unrelated native head')
   end
   p.clear();modelIndex=modelIndex+1
   if models[modelIndex]then replaceLegacy();stage=8;at=time else finish()end
  end
  if time>260 and not result.finished then error('Passenger test timed out')end
 end)
 if not ok then finish(err)end
end
return M
