-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
local function newInstance(require,player)
local M={}
local shifts=require('hotw/shiftAnimation')
local picker=require('hotw/targetPicker')
local settings=require('hotw/leverSettings').handbrake
local timing=shifts.leverTiming
local owner,binding,lever,signal,heldSignal,side,contacts,pedalProps
local manualTarget,manualSide
local lastInput,wasHeld,stage,phase,hold
local replayTime,replayFile
local pose={L={},R={}}

local function mechanical(name)
  if name:find('pedal') or name:find('switch') or name:find('button') or name:find('rod')
    or name:find('boot') or name:find('mount') or name:find('housing') or name:find('cable')
    or name:find('cover') or name:find('light') then return false end
  return name:find('hand_?brake') or name:find('parking_?brake') or name:find('pbrake')
    or name:find('hb_lever',1,true) or name:find('hb_knob',1,true)
end

local function point(vehicle,definition)
  local prop=definition and vehicle:getProp(definition.pid)
  if not prop then return end
  local transform=prop:getLiveTransformWorld()
  local origin=transform and transform:getColumn(3)
  if not origin or not (math.abs(origin.x)<100 and math.abs(origin.y)<100 and math.abs(origin.z)<100) then return end
  local offset=contacts[definition.originalMesh or definition.mesh]
  if offset then
    for axis=0,2 do origin=origin+transform:getColumn(axis)*offset[axis+1] end
  end
  return origin+vehicle:getPosition()
end

local function clearGesture()
  stage,phase,hold=nil,0,0
  pose.L.clip,pose.R.clip,pose.target,pose.contactError=nil,nil,nil,nil
end

function M.reset()
  owner,binding,lever,signal,heldSignal,side,lastInput,wasHeld=nil,nil,nil,nil,nil,nil,nil,nil
  manualTarget,manualSide=nil,nil
  replayTime,replayFile=nil,nil
  clearGesture()
  settings.detach()
end

function M.bind(vehicle,data,wheelOrigin)
  local id=vehicle:getID()
  local manual,assignedSide=picker.get(data,'handbrake')
  if owner==id and binding==data and manualTarget==manual and manualSide==assignedSide and (not manual or lever) then return end
  M.reset()
  owner,binding,manualTarget,manualSide=id,data,manual,assignedSide
  if not contacts then
    local catalog=jsonReadFile('/hotw/handbrakeContacts.json') or {}
    contacts,pedalProps=catalog.props or {},catalog.pedals or {}
  end
  local bestRank,bestName=-1,''
  local contact
  for _,prop in pairs(data.props or {})do
    local mesh=prop.originalMesh or prop.mesh or ''
    if prop.hotwHandbrakeSignal==1 then
      signal=prop.pid
    elseif prop.hotwHandbrakeSignal==2 then
      heldSignal=prop.pid
    elseif not manual and prop.pid~=nil and not prop.disabled and not prop.hidden then
      local name=mesh:lower()
      local usesBrake=prop.func=='parkingbrake' or prop.func=='parkingbrake_input'
      if usesBrake and not pedalProps[name] and (contacts[mesh] or mechanical(name)) then
        local rank=(name:find('knob',1,true) and 4 or 0)+(contacts[mesh] and 2 or 0)
        if rank>bestRank or (rank==bestRank and mesh<bestName) then
          local position=point(vehicle,prop)
          if position then
            local delta=position-wheelOrigin
            local forward,up=vehicle:getDirectionVector(),vehicle:getDirectionVectorUp()
            -- Unnamed pedal variants are forward of the wheel and down in the footwell.
            if delta:dot(forward)<.18 or delta:dot(up)>-.32 then
              lever,contact,bestRank,bestName=prop,position,rank,mesh
            end
          end
        end
      end
    end
  end
  if manual then
    contact=picker.position(vehicle,manual)
    if contact then lever=manual.definition;bestName=picker.key(data,manual) end
  end
  if lever then
    local right=vehicle:getDirectionVector():cross(vehicle:getDirectionVectorUp())
    side=assignedSide or ((contact-wheelOrigin):dot(right)<0 and 'L' or 'R')
    settings.bind(bestName,id,side)
  end
end

function M.hasLever() return lever~=nil end

local function sample(vehicle,pid,func)
  local prop=pid~=nil and vehicle:getProp(pid)
  local value=require('hotw/propSignals').getValue(vehicle,prop,func)
  if value and value==value and math.abs(value)<math.huge then return math.max(0,math.min(1,value)) end
end

local function replayDelta(dt)
  local replay=core_replay and core_replay.state
  if replay and replay.state=='playback' then
    local now=replay.framePositionSeconds or replay.positionSeconds
    local delta=type(now)=='number' and replayTime and now-replayTime
    local changed=not delta or delta~=delta or delta<0 or delta>math.max(.25,dt*4) or replayFile~=replay.loadedFile
    replayTime,replayFile=now,replay.loadedFile
    return (changed or replay.paused) and 0 or delta,changed
  end
  local changed=replayTime~=nil
  replayTime,replayFile=nil,nil
  return dt,changed
end

function M.step(vehicle,dt,editing,enabled,origin,inverse,cabin,showTarget)
  if not lever then return end
  dt=dt or 0
  local discontinuity
  dt,discontinuity=replayDelta(dt)
  local value=sample(vehicle,signal or lever.pid,'parkingbrake')
  local held=(sample(vehicle,heldSignal,'hotwHandbrakeHeld') or 0)>=.04
  local pressed=held and wasHeld==false
  local released=wasHeld and not held
  wasHeld=held
  lastInput=value
  if settings.editing() then
    stage,phase,hold='editor',1,0
  elseif editing or enabled==false or discontinuity then
    clearGesture()
  else
    if stage=='editor' then stage=held and 'hold' or 'return' end
    if pressed then
      stage=phase==1 and 'hold' or 'reach'
      hold=timing.hold
    end
    -- Release the grip on button-up even when smart parking keeps the prop
    -- latched. An apply/release before contact still gets a short gesture.
    if released and stage=='hold' then hold=0 end
    local remaining=math.max(0,math.min(dt,.5))
    if stage=='reach' then
      local used=math.min(remaining,(1-phase)*timing.reach)
      phase=math.min(1,phase+used/timing.reach)
      remaining=remaining-used
      if phase>=1-1e-8 then stage,phase='hold',1 end
    end
    if stage=='hold' and not held then
      local used=math.min(remaining,hold)
      hold=hold-used
      remaining=remaining-used
      if hold<=1e-8 then stage='return' end
    end
    if stage=='return' then
      phase=math.max(0,phase-remaining/timing.release)
      if phase<=1e-8 then clearGesture() end
    end
  end
  if not stage and not showTarget then pose.target=nil;return end
  local contact
  local preview=settings.editing() and picker.pending(binding,'handbrake',player)
  if preview or manualTarget then contact=picker.position(vehicle,preview or manualTarget)
  else contact=point(vehicle,lever)end
  if not contact then clearGesture();return end
  pose.contactError=nil
  shifts.setLeverContact(pose,contact,origin,inverse,cabin,settings.current())
  pose.gripTarget=pose.rawTarget
  if not stage then return end
  local hand=pose[side]
  hand.clip,hand.transition,hand.posePhase='lever',phase,.5
  return pose
end

function M.diagnostics()
  return {available=lever~=nil,mesh=lever and (lever.originalMesh or lever.mesh),side=side,
    stage=stage,transition=phase,weight=phase,input=lastInput,held=wasHeld==true,target=pose.target,contactError=pose.contactError}
end

return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
