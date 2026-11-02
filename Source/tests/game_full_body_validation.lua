-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local elapsed,stage,at=0,0,0
local authorized,interiorOnly,replayOnly,pedalsOnly,modsOnly=false,false,false,false,false
local troubleMods=false
local feetOnly=false
local charactersOnly=false
local troubleIndex=1
local troubleVehicles={{model='camarokene',config='/vehicles/camarokene/ssm.pc'},{model='slivki',config='/vehicles/slivki/Silvia Spec-R (M).pc'},{model='jagftype15kene',config='/vehicles/jagftype15kene/S M.pc'}}
local function authorize()
  local path="/settings/hotw_full_body_test_request.json"
  local request=jsonReadFile(path)
  FS:removeFile(path)
  authorized=request and type(request.expires)=="number" and os.time()<request.expires
  interiorOnly=authorized and request.interiorOnly==true
  replayOnly=authorized and request.replayOnly==true
  pedalsOnly=authorized and request.pedalsOnly==true
  if pedalsOnly then settings.setValue('autoClutch',false);settings.setValue('autoThrottle',false) end
  modsOnly=authorized and request.modsOnly==true
  troubleMods=authorized and request.troubleMods==true
  feetOnly=authorized and request.feetOnly==true
  charactersOnly=authorized and request.charactersOnly==true
  modsOnly=modsOnly or troubleMods or feetOnly
  if modsOnly then
    local available={}
    local function inspect(prefix,source)
      for key,value in pairs(source) do if type(key)=='string' and key:lower():find('compress',1,true) then available[prefix..key]=type(value) end end
    end
    inspect('',_G);if type(Engine)=='table' then inspect('Engine.',Engine);for key,value in pairs(Engine) do if type(value)=='table' then inspect('Engine.'..tostring(key)..'.',value) end end end
    jsonWriteFile('/settings/hotw_native_compression.json',available,true)
  end
end
M.onExtensionLoaded=authorize
local report={finished=false,stages={}}
local baseline,shifted,vehicleId,preferences,rigidReference,editorSession,armCreates,initialArmFrame
local function body() return require('hotw/fullBodyRenderer').diagnostics() end
local costs={idle={},displaced={},steering={},moving={},editor={}}
local function recordCost()
  local group=(stage>=3 and stage<=5 and 'idle') or (stage==7 and 'displaced') or (stage==9 and 'steering') or (stage>=17 and stage<=19 and 'moving') or (stage>=22 and stage<=23 and 'editor')
  if group and body().drawing and body().frameCostMs then costs[group][#costs[group]+1]=body().frameCostMs end
end
local function summarizeCosts()
  report.frameCostsMs={}
  for group,values in pairs(costs) do
    table.sort(values); local sum=0
    for _,v in ipairs(values) do sum=sum+v end
    if #values>0 then report.frameCostsMs[group]={samples=#values,mean=sum/#values,p95=values[math.ceil(#values*.95)],max=values[#values]} end
  end
end
local function write() jsonWriteFile('/settings/hotw_full_body_test.json',report,true) end
local function temporarySnapshot()
  local out={body={files={},stems={}},rig={files={},stems={}},pedals={files={},stems={}}}
  for group,folder in pairs({body='/temp/hotw/full-body/',rig='/temp/hotw/rig-cache/',pedals='/temp/hotw/pedals/'}) do
    local seen={}
    for _,root in ipairs({folder,'/temp'..folder}) do for _,path in ipairs(FS:findFiles(root,'*',0,false,false) or {}) do
      if not seen[path] then
        assert(not path:find('/temp/temp/hotw/',1,true),'Importer created a second temporary folder: '..path)
        seen[path]=true;out[group].files[#out[group].files+1]=path
        local name=path:match('([^/\\]+)$');local stem=name and name:match('^([%a]+%-%d+%-%d+)[_.]')
        if stem then out[group].stems[stem]=true end
      end
    end end
    local count=0;for _ in pairs(out[group].stems) do count=count+1 end;out[group].count=count
  end
  return out
end
local function nextStage(n,name) stage=n; at=elapsed; report.phase=name; report.elapsed=elapsed; log("I","hotwFullBodyTest",name); report.stages[#report.stages+1]=name; write() end
local function capture(name) if not pedalsOnly then screenshot.doScreenshot(nil,nil,'/settings/hotw_fullbody_'..name,'png') end end
local function camera(offset,targetOffset)
  local v=be:getPlayerVehicle(0)
  local frame=require('hotw/animatedActor').getFrame()
  local target=vec3(body().bodyOrigin)+frame.rotation*vec3(targetOffset)
  local position=target+frame.rotation*vec3(offset)
  if core_camera.getActiveCamName(0)~='free' then core_camera.setByName(0,'free',false) end
  core_camera.setPosition(0,position)
  core_camera.setRotation(v:getID(),quatFromDir(target-position,frame.rotation*vec3(0,0,1)))
  core_camera.setFOV(v:getID(),70)
end
local function rigidState()
  local v=be:getPlayerVehicle(0)
  local r=quatFromDir(v:getDirectionVector(),v:getDirectionVectorUp()):inversed()
  local native=assert(scenetree.findObject('hotwFullBodyDriver'),'Missing native driver')
  local matrix=native:getTransform()
  local result={position=r*(native:getPosition()-v:getPosition()),axes={}}
  for i=1,3 do result.axes[i]=r*matrix:getColumn(i-1) end
  return result
end
local function checkRigid()
  assert(body().drawing,'Body stopped drawing during motion/impact')
  local current=rigidState()
  assert((current.position-rigidReference.position):length()<.025,'Body moved inside cabin')
  for i=1,3 do assert((current.axes[i]-rigidReference.axes[i]):length()<.005,'Body rotated independently of cabin') end
end
local function checkHands()
  local actor=assert(scenetree.findObject('hotwFullBodyDriver'),'Missing continuous driver')
  local native=actor:getTransform()
  local rotation=quat(native:toQuatF())
  for _,side in ipairs({'L','R'}) do
    local values={}
    local raw,expected=require('hotw/fullBodyRenderer').getNativeHand(side)
    for value in raw:gmatch('%S+') do values[#values+1]=assert(tonumber(value)) end
    assert(#values==7,'Native hand transform is missing')
    local point=actor:getPosition()+rotation*vec3(values[1],values[2],values[3])
    local difference=(point-vec3(body().hands[side].wrist)):length()
    if difference>=.002 then
      report.nativeMismatch={side=side,native=values,world={point.x,point.y,point.z},expected=body().hands[side].wrist,delta=difference}
      capture('native_pose_mismatch')
    end
    assert(difference<.002,'Native hand does not match the wheel-bound pose')
    local nativeRotation=quatFromAxisAngle(vec3(values[4],values[5],values[6]),values[7])
    for i=1,3 do
      local axis=vec3(i==1 and 1 or 0,i==2 and 1 or 0,i==3 and 1 or 0)
      local expectedAxis=vec3(expected[i],expected[4+i],expected[8+i])
      assert((nativeRotation*axis-expectedAxis):length()<.002,'Native wrist orientation differs from original animation')
    end
  end
end
local busWidthBase,busWidthKey,busWidthBuilds,busAsset,busData
local pedalBuilds
local function pedalCamera()
  local actor=assert(scenetree.findObject('hotwFullBodyDriver'))
  local r=quat(actor:getTransform():toQuatF())
  local v=be:getPlayerVehicle(0)
  local target=actor:getPosition()+r*vec3(body().feet.R.contact)
  local pos=target+r*vec3(.42,.2,.22)
  core_camera.setByName(0,'free',false)
  core_camera.setPosition(0,pos)
  core_camera.setRotation(v:getID(),quatFromDir(target-pos,v:getDirectionVectorUp()))
  core_camera.setFOV(v:getID(),60)
end
local function calfCamera(offset)
  local actor=assert(scenetree.findObject('hotwFullBodyDriver'))
  local rotation=quat(actor:getTransform():toQuatF())
  local target=actor:getPosition()+rotation*((vec3(body().feet.L.contact)+vec3(body().feet.R.contact))*.5)
  local position=target+rotation*vec3(offset)
  local v=be:getPlayerVehicle(0)
  core_camera.setByName(0,'free',false);core_camera.setPosition(0,position)
  core_camera.setRotation(v:getID(),quatFromDir(target-position,v:getDirectionVectorUp()))
  core_camera.setFOV(v:getID(),65)
end
local function checkPedal(signal)
  assert(body().drawing,'Character vanished during pedal test')
  checkHands()
  local renderer=require('hotw/fullBodyRenderer')
  local f=body().feet.R
  assert((vec3(f.contact)-vec3(f.target)):length()<.002,'Sole lost pedal contact')
  assert(f.mesh==body().pedals[signal].mesh,'Wrong active pedal')
  local raw,expected=renderer.getNativeFoot('R')
  local values={};for n in raw:gmatch('%S+') do values[#values+1]=assert(tonumber(n)) end
  assert(#values==7,'Native foot pose missing')
  assert((vec3(values[1],values[2],values[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native ankle does not follow its target')
  local rotation=quatFromAxisAngle(vec3(values[4],values[5],values[6]),values[7])
  local sole=jsonReadFile('/hotw/rigged/feet.json').contacts.R
  local forward=rotation*vec3(sole.forward)
  local v=be:getPlayerVehicle(0)
  assert(forward:dot(vec3(body().pedals[signal].forward))>.99,'Shoe does not follow pedal orientation')
  assert((rotation*vec3(sole.up)):dot(vec3(body().pedals[signal].normal))>.99,'Sole does not face the pedal')
  M.verifyFeet()
  report.pedalChecks=report.pedalChecks or {}
  report.pedalChecks[#report.pedalChecks+1]={vehicle=v:getJBeamFilename(),signal=signal,feet=deepcopy(body().feet),builds=body().builds}
  pedalCamera()
end
local function checkClutch(pressed)
  local f=assert(body().feet.L)
  local pad=assert(body().pedals.clutch,'Clutch prop not detected')
  assert(not f.resting and f.mesh==pad.mesh,'Left foot is not on clutch')
  assert((vec3(f.contact)-vec3(f.target)):length()<.002,'Toe lost clutch contact')
  if pressed then assert(pad.value>.9,'Clutch did not animate') end
  local raw=require('hotw/fullBodyRenderer').getNativeFoot('L')
  assert(raw and raw~='','Native clutch foot missing')
  report.clutchChecks=report.clutchChecks or {}
  report.clutchChecks[#report.clutchChecks+1]={vehicle=be:getPlayerVehicle(0):getJBeamFilename(),pressed=pressed,foot=deepcopy(f),pad=deepcopy(pad)}
end
function M.footUI(result) report.footUI=result;write();return true end
function M.manualFootUI(result) report.manualFootUI=result;write();return true end
function M.verifyFeet()
  checkHands()
  local renderer=require('hotw/fullBodyRenderer')
  local contacts=jsonReadFile('/hotw/rigged/feet.json').contacts
  for _,side in ipairs({'L','R'}) do
    local raw,expected=renderer.getNativeFoot(side);local values={}
    for n in raw:gmatch('%S+') do values[#values+1]=assert(tonumber(n)) end
    assert(#values==7,'Native foot missing')
    local position=vec3(values[1],values[2],values[3])
    local rotation=quatFromAxisAngle(vec3(values[4],values[5],values[6]),values[7])
    local kneeRaw,kneeExpected=renderer.getNativeKnee(side);local kneeValues={}
    for n in kneeRaw:gmatch('%S+') do kneeValues[#kneeValues+1]=assert(tonumber(n)) end
    assert(#kneeValues==7,'Native knee missing')
    local kneePosition=vec3(kneeValues[1],kneeValues[2],kneeValues[3])
    assert((kneePosition-vec3(kneeExpected[4],kneeExpected[8],kneeExpected[12])):length()<.002,'Native knee differs from leg IK')
    local leg=body().feet[side]
    if (leg.kneeExtension or 0)==0 then
      assert(kneePosition.z>=leg.kneeBase[3]-.002,'Knee dropped below its seated baseline')
      assert(math.abs(kneePosition.x-leg.kneeBase[1])<=.032,'Leg spread outside its original seated stance')
      assert(kneePosition.z<=leg.kneeBase[3]+leg.kneeRiseLimit+.002,'Knee rose too far from its seated stance')
      assert(math.abs(kneePosition.y-leg.kneeBase[2])<=leg.kneeDepthLimit+.002,'Knee moved too far in depth')
    end
    local endpointRaw,endpointExpected=renderer.getNativeCalfEndpoint(side);local endpoint={}
    for n in endpointRaw:gmatch('%S+') do endpoint[#endpoint+1]=assert(tonumber(n)) end
    assert(#endpoint==7,'Native calf endpoint missing')
    assert((vec3(endpoint[1],endpoint[2],endpoint[3])-vec3(endpointExpected[4],endpointExpected[8],endpointExpected[12])):length()<.002,'Calf extension endpoint lost its target')
    local endpointRotation=quatFromAxisAngle(vec3(endpoint[4],endpoint[5],endpoint[6]),endpoint[7])
    for axis=1,3 do
      local direction=vec3(axis==1 and 1 or 0,axis==2 and 1 or 0,axis==3 and 1 or 0)
      assert((endpointRotation*direction-vec3(endpointExpected[axis],endpointExpected[axis+4],endpointExpected[axis+8])):length()<.002,'Native calf endpoint rotation differs from axial stretch')
    end
    assert((position-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native foot differs from editor pose')
    assert((position+rotation*vec3(contacts[side].position)-vec3(body().feet[side].contact)):length()<.002,'Native toe differs from editor contact')
    for axis=1,3 do
      local direction=vec3(axis==1 and 1 or 0,axis==2 and 1 or 0,axis==3 and 1 or 0)
      assert((rotation*direction-vec3(expected[axis],expected[axis+4],expected[axis+8])):length()<.002,'Native foot rotation differs from editor')
    end
  end
  -- Verify the requested edit, not just agreement between the smoothed rig
  -- and its debug pose. This catches animations stuck at dtSim=0 in menus.
  local settings=require('hotw/pedalSettings')
  local selected=settings.selected()
  if selected then
    local v=be:getPlayerVehicle(0)
    local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
    local targets=require('hotw/pedalTargets')
    local p=assert(targets.editorProps(v,data)[selected])
    local calibration=assert(settings.calibration(p.key))
    local contact=assert(calibration.contact)
    local live=v:getProp(p.pid):getLiveTransformWorld();local rotation=quat(live:toQuatF())
    local _,frame=renderer.getDebugSkeleton();local inverse=frame.rotation:inversed()
    local position=inverse*(live:getColumn(3)+v:getPosition()+rotation*vec3(contact.position)-frame.origin)
    local normal,forward=inverse*(rotation*vec3(contact.normal)),inverse*(rotation*vec3(contact.forward))
    local wanted=targets.adjust({position={position.x,position.y,position.z},normal={normal.x,normal.y,normal.z},forward={forward.x,forward.y,forward.z}},calibration)
    local side=selected=='clutch' and 'L' or 'R'
    assert((vec3(body().feet[side].contact)-vec3(wanted.position)):length()<.002,'Paused editor did not reach the requested toe offset')
    local raw=renderer.getNativeFoot(side);local fields={}
    for n in raw:gmatch('%S+') do fields[#fields+1]=assert(tonumber(n)) end
    local footRotation=quatFromAxisAngle(vec3(fields[4],fields[5],fields[6]),fields[7])
    assert((footRotation*vec3(contacts[side].up)):dot(vec3(wanted.normal))>.999,'Paused editor did not reach requested foot rotation')
    assert((footRotation*vec3(contacts[side].forward)):dot(vec3(wanted.forward))>.999,'Paused editor did not reach requested foot direction')
  end
  return {success=true,builds=body().builds,actorCount=body().actorCount,feet=deepcopy(body().feet)}
end
local footSession,footValues
local function replaySnapshot()
  local vehicle=be:getPlayerVehicle(0)
  local p=vehicle:getPosition()
  local seat=require('hotw/seatAnchor').diagnostics()
  local data=core_vehicle_manager.getVehicleData(vehicle:getID()).vdata
  local props={}
  for _,v in pairs(data.props or {}) do
    if v.func=='steering' or (v.originalMesh or v.mesh)=='hotw_arms_prop' then
      local prop=vehicle:getProp(v.pid)
      if prop then
        local live=prop:getLiveTransformWorld():getColumn(3)
        local rest=prop:getBaseTranslationGlobal()
        props[#props+1]={name=v.originalMesh or v.mesh,pid=v.pid,live={live.x,live.y,live.z},rest={rest.x,rest.y,rest.z}}
      end
    end
  end
  return {body=deepcopy(body()),seat=seat,vehicle={id=vehicle:getID(),position={p.x,p.y,p.z}},props=props,replay=deepcopy(core_replay.state)}
end
local function checkWidth(width)
  local renderer=require('hotw/fullBodyRenderer')
  local skeleton=renderer.getDebugSkeleton()
  local lateral=(vec3(skeleton.L.shoulder)-vec3(skeleton.R.shoulder)):normalized()
  for _,side in ipairs({'L','R'}) do
    local raw=renderer.getNativeElbow(side)
    local values={}; for v in raw:gmatch('%S+') do values[#values+1]=assert(tonumber(v)) end
    local elbow=vec3(values[1],values[2],values[3])
    assert((elbow-vec3(skeleton[side].elbow)):length()<.002,'Native elbow differs from the width pose')
    local expected=busWidthBase[side]+lateral*width*(side=='L' and 1 or -1)
    assert((elbow-expected):length()<.015,'Width did not move the elbow outward/inward in the seated frame')
  end
  assert(renderer.diagnostics().builds==busWidthBuilds,'Width recreated the full-body model')
  assert(require('hotw/animatedActor').diagnostics().asset==busAsset,'Width rebuilt the animation asset')
  checkHands()
end
local characterIndex,characterStage,characterAt=1,0,0
local characterList,characterAsset,characterBuilds,characterVisibility
local function characterStep()
  local catalog=require('hotw/characters')
  local renderer=require('hotw/fullBodyRenderer')
  if characterStage==0 then
    assert(body().drawing,'Original driver did not load')
    characterList=catalog.state().characters
    characterAsset=require('hotw/animatedActor').diagnostics().asset
    characterVisibility=deepcopy(require('hotw/uiSettings').get())
    core_camera.setByName(0,'driver',false)
    report.characters={}
    characterStage=1
  elseif characterStage==1 then
    local entry=characterList[characterIndex]
    if not entry then
      assert(catalog.select('default').success)
      report.temporary=temporarySnapshot()
      assert(report.temporary.body.count<=1,'Character swaps accumulated temporary shapes')
      report.success=true;report.finished=true;write();return
    end
    local result=catalog.select(entry.id)
    assert(result.success,result.message)
    assert(catalog.current().id==entry.id,'Character choice not persisted')
    characterBuilds=body().builds
    assert(catalog.select(entry.id).success and body().builds==characterBuilds,'Same character recreated actor')
    report.phase='validating '..entry.id;write()
    characterStage=2;characterAt=elapsed
  elseif characterStage==2 and elapsed-characterAt>1 then
    local entry=characterList[characterIndex]
    assert(body().character==entry.id and body().drawing,'Selected character is not drawing')
    assert(body().actorCount==1,'Multiple drivers created')
    assert(require('hotw/animatedActor').diagnostics().asset==characterAsset,'Character rebuilt calibrated hand animation')
    for _,side in ipairs({'L','R'}) do
      local raw,expected=renderer.getNativeFoot(side)
      local p={};for v in raw:gmatch('%S+') do p[#p+1]=assert(tonumber(v)) end
      local target={expected[4],expected[8],expected[12]}
      assert((vec3(p[1],p[2],p[3])-vec3(target)):length()<.002,'Native ankle differs from character IK')
      assert(body().feet[side].resting or (vec3(body().feet[side].contact)-vec3(body().feet[side].target)):length()<.002,'Character toe missed pedal')
    end
    core_camera.setByName(0,'orbit',false)
    characterStage=3;characterAt=elapsed
  elseif characterStage==3 and elapsed-characterAt>.5 then
    assert(body().builds==characterBuilds,'Changing camera rebuilt character')
    core_camera.setByName(0,'driver',false)
    be:getPlayerVehicle(0):reset()
    characterStage=4;characterAt=elapsed
  elseif characterStage==4 and elapsed-characterAt>1 then
    assert(body().builds==characterBuilds and body().drawing,'Reset recreated or hid character')
    local after=require('hotw/uiSettings').get()
    for _,key in ipairs({'hands','arms','body','head'}) do assert(after.visibility[key]==characterVisibility.visibility[key],'Character changed visibility preference') end
    report.characters[#report.characters+1]={id=characterList[characterIndex].id,builds=body().builds,feet=deepcopy(body().feet),actorCount=body().actorCount}
    write();characterIndex=characterIndex+1;characterStage=1
  end
end
function M.onUpdate(dt)
  if not authorized then return end
  elapsed=elapsed+(dt or 0)
  if report.finished then return end
  local ok,err=pcall(function()
    if charactersOnly and stage>=2 then
      if elapsed-at<20 or not be:getPlayerVehicle(0) then return end
      characterStep();return
    end
    recordCost()
    if stage==30 or stage==32 then
      local cameras=core_camera.getCameraDataById(be:getPlayerVehicle(0):getID())
      local driver=assert(cameras['onboard.driver'],'Missing driver camera')
      driver.relativePitch=1; driver.relativeYaw=0
    end
    if stage>=17 and stage<=20 and body().drawing then camera({-.65,.6,.2},{0,.35,-.2}) end
    if stage==0 and elapsed>5 then
      freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json')
      nextStage(1,'waiting for initial map and vehicle')
    elseif stage==1 and elapsed-at>(modsOnly and 8 or 45) and be:getPlayerVehicle(0) then
      core_vehicles.replaceVehicle('scintilla',{})
      nextStage(2,'waiting for Scintilla first spawn')
    elseif stage==2 and elapsed-at>20 and be:getPlayerVehicle(0) then
      assert(body().drawing,'Full body failed to draw: '..tostring(extensions.hotw.diagnostics().status))
      assert(body().anchor=='seat nodes' or body().anchor=='rigid cabin','No seated body anchor')
      assert(body().actorCount==1,'Driver is not a single model')
      assert((vec3(body().bodyOrigin)-require('hotw/animatedActor').getFrame().origin):length()<.025,'First-spawn body origin is incorrect')
      assert(not require('hotw/animatedActor').diagnostics().actorAlive,'An extra arms actor is loaded')
      checkHands()
      preferences=deepcopy(require('hotw/uiSettings').get())
      vehicleId=be:getPlayerVehicle(0):getID()
      core_camera.setByName(0,'driver',false)
      if feetOnly then guihooks.trigger('HotwFeetUIStart');nextStage(90,'validating foot editor UI')
      elseif troubleMods then local entry=troubleVehicles[troubleIndex];core_vehicles.replaceVehicle(entry.model,{config=entry.config});nextStage(50,'loading '..entry.model)
      elseif modsOnly then core_vehicles.replaceVehicle('lc300ken',{});nextStage(50,'loading mod pedal test')
      elseif pedalsOnly then core_vehicles.replaceVehicle('sbr',{config='/vehicles/sbr/base_RWD_M.pc'});nextStage(50,'loading SBR manual pedal test')
      elseif replayOnly then nextStage(40,'preparing replay recording')
      elseif interiorOnly then nextStage(30,'driver camera looking down')
      else nextStage(3,'interior full body') end
    elseif stage==90 and report.footUI and report.footUI.finished then
      assert(report.footUI.success,report.footUI.error)
      core_vehicles.replaceVehicle('camarokene',{config='/vehicles/camarokene/ssm.pc'})
      nextStage(91,'loading unknown clutch for manual editor')
    elseif stage==91 and elapsed-at>20 and body().drawing then
      guihooks.trigger('HotwManualFeetUIStart');nextStage(96,'checking left-foot editor UI')
    elseif stage==96 and report.manualFootUI and report.manualFootUI.finished then
      assert(report.manualFootUI.success,report.manualFootUI.error)
      -- Exercise a real, valid animated prop with its automatic surface
      -- withheld. A missing mesh in a third-party vehicle cannot validate
      -- pedal motion, so emulate only the unsupported-surface condition.
      local vehicle=be:getPlayerVehicle(0)
      local data=core_vehicle_manager.getVehicleData(vehicle:getID()).vdata
      local blocked
      for _,p in pairs(data.props) do local name,signal=require('hotw/pedalTargets').candidate(p);if signal=='clutch' then blocked=name end end
      assert(blocked,'Manual vehicle has no animated clutch')
      local geometry=require('hotw/pedalGeometry');local request=geometry.request
      geometry.request=function(...) local result=deepcopy(request(...));result[blocked]=nil;return result end
      require('hotw/pedalTargets').reset()
      local settings=require('hotw/pedalSettings')
      local opened=settings.openEditor();footSession=assert(opened.session,opened.message)
      report.manualPedals=deepcopy(opened.pedals)
      assert(opened.values.clutch,'Equipped unmeasured clutch absent from editor')
      for _,p in ipairs(opened.pedals) do if p.value=='clutch' then assert(not p.automatic,'Fixture did not withhold the clutch surface') end end
      footValues=deepcopy(opened.values);footValues.clutch.position={.01,.02,-.03};footValues.clutch.rotation={12,-8,20}
      assert(settings.previewEditor(footSession,footValues,'clutch').success)
      pedalBuilds=body().builds
      nextStage(92,'checking manual clutch pose')
    elseif stage==92 and elapsed-at>2 then
      report.unknownPedal=M.verifyFeet();checkClutch(false)
      assert(require('hotw/pedalSettings').closeEditor(footSession,true).success)
      require('hotw/pedalSettings').clear()
      be:getPlayerVehicle(0):queueLuaCommand("controller.mainController.setGearboxMode('realistic'); input.event('clutch',1,1)")
      nextStage(93,'checking saved clutch motion')
    elseif stage==93 and elapsed-at>3 then
      M.verifyFeet();checkClutch(true);capture('feet_unknown')
      be:getPlayerVehicle(0):reset();nextStage(94,'checking saved foot pose after reset')
    elseif stage==94 and elapsed-at>8 then
      M.verifyFeet();checkClutch(false)
      assert(body().builds==pedalBuilds,'Foot editor/reset rebuilt the character')
      assert(require('hotw/pedalSettings').state().values.clutch.rotation[3]==20,'Saved clutch rotation lost on reset')
      local settings=require('hotw/pedalSettings');local opened=settings.openEditor()
      footSession=assert(opened.session);footValues=deepcopy(opened.values)
      footValues.brake.position={0,-.06,.08};footValues.brake.rotation={0,26,0}
      assert(settings.previewEditor(footSession,footValues,'brake').success)
      nextStage(101,'checking calf attachment with a retracted and rotated foot')
    elseif stage==101 and elapsed-at>2 then
      report.retractedLegs=M.verifyFeet()
      assert(body().builds==pedalBuilds,'Leg IK rebuilt the character')
      calfCamera({.38,.24,.18});nextStage(102,'capturing retracted legs from the side')
    elseif stage==102 and elapsed-at>1 then
      capture('legs_retracted_side');nextStage(104,'waiting for side leg capture')
    elseif stage==104 and elapsed-at>1 then
      calfCamera({0,.48,.34});nextStage(103,'capturing retracted legs from above')
    elseif stage==103 and elapsed-at>1 then
      capture('legs_retracted_front');nextStage(105,'waiting for front leg capture')
    elseif stage==105 and elapsed-at>1 then
      assert(require('hotw/pedalSettings').closeEditor(footSession,false).success)
      report.cacheLoaded=temporarySnapshot()
      assert(report.cacheLoaded.body.count==1,'Compiled full-body generations accumulated')
      assert(report.cacheLoaded.rig.count<=2,'Compiled rig generations accumulated')
      assert(report.cacheLoaded.pedals.count==0,'Pedal extraction left temporary shapes')
      extensions.hotw.setEnabled(false);require('hotw/previewRenderer').clear();require('hotw/wheelSettings').clearSession()
      nextStage(97,'checking native cache cleanup after unload')
    elseif stage==97 and elapsed-at>2 then
      report.cacheAfterUnload=temporarySnapshot()
      for _,group in ipairs({'body','rig','pedals'}) do assert(report.cacheAfterUnload[group].count==0,'Unload left '..group..' temporary generations') end
      extensions.hotw.setEnabled(true);nextStage(98,'checking cache recreation after unload')
    elseif stage==98 and elapsed-at>3 and body().drawing then
      checkHands();M.verifyFeet()
      report.cacheReloaded=temporarySnapshot()
      assert(report.cacheReloaded.body.count==1 and report.cacheReloaded.rig.count<=2 and report.cacheReloaded.pedals.count==0,'Reload grew the temporary cache')
      extensions.hotw.setEnabled(false);require('hotw/previewRenderer').clear();require('hotw/wheelSettings').clearSession()
      nextStage(99,'checking final temporary cleanup')
    elseif stage==99 and elapsed-at>2 then
      report.cacheFinal=temporarySnapshot()
      for _,group in ipairs({'body','rig','pedals'}) do assert(report.cacheFinal[group].count==0,'Final unload left '..group..' temporary generations') end
      report.success=true;report.finished=true;report.phase='complete';write()
    elseif (stage==50 or stage==60) and elapsed-at>16 and body().drawing then
      -- A restored pause/settings route can suppress vehicle input processing.
      -- Resume only this isolated test session before exercising live pedals.
      if pedalsOnly then
        guihooks.trigger('HotwDriveTestResume');simTimeAuthority.clearPauseStack();be:setPhysicsRunning(true)
        require('hotw/pedalSettings').clearSession()
      end
      local v=be:getPlayerVehicle(0)
      v:queueLuaCommand("controller.mainController.setGearboxMode('realistic'); electrics.setIgnitionLevel(0); input.event('brake',0,1); input.event('throttle',0.7,1)")
      pedalBuilds=body().builds
      nextStage(stage+1,'pressing accelerator')
    elseif (stage==51 or stage==61) and elapsed-at>3 then
      report.currentBody=deepcopy(body());write()
      if troubleMods or (pedalsOnly and stage==51) then checkClutch(false) end
      checkPedal('throttle');nextStage(stage+1,'capturing accelerator')
    elseif (stage==52 or stage==62) and elapsed-at>2 then
      capture(stage==52 and 'pedals_throttle' or 'etkc_throttle')
      be:getPlayerVehicle(0):queueLuaCommand("input.event('throttle',0,1); input.event('brake',1,1)")
      nextStage(stage+1,'pressing brake')
    elseif (stage==53 or stage==63) and elapsed-at>3 then
      checkPedal('brake');nextStage(stage+1,'capturing brake')
    elseif (stage==54 or stage==64) and elapsed-at>2 then
      capture(stage==54 and 'pedals_brake' or 'etkc_brake')
      if troubleMods or (pedalsOnly and stage==54) then
        be:getPlayerVehicle(0):queueLuaCommand("input.event('brake',0,1); input.event('clutch',1,1)")
        nextStage(70,'pressing clutch')
      elseif stage==64 then report.success=true;report.finished=true;report.phase='complete';write()
      else
        be:getPlayerVehicle(0):queueLuaCommand("input.event('brake',0,1)")
        nextStage(55,'returning to accelerator')
      end
    elseif stage==55 and elapsed-at>3 then
      checkPedal('throttle');nextStage(56,'capturing return')
    elseif stage==56 and elapsed-at>2 then
      capture('pedals_return');be:getPlayerVehicle(0):reset();nextStage(57,'checking pedal reset')
    elseif stage==57 and elapsed-at>8 then
      assert(body().builds==pedalBuilds,'Reset rebuilt the pedal character')
      checkPedal('throttle');nextStage(58,'capturing reset')
    elseif stage==58 and elapsed-at>2 then
      capture('pedals_reset')
      if troubleMods then
        troubleIndex=troubleIndex+1
        if troubleIndex>#troubleVehicles then report.success=true;report.finished=true;report.phase='complete';write()
        else local entry=troubleVehicles[troubleIndex];core_vehicles.replaceVehicle(entry.model,{config=entry.config});nextStage(50,'loading '..entry.model) end
      else core_vehicles.replaceVehicle(modsOnly and 'G20_Domestic' or 'etkc',{});nextStage(60,'loading second pedal test') end
    elseif stage==70 and elapsed-at>3 then
      checkClutch(true);checkPedal('throttle');nextStage(71,'capturing clutch')
    elseif stage==71 and elapsed-at>2 then
      capture('clutch_'..troubleIndex)
      be:getPlayerVehicle(0):queueLuaCommand("input.event('clutch',0,1)")
      nextStage(55,'returning to accelerator')
    elseif stage==30 and elapsed-at>4 then
      assert(core_camera.getActiveCamName(0)=='driver','Look-down test is not in the driver camera')
      checkHands(); capture('look_down')
      -- screenshot.doScreenshot captures asynchronously. Keep the driver
      -- camera active until the screenshot has reached the render thread.
      nextStage(32,'capturing driver look down')
    elseif stage==32 and elapsed-at>2 then
      core_camera.getCameraDataById(vehicleId)['onboard.driver'].relativePitch=0
      camera({-.5,.5,.2},{0,.35,-.2})
      nextStage(31,'external neck and collar visibility')
    elseif stage==31 and elapsed-at>4 then
      assert(body().drawing and body().builds==1,'Camera change recreated or hid the character')
      checkHands(); capture('neck_external')
      nextStage(33,'capturing external neck and collar')
    elseif stage==33 and elapsed-at>2 then
      report.success=true; report.finished=true; report.phase='complete'; write()
    elseif stage==40 and elapsed-at>3 then
      report.live=replaySnapshot()
      rigidReference=rigidState()
      camera({-.65,.6,.2},{0,.35,-.2})
      local started=core_replay.startRecording(); assert(started.success,started.message)
      report.recordedFile=started.filename
      local v=be:getPlayerVehicle(0); local velocity=v:getDirectionVector()*10
      v:applyClusterVelocityScaleAdd(v:getRefNodeId(),0,velocity.x,velocity.y,velocity.z)
      nextStage(41,'recording moving vehicle')
    elseif stage==41 and elapsed-at>8 then
      report.recorded=replaySnapshot(); capture('replay_live')
      local stopped=core_replay.stopRecording({autoplayAfterStopping=true}); assert(stopped.success,stopped.message)
      nextStage(42,'loading replay playback')
    elseif stage==42 and elapsed-at>8 then
      assert(core_replay.getState()=='playback','Replay did not start')
      assert(be:getPlayerVehicle(0),'No player replay vehicle')
      report.playback=replaySnapshot()
      core_replay.pause(true)
      camera({-.65,.6,.2},{0,.35,-.2})
      nextStage(43,'capturing replay playback')
    elseif stage==43 and elapsed-at>3 then
      capture('replay_playback'); checkHands()
      nextStage(44,'checking replay body reference')
    elseif stage==44 and elapsed-at>2 then
      report.playback=replaySnapshot()
      local original=vec3(report.live.seat.offset)
      local current=vec3(report.playback.seat.offset)
      report.replaySeatDrift=(original-current):length()
      assert(report.replaySeatDrift<.025,'Replay rebound the body to the wrong cabin reference')
      report.success=true; report.finished=true; report.phase='complete'; write()
    elseif stage==3 and elapsed-at>4 then
      capture('interior'); report.initial=deepcopy(body())
      nextStage(4,'side camera')
    elseif stage==4 and elapsed-at>3 then
      camera({-.5,.5,.2},{0,.35,-.2})
      nextStage(5,'external full body')
    elseif stage==5 and elapsed-at>4 then
      capture('external'); baseline=deepcopy(body()); rigidReference=rigidState()
      initialArmFrame=deepcopy(require('hotw/animatedActor').getFrame())
      armCreates=require('hotw/animatedActor').diagnostics().creates
      nextStage(6,'controlled wheel displacement')
    elseif stage==6 and elapsed-at>3 then
      local v=be:getPlayerVehicle(0)
      local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
      for _,p in pairs(data.props or {}) do
        if (p.originalMesh or p.mesh)=='hotw_arms_prop' or p.func=='steering' then
          local prop=v:getProp(p.pid)
          if prop then
            prop:setBaseRotation(prop:getBaseRotation()+vec3(.35,0,.2))
            local position=prop:getBaseTranslationGlobal()+vec3(0,-.45,.2)
            if p.baseTranslationGlobalRigid then prop:setBaseTranslationGlobalRigid(position)
            elseif p.baseTranslationGlobalElastic then prop:setBaseTranslationGlobalElastic(position)
            else prop:setBaseTranslationGlobal(position) end
          end
        end
      end
      nextStage(7,'checking seat anchor during wheel displacement')
    elseif stage==7 and elapsed-at>4 then
      shifted=deepcopy(body()); report.displaced=shifted
      local drift=(rigidState().position-rigidReference.position):length()
      checkRigid()
      report.bodyDrift=drift
      assert(drift<.025,'Body followed steering displacement: '..drift)
      checkHands()
      local current=require('hotw/animatedActor').getFrame()
      assert((current.origin-initialArmFrame.origin):length()>.2,'Arms did not follow wheel displacement')
      assert((current.rotation*vec3(0,1,0)-initialArmFrame.rotation*vec3(0,1,0)):length()>.1,'Test did not rotate the column')
      assert(shifted.builds==baseline.builds,'Wheel displacement rebuilt the rig')
      capture('displaced')
      nextStage(8,'steering while displaced')
    elseif stage==8 and elapsed-at>3 then
      be:getPlayerVehicle(0):queueLuaCommand("input.event('steering',0.5,1)")
      nextStage(9,'checking steering')
    elseif stage==9 and elapsed-at>4 then
      report.steering=require('hotw/animatedActor').diagnostics().steeringAngle
      assert(math.abs(report.steering or 0)>20,'Steering did not animate')
      checkHands()
      capture('steering')
      nextStage(10,'resetting vehicle')
    elseif stage==10 and elapsed-at>3 then
      be:getPlayerVehicle(0):queueLuaCommand("input.event('steering',0,1)")
      be:getPlayerVehicle(0):reset()
      nextStage(11,'checking reset')
    elseif stage==11 and elapsed-at>8 then
      assert(body().drawing,'Full body missing after reset')
      assert(body().builds==shifted.builds,'Reset reimported the character')
      assert(require('hotw/animatedActor').diagnostics().creates==armCreates,'Reset reimported the arms')
      checkRigid()
      checkHands()
      report.reset=deepcopy(body())
      local settings=deepcopy(preferences); settings.visibility={body=false,head=false,hands=false,arms=false}; settings.debug.enabled=false
      assert(require('hotw/uiSettings').apply(settings).success)
      nextStage(12,'checking full-body visibility')
    elseif stage==12 and elapsed-at>3 then
      assert(not body().drawing,'Driver remains visible with all parts hidden')
      require('hotw/uiSettings').apply(preferences)
      gameplay_walk.setWalkingMode(true,nil,nil,true)
      nextStage(13,'checking exit vehicle')
    elseif stage==13 and elapsed-at>5 then
      assert(gameplay_walk.isWalking(),'Walking mode did not start')
      assert(not body().drawing,'Driver remains visible outside vehicle')
      gameplay_walk.getInVehicle(be:getObjectByID(vehicleId))
      nextStage(14,'checking reentry')
    elseif stage==14 and elapsed-at>6 then
      assert(not gameplay_walk.isWalking() and body().drawing,'Driver missing after reentry')
      core_vehicles.replaceVehicle('bastion',{})
      nextStage(15,'checking second vehicle')
    elseif stage==15 and elapsed-at>20 and be:getPlayerVehicle(0) then
      assert(body().drawing,'Body missing on second vehicle')
      report.secondVehicle=deepcopy(body())
      camera({-.65,.6,.2},{0,.35,-.2})
      nextStage(16,'second vehicle view')
    elseif stage==16 and elapsed-at>4 then
      capture('bastion')
      rigidReference=rigidState()
      local v=be:getPlayerVehicle(0); local velocity=v:getDirectionVector()*25
      v:applyClusterVelocityScaleAdd(v:getRefNodeId(),0,velocity.x,velocity.y,velocity.z)
      nextStage(17,'moving at 90 kmh')
    elseif stage==17 and elapsed-at>3 then
      checkRigid(); checkHands(); capture('moving')
      be:getPlayerVehicle(0):queueLuaCommand("input.event('brake',1,1)")
      nextStage(18,'hard braking')
    elseif stage==18 and elapsed-at>3 then
      checkRigid(); checkHands(); capture('braking')
      local v=be:getPlayerVehicle(0)
      v:setPosition(v:getPosition()+vec3(0,0,5))
      v:applyClusterVelocityScaleAdd(v:getRefNodeId(),0,0,0,-18)
      nextStage(19,'ground impact')
    elseif stage==19 and elapsed-at>5 then
      checkRigid(); checkHands(); capture('impact'); report.impact=deepcopy(body())
      nextStage(20,'finishing')
    elseif stage==20 and elapsed-at>2 then
      be:getPlayerVehicle(0):queueLuaCommand("input.event('brake',0,1)")
      be:getPlayerVehicle(0):reset()
      nextStage(21,'preparing editor validation')
    elseif stage==21 and elapsed-at>8 then
      local opened=require('hotw/wheelSettings').openEditor()
      editorSession=assert(opened.session,opened.message)
      nextStage(22,'checking editor')
    elseif stage==22 and elapsed-at>4 then
      assert(require('hotw/animatedActor').diagnostics().editorActive,'Editor actor not active')
      assert(not require('hotw/animatedActor').diagnostics().actorAlive,'Editor loaded another arms mesh')
      local settings=require('hotw/wheelSettings')
      local values=deepcopy(settings.currentValues()); values.L.position[1]=values.L.position[1]+.01
      local result=settings.previewEditor(editorSession,values,'L','position')
      assert(result.success~=false,result.message)
      nextStage(23,'closing editor')
    elseif stage==23 and elapsed-at>3 then
      require('hotw/wheelSettings').closeEditor(editorSession,false)
      nextStage(24,'checking continuous driver after editor')
    elseif stage==24 and elapsed-at>6 then
      assert(body().drawing and not body().editing,'Full body did not return after editor')
      assert(not require('hotw/animatedActor').diagnostics().actorAlive,'An extra actor remained after editor')
      checkHands()
      report.editorPassed=true
      core_vehicles.replaceVehicle('citybus',{})
      nextStage(25,'loading bus for elbow width validation')
    elseif stage==25 and elapsed-at>20 and be:getPlayerVehicle(0) then
      assert(body().drawing,'Driver missing on bus')
      local settings=require('hotw/wheelSettings')
      local opened=settings.openEditor(); editorSession=assert(opened.session,opened.message)
      busWidthKey=opened.key
      busData=deepcopy(opened.values); busData.arms.elbowWidth=0
      assert(settings.previewArmEditor(editorSession,busData).success~=false)
      nextStage(26,'measuring neutral bus elbows')
    elseif stage==26 and elapsed-at>3 then
      busWidthBase={}
      local renderer=require('hotw/fullBodyRenderer')
      for _,side in ipairs({'L','R'}) do
        local raw=renderer.getNativeElbow(side); local v={}
        for n in raw:gmatch('%S+') do v[#v+1]=assert(tonumber(n)) end
        busWidthBase[side]=vec3(v[1],v[2],v[3])
      end
      busWidthBuilds=body().builds; busAsset=require('hotw/animatedActor').diagnostics().asset
      busData.arms.elbowWidth=.15
      local result=require('hotw/wheelSettings').previewArmEditor(editorSession,busData)
      assert(result.success~=false and not result.rebuilt,'Width must preview without rebuilding')
      camera({-.65,.6,.2},{0,.35,-.2})
      nextStage(27,'checking wider bus elbows')
    elseif stage==27 and elapsed-at>3 then
      checkWidth(.15); capture('elbow_wide_bus')
      busData.arms.elbowWidth=-.1
      assert(require('hotw/wheelSettings').previewArmEditor(editorSession,busData).success~=false)
      nextStage(28,'checking narrower bus elbows')
    elseif stage==28 and elapsed-at>3 then
      checkWidth(-.1); capture('elbow_narrow_bus')
      local settings=require('hotw/wheelSettings')
      busData.arms.elbowWidth=.15
      assert(settings.previewArmEditor(editorSession,busData).success~=false)
      assert(settings.closeEditor(editorSession,true).success)
      local stored=assert(jsonReadFile('/settings/hotw/wheels.json'))
      report.savedBusWidth=stored.wheels[busWidthKey].arms.elbowWidth
      assert(type(report.savedBusWidth)=='number' and math.abs(report.savedBusWidth-.15)<1e-6,'Bus width was not saved per wheel: '..tostring(report.savedBusWidth))
      nextStage(29,'checking saved bus elbow width')
    elseif stage==29 and elapsed-at>4 then
      busAsset=require('hotw/animatedActor').diagnostics().asset
      checkWidth(.15)
      report.elbowWidthPassed=true
      summarizeCosts()
      report.success=true; report.finished=true; report.phase='complete'; write()
    end
  end)
  if not ok then report.success=false; report.error=tostring(err); report.finished=true; write() end
end
return M
