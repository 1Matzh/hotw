-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local r=require('hotw/fullBodyRenderer')
local p=require('hotw/passengers')
local result={success=false,characters={}}
local ids={'default','ada','brian','james_bond','rinoa','senna','dummy_robot','t-800','robocop'}
local profile=jsonReadFile('/hotw/eyeRig.json').characters
local index,stage,time,at,side=1,0,0,0,-1
local camera,rotation
local function advance(n)stage=n;at=time end
local function finish(err)
 result.success=not err;result.error=err and tostring(err);result.finished=true
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true);stage=99
end
local function view(x)
 local body=assert(r.getPresentationFrame());local _,head=r.getNativeHead();assert(head,'No native head')
 local target=body.origin+body.rotation*vec3(head[4],head[8],head[12])
 local delta=body.rotation*vec3(x,-.8,.09)
 camera=target+delta;rotation=quatFromDir(-delta,body.rotation*vec3(0,0,1))
end
local function inspect()
 local char=ids[index];local values=r.diagnostics().eyes;assert(values,'Missing eye state')
 assert(values.enabled==profile[char].enabled,'Wrong eye eligibility')
 local body=r.getPresentationFrame();local _,head=r.getNativeHead()
 for _,s in ipairs({'L','R'})do
  local raw,pose=r.getNativeEye(s);assert(type(raw)=='string'and #raw>0,'Missing native eye node: '..char..s)
  assert(math.abs(values[s].yaw)<=28.001 and math.abs(values[s].pitch)<=20.001,'Unbounded eye rotation')
  if profile[char].enabled and stage==4 then
   local forward=vec3(-pose[2],-pose[6],-pose[10]):normalized()
   local target=body.rotation:inversed()*(camera-body.origin)-vec3(pose[4],pose[8],pose[12]);target:normalize()
   assert(forward:dot(target)>.995,'Eye did not look at camera: '..char..s..' '..forward:dot(target))
  end
 end
 return deepcopy(values)
end
function M.onPreRender()
 if camera then core_camera.setPosition(0,camera);core_camera.setRotation(0,rotation);core_camera.setFOV(0,45)end
end
function M.onUpdate(dt)
 if result.finished then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>10 and scenetree.MissionGroup then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>10 then
   local ui=require('hotw/uiSettings').state();ui.general.enabled=true;ui.general.motionBlurMask=false;ui.debug.enabled=false
   ui.visibility.head=true;ui.visibility.officialDriver=false;ui.animation.headMovement=false;ui.animation.headPhysics=false;ui.animation.headStraight=true
   assert(require('hotw/uiSettings').apply(ui).success)
   for _,seat in ipairs(p.state().seats)do if not seat.driver then assert(p.setSeat(seat.id,false).success)end end
   -- Hold the head still for the close-up pupil/eyelid comparison. The eye
   -- tracking uses the production head-follow toggle and real camera points.
   require('hotw/headLook').apply=function()end;require('hotw/idleAnimation').head=function()end
   local tod=core_environment.getTimeOfDay();tod.time=.15;tod.play=false;core_environment.setTimeOfDay(tod)
   core_camera.setByName(0,'free',false);assert(require('hotw/characters').select(ids[index]).success);advance(3)
  elseif stage==3 and time-at>2 then
   view(0);result.characters[ids[index]]={idle=inspect()}
   if ids[index]=='senna'then
    for _,n in ipairs({7,8})do assert(scenetree.findObject('hotw_character_senna_'..n):getField('version',0)=='1','Senna material stayed PBR')end
   end
   screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_eye_'..ids[index]..'_idle','png')
   local ui=require('hotw/uiSettings').state();ui.animation.headMovement=true;assert(require('hotw/uiSettings').apply(ui).success)
   side=-1;view(-.26);advance(4)
  elseif stage==4 and time-at>1.5 then
   local data=inspect();result.characters[ids[index]][side<0 and 'left'or'right']=data
   screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_eye_'..ids[index]..'_'..side,'png')
   if side<0 then side=1;view(.26);at=time
   else
    local ui=require('hotw/uiSettings').state();ui.animation.headMovement=false;assert(require('hotw/uiSettings').apply(ui).success)
    index=index+1
    if ids[index]then assert(require('hotw/characters').select(ids[index]).success);advance(3)
    else
     for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id=='ada').success)end
     assert(p.setOptionLink('visibility','head',true).success);assert(p.setOptionLink('animation','headMovement',true).success)
     ui.animation.headMovement=true;assert(require('hotw/uiSettings').apply(ui).success)
     for _,seat in ipairs(p.state().seats)do if not seat.driver then assert(p.setSeat(seat.id,seat.id=='FR'or seat.id=='RL').success)end end
     advance(5)
    end
   end
  elseif stage==5 and time-at>3 then
   local data=p.diagnostics();local count=0
   for _,seat in ipairs(data.seats)do if seat.visible then
    assert(seat.eyes and seat.eyes.enabled,'Passenger gaze missing')
    assert(type(seat.nativeEyeL)=='string'and #seat.nativeEyeL>0 and type(seat.nativeEyeR)=='string'and #seat.nativeEyeR>0,'Native passenger eye nodes missing')
    count=count+1
   end end
   assert(count==2,'Expected two passengers');result.passengers=data;finish()
  end
  assert(time<260,'Eye native review timed out')
 end)
 if not ok then finish(err)end
end
return M
