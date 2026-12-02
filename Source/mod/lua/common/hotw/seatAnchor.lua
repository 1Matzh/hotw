-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Bind the authored pose to the driver's physical seat, independently of the
-- chassis. Use seat-fixed reference nodes, never the camera/head's sprung node.
local function newInstance(require,player)
local M={}
local binding,pending
local bindings={}
local axes={{1,0,0},{0,1,0},{0,0,1}}
function M.clear(owner)
  if owner then bindings[owner]=nil else bindings={} end
  if not owner or (binding and binding.owner==owner) then binding,pending=nil,nil end
end
function M.detach() binding,pending=nil,nil end
local function reference(data,vehicle)
  local physical=require('hotw/seatBindings').driverReference(vehicle,data)
  if physical then return physical end
  local refs=data.cameraRefNodes or {}
  local selected,name,occupant
  for id,slot in pairs(data.occupantSlotsById or {}) do
    if slot.defaultPermissionMode=='driver' then
      name=slot.cameraName or 'occupant.'..id;selected=refs[name];break
    end
  end
  if not selected then selected,name=refs.driver,'driver' end
  if not selected then return end
  local nodes=data.nodes or {}
  if not nodes[selected.ref] or not nodes[selected.left] or not nodes[selected.back] then return end
  if selected.ref==selected.left or selected.ref==selected.back or selected.left==selected.back then return end
  if name:find('^occupant%.') then
    local id=name:sub(#'occupant.'+1)
    occupant=data.cameras and data.cameras.occupant and data.cameras.occupant[id]
  end
  -- Generic occupants create their own small camera gizmo. It is not the
  -- seat mesh's physical reference and can flex independently. Prefer only
  -- references supplied by the seat/cabin; keep the old chassis fallback
  -- when a vehicle has no such reference.
  for _,id in ipairs({selected.ref,selected.left,selected.back}) do
    local node=nodes[id]
    if node.partOrigin=='occupant_generic' or (occupant and occupant.partPath and node.partPath==occupant.partPath) then return end
  end
  return {ref=selected.ref,left=selected.left,back=selected.back,name=name}
end
local function frame(vehicle,position,ref,chassis)
  if not ref then return position,chassis end
  local origin=vehicle:getNodePosition(ref.ref)
  local left=vehicle:getNodePosition(ref.left)-origin
  local back=vehicle:getNodePosition(ref.back)-origin
  local up=left:cross(back)
  if not (origin:squaredLength()<1e16 and left:squaredLength()>1e-8
    and back:squaredLength()>1e-8 and up:squaredLength()>1e-10) then return end
  return position+origin,quatFromDir(back,up)
end
function M.update(vehicle,data,origin,rotation,alignment)
  local chassis=quatFromDir(vehicle:getDirectionVector(),vehicle:getDirectionVectorUp())
  local position=vehicle:getPosition()
  if not binding or binding.owner~=vehicle:getID() then binding=bindings[vehicle:getID()] end
  if binding and binding.vdata[1]~=data then
    bindings[vehicle:getID()]=nil; binding,pending=nil,nil
  end
  if not binding or binding.owner~=vehicle:getID() then
    local ref=reference(data,vehicle)
    local anchor,orientation=frame(vehicle,position,ref,chassis)
    if not anchor then pending=nil;return end
    local localOrigin=orientation:inversed()*(origin-anchor)
    -- Replay/spawn can publish the helper at the vehicle root before the
    -- recorded prop transform is ready. World-coordinate float rounding makes
    -- that placeholder slightly nonzero, so an exact-zero check can latch it
    -- as the permanent seat. Wait for a real offset and three stable samples.
    if (origin-position):squaredLength()<.01*.01 then pending=nil; return end
    if not pending or pending.owner~=vehicle:getID() or pending.data~=data or (localOrigin-pending.offset):length()>.005 then
      pending={owner=vehicle:getID(),data=data,offset=localOrigin,samples=1}; return
    end
    pending.samples=pending.samples+1
    if pending.samples<3 then return end
    binding={owner=vehicle:getID(),offset=localOrigin,axes={},editorAxes={},reference=ref,vdata=setmetatable({data},{__mode='v'})}
    local editor=quatFromDir(-vehicle:getDirectionVector(),vehicle:getDirectionVectorUp())
    for i,axis in ipairs(axes) do
      binding.axes[i]=orientation:inversed()*(rotation*vec3(axis))
      binding.editorAxes[i]=orientation:inversed()*(editor*vec3(axis))
    end
    bindings[vehicle:getID()]=binding
    pending=nil
  end
  local anchor,orientation=frame(vehicle,position,binding.reference,chassis)
  if not anchor then return end
  binding.orientation=orientation
  local out=MatrixF(true)
  for i,axis in ipairs(binding.axes) do out:setColumn(i-1,orientation*axis) end
  local base=quat(out:toQuatF())
  local cabin=MatrixF(true)
  for i=0,2 do cabin:setColumn(i,out:getColumn(i)) end
  cabin:setColumn(3,anchor+orientation*binding.offset)
  local values=alignment or {}; local pos=values.position or {0,0,0}; local rot=values.rotation or {0,0,0}
  local world=anchor+orientation*binding.offset+base*vec3(pos)
  out:setColumn(3,world)
  local offset=MatrixF(true); offset:setFromEuler(vec3(math.rad(rot[1]),math.rad(rot[2]),math.rad(rot[3])))
  out=out:mul(offset); out:setColumn(3,world)
  return out,binding.reference and 'seat nodes' or 'rigid cabin',cabin,binding.reference
end
-- Physical cabin axes for free foot adjustments. The character's imported
-- axes and its body rotation are not the UI's horizontal/up/depth frame.
function M.editorAxes()
  if not binding or not binding.orientation then return end
  return binding.orientation*binding.editorAxes[1],binding.orientation*binding.editorAxes[2],binding.orientation*binding.editorAxes[3]
end
function M.diagnostics()
  if binding then return {owner=binding.owner,kind=binding.reference and 'seat nodes' or 'rigid cabin',reference=binding.reference,offset={binding.offset.x,binding.offset.y,binding.offset.z}} end
end
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
