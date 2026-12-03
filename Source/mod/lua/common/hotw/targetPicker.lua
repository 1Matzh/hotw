-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local files=require('hotw/calibrationFiles')
local groups={wheel='hands',wheelL='hands',wheelR='hands',lever='hands',handbrake='hands',horn='hands',throttle='feet',brake='feet',clutch='feet'}
local drafts={}
local inventories=setmetatable({},{__mode='k'})
local sessions={}
local serial=0

local function model(data)
  local key=data.vehicleDirectory
  return type(key)=='string' and key~='' and key or nil
end

local function part(p)
  return p.hotwPaddleSource or p.originalMesh or p.mesh
end

local function encode(value)
  return (tostring(value or ''):gsub('[%%:|]',function(c)return string.format('%%%02X',c:byte())end))
end

local function hasMotion(axis)
  return axis and ((axis.x or 0)~=0 or (axis.y or 0)~=0 or (axis.z or 0)~=0)
end

local function inventory(data)
  if inventories[data] then return inventories[data] end
  local props,byKey,animated={},{},{}
  local nodes=data.nodes or {}
  for _,p in pairs(data.props or{})do
    local name=part(p)
    if type(name)=='string' and name~='' and type(p.pid)=='number' and not p.disabled
      and not (p.mesh or ''):match('^hotw_arms_prop') and not p.hotwControlSignal then
      local function anchor(id)return encode(nodes[id] and nodes[id].name or id)end
      local key=table.concat({'prop',encode(p.partOrigin),encode(name),encode(p.func),anchor(p.idRef),anchor(p.idX),anchor(p.idY)},'|')
      local label=name..(p.func and p.func~='' and ' ('..p.func..')' or '')
      if p.hotwPaddleSide then key=key..'|'..p.hotwPaddleSide;label=label..' ['..p.hotwPaddleSide..']' end
      local animated=type(p.func)=='string' and p.func~='' and (hasMotion(p.rotation) or hasMotion(p.translation))
      props[#props+1]={value=key,label=label,kind='prop',id=p.pid,definition=p,animated=animated}
    end
  end
  table.sort(props,function(a,b)
    if a.label~=b.label then return a.label<b.label end
    if a.value~=b.value then return a.value<b.value end
    return a.id<b.id
  end)
  local counts={}
  for _,p in ipairs(props)do counts[p.value]=(counts[p.value]or 0)+1 end
  for _,p in ipairs(props)do
    if counts[p.value]>1 then
      p.value=p.value..'|'..p.id
      p.label=p.label..' #'..p.id
    end
    byKey[p.value]=p
    if p.animated then animated[#animated+1]=p end
  end
  local result={animated=animated,byKey=byKey,legacyNodes={}}
  inventories[data]=result
  return result
end

-- Old calibrations can still reference a node. Resolve it only when loaded
-- from disk, keeping the picker and overlay limited to animated props.
local function savedPoint(data,key)
  local points=inventory(data)
  if not key:match('^node|') then return points.byKey[key] end
  local cached=points.legacyNodes[key]
  if cached~=nil then return cached or nil end
  local base,duplicateId=key:match('^(node|[^|]*|[^|]*)|(%-?%d+)$')
  base=base or key
  local found,count=nil,0
  for index,node in pairs(data.nodes or {})do
    local id=node.cid or index
    if type(id)=='number' and not (type(node.name)=='string' and node.name:match('^hotw_')) then
      local name=node.name or ('#'..id)
      if 'node|'..encode(node.partOrigin)..'|'..encode(name)==base then
        count=count+1
        if not duplicateId or id==tonumber(duplicateId) then
          found={value=key,label=name,kind='node',id=id,definition=node}
        end
      end
    end
  end
  if (count>1)~=(duplicateId~=nil) then found=nil end
  points.legacyNodes[key]=found or false
  return found
end

local function saved(data,kind)
  local values=files.get(groups[kind]).targets
  local entry=type(values)=='table' and values[model(data)]
  return type(entry)=='table' and entry[kind] or nil
end

function M.get(data,kind)
  local entry=saved(data,kind)
  local key=type(entry)=='table' and entry.point or entry
  local side=type(entry)=='table' and entry.side
  return type(key)=='string' and savedPoint(data,key) or nil,(side=='L' or side=='R') and side or nil
end

function M.key(data,target)
  return 'target|'..encode(model(data))..'|'..target.value
end

local function valid(point)
  return point and math.abs(point.x)<math.huge and math.abs(point.y)<math.huge and math.abs(point.z)<math.huge
end

local function relativePoint(vehicle,target)
  if target.kind=='prop' then
    local obj=vehicle:getProp(target.id)
    local live=obj and obj:getLiveTransformWorld()
    local point=live and live:getColumn(3)
    if valid(point)then return point,live end
  else
    local point=vehicle:getNodePosition(target.id)
    if valid(point)then return point end
  end
end

-- Both native positions are relative to the vehicle origin, in world axes.
function M.frame(vehicle,target)
  local point,live=relativePoint(vehicle,target)
  if point then
    return point,live and quat(live:toQuatF()) or quatFromDir(-vehicle:getDirectionVector(),vehicle:getDirectionVectorUp())
  end
end

function M.position(vehicle,target)
  local point=target and relativePoint(vehicle,target)
  if point then return vehicle:getPosition()+point end
end

local function context(player)
  local v=be:getPlayerVehicle(player)
  local bundle=v and core_vehicle_manager.getVehicleData(v:getID())
  local data=bundle and bundle.vdata
  if not data or not model(data) or (gameplay_walk and gameplay_walk.isWalking(player)) then return end
  return v,data
end

function M.clear(id)
  for player,s in pairs(sessions)do
    if id==nil or id==s.vehicleId then sessions[player]=nil end
  end
  for player,edits in pairs(drafts)do
    for key,edit in pairs(edits)do
      if id==nil or id==edit.vehicleId then edits[key]=nil end
    end
    if not next(edits) then drafts[player]=nil end
  end
end

function M.clearPlayer(player)
  sessions[player]=nil
  drafts[player]=nil
end

local function active(player,id)
  local s=sessions[player]
  assert(s and s.id==id,'This target picker is no longer active.')
  local v,data=context(player)
  if v~=s.vehicle or data~=s.data then
    sessions[player]=nil
    error('Vehicle changed. Reopen the target picker.',0)
  end
  return s
end

local function action(fn)
  local ok,value=pcall(fn)
  return ok and value or {success=false,message=tostring(value)}
end

local function owner(kind,id)
  local scope=groups[kind]=='feet' and 'pedals' or kind
  return scope..'|'..tostring(id)
end

function M.open(player,kind,editId,side)
  return action(function()
    assert(groups[kind] and kind~='wheelL' and kind~='wheelR','Invalid contact category.')
    assert(editId~=nil,'Enter editing mode to change the target.')
    if kind=='wheel' then assert(side=='L' or side=='R','Select a hand to change its target.') end
    local vehicle,data=context(player)
    assert(vehicle,'Enter a vehicle to change its target.')
    local points=inventory(data)
    local options={{value='',label='Automatic'}}
    for _,p in ipairs(points.animated)do
      options[#options+1]={value=p.value,label=p.label}
    end
    local key=kind=='wheel' and kind..side or kind
    local lease=owner(kind,editId)
    local draft=drafts[player] and drafts[player][lease]
    local choice=draft and draft.choices[key]
    local selected
    if choice then selected=points.byKey[choice.point]
    else selected=M.get(data,key) or (kind=='wheel' and M.get(data,'wheel')) end
    local value=''
    if selected then
      if selected.animated then value=selected.value
      else options[#options+1]={value='saved',label='Saved'};value='saved';selected=nil end
    end
    serial=serial+1
    local s={id=serial,vehicle=vehicle,vehicleId=vehicle:getID(),data=data,
      key=key,lease=lease,side=side,selected=selected}
    sessions[player]=s
    return {success=true,session=serial,options=options,selected=value}
  end)
end

function M.preview(player,id,key)
  return action(function()
    local s=active(player,id)
    local point=inventory(s.data).byKey[key]
    assert(key=='' or (point and point.animated),'This point is no longer available.')
    s.selected=point
    drafts[player]=drafts[player] or {}
    local edit=drafts[player][s.lease] or {vehicleId=s.vehicleId,data=s.data,choices={}}
    drafts[player][s.lease]=edit
    edit.choices[s.key]={point=key,side=s.side}
    return {success=true}
  end)
end

function M.close(player,id)
  return action(function()
    local s=sessions[player]
    if not s or s.id~=id then return {success=true} end
    sessions[player]=nil
    return {success=true}
  end)
end

function M.apply(document,player,kind,id)
  local lease=owner(kind,id)
  local edit=drafts[player] and drafts[player][lease]
  if not edit then return end
  local vehicle,data=context(player)
  assert(vehicle and vehicle:getID()==edit.vehicleId and data==edit.data,'Vehicle changed. Reopen the target picker.')
  local key=model(data)
  document.targets=type(document.targets)=='table' and document.targets or {}
  local targets=type(document.targets[key])=='table' and document.targets[key] or {}
  if targets.wheel and (edit.choices.wheelL or edit.choices.wheelR) then
    -- Preserve a previous shared reference for the unedited hand.
    targets.wheelL=targets.wheelL or targets.wheel
    targets.wheelR=targets.wheelR or targets.wheel
    targets.wheel=nil
  end
  local chosen={}
  for name,choice in pairs(edit.choices)do
    local point=inventory(data).byKey[choice.point]
    assert(choice.point=='' or point,'This point is no longer available.')
    if not point then targets[name]=nil
    elseif name=='lever' or name=='handbrake' then targets[name]={point=point.value,side=choice.side}
    else targets[name]=point.value end
    if point then chosen[name]=M.key(data,point) end
  end
  document.targets[key]=next(targets) and targets or nil
  if not next(document.targets)then document.targets=nil end
  return chosen
end

function M.finish(player,kind,id)
  local lease=owner(kind,id)
  local edits=drafts[player]
  if edits then
    edits[lease]=nil
    if not next(edits)then drafts[player]=nil end
  end
  local s=sessions[player]
  if s and s.lease==lease then sessions[player]=nil end
end

function M.finishOnly(player,kind,save)
  return action(function()
    assert(groups[kind],'Invalid contact category.')
    if save then
      local group=groups[kind]
      local document=deepcopy(files.get(group,true))
      if M.apply(document,player,kind,0) then files.save(group,document) end
    end
    M.finish(player,kind,0)
    return {success=true}
  end)
end

function M.pending(data,kind,player)
  local edits=drafts[player]
  if not edits then return end
  for _,edit in pairs(edits)do
    local choice=edit.data==data and edit.choices[kind]
    if choice then return inventory(data).byKey[choice.point],true end
  end
end

function M.wheelPoint(vehicle,data,side,player)
  local kind='wheel'..side
  local point,changed=M.pending(data,kind,player)
  if not changed then point=M.get(data,kind) end
  return M.position(vehicle,point)
end

function M.update()
  for player,s in pairs(sessions)do
    local vehicle,data=context(player)
    if vehicle~=s.vehicle or data~=s.data then sessions[player]=nil end
  end
end

function M.draw()
  for _,s in pairs(sessions)do
    local color=ColorF(.39,.8,.95,.78)
    local origin=s.vehicle:getPosition()
    for _,p in ipairs(inventory(s.data).animated)do
      if p~=s.selected then
        local point=relativePoint(s.vehicle,p)
        if point then debugDrawer:drawSphere(origin+point,.012,color,false) end
      end
    end
    local selected=M.position(s.vehicle,s.selected)
    if selected then
      local highlight=ColorF(1,.64,.1,1)
      debugDrawer:drawSphere(selected,.035,highlight,false)
      debugDrawer:drawTextAdvanced(selected,String(s.selected.label),highlight,true,false,ColorI(0,0,0,170))
    end
  end
end
return M
