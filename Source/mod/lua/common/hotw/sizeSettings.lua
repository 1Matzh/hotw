-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Independent size preferences; old calibration entries remain untouched.
local function newInstance(require,player)
local M={}
local files=require('hotw/calibrationFiles')
local cached
local function number(value)
  value=tonumber(value)
  return value and value==value and value>=.5 and value<=1.5 and value or 1
end
function M.current(vehicle,data,wheel)
  local car=tostring(data.vehicleDirectory or '')
  local body,hands,feet=files.get('body'),files.get('hands'),files.get('feet')
  if not cached or cached.car~=car or cached.wheel~=wheel or cached.bodyDoc~=body or cached.handsDoc~=hands or cached.feetDoc~=feet then
    cached={car=car,wheel=wheel,bodyDoc=body,handsDoc=hands,feetDoc=feet,
      body=number(body.scales and body.scales[car]),hands=number(hands.scales and hands.scales[wheel]),feet=number(feet.scales and feet.scales[car])}
    cached.key=string.format('%.3f:%.3f:%.3f',cached.body,cached.hands,cached.feet)
  end
  return cached
end
local function context()
  if gameplay_walk and gameplay_walk.isWalking(player) then return end
  local v=be:getPlayerVehicle(player);if not v then return end
  local bundle=core_vehicle_manager.getVehicleData(v:getID());local data=bundle and bundle.vdata
  if not data or not data.vehicleDirectory or data.vehicleDirectory=='' then return end
  local wheel=require('hotw/wheelSettings').resolve()
  return v,data,wheel and wheel.key
end
function M.state()
  local v,data,wheel=context()
  if not v then return {success=true,available=false}end
  local values=M.current(v,data,wheel)
  return {success=true,available=true,key=data.vehicleDirectory..'|'..tostring(wheel),handsAvailable=wheel~=nil,
    values={body=values.body,hands=values.hands,feet=values.feet}}
end
function M.apply(scope,value,owner)
  local ok,result=pcall(function()
    assert(scope=='body'or scope=='hands'or scope=='feet','Invalid size group.')
    local state=M.state();assert(state.available and state.key==owner,'Vehicle changed. Try again.')
    assert(type(value)=='number'and value==value and value>=.5 and value<=1.5,'Size must be between 50% and 150%.')
    local _,data,wheel=context();if scope=='hands'then assert(wheel,'No steering wheel found.')end
    local key=scope=='hands'and wheel or data.vehicleDirectory
    assert(key,'No steering wheel found.')
    local document=deepcopy(files.get(scope,true));document.scales=document.scales or{}
    document.scales[key]=tonumber(string.format('%.2f',value));files.save(scope,document)
    cached=nil;return M.state()
  end)
  return ok and result or {success=false,message=tostring(result)}
end
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
