-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Hands on the Wheel: shared characters, calibration and shift animation.
local M = {dependencies={'core_camera'}}
local propSignals = require('hotw/propSignals')
local preview = require('hotw/previewRenderer')
local splitDrivers = require('hotw/splitScreenDrivers')
local wheelSettings = require('hotw/wheelSettings')
local targetPicker = require('hotw/targetPicker')
local cameraPolicy = require('hotw/cameraPolicy')
local passengers=require('hotw/passengers')
local passengersFailed=false
local armsEnabled = true
local armsFailed = false
local markersEnabled = false
local failed = false
local profiles = {}
local lastStatus = ''
local version = '1.0.2'
function M.getVersion() return version end
local tabInput
local uiSettings=require('hotw/uiSettings')
local materialMotionBlur=require('hotw/materialMotionBlur')
local characterHub=require('hotw/characterHub')
local deactivating=false
local occupantRefresh=false
local occupantCacheDirty=false
local occupantsReleased=false
local occupantVisualRefresh={}
local occupantReloadPlayers
local startOccupantReload
local occupantAssignmentLock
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
  targetPicker.clear()
  profiles = jsonReadFile('/hotw/profiles.json') or {}
  failed = false
  splitDrivers.clear()
  local ok, err = pcall(preview.load)
  armsFailed = not ok
  if not ok then log('E', 'hotw', 'AC preview unavailable: ' .. tostring(err)) end
  status('Hands on the Wheel ' .. version .. ' loaded; waiting for player vehicle.')
  wheelSettings.register()
end

local function resolveWheel(vehicle)
  local bundle=core_vehicle_manager.getVehicleData(vehicle:getID())
  local data=bundle and bundle.vdata
  if not data or not data.props then return nil,'Waiting for vehicle props.' end
  local candidate,selected,key,point=wheelSettings.reference(vehicle,data)
  local prop=candidate and not candidate.hidden and not candidate.disabled and vehicle:getProp(candidate.pid)
  if not prop and not point then return nil,'No steering wheel found.' end
  local manualWheel=selected and selected.kind=='prop' and selected.definition==candidate and candidate or nil
  return data,{candidate=candidate,prop=prop,point=point,key=key,manualWheel=manualWheel}
end

local function renderDriver(renderer,steering,vehicle,data,wheel,dt,dtReal)
  local candidate,prop=wheel.candidate,wheel.prop
  local autoKey=candidate and wheelSettings.keyFor(candidate)
  local profile=profiles[autoKey] or defaultProfile
  local matrix=prop and prop:getLiveTransformWorld()
  local rotation=matrix and quat(matrix:toQuatF()) or quatFromDir(-vehicle:getDirectionVector(),vehicle:getDirectionVectorUp())
  local center=wheel.point or matrix:getColumn(3)+vehicle:getPosition()+rotation*vec3(profile.center_m)
  local signal=prop
  if not signal then
    for _,p in pairs(data.props)do
      if p.func=='steering' and p.pid~=nil and not p.disabled then
        signal=vehicle:getProp(p.pid)
        if signal then break end
      end
    end
  end
  steering.value=propSignals.getValue(vehicle,signal,signal and signal.func or 'steering') or 0
  steering.lock=(data.input and data.input.steeringWheelLock) or 450
  steering.wheelKey=wheel.key or autoKey
  local drawn=renderer.draw(vehicle,data,rotation,center,profile,armsEnabled,steering,dt,dtReal,wheel.point,wheel.manualWheel)
  return center,rotation,profile,drawn
end

local function drawWheelReference(center,rotation,profile)
  local lateral=rotation*vec3(profile.lateral_axis)*profile.radius_m
  local left,right=center-lateral,center+lateral
  local normal=vec3(profile.normal_axis)
  debugDrawer:drawSphere(center, 0.008, ColorF(1, 0.85, 0, 1), false)
  debugDrawer:drawSphere(left, 0.022, ColorF(0, 0.85, 1, 1), false)
  debugDrawer:drawSphere(right, 0.022, ColorF(1, 0.2, 0.2, 1), false)
  debugDrawer:drawLine(left, right, ColorF(0.8, 0.8, 0.8, 1), false)
  debugDrawer:drawLine(center, center + rotation * normal * 0.09, ColorF(1, 0.85, 0, 1), false)
end

local function drawSecondary(renderer,vehicle,steering,dt,dtReal,player)
  local data,wheel=resolveWheel(vehicle)
  if not data then return false end
  local center,rotation,profile,drawn=renderDriver(renderer,steering,vehicle,data,wheel,dt,dtReal)
  local debug=uiSettings.get(player).debug
  if debug.enabled and debug.wheel then drawWheelReference(center,rotation,profile) end
  return drawn
end

local function drawMarkers(dt,dtReal)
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
  local data,wheel=resolveWheel(vehicle)
  if not data then status(wheel);return end
  local center,rotation,profile
  if not armsFailed then
    local ok,result
    ok,result,rotation,profile=pcall(renderDriver,preview,steeringState,vehicle,data,wheel,dt,dtReal)
    if not ok then
      armsFailed = true
      log('E','hotw','Driver preview stopped: '..tostring(result))
    else center=result end
  end
  require('hotw/editorCamera').update()
  require('hotw/handGizmo').draw()
  local interface=require('hotw/uiSettings').get()
  require('hotw/debugRenderer').draw(wheelSettings.currentValues())
  if not markersEnabled and not (interface.debug.enabled and interface.debug.wheel) then status('Hands active.'); return true end

  -- Depth testing is enabled so dashboard occlusion remains visible during QA.
  if center then drawWheelReference(center,rotation,profile) end
  status('Drawing wheel markers.')
  return true
end

local function onPreRender(dtReal,dtSim)
  if deactivating then return end
  targetPicker.update()
  targetPicker.draw()
  local dt=dtSim or dtReal or 0
  local players=splitDrivers.players()
  local enabled=uiSettings.get().general.enabled
  local primary=not players
  for _,player in ipairs(players or {})do if player==0 then primary=true;break end end
  local ok,err=true,nil
  if enabled and primary and not failed then ok,err=pcall(drawMarkers,dt,dtReal) end
  if ok and err ~= true then preview.hide() end
  if not ok then
    preview.hide()
    failed = true
    log('E', 'hotw', 'Markers stopped after error: ' .. tostring(err) .. '. Use extensions.hotw.reload() after fixing.')
  end
  local secondary=enabled and not settings.getValue('disableSteeringwheel') and players or nil
  splitDrivers.update(secondary,primary and be:getPlayerVehicle(0),drawSecondary,dt,dtReal)
  if not passengersFailed then
    local passengerOk,passengerError=pcall(passengers.step,dtSim or dtReal or 0,dtReal)
    if not passengerOk then passengersFailed=true;passengers.clear();log('E','hotw.passengers',tostring(passengerError))end
  end
end

local function diagnostics()
  local vehicle = be:getPlayerVehicle(0)
  local result = {version = version, enabled = require('hotw/uiSettings').get().general.enabled, failed = failed, armsFailed = armsFailed, preview = preview.diagnostics(), splitDrivers=splitDrivers.diagnostics(), status = lastStatus, wheels = {}}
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

M.onExtensionLoaded = function()
  local jbeamMeshs=require('jbeam/sections/meshs')
  if jbeamMeshs and not jbeamMeshs._hotwWrapped then
    local origProcess=jbeamMeshs.process
    jbeamMeshs._hotwWrapped=true
    jbeamMeshs.process=function(objID,vehicleObj,vdata)
      if not deactivating and extensions.hotw and extensions.hotw.onJbeamLoadingPhase2 then
        local ok,err=pcall(extensions.hotw.onJbeamLoadingPhase2,1,objID,vdata)
        if not ok then log('E','hotw','onJbeamLoadingPhase2 hook failed: '..tostring(err)) end
      end
      return origProcess(objID,vehicleObj,vdata)
    end
  end
  require('hotw/rigCache').cleanLegacySplit()
  if scenetree and not scenetree.MissionGroup then require('hotw/paddleMeshes').clear() end
  loadProfiles()
  occupantCacheDirty=true
  occupantRefresh=true
end
local emptyOccupant='hotw_native_occupant_empty'
local function nativeOccupantPart(entry)
  return type(entry.partPath)=='string' and entry.partPath:match('/occupant_generic$')~=nil
end

local function replaceOccupantMeshes(entries,stockMesh)
  for _,entry in pairs(entries or {}) do
    if entry.mesh==stockMesh and nativeOccupantPart(entry) then
      entry.mesh=emptyOccupant
    end
  end
end

function M.onJbeamLoadingPhase2(progress,id,vehicle)
  if deactivating then return end
  vehicle.hotwNativeOccupantsHidden=uiSettings.get().general.enabled
  if vehicle.hotwNativeOccupantsHidden then
    replaceOccupantMeshes(vehicle.props,'character_head')
    replaceOccupantMeshes(vehicle.flexbodies,'character_torso')
  end
  preview.inject(progress,id,vehicle)
end

local function modId(mod)
  return type(mod)=='table' and tostring(mod.modID):upper()
end

local function refreshHubAddon(updatedArchive)
  -- The old bridge must deliver the restart notice after its ZIP is remounted.
  if not characterHub.isUpdateRemount(updatedArchive) then characterHub.stop() end
  guihooks.trigger('HotwCharactersChanged')
end

function M.onModDeactivated(mod)
  local id=modId(mod)
  if id=='HOTWHUB' then refreshHubAddon();return end
  if id~='HANDSONTHEWHEEL' or FS:fileExists('/scripts/hotw/modScript.lua') then return end
  targetPicker.clear()
  startOccupantReload()
  if type(be.queueAllObjectLua)=='function' then
    be:queueAllObjectLua("if extensions.hotw_shiftEvents then extensions.unload('hotw_shiftEvents') end")
  end
  deactivating=true
  materialMotionBlur.stop()
  occupantCacheDirty=true
  occupantsReleased=false
  if tabInput then tabInput.setEnabled(false) end
  passengers.clear()
  splitDrivers.clear()
  preview.hide()
  wheelSettings.unregister()
end

function M.onModActivated(mod)
  local id=modId(mod)
  if id=='HOTWHUB' then refreshHubAddon(mod.fullpath);return end
  if id~='HANDSONTHEWHEEL' then return end
  if deactivating then
    deactivating=false
    wheelSettings.register()
  end
  occupantRefresh=true
  occupantCacheDirty=true
  occupantsReleased=false
end

local function occupantMeshesNeedRefresh(entries,stockMesh,needsEmpty)
  for _,entry in pairs(entries or {}) do
    local mesh=entry.originalMesh or entry.mesh
    if nativeOccupantPart(entry) and (needsEmpty and mesh==stockMesh or not needsEmpty and mesh==emptyOccupant) then
      return true
    end
  end
  return false
end

local function reloadPlayers()
  local players=splitDrivers.players() or (core_multiseat and core_multiseat.getPlayers())
  return players and #players>0 and players or {0}
end

local function playerCamera(player)
  return player==0 and cameraPolicy or splitDrivers.module(player,'hotw/cameraPolicy')
end

local function rememberDriverBeforeReplacement(id,data)
  for _,player in ipairs(reloadPlayers())do
    if be:getPlayerVehicleID(player)==id then
      local policy=playerCamera(player)
      if policy then policy.prepareVehicleReplacement(id,data) end
    end
  end
end

function M.onBeforeVehicleReplaced(id)
  if not uiSettings.get().general.enabled then return end
  local bundle=core_vehicle_manager.getVehicleData(id)
  if bundle and bundle.vdata then rememberDriverBeforeReplacement(id,bundle.vdata) end
end

startOccupantReload=function()
  if occupantReloadPlayers then return end
  local players=reloadPlayers()
  local snapshot={}
  for _,player in ipairs(players)do
    local id=be:getPlayerVehicleID(player)
    local context=core_camera.getContextIdForPlayer and core_camera.getContextIdForPlayer(player)
    if id and id>=0 then
      local camState=core_camera.getContextCameraState and core_camera.getContextCameraState(context) or {cam=core_camera.getActiveCamName and core_camera.getActiveCamName(player)}
      snapshot[player]={id=id,camera=camState}
    end
  end
  occupantReloadPlayers=snapshot
  -- Native vehicle loading asks multiseat to fill free assignments. Keep
  -- the current devices assigned while the cars disappear and reappear.
  local multiseat=core_multiseat
  if #players>1 and multiseat and multiseat.beginConfigurationEdit
    and multiseat.endConfigurationEdit and multiseat.isConfigurationEditActive
    and not multiseat.isConfigurationEditActive() then
    multiseat.beginConfigurationEdit()
    occupantAssignmentLock=multiseat
  end
end

local function releaseOccupantAssignments()
  local multiseat=occupantAssignmentLock
  occupantAssignmentLock=nil
  if multiseat then multiseat.endConfigurationEdit() end
end

local function finishReloadPlayers()
  if next(occupantVisualRefresh) or not occupantReloadPlayers then return end
  local snapshot=occupantReloadPlayers
  occupantReloadPlayers=nil
  local ok,err=pcall(function()
    for _,player in ipairs(reloadPlayers())do
      local saved=snapshot[player]
      local vehicle=saved and be:getObjectByID(saved.id)
      if vehicle then
        if be:getPlayerVehicleID(player)~=saved.id then be:enterVehicle(player,vehicle) end
        local context=core_camera.getContextIdForPlayer and core_camera.getContextIdForPlayer(player)
        if saved.camera then
          if core_camera.setContextCameraState and (context or player==0) then
            core_camera.setContextCameraState(context,saved.camera)
          elseif saved.camera.cam and core_camera.setByName then
            core_camera.setByName(player,saved.camera.cam,false)
          end
        end
        if not uiSettings.get().general.enabled then
          local bundle=core_vehicle_manager.getVehicleData(saved.id)
          local policy=playerCamera(player)
          if policy and bundle and bundle.vdata then policy.updatePresence(vehicle,bundle.vdata,true) end
        end
      end
    end
  end)
  releaseOccupantAssignments()
  if not ok then log('E','hotw','Could not restore player assignments: '..tostring(err)) end
end

local function refreshOccupants()
  if occupantCacheDirty then
    -- Phase 2 runs before the native spawn cache is encoded. A reload alone
    -- reuses those substituted meshes and never calls our Phase 2 hook again.
    local loader=require('jbeam/loader')
    if loader.onFileChanged then loader.onFileChanged() end
    occupantCacheDirty=false
  end
  -- Reloading during playback would replace recorded vehicle state. Keep the
  -- pending restoration (and extension on repository disable) until playback ends.
  if core_replay and core_replay.getState()=='playback' then return false end
  local needsEmpty=not deactivating and uiSettings.get().general.enabled
  -- Reload restores geometry before the occupant renderer refreshes its alpha.
  -- Finish once the new vehicle data has settled, using the native reset sync.
  for id,pending in pairs(occupantVisualRefresh)do
    local vehicle=be:getObjectByID(id)
    local bundle=core_vehicle_manager.getVehicleData(id)
    local current=bundle and bundle.vdata
    if not vehicle then occupantVisualRefresh[id]=nil
    elseif current and current~=pending.data then
      pending.frames=pending.frames+1
      if pending.frames>=2 then
        vehicle:setField('autoEnterVehicle',0,pending.autoEnterVehicle)
        local native=gameplay_seatOccupants
        if not needsEmpty and native then
          if native.onVehicleResetted then native.onVehicleResetted(id)end
          if native.refreshOccupantMeshes then native.refreshOccupantMeshes(id)end
        end
        occupantVisualRefresh[id]=nil
      end
    end
  end
  -- Phase 2 affects every spawned vehicle, including parked/previous vehicles.
  -- Snapshot IDs because reloading may change the native object collection.
  local ids={}
  for i=0,be:getObjectCount()-1 do
    local vehicle=be:getObject(i)
    if vehicle then ids[#ids+1]=vehicle:getID() end
  end
  for _,id in ipairs(ids) do
    local vehicle=be:getObjectByID(id)
    local bundle=core_vehicle_manager.getVehicleData(id)
    local data=bundle and bundle.vdata
    if vehicle and data and not occupantVisualRefresh[id] and (occupantMeshesNeedRefresh(data.props,'character_head',needsEmpty)
        or occupantMeshesNeedRefresh(data.flexbodies,'character_torso',needsEmpty)) then
      -- Multiseat can reseat players while each car reloads. Keep the
      -- roster's real assignments until all replacement bundles settle.
      startOccupantReload()
      rememberDriverBeforeReplacement(id,data)
      local autoEnterVehicle=vehicle:getField('autoEnterVehicle',0) or ''
      vehicle.autoEnterVehicle='false'
      occupantVisualRefresh[id]={data=data,frames=0,autoEnterVehicle=autoEnterVehicle}
      vehicle:reload()
    end
  end
  if next(occupantVisualRefresh)then return false end
  finishReloadPlayers()
  if deactivating then occupantsReleased=true end
  return true
end

local function applyInterfaceSettings(value,player)
  local wasEnabled=uiSettings.get().general.enabled
  local result=uiSettings.apply(value,player,splitDrivers.players())
  if result.success and wasEnabled~=result.general.enabled then
    if not result.general.enabled then targetPicker.clear() end
    if not result.general.enabled then materialMotionBlur.stop() end
    occupantRefresh=true
    occupantCacheDirty=true
  end
  return result
end

local function finishOfficialOccupantsAfterUnload()
  -- The mod manager can unload Lua while a vehicle is still being rebuilt.
  -- A native bridge reply survives that unload and arrives after its VM is ready.
  if not (core_vehicleBridge and core_vehicleBridge.requestValue)then
    occupantVisualRefresh={}
    finishReloadPlayers()
    return
  end
  for id in pairs(occupantVisualRefresh)do
    local vehicle=be:getObjectByID(id)
    if vehicle then
      local pending=occupantVisualRefresh[id]
      core_vehicleBridge.requestValue(vehicle,function()
        if not deactivating or occupantVisualRefresh[id]~=pending then return end
        occupantVisualRefresh[id]=nil
        local live=be:getObjectByID(id)
        if live then live:setField('autoEnterVehicle',0,pending.autoEnterVehicle) end
        local bundle=core_vehicle_manager.getVehicleData(id)
        local data=bundle and bundle.vdata
        local native=gameplay_seatOccupants
        if data and native and live
          and not occupantMeshesNeedRefresh(data.props,'character_head',false)
          and not occupantMeshesNeedRefresh(data.flexbodies,'character_torso',false) then
          if native.onVehicleResetted then native.onVehicleResetted(id)end
          if native.refreshOccupantMeshes then native.refreshOccupantMeshes(id)end
        end
        finishReloadPlayers()
      end,'getCargoContainers')
    else
      occupantVisualRefresh[id]=nil
    end
  end
  finishReloadPlayers()
end

M.onExtensionUnloaded = function()
  targetPicker.clear()
  materialMotionBlur.clear()
  characterHub.stop()
  if not occupantsReleased then
    deactivating=true
    occupantCacheDirty=true
    refreshOccupants()
  end
  if tabInput then tabInput.setEnabled(false) end
  -- Deleting an imported paddle mesh while the level is active can trigger
  -- another native vehicle reload. Keep the cache until mission end or load.
  passengers.clear();splitDrivers.clear();wheelSettings.unregister(); preview.clear();require('hotw/characters').clearSession();wheelSettings.clearSession();uiSettings.clearSession()
  finishOfficialOccupantsAfterUnload()
end
M.onClientEndMission = function()
  targetPicker.clear()
  materialMotionBlur.clear()
  occupantVisualRefresh,occupantReloadPlayers={},nil
  releaseOccupantAssignments()
  if tabInput then tabInput.setEnabled(false) end
  passengers.clear();passengersFailed=false;splitDrivers.clear();preview.clear()
  require('hotw/paddleMeshes').clear();wheelSettings.clearSession();uiSettings.clearSession()
  require('hotw/rigCache').pruneDirectories()
end
M.onPreRender = onPreRender
M.onReplayCoreEvent = cameraPolicy.invalidatePresence
local characterDownloadsDirty=false
local characterDownloadsRevision
local characterDownloadsSignal='/hotw/characters-changed.json'
local function syncCharacterDownloads()
  if deactivating or not characterDownloadsDirty or require('hotw/characterColors').busy() then return end
  characterDownloadsDirty=false
  local signal=jsonReadFile(characterDownloadsSignal)
  local revision=type(signal)=='table' and signal.revision
  if type(revision)~='string' or revision==characterDownloadsRevision then return end
  require('hotw/characters').refreshDownloads()
  characterDownloadsRevision=revision
  guihooks.trigger('HotwCharactersChanged')
end

function M.onFileChanged(filename)
  if filename==characterDownloadsSignal then characterDownloadsDirty=true end
end

M.onFileChangedEnd=syncCharacterDownloads
M.onUpdate = function(dt)
  characterHub.step()
  if deactivating then
    if refreshOccupants() then extensions.unload('hotw') end
    return
  end
  if uiSettings.get().general.enabled then materialMotionBlur.update(dt) end
  if occupantRefresh and refreshOccupants() then
    occupantRefresh=false
  end
  if tabInput then tabInput.step(dt) end
  require('hotw/characterColors').step()
  if characterDownloadsDirty then syncCharacterDownloads() end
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
M.onVehicleSignals = propSignals.update
M.onVehicleResetted = function(id)targetPicker.clear(id);passengers.reset(id);preview.reset(id);splitDrivers.reset(id)end
M.onVehicleDestroyed = function(id)propSignals.clearVehicle(id);targetPicker.clear(id);passengers.reset(id);splitDrivers.reset(id)end
M.onShiftEvent = function(id,kind,direction,token,phase)
  require('hotw/shiftAnimation').event(id,kind,direction,token,phase)
  splitDrivers.shiftEvent(id,kind,direction,token,phase)
end
M.onVehicleSwitched = function(oldId,newId,player)
  if oldId and oldId~=newId then targetPicker.clear(oldId) end
  preview.vehicleSwitched(oldId,newId,player)
  splitDrivers.switched(oldId,newId,player)
  if player==nil or player==0 then occupantRefresh=true end
end
M.onPlayerVehiclePresenceChanged = function(player)
  passengers.presenceChanged()
  if player==0 then cameraPolicy.invalidatePresence() end
  splitDrivers.presenceChanged(player)
end
function M.onSplitScreenChanged(enabled)
  if not enabled then targetPicker.clear();splitDrivers.clear() end
  guihooks.trigger('HotwSplitScreenChanged')
end
function M.onSplitScreenLayoutChanged() guihooks.trigger('HotwSplitScreenChanged') end
function M.onLocalParticipantsChanged() guihooks.trigger('HotwSplitScreenChanged') end
M.onBeforeWalkingModeToggled = function(walking,_,player)
  if walking and (not player or player==0) then require('hotw/pedalSettings').clearSession(); require('hotw/editorCamera').stop(true); preview.hide() end
end
M.reload = loadProfiles
M.diagnostics = diagnostics
M.setEnabled = function(value)
  local ui=require('hotw/uiSettings');local settings=ui.state()
  settings.general.enabled=value==true;return applyInterfaceSettings(settings)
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
M.getHornSettings = require('hotw/hornSettings').state
M.openHornEditor = require('hotw/hornSettings').open
M.previewHornEditor = require('hotw/hornSettings').preview
M.resetHornEditor = require('hotw/hornSettings').reset
M.closeHornEditor = require('hotw/hornSettings').close
M.setHornEditorActive = require('hotw/hornSettings').setActive
M.getLeverSettings = require('hotw/leverSettings').state
M.openLeverEditor = require('hotw/leverSettings').open
M.previewLeverEditor = require('hotw/leverSettings').preview
M.resetLeverEditor = require('hotw/leverSettings').reset
M.closeLeverEditor = require('hotw/leverSettings').close
M.setLeverEditorActive = require('hotw/leverSettings').setActive
local handbrakeSettings = require('hotw/leverSettings').handbrake
M.getHandbrakeSettings = handbrakeSettings.state
M.openHandbrakeEditor = handbrakeSettings.open
M.previewHandbrakeEditor = handbrakeSettings.preview
M.resetHandbrakeEditor = handbrakeSettings.reset
M.closeHandbrakeEditor = handbrakeSettings.close
M.setHandbrakeEditorActive = handbrakeSettings.setActive
M.applyInterfaceSettings = applyInterfaceSettings
M.getCharacters = require('hotw/characters').state
M.selectCharacter = require('hotw/characters').select
M.refreshCharacterDownloads = require('hotw/characters').refreshDownloads
M.openCharacterHub = characterHub.open
M.copyCharacterHubLink = characterHub.copyLink
M.getCharacterHubInfo = characterHub.connectionInfo
M.openCharacterFolder = characterHub.openFolder
M.previewCharacterFolder = characterHub.previewFolder
M.browseCharacterFolders = characterHub.browseFolders
M.changeCharacterFolder = characterHub.changeFolder
M.getPassengers=passengers.state
M.setPassengerSeat=passengers.setSeat
M.setPassengerCharacterAllowed=passengers.setAllowed
M.setPassengerOptionLink=passengers.setOptionLink
M.setFrontPassengerHeight=passengers.setFrontHeight
M.setRearPassengerHeight=passengers.setRearHeight
M.getCharacterColors = function() return require('hotw/characterColors').state() end
M.applyCharacterColor = function(...) return require('hotw/characterColors').apply(...) end
M.getWheelSettings = wheelSettings.state
M.getSizeSettings = require('hotw/sizeSettings').state
M.applySizeSettings = require('hotw/sizeSettings').apply
-- Requested only while the Debug values panel is mounted; no background report.
M.getDebugValues = function(player)
  local function scoped(name)return splitDrivers.module(player,'hotw/'..name)end
  local character=require('hotw/characters').current(player)
  return {success=true,wheel=scoped('wheelSettings').state(),feet=scoped('pedalSettings').state(),
    lever=scoped('leverSettings').state(),handbrake=scoped('leverSettings').handbrake.state(),interface=uiSettings.state(player),
    character={id=character.id,name=character.name,author=character.author},
    colors=require('hotw/characterColors').state(player).values,
    sizes=scoped('sizeSettings').state(),shift=scoped('shiftAnimation').diagnostics(),
    handbrakeGesture=scoped('handbrakeAnimation').diagnostics()}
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

-- Editor operations keep their original vehicle/part keys on disk. Only the
-- live vehicle, rig and editor lease are selected by local player.
local editors={
  wheelSettings={getWheelSettings='state',openHandEditor='openEditor',previewHandEditor='previewEditor',
    previewArmEditor='previewArmEditor',applyBodyPosture='applyPosture',resetHandEditor='resetEditor',
    resetArmEditor='resetArmEditor',closeHandEditor='closeEditor',setHandEditorView='setEditorView'},
  pedalSettings={getPedalSettings='state',openFootEditor='openEditor',previewFootEditor='previewEditor',
    resetFootEditor='resetEditor',closeFootEditor='closeEditor'},
  sizeSettings={getSizeSettings='state',applySizeSettings='apply'},
  handGizmo={getHandGizmo='project'},
}
local editorCommands={}
for module,commands in pairs(editors)do
  for name,operation in pairs(commands)do editorCommands[name]={module=module,operation=operation} end
end
for _,contact in ipairs({{'Lever','leverSettings'},{'Horn','hornSettings'},{'Handbrake','leverSettings','handbrake'}})do
  local label,module,field=unpack(contact)
  editorCommands['get'..label..'Settings']={module=module,operation='state',field=field}
  for _,operation in ipairs({'open','preview','reset','close','setActive'})do
    local name=operation=='setActive' and 'set'..label..'EditorActive' or operation..label..'Editor'
    editorCommands[name]={module=module,operation=operation,field=field}
  end
end
local playerCommands={
  openTargetPicker=function(player,kind,id,side)
    if not uiSettings.get().general.enabled then return {success=false,message='Enable the mod to change its targets.'} end
    if id~=0 then
      local function scoped(name)return splitDrivers.module(player,'hotw/'..name)end
      local valid
      if kind=='wheel' then
        valid=scoped('wheelSettings').ownsEditor(id)
      else
        local editor
        if kind=='lever' then editor=scoped('leverSettings')
        elseif kind=='handbrake' then editor=scoped('leverSettings').handbrake
        elseif kind=='horn' then editor=scoped('hornSettings')
        elseif kind=='throttle' or kind=='brake' or kind=='clutch' then editor=scoped('pedalSettings')end
        if editor then
          local state=editor.state()
          valid=id~=nil and state.session==id
          side=state.side
        end
      end
      if not valid then return {success=false,message='Enter editing mode to change the target.'} end
    elseif kind=='horn' then side='R' end
    return targetPicker.open(player,kind,id,side)
  end,
  previewTargetPicker=targetPicker.preview,
  closeTargetPicker=targetPicker.close,
  finishTargetOnly=targetPicker.finishOnly,
  getInterfaceSettings=function(player)return uiSettings.state(player)end,
  applyInterfaceSettings=function(player,value)return applyInterfaceSettings(value,player)end,
  selectCharacter=function(player,id)return M.selectCharacter(id,player)end,
  getCharacterColors=function(player)return require('hotw/characterColors').state(player)end,
  applyCharacterColor=function(player,group,value)return require('hotw/characterColors').apply(group,value,player)end,
  getPassengers=function(player)return passengers.state(player)end,
  setPassengerSeat=function(player,id,enabled)return passengers.setSeat(id,enabled,player)end,
  setPassengerCharacterAllowed=function(player,id,enabled)return passengers.setAllowed(id,enabled,player)end,
  setPassengerOptionLink=function(player,group,key,enabled)return passengers.setOptionLink(group,key,enabled,player)end,
  setFrontPassengerHeight=function(player,value)return passengers.setFrontHeight(value,player)end,
  setRearPassengerHeight=function(player,value)return passengers.setRearHeight(value,player)end,
  getFirstPersonCameras=function(player)return require('hotw/interiorCameras').state(player)end,
  changeFirstPersonCamera=function(player,action,name)return require('hotw/interiorCameras').change(player,action,name)end,
  getDebugValues=M.getDebugValues,
}
for _,name in ipairs({'openTargetPicker','previewTargetPicker','closeTargetPicker','finishTargetOnly','getFirstPersonCameras','changeFirstPersonCamera'})do
  local command=playerCommands[name]
  M[name]=function(...)return command(0,...)end
end
local sharedCommands={getCharacters=true,refreshCharacterDownloads=true,openCharacterHub=true,copyCharacterHubLink=true,getCharacterHubInfo=true,openCharacterFolder=true,previewCharacterFolder=true,browseCharacterFolders=true,changeCharacterFolder=true,copySupportLink=true,setTabInput=true}
function M.getMenuPlayers()return splitDrivers.participants() or {} end
function M.menuCommand(player,name,...)
  if sharedCommands[name] then return M[name](...) end
  local command=editorCommands[name]
  if not command and not playerCommands[name] then return {success=false,message='Unknown menu action.'} end
  local module=splitDrivers.module(player,'hotw/'..(command and command.module or 'uiSettings'))
  if not module then return {success=false,message='This player is no longer in split screen.'} end
  if command then
    if command.field then module=module[command.field] end
    return module[command.operation](...)
  end
  return playerCommands[name](player,...)
end
return M
