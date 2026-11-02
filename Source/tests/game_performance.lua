-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Development-only profiler. Samples in memory; writes once after measurement.
local M={}
local request,stage,elapsed,at=nil,0,0,0
local recording=false
local groups,frames,heap={},{},{}
local allocations,phases,metrics={},{LuaGC={},LuaPre={},Lua={}},{}
local wallFrames,wallTimer={},nil
local slowFrames={}
local report={finished=false,success=false}
local function measure(module,name,label)
  local original=module[name]
  local timer=hptimer()
  groups[label]={}
  allocations[label]={samples=0,totalKiB=0,maxKiB=0,skipped=0}
  module[name]=function(...)
    local before=recording and collectgarbage('count')
    timer:stopAndReset()
    local a,b,c=original(...)
    local cost=timer:stop()
    if recording then
      local delta=collectgarbage('count')-before
      local allocation=allocations[label]
      if delta>=0 then allocation.samples=allocation.samples+1;allocation.totalKiB=allocation.totalKiB+delta;allocation.maxKiB=math.max(allocation.maxKiB,delta)
      else allocation.skipped=allocation.skipped+1 end
      local values=groups[label];values[#values+1]=cost
    end
    return a,b,c
  end
end
function M.onExtensionLoaded()
  local path='/settings/hotw_perf_request.json'
  request=jsonReadFile(path);FS:removeFile(path)
  if not request or not request.expires or request.expires<os.time() then request=nil;return end
  report.variant=request.variant;report.level=request.level
  report.note='Allocation deltas skip calls containing a collection; nested measurements overlap. Engine phases cover the whole game, not only HOTW.'
  report.fpsLimit=settings.getValue('fpsLimit');report.fpsLimitEnabled=settings.getValue('fpsLimitEnabled')
  measure(require('hotw/pedalGeometry'),'step','discovery')
  measure(require('hotw/pedalTargets'),'update','pedals')
  measure(require('hotw/fullBodyRig'),'pose','pose')
  measure(require('hotw/fullBodyRig'),'skeleton','skeleton')
  measure(require('hotw/fullBodyRenderer'),'draw','body')
  measure(require('hotw/motionBlurMask'),'update','motionMask')
  measure(extensions.hotw,'onPreRender','totalRender')
  measure(extensions.hotw,'onUpdate','totalUpdate')
end
local function stats(values)
  table.sort(values);local count=#values;local sum=0
  for _,v in ipairs(values) do sum=sum+v end
  return count>0 and {samples=count,mean=sum/count,p50=values[math.ceil(count*.5)],p95=values[math.ceil(count*.95)],p99=values[math.ceil(count*.99)],max=values[count]} or {samples=0}
end
local function finish()
  recording=false
  report.costs={};for label,values in pairs(groups) do report.costs[label]=stats(values) end
  report.frames=stats(frames);report.heapKiB=heap
  report.wallFrames=stats(wallFrames)
  report.slowFrames=slowFrames
  report.allocations=allocations;report.phases={}
  for name,values in pairs(phases) do report.phases[name]=stats(values) end
  report.body=require('hotw/fullBodyRenderer').diagnostics()
  report.finished=true;report.success=true
  jsonWriteFile('/settings/hotw_perf_result.json',report,true)
end
local function startDisabledComparison()
  -- Keep the same process, loaded map, vehicle, input and graphics settings.
  -- This is HOTW disabled after loading, not a clean installation without it.
  report.enabled={costs={},allocations=allocations,phases={},frames=stats(frames),wallFrames=stats(wallFrames),heapKiB=heap,slowFrames=slowFrames}
  for label,values in pairs(groups) do report.enabled.costs[label]=stats(values);groups[label]={} end
  for name,values in pairs(phases) do report.enabled.phases[name]=stats(values);phases[name]={} end
  allocations={}
  for label in pairs(groups) do allocations[label]={samples=0,totalKiB=0,maxKiB=0,skipped=0} end
  frames,wallFrames,heap,slowFrames={},{},{},{}
  extensions.hotw.setEnabled(false)
  report.comparison='enabled first, then disabled after loading; same process and inputs, with 5 seconds settling between samples'
  stage=6;at=elapsed
end
local function checkPose()
  local body=require('hotw/fullBodyRenderer')
  local data=body.diagnostics()
  assert(data.drawing and data.actorCount==1,'Driver is not drawing as one model')
  for _,side in ipairs({'L','R'}) do
    for _,read in ipairs({body.getNativeHand,body.getNativeFoot,body.getNativeKnee}) do
      local text,expected=read(side);local numbers={}
      for value in text:gmatch('%S+') do numbers[#numbers+1]=assert(tonumber(value)) end
      assert(#numbers==7,'Missing native pose')
      assert((vec3(numbers[1],numbers[2],numbers[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native pose differs from IK')
    end
    local foot=data.feet[side]
    if not foot.resting then assert((vec3(foot.contact)-vec3(foot.target)):length()<.002,'Toe left its pedal') end
  end
  local skeleton,frame=body.getDebugSkeleton()
  assert(skeleton and frame and #skeleton.bones==55 and skeleton.feet.R,'On-demand debug is incomplete')
end
function M.onPreRender(dtReal)
  wallTimer=wallTimer or hptimer()
  local wall=wallTimer:stopAndReset()
  if recording then
    frames[#frames+1]=dtReal*1000
    wallFrames[#wallFrames+1]=wall
    if Engine.Debug and Engine.Debug.getLastPerformanceMetrics then
      table.clear(metrics);Engine.Debug.getLastPerformanceMetrics(metrics)
      for name,values in pairs(phases) do if type(metrics[name])=='number' then values[#values+1]=metrics[name] end end
      if wall>25 then
        slowFrames[#slowFrames+1]={seconds=elapsed-at,wallMs=wall,luaPreMs=metrics.LuaPre,luaGcMs=metrics.LuaGC,luaMs=metrics.Lua}
      end
    end
  end
end
function M.onUpdate(dtReal)
  if not request or report.finished then return end
  elapsed=elapsed+(dtReal or 0)
  local ok,err=pcall(function()
    if stage==0 and elapsed>4 then
      freeroam_freeroam.startFreeroam('/levels/'..request.level..'/main.level.json');stage=1;at=elapsed
    elseif stage==1 and elapsed-at>30 and be:getPlayerVehicle(0) then
      core_vehicles.replaceVehicle('scintilla',{});stage=2;at=elapsed
    elseif stage==2 and elapsed-at>15 and be:getPlayerVehicle(0) and require('hotw/fullBodyRenderer').diagnostics().drawing then
      if request.fps and request.fps>0 then
        settings.setValue('vsync',false)
        settings.setValue('fpsLimit',request.fps);settings.setValue('fpsLimitEnabled',true)
        report.fpsLimit=request.fps;report.fpsLimitEnabled=true
      end
      require('hotw/uiSettings').get().debug.enabled=false
      core_camera.setByName(0,'driver',false)
      be:getPlayerVehicle(0):queueLuaCommand("controller.mainController.setGearboxMode('realistic'); electrics.setIgnitionLevel(0); input.event('parkingbrake',1,1)")
      stage=3;at=elapsed
    elseif stage==3 and elapsed-at>10 then
      if request.disabled then extensions.hotw.setEnabled(false) end
      recording=true;stage=4;at=elapsed
    elseif stage==4 then
      local t=elapsed-at
      local slot=math.floor(t*10)
      if slot~=report.lastSlot then
        report.lastSlot=slot
        -- Exercise steering and both pedal poses without moving the parked car.
        be:getPlayerVehicle(0):queueLuaCommand(string.format("input.event('steering',%.6f,1); input.event('throttle',%.6f,1); input.event('brake',%.6f,1)",math.sin(t*.8)*.5,(math.sin(t*.7)+1)*.5,math.sin(t*.7)<-.5 and .8 or 0))
        if slot%10==0 then heap[#heap+1]={seconds=t,kib=collectgarbage('count')} end
      end
      if t>=45 then
        recording=false
        if request.disabled then finish() else
          checkPose();report.buildsBeforeReset=require('hotw/fullBodyRenderer').diagnostics().builds
          if request.compare then startDisabledComparison()
          else be:getPlayerVehicle(0):reset();stage=5;at=elapsed end
        end
      end
    elseif stage==5 and elapsed-at>3 then
      checkPose()
      assert(require('hotw/fullBodyRenderer').diagnostics().builds==report.buildsBeforeReset,'Reset recreated the model')
      report.poseAndResetVerified=true;finish()
    elseif stage==6 and elapsed-at>5 then
      recording=true;stage=7;at=elapsed
    elseif stage==7 then
      local t=elapsed-at;local slot=math.floor(t*10)
      if slot~=report.lastSlot then
        report.lastSlot=slot
        be:getPlayerVehicle(0):queueLuaCommand(string.format("input.event('steering',%.6f,1); input.event('throttle',%.6f,1); input.event('brake',%.6f,1)",math.sin(t*.8)*.5,(math.sin(t*.7)+1)*.5,math.sin(t*.7)<-.5 and .8 or 0))
        if slot%10==0 then heap[#heap+1]={seconds=t,kib=collectgarbage('count')} end
      end
      if t>=45 then
        recording=false;extensions.hotw.setEnabled(true)
        be:getPlayerVehicle(0):reset();stage=8;at=elapsed
      end
    elseif stage==8 and elapsed-at>3 then
      checkPose()
      assert(require('hotw/fullBodyRenderer').diagnostics().builds==report.buildsBeforeReset,'Reset recreated the model')
      report.poseAndResetVerified=true;finish()
    end
  end)
  if not ok then recording=false;report.finished=true;report.error=tostring(err);jsonWriteFile('/settings/hotw_perf_result.json',report,true) end
end
return M
