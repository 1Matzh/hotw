-- One native skinned model and engine animation thread; never uploads vertices.
local M={}
local actor,definition
local config,lastClip,hidden
local asset='/hotw/rigged/driver.dae'
local counters={creates=0,poseUpdates=0,visibilityChanges=0}
function M.clear()
  if actor then actor:delete(); actor=nil end
  if definition then definition:delete(); definition=nil end
  lastClip,hidden=nil,nil
end
local function setHidden(value)
  if actor and hidden~=value then
    actor:setHidden(value); hidden=value
    counters.visibilityChanges=counters.visibilityChanges+1
  end
end
function M.hide() setHidden(true) end
function M.diagnostics()
  return {creates=counters.creates,poseUpdates=counters.poseUpdates,
    visibilityChanges=counters.visibilityChanges,hidden=hidden,clipPosition=lastClip,
    meshUploads=0,actorAlive=actor~=nil}
end
function M.create()
  if actor then return actor end
  local ok,result=pcall(function()
    loadJsonMaterialsFile('/hotw/main.materials.json')
    if asset=='/hotw/rigged/driver.dae' then
      TorqueScriptLua.exec('/hotw/rigged/actor.cs')
    else
      assert(asset:match('^/settings/hotw/rig%-cache/driver%-%d+%-%d+%.dae$'),'Unexpected rig path')
      local declaration='datablock StaticShapeData(hotwRigDefinition) { shapeFile="'..asset..'"; }; new StaticShape(hotwRigActor) { dataBlock=hotwRigDefinition; position="0 0 -10000"; scale="1 1 1"; };'
      -- A matching DAE basename is an importer sidecar and would recurse.
      local script=asset:gsub('%.dae$','_actor.cs')
      assert(writeFile(script,declaration)~=false and readFile(script)==declaration,'Failed to save actor declaration')
      TorqueScriptLua.exec(script)
    end
    definition=scenetree.findObject('hotwRigDefinition')
    actor=scenetree.findObject('hotwRigActor')
    assert(actor and definition,'Native actor declaration failed')
    actor.canSave=false
    counters.creates=counters.creates+1
    setHidden(true)
    if scenetree.MissionGroup then scenetree.MissionGroup:add(actor.obj) end
    local played=actor:playThread(0,'hotw_steer')
    assert(played==true,'Native actor did not accept hotw_steer: '..tostring(played))
    actor:setThreadTimeScale(0,0)
    actor:setThreadPosition(0,49/99)
    lastClip=49/99
    config=jsonReadFile('/hotw/rigged/steering.json')
    assert(config and config.degrees_per_frame,'Missing clip calibration')
    return actor
  end)
  if not ok then M.clear(); error(result) end
  return result
end
function M.setAsset(path)
  if path==asset then return end
  local previous=asset
  M.clear(); asset=path
  local ok,err=pcall(M.create)
  if not ok then M.clear(); asset=previous; error(err) end
end
function M.draw(vehicle,prop,wheelRotation,profile,visible,steering)
  if not visible then M.hide(); return end
  local obj=M.create()
  -- Read the native node-bound reference, then set the dynamic actor transform.
  local matrix=prop:getLiveTransformWorld()
  matrix:setColumn(3,matrix:getColumn(3)+vehicle:getPosition())
  obj:setTransform(matrix)
  -- Commit the render position after the spatial transform in this render phase.
  obj:setPosition(matrix:getColumn(3))
  assert(steering and type(steering.value)=='number','Missing steering angle')
  -- Native prop data is absolute steering degrees; no wrapped-angle integration.
  local angle=steering.value
  -- Each directional half of the clip spans one complete wheel revolution.
  local fraction=(math.abs(angle)%360)/360
  if angle<0 then fraction=-fraction end
  local neutral=(config.neutral_frame-1)/(config.frame_count-1)
  local position=neutral+fraction*(fraction>=0 and (1-neutral) or neutral)
  -- Do not enter the terminal sequence state when scrubbing a non-cyclic clip.
  position=math.max(0.00001,math.min(0.99999,position))
  if not lastClip or math.abs(position-lastClip)>0.000001 then
    obj:setThreadPosition(0,position)
    lastClip=position
    counters.poseUpdates=counters.poseUpdates+1
  end
  setHidden(false)
  return position,angle
end
function M.probe()
  local result={asset='/hotw/rigged/driver.dae',backend='StaticShape'}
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
