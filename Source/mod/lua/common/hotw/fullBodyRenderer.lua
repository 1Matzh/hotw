-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Driver camera anchor in the HOTW motion head axes, in metres.
local headCameraPoint={.002212,-.002125,.135720}
local function newInstance(require,player)
local M={}
local rig=require('hotw/fullBodyRig')
local m=require('hotw/clipIK').rigMath
local seat=require('hotw/seatAnchor')
local pedals=require('hotw/pedalTargets')
local headLook=require('hotw/headLook')
local eyes=require('hotw/eyeLook').new()
local headPhysics=require('hotw/headPhysics')
local cameraPolicy=require('hotw/cameraPolicy')
local shifts=require('hotw/shiftAnimation')
local handbrake=require('hotw/handbrakeAnimation')
local picker=require('hotw/targetPicker')
local leverSettings=require('hotw/leverSettings')
local idleAnimation=require('hotw/idleAnimation')
local obj,definition,constructor,spec,sourceAsset,bodyFrame,debugPose
local exteriorHead,exteriorHeadVisible
local hidden=true
local serial,tick=0,0
local previous,visibilityKey={},nil
local meshList,activeCharacter
local cache=require('hotw/rigCache')
local root=cache.bodyDirectory()
local suffix=player==0 and '' or ('P'..(player+1))
local objectName,definitionName='hotwFullBodyDriver'..suffix,'hotwFullBodyDefinition'..suffix
local poseScript,inspectScript,currentPose
local poseCommand,poseEval
local dirtyBoneFields,dirtyPoseFields={},{}
local uploadedBones,uploadedCount
local frameTimer
local detailContext,detailsReady
local poseWorkspace
local activeSizeKey,activeSizes
local diagnostics={drawing=false,builds=0,meshUploads=0,poseUpdates=0,nodeWrites=0}
local zeroPosition={0,0,0}
function M.hide()
  if obj and not hidden then obj:setHidden(true);hidden=true end
  if exteriorHead then exteriorHead:setHidden(true);exteriorHeadVisible=false;visibilityKey=nil end
  cameraPolicy.restorePresence()
  cameraPolicy.clearHeadCamera()
  require('hotw/paddleProps').restore()
  diagnostics.drawing=false
end
function M.reset() M.hide(); pedals.reset(); headLook.reset();eyes.reset();headPhysics.reset(); shifts.reset();handbrake.reset();require('hotw/hornAnimation').reset();idleAnimation.reset();if spec then spec.stillFeet=nil end; bodyFrame,debugPose,currentPose,detailContext=nil,nil,nil,nil end
function M.detach() M.hide(); seat.detach(); pedals.reset(); headLook.reset();eyes.reset();headPhysics.reset(); shifts.reset();handbrake.reset();require('hotw/hornAnimation').reset();idleAnimation.reset();if spec then spec.stillFeet=nil end; bodyFrame,debugPose,currentPose,detailContext=nil,nil,nil,nil end
function M.isDrawing() return diagnostics.drawing end
local function deleteExteriorHead()
  if exteriorHead then exteriorHead:delete();exteriorHead,exteriorHeadVisible=nil,nil end
end
function M.clear()
  M.reset()
  require('hotw/characterColors').detach(player)
  seat.clear()
  pedals.clear()
  deleteExteriorHead()
  if obj then obj:delete(); obj=nil end
  if definition then definition:delete(); definition=nil end
  if constructor then constructor:delete(); constructor=nil end
  require('hotw/rigCache').cleanFullBody()
  spec,sourceAsset,poseScript,inspectScript,activeCharacter,meshList=nil,nil,nil,nil,nil,nil; previous={}; visibilityKey=nil;poseWorkspace=nil;activeSizeKey,activeSizes=nil,nil
end
local function resizeActor()
  -- The character/materials are unchanged. attach() rebinds existing color
  -- textures after import; detaching here would regenerate them on every size.
  deleteExteriorHead()
  if obj then obj:delete();obj=nil end
  if definition then definition:delete();definition=nil end
  if constructor then constructor:delete();constructor=nil end
  previous={};visibilityKey=nil;poseWorkspace=nil
end
local function create(character)
  if obj then return end
  FS:directoryCreate(root,true)
  require('hotw/rigCache').cleanFullBody()
  serial=serial+1
  local stem=root..'body-'..os.time()..'-'..serial
  local asset=stem..'.dae'; local name='hotwFullBodyConstructor'..suffix..os.time()..'_'..serial
  local factors=spec and(spec.skin and require('hotw/humanoidSkin').factors(spec)or spec.sizeFactors)
  assert(writeFile(asset,rig.shape(character.model,character.nativeReady,factors))~=false,'Could not write full-body shape')
  asset=require('hotw/rigCache').nativeShape(asset)
  local script=[[function hotwApplyDriverPose(%shape,%driver) {
    %ok=true;
    for (%i=0; %i<%driver.getFieldValue("hotwDirtyCount",0); %i++) {
      %ok=%shape.setNodeTransform(%driver.getFieldValue("hotwDirtyBone" @ %i,0),%driver.getFieldValue("hotwDirtyPose" @ %i,0),false) && %ok;
    }
    %driver.setFieldValue("hotwPoseValid",%ok,0);
  }
  function hotwInspectDriverPose(%shape,%driver) {
    %driver.setFieldValue("hotwNativePose",%shape.getNodeTransform(%driver.getFieldValue("hotwInspectBone",0),true),0);
  }
]]..string.format('datablock StaticShapeData(%s) {shapeFile="%s";}; new StaticShape(%s) {dataBlock=%s;position="0 0 -10000";scale="1 1 1";};',definitionName,asset,objectName,definitionName)
  -- Load the binary first: onAdd binds the constructor to the loaded shape.
  -- A matching _native.cs would enter the legacy imposter conversion path.
  script=script..'function '..name..'::onLoad(%this) {%this.setSequenceCyclic("hotw_pose",false);} singleton TSShapeConstructor('..name..') {baseShape="'..asset..'";};'
  assert(writeFile(stem..'_actor.cs',script)~=false)
  local materials=player>0 and jsonReadFile(character.materials)
  local materialName=type(materials)=='table' and next(materials)
  if not materialName or not scenetree.findObject(materialName) then
    loadJsonMaterialsFile(require('hotw/characterStorage').materialFile(character))
  end
  TorqueScriptLua.exec(stem..'_actor.cs')
  require('hotw/characterColors').attach(character,player)
  obj=assert(scenetree.findObject(objectName))
  uploadedBones,uploadedCount={},nil
  definition=assert(scenetree.findObject(definitionName))
  constructor=assert(scenetree.findObject(name),'Missing native pose controller')
  poseScript=stem..'_pose.cs'
  poseCommand='hotwApplyDriverPose('..name..','..objectName..');'
  poseEval=TorqueScript and TorqueScript.eval
  if not poseEval then assert(writeFile(poseScript,poseCommand)~=false)end
  inspectScript=stem..'_inspect.cs'
  assert(writeFile(inspectScript,'hotwInspectDriverPose('..name..','..objectName..');')~=false)
  obj.canSave=false; obj:setHidden(true);hidden=true
  if scenetree.MissionGroup then scenetree.MissionGroup:add(obj.obj) end
  assert(obj:playThread(0,'hotw_pose')==true); obj:setThreadTimeScale(0,0)
  diagnostics.builds=diagnostics.builds+1
  meshList=assert(jsonReadFile(character.meshes)).meshes
  activeCharacter=character.id
end
function M.setCharacter(character)
  if activeCharacter==character.id then return end
  -- Prepare before destroying the actor, so malformed metadata cannot remove
  -- the working driver. A native import failure is rolled back by characters.select.
  local asset=sourceAsset
  local sizes=activeSizes
  local nextSpec=asset and rig.prepare(assert(readFile(asset)),character.feet,sizes,character.id,character.originalSkin) or nil
  if not obj then spec=nextSpec;return end
  M.clear()
  spec,sourceAsset=nextSpec,asset;activeSizes=sizes;activeSizeKey=sizes and sizes.key
  create(character)
end
local function createExteriorHead()
  local name=objectName..'ExteriorHead'
  exteriorHead=assert(createObject('StaticShape'))
  exteriorHead:setField('dataBlock',0,definitionName)
  exteriorHead.canSave=false
  exteriorHead:registerObject(name)
  if scenetree.MissionGroup then scenetree.MissionGroup:add(exteriorHead.obj) end
  exteriorHead:setHidden(true)
  exteriorHead:hideInRenderView(player)
  assert(exteriorHead:playThread(0,'hotw_pose')==true)
  exteriorHead:setThreadTimeScale(0,0)
end

local function visibility(preferences,interior,view)
  local upper=preferences.upperBody;if upper==nil then upper=preferences.body end
  local lower=preferences.lowerBody;if lower==nil then lower=preferences.body end
  local split=type(view)=='string' and view:match('^splitscreen')~=nil
  local showExterior=split and interior and (upper or preferences.head)
  local key=tostring(upper)..tostring(lower)..tostring(preferences.head)..tostring(preferences.hands)..tostring(preferences.arms)..tostring(interior)..tostring(split)
  if key==visibilityKey then return end; visibilityKey=key
  -- StaticShape masks apply to the whole object. Share the posed shape and
  -- display only the pieces removed from the interior in its other views.
  if showExterior and not exteriorHead then createExteriorHead()
  elseif not split and exteriorHead then deleteExteriorHead() end
  for _,mesh in ipairs(meshList) do
    local name=mesh.name; local show,exterior
    if name:find('rig_hotw_gloves_',1,true) then show=preferences.hands
    elseif name:find('rig_hotw_sleeves_',1,true) then show=preferences.arms
    elseif name:find('rig_hotw_head_',1,true) then
      show=preferences.head and not interior;exterior=preferences.head
    elseif name:find('rig_hotw_neck_cover',1,true) then show=upper and interior
    elseif name:find('rig_hotw_neck',1,true) or name:find('rig_hotw_collar_',1,true) then
      show=upper and not interior;exterior=upper
    elseif name:find('rig_hotw_lowerbody',1,true) then show=lower
    else show=upper end
    obj:setMeshHidden(name,not show)
    if exteriorHead then exteriorHead:setMeshHidden(name,not exterior) end
  end
  if exteriorHead then exteriorHead:setHidden(not showExterior);exteriorHeadVisible=showExterior end
end
local poseMatrix,poseColumn
local function transform(a)
  poseMatrix=poseMatrix or MatrixF(true);poseColumn=poseColumn or vec3()
  local matrix=poseMatrix
  for col=1,3 do
    poseColumn.x,poseColumn.y,poseColumn.z=a[col],a[col+4],a[col+8]
    matrix:setColumn(col-1,poseColumn)
  end
  local r=quat(matrix:toQuatF()):toTorqueQuat()
  return string.format('%.9g %.9g %.9g %.9g %.9g %.9g %.9g',a[4],a[8],a[12],r.x,r.y,r.z,math.rad(r.w))
end
local function relativeMatrix(base,inverse,origin)
  local rotation={}
  for i=0,2 do rotation[i+1]=inverse*base:getColumn(i) end
  local delta=inverse*(base:getColumn(3)-origin)
  return {rotation[1].x,rotation[2].x,rotation[3].x,delta.x,
    rotation[1].y,rotation[2].y,rotation[3].y,delta.y,
    rotation[1].z,rotation[2].z,rotation[3].z,delta.z,0,0,0,1}
end
function M.draw(vehicle,data,prop,axis,asset,alignment,phase,edit,dt,dtReal,wheelUp)
  frameTimer=frameTimer or hptimer()
  frameTimer:stopAndReset()
  local character=require('hotw/characters').current()
  if activeCharacter and activeCharacter~=character.id then M.setCharacter(character) end
  local sizes=require('hotw/sizeSettings').current(vehicle,data,require('hotw/wheelSettings').currentKey())
  if sourceAsset~=asset or activeSizeKey~=sizes.key then
    if obj and activeSizeKey~=sizes.key then resizeActor()end
    if spec and sourceAsset==asset then rig.resize(spec,sizes)
    else spec=rig.prepare(assert(readFile(asset)),character.feet,sizes,character.id,character.originalSkin)end
    sourceAsset=asset;poseWorkspace=nil
    activeSizeKey,activeSizes=sizes.key,sizes
    diagnostics.sizes={body=sizes.body,hands=sizes.hands,feet=sizes.feet}
  end
  create(character)
  local frame=require('hotw/animatedActor').getFrame()
  local wheel=prop:getLiveTransformWorld()
  local wheelRotation=require('hotw/wheelFrame').rotation(vehicle,quat(wheel:toQuatF()),axis,wheelUp)
  local base,kind,cabin=seat.update(vehicle,data,wheel:getColumn(3)+vehicle:getPosition(),wheelRotation,alignment)
  if not base then M.hide(); return false end
  local bodyRotation=quat(base:toQuatF()); local origin=base:getColumn(3)
  local inverse=bodyRotation:inversed()
  local relative=MatrixF(true)
  for i=0,2 do local a=vec3(i==0 and 1 or 0,i==1 and 1 or 0,i==2 and 1 or 0); relative:setColumn(i,inverse*(frame.rotation*a)) end
  local delta=inverse*(frame.origin-origin); relative:setColumn(3,delta)
  local rotation={}
  for i=0,2 do local a=relative:getColumn(i); rotation[i+1]=a end
  local wheelM={rotation[1].x,rotation[2].x,rotation[3].x,delta.x,rotation[1].y,rotation[2].y,rotation[3].y,delta.y,rotation[1].z,rotation[2].z,rotation[3].z,delta.z,0,0,0,1}
  local _,positions=require('hotw/animatedActor').getEditorState()
  local feet=pedals.update(vehicle,data,origin,inverse,dt,dtReal)
  -- Rest in the cabin frame; without a clutch, the left boot rests laterally.
  local floor=relativeMatrix(cabin,inverse,origin)
  local restAxes
  for _,side in ipairs({'L','R'}) do
    if not feet[side] then
      local ankle=rig.restFoot(spec,side,floor,feet.hasClutch)
      local calibration=pedals.restCalibration(side)
      if calibration and not restAxes then
        local x,y,z=seat.editorAxes()
        if x then
          x,y,z=inverse*x,inverse*y,inverse*z
          restAxes={x.x,y.x,z.x,x.y,y.y,z.y,x.z,y.z,z.z}
        end
      end
      feet[side]={ankle=pedals.adjustRest(ankle,floor,calibration,restAxes),resting=true}
    end
  end
  local interface=require('hotw/uiSettings').get()
  local animation=interface.animation or {}
  rig.freezeFeet(spec,feet,floor,animation.pedals,require('hotw/pedalSettings').selected()~=nil)
  local interior=cameraPolicy.isDriverInterior(data)
  local view=core_camera.getContextIdForPlayer and core_camera.getContextIdForPlayer(player)
  -- First-person follows the view. External/free cameras attract the gaze.
  -- Use the authored head anchor to avoid feeding its own motion back into
  -- the target; neck movement is only a small arc around this reference.
  local forward=interior and inverse*(core_camera.getQuat(view)*vec3(0,1,0)) or nil
  local camera=not interior and inverse*(core_camera.getPosition(view)-origin) or nil
  local follow=headLook.followEnabled(interior,animation.headMovement,animation.headView)
  local direction=headLook.direction(interior,forward,camera,m.pos(spec.rest[spec.names['motion.head']]))
  local straight=animation.headStraight==true and not (interior and follow)
  local headForward=inverse*vehicle:getDirectionVector()
  local headUp=straight and inverse*vehicle:getDirectionVectorUp() or nil
  direction=headLook.select(direction,headForward,headUp,follow,straight)
  local look=headLook.update(direction,dtReal or dt,vehicle:getID(),headUp and 0 or animation.headTilt)
  look.up=headUp and {headUp.x,headUp.y,headUp.z} or nil
  look.tilt=headUp and math.rad(animation.headTilt or 0) or nil
  handbrake.bind(vehicle,data,frame.origin)
  local handbrakeEditing=leverSettings.handbrake.editing()
  local hornEditing=require('hotw/hornSettings').editing()
  local otherEditing=edit~=nil or require('hotw/pedalSettings').selected()~=nil
  local bodyEditing=otherEditing or leverSettings.editing() or handbrakeEditing
  look.physics=headPhysics.update(vehicle,data,inverse,dt,animation.headPhysics~=false,bodyEditing or hornEditing)
  look.eyeState,look.eyeCamera,look.eyeForward=eyes,camera,interior and forward or nil
  look.eyeFollow,look.eyeDt,look.eyeOwner,look.eyeIdleDt=follow,dtReal or dt,vehicle:getID(),dt
  look.eyeEnabled=animation.eyes~=false
  poseWorkspace=poseWorkspace or rig.workspace()
  shifts.bind(vehicle,data,frame.origin,feet.hasClutch,handbrake.hasLever())
  local horn=require('hotw/hornAnimation').step(vehicle,data,dt,bodyEditing,animation.horn,origin,inverse)
  local shift=shifts.step(dt,edit~=nil or hornEditing or handbrakeEditing,animation.shifting,animation.relaxed,horn.active)
  shift.handbrake=handbrake.step(vehicle,dt,otherEditing or leverSettings.editing() or hornEditing,animation.handbrake,origin,inverse,cabin,interface.debug.enabled)
  shift.horn=horn
  if horn.active then
    local right=shift.R
    for k in pairs(right)do right[k]=nil end
    right.time=0
  end
  require('hotw/paddleProps').update(vehicle,data,shift,prop,axis)
  shifts.updateTarget(vehicle,origin,inverse,cabin)
  local idle=idleAnimation.step(dt,vehicle:getID(),bodyEditing or hornEditing)
  local wheelSettings=require('hotw/wheelSettings')
  local calibration=edit or(wheelSettings.currentPoseConfig and wheelSettings.currentPoseConfig())
  local left=picker.wheelPoint(vehicle,data,'L',player)
  local right=picker.wheelPoint(vehicle,data,'R',player)
  local wheelTargets
  if left or right then
    local function reference(point)
      local value=point and inverse*(point-origin)
      return value and m.matrix(m.rot(wheelM),{value.x,value.y,value.z}) or wheelM
    end
    wheelTargets={L=reference(left),R=reference(right)}
  end
  local locals,pose=rig.pose(spec,phase,wheelM,calibration,positions,frame.steeringAngle,alignment and alignment.elbowWidth,feet,look,poseWorkspace,shift,animation,idle,interface.general.limitLimbStretch,alignment,wheelTargets,spec.skin~=nil)
  local renderNodes=spec.nodes
  if spec.skin then locals=require('hotw/humanoidSkin').pose(spec,pose);renderNodes=spec.skin.nodes end
  local changed=false
  local dirty=0
  for i,b in ipairs(renderNodes) do
    local value=locals[i]
    local different=not previous[i]
    if not different then for n=1,12 do if math.abs(previous[i][n]-value[n])>1e-7 then different=true; break end end end
    if different then
      -- TransformF isn't bound to Lua in 0.39. Pass scalar pose fields to a
      -- native function, which sets this private shape's bone transforms.
      if uploadedBones[dirty]~=b.id then
        local field=dirtyBoneFields[dirty] or 'hotwDirtyBone'..dirty
        dirtyBoneFields[dirty]=field
        obj:setField(field,0,b.id);uploadedBones[dirty]=b.id
      end
      local field=dirtyPoseFields[dirty] or 'hotwDirtyPose'..dirty
      dirtyPoseFields[dirty]=field
      obj:setField(field,0,transform(value));dirty=dirty+1
      -- The calculation reuses its arrays; retain the last uploaded values
      -- separately so small movements still accumulate past the threshold.
      previous[i]=previous[i] or {};for n=1,12 do previous[i][n]=value[n] end
      changed=true; diagnostics.nodeWrites=diagnostics.nodeWrites+1
    end
  end
  if changed then
    if uploadedCount~=dirty then
      obj:setField('hotwDirtyCount',0,tostring(dirty));uploadedCount=dirty
    end
    if poseEval then poseEval(poseCommand)else TorqueScriptLua.exec(poseScript)end
    assert(obj:getField('hotwPoseValid',0)=='1','Native full-body pose rejected')
    tick=1-tick; obj:setThreadPosition(0,tick==0 and .25 or .75); diagnostics.poseUpdates=diagnostics.poseUpdates+1
  end
  obj:setTransform(base); obj:setPosition(origin)
  local preferences=interface.visibility
  diagnostics.interior=interior
  diagnostics.headYaw=math.deg(look.yaw);diagnostics.headPitch=math.deg(look.pitch)
  visibility(preferences,interior,view)
  if exteriorHeadVisible then
    exteriorHead:setThreadPosition(0,tick==0 and .25 or .75)
    exteriorHead:setTransform(base)
    exteriorHead:setPosition(origin)
  end
  local visible=preferences.upperBody or preferences.lowerBody or preferences.hands or preferences.arms or (preferences.head and not interior)
  -- Hiding the head in first person must not change who controls the cameras.
  if cameraPolicy.hasVisibleCharacterParts(preferences) then
    cameraPolicy.updatePresence(vehicle,data)
  else
    cameraPolicy.restorePresence()
  end
  if hidden~=not visible then obj:setHidden(not visible);hidden=not visible end
  bodyFrame=bodyFrame or {};bodyFrame.origin=origin;bodyFrame.rotation=bodyRotation;bodyFrame.vehicleId=vehicle:getID()
  local cabinRotation=quat(cabin:toQuatF())
  bodyFrame.calibrationOffset=cabinRotation*vec3(alignment and alignment.position or zeroPosition)
  local headCameraPosition
  if visible and interior and animation.cameraAtHead==true then
    local motionHead=pose[spec.names['motion.head']]
    local renderedHead=spec.skin and spec.skin.out[spec.skin.names.head] or motionHead
    local offset=m.apply(m.rot(motionHead),m.scale(headCameraPoint,spec.sizes.body))
    headCameraPosition=origin+bodyRotation*vec3(m.add(m.pos(renderedHead),offset))
  end
  cameraPolicy.updateHeadCamera(vehicle,view,headCameraPosition)
  currentPose=pose;debugPose=nil;detailsReady=false
  detailContext=detailContext or {};detailContext.base=base;detailContext.delta=delta;detailContext.feet=feet
  diagnostics.phase=phase; diagnostics.anchor=kind; diagnostics.drawing=visible; diagnostics.editing=edit~=nil; diagnostics.actorCount=1;diagnostics.character=character.id
  diagnostics.rig=spec.skin and 'hotw-humanoid-v4' or 'hotw-motion-original-skin';diagnostics.renderBones=#renderNodes
  diagnostics.frameCostMs=frameTimer:stop(); diagnostics.dirtyBones=dirty
  return true
end
local function details()
  if detailsReady or not detailContext then return end
  local base,delta,feet=detailContext.base,detailContext.delta,detailContext.feet
  local origin,bodyRotation,pose=bodyFrame.origin,bodyFrame.rotation,currentPose
  diagnostics.bodyOrigin={origin.x,origin.y,origin.z}; diagnostics.bodyAxes={}
  for i=0,2 do local a=base:getColumn(i); diagnostics.bodyAxes[i+1]={a.x,a.y,a.z} end
  diagnostics.shoulders={}; diagnostics.hands={}
  for _,side in ipairs({'L','R'}) do
    local s=origin+bodyRotation*vec3(m.pos(pose[spec.names['motion.upper_arm.'..side]]))
    local w=origin+bodyRotation*vec3(m.pos(pose[spec.names['motion.hand.'..side]]))
    diagnostics.shoulders[side]={target={s.x,s.y,s.z},delta={delta.x,delta.y,delta.z}}
    diagnostics.hands[side]={wrist={w.x,w.y,w.z}}
  end
  diagnostics.wheelDelta={delta.x,delta.y,delta.z}
  diagnostics.feet={}; diagnostics.pedals={}
  for _,side in ipairs({'L','R'}) do
    local ankle=pose[spec.legs[side].ankle]
    local contact=m.add(m.pos(ankle),m.apply(m.rot(ankle),spec.feet[side].position))
    diagnostics.feet[side]={contact=contact,target=feet[side].position,
      calfLength=feet[side].calfLength,originalCalfLength=feet[side].originalCalfLength,
      reachLimited=feet[side].reachLimited,reachError=feet[side].reachError,
      hip=m.pos(spec.rest[spec.legs[side].hip]),knee=m.pos(pose[spec.legs[side].knee]),kneeBase=m.pos(spec.rest[spec.legs[side].knee]),
      kneeRiseLimit=feet[side].kneeRiseLimit,kneeDepthLimit=feet[side].kneeDepthLimit,kneeLateralLimit=feet[side].kneeLateralLimit,
      kneeExtension=feet[side].kneeExtension,
      mesh=feet[side].mesh,resting=feet[side].resting==true,transfer=feet[side].transfer}
  end
  for signal,pad in pairs(feet.pads) do diagnostics.pedals[signal]={mesh=pad.mesh,value=pad.value,position=pad.position,normal=pad.normal,forward=pad.forward} end
  diagnostics.horn=require('hotw/hornAnimation').diagnostics()
  diagnostics.handbrake=handbrake.diagnostics()
  diagnostics.idle=idleAnimation.diagnostics()
  diagnostics.headPhysics=headPhysics.diagnostics()
  diagnostics.eyes=eyes.diagnostics()
  diagnostics.reachLimits=require('hotw/reachLimits').diagnostics(spec)
  detailsReady=true
end
function M.getDebugSkeleton()
  if currentPose and not debugPose then
    details();debugPose={bones={},feet=diagnostics.feet}
    local nodes,names,poses=spec.nodes,spec.names,currentPose
    if spec.skin then nodes,names,poses=spec.skin.nodes,spec.skin.names,spec.skin.out end
    for i,b in ipairs(nodes)do
      local name=b.name:gsub('^motion%.','')
      debugPose.bones[i]={name=name,parent=b.parent,position=m.pos(poses[i]),side=name:match('%.([LR])$'),major=name:match('^upper_arm%.')or name:match('^forearm%.')or name:match('^hand%.')or name:match('^thigh%.')or name:match('^shin%.')or name:match('^foot%.')}
    end
    for _,side in ipairs({'L','R'})do
      local function p(name)return m.pos(poses[names[(spec.skin and '' or 'motion.')..name..'.'..side]])end
      debugPose[side]={shoulder=p('upper_arm'),elbow=p('forearm'),wrist=p('hand'),target=p('hand'),correction={0,0,0}}
    end
  end
  return debugPose,bodyFrame
end
-- Read-only frame for optional capture tools; no skeleton/debug allocation.
function M.getPresentationFrame()return bodyFrame end
local function nativeBone(name)
  if obj and currentPose then
    local nodes,names,poses=spec.nodes,spec.names,currentPose
    if spec.skin then nodes,names,poses=spec.skin.nodes,spec.skin.names,spec.skin.out
    else name='motion.'..name end
    local index=assert(names[name],'Unknown character bone')
    local id,pose=nodes[index].id,poses[index]
    obj:setField('hotwInspectBone',0,id)
    TorqueScriptLua.exec(inspectScript)
    return obj:getField('hotwNativePose',0),pose
  end
end
function M.getNativeBone(name)return nativeBone(name)end
function M.getNativeHand(side) return nativeBone('hand.'..side) end
function M.getNativeEye(side) return nativeBone('eye.'..side)end
function M.getNativeHead() return nativeBone('head') end
function M.getNativeElbow(side) return nativeBone('forearm.'..side) end
function M.getNativeFoot(side) return nativeBone('foot.'..side) end
function M.getNativeKnee(side) return nativeBone('shin.'..side) end
function M.getNativeCalfEndpoint(side)
  return nativeBone((spec and spec.originalSkin and 'calf_endpoint.' or 'shin_endpoint.')..side)
end
function M.diagnostics() details();return diagnostics end
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
