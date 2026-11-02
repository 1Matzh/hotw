-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local t,stage,at=0,0,0
local result={run='camera-walk-debug-2026-10-01',views={}}
local session,vehicle
local function write() jsonWriteFile('/settings/hotw_bug_validation.json',result,true) end
local function nextStage(n) stage=n; at=t; result.stage=n; write() end
local function run()
  if stage==0 and t>6 then
    freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json'); nextStage(1)
  elseif stage==1 and t-at>12 and be:getPlayerVehicle(0) then
    core_vehicles.replaceVehicle('pickup',{config='vehicles/pickup/d15_4wd_A.pc'}); nextStage(2)
  elseif stage==2 and t-at>12 then
    vehicle=be:getPlayerVehicle(0); if not vehicle or vehicle.JBeam~='pickup' then return end
    core_camera.setByName(0,'driver',false); nextStage(3)
  elseif stage==3 and t-at>5 then
    local preferences=require('hotw/uiSettings').get()
    preferences.debug={enabled=true,skeleton=true,targets=true,values=false,wheel=true}
    session=extensions.hotw.openHandEditor()
    assert(session.session,session.message)
    assert(extensions.hotw.setHandEditorView(session.session,'front').success)
    nextStage(4)
  elseif (stage==5 or stage==7) and t-at>1 then
    assert(extensions.hotw.setHandEditorView(session.session,stage==5 and 'side' or 'top').success)
    nextStage(stage+1)
  elseif (stage==4 or stage==6 or stage==8) and t-at>3 then
    local view=({[4]='front',[6]='side',[8]='top'})[stage]
    assert(core_camera.getActiveCamName(0)=='free','Editor camera not active')
    local p,q=core_camera.getPosition(),core_camera.getQuat()
    result.views[view]={pos={p.x,p.y,p.z},rot={q.x,q.y,q.z,q.w},fov=core_camera.getFovDeg()}
    local actor=require('hotw/animatedActor')
    local edit,positions=actor.getEditorState()
    local skeleton=require('hotw/clipIK').debugEditorSkeleton(edit,positions,0)
    for _,bone in ipairs(skeleton.bones) do
      if bone.name:find('HAND_R_Thumb',1,true) then assert(bone.side=='R',bone.name) end
    end
    screenshot.doScreenshot(nil,nil,'/settings/hotw_bug_'..view,'png')
    -- Screenshot requests are captured on the next render: do not change views
    -- or leave the car in this update, otherwise the image shows the next state.
    nextStage(stage+1)
  elseif stage==9 and t-at>1 then
      assert(extensions.hotw.closeHandEditor(session.session,false).success)
      assert(core_camera.getActiveCamName(0)=='driver','Original camera not restored')
      result.cameraRestored=true
      simTimeAuthority.pause(false)
      gameplay_walk.setWalkingMode(true)
      nextStage(10)
  elseif stage==10 and t-at>4 then
    assert(gameplay_walk.isWalking(),'Could not leave vehicle')
    local actor=require('hotw/animatedActor').diagnostics()
    assert(not actor.actorAlive or actor.hidden,'Driver still visible while walking')
    assert(not extensions.hotw.getWheelSettings().available,'Walking still exposes wheel editor')
    result.walkingHidden=true
    -- Inspect the abandoned car as well as the detached actor flags.
    local helper
    local data=core_vehicle_manager.getVehicleData(vehicle:getID()).vdata
    for _,p in pairs(data.props) do if (p.originalMesh or p.mesh)=='hotw_arms_prop' then helper=vehicle:getProp(p.pid); break end end
    assert(helper,'Native cabin anchor disappeared')
    result.walkingAnchor={visible=helper:getVisible(),alpha=helper:getAlpha()}
    local source=readFile('/hotw/arms_vehicle.dae')
    assert(source:find('hotw_anchor',1,true) and not source:find('hotw_gloves',1,true),'A static driver mesh remains in the car')
    local camera=result.views.front
    core_camera.setByName(0,'free',false)
    core_camera.setPosition(0,vec3(unpack(camera.pos)))
    core_camera.setRotation(vehicle:getID(),quat(unpack(camera.rot)))
    core_camera.setFOV(vehicle:getID(),50)
    nextStage(13)
  elseif stage==13 and t-at>2 then
    assert(gameplay_walk.isWalking())
    screenshot.doScreenshot(nil,nil,'/settings/hotw_bug_empty_car','png')
    nextStage(14)
  elseif stage==14 and t-at>1 then
    gameplay_walk.getInVehicle(vehicle); nextStage(11)
  elseif stage==11 and t-at>6 then
    assert(not gameplay_walk.isWalking(),'Could not return to vehicle')
    local actor=require('hotw/animatedActor').diagnostics()
    assert(actor.actorAlive and not actor.hidden,'Driver did not return')
    result.reentered=true
    core_camera.setByName(0,'orbit',false); nextStage(12)
  elseif stage==12 and t-at>3 then
    local actor=require('hotw/animatedActor').diagnostics()
    assert(actor.actorAlive and not actor.hidden,'External camera hides driver')
    result.externalVisible=true
    require('hotw/uiSettings').clearSession()
    result.finished=true; write()
  end
end
function M.update(dt)
  if result.finished then return end
  t=t+(dt or 0)
  local ok,err=pcall(run)
  if not ok then result.error=tostring(err); result.finished=true; write() end
end
return M
