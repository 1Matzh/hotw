-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local variant='baseline'
local models={'legran','autobello'}
local modes={'driver_orbit','front_orbit','rear_orbit','rear_free','rear_no_mask','rear_static','rear_no_bob','rear_no_collision','rear_default'}
local p=require('hotw/passengers');local actors=require('hotw/passengerActors')
local hasNativeVisibility, occupants=pcall(require,'hotw/passengerOccupants')
if not hasNativeVisibility then
 for i=#modes,1,-1 do if modes[i]=='rear_no_bob'then table.remove(modes,i)end end
end
local stage,time,at,car,index=0,0,0,1,0
local result={success=false,variant=variant,cases={}};local recording=false
local values,frames,metrics,groups={},{},{},{};local clock=hptimer()
local originalEnsure=hasNativeVisibility and occupants.ensure;local frozen={};local collisions={};local actualCamera
local function stats(t)
 table.sort(t);local sum=0;for _,v in ipairs(t)do sum=sum+v end;local n=#t
 return n>0 and{samples=n,mean=sum/n,p95=t[math.ceil(n*.95)],max=t[n]}or{samples=0}
end
local function wrap(module,name,key)
 local original=module[name];if type(original)~='function'then return end
 local timer=hptimer();groups[key]={}
 module[name]=function(...)
  if not recording then return original(...)end
  timer:stopAndReset();local a,b,c=original(...);groups[key][#groups[key]+1]=timer:stop();return a,b,c
 end
end
local function restore()
 if hasNativeVisibility then occupants.ensure=originalEnsure end
 for actor,f in pairs(frozen)do actor.animation.apply=f end;frozen={}
 for _,obj in ipairs(collisions)do pcall(function()obj:enableCollision()end)end;collisions={}
end
local function finish(err)
 recording=false;restore();result.success=not err;result.error=err and tostring(err);result.finished=true
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true)
end
local function nextStage(n)stage=n;at=time end
local function prepare()
 recording=false;restore();index=index+1
 if not modes[index]then
  car=car+1;if not models[car]then finish();return end
  index=0;core_vehicles.replaceVehicle(models[car],{});nextStage(2);return
 end
 local mode=modes[index];local ui=require('hotw/uiSettings').state()
 ui.general.enabled=true;ui.general.motionBlurMask=mode~='rear_no_mask'
 ui.visibility.head=true;ui.visibility.officialDriver=false;ui.debug.enabled=false
 ui.animation.headMovement=false;ui.animation.headPhysics=mode~='rear_static'and mode~='rear_no_bob';ui.animation.headStraight=true
 assert(require('hotw/uiSettings').apply(ui).success)
 for _,s in ipairs(p.state().seats)do if not s.driver then assert(p.setSeat(s.id,false).success)end end
 for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id==(mode=='rear_default'and'default'or'rinoa')).success)end
 if mode~='driver_orbit'then
  local chosen
  for _,s in ipairs(p.state().seats)do if not s.driver and s.available and((mode=='front_orbit'and s.row==1)or(mode~='front_orbit'and s.row>1))then chosen=s;break end end
  assert(chosen,'No requested seat in '..models[car])
  if mode=='rear_no_bob'then occupants.ensure=function()end end
  assert(p.setSeat(chosen.id,true).success)
 end
 actualCamera=mode=='rear_free'and'free'or'orbit'
 if actualCamera=='free'then commands.setFreeCamera()else commands.setGameCamera();core_camera.setByName(0,'orbit',false)end
 jsonWriteFile('/settings/hotw_rear_perf_progress.json',{variant=variant,model=models[car],mode=mode},true)
 nextStage(3)
end
function M.onExtensionLoaded()
 wrap(require('hotw/fullBodyRenderer'),'draw','driver');wrap(p,'step','passengers');wrap(actors,'draw','passengerDraw');wrap(require('hotw/motionBlurMask'),'update','mask')
 wrap(TorqueScript,'eval','nativeEval')
 local original=castRayStatic;local timer=hptimer();groups.raycast={}
 castRayStatic=function(...)
  if not recording then return original(...)end
  timer:stopAndReset();local a,b,c=original(...);groups.raycast[#groups.raycast+1]=timer:stop();return a,b,c
 end
end
function M.onPreRender()
 local elapsed=clock:stopAndReset()
 if recording then
  frames[#frames+1]=elapsed
  if Engine.Debug and Engine.Debug.getLastPerformanceMetrics then
   table.clear(metrics);Engine.Debug.getLastPerformanceMetrics(metrics)
   for _,n in ipairs({'LuaPre','LuaGC','Lua','Render'})do if type(metrics[n])=='number'then values[n][#values[n]+1]=metrics[n]end end
  end
 end
end
function M.onUpdate(dt)
 if result.finished then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  if stage==0 and time>4 then
   settings.setValue('vsync',false);settings.setValue('fpsLimitEnabled',false);settings.setValue('fpsLimitBackgroundEnabled',false);settings.setValue('cameraCollision',true)
   settings.setValue('PostFXMotionBlurEnabled',true);settings.setValue('PostFXMotionBlurStrength',1);settings.setValue('PostFXMotionBlurPlayerVehicle',true)
   freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);nextStage(1)
  elseif stage==1 and time-at>10 and scenetree.MissionGroup then core_vehicles.replaceVehicle(models[car],{});nextStage(2)
  elseif stage==2 and time-at>8 then
   assert(require('hotw/characters').select('default').success);prepare()
  elseif stage==3 and time-at>2.5 then
   local mode=modes[index];local fields={};local count=0
   for actor in pairs(actors.maskActors())do if actor.visible then
    count=count+1
    fields[#fields+1]={class=actor.object:getClassName(),collisionType=actor.object:getField('collisionType',0),fields={},character=actor.character,transformWrites=actor.transformWrites}
    local ok,data=pcall(function()return actor.object:getFields()end)
    if ok and data then for name in pairs(data)do if name:lower():find('coll',1,true)then fields[#fields].fields[name]=tostring(actor.object:getField(name,0))end end end
    if mode=='rear_static'then frozen[actor]=actor.animation.apply;actor.animation.apply=function()end end
    if mode=='rear_collision'then actor.object:enableCollision();collisions[#collisions+1]=actor.object end
    if mode=='rear_no_collision'then
     local ok=pcall(function()actor.object:disableCollision()end);fields[#fields].collisionDisabled=ok
     if ok then collisions[#collisions+1]=actor.object end
    end
   end end
   result.current={globalCamera=core_camera.getActiveGlobalCameraName(0),cameraPosition=core_camera.getPosition():toTable(),model=models[car],mode=mode,camera=core_camera.getActiveCamName(0),actors=fields}
   if actualCamera=='free'then
    local v=be:getPlayerVehicle(0);local q=quatFromDir(-v:getDirectionVector(),v:getDirectionVectorUp())
    local pos=v:getPosition()+q*vec3(3,4,2);local target=v:getPosition()+vec3(0,0,1)
    local r=quatFromDir(target-pos,vec3(0,0,1));core_camera.setPosRot(0,pos.x,pos.y,pos.z,r.x,r.y,r.z,r.w)
   end
   frames={};values={LuaPre={},LuaGC={},Lua={},Render={}};for key in pairs(groups)do groups[key]={}end
   clock:stopAndReset();recording=true;nextStage(4)
  elseif stage==4 and time-at>6 then
   recording=false;local row=result.current;row.frames=stats(frames);row.fps=1000/row.frames.mean;row.costs={};row.metrics={}
   for key,v in pairs(groups)do row.costs[key]=stats(v)end
   for key,v in pairs(values)do row.metrics[key]=stats(v)end
   for actor in pairs(actors.maskActors())do if actor.visible then assert((actor.object:getPosition()-actor.position):length()<.001,'Native actor position differs from seat');end end
   row.velocity=be:getPlayerVehicle(0):getVelocity():length();if modes[index]=='rear_driving'then assert(row.velocity>.5,'Driving profile remained parked')end
   if modes[index]=='rear_orbit'or modes[index]=='rear_collision'or modes[index]=='rear_no_collision'then screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_rear_'..variant..'_'..models[car]..'_'..modes[index],'png')end
   row.nativePassengers=0;for _,s in ipairs(gameplay_seatOccupants.getSeats(be:getPlayerVehicle(0):getID()))do if not s.isDriver and s.occupied then row.nativePassengers=row.nativePassengers+1 end end
   if variant~='baseline'then for _,seat in ipairs(p.diagnostics().seats)do if seat.visible then assert(seat.physics.source=='inertia','Native Bob physics replaced HOTW inertia')end end end
   row.passengers=p.diagnostics();row.mask=require('hotw/motionBlurMask').diagnostics();result.cases[#result.cases+1]=row;result.current=nil
   jsonWriteFile('/settings/hotw_rear_perf_partial.json',result,true);prepare()
  end
  assert(time<310,'Rear passenger profile timed out')
 end)
 if not ok then finish(err)end
end
return M
