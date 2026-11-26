-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- One native skinned model and engine animation thread; never uploads vertices.
local function newInstance(require,player)
local M={}
local actor,definition,constructor
local config,lastClip,hidden,editorConfig,editorPositions
local previewPosition,frame
local asset='/hotw/motion/driver.dae'
local counters={creates=0,poseUpdates=0,visibilityChanges=0}
local partVisibility={hands=true,arms=true}
local meshVisibilitySupported=true
local function applyPartVisibility()
  if not actor then return end
  local meshes={hands={'rig_hotw_ac_gloves0'},arms={'rig_hotw_ac_sleeves0'}}
  for part,names in pairs(meshes) do for _,name in ipairs(names) do
    local ok=pcall(function() actor:setMeshHidden(name,partVisibility[part]~=true) end)
    meshVisibilitySupported=meshVisibilitySupported and ok
  end end
end
function M.clear()
  if actor then actor:delete(); actor=nil end
  if definition then definition:delete(); definition=nil end
  if constructor then constructor:delete(); constructor=nil end
  lastClip,hidden,editorConfig,editorPositions=nil,nil,nil,nil
end
local function setHidden(value)
  if actor and hidden~=value then
    actor:setHidden(value); hidden=value
    counters.visibilityChanges=counters.visibilityChanges+1
  end
end
function M.hide() setHidden(true) end
function M.isDrawing() return actor~=nil and hidden~=true end
function M.setPreview(value) previewPosition=value end
function M.getFrame() return frame end
function M.getEditorState() return editorConfig,editorPositions end
function M.hasEditor() return editorConfig~=nil end
function M.setPartVisibility(hands,arms)
  local changed=partVisibility.hands~=(hands==true) or partVisibility.arms~=(arms==true)
  if not changed then return end
  partVisibility={hands=hands==true,arms=arms==true}
  if changed then counters.visibilityChanges=counters.visibilityChanges+1 end
  applyPartVisibility()
end
function M.diagnostics()
  local origin=frame and frame.origin
  local positions={}
  for slot,value in pairs(editorPositions or {}) do positions[slot]=value end
  return {asset=asset,creates=counters.creates,poseUpdates=counters.poseUpdates,
    visibilityChanges=counters.visibilityChanges,hidden=hidden,clipPosition=lastClip,
    meshUploads=0,actorAlive=actor~=nil,partVisibility={hands=partVisibility.hands,arms=partVisibility.arms},
    editorActive=editorConfig~=nil,
    editorSide=editorConfig and editorConfig.side or nil,
    editorField=editorConfig and editorConfig.field or nil,
    editorPositions=positions,
    steeringAngle=frame and frame.steeringAngle or nil,
    meshVisibilitySupported=meshVisibilitySupported,
    frameOrigin=origin and {origin.x,origin.y,origin.z} or nil}
end
function M.create()
  if actor then return actor end
  local ok,result=pcall(function()
    if asset=='/hotw/motion/driver.dae' then
      TorqueScriptLua.exec('/hotw/motion/actor.cs')
    else
      assert(require('hotw/rigCache').owned(asset),'Unexpected rig path')
      local shape=require('hotw/rigCache').nativeShape(asset)
      local declaration=''
      if editorConfig then
        local objectName='hotwRigConstructor'..asset:gsub('%W','_')
        declaration='function '..objectName..'::onLoad(%this) {'
        local steering=editorConfig.steering
        declaration=declaration..'%this.setSequenceCyclic("'..steering.name..'",false);'
        for slot,clip in ipairs(editorConfig.clips) do
          -- Blend against the exact neutral frame of the steering sequence.
          -- Using a frame from the sliced edit clip is interpreted against the
          -- source timeline by Torque and leaves the active hand visually stale.
          -- Distinct priorities also make the non-commutative X/Y/Z blend order
          -- deterministic (higher priority is applied first by TSThread).
          local priority=40-slot
          declaration=declaration..'%this.setSequenceBlend("'..clip.name..'",true,"'..steering.name..'",'..steering.neutral..');%this.setSequenceCyclic("'..clip.name..'",false);%this.setSequencePriority("'..clip.name..'",'..priority..');'
        end
        declaration=declaration..'} singleton TSShapeConstructor('..objectName..') { baseShape="'..shape..'"; }; '
        editorConfig.constructorName=objectName
      end
      -- Load the binary before registering its constructor, so onAdd applies
      -- the edits to the loaded shape without a legacy imposter .cs sidecar.
      declaration='datablock StaticShapeData(hotwRigDefinition) { shapeFile="'..shape..'"; }; new StaticShape(hotwRigActor) { dataBlock=hotwRigDefinition; position="0 0 -10000"; scale="1 1 1"; };'..declaration
      local script=asset:gsub('%.dae$','_actor.cs')
      assert(writeFile(script,declaration)~=false and readFile(script)==declaration,'Failed to save actor declaration')
      TorqueScriptLua.exec(script)
    end
    definition=scenetree.findObject('hotwRigDefinition')
    actor=scenetree.findObject('hotwRigActor')
    if editorConfig then
      constructor=scenetree.findObject(editorConfig.constructorName)
    end
    assert(actor and definition,'Native actor declaration failed')
    actor.canSave=false
    counters.creates=counters.creates+1
    setHidden(true)
    applyPartVisibility()
    if scenetree.MissionGroup then scenetree.MissionGroup:add(actor.obj) end
    local played=actor:playThread(0,'hotw_steer')
    assert(played==true,'Native actor did not accept hotw_steer: '..tostring(played))
    actor:setThreadTimeScale(0,0)
    actor:setThreadPosition(0,49/99)
    lastClip=49/99
    if editorConfig then
      editorPositions={}
      for slot,clip in ipairs(editorConfig.clips) do
        local accepted=actor:playThread(slot,clip.name)
        assert(accepted==true,'Native actor did not accept '..clip.name..': '..tostring(accepted))
        actor:setThreadTimeScale(slot,0)
        -- A freshly started non-cyclic thread begins at its first sample. For
        -- the editor clips that sample is the maximum negative adjustment,
        -- not the saved pose. Start every additive axis at its zero-delta
        -- sample before the actor can be drawn.
        local zero=(-clip.min)/(clip.max-clip.min)
        zero=math.max(0.00001,math.min(0.99999,zero))
        actor:setThreadPosition(slot,zero)
        editorPositions[slot]=zero
      end
    end
    config=jsonReadFile('/hotw/motion/steering.json')
    assert(config and config.degrees_per_frame,'Missing clip calibration')
    return actor
  end)
  if not ok then M.clear(); error(result) end
  return result
end
function M.setAsset(path,edit)
  if M.fullBodyActive and not edit and actor then M.clear() end
  if path==asset and editorConfig==edit then return end
  local previous=asset
  M.clear(); asset=path; editorConfig=edit
  if edit and M.fullBodyActive then
    editorPositions={}
    for slot,clip in ipairs(edit.clips) do editorPositions[slot]=-clip.min/(clip.max-clip.min) end
  end
  local ok,err=true,nil
  if not M.fullBodyActive then ok,err=pcall(M.create) end
  if not ok then M.clear(); asset=previous; error(err) end
  require('hotw/rigCache').clean(asset)
end
function M.setEditorValues(values)
  assert(editorConfig and values,'Editor actor is not active')
  if editorConfig.live then
    editorConfig.values=values;editorConfig.revision=editorConfig.revision+1
    return
  end
  local obj=not M.fullBodyActive and M.create() or nil
  local positions=require('hotw/clipIK').editorPositions(editorConfig,values,frame and frame.steeringAngle or 0)
  for slot,clip in ipairs(editorConfig.clips) do
    local position=positions[slot]
    if not editorPositions[slot] or math.abs(editorPositions[slot]-position)>0.000001 then
      if obj then obj:setThreadPosition(slot,position) end
      editorPositions[slot]=position
      counters.poseUpdates=counters.poseUpdates+1
    end
  end
end
function M.draw(vehicle,prop,wheelRotation,profile,visible,steering,alignment,spinAxis,reference)
  if not visible then M.hide(); return end
  local obj
  if not M.fullBodyActive then obj=M.create() end
  config=config or jsonReadFile('/hotw/motion/steering.json')
  local preferences=require('hotw/uiSettings').get()
  M.setPartVisibility(preferences.visibility.hands,preferences.visibility.arms)
  -- Read the native node-bound reference, then set the dynamic actor transform.
  local matrix=prop:getLiveTransformWorld()
  local neutralRotation=quat(matrix:toQuatF())
  if reference and spinAxis and not reference.hotwWheelUpLocal and matrix:getColumn(3):squaredLength()>.0001 then
    local up=neutralRotation:inversed()*vehicle:getDirectionVectorUp()
    reference.hotwWheelUpLocal={up.x,up.y,up.z}
  end
  local baseRotation=require('hotw/wheelFrame').rotation(vehicle,neutralRotation,spinAxis,reference and reference.hotwWheelUpLocal)
  -- Use the same unsteered origin, but a canonical frame for every car/wheel.
  if spinAxis then
    local origin=matrix:getColumn(3)
    matrix=MatrixF(true)
    matrix:setColumn(0,baseRotation*vec3(1,0,0))
    matrix:setColumn(1,baseRotation*vec3(0,1,0))
    matrix:setColumn(2,baseRotation*vec3(0,0,1))
    matrix:setColumn(3,origin)
  end
  -- Full-body placement belongs to seatAnchor. Hands and their editor remain
  -- in the live wheel frame; the arm IK bridges the separately positioned body.
  matrix:setColumn(3,matrix:getColumn(3)+vehicle:getPosition())
  if not M.fullBodyActive then
    alignment=type(alignment)=='table' and alignment or {}
    local position=type(alignment.position)=='table' and alignment.position or {0,0,0}
    matrix:setColumn(3,matrix:getColumn(3)+baseRotation*vec3(position[1] or 0,position[2] or 0,position[3] or 0))
    local rotation=type(alignment.rotation)=='table' and alignment.rotation or {0,0,0}
    if math.abs(rotation[1] or 0)+math.abs(rotation[2] or 0)+math.abs(rotation[3] or 0)>1e-8 then
      local offset=MatrixF(true)
      offset:setFromEuler(vec3(math.rad(rotation[1] or 0),math.rad(rotation[2] or 0),math.rad(rotation[3] or 0)))
      local origin=matrix:getColumn(3)
      matrix=matrix:mul(offset)
      matrix:setColumn(3,origin)
    end
  end
  frame={origin=matrix:getColumn(3),rotation=quat(matrix:toQuatF())}
  if obj then obj:setTransform(matrix) end
  -- Commit the render position after the spatial transform in this render phase.
  if obj then obj:setPosition(matrix:getColumn(3)) end
  assert(steering and type(steering.value)=='number','Missing steering angle')
  -- Native prop data is absolute steering degrees; no wrapped-angle integration.
  local angle=steering.value
  if preferences.animation and preferences.animation.steering==false and not editorConfig then angle=0 end
  frame.steeringAngle=angle
  -- Each directional half of the clip spans one complete wheel revolution.
  local fraction=(math.abs(angle)%360)/360
  if angle<0 then fraction=-fraction end
  local neutral=(config.neutral_frame-1)/(config.frame_count-1)
  local position=neutral+fraction*(fraction>=0 and (1-neutral) or neutral)
  if previewPosition then position=previewPosition end
  -- Do not enter the terminal sequence state when scrubbing a non-cyclic clip.
  position=math.max(0.00001,math.min(0.99999,position))
  if not lastClip or math.abs(position-lastClip)>0.000001 then
    if obj then obj:setThreadPosition(0,position) end
    lastClip=position
    counters.poseUpdates=counters.poseUpdates+1
  end
  setHidden(M.fullBodyActive==true or (not preferences.visibility.hands and not preferences.visibility.arms))
  return position,angle
end
function M.probe()
  local result={asset='/hotw/motion/driver.dae',backend='StaticShape'}
  local ok,err=pcall(function()
    local obj=M.create()
    result.sequenceAccepted=true
    result.lookups={}
    for _,name in ipairs({'setNodeTransform','setBoneTransform','setThreadPosition','mountObject'}) do
      result.lookups[name]=type(obj[name])
    end
    obj:setThreadPosition(0,0); obj:setThreadPosition(0,1); obj:setThreadPosition(0,49/99)
  end)
  result.success=ok; if not ok then result.error=tostring(err) end
  M.clear()
  jsonWriteFile('/settings/hotw_actor_probe.json',result,true)
  return result
end
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
