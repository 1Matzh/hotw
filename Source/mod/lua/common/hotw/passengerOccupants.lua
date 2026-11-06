-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local active={}
local visibility={}
local function renderMask(vehicle,value,hidden)
  if not vehicle.setMeshHiddenInRenderView then return end
  for _,mesh in ipairs(value.meshes or {})do
    for view=0,7 do vehicle:setMeshHiddenInRenderView(mesh,view,hidden)end
  end
end
function M.cameraChanged()
  for id,seats in pairs(active)do
    local vehicle=be:getObjectByID(id)
    if vehicle then for _,value in pairs(seats)do if value.masked then renderMask(vehicle,value,true)end end end
  end
end
function M.invalidate()
  for _,seats in pairs(active)do for _,value in pairs(seats)do value.valid=false end end
  for _,value in pairs(visibility)do value.dirty=true end
end
function M.setEnabled(vehicle,enabled)
  local native=gameplay_seatOccupants
  if not(native and native.setVehicleOccupantsEnabledOverride)then return end
  local id=vehicle:getID();local value=visibility[id]
  if value and value.enabled==enabled and not value.dirty then return end
  -- Replays can restore mesh visibility independently of seat occupancy.
  -- Refresh this vehicle only at activation, option changes and replay seeks.
  if value and value.dirty then native.setVehicleOccupantsEnabledOverride(id,nil)end
  native.setVehicleOccupantsEnabledOverride(id,enabled)
  visibility[id]={enabled=enabled}
end
local function find(native,id,seatId)
  for _,seat in ipairs(native.getSeats(id))do if seat.seatId==seatId then return seat end end
end
local function matches(claim,seat)
  return claim and seat and seat.occupantType=='dummy'and seat.weight==claim.weight and seat.color==claim.color
end
local function same(value,seat)
  return seat and value.occupied==seat.occupied and value.kind==seat.occupantType
    and value.player==seat.player and value.weight==seat.weight and value.color==seat.color
end
local function remember(value,seat)
  value.occupied,value.kind,value.player=seat.occupied,seat.occupantType,seat.player
  value.weight,value.color=seat.weight,seat.color
  value.valid=true
end
function M.update(vehicle,seat,visible,data)
  if seat.legacy then return end
  local native=gameplay_seatOccupants
  if not(native and native.getSeats and native.setDummyOccupant and native.clearDummyOccupant)then return end
  local id=vehicle:getID();local seats=active[id]
  local value=seats and seats[seat.id]
  if value and value.valid and value.visible==visible then return end
  local current=find(native,id,seat.id)
  if not current then return end
  seats=seats or {};active[id]=seats
  value=value or {};seats[seat.id]=value;value.visible=visible
  if data and seat.partPath and(value.data~=data or value.path~=seat.partPath)then
    value.data,value.path,value.meshes=data,seat.partPath,{}
    for _,list in ipairs({data.props or {},data.flexbodies or {}})do for _,mesh in pairs(list)do
      local kind=mesh.originalMesh or mesh.mesh
      if mesh.partPath==seat.partPath and(kind=='character_head'or kind=='character_torso')then value.meshes[#value.meshes+1]=mesh.mesh end
    end end
  end
  -- Native players keep their own occupancy. Only the local player's driver
  -- binding uses the explicit unseated-presence API in officialDriver.
  if not current.occupied and visible then
    if native.setDummyOccupant(id,seat.id)then
      current=assert(find(native,id,seat.id),'Passenger seat disappeared')
      value.claim={weight=current.weight,color=current.color}
    end
  elseif current.occupantType=='dummy'and not visible then
    native.clearDummyOccupant(id,seat.id)
    current=find(native,id,seat.id)or {occupied=false};value.claim=nil
  end
  remember(value,current)
  value.masked=not visible and current.occupantType~='player'
  if current.occupantType~='player'then renderMask(vehicle,value,value.masked)end
end
function M.ensure(vehicle,seat)return M.update(vehicle,seat,true)end
function M.refresh(id,entries)
  local seats=active[id];if not seats then return end
  for name,value in pairs(seats)do
    local current;for _,seat in ipairs(entries)do if seat.seatId==name then current=seat;break end end
    if not same(value,current)then
      value.valid=false
      if current and current.occupantType=='player'then value.masked=false end
      if value.claim and not matches(value.claim,current)then value.claim=nil end
    end
  end
end
function M.release(id,name)
  local seats=active[id];local value=seats and seats[name]
  if not value then return end
  seats[name]=nil
  local native=gameplay_seatOccupants
  local vehicle=be and be.getObjectByID and be:getObjectByID(id)
  if vehicle and value.masked then renderMask(vehicle,value,false)end
  if value.claim and native and native.getSeats and native.clearDummyOccupant then
    if matches(value.claim,find(native,id,name))then native.clearDummyOccupant(id,name)end
  end
  if not next(seats)then active[id]=nil end
end
function M.clear(vehicleId)
  local ids={};for id in pairs(active)do if not vehicleId or id==vehicleId then ids[id]=true end end
  for id in pairs(visibility)do if not vehicleId or id==vehicleId then ids[id]=true end end
  for id in pairs(ids)do
    local names={};for name in pairs(active[id]or {})do names[#names+1]=name end
    for _,name in ipairs(names)do M.release(id,name)end
    if visibility[id]then
      visibility[id]=nil
      local native=gameplay_seatOccupants
      if native and native.setVehicleOccupantsEnabledOverride then native.setVehicleOccupantsEnabledOverride(id,nil)end
    end
  end
end
return M
