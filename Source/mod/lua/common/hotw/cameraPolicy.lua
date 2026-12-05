-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local function newInstance(require,player)
local M={}
local occupants={}
local presenceVehicle,presenceData,savedPresence
local presenceDirty,changingPresence=false,false
local replacement
local headCamera,baseCameraUpdate,headCameraUpdate,eyeOffset

local function vehicleRotation(vehicle)
  return quatFromDir(vehicle:getDirectionVector(),vehicle:getDirectionVectorUp())
end

function M.clearHeadCamera()
  if headCamera and headCamera.update==headCameraUpdate then headCamera.update=baseCameraUpdate end
  headCamera,baseCameraUpdate,headCameraUpdate,eyeOffset=nil,nil,nil,nil
end

function M.updateHeadCamera(vehicle,context,position)
  if not (position and core_camera and core_camera.getCameraDataById) then M.clearHeadCamera();return end
  local vehicleId=vehicle:getID()
  local name=core_camera.getActiveCamName(player)
  local cameras=core_camera.getCameraDataById(vehicleId,context)
  local camera=cameras and (cameras[name] or name=='driver' and cameras['onboard.driver'])
  if not camera or type(camera.update)~='function' then M.clearHeadCamera();return end
  local offset=vehicleRotation(vehicle):inversed()*(position-vehicle:getPosition())
  if headCamera==camera and camera.update==headCameraUpdate then eyeOffset=offset;return end
  M.clearHeadCamera()
  headCamera,baseCameraUpdate,eyeOffset=camera,camera.update,offset
  local original=baseCameraUpdate
  headCameraUpdate=function(self,data)
    local result=original(self,data)
    local live=data.veh
    if eyeOffset and self==headCamera and result~=false and live and live:getID()==vehicleId and data.res and data.res.pos then
      data.res.pos:set((data.pos or live:getPosition())+vehicleRotation(live)*eyeOffset)
    end
    return result
  end
  camera.update=headCameraUpdate
end

function M.hasVisibleCharacterParts(visibility)
  return visibility.head or visibility.upperBody or visibility.lowerBody or visibility.hands or visibility.arms
end

function M.invalidatePresence()
  if not changingPresence then presenceDirty=true end
end

local function drives(presence,id)
  return presence and presence.vehicleId==id and
    (presence.permissionMode=='driver' or presence.permissionMode=='unrestricted')
end

function M.prepareVehicleReplacement(id,data)
  local native=gameplay_seatOccupants
  if not (native and native.getPlayerPresence and be:getPlayerVehicleID(player)==id) then return end
  local current=native.getPlayerPresence(player)
  if drives(current,id) then
    local override=current.permissionOverride
    if savedPresence then override=savedPresence.permissionOverride end
    replacement={id=id,data=data,interior=M.isInterior(),override=override}
  end
end

local function driverSeat(native,id)
  for _,seat in ipairs(native.getSeats(id))do if seat.isDriver then return seat end end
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
  local seat=driverSeat(native,id)
  if seat and not seat.occupied then
    changingPresence=true
    native.requestEnterSeat(id,seat.seatId,player,saved.permissionOverride)
    changingPresence=false
  end
end

function M.updatePresence(vehicle,data,keepSeated)
  local native=gameplay_seatOccupants
  if not (native and native.requestUnseatedPresence and native.requestEnterSeat and native.getSeats and native.getPlayerPresence) then return end
  local id=vehicle:getID()
  if presenceVehicle~=id or presenceData~=data then
    if presenceVehicle~=id then M.restorePresence() else savedPresence=nil end
    presenceVehicle,presenceData,presenceDirty=id,data,true
  end
  if replacement and replacement.id~=id then replacement=nil end
  local replaced=replacement and replacement.data~=data
  if not presenceDirty and not replaced then return end
  local current=native.getPlayerPresence(player)
  if replaced then
    -- A reused vehicle ID can briefly inherit the old left-seat claim after
    -- the new RHD configuration has already installed the right-seat driver.
    local seat=driverSeat(native,id)
    local inDriverSeat=drives(current,id) and seat and current.seatId==seat.seatId
    if seat and not inDriverSeat and (not seat.occupied or seat.player==player) then
      changingPresence=true
      local ok=native.requestEnterSeat(id,seat.seatId,player,replacement.override)
      changingPresence=false
      if not ok then return end
      current=native.getPlayerPresence(player)
    end
    if seat and drives(current,id) then
      if replacement.interior or M.isInterior() then
        local playerContext=core_camera.getContextIdForPlayer(player)
        local camera=core_camera.getDriverCameraNameById and core_camera.getDriverCameraNameById(id,playerContext)
        core_camera.setByName(player,camera or 'occupant.'..seat.seatId,false)
      end
      replacement=nil
    elseif seat and seat.occupied then
      replacement=nil
    end
  end
  presenceDirty=false
  -- Allow browsing simulated passenger cameras only for the actual driver.
  -- Preserve native passenger permissions and occupancy.
  if not keepSeated and drives(current,id) and current.seatId then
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
  return name=='driver' or name=='onboard.driver' or name=='enhanceddriver' or (type(name)=='string' and name:find('^occupant%.')~=nil)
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
