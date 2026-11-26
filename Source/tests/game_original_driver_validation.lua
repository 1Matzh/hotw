-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local renderer=require('hotw/fullBodyRenderer')
local stage,time,at=0,0,0
local result={success=false};local baseline,builds
local profile=assert(jsonReadFile('/hotw/original/rig.json'))
local nativeBones=#profile.nodes
local nativeKind=profile.adapter=='native-humanoid'and'hotw-native-humanoid-v3'or'hotw-original-v2'
local function advance(n)stage=n;at=time;log('I','hotwOriginalTest','Stage '..n)end
local function finish(err)result.success=not err;result.error=err and tostring(err);result.finished=true;jsonWriteFile('/settings/hotw_original_driver_validation.json',result,true);stage=99 end
local function inspect()
 local d=renderer.diagnostics();assert(d.drawing and d.character=='default'and d.rig==nativeKind and d.renderBones==nativeBones,'Original driver did not render: '..jsonEncode(d))
 local maxError=0
 for _,method in ipairs({renderer.getNativeHead,renderer.getNativeHand,renderer.getNativeFoot,renderer.getNativeElbow,renderer.getNativeKnee})do
  for _,side in ipairs({'L','R'})do
   local raw,expected=method(side);local values={};for n in tostring(raw):gmatch('%S+')do values[#values+1]=tonumber(n)end
   assert(#values>=7,'Native original driver node missing')
   local error=(vec3(values[1],values[2],values[3])-vec3(expected[4],expected[8],expected[12])):length();maxError=math.max(maxError,error)
   assert(error<.001,'Original rig native position mismatch: '..error)
  end
 end
 result.maxNativeError=math.max(result.maxNativeError or 0,maxError);return d
end
local function photograph(name,inside)
 local f=assert(renderer.getPresentationFrame());local origin,rotation=f.origin,f.rotation
 local p=origin+rotation*vec3(inside and .02 or .6,inside and .7 or-1.1,inside and .18 or .5)
 local target=origin+rotation*vec3(0,.28,-.07);local q=quatFromDir(target-p,rotation*vec3(0,0,1))
 commands.setFreeCamera();core_camera.setPosRot(0,p.x,p.y,p.z,q.x,q.y,q.z,q.w)
 screenshot.doScreenshot(nil,nil,'/settings/hotw_original_'..name,'png')
end
local function size(kind,value)local s=require('hotw/sizeSettings');local state=s.state();assert(s.apply(kind,value,state.key).success)end
function M.onUpdate(dt)
 if stage==99 then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  local v=be:getPlayerVehicle(0)
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>15 then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>10 and v then
   local ui=require('hotw/uiSettings');local values=ui.state();values.general.enabled=true
   for _,key in ipairs({'head','upperBody','lowerBody','arms','hands'})do values.visibility[key]=true end
   values.animation.horn=true;assert(ui.apply(values).success)
   assert(require('hotw/characters').select('default').success)
   size('body',1);size('hands',1);size('feet',1)
   commands.setGameCamera();core_camera.setByName(0,'orbit',false)
   v:queueLuaCommand([[electrics.setIgnitionLevel(2);input.event('parkingbrake',1,1);electrics.horn(false)]])
   advance(3)
  elseif stage==3 and time-at>4 then
   local d=inspect();result.initial=deepcopy(d);builds=d.builds
   local _,hand=renderer.getNativeHand('R');baseline={hand[4],hand[8],hand[12]}
   for name in pairs(jsonReadFile('/hotw/original/materials.json'))do assert(scenetree.findObject(name),'Original PBR material missing: '..name)end
   photograph('exterior',false);v:queueLuaCommand('electrics.horn(true)');advance(4)
  elseif stage==4 and time-at>1 then
   inspect();local _,hand=renderer.getNativeHand('R');local motion=(vec3(hand[4],hand[8],hand[12])-vec3(baseline)):length()
   assert(motion>.025 and motion<.6,'New hand failed horn animation: '..motion);result.hornMotion=motion
   photograph('horn',false);v:queueLuaCommand('electrics.horn(false)');size('body',1.08);size('hands',.9);size('feet',1.1);advance(5)
  elseif stage==5 and time-at>4 then
   local d=inspect();assert(d.builds>builds,'Sized original model was not rebuilt');result.sizes=deepcopy(d.sizes)
   size('body',1);size('hands',1);size('feet',1)
   local p=require('hotw/passengers');local catalog=require('hotw/characters').state().characters
   for _,c in ipairs(catalog)do assert(p.setAllowed(c.id,c.id=='default').success)end
   for _,seat in ipairs(p.state().seats)do if not seat.driver and seat.row==1 then assert(p.setSeat(seat.id,true).success)end end
   advance(6)
  elseif stage==6 and time-at>5 then
   inspect();local actors=require('hotw/passengerActors');local count=0
   for actor in pairs(actors.maskActors())do
    if actor.visible then
     assert(actor.spec.original and #actor.spec.original.nodes==nativeBones,'Passenger uses old driver rig')
     local i=actor.spec.original.names.head;local raw=actors.inspect(actor,actor.spec.original.nodes[i].id);local values={};for n in raw:gmatch('%S+')do values[#values+1]=tonumber(n)end
     local expected=actor.spec.original.out[i];assert((vec3(values[1],values[2],values[3])-vec3(expected[4],expected[8],expected[12])):length()<.001,'Native passenger head mismatch');count=count+1
    end
   end
   assert(count>=1,'Original driver passenger did not render');result.passengers=count;photograph('passenger',false)
   local p=require('hotw/passengers');for _,seat in ipairs(p.state().seats)do if not seat.driver then p.setSeat(seat.id,false)end end
   commands.setGameCamera();core_camera.setByName(0,'occupant.FL',false);advance(7)
  elseif stage==7 and time-at>3 then
   local d=inspect();assert(d.interior,'Occupant first-person camera did not activate')
   screenshot.doScreenshot(nil,nil,'/settings/hotw_original_first_person','png');result.final=deepcopy(d);finish()
  end
  if time>180 then error('Original driver validation timed out at stage '..stage)end
 end)
 if not ok then finish(err)end
end
return M
