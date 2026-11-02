-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local t,stage,at=0,0,0
local r={run='gizmo-01'}
local function write() jsonWriteFile('/settings/hotw_calibration_test.json',r,true) end
function M.ui(ok) if type(ok)=='table' then r.uiInteraction=ok else r.uiCompiled=ok end; write(); return true end
local function nextStage(n) stage=n; at=t; r.stage=n; write() end
local function run()
  if stage==0 and t>6 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json'); nextStage(1)
  elseif stage==1 and t-at>12 and be:getPlayerVehicle(0) then
    core_vehicles.replaceVehicle('pickup',{config='vehicles/pickup/d15_4wd_A.pc'}); nextStage(2)
  elseif stage==2 and t-at>12 then
    local v=be:getPlayerVehicle(0); if not v or v.JBeam~='pickup' then return end
    core_camera.setByName(0,'driver',false); nextStage(3)
  elseif stage==3 and t-at>5 then
    r.before=extensions.hotw.getWheelSettings()
    assert(r.before.available,r.before.message)
    screenshot.doScreenshot(nil,nil,'/settings/hotw_calibration_before','png'); guihooks.trigger('HotwTestUIStart'); nextStage(12)
  elseif stage==4 and t-at>2 then
    local c={L={position={.02,0,0},rotation={0,0,0}},R={position={-.02,0,0},rotation={0,0,5}}}
    r.saved=extensions.hotw.applyWheelSettings(r.before.key,r.before.values,true)
    assert(r.saved.success,r.saved.message)
    r.apply=extensions.hotw.applyWheelSettings(r.before.key,c,false)
    assert(r.apply.success,r.apply.message); nextStage(5)
  elseif stage==5 and t-at>8 then
    r.actor=require('hotw/animatedActor').diagnostics()
    r.tabs=extensions.ui_pause_actions.getVisibleModTabs()
    screenshot.doScreenshot(nil,nil,'/settings/hotw_calibration_after','png')
    simTimeAuthority.pause(false)
    be:getPlayerVehicle(0):queueLuaCommand("input.event('steering',0.4,1)")
    nextStage(6)
  elseif stage==6 and t-at>3 then
    r.animated=require('hotw/animatedActor').diagnostics()
    assert(r.animated.poseUpdates>r.actor.poseUpdates,'Steering did not advance the calibrated animation')
    screenshot.doScreenshot(nil,nil,'/settings/hotw_calibration_steering','png')
    be:getPlayerVehicle(0):queueLuaCommand("input.event('steering',0,1)")
    nextStage(7)
  elseif stage==7 and t-at>2 then
    extensions.hotw.editHands(r.before.key)
    r.dragStart=extensions.hotw.beginHandDrag(r.before.key,'L','position',1)
    assert(r.dragStart.success,r.dragStart.message)
    r.dragActor=require('hotw/animatedActor').diagnostics()
    nextStage(8)
  elseif stage==8 and t-at>2 then
    for n=1,30 do assert(extensions.hotw.moveHandDrag(r.before.key,.02+n*.0001).success) end
    r.dragMoved=require('hotw/animatedActor').diagnostics()
    assert(r.dragMoved.creates==r.dragActor.creates,'Drag recreated actor')
    r.gizmo=extensions.hotw.getHandGizmo(3440/1440)
    assert(r.gizmo.available and r.gizmo.hands.L and r.gizmo.hands.R,'Missing projected handles')
    nextStage(9)
  elseif stage==9 and t-at>2 then
    r.dragEnd=extensions.hotw.endHandDrag(r.before.key)
    assert(r.dragEnd.success,r.dragEnd.message)
    extensions.hotw.finishEditingHands(r.before.key)
    local parts=jsonDecode(readFile('/vehicles/pickup/d15_4wd_A.pc'))
    parts.pickup_steer='pickup_steer_01a'
    core_vehicles.replaceVehicle('pickup',{config={parts=parts}})
    nextStage(10)
  elseif stage==10 and t-at>12 then
    core_camera.setByName(0,'driver',false)
    r.sport=extensions.hotw.getWheelSettings()
    assert(r.sport.mesh=='steer_01a','Sport wheel was not equipped')
    nextStage(11)
  elseif stage==11 and t-at>3 then
    screenshot.doScreenshot(nil,nil,'/settings/hotw_gizmo_sport','png')
    guihooks.trigger('HotwTestUIStart'); nextStage(12)
  elseif stage==12 and r.uiInteraction and r.uiInteraction.finished then
    assert(r.uiInteraction.success,r.uiInteraction.error); nextStage(13)
  elseif stage==13 and t-at>3 then
    r.finished=true; nextStage(14)
  end
end
function M.update(dt)
  if r.finished then return end
  t=t+(dt or 0)
  local ok,err=pcall(run)
  if not ok then r.error=tostring(err); r.finished=true; write() end
end
return M
