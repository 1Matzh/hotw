-- HandsOnTheWheels 0.5.0: wheel-relative hand placement and native drag previews.
local M = {}
local preview = require('hotw/previewRenderer')
local wheelSettings = require('hotw/wheelSettings')
local armsEnabled = true
local armsFailed = false
local enabled = true
local allCameras = false
local markersEnabled = false
local failed = false
local profiles = {}
local lastStatus = ''
local version = '0.5.0'

local function status(message)
  if message ~= lastStatus then
    lastStatus = message
    log('I', 'hotw', message)
  end
end

local function loadProfiles()
  profiles = jsonReadFile('/hotw/profiles.json') or {}
  failed = false
  local ok, err = pcall(preview.load)
  armsFailed = not ok
  if not ok then log('E', 'hotw', 'AC preview unavailable: ' .. tostring(err)) end
  status('Hands on the Wheel ' .. version .. ' loaded; waiting for driver camera.')
  wheelSettings.register()
end

local function drawMarkers()
  if not enabled or failed then return end
  local vehicle = be:getPlayerVehicle(0)
  if not vehicle then preview.reset(); status('Waiting for player vehicle.'); return end
  local visible = allCameras or core_camera.getActiveCamName(0) == 'driver'
  if settings.getValue('disableSteeringwheel') then
    status('Steering wheel is hidden in game settings.')
    return
  end
  local bundle = core_vehicle_manager.getVehicleData(vehicle:getID())
  local data = bundle and bundle.vdata
  if not data or not data.props then status('Waiting for vehicle props.'); return end

  -- Resolve fresh data each frame: never keep native prop handles across resets.
  local candidate, profile
  for _, prop in pairs(data.props) do
    local name = prop.originalMesh or prop.mesh
    if prop.func == 'steering' and prop.pid then
      if candidate then
        status('Multiple supported steering props; markers disabled to avoid a wrong match.')
        return
      end
      candidate, profile = prop, profiles[name] or {center_m={0,0,0},radius_m=.19,lateral_axis={1,0,0},normal_axis={0,1,0}}
    end
  end
  if not candidate then status('No supported wheel. Test a stock Gavril D-Series steering wheel.'); return end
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
    local ok, err = pcall(preview.draw, vehicle, data, rotation, center, profile, visible and armsEnabled, {value=propObject:getDataValue(), lock=(data.input and data.input.steeringWheelLock) or 450,wheelKey=wheelSettings.keyFor(candidate)})
    if not ok then
      armsFailed = true
      log('E', 'hotw', 'AC preview stopped; markers remain available: ' .. tostring(err))
    end
  end
  if not visible then status('Waiting for driver camera.'); return end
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

local function onPreRender()
  if failed then return end
  local ok, err = pcall(drawMarkers)
  if ok and err ~= true then preview.hide() end
  if not ok then
    preview.hide()
    failed = true
    log('E', 'hotw', 'Markers stopped after error: ' .. tostring(err) .. '. Use extensions.hotw.reload() after fixing.')
  end
end

local function diagnostics()
  local vehicle = be:getPlayerVehicle(0)
  local result = {version = version, enabled = enabled, failed = failed, armsFailed = armsFailed, preview = preview.diagnostics(), status = lastStatus, wheels = {}}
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

M.onExtensionLoaded = loadProfiles
M.onJbeamLoadingPhase2 = preview.inject
M.onExtensionUnloaded = function() wheelSettings.unregister(); preview.clear(); wheelSettings.clearSession(); require('hotw/uiSettings').clearSession() end
M.onClientEndMission = function() preview.clear(); wheelSettings.clearSession(); require('hotw/uiSettings').clearSession() end
M.onPreRender = onPreRender
local diagnosticTime=0
M.onUpdate = function(dt)
  diagnosticTime=diagnosticTime+(dt or 0)
  if diagnosticTime<5 then return end
  diagnosticTime=0
  local actorState=require('hotw/animatedActor').diagnostics()
  if actorState.actorAlive then
    jsonWriteFile('/settings/hotw_render_diagnostics.json',{
      version=version,status=lastStatus,actor=actorState,preview=preview.diagnostics()
    },true)
  end
end
M.onVehicleResetted = preview.reset
M.onVehicleSwitched = preview.vehicleSwitched
M.reload = loadProfiles
M.diagnostics = diagnostics
M.setEnabled = function(value) enabled = value == true end
M.setAllCameras = function(value) allCameras = value == true end
M.setMarkersEnabled = function(value) markersEnabled = value == true end
M.setArmsEnabled = function(value) armsEnabled = value == true end
M.openHandEditor = wheelSettings.openEditor
M.previewHandEditor = wheelSettings.previewEditor
M.previewArmEditor = wheelSettings.previewArmEditor
M.resetHandEditor = wheelSettings.resetEditor
M.resetArmEditor = wheelSettings.resetArmEditor
M.closeHandEditor = wheelSettings.closeEditor
M.getInterfaceSettings = require('hotw/uiSettings').state
M.applyInterfaceSettings = require('hotw/uiSettings').apply
M.getWheelSettings = wheelSettings.state
M.applyWheelSettings = wheelSettings.apply
M.restoreWheelSettings = wheelSettings.restore
M.editHands = wheelSettings.edit
M.finishEditingHands = wheelSettings.finishEditing
M.beginHandDrag = wheelSettings.beginDrag
M.moveHandDrag = wheelSettings.moveDrag
M.endHandDrag = wheelSettings.endDrag
M.getHandGizmo = require('hotw/handGizmo').project
return M
