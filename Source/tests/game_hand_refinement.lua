-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local stage,time,at=0,0,0
local result={finished=false,success=false}
local function advance(n)stage=n;at=time end
local function finish(err)result.finished=true;result.success=not err;result.error=err and tostring(err);jsonWriteFile('/settings/hotw_hand_refinement_result.json',result,true);stage=99 end
local function inspect()
 local v=assert(be:getPlayerVehicle(0));local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
 local row={seats=gameplay_seatOccupants.getSeats(be:getPlayerVehicleID(0)),setting=settings.getValue('enableSeatOccupants'),camera=core_camera.getActiveCamName(0),presence=gameplay_seatOccupants.getPlayerPresence(0),meshes={},maxAlpha=0}
 for _,entries in ipairs({data.props,data.flexbodies})do for _,entry in pairs(entries or{})do
  if type(entry.partPath)=='string'and entry.partPath:match('/occupant_generic$')then
   local alpha=v:getMeshAlpha(entry.mesh)
   row.meshes[#row.meshes+1]={mesh=entry.mesh,original=entry.originalMesh,part=entry.partPath,alpha=alpha,hidden=entry.hidden}
   if type(alpha)=='number'then row.maxAlpha=math.max(row.maxAlpha,alpha)end
  end
 end end
 return row
end
function M.onUpdate(dt)
 if stage==99 then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
 local v=be:getPlayerVehicle(0)
 if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
 elseif stage==1 and time-at>15 then core_vehicles.replaceVehicle('etk800',{});advance(2)
 elseif stage==2 and time-at>10 and v then
  local ui=require('hotw/uiSettings').state();ui.general.enabled=true;ui.visibility.head=true;ui.animation.horn=true
  assert(require('hotw/uiSettings').apply(ui).success);assert(require('hotw/characters').select('default').success)
  settings.setValue('enableSeatOccupants',true)
  commands.setGameCamera();core_camera.setByName(0,'orbit',false)
  v:queueLuaCommand([[input.event('parkingbrake',1,1);electrics.horn(false)]])
  advance(3)
 elseif stage==3 and time-at>3 then
  assert(require('hotw/fullBodyRenderer').isDrawing(),'Driver did not draw')
  result.enabled=inspect()
  local wheel=require('hotw/wheelSettings');local state=wheel.state()
  assert(not state.hasSavedConfiguration and not state.hasDefaultConfiguration,'Test must use no preset')
  for _,side in ipairs({'L','R'})do for i=1,3 do
   assert(state.values[side].position[i]==0 and state.values[side].rotation[i]==0,'Unknown wheel borrowed another calibration')
  end end
  local value=deepcopy(state.values);value.R.closure=.8;assert(wheel.apply(state.key,value,false).success)
  result.closure=value.R.closure;advance(4)
 elseif stage==4 and time-at>1 then
  local wheel=require('hotw/wheelSettings');local state=wheel.state();assert(state.values.R.closure==.8,'Closure lost')
  assert(extensions.hotw.setEnabled(false).success);advance(5)
 elseif stage==5 and time-at>6 then
  result.disabled=inspect()
  assert(result.disabled.maxAlpha>.5,'Official meshes restored but still transparent')
  advance(6)
 elseif stage==6 and time-at>3 then
  result.afterRestoreSettled=inspect()
  assert(result.afterRestoreSettled.maxAlpha>.5,'Native visibility changed after restoration')
  advance(7)
 elseif stage==7 and time-at>3 then
  result.beforeReenable=inspect();assert(result.beforeReenable.maxAlpha>.5,'Official occupants remain invisible')
  assert(extensions.hotw.setEnabled(true).success);advance(8)
 elseif stage==8 and time-at>5 then
  assert(require('hotw/fullBodyRenderer').isDrawing(),'HOTW did not resume')
  local own
  for _,mod in pairs(core_modmanager.getMods())do if tostring(mod.modID):upper()=='HANDSONTHEWHEEL'then own=mod.modname;break end end
  assert(own,'Installed HOTW not found');core_modmanager.deactivateMod(own);advance(9)
 elseif stage==9 and time-at>7 then
  result.repositoryDisabled=inspect()
  assert(not extensions.hotw,'HOTW did not unload after repository disable')
  assert(result.repositoryDisabled.maxAlpha>.5,'Repository disable left Bob invisible');finish()
 end
 end)
 if not ok then finish(err)end
 if time>145 and stage~=99 then finish('Timed out at '..stage)end
end
return M
