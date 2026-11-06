-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local occupants=require('hotw/passengerOccupants')
local owner,data,driver,original,dirty
local changing=false
function M.invalidate()if not changing then dirty=true end end
function M.restore()
  local native=gameplay_seatOccupants
  local id,seat,saved=owner,driver,original
  owner,data,driver,original,dirty=nil,nil,nil,nil,nil
  if not id or not native then return end
  changing=true
  occupants.clear(id)
  local presence=native.getPlayerPresence and native.getPlayerPresence(0)
  if saved and presence and presence.vehicleId==id and not presence.seatId
    and not(gameplay_walk and gameplay_walk.isWalking())and be:getPlayerVehicleID(0)==id then
    local free=true
    for _,entry in ipairs(native.getSeats(id))do if entry.seatId==saved.seatId then free=not entry.occupied;break end end
    if free then native.requestEnterSeat(id,saved.seatId,0,saved.permissionOverride)end
  end
  changing=false
end
function M.update(vehicle,vdata,active,showOfficial)
  local native=gameplay_seatOccupants
  if not active or not(native and native.getSeats and native.requestUnseatedPresence)then M.restore();return end
  local id=vehicle:getID()
  if owner~=id or data~=vdata then
    M.restore();owner,data,dirty=id,vdata,true
    for _,entry in ipairs(native.getSeats(id))do if entry.isDriver then driver={id=entry.seatId,partPath=entry.partPath};break end end
  end
  if dirty then
    dirty=false
    local presence=native.getPlayerPresence(0)
    if presence and presence.vehicleId==id and presence.seatId then
      local saved=presence
      changing=true
      local ok=native.requestUnseatedPresence(0,id,presence.permissionOverride or presence.permissionMode)
      changing=false
      if ok then original=saved end
    end
  end
  if driver then occupants.update(vehicle,driver,showOfficial==true,vdata)end
end
return M
