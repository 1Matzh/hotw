-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Shifter hand contacts share hands.json, keyed by mesh and anatomical hand.
local M={}
local files=require('hotw/calibrationFiles')
local owner,key,side,editor
local serial=0
local defaults
local zero={position={0,0,0},rotation={0,0,0},closure=0}
local function validate(value)
  assert(type(value)=='table','Invalid gear lever settings.')
  local closure=value.closure==nil and 0 or tonumber(value.closure)
  assert(closure and closure==closure and math.abs(closure)<=1,'Hand closure is out of range.')
  local result={position={},rotation={},closure=closure}
  for _,field in ipairs({'position','rotation','gripRotation'}) do
    if field~='gripRotation' or value[field]~=nil then
    assert(type(value[field])=='table','Missing gear lever adjustment.')
    result[field]={}
    local limit=field=='position' and .5 or 180
    for i=1,3 do
      local v=tonumber(value[field][i]);assert(v and v==v and math.abs(v)<=limit,'Gear lever adjustment is out of range.')
      result[field][i]=v
    end
    end
  end
  return result
end
local function defaultPose()
  if not defaults then defaults=(jsonReadFile('/hotw/handsDefaults.json')or{}).shifters or{} end
  local included=defaults[key] and defaults[key][side]
  if included then local ok,clean=pcall(validate,included);if ok then return clean,true end end
  return deepcopy(zero),false
end
local function saved()
  local doc=files.get('hands')
  local entry=type(doc.shifters)=='table' and doc.shifters[key]
  local value=type(entry)=='table' and entry[side]
  -- Unlabelled legacy poses belong to the right hand unless a side is specified.
  if not value and type(entry)=='table' and (entry.side or 'R')==side then value=entry end
  if value then local ok,clean=pcall(validate,value);if ok then return clean,true,false end end
  local value,included=defaultPose()
  return value,false,included
end
local pose=zero
local function editable(value)
  local result=deepcopy(value)
  if result.rotation[2]~=0 then
    result.gripRotation=result.gripRotation or {0,0,0}
    local angle=result.gripRotation[2]+result.rotation[2]
    result.gripRotation[2]=(angle+180)%360-180
    result.rotation[2]=0
  end
  return result
end
function M.detach()owner,key,side,editor=nil,nil,nil,nil;pose=zero end
function M.bind(mesh,id,hand)
  if key==mesh and owner==id and side==hand then return end
  M.detach();key,owner,side=mesh,id,hand
  if key then pose=saved() end
end
local function ready()
  local vehicle=be:getPlayerVehicle(0)
  return key and vehicle and vehicle:getID()==owner and not (gameplay_walk and gameplay_walk.isWalking())
end
function M.editing()return editor~=nil and not editor.paused end
function M.current()return pose end
function M.state()
  if not ready() then return {success=true,available=false,message='No gear lever found in this vehicle.'} end
  local _,hasSaved,hasDefault=saved()
  return {success=true,available=true,key=key,vehicleId=owner,side=side,hasSavedConfiguration=hasSaved,hasDefaultConfiguration=hasDefault,
    selected='lever',pedals={{value='lever',label='Gear lever'}},values={lever=editable(pose)},session=editor and editor.id}
end
local function action(fn)
  local ok,result=pcall(fn);return ok and result or {success=false,message=tostring(result)}
end
local function check(id)
  assert(ready() and editor and editor.id==id,'This gear lever editor is no longer active.')
end
function M.open()
  return action(function()
    assert(ready(),'No gear lever found in this vehicle.')
    if editor then editor.paused=false;return M.state() end
    serial=serial+1;editor={id=serial,original=deepcopy(pose)}
    pose=editable(pose)
    return M.state()
  end)
end
function M.setActive(id,enabled)
  return action(function()check(id);editor.paused=enabled~=true;return M.state()end)
end
function M.preview(id,values)
  return action(function()check(id);pose=validate(values.lever);return M.state()end)
end
function M.reset(id)
  return action(function()check(id);pose=defaultPose();return M.state()end)
end
function M.close(id,save)
  return action(function()
    check(id)
    if save then
      local doc=deepcopy(files.get('hands',true));doc.schema=1
      doc.shifters=type(doc.shifters)=='table' and doc.shifters or {}
      local entry=type(doc.shifters[key])=='table' and doc.shifters[key] or {}
      local ok,legacy=pcall(validate,entry)
      if ok then
        local original=entry.side=='L' and 'L' or 'R'
        entry[original]=entry[original] or legacy
        entry.position,entry.rotation,entry.gripRotation,entry.side=nil,nil,nil,nil
      end
      entry[side]=validate(pose);doc.shifters[key]=entry;files.save('hands',doc)
    else pose=editor.original end
    editor=nil;return M.state()
  end)
end
M.validate=validate
return M
