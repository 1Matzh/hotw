-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local occupants={}
function M.restoreOccupants(id)
  local entry=occupants[id];if not entry then return end
  occupants[id]=nil
  for _,value in pairs(entry)do value.camera.hidden=value.hidden end
  local native=gameplay_seatOccupants
  local presence=native and native.getPlayerPresence and native.getPlayerPresence(0)
  if presence and presence.vehicleId==id and native.onCameraChanged then native.onCameraChanged(0,nil,id)end
  if be and be.getPlayerVehicleID and be:getPlayerVehicleID(0)==id and core_camera and core_camera.notifyUI then core_camera.notifyUI()end
end
function M.clearOccupants()
  local ids={};for id in pairs(occupants)do ids[#ids+1]=id end
  for _,id in ipairs(ids)do M.restoreOccupants(id)end
end
function M.updateOccupants(id,seats,enabled)
  if not(core_camera and core_camera.getCameraDataById)then return end
  local context=core_camera.getContextIdForPlayer and core_camera.getContextIdForPlayer(0)
  local cameras=core_camera.getCameraDataById(id,context)
  if not cameras then return end
  local entry=occupants[id]or {};occupants[id]=entry
  local driver,blocked
  local active=core_camera.getActiveCamName(0)
  for _,seat in ipairs(seats)do
    local name='occupant.'..seat.id;local camera=cameras[name]
    if camera then
      if seat.driver then driver=name end
      if active==name and not enabled[seat.id]then blocked=true end
    end
  end
  if blocked and core_camera.setByName then core_camera.setByName(0,driver or 'orbit',false)end
  local changed=false
  for _,seat in ipairs(seats)do
    local name='occupant.'..seat.id;local camera=cameras[name]
    if camera then
      if not entry[name]or entry[name].camera~=camera then entry[name]={camera=camera,hidden=camera.hidden}end
      local hidden=not enabled[seat.id]
      if camera.hidden~=hidden then camera.hidden=hidden;changed=true end
    end
  end
  if changed and core_camera.notifyUI then core_camera.notifyUI()end
end
-- Enhanced Interior Camera's installed cameraModes/enhanceddriver.lua uses
-- this internal name even though its UI events report "driver".
function M.isInterior()
  local name=core_camera.getActiveCamName(0)
  -- 0.40 uses a separate occupant.<seatId> camera for each seat.
  return name=='driver' or name=='enhanceddriver' or (type(name)=='string' and name:find('^occupant%.')~=nil)
end
function M.isSeatInterior(seatId)
  return type(seatId)=='string'and core_camera.getActiveCamName(0)=='occupant.'..seatId
end
function M.isDriverInterior(data)
  if not M.isInterior()then return false end
  local name=core_camera.getActiveCamName(0)
  local seat=type(name)=='string'and name:match('^occupant%.(.+)$')
  local slot=seat and data and(data.occupantSlotsById or {})[seat]
  return not slot or slot.defaultPermissionMode=='driver'
end
return M
