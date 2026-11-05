-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local hidden={}
local function suppress(vehicle,entry)
  for mesh in pairs(entry.meshes)do
    local alpha=vehicle:getMeshAlpha(mesh)
    if alpha~=0 then entry.meshes[mesh]=alpha;vehicle:setMeshAlpha(0,mesh)end
  end
end
function M.restore(vehicleId,seatId)
  local seats=hidden[vehicleId];local entry=seats and seats[seatId]
  if not entry then return end
  local vehicle=be:getObjectByID(vehicleId)
  seats[seatId]=nil
  if vehicle then
    local enabled=settings.getValue('enableSeatOccupants',true)~=false
    local native=gameplay_seatOccupants
    if native and native.getSeats then for _,seat in ipairs(native.getSeats(vehicleId))do
      if seat.seatId==seatId and not seat.occupied then enabled=false;break end
    end end
    for mesh,alpha in pairs(entry.meshes)do
      if vehicle:getMeshAlpha(mesh)==0 then vehicle:setMeshAlpha(enabled and alpha or 0,mesh)end
    end
    local presence=native and native.getPlayerPresence and native.getPlayerPresence(0)
    if presence and presence.vehicleId==vehicleId and native.onCameraChanged then native.onCameraChanged(0,nil,vehicleId)end
    for _,other in pairs(seats)do suppress(vehicle,other)end
  end
  if not next(seats)then hidden[vehicleId]=nil end
end
function M.update(vehicle,data,seat,visible)
  local id=vehicle:getID()
  if not visible or not seat.partPath then M.restore(id,seat.id);return end
  local seats=hidden[id];local entry=seats and seats[seat.id]
  if entry and entry.data~=data then M.restore(id,seat.id);entry=nil end
  if not entry then
    seats=hidden[id]or {};hidden[id]=seats
    entry={data=data,meshes={}};seats[seat.id]=entry
    for _,list in ipairs({data.flexbodies or {},data.props or {}})do for _,mesh in pairs(list)do
      local kind=mesh.originalMesh or mesh.mesh
      if mesh.partPath==seat.partPath and mesh.mesh and(kind=='character_head'or kind=='character_torso')then
        entry.meshes[mesh.mesh]=vehicle:getMeshAlpha(mesh.mesh)
      end
    end end
  end
  suppress(vehicle,entry)
end
function M.clear(vehicleId)
  local ids={};for id in pairs(hidden)do if not vehicleId or vehicleId==id then ids[#ids+1]=id end end
  for _,id in ipairs(ids)do
    local names={};for name in pairs(hidden[id])do names[#names+1]=name end
    for _,name in ipairs(names)do M.restore(id,name)end
  end
end
return M
