-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Development-only Bolide regression using the user's lowered-body fixture.
local M={}
local request,stage,elapsed,at=nil,0,0,0
local active=false
local last={}
local result={finished=false,success=false,samples=0,checkedSteps=0,maxElbowStepM=0,maxHandErrorM=0}
local function write() jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true) end
function M.onExtensionLoaded()
  local path='/settings/hotw_hand_anchor_request.json'
  request=jsonReadFile(path);FS:removeFile(path)
  if not request or not request.expires or request.expires<os.time() then request=nil end
end
local function nextStage(n) stage=n;at=elapsed end
local function failure(err)
  active=false;result.finished=true;result.error=tostring(err);result.stage=stage;write()
end
function M.onPreRender()
  if not active then return end
  local ok,err=pcall(function()
    local renderer=require('hotw/fullBodyRenderer')
    local actor=require('hotw/animatedActor').getFrame()
    assert(renderer.isDrawing() and actor,'Driver stopped drawing')
    for _,side in ipairs({'L','R'}) do
      local raw,pose=renderer.getNativeElbow(side)
      local n={};for v in raw:gmatch('%S+') do n[#n+1]=assert(tonumber(v)) end
      assert(#n==7,'Missing native elbow')
      local position=vec3(n[1],n[2],n[3])
      assert((position-vec3(pose[4],pose[8],pose[12])):length()<.002,'Native elbow differs from IK')
      local h,w=renderer.getNativeHand(side)
      local p={};for v in h:gmatch('%S+') do p[#p+1]=assert(tonumber(v)) end
      local error=(vec3(p[1],p[2],p[3])-vec3(w[4],w[8],w[12])):length()
      result.maxHandErrorM=math.max(result.maxHandErrorM,error)
      assert(error<.002,'Native hand differs from IK')
      local previous=last[side]
      if previous then
        local degrees=math.abs(actor.steeringAngle-previous.angle)
        local step=(position-previous.position):length()
        result.maxElbowStepM=math.max(result.maxElbowStepM,step)
        if degrees>=.02 and degrees<2 then
          result.checkedSteps=result.checkedSteps+1
          assert(step<.01+.022*degrees,string.format('%s elbow jumped %.4f m over %.3f degrees at %.3f',side,step,degrees,actor.steeringAngle))
        end
      end
      last[side]={position=position,angle=actor.steeringAngle}
    end
    result.samples=result.samples+1
  end)
  if not ok then failure(err) end
end
function M.onUpdate(dt)
  if not request or result.finished then return end
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    if stage==0 and elapsed>4 then
      freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
    elseif stage==1 and elapsed-at>20 and be:getPlayerVehicle(0) then
      core_vehicles.replaceVehicle('bolide',{config='vehicles/bolide/350.pc'});nextStage(2)
    elseif stage==2 and elapsed-at>12 and require('hotw/fullBodyRenderer').isDrawing() then
      local settings=require('hotw/wheelSettings')
      local state=settings.state();assert(state.key=='bolide_steer','Wrong test wheel: '..tostring(state.key))
      local values=assert(jsonReadFile('/hotw/testing/bolide_lowered_body.json'))
      local applied=settings.apply(state.key,values,false);assert(applied.success,applied.message)
      be:getPlayerVehicle(0):queueLuaCommand("controller.mainController.setGearboxMode('realistic'); electrics.setIgnitionLevel(0); input.event('parkingbrake',1,1); input.event('steering',0,1)")
      result.wheel=state.key;result.body=values.arms;nextStage(3)
    elseif stage==3 and elapsed-at>5 then
      local renderer=require('hotw/fullBodyRenderer')
      local _,frame=renderer.getDebugSkeleton()
      assert((require('hotw/animatedActor').getFrame().origin-frame.origin):length()>.08,'Saved lowered body did not apply')
      active=true;nextStage(4)
    elseif stage==4 then
      local t=elapsed-at;local slot=math.floor(t*20)
      if slot~=result.lastSlot then
        result.lastSlot=slot
        be:getPlayerVehicle(0):queueLuaCommand(string.format("input.event('steering',%.8f,1)",math.sin(t*math.pi/20)*.95))
      end
      if t>=40 then
        active=false;assert(result.checkedSteps>300,'Insufficient fine steering samples')
        result.builds=require('hotw/fullBodyRenderer').diagnostics().builds
        be:getPlayerVehicle(0):reset();nextStage(5)
      end
    elseif stage==5 and elapsed-at>3 then
      assert(require('hotw/fullBodyRenderer').isDrawing(),'Reset hid body')
      assert(require('hotw/fullBodyRenderer').diagnostics().builds==result.builds,'Reset recreated body')
      result.finished=true;result.success=true;result.variant=request.variant;write()
    end
  end)
  if not ok then failure(err) end
end
return M
