-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Development-only native shader and grip regression; never distributed.
local M={};M.dependencies={'hotw'}
local request,stage,elapsed,at=nil,0,0,0
local result={finished=false,success=false}
local lease
local applyShift,cameraState,pickupPose
local events,activeBefore,entries,contactAt,returned
local function nextStage(n)stage=n;at=elapsed end
local function capture(name)screenshot.doScreenshot(nil,nil,'/settings/hotw_interface_'..name,'png')end
function M.uiResult(value)result.ui=value end
function M.onExtensionLoaded()
  request=jsonReadFile('/settings/hotw_hand_anchor_request.json');FS:removeFile('/settings/hotw_hand_anchor_request.json')
  if not request or request.expires<os.time()then request=nil end
end
function M.onUpdate(dt)
  if not request or result.finished then return end
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    local vehicle=be:getPlayerVehicle(0)
    if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
    elseif stage==1 and elapsed-at>20 and vehicle then core_vehicles.replaceVehicle('scintilla',{});nextStage(2)
    elseif stage==2 and elapsed-at>15 then
      assert(require('hotw/fullBodyRenderer').isDrawing(),'Driver missing')
      core_vehicles.replaceVehicle('etkc',{config=jsonReadFile('/hotw/testing/etk-sequential.pc')});nextStage(10)
    elseif stage==10 and elapsed-at>12 then
      local settings=require('hotw/leverSettings');lease=settings.open().session;assert(lease,'No lever editor')
      assert(settings.preview(lease,{lever={position={0,0,0},rotation={0,0,0},gripRotation={0,0,0}}}).success);nextStage(11)
    elseif stage==11 and elapsed-at>1 then
      capture('lever_zero');nextStage(12)
    elseif stage==12 and elapsed-at>1 then
      require('hotw/leverSettings').preview(lease,{lever={position={0,0,0},rotation={0,0,0},gripRotation={0,-120,0}}});nextStage(13)
    elseif stage==13 and elapsed-at>1 then
      capture('lever_twist_negative');local d=require('hotw/shiftAnimation').diagnostics()
      assert(d.contactError and d.contactError<.0001,'Negative twist lost contact');result.negative=d.contactError;nextStage(14)
    elseif stage==14 and elapsed-at>1 then
      require('hotw/leverSettings').preview(lease,{lever={position={0,0,0},rotation={0,0,0},gripRotation={0,120,0}}});nextStage(15)
    elseif stage==15 and elapsed-at>1 then
      capture('lever_twist_positive');local d=require('hotw/shiftAnimation').diagnostics()
      assert(d.contactError and d.contactError<.0001,'Positive twist lost contact');result.positive=d.contactError;nextStage(16)
    elseif stage==16 and elapsed-at>1 then
      require('hotw/leverSettings').close(lease,false)
      vehicle:queueLuaCommand("controller.mainController.setGearboxMode('realistic');input.event('clutch',1,1);controller.mainController.shiftToGearIndex(1)")
      nextStage(160)
    elseif stage==160 and elapsed-at>2 then
      events=require('hotw/shiftAnimation').diagnostics().events;activeBefore=false;entries=0;contactAt=nil;returned=false
      settings.setValue('PostFXMotionBlurEnabled',true)
      local v=vehicle:getDirectionVector()*20;vehicle:applyClusterVelocityScaleAdd(vehicle:getRefNodeId(),0,v.x,v.y,v.z)
      vehicle:queueLuaCommand("controller.mainController.shiftUpOnDown();controller.mainController.shiftUpOnUp()")
      nextStage(161)
    elseif stage==161 then
      local d=require('hotw/shiftAnimation').diagnostics();local active=d.left=='lever'or d.right=='lever'
      if active and not activeBefore then entries=entries+1 end
      if not active and activeBefore then returned=true end
      activeBefore=active
      if d.weight and d.weight>=.999 and not contactAt then
        contactAt=elapsed-at;capture('lever_shift')
      end
      if elapsed-at>2 then
        assert(d.events==events+1,'Gear completion replayed animation: '..jsonEncode(d))
        assert(entries==1 and returned and not active,'Expected one reach and one return, entries='..tostring(entries))
        assert(contactAt and contactAt<.35,'Lever approach too late: '..tostring(contactAt))
        result.shift={events=d.events-events,entries=entries,contactAt=contactAt,returned=returned}
        settings.setValue('PostFXMotionBlurEnabled',false)
      core_vehicles.replaceVehicle('pickup',{config='vehicles/pickup/d10_4wd_A.pc'});nextStage(18)
      end
    elseif stage==18 and elapsed-at>12 then
      local s=require('hotw/leverSettings')
      assert(s.state().key=='pickup_shifter_T','Wrong pickup target: '..jsonEncode(s.state()))
      lease=s.open().session;pickupPose=deepcopy(s.current())
      assert(pickupPose.gripRotation and pickupPose.gripRotation[2]==88,'Saved 88-degree calibration not loaded')
      result.pickup={key=s.state().key,pose=deepcopy(pickupPose)}
      local sh=require('hotw/shiftAnimation');applyShift=sh.apply
      sh.apply=assert(loadstring(readFile('/hotw/testing/previous_shift.lua')))().apply
      cameraState=core_camera.getContextCameraState('main')
      local skeleton,frame=require('hotw/fullBodyRenderer').getDebugSkeleton()
      local arm=skeleton.R
      local p=(vec3(arm.elbow)+vec3(arm.wrist))*.5
      local center=frame.origin+frame.rotation*p
      local offset=frame.rotation*vec3(-.18,.25,.22)
      core_camera.setByName(0,'free',false);core_camera.setPosition(0,center+offset)
      core_camera.setRotation(vehicle:getID(),quatFromDir(-offset,frame.rotation*vec3(0,0,1)))
      core_camera.setFOV(vehicle:getID(),50);nextStage(19)
    elseif stage==19 and elapsed-at>1 then capture('pickup_before');nextStage(23)
    elseif stage==23 and elapsed-at>.75 then require('hotw/shiftAnimation').apply=applyShift;nextStage(20)
    elseif stage==20 and elapsed-at>1 then
      capture('pickup_after');nextStage(24)
    elseif stage==24 and elapsed-at>.75 then
      pickupPose.gripRotation[2]=-120
      require('hotw/leverSettings').preview(lease,{lever=pickupPose});nextStage(21)
    elseif stage==21 and elapsed-at>1 then
      capture('pickup_twist_negative');nextStage(25)
    elseif stage==25 and elapsed-at>.75 then
      pickupPose.gripRotation[2]=120
      require('hotw/leverSettings').preview(lease,{lever=pickupPose});nextStage(22)
    elseif stage==22 and elapsed-at>1 then
      capture('pickup_twist_positive');local d=require('hotw/shiftAnimation').diagnostics()
      assert(d.contactError and d.contactError<.0001,'Pickup palm lost contact');result.pickup.error=d.contactError
      nextStage(26)
    elseif stage==26 and elapsed-at>.75 then
      require('hotw/leverSettings').close(lease,false)
      core_camera.setContextCameraState('main',cameraState);guihooks.trigger('HotwVisibilityOptionsTest');nextStage(17)
    elseif stage==17 and result.ui then
      assert(result.ui.success,jsonEncode(result.ui));result.finished=true;result.success=true
    elseif stage==17 and elapsed-at>65 then error('Interface test timed out')end
    assert(elapsed<210,'Moving grip regression timed out')
  end)
  if not ok then result.finished=true;result.error=tostring(err);result.stage=stage end
  if result.finished then
    if applyShift then require('hotw/shiftAnimation').apply=applyShift end
    jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true)
  end
end
function M.onExtensionUnloaded()if applyShift then require('hotw/shiftAnimation').apply=applyShift end end
return M
