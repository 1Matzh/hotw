-- Rigid seated reference. Never derive driver roll from deformable camera nodes.
local M={}
local binding,pending
local bindings={}
local axes={{1,0,0},{0,1,0},{0,0,1}}
function M.clear(owner)
  if owner then bindings[owner]=nil else bindings={} end
  if not owner or (binding and binding.owner==owner) then binding,pending=nil,nil end
end
function M.detach() binding,pending=nil,nil end
function M.update(vehicle,data,origin,rotation,alignment)
  local chassis=quatFromDir(vehicle:getDirectionVector(),vehicle:getDirectionVectorUp())
  local position=vehicle:getPosition()
  if not binding or binding.owner~=vehicle:getID() then binding=bindings[vehicle:getID()] end
  if binding and binding.vdata[1]~=data then
    bindings[vehicle:getID()]=nil; binding,pending=nil,nil
  end
  if not binding or binding.owner~=vehicle:getID() then
    local localOrigin=chassis:inversed()*(origin-position)
    -- On first spawn the helper prop can still be at the vehicle root. Wait
    -- for three consistent, non-root transforms before saving its rest offset.
    if localOrigin:squaredLength()<1e-10 then pending=nil; return end
    if not pending or pending.owner~=vehicle:getID() or (localOrigin-pending.offset):length()>.005 then
      pending={owner=vehicle:getID(),offset=localOrigin,samples=1}; return
    end
    pending.samples=pending.samples+1
    if pending.samples<3 then return end
    binding={owner=vehicle:getID(),offset=localOrigin,axes={},vdata=setmetatable({data},{__mode='v'})}
    for i,axis in ipairs(axes) do binding.axes[i]=chassis:inversed()*(rotation*vec3(axis)) end
    bindings[vehicle:getID()]=binding
    pending=nil
  end
  local out=MatrixF(true)
  for i,axis in ipairs(binding.axes) do out:setColumn(i-1,chassis*axis) end
  local base=quat(out:toQuatF())
  local values=alignment or {}; local pos=values.position or {0,0,0}; local rot=values.rotation or {0,0,0}
  local world=position+chassis*binding.offset+base*vec3(pos)
  out:setColumn(3,world)
  local offset=MatrixF(true); offset:setFromEuler(vec3(math.rad(rot[1]),math.rad(rot[2]),math.rad(rot[3])))
  out=out:mul(offset); out:setColumn(3,world)
  return out,'rigid cabin'
end
function M.diagnostics() return binding and {owner=binding.owner,kind='rigid cabin'} end
return M
