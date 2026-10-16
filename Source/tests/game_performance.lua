-- Development-only profiler. Samples in memory; writes once after measurement.
local M={}
local request,stage,elapsed,at=nil,0,0,0
local recording=false
local groups,frames,heap={},{},{}
local report={finished=false,success=false}
local function measure(module,name,label)
  local original=module[name]
  local timer=hptimer()
  groups[label]={}
  module[name]=function(...)
    timer:stopAndReset()
    local a,b,c=original(...)
    local cost=timer:stop()
    if recording then local values=groups[label];values[#values+1]=cost end
    return a,b,c
  end
end
function M.onExtensionLoaded()
  local path='/settings/hotw_perf_request.json'
  request=jsonReadFile(path);FS:removeFile(path)
  if not request or not request.expires or request.expires<os.time() then request=nil;return end
  report.variant=request.variant;report.level=request.level
  measure(require('hotw/pedalGeometry'),'step','discovery')
  measure(require('hotw/pedalTargets'),'update','pedals')
  measure(require('hotw/fullBodyRig'),'pose','pose')
  measure(require('hotw/fullBodyRig'),'skeleton','skeleton')
  measure(require('hotw/fullBodyRenderer'),'draw','body')
  measure(require('hotw/motionBlurWarning'),'update','warning')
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
  report.body=require('hotw/fullBodyRenderer').diagnostics()
  report.finished=true;report.success=true
  jsonWriteFile('/settings/hotw_perf_result.json',report,true)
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
  if recording then frames[#frames+1]=dtReal*1000 end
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
          be:getPlayerVehicle(0):reset();stage=5;at=elapsed
        end
      end
    elseif stage==5 and elapsed-at>3 then
      checkPose()
      assert(require('hotw/fullBodyRenderer').diagnostics().builds==report.buildsBeforeReset,'Reset recreated the model')
      report.poseAndResetVerified=true;finish()
    end
  end)
  if not ok then recording=false;report.finished=true;report.error=tostring(err);jsonWriteFile('/settings/hotw_perf_result.json',report,true) end
end
return M
