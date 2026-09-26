local M={}
local t,stage,at=0,0,0
local r={run='calibration-01'}
local function write() jsonWriteFile('/settings/hotw_calibration_test.json',r,true) end
function M.ui(ok) r.uiCompiled=ok; write() end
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
    screenshot.doScreenshot(nil,nil,'/settings/hotw_calibration_before','png'); nextStage(4)
  elseif stage==4 and t-at>2 then
    local c={L={position={.02,0,0},rotation={0,0,0}},R={position={-.02,0,0},rotation={0,0,5}}}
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
    r.finished=true; nextStage(7)
  end
end
function M.update(dt)
  if r.finished then return end
  t=t+(dt or 0)
  local ok,err=pcall(run)
  if not ok then r.error=tostring(err); r.finished=true; write() end
end
return M
