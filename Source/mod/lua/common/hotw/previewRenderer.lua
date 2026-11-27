-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Native animated rig, positioned from a cabin-bound prop reference.
local function newInstance(require,player)
local M={}
local actor=require('hotw/animatedActor')
actor.fullBodyActive=true
local fullBody=require('hotw/fullBodyRenderer')
local actorFailed=false
local owner,pid,anchorWheelPid
local stats={backend='vehicle prop',pose='neutral'}
local meshName='hotw_arms_prop'
function M.hide()
  stats.drawing=false
  actor.hide()
  fullBody.hide()
  if owner and pid then
    local vehicle=be:getObjectByID(owner)
    local prop=vehicle and vehicle:getProp(pid)
    if prop then prop:setVisible(false) end
  end
end
function M.clear() M.hide(); actor.clear(); fullBody.clear(); owner,pid,anchorWheelPid=nil,nil,nil; actorFailed=false end
function M.reset(vehicleId)
  if vehicleId==nil or vehicleId==owner then
    -- Refresh prop bindings while retaining the seat binding and loaded DAE.
    M.hide(); fullBody.reset(vehicleId); pid,anchorWheelPid=nil,nil; actorFailed=false
  end
end
function M.vehicleSwitched(oldId,newId,who)
  if who~=nil and who~=player then return end
  if oldId==owner and newId~=owner then M.hide(); fullBody.detach(); owner,pid,anchorWheelPid=nil,nil,nil; actorFailed=false end
end
function M.load() M.clear() end
function M.inject(_,objID,vehicle)
  require('hotw/shifterTarget').prepare(vehicle)
  require('hotw/legacySeats').prepare(vehicle)
  if not vehicle.props then return end
  local splitPaddles=require('hotw/paddleMeshes').prepare(vehicle)
  local nextId=0
  for key,p in pairs(vehicle.props) do
    if p.mesh==meshName then return end
    if type(key)=='number' then nextId=math.max(nextId,key+1) end
  end
  local wheel=require('hotw/wheelSelector').select(vehicle.props,false)
  if not wheel then return end
  local p=deepcopy(wheel)
  -- This anchor has no static driver mesh that could reappear after exit.
  -- Retain the wheel's neutral transform and spin axis. The animated driver
  -- builds an upright wheel frame from these, independent of mesh conventions.
  p.hotwSteeringAxis=deepcopy(wheel.rotation or {x=0,y=1,z=0})
  p.mesh=meshName; p.originalMesh=nil; p.pid=nil; p.slotID=nil; p.cid=nextId
  p.func='hotw_neutral'; p.rotation={x=0,y=0,z=0}
  p.min=0; p.max=0; p.offset=0; p.multiplier=0
  vehicle.props[nextId]=p
  local signal=deepcopy(p)
  signal.hotwSteeringAxis=nil;signal.hotwReplaySignal=1
  signal.cid=nextId+1;signal.func='hotwShiftReplay';signal.hidden=true
  vehicle.props[nextId+1]=signal
  local horn=deepcopy(signal)
  horn.hotwReplaySignal=nil;horn.hotwHornSignal=1;horn.cid=nextId+2
  horn.func='horn';horn.min=0;horn.max=1
  vehicle.props[nextId+2]=horn
  local handbrake=deepcopy(horn)
  handbrake.hotwHornSignal=nil;handbrake.hotwHandbrakeSignal=1;handbrake.cid=nextId+3
  handbrake.func='parkingbrake'
  vehicle.props[nextId+3]=handbrake
  local brakeInput=deepcopy(handbrake)
  brakeInput.hotwHandbrakeSignal=2;brakeInput.cid=nextId+4
  brakeInput.func='hotwHandbrakeHeld'
  vehicle.props[nextId+4]=brakeInput
  -- Use a private mesh-directory list; the loader's list also belongs to
  -- the JBeam cache and must contain only preloaded JBeam directories.
  local meshDirectories={}
  local hasHotw=false
  for _,directory in ipairs(vehicle.directoriesLoaded or {}) do
    meshDirectories[#meshDirectories+1]=directory
    if directory=='/hotw/' then hasHotw=true end
  end
  if not hasHotw then meshDirectories[#meshDirectories+1]='/hotw/' end
  if splitPaddles then meshDirectories[#meshDirectories+1]=require('hotw/paddleMeshes').directory()end
  vehicle.directoriesLoaded=meshDirectories
  loadJsonMaterialsFile('/hotw/anchor.materials.json')
end
function M.draw(vehicle,data,rotation,center,profile,visible,steering,dt,dtReal)
  local current=vehicle:getID()
  if current~=owner then M.hide(); fullBody.detach(); pid,anchorWheelPid=nil,nil; actorFailed=false end
  owner=current
  pid=nil
  local binding
  for _,p in pairs(data.props or {}) do
    if (p.originalMesh or p.mesh)==meshName and not p.hotwReplaySignal and not p.hotwHornSignal and not p.hotwHandbrakeSignal then pid=p.pid; binding=p; break end
  end
  if not pid then
    fullBody.hide()
    stats.drawing=false; stats.status='Reload the vehicle to attach the arms prop.'
    return false
  end
  local prop=vehicle:getProp(pid)
  if prop then
    local wheel=require('hotw/wheelSelector').select(data.props,true)
    local wheelObj=wheel and vehicle:getProp(wheel.pid)
    if wheelObj and anchorWheelPid~=wheel.pid then
      -- Without an explicit JBeam baseTranslationGlobal the engine derives
      -- the pivot from the source mesh. Our neutral mesh has another origin.
      -- Copy the resolved source pivot, including node transforms, once per
      -- binding; keep the same rigid/elastic mode and all authored offsets.
      local anchor=wheelObj:getBaseTranslationGlobal()
      if wheel.baseTranslationGlobalRigid then prop:setBaseTranslationGlobalRigid(anchor)
      elseif wheel.baseTranslationGlobalElastic then prop:setBaseTranslationGlobalElastic(anchor)
      else prop:setBaseTranslationGlobal(anchor) end
      anchorWheelPid=wheel.pid
    end
    prop:setAlpha(0) -- Vehicle props.lua restores visibility every physics update.
  end
  if prop then
    if not actorFailed then
      local ok,position,angle=pcall(function()
        local active,editing
        if steering and steering.wheelKey then
          local wheelSettings=require('hotw/wheelSettings')
          active=wheelSettings.activate(steering.wheelKey,tostring(data.vehicleDirectory or ''),vehicle:getID())
          editing=wheelSettings.currentEditorConfig()
          actor.fullBodyActive=true
          actor.setAsset(active,editing)
        end
        local values=require('hotw/wheelSettings').currentValues()
        actor.fullBodyActive=true
        local phase,angle=actor.draw(vehicle,prop,rotation,profile,visible,steering,values and values.arms,binding.hotwSteeringAxis,binding)
        if active and visible and phase then
          fullBody.draw(vehicle,data,prop,binding.hotwSteeringAxis,active,values and values.arms,phase,editing,dt,dtReal,binding.hotwWheelUpLocal)
        end
        return phase,angle
      end)
      actorFailed=not ok
      if not ok then actor.clear(); fullBody.clear(); log('E','hotw','Animated actor failed: '..tostring(position))
      else stats.backend='native rig animation'; stats.pose='hotw_steer'; stats.clipPosition=position; stats.angle=angle end
    end
    if actorFailed then stats.backend='unavailable'; stats.pose='none' end
    prop:setVisible(false)
  end
  stats.drawing=visible==true and prop~=nil and not actorFailed
  stats.status=actorFailed and 'Static fallback: native animation failed' or 'Native steering clip active'
  return prop~=nil and not actorFailed
end
function M.diagnostics() stats.fullBody=fullBody.diagnostics(); return stats end
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
