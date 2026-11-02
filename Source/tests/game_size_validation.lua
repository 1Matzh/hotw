-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={};M.dependencies={'hotw'}
local request,stage,elapsed,at=nil,0,0,0
local result={finished=false,success=false}
local renderer=require('hotw/fullBodyRenderer')
local sizes=require('hotw/sizeSettings');local feet=require('hotw/pedalSettings');local pedals=require('hotw/pedalTargets')
local originalProps,data,view,baseline,builds,lease,savedFeet
local function nextStage(n)stage=n;at=elapsed;log('I','hotwSizeTest','Stage '..n)end
local function near(a,b)assert(math.abs(a-b)<.002,tostring(a)..' != '..tostring(b))end
local function snapshot()
 local skeleton,frame=renderer.getDebugSkeleton();assert(skeleton and frame)
 local bones={};for _,b in ipairs(skeleton.bones)do bones[b.name]=vec3(b.position)end
 for _,side in ipairs({'L','R'})do for _,get in ipairs({renderer.getNativeHand,renderer.getNativeFoot})do
  local raw,expected=get(side);local a={};for n in raw:gmatch('%S+')do a[#a+1]=tonumber(n)end
  assert((vec3(a[1],a[2],a[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native scaled node differs from IK')
 end end
 local diagnostic=renderer.diagnostics()
 for side,p in pairs(diagnostic.feet)do if p.target then assert((vec3(p.contact)-vec3(p.target)):length()<.002,'Scaled sole left its pedal')end end
 assert(diagnostic.actorCount==1)
 return bones,frame,diagnostic
end
local function capture(name)screenshot.doScreenshot(nil,nil,'/settings/hotw_interface_'..name,'png')end
function M.uiResult(value)result.ui=value end
function M.showBody()
 local b,f=snapshot();local v=be:getPlayerVehicle(0)
 view.center=(b['DRIVER:RIG_Head']+b['DRIVER:RIG_Shin_R'])*.5
 view.offset=f.rotation:inversed()*(quat(v:getRotation())*vec3(-1,0,0)*1.1+v:getDirectionVector()*.15+v:getDirectionVectorUp()*.12)
 return true
end
function M.verify()
 local _,f,d=snapshot();local v=be:getPlayerVehicle(0)
 local right=f.rotation:inversed()*(quatFromDir(-v:getDirectionVector(),v:getDirectionVectorUp())*vec3(-1,0,0))
 local up=f.rotation:inversed()*v:getDirectionVectorUp()
 return {success=true,builds=d.builds,sizes=d.sizes,feet=d.feet,right={right.x,right.y,right.z},up={up.x,up.y,up.z}}
end
function M.onExtensionLoaded()
 request=jsonReadFile('/settings/hotw_hand_anchor_request.json');FS:removeFile('/settings/hotw_hand_anchor_request.json')
 if not request or request.expires<os.time()then request=nil end
end
function M.onPreRender()
 if not view then return end
 local frame=renderer.getPresentationFrame();if not frame then return end
 local target=frame.origin+frame.rotation*view.center;local offset=frame.rotation*view.offset
 core_camera.setPosition(0,target+offset);core_camera.setRotation(be:getPlayerVehicleID(0),quatFromDir(-offset,frame.rotation*view.up));core_camera.setFOV(be:getPlayerVehicleID(0),65)
end
function M.onUpdate(dt)
 if not request or result.finished then return end
 elapsed=elapsed+(dt or 0)
 local ok,err=pcall(function()
  if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
  elseif stage==1 and elapsed-at>20 and be:getPlayerVehicle(0)then core_vehicles.replaceVehicle('roamer',{config='vehicles/roamer/v8_m.pc'});nextStage(2)
  elseif stage==2 and elapsed-at>10 then
   assert(require('hotw/characters').select('senna').success)
   local prefs=require('hotw/uiSettings').state();prefs.animation.headMovement=false;assert(require('hotw/uiSettings').apply(prefs).success)
   local s=sizes.state();for _,scope in ipairs({'body','hands','feet'})do assert(sizes.apply(scope,1,s.key).success)end
   core_camera.setByName(0,'free',false);nextStage(3)
  elseif stage==3 and elapsed-at>2 then
   local b,f,d=snapshot();baseline=b;builds=d.builds
   local v=be:getPlayerVehicle(0);local inverse=f.rotation:inversed()
   view={center=(b['DRIVER:RIG_Head']+b['DRIVER:RIG_Shin_R'])*.5,offset=inverse*(quat(v:getRotation())*vec3(-1,0,0)*1.1+v:getDirectionVector()*.15+v:getDirectionVectorUp()*.12),up=inverse*v:getDirectionVectorUp()}
   nextStage(4)
  elseif stage==4 and elapsed-at>1 then capture('size_before');nextStage(5)
  elseif stage==5 and elapsed-at>.8 then
   local s=sizes.state();assert(sizes.apply('body',1.1,s.key).success);assert(sizes.apply('hands',1.15,s.key).success);assert(sizes.apply('feet',.9,s.key).success);nextStage(6)
  elseif stage==6 and elapsed-at>2 then
   local b,_,d=snapshot();assert(d.builds==builds+1,'Size Apply must rebuild once, not per frame')
   local center=baseline['DRIVER:RIG_Center'];near((b['DRIVER:RIG_Head']-center):length(),(baseline['DRIVER:RIG_Head']-center):length()*1.1)
   near(d.sizes.hands,1.15);near(d.sizes.feet,.9)
   result.scaled=true;local s=sizes.state();assert(sizes.apply('hands',1,s.key).success);assert(sizes.apply('feet',1,s.key).success);assert(sizes.apply('body',.69,s.key).success);nextStage(61)
  elseif stage==61 and elapsed-at>2 then local b= snapshot();for _,side in ipairs({'L','R'})do assert((b['DRIVER:RIG_HAND_'..side]-baseline['DRIVER:RIG_HAND_'..side]):length()<.002,'Body size moved a hand');assert((b['DRIVER:RIG_Hill_'..side]-baseline['DRIVER:RIG_Hill_'..side]):length()<.002,'Body size moved a boot')end;result.independentSizes=true;capture('size_small');nextStage(611)
  elseif stage==611 and elapsed-at>1 then local s=sizes.state();assert(sizes.apply('body',1.5,s.key).success);nextStage(62)
  elseif stage==62 and elapsed-at>2 then snapshot();capture('size_large');nextStage(621)
  elseif stage==621 and elapsed-at>1 then local s=sizes.state();assert(sizes.apply('body',1,s.key).success);nextStage(63)
  elseif stage==63 and elapsed-at>2 then local _,_,d=snapshot();builds=d.builds;nextStage(7)
  elseif stage==7 and elapsed-at>.8 then
   data=core_vehicle_manager.getVehicleData(be:getPlayerVehicleID(0)).vdata;originalProps=data.props
   local filtered={};for k,p in pairs(originalProps)do if not pedals.candidate(p)then filtered[k]=p end end
   data.props=filtered;pedals.reset()
   local s=feet.state();assert(s.available and #s.pedals==2 and s.pedals[1].resting and s.pedals[2].resting)
   lease=feet.openEditor();local values=deepcopy(lease.values);values.clutch.position={.05,.03,.02};values.clutch.rotation={10,5,-15};values.throttle.position={-.04,-.02,.01};values.throttle.rotation={-5,8,10}
   assert(feet.previewEditor(lease.session,values,'clutch').success);nextStage(8)
  elseif stage==8 and elapsed-at>1 then
   local b,f,d=snapshot();assert(d.feet.L.resting and d.feet.R.resting and d.builds==builds)
   assert(feet.closeEditor(lease.session,true).success);savedFeet=feet.state().values
   local opened=feet.openEditor();near(opened.values.clutch.position[1],.05)
   local values=deepcopy(opened.values);values.clutch.position[1]=.2;feet.previewEditor(opened.session,values,'clutch');feet.closeEditor(opened.session,false)
   near(feet.state().values.clutch.position[1],.05)
   local reset=feet.openEditor();feet.resetEditor(reset.session,'clutch');near(feet.state().values.clutch.position[1],0);feet.closeEditor(reset.session,false)
   view.center=(b['DRIVER:RIG_Hill_L']+b['DRIVER:RIG_Hill_R'])*.5
   local v=be:getPlayerVehicle(0);view.offset=f.rotation:inversed()*(-v:getDirectionVector()*.1+quat(v:getRotation())*vec3(-1,0,0)*.24+v:getDirectionVectorUp()*.42)
   result.noPedals=true;nextStage(9)
  elseif stage==9 and elapsed-at>1 then capture('size_feet');guihooks.trigger('HotwSizeUITest');nextStage(10)
  elseif stage==10 and result.ui then
   assert(result.ui.success,jsonEncode(result.ui));snapshot();result.success=true;result.finished=true
  elseif stage==10 and elapsed-at>100 then error('Size UI timed out')end
  assert(elapsed<240,'Size validation timed out')
 end)
 if not ok then result.error=tostring(err);result.stage=stage;result.finished=true end
 if result.finished then
  if data and originalProps then data.props=originalProps;pedals.reset()end
  jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true)
 end
end
return M
