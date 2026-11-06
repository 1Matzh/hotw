-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local p=require('hotw/passengers');local actors=require('hotw/passengerActors')
local stage,time,at=0,0,0;local result={success=false};local camera,rotation;local before={}
local function advance(n)stage=n;at=time end
local function finish(err)
 simTimeAuthority.pause(false);result.success=not err;result.error=err and tostring(err);result.finished=true
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true)
end
local function snapshot()
 local out={}
 for a in pairs(actors.maskActors())do if a.visible then
  local row={phase=a.animation.diagnostics().phase,native=actors.inspect(a,'joint_2'),matrices={}}
  for _,name in ipairs({'DRIVER:RIG_Cest','DRIVER:RIG_Head','DRIVER:RIG_HAND_R'})do row.matrices[name]={unpack(a.out[a.spec.names[name]])}end
  out[a]=row
 end end
 return out
end
function M.onPreRender()if camera then core_camera.setPosition(0,camera);core_camera.setRotation(0,rotation)end end
function M.onUpdate(dt)
 if result.finished then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>10 and scenetree.MissionGroup then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>10 then
   local ui=require('hotw/uiSettings').state();ui.general.enabled=true;ui.general.motionBlurMask=false
   ui.visibility.head=true;ui.visibility.officialDriver=false;ui.animation.headMovement=false;ui.animation.headPhysics=false;ui.animation.headStraight=false
   assert(require('hotw/uiSettings').apply(ui).success)
   for _,seat in ipairs(p.state().seats)do if not seat.driver then assert(p.setSeat(seat.id,false).success)end end
   for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id=='default').success)end
   assert(p.setOptionLink('visibility','head',true).success);assert(p.setOptionLink('animation','headMovement',true).success);assert(p.setOptionLink('animation','headPhysics',true).success)
   for _,seat in ipairs(p.state().seats)do if not seat.driver then assert(p.setSeat(seat.id,seat.id=='FR'or seat.id=='RL').success)end end
   for _,s in ipairs(gameplay_seatOccupants.getSeats(be:getPlayerVehicle(0):getID()))do if not s.isDriver then assert(not s.occupied,'Idle created hidden native occupants')end end
   core_camera.setByName(0,'free',false);advance(3)
  elseif stage==3 and time-at>2 then
   before=snapshot();local count=0
   for a in pairs(before)do
    count=count+1
    if count==1 then
     local pos=a.out[a.spec.names['DRIVER:RIG_Cest']];local target=a.position+a.rotation*vec3(pos[4],pos[8],pos[12])
     local delta=a.rotation*vec3(.7,-1.3,.4);camera=target+delta;rotation=quatFromDir(-delta,a.rotation*vec3(0,0,1))
    end
   end
   assert(count==2,'Expected two passenger actors');advance(4)
  elseif stage==4 and time-at>1.2 then
   local current=snapshot();local phases={}
   for a,old in pairs(before)do
    local now=current[a];assert(now and now.native~=old.native,'Native chest animation did not update')
    local changed=0;for n=1,12 do changed=math.max(changed,math.abs(now.matrices['DRIVER:RIG_Cest'][n]-old.matrices['DRIVER:RIG_Cest'][n]))end
    local transform=a.object:getTransform();assert((transform:getColumn(3)-a.position):length()<.001,'Passenger native origin diverged')
    for i=0,2 do local axis=vec3(i==0 and 1 or 0,i==1 and 1 or 0,i==2 and 1 or 0);assert((transform:getColumn(i)-a.rotation*axis):length()<.0001,'Passenger native rotation diverged')end
    assert(changed>1e-5,'Idle torso remained static');assert(actors.baseLegError(a)==0,'Passenger legs moved')
    phases[#phases+1]=now.phase
   end
   assert(math.abs(phases[1]-phases[2])>.01,'Passengers synchronized')
   result.moving=p.diagnostics();screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_passenger_idle','png')
   simTimeAuthority.pause(true);advance(5)
  elseif stage==5 and time-at>.3 then before=snapshot();advance(6)
  elseif stage==6 and time-at>.4 then
   local current=snapshot()
   for a,old in pairs(before)do
    assert(current[a].phase==old.phase,'Passenger idle advanced while paused')
    for name,mat in pairs(old.matrices)do for n=1,16 do assert(math.abs(current[a].matrices[name][n]-mat[n])<1e-10,'Paused passenger pose changed')end end
   end
   simTimeAuthority.pause(false)
   local ui=require('hotw/uiSettings').state();ui.animation.headMovement=true;ui.animation.headPhysics=true;ui.animation.headStraight=true;assert(require('hotw/uiSettings').apply(ui).success)
   camera=nil;core_camera.setByName(0,'driver',false);advance(7)
  elseif stage==7 and time-at>1 then
   local diag=p.diagnostics()
   for _,seat in ipairs(diag.seats)do if seat.visible then
    assert(seat.physics.source=='inertia','Damped head physics missing')
    assert(seat.idle and seat.idle.phase>=0 and seat.idle.phase<1,'Idle stopped with head controls')
    assert(seat.baseLegError==0,'Passenger feet lost rest pose')
   end end
   result.combined=diag;finish()
  end
  assert(time<110,'Passenger idle native test timed out')
 end)
 if not ok then finish(err)end
end
return M
