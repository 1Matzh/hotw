-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Identical release comparison, compatible with 0.3.0 and 0.4.0.
-- This harness is injected into test ZIPs only; no release code is changed.
local M={};M.dependencies={'hotw'}
local request,stage,elapsed,at=nil,0,0,0
local recording=false
local modes={'no_blur','blur','blur_no_mask'}
local modeIndex=1
local groups,frames,phases,heap,slow={},{},{},{},{}
local allocations={}
local wallTimer=hptimer()
local metrics={}
local mask,maskUpdate
local inputTick,heapTick,shiftTick=0,0,0
local fixedView,anchorPosition
local focusSamples=0
local function progress(state)
 jsonWriteFile('/settings/hotw_perf_progress.json',{state=state,mode=modes[modeIndex],variant=request and request.variant},true)
end
local result={finished=false,success=false,scenarios={}}
local function stats(values)
 table.sort(values);local count=#values;local sum=0
 for _,v in ipairs(values)do sum=sum+v end
 if count==0 then return {samples=0}end
 local tail=0;for i=math.max(1,math.floor(count*.99)),count do tail=tail+values[i]end
 return {samples=count,mean=sum/count,p50=values[math.ceil(count*.5)],p95=values[math.ceil(count*.95)],p99=values[math.ceil(count*.99)],max=values[count],slowestOnePercentMean=tail/(count-math.max(1,math.floor(count*.99))+1)}
end
local function measure(module,name,label)
 if type(module[name])~='function'then return end
 local original=module[name];local timer=hptimer();groups[label]={}
 allocations[label]={positiveKiB=0,collections=0}
 module[name]=function(...)
  if not recording then return original(...)end
  local before=collectgarbage('count');timer:stopAndReset()
  local a,b,c=original(...);local cost=timer:stop()
  local delta=collectgarbage('count')-before
  if delta>=0 then allocations[label].positiveKiB=allocations[label].positiveKiB+delta
  else allocations[label].collections=allocations[label].collections+1 end
  local values=groups[label];values[#values+1]=cost
  return a,b,c
 end
end
local function resetSamples()
 frames,phases,heap,slow={},{LuaGC={},LuaPre={},Lua={}}, {},{}
 focusSamples=0
 allocations={}
 for name in pairs(groups)do groups[name]={};allocations[name]={positiveKiB=0,collections=0}end
 inputTick,heapTick,shiftTick=0,0,0
 wallTimer:stopAndReset()
end
local function scenario()
 return modes[modeIndex]
end
local function prepare()
 recording=false
 if mask then mask.update=maskUpdate;mask.clear()end
 settings.setValue('PostFXMotionBlurEnabled',scenario()~='no_blur')
 settings.setValue('PostFXMotionBlurStrength',1)
 settings.setValue('PostFXMotionBlurPlayerVehicle',true)
 if mask and scenario()=='blur_no_mask'then mask.update=function()end end
 core_camera.setByName(0,'free',false)
 stage=3;at=elapsed
 progress('settling')
 log('I','hotwReleasePerformance','Preparing '..scenario())
end
local function finishScenario()
 recording=false
 local report={frames=stats(frames),costs={},phases={},heapKiB=heap,slowFrames=slow,allocations=allocations}
 report.fps=1000/report.frames.mean
 report.onePercentLowFps=1000/report.frames.slowestOnePercentMean
 for name,values in pairs(groups)do report.costs[name]=stats(values)end
 for name,values in pairs(phases)do report.phases[name]=stats(values)end
 local renderer=require('hotw/fullBodyRenderer');report.body=deepcopy(renderer.diagnostics())
 assert(report.body.drawing and report.body.actorCount==1,'HOTW driver vanished during measurement')
 report.mask=mask and mask.diagnostics()or {available=false}
 report.camera=core_camera.getActiveCamName(0)
 report.cameraPosition=core_camera.getPosition():toTable()
 report.cameraLocal=deepcopy(fixedView.position:toTable())
 report.cameraFov=core_camera.getFovDeg()
 report.vehiclePosition=be:getPlayerVehicle(0):getPosition():toTable()
 report.limiter=Engine.getCurrentFpsLimitReason and Engine.getCurrentFpsLimitReason()or nil
 report.vram=Engine.Render and Engine.Render.getVRAMUsage and Engine.Render.getVRAMUsage()or nil
 report.focused=Engine.isProgramFocused and Engine.isProgramFocused()or false
 report.focusSamples=focusSamples
 assert(report.focused and focusSamples==report.frames.samples,'Mixed foreground/background measurement')
 assert(report.camera=='free','Benchmark camera was replaced')
 assert((be:getPlayerVehicle(0):getPosition()-anchorPosition):length()<.25,'Benchmark vehicle moved')
 if mask and scenario()=='blur'then assert(report.mask.active and not report.mask.error,'Mask was not active')end
 if mask and scenario()~='blur'then assert(not report.mask.active,'Mask bypass did not disable effects')end
 result.scenarios[scenario()]=report
 screenshot.doScreenshot(nil,nil,'/settings/hotw_perf_'..scenario(),'png')
 log('I','hotwReleasePerformance',scenario()..': '..string.format('%.2f FPS, %.3f ms HOTW',report.fps,report.costs.totalRender.mean))
 stage=5;at=elapsed
end
local function advance()
 modeIndex=modeIndex+1
 if modeIndex>#modes then
  if mask then mask.update=maskUpdate;mask.clear()end
  result.finished=true;result.success=true;progress('finished')
  jsonWriteFile('/settings/hotw_perf_result.json',result,true)
 else prepare()end
end
function M.onExtensionLoaded()
 request=jsonReadFile('/settings/hotw_perf_request.json');FS:removeFile('/settings/hotw_perf_request.json')
 if not request or request.expires<os.time()then request=nil;return end
 result.variant=request.variant;result.level=request.level
 result.note='Same game, map, parked vehicle, original driver, pedal/steering inputs and graphics; fixed wheel-relative cabin camera at 60 degrees, hidden head, locked transmission, no vsync/FPS cap. Timings are milliseconds. Nested Lua timings/allocation deltas overlap. Samples exclude loading and warmup. Disabling the mask is a diagnostic comparison, not a clean installation without HOTW.'
 result.settings={}
 for _,key in ipairs({'GraphicDisplayResolutions','GraphicAntialiasType','GraphicUpscalingQuality','GraphicGPU','GraphicTextureQuality','GraphicLightingQuality','GraphicShadowsQuality'})do result.settings[key]=settings.getValue(key)end
 result.duration=request.duration or 30
 local ok,value=pcall(require,'hotw/motionBlurMask');if ok then mask=value end
 for _,item in ipairs({{'hotw/pedalTargets','update','pedals'},{'hotw/fullBodyRig','pose','pose'},{'hotw/fullBodyRenderer','draw','body'}})do
  measure(require(item[1]),item[2],item[3])
 end
 if mask then measure(mask,'update','motionMask');maskUpdate=mask.update end
 local shiftOk,shift=pcall(require,'hotw/shiftAnimation');if shiftOk then measure(shift,'apply','shiftIK')end
 measure(extensions.hotw,'onPreRender','totalRender');measure(extensions.hotw,'onUpdate','totalUpdate')
end
function M.onPreRender()
 local vehicle=be:getPlayerVehicle(0)
 if fixedView and vehicle then
  if core_camera.getActiveCamName(0)~='free'then core_camera.setByName(0,'free',false)end
  local q=quat(vehicle:getRotation())
  core_camera.setPosition(0,vehicle:getPosition()+q*fixedView.position)
  core_camera.setRotation(vehicle:getID(),quatFromDir(vehicle:getDirectionVector(),vehicle:getDirectionVectorUp()))
  core_camera.setFOV(vehicle:getID(),60)
 end
 local wall=wallTimer:stopAndReset()
 if not recording then return end
 if Engine.isProgramFocused and not Engine.isProgramFocused()then
  recording=false;stage=3;at=elapsed;progress('waiting_for_focus');return
 end
 focusSamples=focusSamples+1
 frames[#frames+1]=wall
 if Engine.Debug and Engine.Debug.getLastPerformanceMetrics then
  table.clear(metrics);Engine.Debug.getLastPerformanceMetrics(metrics)
  for name,values in pairs(phases)do if type(metrics[name])=='number'then values[#values+1]=metrics[name]end end
  if wall>25 then slow[#slow+1]={seconds=elapsed-at,wallMs=wall,luaPreMs=metrics.LuaPre,luaGcMs=metrics.LuaGC}end
 end
end
function M.onUpdate(dt)
 if not request or result.finished then return end
 elapsed=elapsed+(dt or 0)
 local ok,err=pcall(function()
  local vehicle=be:getPlayerVehicle(0)
  if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/'..request.level..'/main.level.json');stage=1;at=elapsed
  elseif stage==1 and elapsed-at>25 and vehicle then core_vehicles.replaceVehicle('scintilla',{});stage=2;at=elapsed
  elseif stage==2 and elapsed-at>15 and require('hotw/fullBodyRenderer').isDrawing()then
   assert(require('hotw/characters').select('default').success)
   local prefs=require('hotw/uiSettings').state();prefs.debug.enabled=false
   prefs.visibility={hands=true,arms=true,body=true,upperBody=true,lowerBody=true,head=false,officialDriver=false}
   require('hotw/uiSettings').apply(prefs)
   settings.setValue('vsync',false);settings.setValue('fpsLimitEnabled',false);settings.setValue('fpsLimitBackgroundEnabled',false)
   vehicle:queueLuaCommand("controller.setFreeze(1);electrics.setIgnitionLevel(0);input.event('parkingbrake',1,1);input.event('brake',0,1);input.event('clutch',1,1)")
   local data=core_vehicle_manager.getVehicleData(vehicle:getID()).vdata
   local wheel=assert(require('hotw/wheelSelector').select(data.props,true))
   local center=vehicle:getProp(wheel.pid):getLiveTransformWorld():getColumn(3)+vehicle:getPosition()
   local camera=center-vehicle:getDirectionVector()*.40+vehicle:getDirectionVectorUp()*.27
   fixedView={position=quat(vehicle:getRotation()):inversed()*(camera-vehicle:getPosition())}
   anchorPosition=vec3(vehicle:getPosition())
   prepare()
  elseif stage==3 and Engine.isProgramFocused and not Engine.isProgramFocused()then
   at=elapsed
  elseif stage==3 and elapsed-at>8 then
   assert(not settings.getValue('vsync')and not settings.getValue('fpsLimitEnabled')and not settings.getValue('fpsLimitBackgroundEnabled'),'FPS ceiling is enabled')
   local native=scenetree.findObject('PostFxMotionBlur')
   assert(native and native:isEnabled()==(scenario()~='no_blur'),'Native blur setting did not apply')
   resetSamples();recording=true;stage=4;at=elapsed;progress('recording')
  elseif stage==4 then
   local t=elapsed-at
   inputTick=inputTick+(dt or 0);heapTick=heapTick+(dt or 0)
   if inputTick>=.1 then
    inputTick=0
    local steering=math.sin(t*.8)*.5
    -- Lock the transmission so pedal inputs cannot start/move the car.
    vehicle:queueLuaCommand(string.format("input.event('steering',%.6f,1);input.event('throttle',%.6f,1);input.event('brake',%.6f,1);input.event('parkingbrake',1,1);input.event('clutch',1,1)",steering,(math.sin(t*.7)+1)*.5,math.sin(t*.7)<-.5 and .8 or 0))
   end
   if heapTick>=1 then heapTick=0;heap[#heap+1]={seconds=t,kib=collectgarbage('count')}end
   if t>=result.duration then finishScenario()end
  elseif stage==5 and elapsed-at>.75 then advance()
  end
  assert(elapsed<600,'Release benchmark timed out')
 end)
 if not ok then
  recording=false;result.error=tostring(err);result.stage=stage;result.finished=true
  if mask then mask.update=maskUpdate;mask.clear()end
  jsonWriteFile('/settings/hotw_perf_result.json',result,true)
 end
end
return M
