-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local p=require('hotw/passengers');local shifts=require('hotw/shiftAnimation')
local cars={{model='sbr',config='electric_800',electric=true},{model='vivace',config='vivace_E',electric=true},{model='utv',config='base',electric=false}}
local modes={{'N',0},{'D',2},{'R',-1},{'P',1},{'N',0}}
local stage,time,at,car,index=0,0,0,1,1
local result={success=false,cases={},cameras={}};local starts,before,events=0,0,0;local moved=false;local sampled;local lastSample=0;local oldEvent;local startPosition
local function advance(n)stage=n;at=time end
local function finish(err)
 result.success=not err;result.error=err and tostring(err);result.finished=true
 if oldEvent and extensions.hotw then extensions.hotw.onShiftEvent=oldEvent end
 local v=be:getPlayerVehicle(0);if v then v:queueLuaCommand([[input.event('throttle',0,1);input.event('brake',1,1)]])end
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true)
end
function M.sample(value)sampled=value end
local function read(vehicle)
 vehicle:queueLuaCommand([[local g=powertrain.getDevicesByCategory('gearbox');local kinds={};for _,d in pairs(g)do kinds[#kinds+1]=d.type end;obj:queueGameEngineLua('extensions.hotwTabTest.sample('..serialize({gear=electrics.values.gear,index=electrics.values.gearIndex,packet=electrics.values.hotwShiftReplay,gearboxes=kinds})..')')]])
end
local function cameras(name)
 local v=be:getPlayerVehicle(0);local raw=core_camera.getCameraDataById(v:getID());local state=p.state();local row={name=name,active=core_camera.getActiveCamName(0),seats={}}
 for _,seat in ipairs(state.seats)do
  local camera=raw['occupant.'..seat.id]
  if camera then
   local expected=seat.driver or seat.enabled
   assert(camera.hidden==not expected,'Wrong camera availability: '..name..' '..seat.id)
   row.seats[#row.seats+1]={id=seat.id,enabled=not camera.hidden,driver=seat.driver}
  end
 end
 result.cameras[#result.cameras+1]=row
end
function M.onUpdate(dt)
 if result.finished then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  local v=be:getPlayerVehicle(0)
  if stage==0 and time>4 then
   oldEvent=extensions.hotw.onShiftEvent;extensions.hotw.onShiftEvent=function(id,kind,direction,token,phase)if phase=='begin'then starts=starts+1 end;return oldEvent(id,kind,direction,token,phase)end
   freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>10 then core_vehicles.replaceVehicle(cars[car].model,{config='/vehicles/'..cars[car].model..'/'..cars[car].config..'.pc'});advance(2)
  elseif stage==2 and time-at>9 then
   local ui=require('hotw/uiSettings').state();ui.general.enabled=true;ui.general.motionBlurMask=true;ui.animation.shifting=true;ui.visibility.officialDriver=false;assert(require('hotw/uiSettings').apply(ui).success)
   if car==1 then for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id=='default').success)end end
   assert(require('hotw/fullBodyRenderer').isDrawing(),'Driver missing')
   assert(shifts.diagnostics().target.present,'Physical selector not detected')
   for _,seat in ipairs(p.state().seats)do if not seat.driver then assert(p.setSeat(seat.id,false).success)end end
   commands.setGameCamera();core_camera.setByName(0,'orbit',false)
   v:queueLuaCommand([[controller.mainController.setGearboxMode('realistic');electrics.setIgnitionLevel(3);input.event('parkingbrake',1,1);input.event('brake',1,1);controller.mainController.shiftToGearIndex(1)]])
   advance(3)
  elseif stage==3 and time-at>1 then
   cameras('empty_'..cars[car].model)
   index=1;before=starts;events=shifts.diagnostics().events;moved=false;sampled=nil
   v:queueLuaCommand('controller.mainController.shiftToGearIndex('..modes[index][2]..')');advance(4)
  elseif stage==4 then
   local d=shifts.diagnostics()
   if(d.left=='lever'or d.right=='lever')and d.stage=='hold'and d.contactError and d.contactError<.0001 then moved=true end
   if time-at>.7 and not sampled and time-lastSample>.2 then read(v);lastSample=time end
   if time-at>1.25 and sampled then
    assert(tostring(sampled.gear):sub(1,1)==modes[index][1],'Selector did not enter '..modes[index][1]..': '..jsonEncode(sampled))
    assert(starts==before+1 and d.events==events+1 and moved,'Missing or duplicate hand/selector event: '..cars[car].model..' '..modes[index][1])
    assert(not d.left and not d.right,'Hand did not return to wheel')
    result.cases[#result.cases+1]={model=cars[car].model,config=cars[car].config,mode=modes[index][1],events=starts-before,hand=d.leverSide,packet=sampled.packet,gearboxes=sampled.gearboxes}
    index=index+1
    if modes[index]then before=starts;events=d.events;moved=false;sampled=nil;v:queueLuaCommand('controller.mainController.shiftToGearIndex('..modes[index][2]..')');at=time
    else v:queueLuaCommand('controller.mainController.shiftToGearIndex(2)');advance(5)end
   end
  elseif stage==5 and time-at>1 then
   before=starts;startPosition=v:getPosition();v:queueLuaCommand([[input.event('parkingbrake',0,1);input.event('brake',0,1);input.event('throttle',.5,1)]]);advance(6)
  elseif stage==6 and time-at>5 then
   assert(starts==before,'Driving emitted phantom selector shift')
   assert((v:getPosition()-startPosition):length()>2,'Driving test remained stationary')
   result.cases[#result.cases+1]={model=cars[car].model,driving=true,extraEvents=0}
   v:queueLuaCommand([[input.event('throttle',0,1);input.event('brake',1,1)]])
   if car==2 then assert(p.setSeat('FR',true).success);advance(7)else car=car+1;if cars[car]then advance(1);at=time-10 else finish()end end
  elseif stage==7 and time-at>1 then
   cameras('front_passenger');core_camera.setByName(0,'occupant.FR',false);advance(8)
  elseif stage==8 and time-at>1 then
   assert(core_camera.getActiveCamName(0)=='occupant.FR','Passenger camera did not activate');assert(p.setSeat('FR',false).success);advance(9)
  elseif stage==9 and time-at>1 then
   cameras('removed_current_passenger');assert(core_camera.getActiveCamName(0)=='occupant.FL','Removing current passenger did not restore driver camera')
   for _,s in ipairs(p.state().seats)do if not s.driver and s.row>1 then assert(p.setSeat(s.id,true).success)end end;advance(10)
  elseif stage==10 and time-at>1 then cameras('rear_passengers');car=car+1;advance(1);at=time-10
  end
  assert(time<170,'Electric/camera integration timed out')
 end)
 if not ok then finish(err)end
end
return M
