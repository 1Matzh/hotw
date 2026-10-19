-- Development-only regression: body placement followed by live hand editing.
local M={}
local request,stage,elapsed,at=nil,0,0,0
local result={finished=false,success=false,checks={}}
local session,values,baseline,baseOrigin
local function accepted(value) assert(value.success~=false and (value.available or value.success),value.message);return value end
local function write() jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true) end
function M.onExtensionLoaded()
  local path='/settings/hotw_hand_anchor_request.json'
  request=jsonReadFile(path);FS:removeFile(path)
  if not request or not request.expires or request.expires<os.time() then request=nil end
end
local function nextStage(n) stage=n;at=elapsed end
local function nativeHands()
  local body=require('hotw/fullBodyRenderer')
  assert(body.isDrawing(),'Full-body driver is not drawing')
  local skeleton,frame=body.getDebugSkeleton()
  assert(skeleton and frame,'Current debug pose missing')
  local out={}
  for _,side in ipairs({'L','R'}) do
    local raw,expected=body.getNativeHand(side)
    local n={};for value in raw:gmatch('%S+') do n[#n+1]=assert(tonumber(value)) end
    assert(#n==7,'Native hand transform missing')
    assert((vec3(n[1],n[2],n[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native hand differs from IK')
    out[side]=frame.origin+frame.rotation*vec3(n[1],n[2],n[3])
  end
  return out,frame
end
local function checkExpected(label)
  local actual=nativeHands()
  local actor=require('hotw/animatedActor').getFrame()
  local desired=require('hotw/clipIK').debugSkeleton(values,actor.steeringAngle)
  local errors={}
  for _,side in ipairs({'L','R'}) do
    local expected=actor.origin+actor.rotation*vec3(desired[side].wrist)
    errors[side]=(actual[side]-expected):length()
    assert(errors[side]<.002,label..': hand moved off wheel-space calibration')
  end
  result.checks[#result.checks+1]={label=label,errorMeters=errors}
end
function M.onUpdate(dt)
  if not request or result.finished then return end
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    local settings=require('hotw/wheelSettings')
    if stage==0 and elapsed>4 then
      freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
    elseif stage==1 and elapsed-at>20 and be:getPlayerVehicle(0) then
      core_vehicles.replaceVehicle('scintilla',{});nextStage(2)
    elseif stage==2 and elapsed-at>12 and require('hotw/fullBodyRenderer').isDrawing() then
      be:getPlayerVehicle(0):queueLuaCommand("controller.mainController.setGearboxMode('realistic'); electrics.setIgnitionLevel(0); input.event('parkingbrake',1,1); input.event('steering',0,1)")
      nextStage(3)
    elseif stage==3 and elapsed-at>2 then
      local opened=settings.openEditor('arms');session=assert(opened.session,opened.message)
      values=deepcopy(settings.state().values)
      values.arms.position={0,0,0};values.arms.rotation={0,0,0}
      accepted(settings.previewArmEditor(session,values));nextStage(4)
    elseif stage==4 and elapsed-at>1 then
      baseline,baseOrigin=nativeHands();baseOrigin=vec3(baseOrigin.origin)
      checkExpected('neutral body')
      values.arms.position={.18,-.12,.1};values.arms.rotation={12,-18,20}
      accepted(settings.previewArmEditor(session,values));nextStage(5)
    elseif (stage==5 or stage==6) and elapsed-at>1 then
      local hands,frame=nativeHands()
      assert((frame.origin-baseOrigin):length()>.1,'Body position did not change')
      for _,side in ipairs({'L','R'}) do assert((hands[side]-baseline[side]):length()<.002,'Moving body moved a hand away from the wheel') end
      checkExpected(stage==5 and 'body translated and rotated' or 'opposite body adjustment')
      if stage==5 then
        values.arms.position={-.12,.15,-.08};values.arms.rotation={-15,10,-20}
        accepted(settings.previewArmEditor(session,values));nextStage(6)
      else
        accepted(settings.closeEditor(session,true));nextStage(7)
      end
    elseif stage==7 and elapsed-at>1 then
      checkExpected('body saved, hand editor closed')
      local opened=settings.openEditor();session=assert(opened.session,opened.message)
      values=deepcopy(settings.state().values)
      values.L.position[1]=values.L.position[1]+.015
      values.L.position[3]=values.L.position[3]+.01
      accepted(settings.previewEditor(session,values,'L','position'));nextStage(8)
    elseif stage==8 and elapsed-at>1 then
      checkExpected('left hand position after body saved')
      values.R.rotation[1]=values.R.rotation[1]+4
      values.R.rotation[2]=values.R.rotation[2]-3
      values.R.rotation[3]=values.R.rotation[3]+5
      accepted(settings.previewEditor(session,values,'R','rotation'));nextStage(9)
    elseif stage==9 and elapsed-at>1 then
      checkExpected('right hand rotation after body saved')
      values.R.rotation[3]=values.R.rotation[3]+1
      accepted(settings.previewEditor(session,values,'R','rotation'));nextStage(10)
    elseif stage==10 and elapsed-at>1 then
      checkExpected('live rotation preview')
      accepted(settings.closeEditor(session,true));nextStage(11)
    elseif stage==11 and elapsed-at>1 then
      checkExpected('hands saved')
      result.builds=require('hotw/fullBodyRenderer').diagnostics().builds
      be:getPlayerVehicle(0):reset();nextStage(12)
    elseif stage==12 and elapsed-at>3 then
      checkExpected('vehicle reset')
      assert(require('hotw/fullBodyRenderer').diagnostics().builds==result.builds,'Reset recreated the body')
      core_camera.setByName(0,'enhanceddriver');nextStage(13)
    elseif stage==13 and elapsed-at>3 then
      assert(core_camera.getActiveCamName(0)=='enhanceddriver','Enhanced Interior Camera did not activate')
      assert(require('hotw/fullBodyRenderer').diagnostics().interior,'Enhanced camera did not hide head/neck')
      checkExpected('Enhanced Interior Camera')
      result.enhancedInterior=true
      core_camera.setByName(0,'orbit');nextStage(14)
    elseif stage==14 and elapsed-at>2 then
      assert(not require('hotw/fullBodyRenderer').diagnostics().interior,'External camera retained interior visibility')
      checkExpected('external camera restored')
      result.finished=true;result.success=true;result.variant=request.variant;write()
    end
  end)
  if not ok then result.finished=true;result.error=tostring(err);result.stage=stage;write() end
end
return M
