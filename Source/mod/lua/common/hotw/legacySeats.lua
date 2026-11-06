-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local function seatName(name)
  if type(name)~='string'then return false end
  name=name:lower()
  if not name:match('seats?[_%d]')and not name:match('seats?$')then return false end
  for _,word in ipairs({'belt','logo','decal','load','headrest','rail','bracket','cover','occupant'})do
    if name:find(word,1,true)then return false end
  end
  return true
end
local function groups(value,out)
  if type(value)=='string'then if seatName(value)then out[value]=true end
  elseif type(value)=='table'then for k,v in pairs(value)do groups(type(v)=='string'and v or k,out)end end
end
-- Preserve seat-only bindings before JBeam removes node.group. Mixed floor/seat
-- flexbody bindings must never turn an entire chassis into a seat node cage.
function M.prepare(data)
  local members={}
  for id,node in pairs(data.nodes or {})do
    local names={};groups(node.group,names)
    for name in pairs(names)do members[name]=members[name]or {};members[name][node.cid or id]=true end
  end
  for _,mesh in pairs(data.flexbodies or {})do
    if seatName(mesh.originalMesh or mesh.mesh)then
      local names={};groups(mesh.group,names);local ids={}
      local keys={};for name in pairs(names)do keys[#keys+1]=name end;table.sort(keys)
      mesh.hotwSeatKey=#keys==1 and keys[1]or nil
      for _,id in pairs(mesh._group_nodes or {})do
        for name in pairs(names)do if members[name]and members[name][id]then ids[#ids+1]=id;break end end
      end
      table.sort(ids);mesh.hotwSeatNodes=ids
    end
  end
end
local function bounds(points)
  local lo,hi=vec3(math.huge,math.huge,math.huge),vec3(-math.huge,-math.huge,-math.huge)
  for _,p in ipairs(points)do
    lo.x,lo.y,lo.z=math.min(lo.x,p.x),math.min(lo.y,p.y),math.min(lo.z,p.z)
    hi.x,hi.y,hi.z=math.max(hi.x,p.x),math.max(hi.y,p.y),math.max(hi.z,p.z)
  end
  if #points>0 then return lo,hi end
end
local function reference(data,ids)
  local nodes=data.nodes or {}
  for a=1,#ids-2 do for b=a+1,#ids-1 do for c=b+1,#ids do
    local x,y,z=nodes[ids[a]].pos,nodes[ids[b]].pos,nodes[ids[c]].pos
    if (y-x):squaredLength()>1e-8 and (y-x):cross(z-x):squaredLength()>1e-10 then
      return {ref=ids[a],left=ids[b],back=ids[c],position=vec3(x),rotation=quatFromDir(z-x,(y-x):cross(z-x)),kind='seat nodes'}
    end
  end end end
end
local function meshBounds(vehicle,mesh)
  local object=mesh.fid and vehicle.getFlexmesh and vehicle:getFlexmesh(mesh.fid)
  local count=object and object:getVertexCount()or 0
  if count==0 then return end
  local lo,hi=vec3(math.huge,math.huge,math.huge),vec3(-math.huge,-math.huge,-math.huge)
  -- This runs once per loaded vehicle, never during passenger animation.
  for i=0,count-1 do
    local p=object:getInitVertexPos(i)
    lo.x,lo.y,lo.z=math.min(lo.x,p.x),math.min(lo.y,p.y),math.min(lo.z,p.z)
    hi.x,hi.y,hi.z=math.max(hi.x,p.x),math.max(hi.y,p.y),math.max(hi.z,p.z)
  end
  return lo,hi
end
function M.discover(vehicle,data)
  local result,seen={},{}
  local seatGroups={}
  for name,id in pairs(data.groups or {})do if seatName(name)then seatGroups[id]=true end end
  for _,mesh in pairs(data.flexbodies or {})do
    local name=mesh.originalMesh or mesh.mesh
    if seatName(name)and not mesh.disabled and not mesh.hidden then
      local ids,points={},{}
      for _,id in pairs(mesh.hotwSeatNodes or {})do if data.nodes[id]then ids[#ids+1]=id end end
      if #ids==0 then
        for _,id in pairs(mesh._group_nodes or {})do
          local n=data.nodes[id];local own={};if n then groups(n.group,own)end
          if n and(next(own)or seatGroups[n.firstGroup])then ids[#ids+1]=id end
        end
      end
      table.sort(ids)
      for _,id in ipairs(ids)do points[#points+1]=data.nodes[id].pos end
      local lo,hi=bounds(points)
      local ref=#ids>=3 and reference(data,ids)
      if not ref then
        -- Some rear benches are skinned to cabin nodes rather than seat nodes.
        -- Their real mesh bounds locate the bench; the cabin carries its frame.
        lo,hi=meshBounds(vehicle,mesh)
        local cabin={};for _,id in pairs(mesh._group_nodes or {})do if data.nodes[id]and data.nodes[id].pos then cabin[#cabin+1]=id end end
        table.sort(cabin);ref=reference(data,cabin)
      end
      if lo and ref and hi.x-lo.x>.15 and hi.x-lo.x<2.5 and hi.y-lo.y>.15 and hi.y-lo.y<1.8 then
        local bench=name:lower():find('seats',1,true)and hi.x-lo.x>.9
        local centers=bench and {lo.x+(hi.x-lo.x)*.25,lo.x+(hi.x-lo.x)*.75}or {(lo.x+hi.x)*.5}
        local lower={}
        for _,p in ipairs(points)do if p.z<lo.z+(hi.z-lo.z)*.35 then lower[#lower+1]=p end end
        local y,z=(lo.y+hi.y)*.5,lo.z+(hi.z-lo.z)*.15
        if #lower>0 then y,z=0,0;for _,p in ipairs(lower)do y=y+p.y;z=z+p.z end;y,z=y/#lower,z/#lower end
        for index,x in ipairs(centers)do
          local position=vec3(x,y,z);local duplicate=false
          for _,seat in ipairs(result)do if (seat.position-position):length()<.22 then duplicate=true;break end end
          local id='legacy:'..(mesh.hotwSeatKey or name)..(bench and ':'..index or '')
          if not duplicate and not seen[id]then
            seen[id]=true;result[#result+1]={id=id,position=position,rotation=quat(0,0,0,1),reference=ref,available=true,blocked=false,legacy=true,seatPartPath=mesh.partPath}
          end
        end
      end
    end
  end
  local camera=(data.cameraRefNodes or {}).driver
  local point=camera and data.nodes[camera.ref]and data.nodes[camera.ref].pos
  -- Camera reference nodes can be central chassis nodes even in RHD cars.
  -- The steering column belongs to the actual driver's side of the cabin.
  local wheel=require('hotw/wheelSelector').select(data.props,true)
  local column=wheel and data.nodes[wheel.idRef]
  if column and column.pos then point=column.pos end
  -- A steering prop can reference a left/central chassis node in an RHD car.
  -- Its neutral mesh translation identifies the actual side of the wheel.
  local object=wheel and vehicle.getProp and vehicle:getProp(wheel.pid)
  if object then
    local ok,neutral=pcall(function()return object:getBaseTranslationGlobal()end)
    if ok and neutral and neutral:squaredLength()>.0001 and neutral:squaredLength()<100 then point=neutral end
  end
  local front=math.huge;for _,seat in ipairs(result)do front=math.min(front,seat.position.y)end
  local driver,score
  for _,seat in ipairs(result)do if seat.position.y<front+.4 then
    local distance=point and math.abs(seat.position.x-point.x)or -seat.position.x
    if not score or distance<score then driver,score=seat,distance end
  end end
  if driver then driver.driver=true end
  return result
end
return M
