-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local path='/settings/hotw/interior-cameras.json'
local defaults={enhanceddriver='enhanceddriver',dynamicdrivercamera='DynamicDriverCamera'}
local overrides

local function key(name)
  return type(name)=='string' and #name>0 and #name<=96 and not name:find('%c') and name:lower() or nil
end
local function native(name)
  return name=='driver' or name=='onboard.driver' or name:match('^occupant%.')~=nil
end
local function load()
  if overrides then return end
  overrides={}
  local saved=jsonReadFile and jsonReadFile(path)
  for name,value in pairs(type(saved)=='table' and type(saved.modes)=='table' and saved.modes or {})do
    if key(name)==name and not native(name) and (value==false or key(value)==name)then overrides[name]=value end
  end
end
function M.contains(name)
  local id=key(name)
  if not id then return false end
  if native(id)then return true end
  load()
  if overrides[id]~=nil then return overrides[id]~=false end
  return defaults[id]~=nil
end
local function active(player)
  local name=core_camera.getActiveCamName(player)
  local id=key(name)
  local vehicle=be:getPlayerVehicleID(player)
  if not id or not vehicle or vehicle<0 then return end
  local context=core_camera.getContextIdForPlayer and core_camera.getContextIdForPlayer(player)
  local cameras=core_camera.getCameraDataById(vehicle,context)
  return name,native(id)or cameras and cameras[name]~=nil or false
end
function M.state(player)
  load()
  local name,vehicleCamera=active(player)
  local id=key(name)
  local interior=M.contains(name)
  local names={}
  for id,value in pairs(defaults)do if overrides[id]==nil then names[#names+1]=value end end
  for _,value in pairs(overrides)do if value then names[#names+1]=value end end
  table.sort(names)
  return {success=true,current=name,interior=interior,canAdd=vehicleCamera==true and not interior,
    canRemove=interior and not native(id),modes=names}
end
function M.change(player,action,name)
  load()
  if action=='add' then
    local current,vehicleCamera=active(player)
    if not vehicleCamera or name~=current or M.contains(name)then
      return {success=false,message='Switch to the vehicle camera you want to add.'}
    end
  elseif action~='remove' or not M.contains(name) then
    return {success=false,message='This camera cannot be changed.'}
  end
  local id=key(name)
  if not id or native(id)then return {success=false,message='This camera cannot be changed.'}end
  local nextModes={}
  for k,value in pairs(overrides)do nextModes[k]=value end
  if action=='add'then nextModes[id]=name
  elseif defaults[id]then nextModes[id]=false
  else nextModes[id]=nil end
  if FS:directoryCreate('/settings/hotw',true)==false or jsonWriteFile(path,{schema=1,modes=nextModes},true)==false then
    return {success=false,message='Could not save first-person cameras.'}
  end
  overrides=nextModes
  return M.state(player)
end
return M
