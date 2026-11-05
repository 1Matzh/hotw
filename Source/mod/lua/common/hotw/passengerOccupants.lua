-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local active={}
local function find(native,id,seatId)
  for _,seat in ipairs(native.getSeats(id))do if seat.seatId==seatId then return seat end end
end
local function matches(claim,seat)
  return claim and seat and seat.occupantType=='dummy'and seat.weight==claim.weight and seat.color==claim.color
end
function M.ensure(vehicle,seat)
  if seat.legacy then return end
  local native=gameplay_seatOccupants
  if not(native and native.getSeats and native.setDummyOccupant)then return end
  local id=vehicle:getID();local seats=active[id]
  if seats and seats[seat.id]then return end
  local current=find(native,id,seat.id)
  if not current or current.occupied and current.occupantType~='dummy'then return end
  seats=seats or {};active[id]=seats
  if current.occupied then seats[seat.id]={};return end
  local ok,err=native.setDummyOccupant(id,seat.id)
  assert(ok,'Could not activate passenger physics: '..tostring(err))
  current=assert(find(native,id,seat.id),'Passenger seat disappeared')
  seats[seat.id]={claim={weight=current.weight,color=current.color}}
end
function M.refresh(id,entries)
  local seats=active[id];if not seats then return end
  for name,value in pairs(seats)do
    local current;for _,seat in ipairs(entries)do if seat.seatId==name then current=seat;break end end
    if not current or not current.occupied then seats[name]=nil
    elseif value.claim and not matches(value.claim,current)then value.claim=nil end
  end
end
function M.release(id,name)
  local seats=active[id];local value=seats and seats[name]
  if not value then return end
  seats[name]=nil
  local native=gameplay_seatOccupants
  if value.claim and native and native.getSeats and native.clearDummyOccupant then
    if matches(value.claim,find(native,id,name))then native.clearDummyOccupant(id,name)end
  end
  if not next(seats)then active[id]=nil end
end
function M.clear(vehicleId)
  local ids={};for id in pairs(active)do if not vehicleId or id==vehicleId then ids[#ids+1]=id end end
  for _,id in ipairs(ids)do
    local names={};for name in pairs(active[id])do names[#names+1]=name end
    for _,name in ipairs(names)do M.release(id,name)end
  end
end
return M
