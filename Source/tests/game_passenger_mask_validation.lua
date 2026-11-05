-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local p=require('hotw/passengers')
local bindings=require('hotw/seatBindings')
local renderer=require('hotw/passengerActors')
local mask=require('hotw/motionBlurMask')
local result={success=false,finished=false}
local stage,time,at=0,0,0
local function nextStage(value)stage=value;at=time end
local function finish(err)
 result.success=not err;result.finished=true;result.error=err and tostring(err)
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true);stage=99
end
function M.uiResult(value)result.ui=value;if value.success then nextStage(4)else finish(value.error)end end
local function checkHeight(v,height)
 local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
 local seats=bindings.discover(v,data);local driver
 for _,s in ipairs(seats)do if s.driver then driver=s end end
 local dp,dr=bindings.world(v,driver);local body=require('hotw/fullBodyRenderer').getPresentationFrame()
 local offset=dr:inversed()*(body.origin-dp)
 local errors={}
 for _,actor in ipairs(p.diagnostics().seats)do for _,seat in ipairs(seats)do if seat.id==actor.seat then
  local pos,rot=bindings.world(v,seat)
  local expected=pos+rot*offset+(seat.row>1 and v:getDirectionVectorUp()*height or vec3(0,0,0))
  local error=(vec3(actor.position)-expected):length();assert(error<.005,'Wrong passenger height: '..seat.id)
  errors[seat.id]=error;assert(actor.baseLegError==0,'Height deformed passenger legs')
 end end end
 return errors
end
local function rearHeads()
 local result={}
 for actor in pairs(renderer.maskActors())do if actor.visible then
  local a=actor.out[actor.spec.names['DRIVER:RIG_Head']]
  local point=actor.position+actor.rotation*vec3(a[4],a[8],a[12])
  result[#result+1]={point=point,seat=actor.object:getName()}
 end end
 return result
end
local function camera(v)
 local heads=rearHeads();local target=vec3(0,0,0)
 for _,head in ipairs(heads)do target=target+head.point end
 target=target/math.max(1,#heads)+v:getDirectionVectorUp()*.08
 local position=target+v:getDirectionVector()*1.25
 core_camera.setByName(0,'free',false)
 core_camera.setPosition(0,position)
 core_camera.setRotation(v:getID(),quatFromDir(target-position,v:getDirectionVectorUp()))
 core_camera.setFOV(v:getID(),85)
end
local function capture(name)screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_'..name,'png')end
function M.onUpdate(dt)
 time=time+(dt or 0)
 local ok,err=pcall(function()
  local v=be:getPlayerVehicle(0)
  if stage>=6 and stage<=10 and v then
   local velocity=v:getDirectionVector()*18
   v:applyClusterVelocityScaleAdd(v:getRefNodeId(),0,velocity.x,velocity.y,velocity.z)
   camera(v)
  end
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);nextStage(1)
  elseif stage==1 and time-at>10 and scenetree.MissionGroup then core_vehicles.spawnNewVehicle('etk800',{autoEnterVehicle=true,pos=vec3(0,0,.6)});nextStage(2)
  elseif stage==2 and time-at>10 then
   local ui=require('hotw/uiSettings');local values=ui.state()
   values.general.enabled=true;values.general.motionBlurMask=true;values.visibility.head=true
   values.animation.headStraight=true;values.animation.headPhysics=true;values.debug.enabled=false
   assert(ui.apply(values).success);p.clear();assert(p.setRearHeight(0).success)
   for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id=='default').success)end
   for _,seat in ipairs(p.state().seats)do if not seat.driver then assert(p.setSeat(seat.id,seat.id~='RL').success)end end
   guihooks.trigger('HotwPassengerUITest');nextStage(3)
  elseif stage==3 and time-at>80 then error('Height UI timeout')
  elseif stage==4 and time-at>1 then
   result.sliderHeight=p.state().rearHeight
   assert(math.abs(result.sliderHeight+.12)<1e-6,'Native height slider did not save: '..tostring(result.sliderHeight))
   result.height=checkHeight(v,-.12);result.before=p.diagnostics()
   assert(p.setRearHeight(-.20).success);nextStage(5)
  elseif stage==5 and time-at>1 then
   result.heightLower=checkHeight(v,-.20)
   assert(p.diagnostics().models==result.before.models,'Height recompiled models')
   assert(p.setSeat('FR',false).success);assert(p.setSeat('RL',true).success);assert(p.setSeat('RR',true).success)
   local ui=require('hotw/uiSettings');local values=ui.state();values.debug.enabled=true;values.debug.mask=true
   assert(ui.apply(values).success)
   settings.setValue('PostFXMotionBlurEnabled',true);settings.setValue('PostFXMotionBlurStrength',1.5);settings.setValue('PostFXMotionBlurPlayerVehicle',true)
   simTimeAuthority.pause(false);nextStage(6)
  elseif stage==6 and time-at>2 then
   result.mask=mask.diagnostics();assert(result.mask.active and result.mask.actors>=2 and not result.mask.error,'Rear mask targets unavailable')
   result.speed=v:getVelocity():length();assert(result.speed>5,'Mask vehicle did not move')
   capture('rear_mask_overlay');nextStage(7)
  elseif stage==7 and time-at>.5 then
   local ui=require('hotw/uiSettings');local values=ui.state();values.debug.enabled=false;values.debug.mask=false
   assert(ui.apply(values).success);nextStage(8)
  elseif stage==8 and time-at>1 then capture('rear_mask_protected');nextStage(9)
  elseif stage==9 and time-at>.5 then
   local ui=require('hotw/uiSettings');local values=ui.state();values.general.motionBlurMask=false
   assert(ui.apply(values).success);nextStage(10)
  elseif stage==10 and time-at>1 then
   assert(not mask.diagnostics().active,'Mask disable failed');capture('rear_mask_unprotected')
   core_vehicles.replaceVehicle('covet');nextStage(11)
  elseif stage==11 and time-at>9 then
   assert(math.abs(p.state().rearHeight+.20)<1e-6,'Rear height is not global across vehicles')
   result.globalHeight=p.state().rearHeight;finish()
  end
  if time>170 and not result.finished then error('Passenger mask validation timed out')end
 end)
 if not ok then finish(err)end
end
return M
