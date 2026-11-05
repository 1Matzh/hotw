-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local p=require('hotw/passengers')
local stage,time,at=0,0,0
local actor,camera,rotation,observed,target
local result={success=false,samples={}}
local function advance(n)stage=n;at=time end
local function finish(err)
 result.success=not err;result.error=err and tostring(err);result.finished=true
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true)
end
local function view(degrees)
 local angle=math.rad(degrees);local head=actor.base[actor.spec.names['DRIVER:RIG_Head']]
 local center=actor.position+actor.rotation*vec3(head[4],head[8],head[12])
 local delta=actor.rotation*vec3(math.sin(angle)*.8,-math.cos(angle)*.8,0)
 camera=center+delta;rotation=quatFromDir(-delta,actor.rotation*vec3(0,0,1));target=degrees
end
function M.onPreRender()
 if camera then core_camera.setPosition(0,camera);core_camera.setRotation(0,rotation)end
end
function M.onUpdate(dt)
 if result.finished then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>10 and scenetree.MissionGroup then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>10 then
   local ui=require('hotw/uiSettings').state();ui.general.enabled=true;ui.general.motionBlurMask=false
   ui.visibility.head=true;ui.visibility.officialDriver=false;ui.animation.headMovement=true;ui.animation.headPhysics=false;ui.animation.headStraight=true
   assert(require('hotw/uiSettings').apply(ui).success)
   for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id=='default').success)end
   assert(p.setOptionLink('visibility','head',true).success);assert(p.setOptionLink('animation','headMovement',true).success)
   for _,seat in ipairs(p.state().seats)do if not seat.driver then assert(p.setSeat(seat.id,seat.id=='FR').success)end end
   core_camera.setByName(0,'free',false);advance(3)
  elseif stage==3 and time-at>2 then
   for a in pairs(require('hotw/passengerActors').maskActors())do if a.visible then actor=a;break end end
   assert(actor,'Missing passenger')
   local update=actor.look.update
   actor.look.update=function(...)local look=update(...);observed=math.deg(look.yaw);return look end
   view(65);advance(4)
  elseif stage==4 and time-at>.3 then
   assert(observed and observed>62 and observed<=70,'Slow passenger glance: '..tostring(observed))
   result.samples[#result.samples+1]={target=target,yaw=observed,seconds=time-at};view(0);advance(5)
  elseif stage==5 and time-at>.3 then
   assert(math.abs(observed)<1,'Slow return to forward: '..tostring(observed))
   result.samples[#result.samples+1]={target=target,yaw=observed,seconds=time-at};view(65);advance(6)
  elseif stage==6 and time-at>.3 then
   assert(observed>62 and observed<=70,'Slow return to camera: '..tostring(observed))
   result.samples[#result.samples+1]={target=target,yaw=observed,seconds=time-at}
   assert(type(require('hotw/passengerActors').inspect(actor,'joint_4'))=='string')
   result.passengers=p.diagnostics();finish()
  end
  assert(time<100,'Head response review timed out')
 end)
 if not ok then finish(err)end
end
return M
