-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Development-only suspended-cab regression; personal files are restored by
-- Run-HandAnchorValidation.ps1. No vehicle definitions are modified.
local M={}
M.dependencies={'hotw'}
local request,elapsed,at,stage=nil,0,0,0
local result={finished=false,success=false,samples=0,maxPositionError=0,maxAxisError=0,maxRelativeTravel=0,maxSeatPitch=0}
local initial,initialAxes,initialChassis,initialSeatForward
local initialHands,initialPivot
local function nextStage(n) stage=n;at=elapsed end
local function write() jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true) end
function M.onExtensionLoaded()
  local path='/settings/hotw_hand_anchor_request.json'
  request=jsonReadFile(path);FS:removeFile(path)
  if not request or not request.expires or request.expires<os.time() then request=nil end
end
local function sample()
  local vehicle=assert(be:getPlayerVehicle(0))
  local renderer=require('hotw/fullBodyRenderer')
  assert(renderer.isDrawing(),'No driver in the truck')
  local anchor=require('hotw/seatAnchor').diagnostics()
  assert(anchor.kind=='seat nodes','Truck still uses the chassis anchor')
  local ref=anchor.reference
  local origin=vehicle:getNodePosition(ref.ref)
  local left=vehicle:getNodePosition(ref.left)-origin
  local back=vehicle:getNodePosition(ref.back)-origin
  local orientation=quatFromDir(back,left:cross(back))
  local actor=assert(scenetree.findObject('hotwFullBodyDriver'))
  local localBody=orientation:inversed()*(actor:getPosition()-vehicle:getPosition()-origin)
  local actorRotation=quat(actor:getTransform():toQuatF())
  local chassis=quatFromDir(vehicle:getDirectionVector(),vehicle:getDirectionVectorUp())
  local chassisPosition=chassis:inversed()*(actor:getPosition()-vehicle:getPosition())
  local relativeForward=chassis:inversed()*back:normalized()
  local axes={}
  for i=0,2 do
    local axis=vec3(i==0 and 1 or 0,i==1 and 1 or 0,i==2 and 1 or 0)
    axes[i+1]=orientation:inversed()*(actorRotation*axis)
  end
  if not initial then
    initial,initialAxes,initialChassis,initialSeatForward=vec3(localBody),axes,chassisPosition,relativeForward
    result.reference=ref
    result.initialBody={localBody.x,localBody.y,localBody.z}
    result.builds=renderer.diagnostics().builds
    local settings=require('hotw/wheelSettings')
    local values=settings.currentValues()
    local body=jsonReadFile('/hotw/bodyDefaults.json').vehicles['/vehicles/percheron/']
    local defaults=jsonReadFile('/hotw/handsDefaults.json');local hands=(defaults.wheels or defaults).percheron_steer
    result.bodyCalibration=deepcopy(values.arms)
    result.expectedBodyCalibration=body
    for _,field in ipairs({'position','rotation'}) do for i=1,3 do
      assert(math.abs(values.arms[field][i]-body[field][i])<1e-5,'Author body calibration changed')
      for _,side in ipairs({'L','R'}) do assert(math.abs(values[side][field][i]-hands[side][field][i])<1e-5,'Author hand calibration changed') end
    end end
  end
  result.maxPositionError=math.max(result.maxPositionError,(localBody-initial):length())
  for i=1,3 do result.maxAxisError=math.max(result.maxAxisError,(axes[i]-initialAxes[i]):length()) end
  result.maxRelativeTravel=math.max(result.maxRelativeTravel,(chassisPosition-initialChassis):length())
  result.maxSeatPitch=math.max(result.maxSeatPitch,math.deg(math.acos(math.max(-1,math.min(1,relativeForward:dot(initialSeatForward))))))
  assert(result.maxPositionError<.002,'Body slid relative to the seat')
  assert(result.maxAxisError<.003,'Body rotation detached from the seat')
  local diag=renderer.diagnostics()
  assert(diag.builds==result.builds,'Cabin movement rebuilt the character')
  local data=core_vehicle_manager.getVehicleData(vehicle:getID()).vdata
  local wheel=require('hotw/wheelSelector').select(data.props,true)
  local wheelMatrix=vehicle:getProp(wheel.pid):getLiveTransformWorld()
  local wheelOrigin=vehicle:getPosition()+wheelMatrix:getColumn(3)
  local wheelInverse=quat(wheelMatrix:toQuatF()):inversed()
  initialHands=initialHands or {}
  result.maxGripDrift=result.maxGripDrift or {L=0,R=0}
  for _,entry in pairs(data.props) do if (entry.originalMesh or entry.mesh)=='hotw_arms_prop' then
    local helper=vehicle:getProp(entry.pid):getLiveTransformWorld()
    local pivot=wheelInverse*(helper:getColumn(3)-wheelMatrix:getColumn(3))
    initialPivot=initialPivot or vec3(pivot)
    result.maxHelperPivotDrift=math.max(result.maxHelperPivotDrift or 0,(pivot-initialPivot):length())
  end end
  for _,side in ipairs({'L','R'}) do
    local foot=diag.feet[side]
    if foot.target then assert((vec3(foot.contact)-vec3(foot.target)):length()<.002,'Foot left its pedal') end
    local raw,expected=renderer.getNativeHand(side)
    local n={};for value in raw:gmatch('%S+') do n[#n+1]=assert(tonumber(value)) end
    assert((vec3(n[1],n[2],n[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native hand lost IK pose')
    local wrist=actor:getPosition()+actorRotation*vec3(n[1],n[2],n[3])
    local grip=wheelInverse*(wrist-wheelOrigin)
    initialHands[side]=initialHands[side] or vec3(grip)
    result.maxGripDrift[side]=math.max(result.maxGripDrift[side],(grip-initialHands[side]):length())
  end
  result.samples=result.samples+1
end
function M.onUpdate(dt)
  if not request or result.finished then return end
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    if stage==0 and elapsed>4 then
      freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
    elseif stage==1 and elapsed-at>18 and be:getPlayerVehicle(0) then
      core_vehicles.replaceVehicle('percheron',{});nextStage(2)
    elseif stage==2 and elapsed-at>12 then
      assert(require('hotw/fullBodyRenderer').isDrawing())
      be:getPlayerVehicle(0):queueLuaCommand("controller.mainController.setGearboxMode('realistic'); input.event('parkingbrake',0,1); input.event('throttle',0,1); input.event('brake',0,1)")
      simTimeAuthority.clearPauseStack();be:setPhysicsRunning(true);nextStage(3)
    elseif stage==3 and elapsed-at>2 then
      local v=be:getPlayerVehicle(0);local velocity=v:getDirectionVector()*18
      v:applyClusterVelocityScaleAdd(v:getRefNodeId(),0,velocity.x,velocity.y,velocity.z)
      nextStage(4)
    elseif stage==4 then
      if elapsed-at>2 then
        be:getPlayerVehicle(0):queueLuaCommand("input.event('brake',1,1); input.event('steering',0,1)");nextStage(5)
      end
    elseif stage==5 then
      if elapsed-at>4 then
        be:getPlayerVehicle(0):queueLuaCommand("input.event('brake',0,1); input.event('steering',0,1)");nextStage(6)
      end
    elseif stage==6 then
      if elapsed-at>3 then
        assert(result.maxRelativeTravel>.003,'Test did not excite the cabin/seat suspension')
        assert(result.maxGripDrift.L<.0003 and result.maxGripDrift.R<.0003,'Hands shook relative to the physical steering wheel')
        result.finished=true;result.success=true;result.variant=request.variant;write()
      end
    end
    if elapsed>160 then error('Suspended seat regression timed out at stage '..stage) end
  end)
  if not ok then result.finished=true;result.error=tostring(err);result.stage=stage;write() end
end
function M.onPreRender()
  if request and not result.finished and stage>=3 and stage<=6 then
    local ok,err=pcall(sample)
    if not ok then result.finished=true;result.error=tostring(err);result.stage=stage;write() end
  end
end
return M
