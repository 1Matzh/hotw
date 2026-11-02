-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Compare mask revisions at speed, including road edges and the feather overlay.
local M={};M.dependencies={'hotw'}
local mask=require('hotw/motionBlurMask')
local normalUpdate=mask.update
local baseline=assert(loadstring(readFile('/hotw/testing/mask-baseline.lua')))()
local request,stage,elapsed,at=nil,0,0,0
local angle,take=1,1
local angles={'hands','side','exterior'}
local takes={'before','after','reference','overlay'}
local view,location,rotation,updater
local result={finished=false,success=false,cases={}}
local function nextStage(value)stage=value;at=elapsed end
local function stop()
 mask.update=normalUpdate;baseline.clear();mask.clear()
end
function M.onExtensionLoaded()
 request=jsonReadFile('/settings/hotw_hand_anchor_request.json');FS:removeFile('/settings/hotw_hand_anchor_request.json')
 if not request or request.expires<os.time()then request=nil;return end
 mask.update=function(dt)if updater then updater(dt)end end
end
function M.onPreRender()
 if view then
  local frame=require('hotw/fullBodyRenderer').getPresentationFrame()
  if frame then
   local offset=frame.rotation*view.offset
   local vehicle=be:getPlayerVehicle(0)
   core_camera.setPosition(0,frame.origin+frame.rotation*view.center+offset)
   core_camera.setRotation(vehicle:getID(),quatFromDir(-offset,frame.rotation*vec3(0,0,1)))
   core_camera.setFOV(vehicle:getID(),view.fov)
  end
 end
end
function M.onUpdate(dt)
 if not request or result.finished then return end
 elapsed=elapsed+(dt or 0)
 local ok,err=pcall(function()
  local vehicle=be:getPlayerVehicle(0)
  if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
  elseif stage==1 and elapsed-at>20 and vehicle then
   location=vehicle:getPosition();rotation=quat(vehicle:getRotation())
   assert(require('hotw/characters').select('senna').success)
   local prefs=require('hotw/uiSettings').state()
   prefs.visibility={head=true,hands=true,arms=true,body=true,upperBody=true,lowerBody=true,officialDriver=false}
   prefs.animation.headMovement=false;prefs.debug.enabled=false
   require('hotw/uiSettings').apply(prefs);nextStage(2)
  elseif stage==2 then
   updater=nil;baseline.clear();mask.clear();view=nil
   settings.setValue('PostFXMotionBlurEnabled',takes[take]~='reference')
   settings.setValue('PostFXMotionBlurStrength',1.5);settings.setValue('PostFXMotionBlurPlayerVehicle',true)
   local prefs=require('hotw/uiSettings').state();prefs.debug.enabled=takes[take]=='overlay';prefs.debug.mask=prefs.debug.enabled
   require('hotw/uiSettings').apply(prefs)
   core_vehicles.replaceVehicle('sunburst2',{config='vehicles/sunburst2/base_EU_M.pc',pos=location,rot=rotation});nextStage(3)
  elseif stage==3 and elapsed-at>8 then
   assert(require('hotw/fullBodyRenderer').isDrawing())
   vehicle:queueLuaCommand("electrics.setIgnitionLevel(0);input.event('parkingbrake',1,1);input.event('steering',0,1);input.event('throttle',0,1);input.event('clutch',1,1)")
   core_camera.setByName(0,'free',false)
   updater=takes[take]=='before'and baseline.update or normalUpdate
   nextStage(4)
  elseif stage==4 and elapsed-at>1 then
   local skeleton,frame=require('hotw/fullBodyRenderer').getDebugSkeleton();local bones={}
   for _,b in ipairs(skeleton.bones)do bones[b.name]=frame.origin+frame.rotation*vec3(b.position)end
   local forward=vehicle:getDirectionVector();local up=vehicle:getDirectionVectorUp();local side=quat(vehicle:getRotation())*vec3(1,0,0)
   local target=(bones['DRIVER:RIG_HAND_L']+bones['DRIVER:RIG_HAND_R'])*.5+up*.045
   local offset=-forward*.52+side*.27+up*.20;local fov=62
   if angles[angle]=='side'then target=(bones['DRIVER:RIG_Head']+target)*.5;offset=-side*.70+forward*.15+up*.12;fov=65
   elseif angles[angle]=='exterior'then target=(bones['DRIVER:RIG_Head']+target)*.5;offset=side*.80+forward*.15+up*.08;fov=65
   elseif angles[angle]=='hands'then offset=-side*.48+forward*.15+up*.32;fov=62 end
   local inverse=frame.rotation:inversed();view={center=inverse*(target-frame.origin),offset=inverse*offset,fov=fov}
   nextStage(5)
  elseif stage==5 and elapsed-at>.5 then
   vehicle:queueLuaCommand("input.event('parkingbrake',0,1);input.event('brake',0,1);input.event('clutch',1,1)")
   local velocity=vehicle:getDirectionVector()*35
   vehicle:applyClusterVelocityScaleAdd(vehicle:getRefNodeId(),0,velocity.x,velocity.y,velocity.z);nextStage(6)
  elseif stage==6 and elapsed-at>.75 then
   local d=takes[take]=='before'and baseline.diagnostics()or mask.diagnostics()
   assert(not d.error,jsonEncode(d));assert(vehicle:getVelocity():length()>20,'Comparison stopped moving')
   assert(d.active==(takes[take]~='reference'),'Mask inactive or stale')
   result.cases[#result.cases+1]={angle=angles[angle],take=takes[take],diagnostics=d,speed=vehicle:getVelocity():length()}
   screenshot.doScreenshot(nil,nil,'/settings/hotw_interface_edges_'..angles[angle]..'_'..takes[take],'png')
   log('I','hotwMaskEdgesTest',angles[angle]..' '..takes[take]);nextStage(7)
  elseif stage==7 and elapsed-at>1 then
   take=take+1
   if take>#takes then take=1;angle=angle+1 end
   if angle>#angles then view=nil;stop();result.success=true;result.finished=true else nextStage(2)end
  end
  assert(elapsed<240,'Edge regression timed out')
 end)
 if not ok then result.error=tostring(err);result.stage=stage;result.finished=true;view=nil;stop()end
 if result.finished then jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true)end
end
function M.onExtensionUnloaded()stop()end
return M
