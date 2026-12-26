-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
local M={dependencies={'hotw'}}
local renderer=require('hotw/fullBodyRenderer')
local stage,time,at,index=0,0,0,1
local report={success=false,characters={},maximumNodeError=0}
local catalog
local function advance(n)stage=n;at=time;log('I','hotwSharedValidation','Stage '..n)end
local function finish(err)
 report.success=not err;report.error=err and tostring(err);report.finished=true
 jsonWriteFile('/settings/hotw_shared_humanoid_validation.json',report,true);stage=99
end
local function inspect()
 local d=renderer.diagnostics();assert(d.drawing and d.rig=='hotw-humanoid-v4'and d.renderBones==74,'Shared driver did not render: '..jsonEncode(d))
 for _,name in ipairs({'head','hand.L','hand.R','forearm_twist.01.L','forearm_twist.02.R','shin.L','shin.R','shin_endpoint.L','foot.R','eye.L'})do
  local raw,wanted=renderer.getNativeBone(name);local values={};for n in tostring(raw):gmatch('%S+')do values[#values+1]=tonumber(n)end
  assert(#values>=7,'Missing native bone '..name)
  local error=(vec3(values[1],values[2],values[3])-vec3(wanted[4],wanted[8],wanted[12])):length();assert(error<.002,name..' native position error '..error);report.maximumNodeError=math.max(report.maximumNodeError,error)
 end
 return d
end
local function photograph(name)
 local f=assert(renderer.getPresentationFrame());local _,left=renderer.getNativeHand('L');local _,right=renderer.getNativeHand('R')
 local targetLocal=(vec3(left[4],left[8],left[12])+vec3(right[4],right[8],right[12]))*.5
 local offset=vec3(-.55,.10,.13)
 if name=='feet'then local _,knee=renderer.getNativeKnee('R');local _,foot=renderer.getNativeFoot('R');targetLocal=(vec3(knee[4],knee[8],knee[12])+vec3(foot[4],foot[8],foot[12]))*.5;offset=vec3(-.55,.1,.3)end
 local target=f.origin+f.rotation*targetLocal;local p=target+f.rotation*offset;local q=quatFromDir(target-p,vec3(0,0,1))
 commands.setFreeCamera();core_camera.setPosRot(0,p.x,p.y,p.z,q.x,q.y,q.z,q.w);screenshot.doScreenshot(nil,nil,'/settings/hotw_shared_'..name,'png')
end
function M.onUpdate(dt)
 if stage==99 then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  local v=be:getPlayerVehicle(0)
  if stage==0 and time>3 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>14 then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>10 and v then
   local ui=require('hotw/uiSettings');local values=ui.state();values.general.enabled=true
   for _,key in ipairs({'head','upperBody','lowerBody','arms','hands'})do values.visibility[key]=true end
   assert(ui.apply(values).success);catalog=require('hotw/characters').state().characters;assert(#catalog>=9,'Missing converted characters')
   local sizes=require('hotw/sizeSettings');for _,name in ipairs({'body','hands','feet'})do assert(sizes.apply(name,1,sizes.state().key).success)end
   assert(require('hotw/characters').select(catalog[1].id).success);commands.setGameCamera();core_camera.setByName(0,'orbit',false)
   v:queueLuaCommand("electrics.setIgnitionLevel(2);input.event('parkingbrake',1,1);input.event('steering',0,1)");advance(3)
  elseif stage==3 and time-at>3 then
   local d=inspect();report.characters[#report.characters+1]={id=d.character,bones=d.renderBones};index=index+1
   if index<=#catalog then assert(require('hotw/characters').select(catalog[index].id).success);advance(3)
   else assert(require('hotw/characters').select('default').success);v:queueLuaCommand("input.event('steering',0.8,1);input.event('brake',0.8,1)");advance(4)end
  elseif stage==4 and time-at>3 then inspect();photograph('steer_left');v:queueLuaCommand("input.event('steering',-0.8,1);input.event('brake',0,1);input.event('throttle',0.6,1)");advance(5)
  elseif stage==5 and time-at>3 then inspect();photograph('steer_right');v:queueLuaCommand("input.event('steering',0,1);input.event('throttle',0,1);electrics.horn(true)");advance(6)
  elseif stage==6 and time-at>1 then inspect();photograph('feet');v:queueLuaCommand('electrics.horn(false)');local p=require('hotw/passengers')
   local passengerId=catalog[1].id;for _,c in ipairs(catalog)do if c.id=='senna'then passengerId=c.id end end
   for _,c in ipairs(catalog)do assert(p.setAllowed(c.id,c.id==passengerId).success)end
   for _,seat in ipairs(p.state().seats)do if not seat.driver and seat.row==1 then assert(p.setSeat(seat.id,true).success)end end
   advance(7)
  elseif stage==7 and time-at>5 then
   inspect();local actors=require('hotw/passengerActors');local count=0
   for actor in pairs(actors.instances())do if actor.visible then assert(actor.spec.skin and #actor.spec.skin.nodes==74,'Passenger skeleton mismatch');count=count+1 end end
   assert(count>0,'No passenger rendered');report.passengers=count;photograph('passenger')
   report.hubAvailable=require('hotw/characterHub').available()
   if report.hubAvailable then jsonWriteFile('/settings/hotw_hub_session.json',require('hotw/hubBridge').start(),true)end
   finish()
  end
  if time>200 then error('Shared rig validation timeout at stage '..stage)end
 end)
 if not ok then finish(err)end
end
return M
