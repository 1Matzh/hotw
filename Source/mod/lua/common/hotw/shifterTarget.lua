-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Bind once; follow only a real lever's live nodes/prop during rendering.
local function newInstance(require,player)
local M={}
local bound,node,pid,offset,present,key,method,embedded,column
local contacts,embeddedContacts,flexContacts
local function validPoint(v)
  return v and type(v.x)=='number'and type(v.y)=='number'and type(v.z)=='number'
    and v.x==v.x and v.y==v.y and v.z==v.z and math.abs(v.x)<100 and math.abs(v.y)<100 and math.abs(v.z)<100
end
local function basis(a,b,c)
  if not validPoint(a)or not validPoint(b)or not validPoint(c)then return end
  local x=b-a;local z=x:cross(c-a)
  if x:squaredLength()<1e-8 or z:squaredLength()<1e-10 then return end
  x:normalize();z:normalize();return x,z:cross(x),z
end
local function bindNodeContact(data,entry,mesh,description)
  local ids,rest={},{}
  for _,n in pairs(data.nodes or{})do
    for i,name in ipairs(entry.nodes)do if n.name==name then ids[i]=n.cid;rest[i]=n.pos end end
  end
  if not(ids[1]and ids[2]and ids[3])then return end
  local x,y,z=basis(rest[1],rest[2],rest[3])
  if not x then return end
  local delta=vec3(entry.position)-rest[1]
  embedded={nodes=ids,offset={delta:dot(x),delta:dot(y),delta:dot(z)}}
  key,method=mesh,description
  return true
end
local function bindEmbedded(data)
  for _,p in pairs(data.props or{})do
    local mesh=p.originalMesh or p.mesh;local entry=embeddedContacts[mesh]
    if entry and not p.disabled and not p.hidden then
      local container=false
      for _,f in pairs(data.flexbodies or{})do
        if(f.originalMesh or f.mesh)==entry.mesh and not f.disabled and not f.hidden then container=true;break end
      end
      if container and bindNodeContact(data,entry,mesh,'embedded grip') then return end
    end
  end
end
local function propPoint(vehicle,id,grip)
  local prop=vehicle:getProp(id)
  if not prop then return end
  local matrix=prop:getLiveTransformWorld()
  local point=matrix and matrix:getColumn(3)
  if not validPoint(point)then return end
  if grip then
    local x,y,z=matrix:getColumn(0),matrix:getColumn(1),matrix:getColumn(2)
    if not validPoint(x)or not validPoint(y)or not validPoint(z)then return end
    point=point+x*grip[1]+y*grip[2]+z*grip[3]
  end
  return validPoint(point)and point or nil
end
local function named(group)
  if type(group)~='string'then return false end
  local s=group:lower()
  if s:match('_columnshift_[ma]$') then return true end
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
local manual
function M.reset()bound,node,pid,offset,present,key,method,embedded,column,manual=nil,nil,nil,nil,false,nil,nil,nil,false,nil end
function M.bind(data,vehicle,selected)
  if bound==data and manual==selected then return end
  M.reset();bound=data
  if selected then
    manual=selected;present=true;key=require('hotw/targetPicker').key(data,selected);method='manual target'
    local func=selected.definition.func or ''
    column=func:lower():find('columnaxis',1,true)~=nil or selected.label:lower():find('column',1,true)~=nil
    return
  end
  local score,height=-1,-math.huge
  local groups={}
  for name,id in pairs(data.groups or {})do if named(name)then groups[id]=true end end
  local function consider(id,mesh,rank,why)
    local n=(data.nodes or {})[id]
    if not n or not validPoint(n.pos)then return end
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
  if not contacts then
    local catalog=jsonReadFile('/hotw/shifterContacts.json')or{}
    contacts,embeddedContacts,flexContacts=catalog.props or{},catalog.embedded or{},catalog.flexbodies or{}
  end
  for _,p in pairs(data.props or {})do
    local mesh=p.originalMesh or p.mesh or '';local name=mesh:lower();local func=p.func or ''
    if not p.disabled and not p.hidden and p.pid~=nil and name~=''and name~='dummy'and not auxiliary(name)then
      local animation=func=='sequentialLeverY'or func=='dualAxisY'or func=='gearModeIndex'or func:match('^[hH]PatternAxis[XY]$')or func:match('^[cC]olumnAxis[XY]$')
      local rank=leverName(name)and((name:find('knob',1,true)and 120)or animation and 110 or 80)
        or animation and 60
      if rank and(not vehicle or propPoint(vehicle,p.pid,contacts[mesh]))then
        rank=rank-(rangeSelector(name)and 80 or 0)
        if rank>score or(rank==score and mesh<(key or mesh..'~'))then
          node=nil;pid=p.pid;key=mesh;offset=contacts[mesh];score=rank;method=offset and'prop grip'or'prop origin'
          column=func:match('^[cC]olumnAxis[XY]$')~=nil
        end
      end
    end
  end
  if not pid then
    for _,f in pairs(data.flexbodies or{})do
      local mesh=f.originalMesh or f.mesh
      if not f.disabled and not f.hidden and flexContacts[mesh] and bindNodeContact(data,flexContacts[mesh],mesh,'flexbody grip') then break end
    end
    if not node and not embedded then bindEmbedded(data)end
  end
  column=column or (key~=nil and key:lower():find('column',1,true)~=nil)
  present=node~=nil or pid~=nil or embedded~=nil
end
function M.isPresent()return present==true end
function M.key()return key end
function M.isColumn()return column==true end
function M.position(vehicle)
  if manual then return require('hotw/targetPicker').position(vehicle,manual) end
  local point=node and vehicle:getNodePosition(node)or pid and propPoint(vehicle,pid,offset)
  if embedded then
    local ids=embedded.nodes;local a=vehicle:getNodePosition(ids[1])
    local x,y,z=basis(a,vehicle:getNodePosition(ids[2]),vehicle:getNodePosition(ids[3]))
    if x then local d=embedded.offset;point=a+x*d[1]+y*d[2]+z*d[3]end
  end
  if validPoint(point)then return point+vehicle:getPosition()end
end
function M.diagnostics()return {node=embedded and embedded.nodes[1]or node,prop=pid,offset=offset,present=present==true,method=method,key=key,column=column}end
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
