-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Development-only 0.40 renderer/occupant inspection. Never shipped.
local M={}
local request,stage,elapsed,at=nil,0,0,0
local result={finished=false,success=false,checks={}}
local keepVelocity=false
local function capture(name) screenshot.doScreenshot(nil,nil,'/settings/hotw_040_'..name,'png') end
local function write() jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true) end
local function members(obj)
  local out={}
  local mt=getmetatable(obj)
  while type(mt)=='table' do
    for key,value in pairs(mt) do
      if type(key)=='string' then out[key]=type(value) end
    end
    for _,index in ipairs({1,2}) do
      for key,value in pairs(rawget(mt,index) or {}) do if type(key)=='string' then out[key]=type(value) end end
    end
    mt=rawget(mt,3)
  end
  return out
end
function M.onExtensionLoaded()
  local path='/settings/hotw_hand_anchor_request.json'
  request=jsonReadFile(path);FS:removeFile(path)
  if not request or not request.expires or request.expires<os.time() then request=nil end
end
function M.onUpdate(dt)
  if not request or result.finished then return end
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    if stage==0 and elapsed>4 then
      freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');stage=1;at=elapsed
    elseif stage==1 and elapsed-at>20 and be:getPlayerVehicle(0) then
      core_vehicles.replaceVehicle('scintilla',{});stage=2;at=elapsed
    elseif stage==2 and elapsed-at>15 then
      local vehicle=assert(be:getPlayerVehicle(0))
      result.camera=core_camera.getActiveCamName(0)
      result.body=require('hotw/fullBodyRenderer').diagnostics()
      result.seats=gameplay_seatOccupants.getSeats(vehicle:getID())
      result.presence=gameplay_seatOccupants.getPlayerPresence(0)
      local obj=assert(scenetree.findObject('hotwFullBodyDriver'))
      result.actorMethods=tableKeys(members(obj));result.actorFields=obj:getFields()
      result.vehicleMethods=tableKeys(members(vehicle))
      result.propMethods=tableKeys(members(vehicle:getProp(0)))
      result.flexMethods=tableKeys(members(vehicle:getRootNodeFlexmesh()))
      result.meshes={}
      local data=core_vehicle_manager.getVehicleData(vehicle:getID()).vdata
      for _,list in ipairs({data.props or {},data.flexbodies or {}}) do
        for _,mesh in pairs(list) do
          if (mesh.originalMesh or mesh.mesh or ''):find('character',1,true) then result.meshes[#result.meshes+1]=mesh end
        end
      end
      assert(result.body.drawing and result.body.interior,'0.40 occupant camera visibility failed')
      local hidden=require('hotw/officialDriver')
      hidden.restore()
      result.nativeVisible={}
      for _,mesh in ipairs(result.meshes) do result.nativeVisible[mesh.mesh]=vehicle:getMeshAlpha(mesh.mesh) end
      hidden.update(vehicle,data,true)
      result.nativeHidden={}
      for _,mesh in ipairs(result.meshes) do
        result.nativeHidden[mesh.mesh]=vehicle:getMeshAlpha(mesh.mesh)
      end
      for _,seat in ipairs(result.seats) do
        if seat.isDriver then
          for _,mesh in ipairs(result.meshes) do
            if mesh.partPath==seat.partPath then assert(vehicle:getMeshAlpha(mesh.mesh)==0,'Official driver still visible') end
          end
        end
      end
      result.checks[#result.checks+1]='occupant camera and driver-only suppression'
      settings.setValue('PostFXMotionBlurEnabled',true)
      settings.setValue('PostFXMotionBlurStrength',1.5)
      settings.setValue('PostFXMotionBlurPlayerVehicle',true)
      vehicle:queueLuaCommand("controller.mainController.setGearboxMode('realistic'); input.event('parkingbrake',0,1); input.event('throttle',0,1)")
      stage=3;at=elapsed
    elseif stage==3 and elapsed-at>2 then
      local vehicle=be:getPlayerVehicle(0)
      local velocity=vehicle:getDirectionVector()*35
      vehicle:applyClusterVelocityScaleAdd(vehicle:getRefNodeId(),0,velocity.x,velocity.y,velocity.z)
      stage=4;at=elapsed
    elseif stage==4 and elapsed-at>1 then
      capture('static');result.motionSpeed=be:getPlayerVehicle(0):getVelocity():length()
      stage=5;at=elapsed
    elseif stage==5 and elapsed-at>2 then
      keepVelocity=true;stage=6;at=elapsed
    elseif stage==6 and elapsed-at>1 then
      local obj=scenetree.findObject('hotwFullBodyDriver')
      local v=obj:getVelocity();result.suppliedVelocity={v.x,v.y,v.z}
      capture('velocity');stage=7;at=elapsed
    elseif stage==7 and elapsed-at>2 then
      settings.setValue('PostFXMotionBlurEnabled',false);stage=8;at=elapsed
    elseif stage==8 and elapsed-at>1 then
      capture('no_blur');stage=9;at=elapsed
    elseif stage==9 and elapsed-at>2 then
      result.finished=true;result.success=true;write()
    end
    if elapsed>150 then error('0.40 probe timed out') end
  end)
  if not ok then result.finished=true;result.error=tostring(err);result.stage=stage;write() end
end
function M.onPreRender()
  if keepVelocity and not result.finished then
    local obj=scenetree.findObject('hotwFullBodyDriver')
    local vehicle=be:getPlayerVehicle(0)
    if obj and vehicle then obj:setVelocity(vehicle:getVelocity()) end
  end
end
return M
