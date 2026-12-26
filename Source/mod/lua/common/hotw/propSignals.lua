-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
-- Backport compatibility layer for BeamNG.drive v0.38.4:
-- Reads prop:getDataValue() when available, and falls back to vehicle-streamed electrics.
local M = {}

local cache = {}
local hasNativePropDataValue = nil

function M.update(vehicleId, data)
  if type(vehicleId) ~= 'number' or type(data) ~= 'table' then return end
  local entry = cache[vehicleId]
  if not entry then
    entry = {}
    cache[vehicleId] = entry
  end
  for k, v in pairs(data) do
    entry[k] = v
  end
end

function M.clearVehicle(vehicleId)
  if vehicleId then
    cache[vehicleId] = nil
  else
    cache = {}
  end
end

function M.needsVehicleStream()
  return hasNativePropDataValue == false
end

function M.ensureVehicleStream(vehicle)
  if not vehicle or hasNativePropDataValue == true then return end
  local id = vehicle:getID()
  if not cache[id] then
    cache[id] = {}
    vehicle:queueLuaCommand("extensions.load('hotw_shiftEvents')")
  end
end

function M.getValue(vehicle, prop, funcName)
  if prop then
    if hasNativePropDataValue == nil then
      hasNativePropDataValue = type(prop.getDataValue) == 'function'
    end
    if hasNativePropDataValue then
      return tonumber(prop:getDataValue())
    end
  end
  if not vehicle or not funcName then return nil end
  local id = vehicle:getID()
  local entry = cache[id]
  if not entry then
    M.ensureVehicleStream(vehicle)
    return nil
  end
  local val = entry[funcName]
  if val == nil then
    local base = funcName:gsub('_input$', '')
    if base ~= funcName then val = entry[base] end
  end
  return tonumber(val)
end

return M
