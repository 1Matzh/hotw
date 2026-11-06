-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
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
