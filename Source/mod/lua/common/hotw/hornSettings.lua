-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- A wheel-local contact offset; the authored gesture and fingers stay intact.
local function newInstance(require,player)
local M={}
local files=require('hotw/calibrationFiles')
local picker=require('hotw/targetPicker')
local owner,key,editor,pose
local serial=0
local function zero()return {position={0,0,0},rotation={0,0,0},gripRotation={0,0,0}}end
local function validate(value)
  assert(type(value)=='table','Invalid horn adjustment.')
  local result=zero()
  for _,field in ipairs({'position','rotation','gripRotation'})do
    local source=value[field]or{0,0,0}
    assert(type(source)=='table','Invalid horn adjustment.')
    for i=1,3 do
      local n=tonumber(source[i]);local limit=field=='position'and .5 or 180
      assert(n and n==n and math.abs(n)<=limit,'Horn adjustment is out of range.')
      result[field][i]=n
    end
  end
  return result
end
local function saved()
  local doc=files.get('hands');local value=type(doc.horns)=='table'and doc.horns[key]
  if value then local ok,result=pcall(validate,value);if ok then return result,true end end
  return zero(),false
end
function M.detach()
  if editor then picker.finish(player,'horn',editor.id) end
  owner,key,editor,pose=nil,nil,nil,nil
end
local appliedDocument
function M.bind(mesh,id)
  local document=files.get('hands')
  if key==mesh and owner==id then
    if key and not editor and appliedDocument~=document then pose=saved() end
    appliedDocument=document
    return
  end
  appliedDocument=document
  M.detach();key,owner=mesh,id;if key then pose=saved()end
end
function M.targetKey(wheel,data)
  local selected=data and picker.get(data,'horn')
  return selected and picker.key(data,selected) or wheel,selected
end
local function ready()
  local current,_,data=require('hotw/wheelSettings').resolve()
  if current then M.bind(M.targetKey(current.key,data),current.vehicleId)else M.detach()end
  return key~=nil
end
function M.current()return pose end
function M.editing()return editor~=nil and not editor.paused end
function M.state()
  if not ready()then return {success=true,available=false,message='No steering wheel found.'}end
  local _,hasSaved=saved()
  return {success=true,available=true,key=key,vehicleId=owner,side='R',selected='horn',
    pedals={{value='horn',label='Horn'}},values={horn=deepcopy(pose)},session=editor and editor.id,hasSavedConfiguration=hasSaved}
end
local function action(fn)local ok,value=pcall(fn);return ok and value or{success=false,message=tostring(value)}end
local function check(id)assert(ready()and editor and editor.id==id,'This horn editor is no longer active.')end
function M.open()
  return action(function()
    assert(ready(),'No steering wheel found.')
    if editor then editor.paused=false else serial=serial+1;editor={id=serial,original=deepcopy(pose)}end
    return M.state()
  end)
end
function M.setActive(id,active)return action(function()check(id);editor.paused=active~=true;return M.state()end)end
function M.preview(id,values)return action(function()check(id);pose=validate(values.horn);return M.state()end)end
function M.reset(id)return action(function()check(id);pose=zero();return M.state()end)end
function M.close(id,save)
  return action(function()
    check(id)
    if save then
      local doc=deepcopy(files.get('hands',true));doc.schema=1;doc.horns=type(doc.horns)=='table'and doc.horns or{}
      local chosen=picker.apply(doc,player,'horn',id)
      doc.horns[chosen and chosen.horn or key]=validate(pose);files.save('hands',doc)
    else pose=editor.original end
    picker.finish(player,'horn',id);editor=nil;return M.state()
  end)
end
M.validate=validate
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
