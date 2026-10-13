local M={}
local elapsed,stage,at=0,0,0
local authorized,interiorOnly,replayOnly=false,false,false
local function authorize()
  local path="/settings/hotw_full_body_test_request.json"
  local request=jsonReadFile(path)
  FS:removeFile(path)
  authorized=request and type(request.expires)=="number" and os.time()<request.expires
  interiorOnly=authorized and request.interiorOnly==true
  replayOnly=authorized and request.replayOnly==true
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
local function nextStage(n,name) stage=n; at=elapsed; report.phase=name; report.elapsed=elapsed; log("I","hotwFullBodyTest",name); report.stages[#report.stages+1]=name; write() end
local function capture(name) screenshot.doScreenshot(nil,nil,'/settings/hotw_fullbody_'..name,'png') end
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
function M.onUpdate(dt)
  if not authorized then return end
  elapsed=elapsed+(dt or 0)
  if report.finished then return end
  local ok,err=pcall(function()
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
    elseif stage==1 and elapsed-at>45 and be:getPlayerVehicle(0) then
      core_vehicles.replaceVehicle('scintilla',{})
      nextStage(2,'waiting for Scintilla first spawn')
    elseif stage==2 and elapsed-at>20 and be:getPlayerVehicle(0) then
      assert(body().drawing,'Full body failed to draw: '..tostring(extensions.hotw.diagnostics().status))
      assert(body().anchor=='rigid cabin','No rigid body anchor')
      assert(body().actorCount==1,'Driver is not a single model')
      assert((vec3(body().bodyOrigin)-require('hotw/animatedActor').getFrame().origin):length()<.025,'First-spawn body origin is incorrect')
      assert(not require('hotw/animatedActor').diagnostics().actorAlive,'An extra arms actor is loaded')
      checkHands()
      preferences=deepcopy(require('hotw/uiSettings').get())
      vehicleId=be:getPlayerVehicle(0):getID()
      core_camera.setByName(0,'driver',false)
      if replayOnly then nextStage(40,'preparing replay recording')
      elseif interiorOnly then nextStage(30,'driver camera looking down')
      else nextStage(3,'interior full body') end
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
