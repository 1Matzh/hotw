-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local result={success=false,scenarios={},note='Fixed ETK800, Small Grid, identical free camera and graphics, native motion blur on, FPS caps off. Disabled is HOTW switched off, not uninstalled. Nested profiler costs overlap. Background/foreground counts are recorded.'}
local time,at,stage,index=0,0,0,0
local modes={'disabled','driver','driver_mask','passengers_mask','passengers'}
local groups,frames,heaps,focus,metrics={},{},{},{},{}
local recording=false
local wall=hptimer()
local camera,rotation
local p=require('hotw/passengers')
local function wrap(module,name,label)
 local f=module[name];if type(f)~='function'then return end
 local timer=hptimer();groups[label]={}
 module[name]=function(...)
  if not recording then return f(...)end
  timer:stopAndReset();local a,b,c=f(...);local dt=timer:stop()
  local g=groups[label];g[#g+1]=dt;return a,b,c
 end
end
local function stats(a)
 table.sort(a);local n=#a;if n==0 then return {samples=0}end
 local total=0;for _,v in ipairs(a)do total=total+v end
 return {samples=n,mean=total/n,p50=a[math.ceil(n*.5)],p95=a[math.ceil(n*.95)],p99=a[math.ceil(n*.99)],max=a[n]}
end
local function finish(err)
 recording=false;result.success=not err;result.error=err and tostring(err);result.finished=true
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true);stage=99
end
local function prepare()
 index=index+1;if not modes[index]then finish();return end
 local mode=modes[index];local prefs=require('hotw/uiSettings').state()
 prefs.general.enabled=mode~='disabled';prefs.general.motionBlurMask=mode:find('mask',1,true)~=nil
 prefs.debug.enabled=false;prefs.animation.headMovement=false
 assert(require('hotw/uiSettings').apply(prefs).success)
 if mode~='disabled'then
  for _,s in ipairs(p.state().seats)do if not s.driver then assert(p.setSeat(s.id,(mode=='passengers'or mode=='passengers_mask')and(s.id=='FR'or s.id=='RL')).success)end end
 end
 recording=false;at=time;stage=3
end
function M.onExtensionLoaded()
 result.torqueApi={};for k,v in pairs(TorqueScriptLua)do result.torqueApi[k]=type(v)end
 for _,v in ipairs({{'hotw/fullBodyRig','pose','rig'},{'hotw/fullBodyRenderer','draw','driver'},{'hotw/pedalTargets','update','pedals'},
  {'hotw/passengers','step','passengers'},{'hotw/passengerActors','draw','passengerDraw'},{'hotw/motionBlurMask','update','mask'},
  {'hotw/shiftAnimation','apply','shift'},{'hotw/headPhysics','update','headPhysics'}})do wrap(require(v[1]),v[2],v[3])end
 wrap(extensions.hotw,'onPreRender','total');wrap(extensions.hotw,'onUpdate','update')
 wrap(TorqueScriptLua,'exec','nativeScript')
 wrap(TorqueScript,'eval','nativeEval')
 local hasOfficialDriver, officialDriver=pcall(require,'hotw/officialDriver')
 if hasOfficialDriver then wrap(officialDriver,'update','officialVisibility')end
 wrap(require('hotw/seatAnchor'),'update','seatAnchor')
end
function M.onPreRender()
 if camera then core_camera.setPosition(0,camera);core_camera.setRotation(0,rotation);core_camera.setFOV(0,65)end
 local dt=wall:stopAndReset();if not recording then return end
 frames[#frames+1]=dt
 local focused=Engine.isProgramFocused and Engine.isProgramFocused()or false
 focus[focused and 'foreground'or 'background']=(focus[focused and 'foreground'or 'background']or 0)+1
end
function M.onUpdate(dt)
 if result.finished then return end
 time=time+(dt or 0)
 local ok,err=pcall(function()
  local v=be:getPlayerVehicle(0)
  if stage==0 and time>4 then
   settings.setValue('vsync',false);settings.setValue('fpsLimitEnabled',false);settings.setValue('fpsLimitBackgroundEnabled',false)
   settings.setValue('PostFXMotionBlurEnabled',true);settings.setValue('PostFXMotionBlurStrength',1);settings.setValue('PostFXMotionBlurPlayerVehicle',true)
   freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);stage=1;at=time
  elseif stage==1 and time-at>10 and scenetree.MissionGroup then
   core_vehicles.replaceVehicle('etk800',{});stage=2;at=time
  elseif stage==2 and time-at>10 and v then
   assert(require('hotw/characters').select('default').success);p.clear()
   for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id=='default').success)end
   core_camera.setByName(0,'free',false)
   camera=v:getPosition()+vec3(3,-2.5,1.8);rotation=quatFromDir(v:getPosition()+vec3(0,0,1)-camera,vec3(0,0,1))
   v:queueLuaCommand('controller.setFreeze(1);input.event("parkingbrake",1,1)')
   result.graphics={};for _,k in ipairs({'GraphicDisplayResolutions','GraphicGPU','GraphicAntialiasType','GraphicUpscalingQuality','GraphicLightingQuality','GraphicShadowsQuality'})do result.graphics[k]=settings.getValue(k)end
   prepare()
  elseif stage==3 and time-at>4 then
   frames,heaps,focus={},{},{};for label in pairs(groups)do groups[label]={}end
   wall:stopAndReset();recording=true;at=time;stage=4
  elseif stage==4 then
   local t=time-at
   v:queueLuaCommand(string.format('input.event("steering",%.6f,1);input.event("throttle",%.6f,1);input.event("brake",%.6f,1)',math.sin(t)*.45,(math.sin(t*.7)+1)*.5,math.sin(t*.7)<-.5 and .7 or 0))
   if #heaps<math.floor(t)then heaps[#heaps+1]=collectgarbage('count')end
   if t>=14 then
    recording=false;local r={frames=stats(frames),costs={},heapKiB=heaps,focus=focus,mask=require('hotw/motionBlurMask').diagnostics(),passengers=p.diagnostics()}
    for label,g in pairs(groups)do r.costs[label]=stats(g)end
    if Engine.Debug and Engine.Debug.getLastPerformanceMetrics then table.clear(metrics);Engine.Debug.getLastPerformanceMetrics(metrics);r.engineMetrics=deepcopy(metrics)end
    r.fps=1000/r.frames.mean;result.scenarios[modes[index]]=r;prepare()
   end
  end
  assert(time<220,'Performance test timed out')
 end)
 if not ok then finish(err)end
end
return M
