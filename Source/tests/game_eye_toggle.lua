-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local p=require('hotw/passengers');local r=require('hotw/fullBodyRenderer');local ui=require('hotw/uiSettings')
local result={success=false,cases={}};local stage,time,at,index=0,0,0,1
local cases={{true,false,true},{false,false,true},{true,true,true},{false,true,true},{true,true,false},{true,true,true}}
local function advance(n)stage=n;at=time end
local function finish(err)
 result.success=not err;result.error=err and tostring(err);result.finished=true
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true);stage=99
end
local function configure()
 local c=cases[index];local settings=ui.state();settings.animation.eyes=c[1];settings.animation.headMovement=c[2]
 assert(ui.apply(settings).success);assert(p.setOptionLink('animation','eyes',c[3]).success)
 advance(3)
end
function M.uiResult(value)
 result.ui=value
 if not value.success then finish(value.error)else finish()end
end
local function verify(eyes,enabled,follow,label)
 assert(eyes and eyes.enabled==enabled and eyes.following==(enabled and follow),'Wrong eye state: '..jsonEncode({label=label,actual=eyes,enabled=enabled,follow=follow,index=index}))
 if not enabled then for _,side in ipairs({'L','R'})do assert(eyes[side].yaw==0 and eyes[side].pitch==0,'Disabled eye still rotated')end end
end
function M.onUpdate(dt)
 if result.finished then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>10 then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>10 then
   local settings=ui.state();settings.general.enabled=true;settings.general.motionBlurMask=true;settings.visibility.head=true;settings.visibility.officialDriver=false
   settings.animation.headPhysics=true;assert(ui.apply(settings).success)
   assert(require('hotw/characters').select('ada').success)
   for _,s in ipairs(p.state().seats)do if not s.driver then assert(p.setSeat(s.id,false).success)end end
   for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id=='ada').success)end
   for _,s in ipairs(p.state().seats)do if not s.driver then assert(p.setSeat(s.id,s.id=='FR'or s.id=='RL').success)end end
   assert(p.setOptionLink('animation','headMovement',true).success)
   commands.setGameCamera();core_camera.setByName(0,'orbit',false);configure()
  elseif stage==3 and time-at>2 then
   result.snapshot={settings=ui.state(),character=require('hotw/characters').state().selected,driver=r.diagnostics().character,eyes=deepcopy(r.diagnostics().eyes),passengers=p.diagnostics()}
   local c=cases[index];local driver=deepcopy(r.diagnostics().eyes);verify(driver,c[1],c[2],'driver');assert(r.isDrawing(),'Driver disappeared')
   for _,side in ipairs({'L','R'})do local raw=r.getNativeEye(side);assert(type(raw)=='string'and #raw>0,'Missing native driver eye')end
   local passengers=p.diagnostics();local count=0
   for _,s in ipairs(passengers.seats)do if s.visible then
    verify(s.eyes,c[1]and c[3],c[2],s.character..':'..s.seat);count=count+1
    assert(type(s.nativeEyeL)=='string'and #s.nativeEyeL>0 and type(s.nativeEyeR)=='string'and #s.nativeEyeR>0,'Missing passenger eye nodes')
    assert(s.idle and s.idle.phase>=0,'Idle stopped');assert(s.physics.source=='inertia','Head physics stopped')
   end end
   assert(count==2,'Expected front and rear passengers')
   result.cases[#result.cases+1]={enabled=c[1],follow=c[2],passengerLink=c[3],driver=driver,passengers=passengers}
   index=index+1;if cases[index]then configure()else guihooks.trigger('HotwEyeToggleTest');advance(4)end
  end
  assert(time<115,'Eye toggle integration timed out')
 end)
 if not ok then finish(err)end
end
return M
