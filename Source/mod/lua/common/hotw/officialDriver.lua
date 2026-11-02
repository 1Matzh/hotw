-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Hide only the native occupant covered by our rendered driver. Keep its
-- seat, physics, camera, controls and all other occupants intact.
local M={}
local owner,boundData
local meshes={}
function M.restore()
  if not owner then return end
  local id=owner
  local vehicle=owner and be:getObjectByID(owner)
  if vehicle then
    local enabled=settings.getValue('enableSeatOccupants',true)~=false
    for mesh,alpha in pairs(meshes) do
      -- A native visibility change made after ours takes precedence.
      if vehicle:getMeshAlpha(mesh)==0 then vehicle:setMeshAlpha(enabled and alpha or 0,mesh) end
    end
  end
  owner,boundData=nil,nil;meshes={}
  -- Native alpha may still be zero during initial occupant loading. Refresh
  -- the game's current visibility, overrides and camera mask after releasing
  -- our suppression instead of leaving that stale zero until a vehicle reset.
  local occupants=gameplay_seatOccupants
  local presence=occupants and occupants.getPlayerPresence and occupants.getPlayerPresence(0)
  if vehicle and presence and presence.vehicleId==id and occupants.onCameraChanged then
    occupants.onCameraChanged(0,nil,id)
  end
end
function M.update(vehicle,data,visible)
  local occupants=gameplay_seatOccupants
  if not visible or not occupants or not occupants.getSeats then M.restore();return end
  local id=vehicle:getID()
  if owner~=id or boundData~=data then
    M.restore();owner,boundData=id,data
    local presence=occupants.getPlayerPresence and occupants.getPlayerPresence(0)
    local seat=presence and presence.vehicleId==id and presence.seatId or nil
    local path
    for _,entry in ipairs(occupants.getSeats(id)) do
      if entry.isDriver and (not seat or entry.seatId==seat) then path=entry.partPath;break end
    end
    if path then
      for _,list in ipairs({data.flexbodies or {},data.props or {}}) do
        for _,entry in pairs(list) do
          local kind=entry.originalMesh or entry.mesh
          if entry.partPath==path and (kind=='character_head' or kind=='character_torso') and entry.mesh then
            meshes[entry.mesh]=vehicle:getMeshAlpha(entry.mesh)
          end
        end
      end
    end
  end
  for mesh in pairs(meshes) do
    local alpha=vehicle:getMeshAlpha(mesh)
    if alpha~=0 then meshes[mesh]=alpha;vehicle:setMeshAlpha(0,mesh) end
  end
end
return M
