-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Development-only: direct animated references without geometry discovery.
local M={}
local request,stage,elapsed,at,index=nil,0,0,0,0
local result={finished=false,success=false,cases={},searches=0,measurements=0}
local trigger,measure,session,values,builds,before
local cases={
  {model='rrgst',config='/vehicles/rrgst/blackLHD.pc'},
  {model='rrgst',config='/vehicles/rrgst/blackRHD.pc'},
  {model='levante_ken',config='/vehicles/levante_ken/blackedition.pc'},
  {model='levante_ken',config='/vehicles/levante_ken/blackedition_UK.pc'},
  {model='slivki',config='/vehicles/slivki/Silvia Spec-R (M).pc'}
}
cases=jsonReadFile('/hotw/testing/pedal-cases.json') or cases
local function nextStage(n) stage=n;at=elapsed end
local function body() return require('hotw/fullBodyRenderer').diagnostics() end
local function nextCase()
  index=index+1
  if index>#cases then
    assert(result.searches==0 and result.measurements==0,'Direct references started geometry discovery')
    assert(jsonReadFile('/settings/hotw/feet.json').metadata=='preserve','Manual save erased existing metadata')
    result.success=true;result.finished=true;result.variant=request.variant
  else
    before=readFile('/settings/hotw/feet.json')
    core_vehicles.replaceVehicle(cases[index].model,{config=cases[index].config});nextStage(2)
  end
end
local function references()
  local v=assert(be:getPlayerVehicle(0));local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
  return v,require('hotw/pedalTargets').editorProps(v,data)
end
local function verify(signal,edited)
  local renderer=require('hotw/fullBodyRenderer');local diag=body()
  assert(diag.drawing and diag.actorCount==1,'Character is not drawing: '..tostring(extensions.hotw.diagnostics().status))
  local foot=diag.feet.R;local pad=assert(diag.pedals[signal],'Pedal target missing')
  assert(foot.mesh==pad.mesh,'Wrong active pedal')
  assert((vec3(foot.contact)-vec3(foot.target)):length()<.002,'Toe left target')
  local text,expected=renderer.getNativeFoot('R');local n={}
  for token in text:gmatch('%S+') do n[#n+1]=assert(tonumber(token)) end
  assert(#n==7 and (vec3(n[1],n[2],n[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native ankle differs from pose')
  local v,props=references();local p=assert(props[signal]);local prop=assert(v:getProp(p.pid))
  local actor=assert(scenetree.findObject('hotwFullBodyDriver'))
  local actual=actor:getPosition()+quat(actor:getTransform():toQuatF())*vec3(foot.contact)
  -- Official presets can change the base toe contact even before editing.
  -- Reconstruct the expected prop-local point independently of the renderer.
  local calibration=require('hotw/pedalSettings').calibration(p.key)
  local contact=calibration and calibration.contact or p.poseContact or p.contact
  local localPoint=vec3(contact.position)
  if calibration then
    local normal=vec3(contact.normal):normalized()
    local forward=vec3(contact.forward)
    forward=(forward-normal*forward:dot(normal)):normalized()
    local side=forward:cross(normal):normalized()
    local offset=calibration.position
    localPoint=localPoint+side*offset[1]+forward*offset[2]+normal*offset[3]
  end
  local live=prop:getLiveTransformWorld()
  local target=live:getColumn(3)+v:getPosition()+quat(live:toQuatF())*localPoint
  assert((actual-target):length()<.003,'Toe does not follow native prop and saved offset')
  if diag.pedals.clutch then
    assert(not diag.feet.L.resting and (vec3(diag.feet.L.contact)-vec3(diag.feet.L.target)):length()<.002,'Clutch foot lost its target')
  else assert(diag.feet.L.resting,'Left foot should rest without a clutch') end
  return diag
end
function M.onExtensionLoaded()
  local path='/settings/hotw_hand_anchor_request.json'
  request=jsonReadFile(path);FS:removeFile(path)
  if not request or not request.expires or request.expires<os.time() then request=nil;return end
  jsonWriteFile('/settings/hotw/feet.json',{schema=1,poses={},metadata='preserve'},true)
  require('hotw/pedalTargets').clear();assert(require('hotw/characters').select('default').success)
  local geometry=require('hotw/pedalGeometry');measure=geometry.measure
  geometry.measure=function(...) result.measurements=result.measurements+1;return measure(...) end
  trigger=guihooks.trigger
  guihooks.trigger=function(name,value,...)
    if name=='toastrMsg' and type(value)=='table' and value.label=='hotw-pedal-loading' then result.searches=result.searches+1 end
    return trigger(name,value,...)
  end
end
function M.onUpdate(dt)
  if not request or result.finished then return end
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    local settings=require('hotw/pedalSettings')
    if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
    elseif stage==1 and elapsed-at>18 and be:getPlayerVehicle(0) then nextCase()
    elseif stage==2 and elapsed-at>10 then
      local v,props=references()
      assert(props.throttle and props.brake,'Animated references missing')
      assert(props.throttle.contact and props.brake.contact,'Unknown geometry blocked a target')
      if index<=4 and not cases[index].official then assert(props.throttle.propReference and props.brake.propReference,'Expected direct native references') end
      assert(settings.state().available,'Manual Feet editor unavailable')
      guihooks.trigger('HotwDriveTestResume');simTimeAuthority.clearPauseStack();be:setPhysicsRunning(true)
      v:queueLuaCommand("controller.mainController.setGearboxMode('realistic'); electrics.setIgnitionLevel(0); input.event('parkingbrake',1,1); input.event('brake',0,1); input.event('throttle',0.7,1)")
      nextStage(3)
    elseif stage==3 and elapsed-at>3 then
      verify('throttle',false);assert(body().pedals.throttle.value>.5,'Accelerator did not animate')
      assert(readFile('/settings/hotw/feet.json')==before,'Loading or driving saved pedal settings automatically')
      local opened=settings.openEditor();session=assert(opened.session,opened.message)
      values=deepcopy(opened.values);values.brake.position={.02,0,0};values.brake.rotation={7,-9,11}
      assert(settings.previewEditor(session,values,'brake').success)
      local _,props=references();values.brake.contact=deepcopy(props.brake.poseContact or props.brake.contact)
      be:getPlayerVehicle(0):queueLuaCommand("input.event('throttle',0,1); input.event('brake',1,1); input.event('clutch',1,1)")
      nextStage(4)
    elseif stage==4 and elapsed-at>2 then
      verify('brake',true);assert(body().pedals.brake.value>.9,'Brake did not animate')
      assert(readFile('/settings/hotw/feet.json')==before,'Preview saved settings before Save')
      assert(settings.closeEditor(session,true).success)
      require('hotw/pedalTargets').clear()
      assert(settings.state().hasSavedConfiguration,'Manual adjustment was not saved')
      if index==1 then assert(require('hotw/characters').select('brian').success) end
      nextStage(5)
    elseif stage==5 and elapsed-at>3 then
      verify('brake',true);builds=body().builds
      be:getPlayerVehicle(0):reset();nextStage(6)
    elseif stage==6 and elapsed-at>4 then
      assert(body().builds==builds,'Reset rebuilt the character')
      local opened=settings.openEditor();session=assert(opened.session,opened.message)
      assert(opened.values.brake.rotation[1]==7 and opened.values.brake.position[1]==.02,'Reset lost saved pose')
      assert(settings.previewEditor(session,opened.values,'brake').success);nextStage(7)
    elseif stage==7 and elapsed-at>2 then
      local diag=verify('brake',true);assert(settings.closeEditor(session,false).success)
      result.cases[#result.cases+1]={model=cases[index].model,config=cases[index].config,pedals=deepcopy(diag.pedals),manualSave=true,noAutomaticWrites=true,reset=true,builds=builds}
      nextCase()
    end
    if elapsed>360 then error('Direct pedal validation timed out at case '..index..', stage '..stage) end
  end)
  if not ok then result.error=tostring(err);result.stage=stage;result.index=index;result.finished=true end
  if result.finished then
    guihooks.trigger=trigger;require('hotw/pedalGeometry').measure=measure
    jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true)
  end
end
function M.onExtensionUnloaded() if trigger then guihooks.trigger=trigger end end
return M
