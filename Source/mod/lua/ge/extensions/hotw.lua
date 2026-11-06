-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Hands on the Wheel 0.5.0: shared characters, calibration and shift animation.
local M = {dependencies={'core_camera','gameplay_seatOccupants'}}
local preview = require('hotw/previewRenderer')
local wheelSettings = require('hotw/wheelSettings')
local motionBlurMask = require('hotw/motionBlurMask')
local passengers=require('hotw/passengers')
local passengersFailed=false
local armsEnabled = true
local armsFailed = false
local markersEnabled = false
local failed = false
local profiles = {}
local lastStatus = ''
local version = '0.5.0 beta'
local tabInput
local defaultProfile={center_m={0,0,0},radius_m=.19,lateral_axis={1,0,0},normal_axis={0,1,0}}
local steeringState={}

local function status(message)
  if message ~= lastStatus then
    lastStatus = message
    log('I', 'hotw', message)
  end
end

local function loadProfiles()
  passengersFailed=false
  profiles = jsonReadFile('/hotw/profiles.json') or {}
  failed = false
  local ok, err = pcall(preview.load)
  armsFailed = not ok
  if not ok then log('E', 'hotw', 'AC preview unavailable: ' .. tostring(err)) end
  status('Hands on the Wheel ' .. version .. ' loaded; waiting for player vehicle.')
  wheelSettings.register()
end

local function drawMarkers(dt,dtReal)
  if not require('hotw/uiSettings').get().general.enabled or failed then return end
  if gameplay_walk and gameplay_walk.isWalking() then
    require('hotw/editorCamera').stop(false)
    status('Driver is outside the vehicle.')
    return
  end
  local vehicle = be:getPlayerVehicle(0)
  if not vehicle then preview.reset(); status('Waiting for player vehicle.'); return end
  if settings.getValue('disableSteeringwheel') then
    status('Steering wheel is hidden in game settings.')
    return
  end
  local bundle = core_vehicle_manager.getVehicleData(vehicle:getID())
  local data = bundle and bundle.vdata
  if not data or not data.props then status('Waiting for vehicle props.'); return end

  -- Resolve fresh data each frame: never keep native prop handles across resets.
  local candidate = require('hotw/wheelSelector').select(data.props,true)
  if not candidate then status('No steering wheel found.'); return end
  local name = wheelSettings.keyFor(candidate)
  local profile = profiles[name] or defaultProfile
  if candidate.disabled or candidate.hidden then status('Steering prop hidden or disabled.'); return end
  local propObject = vehicle:getProp(candidate.pid)
  if not propObject then status('Steering prop not available.'); return end

  -- Same transform convention used by the game's live prop/light editor:
  -- live matrix translation is relative to vehicle position, with world orientation.
  local matrix = propObject:getLiveTransformWorld()
  local origin = matrix:getColumn(3) + vehicle:getPosition()
  local rotation = quat(matrix:toQuatF())
  local centerLocal = vec3(profile.center_m)
  local center = origin + rotation * centerLocal
  local lateral = vec3(profile.lateral_axis)
  local normal = vec3(profile.normal_axis)
  local left = origin + rotation * (centerLocal - lateral * profile.radius_m)
  local right = origin + rotation * (centerLocal + lateral * profile.radius_m)

  if not armsFailed then
    steeringState.value=propObject:getDataValue();steeringState.lock=(data.input and data.input.steeringWheelLock) or 450;steeringState.wheelKey=name
    local ok, err = pcall(preview.draw, vehicle, data, rotation, center, profile, armsEnabled, steeringState,dt,dtReal)
    if not ok then
      armsFailed = true
      log('E', 'hotw', 'AC preview stopped; markers remain available: ' .. tostring(err))
    end
  end
  require('hotw/editorCamera').update()
  require('hotw/handGizmo').draw()
  local interface=require('hotw/uiSettings').get()
  require('hotw/debugRenderer').draw(wheelSettings.currentValues())
  if not markersEnabled and not (interface.debug.enabled and interface.debug.wheel) then status('Hands active.'); return true end

  -- Depth testing is enabled so dashboard occlusion remains visible during QA.
  debugDrawer:drawSphere(center, 0.008, ColorF(1, 0.85, 0, 1), false)
  debugDrawer:drawSphere(left, 0.022, ColorF(0, 0.85, 1, 1), false)
  debugDrawer:drawSphere(right, 0.022, ColorF(1, 0.2, 0.2, 1), false)
  debugDrawer:drawLine(left, right, ColorF(0.8, 0.8, 0.8, 1), false)
  debugDrawer:drawLine(center, center + rotation * normal * 0.09, ColorF(1, 0.85, 0, 1), false)
  status('Drawing markers: ' .. tostring(candidate.originalMesh or candidate.mesh) .. ' (experimental calibration).')
  return true
end

local function onPreRender(dtReal,dtSim)
  if failed then motionBlurMask.update(dtReal);return end
  local ok, err = pcall(drawMarkers,dtSim or dtReal or 0,dtReal)
  if ok and err ~= true then preview.hide() end
  if not ok then
    preview.hide()
    failed = true
    log('E', 'hotw', 'Markers stopped after error: ' .. tostring(err) .. '. Use extensions.hotw.reload() after fixing.')
  end
  if not passengersFailed then
    local passengerOk,passengerError=pcall(passengers.step,dtSim or dtReal or 0,dtReal)
    if not passengerOk then passengersFailed=true;passengers.clear();log('E','hotw.passengers',tostring(passengerError))end
  end
  motionBlurMask.update(dtReal)
end

local function diagnostics()
  local vehicle = be:getPlayerVehicle(0)
  local result = {version = version, enabled = require('hotw/uiSettings').get().general.enabled, failed = failed, armsFailed = armsFailed, preview = preview.diagnostics(), status = lastStatus, wheels = {}}
  if vehicle then
    result.vehicleId = vehicle:getID()
    result.camera = core_camera.getActiveCamName(0)
    local bundle = core_vehicle_manager.getVehicleData(result.vehicleId)
    for _, prop in pairs(bundle and bundle.vdata and bundle.vdata.props or {}) do
      if prop.func == 'steering' then
        table.insert(result.wheels, {mesh = prop.mesh, originalMesh = prop.originalMesh, pid = prop.pid})
      end
    end
  end
  dump(result)
  return result
end

M.onExtensionLoaded = function()if scenetree and not scenetree.MissionGroup then require('hotw/paddleMeshes').clear()end;loadProfiles()end
M.onJbeamLoadingPhase2 = preview.inject
M.onExtensionUnloaded = function() if tabInput then tabInput.setEnabled(false) end; passengers.clear();wheelSettings.unregister(); preview.clear();require('hotw/paddleMeshes').clear(); wheelSettings.clearSession(); require('hotw/uiSettings').clearSession(); motionBlurMask.clear() end
M.onClientEndMission = function() if tabInput then tabInput.setEnabled(false) end; passengers.clear();passengersFailed=false;preview.clear();require('hotw/paddleMeshes').clear(); wheelSettings.clearSession(); require('hotw/uiSettings').clearSession(); motionBlurMask.clear() end
M.onPreRender = onPreRender
M.onCameraChanged = function()require('hotw/passengerOccupants').cameraChanged()end
local replayPosition
local function replayPresenceChanged()
  require('hotw/officialDriver').invalidate()
  require('hotw/passengerOccupants').invalidate()
end
M.onReplayCoreEvent = replayPresenceChanged
M.onReplayStateChanged = function(state)
  local position=state and state.state=='playback'and(state.framePositionSeconds or state.positionSeconds)
  if type(position)=='number'then
    if not replayPosition or position<replayPosition-.0001 or position-replayPosition>.5 or(state.paused and position~=replayPosition)then replayPresenceChanged()end
    replayPosition=position
  else replayPosition=nil end
end
M.onUpdate = function(dt)
  if tabInput then tabInput.step(dt) end
  require('hotw/characterColors').step()
end
M.setTabInput = function(value,editing)
  tabInput=tabInput or require('hotw/tabInput')
  return tabInput.setEnabled(value,editing)
end
-- Detailed reports are opt-in; normal gameplay performs no periodic disk writes.
M.writeRenderDiagnostics = function()
  local actorState=require('hotw/animatedActor').diagnostics()
  if actorState.actorAlive or require('hotw/fullBodyRenderer').diagnostics().drawing then
    jsonWriteFile('/settings/hotw_render_diagnostics.json',{
      version=version,status=lastStatus,actor=actorState,preview=preview.diagnostics()
    },true)
  end
end
M.onVehicleResetted = function(id)passengers.reset(id);preview.reset(id)end
M.onVehicleDestroyed = function(id)passengers.reset(id)end
M.onShiftEvent = function(id,kind,direction,token,phase) require('hotw/shiftAnimation').event(id,kind,direction,token,phase) end
M.onVehicleSwitched = preview.vehicleSwitched
M.onPlayerVehiclePresenceChanged = function(player)
  passengers.presenceChanged()
  -- 0.40 seat changes can reuse the same vehicle/vdata. Rebind once on the
  -- native event instead of copying presence and scanning seats every frame.
  if player==0 then require('hotw/officialDriver').invalidate() end
end
M.onBeforeWalkingModeToggled = function(walking)
  if walking then require('hotw/pedalSettings').clearSession(); require('hotw/editorCamera').stop(true); preview.hide() end
end
M.reload = loadProfiles
M.diagnostics = diagnostics
M.setEnabled = function(value)
  local ui=require('hotw/uiSettings');local settings=ui.state()
  settings.general.enabled=value==true;return ui.apply(settings)
end
M.setMarkersEnabled = function(value) markersEnabled = value == true end
M.setArmsEnabled = function(value) armsEnabled = value == true end
M.openHandEditor = wheelSettings.openEditor
M.previewHandEditor = wheelSettings.previewEditor
M.previewArmEditor = wheelSettings.previewArmEditor
M.applyBodyPosture = wheelSettings.applyPosture
M.resetHandEditor = wheelSettings.resetEditor
M.resetArmEditor = wheelSettings.resetArmEditor
M.closeHandEditor = wheelSettings.closeEditor
M.getPedalSettings = require('hotw/pedalSettings').state
M.openFootEditor = require('hotw/pedalSettings').openEditor
M.previewFootEditor = require('hotw/pedalSettings').previewEditor
M.resetFootEditor = require('hotw/pedalSettings').resetEditor
M.closeFootEditor = require('hotw/pedalSettings').closeEditor
M.getInterfaceSettings = require('hotw/uiSettings').state
M.getLeverSettings = require('hotw/leverSettings').state
M.openLeverEditor = require('hotw/leverSettings').open
M.previewLeverEditor = require('hotw/leverSettings').preview
M.resetLeverEditor = require('hotw/leverSettings').reset
M.closeLeverEditor = require('hotw/leverSettings').close
M.setLeverEditorActive = require('hotw/leverSettings').setActive
M.applyInterfaceSettings = require('hotw/uiSettings').apply
M.getCharacters = require('hotw/characters').state
M.selectCharacter = require('hotw/characters').select
M.getPassengers=passengers.state
M.setPassengerSeat=passengers.setSeat
M.setPassengerCharacterAllowed=passengers.setAllowed
M.setPassengerOptionLink=passengers.setOptionLink
M.setRearPassengerHeight=passengers.setRearHeight
M.getCharacterColors = function() return require('hotw/characterColors').state() end
M.applyCharacterColor = function(...) return require('hotw/characterColors').apply(...) end
M.getWheelSettings = wheelSettings.state
M.getSizeSettings = require('hotw/sizeSettings').state
M.applySizeSettings = require('hotw/sizeSettings').apply
-- Requested only while the Debug values panel is mounted; no background report.
M.getDebugValues = function()
  local character=require('hotw/characters').current()
  return {success=true,wheel=wheelSettings.state(),feet=require('hotw/pedalSettings').state(),
    lever=require('hotw/leverSettings').state(),interface=require('hotw/uiSettings').state(),
    character={id=character.id,name=character.name,author=character.author},
    colors=require('hotw/characterColors').state().values,
    sizes=require('hotw/sizeSettings').state(),motionBlur=motionBlurMask.diagnostics(),shift=require('hotw/shiftAnimation').diagnostics()}
end
M.applyWheelSettings = wheelSettings.apply
M.restoreWheelSettings = wheelSettings.restore
M.editHands = wheelSettings.edit
M.finishEditingHands = wheelSettings.finishEditing
M.beginHandDrag = wheelSettings.beginDrag
M.moveHandDrag = wheelSettings.moveDrag
M.endHandDrag = wheelSettings.endDrag
M.getHandGizmo = require('hotw/handGizmo').project
M.setHandEditorView = wheelSettings.setEditorView
M.copySupportLink = require('hotw/supportLink').copy
return M
