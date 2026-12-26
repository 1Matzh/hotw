-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
local M={}
local states,playerBuffer={},{}
local scoped={
  animatedActor=true,cameraPolicy=true,debugRenderer=true,editorCamera=true,fullBodyRenderer=true,handbrakeAnimation=true,handGizmo=true,
  hornAnimation=true,hornSettings=true,idleAnimation=true,leverSettings=true,
  paddleProps=true,pedalSettings=true,pedalTargets=true,previewRenderer=true,
  replayShifts=true,rigCache=true,seatAnchor=true,shiftAnimation=true,sizeSettings=true,
  shifterTarget=true,wheelSettings=true,
}
function M.players()
  local mode=render_splitScreen
  if mode and mode.getCurrentConfiguration and mode.getCurrentConfiguration() and mode.getPlayers then
    return mode.getPlayers(playerBuffer)
  end
end

function M.participants()
  local players=M.players()
  if not players then return end
  local entries={}
  if core_multiseat and core_multiseat.getParticipants then
    for _,entry in ipairs(core_multiseat.getParticipants(players))do
      entries[entry.assignment.playerIndex]=entry.persona
    end
  end
  local result={}
  for _,player in ipairs(players)do
    local persona=entries[player]
    if not persona and extensions and extensions.core_playerPersonas then
      persona=extensions.core_playerPersonas.get(player+1)
    end
    result[#result+1]={player=player,label=(persona and persona.displayName) or ('Player '..(player+1)),icon=persona and persona.icon,color=persona and persona.colorHex}
  end
  return result
end

local function create(player)
  local modules={
    ['hotw/characters']={current=function() return require('hotw/characters').current(player) end},
    ['hotw/uiSettings']=require('hotw/uiSettings').forPlayer(player),
  }
  local function instance(name)
    local module=modules[name]
    if module then return module end
    module=require(name)
    local key=name:match('^hotw/(%w+)$')
    if scoped[key] then module=module.newInstance(instance,player)
    elseif key=='headLook' or key=='headPhysics' then module=module.new()
    else return module end
    modules[name]=module
    return module
  end
  return {
    preview=instance('hotw/previewRenderer'),
    body=instance('hotw/fullBodyRenderer'),
    shifts=instance('hotw/shiftAnimation'),
    camera=instance('hotw/cameraPolicy'),
    wheels=instance('hotw/wheelSettings'),
    module=instance,
    steering={},
  }
end

function M.module(player,name)
  if not player or player==0 then return require(name) end
  for _,active in ipairs(M.players() or {})do
    if active==player then
      states[player]=states[player] or create(player)
      return states[player].module(name)
    end
  end
end

local function remove(player)
  local state=states[player]
  if not state then return end
  require('hotw/targetPicker').clearPlayer(player)
  state.preview.clear()
  state.wheels.clearSession()
  state.module('hotw/rigCache').pruneDirectories()
  states[player]=nil
end

function M.clear()
  for player in pairs(states)do remove(player) end
end

function M.update(players,primary,draw,dt,dtReal)
  if not players then
    if next(states) then M.clear() end
    return
  end
  local occupied,driving={},{}
  if primary then occupied[primary:getID()]=true end
  for _,player in ipairs(players)do
    local vehicle=player~=0 and be:getPlayerVehicle(player)
    if vehicle and not(gameplay_walk and gameplay_walk.isWalking(player)) then
      local id=vehicle:getID()
      if not occupied[id] then
        occupied[id],driving[player]=true,true
        local state=states[player]
        if not state then state=create(player);states[player]=state end
        if state.vehicleId~=id then
          state.preview.vehicleSwitched(state.vehicleId,id,player)
          state.vehicleId,state.failed=id,false
        end
        if not state.failed then
          local ok,drawn=pcall(function()
            if not draw(state.preview,vehicle,state.steering,dt,dtReal,player) then return false end
            state.module('hotw/editorCamera').update()
            state.module('hotw/handGizmo').draw()
            state.module('hotw/debugRenderer').draw(state.wheels.currentValues())
            return true
          end)
          if not ok then
            log('E','hotw.splitScreen','Player '..(player+1)..': '..tostring(drawn))
            state.failed=true
          end
          if not ok or not drawn then state.preview.hide() end
        end
      end
    end
  end
  for player in pairs(states)do if not driving[player] then remove(player) end end
end

function M.body(player)
  local state=states[player]
  return state and state.body
end

function M.reset(id)
  for _,state in pairs(states)do
    if id==state.vehicleId then state.preview.reset(id);state.failed=false end
  end
end

function M.switched(oldId,newId,player)
  local state=states[player]
  if state then state.preview.vehicleSwitched(oldId,newId,player) end
end

function M.presenceChanged(player)
  local state=states[player]
  if state then state.camera.invalidatePresence() end
end

function M.shiftEvent(id,kind,direction,token,phase)
  for _,state in pairs(states)do
    if state.vehicleId==id then state.shifts.event(id,kind,direction,token,phase);return end
  end
end

function M.diagnostics()
  local result={}
  for player,state in pairs(states)do
    result[#result+1]={player=player,vehicleId=state.vehicleId,body=state.body.diagnostics()}
  end
  table.sort(result,function(a,b)return a.player<b.player end)
  return result
end

return M
