-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M = {dependencies = {'hotw'}}
local ui = require('hotw/uiSettings')
local passengers = require('hotw/passengers')
local renderer = require('hotw/fullBodyRenderer')
local parts = {'hands', 'arms', 'body', 'upperBody', 'lowerBody', 'head'}
local cases = {'visible', 'hidden_with_passengers', 'hidden_without_passengers', 'head_only', 'visible_again'}
local result = {success = false, cases = {}}
local stage, elapsed, index = 0, 0, 1
local vehicleId, driverId, frontId, rearId, seatRows

local function advance(nextStage)
  stage, elapsed = nextStage, 0
end

local function camera()
  return core_camera.getActiveCamName(0)
end

local function configure()
  local mode = cases[index]
  local visible = mode == 'visible' or mode == 'visible_again'
  local settings = ui.state()
  settings.general.enabled = true
  for _, part in ipairs(parts) do settings.visibility[part] = visible end
  settings.visibility.head = visible or mode == 'head_only'
  assert(ui.apply(settings).success)
  for _, seat in ipairs(seatRows) do
    if not seat.driver and seat.available then
      local enabled = mode ~= 'hidden_without_passengers' and (seat.id == frontId or seat.id == rearId)
      assert(passengers.setSeat(seat.id, enabled).success)
    end
  end
  advance(3)
end

local function capture(row)
  local presence = gameplay_seatOccupants.getPlayerPresence(0)
  local cameras = core_camera.getCameraDataById(vehicleId, core_camera.getContextIdForPlayer(0))
  row.seated = presence and presence.seatId
  row.hidden = {}
  for name, data in pairs(cameras) do row.hidden[name] = not not data.hidden end
  row.driverVisible = not not renderer.diagnostics().drawing
  row.visiblePassengers = 0
  for _, seat in ipairs(passengers.diagnostics().seats) do
    if seat.visible then row.visiblePassengers = row.visiblePassengers + 1 end
  end
end

local function check(row)
  local hidden = cases[index]:find('^hidden_')
  local visited = {}
  for _, name in ipairs(row.cycle) do
    visited[name] = true
  end
  assert(visited.orbit and visited['occupant.' .. driverId], 'Camera cycle did not leave and return to the cockpit')
  if hidden then
    assert(row.seated == driverId, 'Native seated presence was not restored')
    assert(row.hidden['occupant.' .. frontId] and row.hidden['occupant.' .. rearId], 'Invisible HOTW passengers still override the camera cycle')
    assert(not visited['occupant.' .. frontId] and not visited['occupant.' .. rearId], 'Camera cycle visited invisible HOTW passengers')
    assert(not row.driverVisible and row.visiblePassengers == 0, 'Character still drawn with all visibility disabled')
  else
    assert(row.requestedFront == 'occupant.' .. frontId and row.requestedRear == 'occupant.' .. rearId, 'Occupied passenger camera redirected')
    assert(visited['occupant.' .. frontId] and visited['occupant.' .. rearId], 'Camera cycle skipped an occupied HOTW seat')
    assert(not row.seated, 'Native driver presence took over passenger cameras')
  end
end

function M.onUpdate(dt)
  if result.finished then return end
  elapsed = elapsed + (dt or 0)
  local ok, err = pcall(function()
    if stage == 0 and elapsed > 4 then
      freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json', nil, nil, false)
      advance(1)
    elseif stage == 1 and elapsed > 8 and scenetree.MissionGroup then
      core_vehicles.replaceVehicle('sunburst2', {})
      advance(2)
    elseif stage == 2 and elapsed > 8 and be:getPlayerVehicle(0) then
      vehicleId = be:getPlayerVehicleID(0)
      seatRows = passengers.state().seats
      for _, seat in ipairs(seatRows) do
        if seat.driver then driverId = seat.id
        elseif seat.available and seat.row == 1 then frontId = seat.id
        elseif seat.available and not rearId then rearId = seat.id end
      end
      assert(driverId and frontId and rearId, 'Missing Sunburst seats')
      local data = core_vehicle_manager.getVehicleData(vehicleId).vdata
      local emptyMeshes = 0
      for _, list in ipairs({data.props or {}, data.flexbodies or {}}) do
        for _, entry in pairs(list) do
          local mesh = entry.originalMesh or entry.mesh
          assert(mesh ~= 'character_head' and mesh ~= 'character_torso', 'Bob meshes were mounted')
          if mesh == 'hotw_native_occupant_empty' then emptyMeshes = emptyMeshes + 1 end
        end
      end
      assert(emptyMeshes > 0, 'No native occupant replacement meshes found')
      result.emptyMeshes = emptyMeshes
      commands.setGameCamera()
      configure()
    elseif stage == 3 and elapsed > 1 then
      local row = {name = cases[index], cycle = {}}
      result.cases[index] = row
      if not row.name:find('^hidden_') then
        core_camera.setByName(0, 'occupant.' .. frontId, false)
        row.requestedFront = camera()
        core_camera.setByName(0, 'occupant.' .. rearId, false)
        row.requestedRear = camera()
      end
      core_camera.setByName(0, 'occupant.' .. driverId, false)
      assert(camera() == 'occupant.' .. driverId, 'Could not enter driver cockpit')
      advance(4)
    elseif stage == 4 and elapsed > .3 then
      local row = result.cases[index]
      if #row.cycle == 0 then capture(row) end
      core_camera.setVehicleCameraByIndexOffset(0, 1)
      row.cycle[#row.cycle + 1] = camera()
      if #row.cycle < 10 then advance(4)
      else
        local passed, failure = pcall(check, row)
        row.error = not passed and tostring(failure) or nil
        index = index + 1
        if cases[index] then configure()
        else
          for _, checked in ipairs(result.cases) do
            if checked.error then error(checked.name .. ' - ' .. checked.error) end
          end
          result.success, result.finished = true, true
        end
      end
    end
  end)
  if not ok then result.error, result.finished = tostring(err), true end
  if result.finished then jsonWriteFile('/settings/hotw_tab_navigation_result.json', result, true) end
end
return M
