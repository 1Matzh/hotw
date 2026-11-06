-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
function M.blocked(entry)
  return entry.occupied==true and entry.occupantType~='dummy' and entry.player~=0
end
local function frame(a,b,c)
  local left,back=b-a,c-a
  local up=left:cross(back)
  if left:squaredLength()<1e-8 or back:squaredLength()<1e-8 or up:squaredLength()<1e-10 then return end
  return quatFromDir(back,up)
end
local function reference(data,entry)
  local nodes=data.nodes or {}
  local ids={}
  for id,node in pairs(nodes)do
    if entry.seatPartPath and node.partPath==entry.seatPartPath and node.pos then ids[#ids+1]=id end
  end
  table.sort(ids)
  for a=1,#ids-2 do for b=a+1,#ids-1 do for c=b+1,#ids do
    local x,y,z=ids[a],ids[b],ids[c]
    local rotation=frame(nodes[x].pos,nodes[y].pos,nodes[z].pos)
    if rotation then return {ref=x,left=y,back=z,position=vec3(nodes[x].pos),rotation=rotation,kind='seat nodes'} end
  end end end
  -- Seat-fixed native references are usable on cabins without a separate seat
  -- mesh. Sprung head/torso camera references are never used as the anchor.
  local refs=(data.cameraRefNodes or {})[entry.cameraName or 'occupant.'..entry.seatId]
  if refs and nodes[refs.ref]and nodes[refs.left]and nodes[refs.back]then
    local a,b,c=nodes[refs.ref],nodes[refs.left],nodes[refs.back]
    local safe=a.partOrigin~='occupant_generic' or (a.name or ''):match('bref$')
    local rotation=safe and frame(a.pos,b.pos,c.pos)
    if rotation then return {ref=refs.ref,left=refs.left,back=refs.back,position=vec3(a.pos),rotation=rotation,kind='seat reference'} end
  end
end
function M.discover(vehicle,data)
  local native=gameplay_seatOccupants
  local entries=native and native.getSeats and native.getSeats(vehicle:getID())or {}
  local result={}
  for _,entry in ipairs(entries)do
    local slot=(data.occupantSlotsById or {})[entry.seatId]
    if slot then
      local position=slot.nodeMove and vec3(slot.nodeMove)
      local ref=reference(data,entry)
      if not position and ref then position=ref.position-vec3(0,-.053,.23)end
      local rotation=slot.nodeRotate1 or {}
      local seat={id=entry.seatId,label=slot.displayName,driver=entry.isDriver==true,
        partPath=entry.partPath,seatPartPath=entry.seatPartPath,reference=ref,position=position,blocked=M.blocked(entry),localPlayer=entry.occupied==true and entry.player==0,
        rotation=quatFromEuler(math.rad(rotation.x or 0),math.rad(rotation.y or 0),math.rad(rotation.z or 0))}
      seat.available=position~=nil and ref~=nil
      result[#result+1]=seat
    end
  end
  if #result==0 then result=require('hotw/legacySeats').discover(vehicle,data)end
  table.sort(result,function(a,b)
    local ay,by=a.position and a.position.y or 0,b.position and b.position.y or 0
    if ay~=by then return ay<by end
    local ax,bx=a.position and a.position.x or 0,b.position and b.position.x or 0
    return ax~=bx and ax>bx or ax==bx and a.id<b.id
  end)
  local rows={}
  for _,seat in ipairs(result)do
    local y=seat.position and seat.position.y or 0
    local row
    for i,value in ipairs(rows)do if math.abs(y-value)<.3 then row=i;break end end
    if not row then rows[#rows+1]=y;row=#rows end
    seat.row=row;seat.column=(seat.position and seat.position.x or 0)>.15 and 1 or (seat.position and seat.position.x or 0)<-.15 and 3 or 2
    seat.label=seat.label or (seat.driver and 'Driver' or (row==1 and 'Front' or row==2 and 'Rear' or 'Row '..row)..' '..(seat.column==1 and 'left' or seat.column==3 and 'right' or 'center'))
  end
  return result,#rows
end
function M.world(vehicle,seat)
  local ref=seat.reference
  if not ref or not seat.position then return end
  local a,b,c=vehicle:getNodePosition(ref.ref),vehicle:getNodePosition(ref.left),vehicle:getNodePosition(ref.back)
  local live=frame(a,b,c)
  if not live then return end
  local delta=ref.rotation:inversed()*live
  return vehicle:getPosition()+a+delta*(seat.position-ref.position),seat.rotation*delta
end
function M.driverReference(vehicle,data)
  local native=gameplay_seatOccupants
  if not(native and native.getSeats)then return end
  for _,entry in ipairs(native.getSeats(vehicle:getID()))do
    if entry.isDriver then
      local ref=reference(data,entry)
      if ref and ref.kind=='seat nodes'then ref.name=entry.cameraName or 'occupant.'..entry.seatId;return ref end
    end
  end
end
return M
