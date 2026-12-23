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
local anchorProps,anchorBinding,anchorIndex
local stats={backend='vehicle prop',pose='neutral'}
local meshName='hotw_arms_prop'
local function clearPropBinding()
  pid,anchorWheelPid,anchorProps,anchorBinding,anchorIndex=nil,nil,nil,nil,nil
  actorFailed=false
end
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
function M.clear() M.hide(); actor.clear(); fullBody.clear(); owner=nil; clearPropBinding() end
function M.reset(vehicleId)
  if vehicleId==nil or vehicleId==owner then
    -- Refresh prop bindings while retaining the seat binding and loaded DAE.
    M.hide(); fullBody.reset(vehicleId); clearPropBinding()
  end
end
function M.vehicleSwitched(oldId,newId,who)
  if who~=nil and who~=player then return end
  if oldId==owner and newId~=owner then M.hide(); fullBody.detach(); owner=nil; clearPropBinding() end
end
function M.load() M.clear() end
function M.inject(_,objID,vehicle)
  require('hotw/shifterTarget').prepare(vehicle)
  require('hotw/legacySeats').prepare(vehicle)
  local refs=vehicle.refNodes and vehicle.refNodes[0]
  if not vehicle.props and not refs then return end
  vehicle.props=vehicle.props or {}
  local splitPaddles=require('hotw/paddleMeshes').prepare(vehicle)
  local nextId=0
  for key,p in pairs(vehicle.props) do
    if p.mesh==meshName then return end
    if type(key)=='number' then nextId=math.max(nextId,key+1) end
  end
  local wheel=require('hotw/wheelSelector').select(vehicle.props,false)
  if not wheel and not (refs and refs.ref and refs.left and refs.back) then return end
  local p=wheel and deepcopy(wheel) or {idRef=refs.ref,idX=refs.left,idY=refs.back,translation={x=0,y=0,z=0}}
  -- This anchor has no static driver mesh that could reappear after exit.
  -- Retain the wheel's neutral transform and spin axis. The animated driver
  -- builds an upright wheel frame from these, independent of mesh conventions.
  p.hotwSteeringAxis=wheel and deepcopy(wheel.rotation or {x=0,y=1,z=0})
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
  local present={}
  for _,prop in pairs(vehicle.props)do
    if prop.func and not prop.disabled then present[prop.func:gsub('_input$','')]=true end
  end
  for _,kind in ipairs({'steering','throttle','brake','clutch'})do
    if not present[kind] then
      local input=deepcopy(horn)
      nextId=nextId+1
      input.cid=nextId+4;input.func=kind;input.hotwHornSignal=nil;input.hotwControlSignal=kind
      if kind=='steering' then input.min=-1000;input.max=1000 end
      vehicle.props[input.cid]=input
    end
  end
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
function M.draw(vehicle,data,rotation,center,profile,visible,steering,dt,dtReal,manualPoint,manualWheel)
  local current=vehicle:getID()
  if current~=owner then
    M.hide();fullBody.detach()
    clearPropBinding()
  end
  owner=current
  local props=data.props
  if props~=anchorProps or not anchorBinding or props[anchorIndex]~=anchorBinding then
    anchorProps,anchorBinding,anchorIndex=props,nil,nil
    if props then
      for index,p in pairs(props)do
        if (p.originalMesh or p.mesh)==meshName and not p.hotwReplaySignal and not p.hotwHornSignal and not p.hotwHandbrakeSignal and not p.hotwControlSignal then
          anchorBinding,anchorIndex=p,index
          break
        end
      end
    end
  end
  local binding=anchorBinding
  pid=binding and binding.pid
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
    if prop.setAlpha then prop:setAlpha(0) end -- Vehicle props.lua restores visibility every physics update.
    require('hotw/propSignals').ensureVehicleStream(vehicle)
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
        local reference=prop
        local axis=binding.hotwSteeringAxis
        local wheelUp=binding.hotwWheelUpLocal
        local referenceBinding=binding
        if manualPoint then
          referenceBinding=nil
          -- Use the chosen pivot. When it belongs to a steering prop, recover
          -- its wheel plane from its spin axis instead of inheriting its roll.
          local selected=manualWheel and vehicle:getProp(manualWheel.pid)
          local live=selected and selected:getLiveTransformWorld()
          if live then
            axis=manualWheel.rotation or axis
            wheelUp=nil
          else
            live=prop:getLiveTransformWorld()
            if not axis then
              live=MatrixF(true)
              for i=0,2 do live:setColumn(i,rotation*vec3(i==0 and 1 or 0,i==1 and 1 or 0,i==2 and 1 or 0)) end
            end
          end
          live:setColumn(3,manualPoint-vehicle:getPosition())
          reference={getLiveTransformWorld=function()return live end}
        end
        local phase,angle=actor.draw(vehicle,reference,rotation,profile,visible,steering,values and values.arms,axis,referenceBinding)
        if active and visible and phase then
          if not manualPoint then wheelUp=binding.hotwWheelUpLocal end
          fullBody.draw(vehicle,data,reference,axis,active,values and values.arms,phase,editing,dt,dtReal,wheelUp)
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
