-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Test stock wheels across all catalogued models, without saving calibrations.
local M={}
local time,at,stage,index=0,0,0,1
local result={cases={}}
local catalog=jsonReadFile('/hotw/wheelCatalog.json')
local supported={}
for _,wheel in ipairs(catalog.wheels) do for _,model in ipairs(wheel.vehicles) do supported[model]=true end end
local cases={}
for _,model in ipairs(catalog.vehicles) do
  if supported[model.id] and model.id~='simple_traffic' and model.config then cases[#cases+1]={car=model.id,config='vehicles/'..model.id..'/'..model.config..'.pc'} end
end
for _,model in ipairs(catalog.vehicles) do
  if model.id=='etk800' then cases[#cases+1]={car='etk800',config='vehicles/etk800/'..model.config..'.pc',slot='etk800_steer',part='etk800_steer_paddles'} end
end
local override=jsonReadFile('/hotw/wheelValidationCases.json')
if override then cases=override end
local function write() jsonWriteFile('/settings/hotw_wheel_validation.json',result,true) end
local function nextStage(value) stage=value; at=time; result.stage=value; result.case=index; write() end
local function spawn()
  local c=cases[index]
  local cfg=jsonDecode(assert(readFile('/'..c.config),'Missing config '..c.config))
  if not cfg.parts then cfg={parts=cfg} end
  if c.part then cfg.parts[c.slot]=c.part end
  core_vehicles.replaceVehicle(c.car,{config=cfg})
  nextStage(2)
end
local function run()
  if stage==0 and time>6 then
    freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json'); nextStage(1)
  elseif stage==1 and time-at>12 and be:getPlayerVehicle(0) then spawn()
  elseif stage==2 and time-at>7 then
    core_camera.setByName(0,'driver',false)
    simTimeAuthority.pause(false)
    be:getPlayerVehicle(0):queueLuaCommand("input.event('steering',0.125,1)")
    nextStage(3)
  elseif stage==3 and time-at>3 then
    local state=extensions.hotw.getWheelSettings()
    local case=cases[index]
    assert(state.available,case.car..': '..tostring(state.message))
    if case.part then assert(state.key=='etk800_steer','Paddle wheel identity mismatch') end
    local actor=require('hotw/animatedActor').diagnostics()
    assert(actor.actorAlive and actor.meshUploads==0,case.car..': native actor unavailable')
    assert(math.abs(actor.steeringAngle or 0)>1,case.car..': wheel animation did not advance')
    local v=be:getPlayerVehicle(0)
    local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
    local selected=require('hotw/wheelSelector').select(data.props,true)
    local props={}
    local binding
    for _,p in pairs(data.props) do
      if p.func=='steering' then props[#props+1]={mesh=p.originalMesh or p.mesh,pid=p.pid} end
      if (p.originalMesh or p.mesh)=='hotw_arms_prop' then binding=p end
    end
    assert(binding and binding.idRef==selected.idRef and binding.idX==selected.idX and binding.idY==selected.idY,case.car..': wrong cabin binding')
    local file=jsonReadFile('/settings/hotw/wheels.json') or {}
    assert(state.hasSavedConfiguration==not not (file.wheels and file.wheels[state.key]),'Saved status mismatch')
    local function array(v) return {v.x,v.y,v.z} end
    local wheelObj=v:getProp(selected.pid)
    local bindingObj=v:getProp(binding.pid)
    local position=v:getPosition()
    local wheelOrigin=wheelObj:getLiveTransformWorld():getColumn(3)+position
    local bindingOrigin=bindingObj:getLiveTransformWorld():getColumn(3)+position
    assert((wheelOrigin-bindingOrigin):length()<.002,case.car..': arms anchor does not match the actual wheel pivot')
    result.cases[#result.cases+1]={vehicle=case.car,part=case.part,key=state.key,hasSavedConfiguration=state.hasSavedConfiguration,steeringProps=props,actor=actor,
      vehiclePosition=array(position),wheelOrigin=array(wheelObj:getLiveTransformWorld():getColumn(3)+position),bindingOrigin=array(bindingObj:getLiveTransformWorld():getColumn(3)+position),
      wheelBaseGlobal=array(wheelObj:getBaseTranslationGlobal()),bindingBaseGlobal=array(bindingObj:getBaseTranslationGlobal())}
    index=index+1
    if index>#cases then result.finished=true; result.success=true; stage=4; write()
    else spawn() end
  end
end
function M.update(dt)
  if result.finished then return end
  time=time+(dt or 0)
  local ok,err=pcall(run)
  if not ok then result.finished=true; result.success=false; result.error=tostring(err); write() end
end
return M
