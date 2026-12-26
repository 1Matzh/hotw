-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
local M={dependencies={'hotw'}}
local renderer=require('hotw/fullBodyRenderer')
local stage,time,at=0,0,0
local result={success=false,captures={}}
local camera,shot=1,1
local lastFrame
local characters={'default','senna','legacy_fit'}
local views={
 {name='passenger',position={-.95,.29,.24},target={0,.43,-.13}},
 {name='hands',position={-.65,.29,.18},target={0,.13,0}},
 {name='feet',position={.02,-.04,-.10},target={0,-.43,-.35}}
}
local function advance(n)stage=n;at=time end
local function finish(err)
 result.success=not err;result.error=err and tostring(err);result.finished=true
 jsonWriteFile('/settings/hotw_original_driver_validation.json',result,true);stage=99
end
local function holdCamera()
 local f=renderer.getPresentationFrame()or lastFrame;if not f then return end;lastFrame=f
 local view=views[camera]
 local p=f.origin+f.rotation*vec3(view.position);local target=f.origin+f.rotation*vec3(view.target)
 local q=quatFromDir(target-p,vec3(0,0,1))
 core_camera.setPosRot(0,p.x,p.y,p.z,q.x,q.y,q.z,q.w)
end
function M.onUpdate(dt)
 if stage==99 then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  local v=be:getPlayerVehicle(0)
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>15 then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>10 and v then
   local ui=require('hotw/uiSettings');local values=ui.state();values.general.enabled=true
   for key in pairs(values.visibility)do values.visibility[key]=true end
   values.animation.headPhysics=false;values.animation.headMovement=false;values.animation.headView=false;values.animation.relaxed=false
   assert(ui.apply(values).success)
   for _,kind in ipairs({'body','hands','feet'})do local s=require('hotw/sizeSettings');assert(s.apply(kind,1,s.state().key).success)end
   local p=require('hotw/passengers');for _,seat in ipairs(p.state().seats)do if not seat.driver then p.setSeat(seat.id,false)end end
   v:queueLuaCommand([[electrics.setIgnitionLevel(2);input.event('parkingbrake',1,1);electrics.horn(false)]])
   assert(require('hotw/characters').select(characters[shot]).success)
   commands.setFreeCamera();advance(3)
  elseif stage==3 then
   holdCamera()
   if time-at>3 then
    local d=renderer.diagnostics();assert(d.drawing and d.character==characters[shot],jsonEncode(d))
    local name='hotw_original_fit_'..views[camera].name..'_'..characters[shot]
    screenshot.doScreenshot(nil,nil,'/settings/'..name,'png')
    result.captures[#result.captures+1]={file=name,character=characters[shot],view=views[camera].name,diagnostics=deepcopy(d)}
    advance(4)
   end
  elseif stage==4 then
   holdCamera()
   if time-at>1 then
    shot=shot+1
    if shot>#characters then shot=1;camera=camera+1 end
    if camera>#views then finish();return end
    assert(require('hotw/characters').select(characters[shot]).success);advance(3)
   end
  end
  if time>200 then error('Proportion comparison timeout at stage '..stage)end
 end)
 if not ok then finish(err)end
end
return M
