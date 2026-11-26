-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local renderer=require('hotw/fullBodyRenderer')
local result={success=false,finished=false};local stage,time,at=0,0,0
local camera,rotation,fov
local function advance(n)stage=n;at=time end
local function finish(err)
 result.success=not err;result.error=err and tostring(err);result.finished=true
 jsonWriteFile('/settings/hotw_takumi_validation.json',result,true);stage=99
end
local function view(close)
 local frame=assert(renderer.getPresentationFrame())
 local _,pose=renderer.getNativeHead()
 local target=frame.origin+frame.rotation*vec3(pose[4],pose[8],pose[12]-(close and 0 or .42))
 local offset=frame.rotation*(close and vec3(.08,-.62,.03)or vec3(.35,-1.9,.2))
 camera=target+offset;rotation=quatFromDir(-offset,frame.rotation*vec3(0,0,1));fov=close and 42 or 50
end
function M.onPreRender()
 if camera then core_camera.setPosition(0,camera);core_camera.setRotation(0,rotation);core_camera.setFOV(0,fov)end
end
function M.onUpdate(dt)
 if stage==99 then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  local vehicle=be:getPlayerVehicle(0)
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>15 then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>10 and vehicle then
   local characters=require('hotw/characters');characters.refreshDownloads()
   local character=assert(characters.find('takumi'),'Local Takumi was not discovered')
   assert(character.authors[1]=='Zenkay'and character.authors[2]=='Neitancrost'and character.localCharacter and not character.downloaded,'Local character credits/classification differ')
   local ui=require('hotw/uiSettings').state();ui.general.enabled=true;ui.debug.enabled=false
   for key in pairs(ui.visibility)do ui.visibility[key]=true end
   ui.animation.headMovement=false;ui.animation.headPhysics=false;ui.animation.headStraight=true
   assert(require('hotw/uiSettings').apply(ui).success)
   local passengers=require('hotw/passengers')
   for _,seat in ipairs(passengers.state().seats)do if not seat.driver and seat.enabled then assert(passengers.setSeat(seat.id,false).success)end end
   assert(characters.select('takumi').success)
   commands.setFreeCamera();advance(3)
  elseif stage==3 and time-at>12 then
   assert(renderer.isDrawing(),'Local Takumi did not render')
   local skeleton=assert(renderer.getDebugSkeleton());assert(#skeleton.bones==57,'Shared skeleton mismatch')
   local mats=jsonReadFile('/hotw/characters/takumi/materials.json');result.materials={}
   for name,definition in pairs(mats)do
    local mat=assert(scenetree.findObject(name),'Material missing: '..name)
    result.materials[name]={version=mat:getField('version',0),map=mat:getField(definition.version==1 and'diffuseMap'or'baseColorMap',0)}
    for _,layer in ipairs(definition.Stages)do for key,path in pairs(layer)do if key:sub(-3)=='Map'then assert(FS:fileExists(path),'Character texture missing: '..path)end end end
   end
   assert(result.materials.hotw_character_takumi_3.version=='1','Skin lost its classic material')
   result.driver=true;result.bones=#skeleton.bones
   vehicle:setMeshAlpha(0,'',false);view(false);advance(4)
  elseif stage==4 and time-at>2 then
   screenshot.doScreenshot(nil,nil,'/settings/hotw_takumi_full','png');view(true);advance(5)
  elseif stage==5 and time-at>2 then
   screenshot.doScreenshot(nil,nil,'/settings/hotw_takumi_face','png')
   vehicle:setMeshAlpha(1,'',false)
   vehicle:queueLuaCommand("electrics.setIgnitionLevel(2);input.event('parkingbrake',1,1);input.event('steering',.55,1);electrics.horn(true)")
   advance(6)
  elseif stage==6 and time-at>.8 then
   assert(renderer.isDrawing()and renderer.diagnostics().horn.stage=='hold','Horn animation failed on Takumi')
   result.horn=true;vehicle:queueLuaCommand("electrics.horn(false);input.event('steering',0,1)")
   local passengers=require('hotw/passengers')
   for _,character in ipairs(require('hotw/characters').state().characters)do assert(passengers.setAllowed(character.id,character.id=='takumi').success)end
   local target
   for _,seat in ipairs(passengers.state().seats)do if not seat.driver and seat.available and not seat.blocked then target=seat.id;break end end
   assert(target,'Fixture has no passenger seat');assert(passengers.setSeat(target,true).success);result.passengerSeat=target
   camera,rotation=nil,nil;commands.setGameCamera();core_camera.setByName(0,'orbit',false);advance(7)
  elseif stage==7 and time-at>5 then
   local seat
   for _,entry in ipairs(require('hotw/passengers').state().seats)do if entry.id==result.passengerSeat then seat=entry end end
   assert(seat and seat.enabled and seat.character=='Takumi Fujiwara','Passenger did not select the local character')
   local actor
   for _,entry in ipairs(require('hotw/passengers').diagnostics().seats)do if entry.seat==result.passengerSeat then actor=entry end end
   assert(actor and actor.character=='takumi'and actor.visible,'Local passenger did not render')
   result.passenger=true;result.diagnostics=renderer.diagnostics();finish()
  end
 end)
 if not ok then finish(err)end
 if time>150 and stage~=99 then finish('Local character validation timed out at '..stage)end
end
return M
