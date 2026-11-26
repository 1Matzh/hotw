-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Visual paddle travel uses the same phase as each hand's paddle gesture.
local function newInstance(require,player)
local M={}
local owner,entries
local travel=.006
local function near(a,b)return a and b and(a-b):squaredLength()<1e-12 end
function M.side(p)
  if p.hotwPaddleSide=='R'or p.hotwPaddleSide=='L'then return p.hotwPaddleSide end
  local name=(p.originalMesh or p.mesh or''):lower()
  if not name:find('paddle',1,true)or p.func~='steering'then return end
  if name:find('right',1,true)or name:match('_r$')then return 'R'end
  if name:find('left',1,true)or name:match('_l$')then return 'L'end
end
local function setter(entry,prop,value)
  if entry.definition.baseTranslationGlobalRigid then prop:setBaseTranslationGlobalRigid(value)
  elseif entry.definition.baseTranslationGlobalElastic then prop:setBaseTranslationGlobalElastic(value)
  else prop:setBaseTranslationGlobal(value)end
end
local function restore(entry)
  if entry.last and entry.base and owner then
    local prop=owner:getProp(entry.definition.pid)
    if prop and near(prop:getBaseTranslationGlobal(),entry.last)then setter(entry,prop,entry.base)end
  end
  entry.last,entry.base=nil,nil
end
function M.restore()
  for _,entry in ipairs(entries or{})do pcall(restore,entry)end
end
function M.reset()M.restore();owner,entries=nil,nil end
function M.weight(channel)
  if not channel or(channel.clip~='up'and channel.clip~='down')then return 0 end
  local phase=math.max(0,math.min(1,(channel.time or 0)/math.max(1e-9,channel.duration or .42)))
  return math.sin(math.pi*phase)^2
end
function M.update(vehicle,data,state,anchor,axis)
  if owner~=vehicle or not entries or entries.data~=data then
    M.reset();owner=vehicle;entries={data=data}
    for _,p in pairs(data.props or{})do
      local side=M.side(p)
      if side and p.pid~=nil then entries[#entries+1]={side=side,definition=p}end
    end
  end
  if #entries==0 then return end
  local direction
  local function apply(entry)
    local p=entry.definition;local weight=M.weight(state and state[entry.side])
    if p.disabled or p.hidden or weight<1e-7 then restore(entry);return end
    local prop=vehicle:getProp(p.pid)
    if not prop or entry.blocked then return end
    local current=prop:getBaseTranslationGlobal()
    if entry.last and not near(current,entry.last)then
      entry.base,entry.last=nil,nil;entry.blocked=true;return
    end
    if not direction then
      local forward,up=vehicle:getDirectionVector(),vehicle:getDirectionVectorUp()
      local normal=axis and quat(anchor:getLiveTransformWorld():toQuatF())*vec3(axis)or forward
      if normal:squaredLength()<1e-12 then return end
      if normal:dot(forward)<0 then normal=-normal end
      direction=-(quatFromDir(-forward,up):inversed()*normal:normalized())
    end
    entry.base=entry.base or vec3(current)
    entry.last=entry.base+direction*(travel*weight)
    setter(entry,prop,entry.last)
  end
  for _,entry in ipairs(entries)do
    local ok,err=pcall(apply,entry)
    if not ok then pcall(restore,entry);entry.blocked=true;if log then log('W','hotw','Paddle movement unavailable: '..tostring(err))end end
  end
end
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
