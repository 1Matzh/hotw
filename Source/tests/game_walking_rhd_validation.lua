-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local p=require('hotw/passengers')
local result={success=false,finished=false}
local time,at,stage,first=0,0,0,nil
local function advance(n)stage=n;at=time end
local function finish(err)
 result.finished=true;result.success=not err;result.error=err and tostring(err)
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true);stage=99
end
local function visibleIn(id)
 local d=p.diagnostics();local count=0
 for _,a in ipairs(d.seats)do if a.visible then assert(a.vehicle==id,'Passenger stayed in wrong car');count=count+1 end end
 assert(count>0,'Passengers disappeared');return d
end
function M.uiResult(value)result.ui=value;if not value.success then finish(value.error)else advance(9)end end
function M.onUpdate(dt)
 if result.finished then return end
 time=time+(dt or 0)
 local ok,err=pcall(function()
  local v=be:getPlayerVehicle(0)
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>10 and scenetree.MissionGroup then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>10 and v then
   first=v:getID();local ui=require('hotw/uiSettings').state();ui.general.enabled=true;ui.animation.headPhysics=true;ui.visibility.officialDriver=false
   assert(require('hotw/uiSettings').apply(ui).success);p.clear()
   for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id=='default').success)end
   for _,s in ipairs(p.state().seats)do if not s.driver then assert(p.setSeat(s.id,s.id=='FR'or s.id=='RL').success)end end
   result.before=visibleIn(first);gameplay_walk.setWalkingMode(true,nil,nil,true,0);advance(3)
  elseif stage==3 and time-at>3 then
   assert(gameplay_walk.isWalking(),'Walking mode failed');result.walking=visibleIn(first)
   assert(result.walking.visible==result.before.visible,'Walking changed passenger count')
   screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_walking','png')
   gameplay_walk.setWalkingMode(false,nil,nil,true,0);be:enterVehicle(0,be:getObjectByID(first));advance(4)
  elseif stage==4 and time-at>2 then
   core_vehicles.spawnNewVehicle('slivki',{autoEnterVehicle=true,config='/vehicles/slivki/Silvia Wang 808 (M).pc',pos=vec3(5,0,.6)});advance(5)
  elseif stage==5 and time-at>14 and v and v:getID()~=first then
   assert(v:getJBeamFilename()=='slivki','Silvia did not load')
   local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
   local seats=require('hotw/seatBindings').discover(v,data);result.seats={}
   local driver,passenger
   for _,s in ipairs(seats)do
    result.seats[#result.seats+1]={id=s.id,position=s.position:toTable(),driver=s.driver}
    if s.driver then driver=s else passenger=s;assert(p.setSeat(s.id,true).success)end
   end
   assert(driver and driver.position.x<0,'RHD driver is not in right seat')
   assert(passenger and passenger.position.x>0,'RHD passenger is not in left seat')
   advance(6)
  elseif stage==6 and time-at>2 then
   result.nativePoses={}
   local bodyRenderer=require('hotw/fullBodyRenderer')
   for _,side in ipairs({'L','R'})do
    local raw,pose=bodyRenderer.getNativeHand(side);local point={}
    for n in raw:gmatch('%S+')do point[#point+1]=tonumber(n)end
    local distance=(vec3(point[1],point[2],point[3])-vec3(pose[4],pose[8],pose[12])):length()
    -- Native global transforms use float rotations composed through the
    -- hierarchy; compare within 0.2 mm rather than double-matrix precision.
    assert(distance<.0002,'Native pose transport lost '..side..' hand: '..distance..' raw='..raw)
    result.nativePoses[side]=distance
   end
   local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
   local wheel=require('hotw/wheelSelector').select(data.props,true)
   result.wheel={ref=data.nodes[wheel.idRef].pos:toTable(),mesh=wheel.originalMesh or wheel.mesh}
   result.rhd=visibleIn(v:getID())
   local body=assert(require('hotw/fullBodyRenderer').getPresentationFrame())
   local right=v:getDirectionVector():cross(v:getDirectionVectorUp())
   for _,a in ipairs(result.rhd.seats)do if a.visible then
    local offset=(vec3(a.position)-body.origin):dot(right)
    a.lateralFromDriver=offset;assert(offset<-.3 and offset>-1.5,'Passenger is outside left seat')
    assert(a.baseLegError==0,'Passenger leg pose changed')
   end end
   core_camera.setByName(0,'free',false)
   local cam=body.origin+v:getDirectionVector()*1.7+v:getDirectionVectorUp()*.5
   core_camera.setPosition(0,cam);core_camera.setRotation(0,quatFromDir(body.origin-cam,v:getDirectionVectorUp()));core_camera.setFOV(0,65)
   screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_silvia_rhd','png')
   guihooks.trigger('HotwGridAudit');advance(8)
  elseif stage==9 and time-at>1 then finish()
  end
  assert(time<170,'Walking/RHD/UI validation timed out at '..stage)
 end)
 if not ok then finish(err)end
end
return M
