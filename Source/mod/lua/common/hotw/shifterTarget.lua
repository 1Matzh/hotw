-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Bind once; follow only a real lever's live nodes/prop during rendering.
local M={}
local bound,node,pid,offset,present,key,method
local contacts
local function named(group)
  if type(group)~='string'then return false end
  local s=group:lower()
  return(s:find('shifter',1,true)or s:find('gear_lever',1,true)or s:find('gearlever',1,true)or s:find('shiftknob',1,true))and
    (s:find('knob',1,true)or s:find('stick',1,true)or s:find('lever',1,true)
      or s:match('shifter_[ma]$')or s:match('shifter$'))
    or s:match('shifterboot_[ma]$')
end
local function leverGroup(group)
  if type(group)=='table'then
    for k,v in pairs(group)do if named(type(v)=='string'and v or k)then return true end end
    return false
  end
  return not not named(group)
end
local function auxiliary(name)
  for _,word in ipairs({'paddle','base','housing','gates','boot','details','panel','button','mount','cable','decal','cover','needle','gauge','indicator','switch','_rod'})do
    if name:find(word,1,true)then return true end
  end
end
local function leverName(name)
  return name:find('shifter',1,true)or name:find('shiftknob',1,true)or name:find('gearlever',1,true)
    or name:find('gear_lever',1,true)or name:find('gear_selector',1,true)or name:find('shift_lever',1,true)
end
local function rangeSelector(name)
  return name:match('_t$')or name:find('transfer',1,true)or name:find('lowrange',1,true)
end
-- Called in JBeam phase 2, BEFORE optimization strips node.group. A flexbody's
-- _group_nodes is a UNION: [body,knob] also contains the roof. Retain only its
-- real knob/stick members, without keeping the rest of the assembly metadata.
function M.prepare(data)
  local members={}
  for id,n in pairs(data.nodes or {})do if leverGroup(n.group)then members[n.cid or id]=true end end
  for _,mesh in pairs(data.flexbodies or {})do
    local name=(mesh.originalMesh or mesh.mesh or ''):lower()
    if leverName(name)and not auxiliary(name)and (mesh.hotwContactNodes==nil or #mesh.hotwContactNodes==0) then
      local ids={}
      for _,id in pairs(mesh._group_nodes or {})do if members[id]then ids[#ids+1]=id end end
      table.sort(ids);mesh.hotwContactNodes=ids
    end
  end
end
function M.reset()bound,node,pid,offset,present,key,method=nil,nil,nil,nil,false,nil,nil end
function M.bind(data)
  if bound==data then return end
  M.reset();bound=data
  local score,height=-1,-math.huge
  local groups={}
  for name,id in pairs(data.groups or {})do if named(name)then groups[id]=true end end
  local function consider(id,mesh,rank,why)
    local n=(data.nodes or {})[id]
    if not n or not n.pos or type(n.pos.z)~='number'then return end
    local candidateKey=mesh or tostring(data.vehicleDirectory or '')..'::'..tostring(n.name or id)
    if rank>score or(rank==score and(n.pos.z>height or(n.pos.z==height and candidateKey<(key or candidateKey..'~'))))then
      node=n.cid or id;pid=nil;offset=nil;key=candidateKey;score=rank;height=n.pos.z;method=why
    end
  end
  for _,mesh in pairs(data.flexbodies or {})do
    local name=(mesh.originalMesh or mesh.mesh or ''):lower()
    if leverName(name)and not auxiliary(name)and not mesh.disabled and not mesh.hidden then
      local rank=(name:find('knob',1,true)and 104 or name:find('stick',1,true)and 102 or 100)-(rangeSelector(name)and 80 or 0)
      local ids=mesh.hotwContactNodes
      if ids and #ids>0 then
        for _,id in ipairs(ids)do consider(id,mesh.originalMesh or mesh.mesh,rank,'knob nodes')end
      else
        -- Hot reload/debug data can predate phase-2 metadata. A retained first
        -- group is safe; a large mixed body binding is never a contact search.
        local boundIds=mesh._group_nodes or {}
        for _,id in pairs(boundIds)do
          local n=(data.nodes or {})[id]
          if n and(leverGroup(n.group)or groups[n.firstGroup]or #boundIds<=16)then
            consider(id,mesh.originalMesh or mesh.mesh,rank,'live group nodes')
          end
        end
      end
    end
  end
  if not node then
    for id,n in pairs(data.nodes or {})do
      if leverGroup(n.group)or groups[n.firstGroup]then consider(id,nil,10,'lever group')end
    end
  end
  contacts=contacts or(jsonReadFile('/hotw/shifterContacts.json')or{}).props or{}
  for _,p in pairs(data.props or {})do
    local mesh=p.originalMesh or p.mesh or '';local name=mesh:lower();local func=p.func or ''
    if not p.disabled and not p.hidden and p.pid~=nil and name~=''and name~='dummy'and not auxiliary(name)then
      local animation=func=='sequentialLeverY'or func=='dualAxisY'or func=='gearModeIndex'or func:match('^[hH]PatternAxis[XY]$')or func:match('^[cC]olumnAxis[XY]$')
      local rank=leverName(name)and((name:find('knob',1,true)and 120)or animation and 110 or 80)
        or animation and 60
      if rank then
        rank=rank-(rangeSelector(name)and 80 or 0)
        if rank>score or(rank==score and mesh<(key or mesh..'~'))then
          node=nil;pid=p.pid;key=mesh;offset=contacts[mesh];score=rank;method=offset and'prop grip'or'prop origin'
        end
      end
    end
  end
  present=node~=nil or pid~=nil
end
function M.isPresent()return present==true end
function M.key()return key end
function M.position(vehicle)
  if node then local p=vehicle:getNodePosition(node);return p and p+vehicle:getPosition()end
  local prop=pid and vehicle:getProp(pid)
  if prop then
    local matrix=prop:getLiveTransformWorld();local point=matrix:getColumn(3)
    if offset then point=point+matrix:getColumn(0)*offset[1]+matrix:getColumn(1)*offset[2]+matrix:getColumn(2)*offset[3]end
    return point+vehicle:getPosition()
  end
end
function M.diagnostics()return {node=node,prop=pid,offset=offset,present=present==true,method=method,key=key}end
return M
