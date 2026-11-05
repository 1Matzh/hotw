-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local renderer=require('hotw/fullBodyRenderer')
local result={success=false,characters={}}
local ids={'ada','james_bond','rinoa'}
local skin={ada={[4]=true,[9]=true},james_bond={[1]=true,[3]=true},rinoa={[0]=true,[3]=true,[18]=true}}
local stage,time,at,index,variant=0,0,0,1,1
local variants={'pbr','legacy_original','legacy_matte','legacy_without_self_shadow'}
local camera,rotation
local function nextStage(n)stage=n;at=time end
local function finish(err)
 result.success=not err;result.error=err and tostring(err);result.finished=true
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true);stage=99
end
local function materialVariant()
 local char=require('hotw/characters').current();local state={}
 for name in pairs(jsonReadFile(char.materials))do
  local i=tonumber(name:match('_(%d+)$'))
  if skin[char.id][i]then
   local mat=scenetree.findObject(name)
   local color=mat:getField('diffuseMap',0);if color==''then color=mat:getField('baseColorMap',0)end
   mat:setField('baseColorMap',0,color)
   mat:setField('metallicFactor',0,'0');mat:setField('roughnessFactor',0,'0.95')
   mat:setField('version',0,variant==1 and '1.5'or'1')
   mat:setField('castShadows',0,variant==4 and '0'or'1')
   mat:setField('subSurface',0,'0')
   mat:setField('dynamicCubemap',0,'0')
   mat:setField('diffuseMap',0,mat:getField('baseColorMap',0))
   mat:setField('diffuseColor',0,'1 1 1 1')
   mat:setField('specularPower',0,'16')
   mat:setField('specular',0,variant>=3 and '0.03 0.03 0.03 1'or'1 1 1 1')
   mat:flush();mat:reload()
   state[name]={castShadows=mat:getField('castShadows',0),subSurface=mat:getField('subSurface',0),version=mat:getField('version',0)}
  end
 end
 result.characters[char.id]=result.characters[char.id]or {};result.characters[char.id][variants[variant]]=state
end
function M.uiResult(data)result.ui=data;if data.success then finish()else finish(data.error)end end
function M.onPreRender()
 if camera then core_camera.setPosition(0,camera);core_camera.setRotation(0,rotation);core_camera.setFOV(0,45)end
end
function M.onUpdate(dt)
 if result.finished then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);nextStage(1)
  elseif stage==1 and time-at>10 and scenetree.MissionGroup then core_vehicles.replaceVehicle('etk800',{});nextStage(2)
  elseif stage==2 and time-at>10 then
   require('hotw/idleAnimation').head=function()end
   local tod=core_environment.getTimeOfDay();tod.time=.15;tod.play=false;core_environment.setTimeOfDay(tod)
   local ui=require('hotw/uiSettings').state();ui.general.enabled=true;ui.general.motionBlurMask=false;ui.debug.enabled=false
   ui.visibility.head=true;ui.visibility.officialDriver=false;ui.animation.headMovement=false;ui.animation.headPhysics=false;ui.animation.headStraight=true
   assert(require('hotw/uiSettings').apply(ui).success)
   local p=require('hotw/passengers');for _,s in ipairs(p.state().seats)do if not s.driver then assert(p.setSeat(s.id,false).success)end end
   core_camera.setByName(0,'free',false);assert(require('hotw/characters').select(ids[index]).success);nextStage(3)
  elseif stage==3 and time-at>2 then
   local body=renderer.getPresentationFrame();local _,pose=renderer.getNativeHead()
   local target=body.origin+body.rotation*vec3(pose[4],pose[8],pose[12])
   local offset=body.rotation*vec3(0,-.65,.05);camera=target+offset;rotation=quatFromDir(-offset,body.rotation*vec3(0,0,1))
   materialVariant();nextStage(4)
  elseif stage==4 and time-at>1 then
   screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_skin_'..ids[index]..'_'..variants[variant],'png');nextStage(5)
  elseif stage==5 and time-at>.5 then
   if variant<4 then variant=variant+1;materialVariant();nextStage(4)
   else
    index=index+1;variant=1
    if ids[index]then assert(require('hotw/characters').select(ids[index]).success);nextStage(3)
    else
     camera=nil;rotation=nil
     local ui=require('hotw/uiSettings').state();ui.animation.headPhysics=true;assert(require('hotw/uiSettings').apply(ui).success)
     local aim=require('hotw/headLook').new();result.lookYaw={}
     for _,side in ipairs({1,-1})do aim.reset();local pose;for n=1,150 do pose=aim.update({x=side,y=-.01,z=0},1/60,999)end
      local degrees=math.deg(pose.yaw);assert(math.abs(math.abs(degrees)-70)<.001,'Wrong native camera aim limit');result.lookYaw[#result.lookYaw+1]=degrees
     end
     guihooks.trigger('HotwPassengerIconReview');nextStage(6)
    end
   end
  end
  assert(time<170,'Skin lighting review timed out')
 end)
 if not ok then finish(err)end
end
return M
