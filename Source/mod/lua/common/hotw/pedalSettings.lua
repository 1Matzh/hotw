-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Small live pose offsets: no animation/mesh rebuilds while editing feet.
local function newInstance(require,player)
local M={}
local path='/settings/hotw/feet.json'
local files=require('hotw/calibrationFiles')
local picker=require('hotw/targetPicker')
local document,defaults,editor,serial=nil,nil,nil,0
local cache={}
local signals={'throttle','brake','clutch'}
local function zero() return {position={0,0,0},rotation={0,0,0}} end
local function load()
  local saved=files.get('feet')
  if document==saved then return end
  document=saved;cache={}
  if type(document)~='table' then document={} end
  if type(document.poses)~='table' then document.poses={} end
  if not defaults then
    local bundled=jsonReadFile('/hotw/feetDefaults.json')
    defaults=type(bundled)=='table' and type(bundled.calibrations)=='table' and bundled.calibrations or {}
  end
end
local function defaultPose(key)
  local shared=key:match('::([^:]+::[^:]+)$')
  return defaults[key] or shared and defaults[shared]
end
local function savedPose(key)
  -- Canonical keys are mesh::signal. Accept a vehicle-qualified caller too;
  -- calibrationFiles migrates older documents without changing pose values.
  local shared=key:match('::([^:]+::[^:]+)$')
  return document.poses[key] or shared and document.poses[shared]
end
local function configuredPose(key) return savedPose(key) or defaultPose(key) end
local function validate(value)
  assert(type(value)=='table','Invalid foot settings.')
  local clean=zero()
  for _,field in ipairs({'position','rotation'}) do
    assert(type(value[field])=='table','Missing foot adjustment.')
    for axis=1,3 do
      local n=tonumber(value[field][axis]);local limit=field=='position' and .5 or 180
      assert(n and n==n and math.abs(n)<=limit,'Foot adjustment is out of range.')
      clean[field][axis]=tonumber(string.format(field=='position' and '%.5f' or '%.2f',n))
    end
  end
  return clean
end
function M.keyFor(data,mesh,signal)
  return mesh..'::'..signal
end
function M.signature(vehicle,props)
  local parts={tostring(vehicle:getID())}
  for _,signal in ipairs(signals) do
    local p=props[signal];parts[#parts+1]=p and (p.key..':'..tostring(p.pid)) or '-'
  end
  return table.concat(parts,'|')
end
local function release()
  if editor then picker.finish(player,'throttle',editor.id);editor=nil end
end
function M.checkOwner(key)
  if editor and editor.key~=key then release() end
end
function M.calibration(key,previewSignal)
  load()
  if editor then
    if previewSignal and editor.values[previewSignal] then return editor.values[previewSignal] end
    for signal,p in pairs(editor.props) do
      if p.key==key then
        local value=editor.values[signal]
        return {position=value.position,rotation=value.rotation,contact=editor.contacts[signal]}
      end
    end
  end
  local value=configuredPose(key)
  if cache[key]~=nil then return cache[key] or nil end
  if type(value)~='table' then return end
  local ok,clean=pcall(validate,value)
  if ok then clean.contact=value.contact;cache[key]=clean;return clean end
  cache[key]=false
end
function M.selected() return editor and editor.selected end
local function resolve()
  if gameplay_walk and gameplay_walk.isWalking(player) then return nil,'Enter a vehicle to adjust your feet.' end
  local vehicle=be:getPlayerVehicle(player)
  if not vehicle then return nil,'Enter a vehicle to adjust your feet.' end
  local bundle=core_vehicle_manager.getVehicleData(vehicle:getID())
  if not bundle or not bundle.vdata then return nil,'Waiting for vehicle pedals.' end
  local props=require('hotw/pedalTargets').editorProps(vehicle,bundle.vdata)
  if not next(props) then return nil,'No animated pedals found in this vehicle.' end
  local key=M.signature(vehicle,props);M.checkOwner(key)
  return {key=key,props=props}
end
function M.state()
  load();local context,reason=resolve()
  if not context then release();return {success=true,available=false,message=reason} end
  local values,pedals={},{}
  local configured,included=false,false
  local labels={throttle='Accelerator',brake='Brake',clutch='Clutch'}
  for _,signal in ipairs(signals) do
    local p=context.props[signal]
    if p then
      local saved=savedPose(p.key);local bundled=defaultPose(p.key)
      local pose=saved or bundled;local ok,value=pcall(validate,pose)
      configured=configured or saved~=nil and ok
      included=included or bundled~=nil and ok
      values[signal]=editor and deepcopy(editor.values[signal]) or ok and value or zero()
      local contact=editor and editor.contacts[signal] or ok and pose.contact or p.poseContact or p.contact or p.fallback
      pedals[#pedals+1]={value=signal,label=p.resting and 'Resting position'or labels[signal],resting=p.resting==true,mesh=p.mesh,hasCalibration=ok,automatic=p.automatic,
        editorBasis=require('hotw/pedalTargets').editorBasis(editor and editor.props[signal] or p,contact)}
    end
  end
  return {success=true,available=true,key=context.key,values=values,pedals=pedals,hasSavedConfiguration=configured,hasDefaultConfiguration=included,session=editor and editor.id,selected=editor and editor.selected}
end
local function active(id)
  local context=resolve()
  return editor and editor.id==id and context and context.key==editor.key
end
function M.openEditor()
  release() -- a new menu lease always starts from saved settings
  local state=M.state();if not state.available then return state end
  local context=assert(resolve())
  serial=serial+1
  local contacts={}
  for signal,p in pairs(context.props) do
    -- Freeze the starting contact for this session and its saved calibration.
    -- Late automatic discovery must not move a manually placed foot.
    local saved=M.calibration(p.key)
    contacts[signal]=deepcopy(saved and saved.contact or p.poseContact or p.contact or p.fallback)
  end
  editor={id=serial,key=context.key,props=context.props,contacts=contacts,
    values=deepcopy(state.values),selected=context.props.clutch and 'clutch' or state.pedals[1].value,changed={}}
  return M.state()
end
function M.previewEditor(id,values,selected)
  if not active(id) then return {success=false,message='This foot editor is no longer active.'} end
  local ok,result=pcall(function()
    assert(selected=='throttle' or selected=='brake' or selected=='clutch','Invalid pedal.')
    local clean={}
    for signal in pairs(editor.props) do clean[signal]=validate(values[signal]) end
    for signal,value in pairs(clean) do
      local old=editor.values[signal]
      for _,field in ipairs({'position','rotation'}) do for axis=1,3 do
        if old[field][axis]~=value[field][axis] then editor.changed[signal]=true end
      end end
    end
    editor.values,editor.selected=clean,selected
    return M.state()
  end)
  return ok and result or {success=false,message=tostring(result)}
end
function M.resetEditor(id,selected)
  if not active(id) or not editor.props[selected] then return {success=false,message='This foot editor is no longer active.'} end
  local p=editor.props[selected]
  local bundled=defaultPose(p.key);local ok,value=pcall(validate,bundled)
  editor.values[selected]=ok and value or zero()
  editor.contacts[selected]=deepcopy(ok and bundled.contact or p.poseContact or p.contact or p.fallback)
  editor.changed[selected]=true;editor.selected=selected
  return M.state()
end
function M.closeEditor(id,save)
  if not editor or editor.id~=id then return {success=true} end
  if not save then release();return M.state() end
  if not active(id) then return {success=false,message='Vehicle pedals changed. Reopen the foot editor.'} end
  local ok,result=pcall(function()
    -- Merge with the current file: preserve legacy surface overrides and
    -- calibrations belonging to other cars, as well as unrelated metadata.
    local original=FS:fileExists(path) and readFile(path) or nil
    local nextDocument=deepcopy(files.get('feet',true))
    assert(type(nextDocument)=='table','Could not read your pedal settings.')
    if type(nextDocument.poses)~='table' then nextDocument.poses={} end
    local chosen=picker.apply(nextDocument,player,'throttle',id) or {}
    local changed={}
    for signal,p in pairs(editor.props) do
      if editor.changed[signal] or chosen[signal] then
        local key=chosen[signal] and M.keyFor(nil,chosen[signal],signal) or p.key
        local value=validate(editor.values[signal])
        if key==p.key then value.contact=deepcopy(editor.contacts[signal]) end
        nextDocument.poses[key]=value
        changed[key]=value
      end
    end
    FS:directoryCreate('/settings/hotw',true)
    local written,err=pcall(function()
      files.save('feet',nextDocument)
      local verify=assert(jsonReadFile(path),'Could not verify saved foot settings.')
      for key,expected in pairs(changed) do
        local value=validate(verify.poses and verify.poses[key])
        for _,field in ipairs({'position','rotation'}) do for axis=1,3 do
          assert(math.abs(value[field][axis]-expected[field][axis])<1e-6,'Could not verify saved foot settings.')
        end end
        if expected.contact then
          local contact=verify.poses[key].contact
          for _,field in ipairs({'position','normal','forward'}) do for axis=1,3 do
            assert(contact and contact[field] and type(contact[field][axis])=='number' and math.abs(contact[field][axis]-expected.contact[field][axis])<1e-6,'Could not verify the pedal contact.')
          end end
        end
      end
      document=verify;cache={}
    end)
    if not written then
      if original then writeFile(path,original) else FS:removeFile(path) end
      error(err)
    end
    release()
    return M.state()
  end)
  return ok and result or {success=false,message=tostring(result)}
end
M.clearSession=release
function M.clear() release();document,defaults=nil,nil;cache={};files.clear() end
M.validate=validate
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
