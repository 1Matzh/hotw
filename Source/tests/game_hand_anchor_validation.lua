-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Development-only regression: body placement followed by live hand editing.
local M={}
local request,stage,elapsed,at=nil,0,0,0
local result={finished=false,success=false,checks={}}
local session,values,baseline,baseOrigin
local testHeadLook=jsonReadFile('/hotw/testing/head-look.json')
local headCamera
local function checkOfficialDriver(hidden)
  if not gameplay_seatOccupants then return end
  local v=be:getPlayerVehicle(0)
  local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
  local path
  for _,seat in ipairs(gameplay_seatOccupants.getSeats(v:getID())) do if seat.isDriver then path=seat.partPath end end
  local count=0
  for _,list in ipairs({data.props or {},data.flexbodies or {}}) do
    for _,mesh in pairs(list) do
      local kind=mesh.originalMesh or mesh.mesh
      if mesh.partPath==path and (kind=='character_head' or kind=='character_torso') then
        local alpha=v:getMeshAlpha(mesh.mesh)
        assert(hidden and alpha==0 or not hidden and alpha>0,'Official driver visibility did not restore/suppress')
        count=count+1
      end
    end
  end
  assert(count==2,'Expected native driver torso and head')
end
local function interiorCameraName()
  if gameplay_seatOccupants then
    for _,seat in ipairs(gameplay_seatOccupants.getSeats(be:getPlayerVehicle(0):getID())) do
      if seat.isDriver and seat.cameraName then return seat.cameraName end
    end
  end
  return 'driver'
end
function M.uiResult(value) result.ui=value end
local function accepted(value) assert(value.success~=false and (value.available or value.success),value.message);return value end
local function write() jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true) end
function M.onExtensionLoaded()
  local path='/settings/hotw_hand_anchor_request.json'
  request=jsonReadFile(path);FS:removeFile(path)
  if not request or not request.expires or request.expires<os.time() then request=nil end
  if request and testHeadLook then
    local ui=require('hotw/uiSettings');local prefs=ui.state()
    prefs.animation.headStraight=false;prefs.animation.headMovement=true;prefs.animation.headTilt=0
    assert(ui.apply(prefs).success)
  end
end
local function nextStage(n) stage=n;at=elapsed end
local function nativeHands()
  local body=require('hotw/fullBodyRenderer')
  assert(body.isDrawing(),'Full-body driver is not drawing')
  local skeleton,frame=body.getDebugSkeleton()
  assert(skeleton and frame,'Current debug pose missing')
  local out={}
  for _,side in ipairs({'L','R'}) do
    local raw,expected=body.getNativeHand(side)
    local n={};for value in raw:gmatch('%S+') do n[#n+1]=assert(tonumber(value)) end
    assert(#n==7,'Native hand transform missing')
    assert((vec3(n[1],n[2],n[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native hand differs from IK')
    out[side]=frame.origin+frame.rotation*vec3(n[1],n[2],n[3])
  end
  return out,frame
end
local function checkExpected(label)
  local actual=nativeHands()
  local actor=require('hotw/animatedActor').getFrame()
  local desired=require('hotw/clipIK').debugSkeleton(values,actor.steeringAngle)
  local errors={}
  for _,side in ipairs({'L','R'}) do
    local expected=actor.origin+actor.rotation*vec3(desired[side].wrist)
    errors[side]=(actual[side]-expected):length()
    assert(errors[side]<.002,label..': hand moved off wheel-space calibration')
  end
  result.checks[#result.checks+1]={label=label,errorMeters=errors}
end
local function checkHead(label,tolerance,target)
  local body=require('hotw/fullBodyRenderer')
  local _,frame=body.getDebugSkeleton()
  local raw,expected=body.getNativeHead()
  local direction
  if require('hotw/cameraPolicy').isInterior() then direction=frame.rotation:inversed()*(core_camera.getQuat()*vec3(0,1,0))
  else
    local headWorld=frame.origin+frame.rotation*vec3(expected[4],expected[8],expected[12])
    direction=frame.rotation:inversed()*(core_camera.getPosition()-headWorld)
  end
  local yaw=math.deg(math.atan2(direction.x,-direction.y))
  local pitch=math.deg(math.atan2(-direction.z,math.sqrt(direction.x^2+direction.y^2)))
  if target then yaw,pitch=target[1],target[2] end
  local d=body.diagnostics()
  local limit=tolerance or .6
  result.lastHeadCheck={label=label,targetYaw=yaw,actualYaw=d.headYaw,targetPitch=pitch,actualPitch=d.headPitch,anchor=require('hotw/seatAnchor').diagnostics()}
  assert(math.abs(d.headYaw-math.max(-45,math.min(45,yaw)))<limit,label..': yaw did not follow camera')
  assert(math.abs(d.headPitch-math.max(-35,math.min(45,pitch)))<limit,label..': pitch did not follow camera')
  local n={};for value in raw:gmatch('%S+') do n[#n+1]=assert(tonumber(value)) end
  assert(#n==7 and (vec3(n[1],n[2],n[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native head differs from solved pose')
  local facing=vec3(-expected[2],-expected[6],-expected[10])
  local actualPitch=math.deg(math.atan2(-facing.z,math.sqrt(facing.x^2+facing.y^2)))
  assert(math.abs(actualPitch-d.headPitch)<.02,'Authored head pitch was added to camera pitch')
  result.checks[#result.checks+1]={label=label,headYaw=d.headYaw,headPitch=d.headPitch,nativeHead=raw}
  checkExpected(label..' hands preserved')
end
local function placeHeadCamera(yaw,pitch)
  local body=require('hotw/fullBodyRenderer')
  local _,frame=body.getDebugSkeleton()
  local _,head=body.getNativeHead()
  local anchor=frame.origin+frame.rotation*vec3(head[4],head[8],head[12])
  local y,p=math.rad(yaw),math.rad(pitch)
  local offset=vec3(math.sin(y)*math.cos(p),-math.cos(y)*math.cos(p),-math.sin(p))*3
  local position=anchor+frame.rotation*offset
  core_camera.setByName(0,'free',false)
  core_camera.setPosition(0,position)
  core_camera.setRotation(0,quatFromDir(anchor-position,frame.rotation*vec3(0,0,1)))
end
function M.onUpdate(dt)
  if not request or result.finished then return end
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    local settings=require('hotw/wheelSettings')
    if stage==0 and elapsed>4 then
      freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
    elseif stage==1 and elapsed-at>20 and be:getPlayerVehicle(0) then
      core_vehicles.replaceVehicle('scintilla',{});nextStage(2)
    elseif stage==2 and elapsed-at>12 and require('hotw/fullBodyRenderer').isDrawing() then
      be:getPlayerVehicle(0):queueLuaCommand("controller.mainController.setGearboxMode('realistic'); electrics.setIgnitionLevel(0); input.event('parkingbrake',1,1); input.event('steering',0,1)")
      nextStage(3)
    elseif stage==3 and elapsed-at>2 then
      local opened=settings.openEditor('arms');session=assert(opened.session,opened.message)
      values=deepcopy(settings.state().values)
      values.arms.position={0,0,0};values.arms.rotation={0,0,0}
      accepted(settings.previewArmEditor(session,values));nextStage(4)
    elseif stage==4 and elapsed-at>1 then
      baseline,baseOrigin=nativeHands();baseOrigin=vec3(baseOrigin.origin)
      checkExpected('neutral body')
      values.arms.position={.18,-.12,.1};values.arms.rotation={12,-18,20}
      accepted(settings.previewArmEditor(session,values));nextStage(5)
    elseif (stage==5 or stage==6) and elapsed-at>1 then
      local hands,frame=nativeHands()
      assert((frame.origin-baseOrigin):length()>.1,'Body position did not change')
      for _,side in ipairs({'L','R'}) do assert((hands[side]-baseline[side]):length()<.002,'Moving body moved a hand away from the wheel') end
      checkExpected(stage==5 and 'body translated and rotated' or 'opposite body adjustment')
      if stage==5 then
        values.arms.position={-.12,.15,-.08};values.arms.rotation={-15,10,-20}
        accepted(settings.previewArmEditor(session,values));nextStage(6)
      else
        accepted(settings.closeEditor(session,true));nextStage(7)
      end
    elseif stage==7 and elapsed-at>1 then
      checkExpected('body saved, hand editor closed')
      local opened=settings.openEditor();session=assert(opened.session,opened.message)
      values=deepcopy(settings.state().values)
      values.L.position[1]=values.L.position[1]+.015
      values.L.position[3]=values.L.position[3]+.01
      accepted(settings.previewEditor(session,values,'L','position'));nextStage(8)
    elseif stage==8 and elapsed-at>1 then
      checkExpected('left hand position after body saved')
      values.R.rotation[1]=values.R.rotation[1]+4
      values.R.rotation[2]=values.R.rotation[2]-3
      values.R.rotation[3]=values.R.rotation[3]+5
      accepted(settings.previewEditor(session,values,'R','rotation'));nextStage(9)
    elseif stage==9 and elapsed-at>1 then
      checkExpected('right hand rotation after body saved')
      values.R.rotation[3]=values.R.rotation[3]+1
      accepted(settings.previewEditor(session,values,'R','rotation'));nextStage(10)
    elseif stage==10 and elapsed-at>1 then
      checkExpected('live rotation preview')
      accepted(settings.closeEditor(session,true));nextStage(11)
    elseif stage==11 and elapsed-at>1 then
      checkExpected('hands saved')
      result.builds=require('hotw/fullBodyRenderer').diagnostics().builds
      be:getPlayerVehicle(0):reset();nextStage(12)
    elseif stage==12 and elapsed-at>3 then
      checkExpected('vehicle reset')
      assert(require('hotw/fullBodyRenderer').diagnostics().builds==result.builds,'Reset recreated the body')
      core_camera.setByName(0,'enhanceddriver');nextStage(13)
    elseif stage==13 and elapsed-at>3 then
      assert(core_camera.getActiveCamName(0)=='enhanceddriver','Enhanced Interior Camera did not activate')
      assert(require('hotw/fullBodyRenderer').diagnostics().interior,'Enhanced camera did not hide head/neck')
      checkExpected('Enhanced Interior Camera')
      result.enhancedInterior=true
      core_camera.setByName(0,'orbit');nextStage(14)
    elseif stage==14 and elapsed-at>2 then
      assert(not require('hotw/fullBodyRenderer').diagnostics().interior,'External camera retained interior visibility')
      checkExpected('external camera restored')
      if testHeadLook then
        core_camera.setByName(0,interiorCameraName());nextStage(15)
      else result.finished=true;result.success=true;result.variant=request.variant;write() end
    elseif stage==15 and elapsed-at>2 then
      headCamera=assert(core_camera.getCameraDataById(be:getPlayerVehicle(0):getID())[interiorCameraName()])
      headCamera.relativeYaw=0;headCamera.relativePitch=.6;nextStage(16)
    elseif stage==16 and elapsed-at>2 then
      checkHead('look down')
      headCamera.relativeYaw=.8;headCamera.relativePitch=0;nextStage(17)
    elseif stage==17 and elapsed-at>2 then
      checkHead('look sideways beyond head limit')
      headCamera.relativeYaw=-.8;headCamera.relativePitch=-1;nextStage(18)
    elseif stage==18 and elapsed-at>2 then
      checkHead('opposite side and look up')
      core_camera.setByName(0,'enhanceddriver');nextStage(19)
    elseif stage==19 and elapsed-at>2 then
      checkHead('enhanced camera head look')
      placeHeadCamera(0,0);nextStage(20)
    elseif stage==20 and elapsed-at>2 then
      checkHead('front camera stays level',1,{0,0})
      placeHeadCamera(105,0);nextStage(22)
    elseif stage==22 and elapsed-at>2 then
      checkHead('side transition blends gaze',1,{22.5,0})
      placeHeadCamera(170,0);nextStage(23)
    elseif stage==23 and elapsed-at>2 then
      checkHead('rear camera rests',.1,{0,0})
      placeHeadCamera(-170,0);nextStage(24)
    elseif stage==24 and elapsed-at>2 then
      checkHead('rear camera opposite side still rests',.1,{0,0})
      placeHeadCamera(0,-10);nextStage(25)
    elseif stage==25 and elapsed-at>2 then
      checkHead('raised front camera avoids extra upward pitch',1,{0,-10})
      assert(require('hotw/fullBodyRenderer').diagnostics().builds==result.builds,'Head look rebuilt the character')
      guihooks.trigger('HotwHeadLookUIStart');nextStage(21)
    elseif stage==21 and result.ui then
      assert(result.ui.success,jsonEncode(result.ui))
      checkOfficialDriver(true)
      extensions.hotw.setEnabled(false);nextStage(30)
    elseif stage==21 and elapsed-at>40 then
      error('Native calibration UI test timed out')
    elseif stage==30 and elapsed-at>1 then
      assert(not require('hotw/fullBodyRenderer').isDrawing(),'Disabled HOTW kept drawing')
      checkOfficialDriver(false)
      result.checks[#result.checks+1]={label='official driver restored while HOTW disabled'}
      extensions.hotw.setEnabled(true);nextStage(31)
    elseif stage==31 and elapsed-at>1 then
      assert(require('hotw/fullBodyRenderer').isDrawing())
      checkOfficialDriver(true)
      result.checks[#result.checks+1]={label='official driver hidden after HOTW enabled'}
      assert(require('hotw/characters').select('default').success)
      nextStage(32)
    elseif stage==32 and elapsed-at>1 then
      checkOfficialDriver(true);checkExpected('default character in 0.40')
      assert(require('hotw/characters').select('ada').success)
      nextStage(33)
    elseif stage==33 and elapsed-at>1 then
      checkOfficialDriver(true);checkExpected('Ada character in 0.40')
      result.finished=true;result.success=true;result.variant=request.variant;write()
    end
  end)
  if not ok then result.finished=true;result.error=tostring(err);result.stage=stage;write() end
end
return M
