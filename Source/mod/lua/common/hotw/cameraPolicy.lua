-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local function newInstance(require,player)
local M={}
local occupants={}
local presenceVehicle,presenceData,savedPresence
local presenceDirty,changingPresence=false,false

function M.hasVisibleCharacterParts(visibility)
  return visibility.head or visibility.upperBody or visibility.lowerBody or visibility.hands or visibility.arms
end

function M.invalidatePresence()
  if not changingPresence then presenceDirty=true end
end

function M.restorePresence()
  local id,saved=presenceVehicle,savedPresence
  presenceVehicle,presenceData,savedPresence=nil,nil,nil
  presenceDirty=false
  local native=gameplay_seatOccupants
  if not (id and saved and native and be:getPlayerVehicleID(player)==id) then return end
  if gameplay_walk and gameplay_walk.isWalking(player) then return end
  local current=native.getPlayerPresence(player)
  if not current or current.vehicleId~=id or current.seatId then return end
  for _,seat in ipairs(native.getSeats(id)) do
    if seat.seatId==saved.seatId and not seat.occupied then
      changingPresence=true
      native.requestEnterSeat(id,saved.seatId,player,saved.permissionOverride)
      changingPresence=false
      break
    end
  end
end

function M.updatePresence(vehicle,data)
  local native=gameplay_seatOccupants
  if not (native and native.requestUnseatedPresence and native.requestEnterSeat and native.getSeats and native.getPlayerPresence) then return end
  local id=vehicle:getID()
  if presenceVehicle~=id or presenceData~=data then
    M.restorePresence()
    presenceVehicle,presenceData,presenceDirty=id,data,true
  end
  if not presenceDirty then return end
  presenceDirty=false
  -- A seated presence makes BeamNG redirect occupant cameras to that seat.
  local current=native.getPlayerPresence(player)
  if current and current.vehicleId==id and current.seatId then
    changingPresence=true
    local ok=native.requestUnseatedPresence(player,id,current.permissionOverride or current.permissionMode)
    changingPresence=false
    if ok then savedPresence=current end
  end
end

function M.restoreOccupants(id)
  local entry=occupants[id];if not entry then return end
  occupants[id]=nil
  for _,value in pairs(entry)do value.camera.hidden=value.hidden end
  local native=gameplay_seatOccupants
  local presence=native and native.getPlayerPresence and native.getPlayerPresence(player)
  if presence and presence.vehicleId==id and native.onCameraChanged then native.onCameraChanged(player,nil,id)end
  if be and be.getPlayerVehicleID and be:getPlayerVehicleID(player)==id and core_camera and core_camera.notifyUI then core_camera.notifyUI()end
end
function M.clearOccupants()
  local ids={};for id in pairs(occupants)do ids[#ids+1]=id end
  for _,id in ipairs(ids)do M.restoreOccupants(id)end
end
function M.updateOccupants(id,seats,enabled)
  if not(core_camera and core_camera.getCameraDataById)then return end
  local context=core_camera.getContextIdForPlayer and core_camera.getContextIdForPlayer(player)
  local cameras=core_camera.getCameraDataById(id,context)
  if not cameras then return end
  local entry=occupants[id]or {};occupants[id]=entry
  local driver,blocked
  local active=core_camera.getActiveCamName(player)
  for _,seat in ipairs(seats)do
    local name='occupant.'..seat.id;local camera=cameras[name]
    if camera then
      if seat.driver then driver=name end
      if active==name and not enabled[seat.id]then blocked=true end
    end
  end
  if blocked and core_camera.setByName then core_camera.setByName(player,driver or 'orbit',false)end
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
  local name=core_camera.getActiveCamName(player)
  -- 0.40 uses a separate occupant.<seatId> camera for each seat.
  return name=='driver' or name=='enhanceddriver' or (type(name)=='string' and name:find('^occupant%.')~=nil)
end
function M.isSeatInterior(seatId)
  return type(seatId)=='string'and core_camera.getActiveCamName(player)=='occupant.'..seatId
end
function M.isDriverInterior(data)
  if not M.isInterior()then return false end
  local name=core_camera.getActiveCamName(player)
  local seat=type(name)=='string'and name:match('^occupant%.(.+)$')
  local slot=seat and data and(data.occupantSlotsById or {})[seat]
  return not slot or slot.defaultPermissionMode=='driver'
end
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
