-- Resolve once per vehicle; follow only the selected live node/prop thereafter.
local M={}
local bound,node,pid,offset,present,key
local contacts
local function leverGroup(group)
  if type(group)=='table' then
    for k,v in pairs(group) do if leverGroup(type(v)=='string' and v or k) then return true end end
    return false
  end
  if type(group)~='string' then return false end
  group=group:lower()
  return group:find('shifter',1,true) and (group:find('stick',1,true) or group:find('lever',1,true) or group:find('knob',1,true))
end
function M.reset()bound,node,pid,offset,present,key=nil,nil,nil,nil,false,nil end
function M.bind(data)
  if bound==data then return end
  M.reset();bound=data
  local height=-math.huge
  local meshRank=-1
  local function consider(id,mesh)
    local n=(data.nodes or {})[id]
    if n and n.pos and n.pos.z then
      local rank=mesh and ((mesh:find('knob',1,true) or mesh:find('sphere',1,true)) and 3 or 1) or 0
      if n.pos.z>height or (n.pos.z==height and (rank>meshRank or (rank==meshRank and mesh and key and mesh<key))) then
        node=n.cid or id;height=n.pos.z;key=mesh or tostring(data.vehicleDirectory or '')..'::'..tostring(n.name or id);meshRank=rank
      end
    end
  end
  for id,n in pairs(data.nodes or {}) do
    if leverGroup(n.group) then consider(id) end
  end
  -- The engine strips node.group outside debug builds. Flexbody bindings
  -- retain the exact node membership after that cleanup.
  for _,mesh in pairs(data.flexbodies or {}) do
    local name=(mesh.originalMesh or mesh.mesh or ''):lower()
    local moving=name:find('shifter',1,true) or name:find('shiftknob',1,true) or name:find('gearlever',1,true)
    if moving and not mesh.disabled and not mesh.hidden and not name:find('base',1,true)
      and not name:find('housing',1,true) and not name:find('gates',1,true) and not name:find('boot',1,true)
      and not name:find('details',1,true) then
      present=true
      for _,id in pairs(mesh._group_nodes or {}) do consider(id,mesh.originalMesh or mesh.mesh) end
    end
  end
  local score=-1
  for _,p in pairs(data.props or {}) do
    local name=(p.originalMesh or p.mesh or ''):lower()
    if not p.disabled and not p.hidden and p.pid and name~='' and name~='dummy'
      and not name:find('paddle',1,true) and not name:find('base',1,true) and not name:find('housing',1,true) then
      local rank=(name:find('shifter',1,true) and name:find('knob',1,true)) and 4
        or (p.func=='sequentialLeverY' or p.func=='dualAxisY' or (p.func or ''):match('^hPatternAxis[XY]$')) and 3
        or (name:find('shifter',1,true) or name:find('gearlever',1,true) or name:find('gear_lever',1,true)) and 2
      if rank and rank>score then
        present=true
        pid=p.pid;score=rank
        contacts=contacts or (jsonReadFile('/hotw/shifterContacts.json') or {}).props or {}
        offset=contacts[p.originalMesh or p.mesh]
        if not node then key=p.originalMesh or p.mesh end
      end
    end
  end
  present=present or node~=nil or pid~=nil
end
function M.isPresent()return present==true end
function M.key()return key end
function M.position(vehicle)
  if node then return vehicle:getNodePosition(node)+vehicle:getPosition() end
  local prop=pid and vehicle:getProp(pid)
  if prop then
    local matrix=prop:getLiveTransformWorld()
    local point=matrix:getColumn(3)
    if offset then point=point+matrix:getColumn(0)*offset[1]+matrix:getColumn(1)*offset[2]+matrix:getColumn(2)*offset[3] end
    return point+vehicle:getPosition()
  end
end
function M.diagnostics()return {node=node,prop=pid,offset=offset,present=present==true}end
return M
