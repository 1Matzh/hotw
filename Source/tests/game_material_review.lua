-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local uiReview=false
local M={dependencies={'hotw'}}
local renderer=require('hotw/fullBodyRenderer')
local result={success=false,characters={}}
local ids={'ada','james_bond','rinoa','robocop'}
local stage,time,at,index=0,0,0,1
local camera,rotation
local turnSide=1
local idleHead
local function advance(n)stage=n;at=time end
local function finish(err)
 if idleHead then require('hotw/idleAnimation').head=idleHead;idleHead=nil end
 result.success=not err;result.error=err and tostring(err);result.finished=true
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true);stage=99
end
local function view(hand)
 local body=assert(renderer.getPresentationFrame())
 local _,pose
 if hand then _,pose=renderer.getNativeHand('R')else _,pose=renderer.getNativeHead()end
 local target=body.origin+body.rotation*vec3(pose[4],pose[8],pose[12])
 local offset=body.rotation*(hand and vec3(.13,-.42,.15)or vec3(0,-.65,.05))
 camera=target+offset;rotation=quatFromDir(-offset,body.rotation*vec3(0,0,1))
end
local function materials()
 local c=require('hotw/characters').current()
 local mats=assert(jsonReadFile(c.materials));local fields={}
 for name in pairs(mats)do
  local mat=assert(scenetree.findObject(name));local values={}
  for _,key in ipairs({'castShadows','dynamicCubemap','version','roughnessFactor','metallicFactor','normalMap','normalMapStrength','diffuseMap','baseColorMap','baseColorFactor','specular','clearCoatFactor'})do values[key]=mat:getField(key,0)end
  local index=tonumber(name:match('_(%d+)$'))
  local dermis={ada={[4]=true,[9]=true},james_bond={[1]=true,[3]=true},rinoa={[0]=true,[3]=true,[18]=true},robocop={[14]=true}}
  if dermis[c.id]and dermis[c.id][index]then assert(values.version=='1'and values.castShadows=='1','Classic skin material or shadows were lost')end
  fields[name]=values
 end
 return mats,fields
end
local function lookSide(side)
 local body=renderer.getPresentationFrame();local _,pose=renderer.getNativeHead()
 local target=body.origin+body.rotation*vec3(pose[4],pose[8],pose[12])
 local offset=body.rotation*vec3(side*1.7,-.18,0)
 camera=target+offset;rotation=quatFromDir(-offset,body.rotation*vec3(0,0,1))
end
function M.uiResult(data)
 result.ui=data
 if not data.success then finish(data.error)else finish()end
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
   local p=require('hotw/passengers');for _,s in ipairs(p.state().seats)do if not s.driver then assert(p.setSeat(s.id,false).success)end end
   core_camera.setByName(0,'free',false);assert(require('hotw/characters').select(ids[index]).success);advance(3)
  elseif stage==3 and time-at>2 then
   local mats,fields=materials();result.characters[ids[index]]={materials=fields}
   view(ids[index]=='robocop');advance(4)
  elseif stage==4 and time-at>1 then
   screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_material_'..ids[index]..'_final','png');advance(5)
  elseif stage==5 and time-at>.5 then
   index=index+1
   if ids[index]then assert(require('hotw/characters').select(ids[index]).success);advance(3)elseif uiReview then
    assert(require('hotw/characters').select('default').success);advance(6)
   else finish()end
  elseif stage==6 and time-at>2 then
   local ui=require('hotw/uiSettings').state();ui.animation.headMovement=true;ui.animation.headPhysics=false;ui.visibility.head=true
   assert(require('hotw/uiSettings').apply(ui).success)
   -- Measure camera aim without the separately authored idle neck motion.
   local idle=require('hotw/idleAnimation');idleHead=idle.head;idle.head=function()end
   lookSide(turnSide);advance(7)
  elseif stage==7 and time-at>1.5 then
   local body=renderer.getPresentationFrame();local raw,pose=renderer.getNativeHead()
   assert(type(raw)=='string'and #raw>0,'Native head transform missing')
   local v=be:getPlayerVehicle(0)
   local f=body.rotation*vec3(-pose[2],-pose[6],-pose[10])
   local forward=v:getDirectionVector();local side=v:getDirectionVectorUp():cross(forward)
   local yaw=math.deg(math.atan2(f:dot(side),f:dot(forward)))
   result.lookYaw=result.lookYaw or {};result.lookYaw[#result.lookYaw+1]=renderer.diagnostics().headYaw
   result.headYaw=result.headYaw or {};result.headYaw[#result.headYaw+1]=yaw
   assert(math.abs(math.abs(yaw)-70)<2,'Camera follow did not reach 70 degrees: '..yaw)
   screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_head_'..turnSide,'png')
   if turnSide==1 then turnSide=-1;lookSide(turnSide);at=time
   else
    camera=nil;rotation=nil
    require('hotw/idleAnimation').head=idleHead;idleHead=nil
    local ui=require('hotw/uiSettings').state();ui.animation.headPhysics=true;assert(require('hotw/uiSettings').apply(ui).success)
    guihooks.trigger('HotwPassengerIconReview');advance(8)
   end
  end
  assert(time<180,'Material review timed out')
 end)
 if not ok then finish(err)end
end
return M
