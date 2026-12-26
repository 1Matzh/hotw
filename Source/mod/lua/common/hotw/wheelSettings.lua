-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local function newInstance(require,player)
local M={}
local files=require('hotw/calibrationFiles')
local saved,defaults,applied,activeKey,activeAsset
local handsDocument,appliedHands,appliedBody
local bodyDefaults,activeVehicleKey,activeVehicleId
local report,poseConfig
local drag
local editor,editorSerial,previewOnly=nil,0,false
function M.keyFor(p) return tostring(p.hotwPaddleSource or p.originalMesh or p.mesh) end
local function zero()
  return {
    L={position={0,0,0},rotation={0,0,0},closure=0},
    R={position={0,0,0},rotation={0,0,0},closure=0},
    arms={position={0,0,0},rotation={0,0,0},natural=true,bend=.08,elbowWidth=0,legExtension=0}
  }
end
local function load()
  local file=files.get('hands')
  if handsDocument==file then return end
  handsDocument=file
  saved=type(file.wheels)=='table' and file.wheels or {}
  -- Resolve vehicle-qualified keys to shared mesh identities while retaining
  -- their original entries for compatibility with existing configurations.
  local keys={}; for k in pairs(saved) do keys[#keys+1]=k end; table.sort(keys)
  for _,key in ipairs(keys) do
    local mesh=key:match('::(.+)$')
    if mesh and not saved[mesh] then saved[mesh]=deepcopy(saved[key]) end
  end
  if not defaults then
    defaults=jsonReadFile('/hotw/handsDefaults.json') or {}
    defaults=defaults.wheels or defaults
    local body=jsonReadFile('/hotw/bodyDefaults.json')
    bodyDefaults=type(body)=='table' and body.vehicles or {}
  end
end
function M.reference(vehicle,data)
  local candidate=require('hotw/wheelSelector').select(data and data.props,true)
  local picker=require('hotw/targetPicker')
  local selected=data and picker.get(data,'wheel')
  if not selected and not candidate and data then selected=picker.get(data,'wheelL') or picker.get(data,'wheelR') end
  local point=selected and picker.position(vehicle,selected)
  if not point then return candidate end
  if selected.kind=='prop' and selected.definition.func=='steering' then candidate=selected.definition end
  return candidate,selected,picker.key(data,selected),point
end
function M.resolve()
  if gameplay_walk and gameplay_walk.isWalking(player) then return nil,'Enter a vehicle to adjust your hands.' end
  local v=be:getPlayerVehicle(player); if not v then return nil,'Enter a vehicle to adjust your hands.' end
  local bundle=core_vehicle_manager.getVehicleData(v:getID())
  local data=bundle and bundle.vdata
  local found,selected,key=M.reference(v,data)
  if not found and not selected then return nil,'No steering wheel found.' end
  local mesh=selected and selected.label or found.hotwPaddleSource or found.originalMesh or found.mesh
  if type(mesh)~='string' then return nil,'This steering wheel is not supported.' end
  return {key=key or M.keyFor(found),mesh=mesh,part=found and found.partOrigin,vehicleId=v:getID(),vehicleKey=tostring(data.vehicleDirectory or '')},found,data,v
end
local function validate(value)
  assert(type(value)=='table','Invalid settings.')
  local clean=zero()
  for _,side in ipairs({'L','R'}) do
    assert(type(value[side])=='table','Missing hand settings.')
    local closure=value[side].closure==nil and 0 or tonumber(value[side].closure)
    assert(closure and closure==closure and math.abs(closure)<=1,'Hand closure is out of range.')
    clean[side].closure=tonumber(string.format('%.3f',closure))
    for _,field in ipairs({'position','rotation'}) do
      assert(type(value[side][field])=='table','Missing adjustment.')
      for axis=1,3 do
        local n=tonumber(value[side][field][axis]); local limit=field=='position' and .25 or 180
        assert(n and n==n and math.abs(n)<=limit,'Adjustment is out of range.')
        clean[side][field][axis]=tonumber(string.format(field=='position' and '%.5f' or '%.2f',n))
      end
    end
  end
  local arms=type(value.arms)=='table' and value.arms or {}
  for _,field in ipairs({'position','rotation'}) do
    local source=type(arms[field])=='table' and arms[field] or {0,0,0}
    for axis=1,3 do
      local n=tonumber(source[axis]) or 0
      local limit=field=='position' and .5 or 180
      assert(n==n and math.abs(n)<=limit,'Arm alignment is out of range.')
      clean.arms[field][axis]=tonumber(string.format(field=='position' and '%.5f' or '%.2f',n))
    end
  end
  clean.arms.natural=arms.natural~=false
  local bend=tonumber(arms.bend); if bend==nil then bend=.08 end
  assert(bend==bend and bend>=-.25 and bend<=.25,'Elbow bend is out of range.')
  clean.arms.bend=tonumber(string.format('%.3f',bend))
  local width=arms.elbowWidth==nil and 0 or tonumber(arms.elbowWidth)
  assert(width and width==width and math.abs(width)<=.25,'Elbow width is out of range.')
  clean.arms.elbowWidth=tonumber(string.format('%.3f',width))
  local extension=arms.legExtension==nil and 0 or tonumber(arms.legExtension)
  assert(extension and extension==extension and extension>=0 and extension<=1,'Leg extension is out of range.')
  clean.arms.legExtension=tonumber(string.format('%.3f',extension))
  return clean
end
local function defaultHands(key)
  return defaults[key] or zero()
end
local function choose(key,car)
  local hands=saved[key] or defaultHands(key)
  local body=files.bodyFor(car,key) or bodyDefaults[car] or zero().arms
  return {L=deepcopy(hands.L),R=deepcopy(hands.R),arms=deepcopy(body)}
end
local function owns(c)
  return activeKey==c.key and activeVehicleKey==c.vehicleKey and activeVehicleId==c.vehicleId
end
local function same(a,b)
  for _,s in ipairs({'L','R'}) do for _,f in ipairs({'position','rotation'}) do for i=1,3 do
    if not a[s] or not a[s][f] or type(a[s][f][i])~='number' or math.abs(a[s][f][i]-b[s][f][i])>1e-7 then return false end
  end end end
  for _,s in ipairs({'L','R'})do if math.abs((a[s].closure or 0)-(b[s].closure or 0))>1e-7 then return false end end
  if not a.arms or not b.arms then return false end
  for _,f in ipairs({'position','rotation'}) do for i=1,3 do
    if type(a.arms[f])~='table' or type(a.arms[f][i])~='number' or math.abs(a.arms[f][i]-b.arms[f][i])>1e-7 then return false end
  end end
  if a.arms.natural~=b.arms.natural or math.abs((a.arms.bend or 0)-(b.arms.bend or 0))>1e-7 then return false end
  if math.abs((a.arms.elbowWidth or 0)-(b.arms.elbowWidth or 0))>1e-7 then return false end
  if math.abs((a.arms.legExtension or 0)-(b.arms.legExtension or 0))>1e-7 then return false end
  return true
end
local function prepare(c,preview)
  local xml,r=require('hotw/clipIK').build(c,preview)
  local asset=require('hotw/rigCache').write(xml,activeAsset)
  return asset,r
end
local function prepareEditor(c,side,field)
  if require('hotw/animatedActor').fullBodyActive then
    return activeAsset,report,require('hotw/clipIK').liveEditor(c,side,field)
  end
  local xml,r,edit=require('hotw/clipIK').buildEditor(c,side,field)
  edit.values=deepcopy(c)
  local asset=require('hotw/rigCache').write(xml,activeAsset)
  return asset,r,edit
end
function M.activate(key,car,owner)
  load()
  if car==nil then local c=assert(M.resolve());car,owner=c.vehicleKey,c.vehicleId end
  local body=files.get('body')
  local sameOwner=activeKey==key and activeVehicleKey==car and activeVehicleId==owner
  if sameOwner and (editor or drag or previewOnly or (appliedHands==handsDocument and appliedBody==body)) then return activeAsset end
  local c=validate(choose(key,car))
  appliedHands,appliedBody=handsDocument,files.get('body')
  if sameOwner and applied and same(c,applied) then return activeAsset end
  local reuse=activeAsset and applied and not editor and not previewOnly and not drag and same(c,applied)
  require('hotw/editorCamera').stop(false)
  require('hotw/animatedActor').setPreview(nil); drag=nil
  editor=nil; previewOnly=false
  -- Full-body rendering evaluates calibration directly. Every vehicle uses
  -- the same immutable source clip, so Tab never bakes/writes another DAE or
  -- makes the renderer reparse it just because the wheel/body settings differ.
  local asset,r=activeAsset,report
  if require('hotw/animatedActor').fullBodyActive then
    asset='/hotw/motion/driver.dae';r={maxReachError=0}
    poseConfig=require('hotw/clipIK').liveEditor(c,'L','position')
  elseif not reuse then asset,r=prepare(c);poseConfig=nil end
  applied=c;activeKey=key;activeVehicleKey=car;activeVehicleId=owner; activeAsset=asset; report=r
  return asset
end
function M.edit(key)
  local state=M.state()
  if not state.available or state.key~=key then return {success=false,message='Steering wheel changed.'} end
  require('hotw/animatedActor').setPreview(nil)
  return state
end
function M.finishEditing(key)
  require('hotw/handGizmo').hide()
  local result=M.discard(key)
  require('hotw/animatedActor').setPreview(nil)
  return result
end
function M.state()
  load(); local c,reason=M.resolve()
  if not c then return {available=false,message=reason} end
  local value=owns(c) and applied or choose(c.key,c.vehicleKey)
  local stored=validate(choose(c.key,c.vehicleKey))
  local dirty=owns(c) and not same(value,stored)
  local bodies=files.get('body').vehicles or {}
  return {available=true,key=c.key,mesh=c.mesh,part=c.part,vehicleKey=c.vehicleKey,vehicleId=c.vehicleId,values=value,
    hasSavedConfiguration=saved[c.key]~=nil,
    hasDefaultConfiguration=defaults[c.key]~=nil,
    hasSavedBodyConfiguration=bodies[c.vehicleKey]~=nil,hasDefaultBodyConfiguration=bodyDefaults[c.vehicleKey]~=nil,
    origin=dirty and 'Unsaved changes' or saved[c.key] and 'Saved' or 'Default',dirty=dirty,
    maxReachError=activeKey==c.key and report and report.maxReachError or 0}
end
function M.apply(key,value,save,scope)
  local ok,result=pcall(function()
    load(); local c=assert(M.resolve(),'No steering wheel found.')
    assert(c.key==key,'Steering wheel changed. Reopen Hand placement.')
    local clean=validate(value)
    if save then
      local stored=validate(choose(key,c.vehicleKey))
      if scope=='arms' then clean.L,clean.R=stored.L,stored.R else clean.arms=stored.arms end
    end
    if editor and editor.edit.live and owns(c) and same(clean,editor.initial) then
      -- Closing an unchanged editor (or cancelling) keeps the loaded driver.
      require('hotw/animatedActor').setAsset(editor.asset)
      applied=clean;activeAsset=editor.asset;report=editor.report;previewOnly=false
    elseif require('hotw/animatedActor').fullBodyActive and owns(c) and not drag then
      -- Persist the values, not a newly baked animation. The existing native
      -- full-body actor can evaluate this calibration directly while driving.
      poseConfig=require('hotw/clipIK').liveEditor(clean,'L','position')
      require('hotw/animatedActor').setAsset(activeAsset)
      applied=clean;previewOnly=false
    elseif previewOnly or drag or not owns(c) or not applied or not same(clean,applied) then
      local asset,r=prepare(clean)
      require('hotw/animatedActor').setAsset(asset)
      applied=clean; activeKey=key;activeVehicleKey=c.vehicleKey;activeVehicleId=c.vehicleId; activeAsset=asset; report=r; previewOnly=false;poseConfig=nil
    end
    require('hotw/animatedActor').setPreview(nil); drag=nil
    if save then
      require('hotw/handGizmo').hide()
      if scope=='arms' then
        assert(c.vehicleKey~='','Vehicle model is not available.')
        local next=deepcopy(files.get('body',true));next.schema=1;next.vehicles=next.vehicles or {}
        next.vehicles[c.vehicleKey]=deepcopy(clean.arms);files.save('body',next)
      else
        local next=deepcopy(files.get('hands',true));next.schema=1;next.wheels=next.wheels or {}
        next.wheels[key]={L=deepcopy(clean.L),R=deepcopy(clean.R)}
        local picker=require('hotw/targetPicker')
        if editor then picker.apply(next,player,'wheel',editor.id) end
        saved=files.save('hands',next).wheels
      end
    end
    return M.state()
  end)
  if not ok then return {success=false,message=tostring(result)} end
  result.success=true; result.message=save and 'Saved for this wheel.' or ''
  return result
end
function M.restore(key)
  load();local c=assert(M.resolve());local value=choose(key,c.vehicleKey)
  local hands=defaultHands(key);value.L,value.R=deepcopy(hands.L),deepcopy(hands.R)
  return M.apply(key,value,false)
end
function M.discard(key)
  load();local c=M.resolve();if not c then return {success=true} end
  return M.apply(key,choose(key,c.vehicleKey),false)
end
-- One native skeletal sequence per drag. Mouse movement only scrubs it;
-- there are no mesh rebuilds or file writes while moving a handle.
function M.beginDrag(key,side,field,axis,space)
  local ok,result=pcall(function()
    local state=M.state(); assert(state.available and state.key==key,'Steering wheel changed.')
    assert((side=='L' or side=='R') and (field=='position' or field=='rotation') and (axis==1 or axis==2 or axis==3),'Invalid handle.')
    local limit=field=='position' and .25 or 90
    local direction
    if space=='rig' then direction={0,0,0}; direction[axis]=1
    else direction=require('hotw/handGizmo').worldAxis(axis) end
    local spec={side=side,field=field,axis=axis,min=-limit,max=limit,direction=direction}
    local values=validate(state.values)
    if field=='position' then for i=1,3 do
      if math.abs(direction[i])>1e-8 then
        local a,b=(-.25-values[side].position[i])/direction[i],(.25-values[side].position[i])/direction[i]
        spec.min=math.max(spec.min,math.min(a,b)); spec.max=math.min(spec.max,math.max(a,b))
      end
    end end
    assert(spec.max-spec.min>1e-6,'This hand has reached its movement limit.')
    local asset=prepare(values,spec)
    local actor=require('hotw/animatedActor'); actor.setAsset(asset)
    drag={key=key,spec=spec,values=values,base=deepcopy(values)}
    -- Keep activate() from replacing the preview in the next render callback.
    activeKey=key;activeVehicleKey=state.vehicleKey;activeVehicleId=state.vehicleId; activeAsset=asset; applied=values
    actor.setPreview(-spec.min/(spec.max-spec.min))
    return {success=true}
  end)
  return ok and result or {success=false,message=tostring(result)}
end
function M.moveDrag(key,value)
  if not drag or drag.key~=key then return {success=false,message='No active adjustment.'} end
  local current=M.resolve()
  if not current or current.key~=key then return {success=false,message='Steering wheel changed.'} end
  local s=drag.spec; value=tonumber(value)
  if not value or value~=value then return {success=false,message='Invalid adjustment.'} end
  value=math.max(s.min,math.min(s.max,value))
  if s.field=='position' then
    for i=1,3 do drag.values[s.side].position[i]=drag.base[s.side].position[i]+s.direction[i]*value end
  else drag.values[s.side].rotation=require('hotw/clipIK').rotateSettings(drag.base[s.side].rotation,s.direction,value) end
  require('hotw/animatedActor').setPreview((value-s.min)/(s.max-s.min))
  return {success=true,value=value}
end
function M.endDrag(key)
  if not drag or drag.key~=key then return {success=false,message='No active adjustment.'} end
  return M.apply(key,drag.values,false)
end
-- A menu owns one lease. Late callbacks from an old/closed menu cannot edit
-- the next vehicle or overwrite a newly opened editor.
function M.openEditor(scope)
  local state=M.state()
  if not state.available then return state end
  if editor then
    require('hotw/targetPicker').finish(player,'wheel',editor.id)
    M.finishEditing(editor.key)
  end
  M.activate(state.key,state.vehicleKey,state.vehicleId)
  local values=validate(M.state().values)
  local asset,r,edit=prepareEditor(values,'L','position')
  require('hotw/animatedActor').setAsset(asset,edit)
  activeAsset=asset; applied=values; report=r; previewOnly=true
  editorSerial=editorSerial+1
  editor={id=editorSerial,key=state.key,vehicleKey=state.vehicleKey,vehicleId=state.vehicleId,scope=scope=='arms' and 'arms' or 'hands',side='L',field='position',base=deepcopy(values),initial=deepcopy(values),asset=asset,report=r,edit=edit}
  require('hotw/handGizmo').hide()
  local result=M.edit(state.key); result.session=editor.id
  return result
end
function M.currentValues()
  return applied
end
function M.currentKey()return activeKey end
function M.currentEditorConfig()
  return editor and editor.edit or nil
end
function M.currentPoseConfig()return poseConfig end
local function validEditor(id)
  local current=M.resolve()
  return editor and editor.id==id and current and current.key==editor.key and current.vehicleKey==editor.vehicleKey and current.vehicleId==editor.vehicleId
end
local function sameOutside(a,b,side,field)
  for _,s in ipairs({'L','R'}) do for _,f in ipairs({'position','rotation'}) do
    if s~=side or f~=field then for axis=1,3 do
      if math.abs(a[s][f][axis]-b[s][f][axis])>1e-7 then return false end
    end end
  end end
  return true
end
function M.setEditorView(id,view)
  if not validEditor(id) then return {success=false,message='This editor is no longer active.'} end
  local current=M.resolve()
  local ok,result=pcall(require('hotw/editorCamera').start,id,editor.key,current.vehicleId,view)
  return ok and {success=true} or {success=false,message=tostring(result)}
end
function M.previewEditor(id,value,side,field)
  if not validEditor(id) then return {success=false,message='This editor is no longer active.'} end
  local ok,result=pcall(function()
    local clean=validate(value)
    clean.arms=deepcopy(applied.arms)
    side=side or editor.side; field=field or editor.field
    assert(side=='L' or side=='R','Invalid editor hand.')
    assert(field=='position' or field=='rotation','Invalid editor mode.')
    local live=editor.edit.live
    local rebuilt=not live and(side~=editor.side or field~=editor.field or not sameOutside(clean,editor.base,side,field))
    if rebuilt then
      local asset,r,edit=prepareEditor(clean,side,field)
      require('hotw/animatedActor').setAsset(asset,edit)
      activeAsset=asset; report=r
      editor.side=side; editor.field=field; editor.base=deepcopy(clean); editor.edit=edit
    else
      local actor=require('hotw/animatedActor')
      -- A vehicle reset may destroy the scene actor while the pause menu stays
      -- open. Reattach the already-built editor asset; never rebake the DAE.
      if not actor.hasEditor() then actor.setAsset(activeAsset,editor.edit) end
      actor.setEditorValues(clean)
      if live then editor.side=side;editor.field=field;editor.edit.side=side;editor.edit.field=field end
    end
    applied=clean; previewOnly=true
    require('hotw/animatedActor').setPreview(nil)
    local state=M.state(); state.rebuilt=rebuilt; return state
  end)
  return ok and result or {success=false,message=tostring(result)}
end
function M.previewArmEditor(id,value)
  if not validEditor(id) then return {success=false,message='This editor is no longer active.'} end
  local ok,result=pcall(function()
    local clean=validate(value)
    clean.L,clean.R=deepcopy(applied.L),deepcopy(applied.R)
    local live=editor.edit.live
    local rebuild=not live and(not applied or clean.arms.natural~=applied.arms.natural or math.abs(clean.arms.bend-applied.arms.bend)>1e-7)
    if rebuild then
      local asset,r,edit=prepareEditor(clean,editor.side,editor.field)
      require('hotw/animatedActor').setAsset(asset,edit)
      activeAsset=asset; report=r; editor.base=deepcopy(clean); editor.edit=edit
    end
    if live then require('hotw/animatedActor').setEditorValues(clean)end
    applied=clean; previewOnly=true
    require('hotw/animatedActor').setPreview(nil)
    local state=M.state(); state.rebuilt=rebuild; return state
  end)
  return ok and result or {success=false,message=tostring(result)}
end
-- Posture controls do not need a placement/grid lease. With a lease they
-- remain previews; without one, Apply saves only the chosen posture field.
function M.applyPosture(owner,field,value)
  local ok,result=pcall(function()
    local state=M.state()
    assert(state.available and state.key..'|'..state.vehicleKey..'|'..state.vehicleId==owner,'Vehicle changed. Reopen the settings.')
    assert(field=='natural' or field=='bend' or field=='elbowWidth' or field=='legExtension','Invalid posture option.')
    local clean=deepcopy(state.values);clean.arms[field]=value;clean=validate(clean)
    if editor then
      assert(editor.scope=='arms','Close hand placement before changing body posture.')
      return M.previewArmEditor(editor.id,clean)
    end
    return M.apply(state.key,clean,true,'arms')
  end)
  return ok and result or {success=false,message=tostring(result)}
end
function M.resetEditor(id)
  if not validEditor(id) then return {success=false,message='This editor is no longer active.'} end
  local value=deepcopy(applied);local hands=defaultHands(editor.key)
  value.L,value.R=deepcopy(hands.L),deepcopy(hands.R)
  return M.previewEditor(id,value,editor.side,editor.field)
end
function M.resetArmEditor(id)
  if not validEditor(id) then return {success=false,message='This editor is no longer active.'} end
  local value=validate(applied or M.state().values)
  value.arms=deepcopy(bodyDefaults[editor.vehicleKey] or zero().arms)
  return M.previewArmEditor(id,value)
end
function M.ownsEditor(id)return validEditor(id) and editor.scope=='hands' end
function M.closeEditor(id,save)
  if not editor or editor.id~=id then return {success=true} end
  local picker=require('hotw/targetPicker')
  if not validEditor(id) then picker.finish(player,'wheel',id);editor=nil;return {success=false,message='Vehicle changed. Reopen the editor.'} end
  require('hotw/editorCamera').stop(true)
  local key,scope=editor.key,editor.scope
  if save then
    local result=M.apply(key,applied,true,scope)
    if result.success then picker.finish(player,'wheel',id);editor=nil end
    return result
  end
  -- Restoration is synchronous; keep the lease just long enough to reuse its
  -- original asset, then invalidate it before any later UI callback can run.
  local result=M.finishEditing(key)
  picker.finish(player,'wheel',id)
  editor=nil
  return result
end
function M.register()
  if extensions.ui_pause_actions or (pcall(function() return extensions.load('ui_pause_actions') end) and extensions.ui_pause_actions) then
    setExtensionUnloadMode('ui_pause_actions','manual')
    return extensions.ui_pause_actions.registerModButton({
      id='hotw.calibration',
      tabId='mods',
      label='HOTW Settings',
      icon='steeringWheelCommon',
      componentName='/ui/ui-vue/mods/hotw/CalibrationMain.vue'
    })
  end
  if extensions.ui_topBar_config and extensions.ui_topBar_config.TopBarEntries then
    extensions.ui_topBar_config.TopBarEntries['hotw']={
      id='hotw',
      label='HOTW Settings',
      icon='steeringWheelCommon',
      flags={'inGameOnly'},
      order=100,
      targetState='menu.hotw'
    }
    if extensions.ui_topBar and extensions.ui_topBar.requestEntries then
      extensions.ui_topBar.requestEntries()
    end
  end
end
function M.unregister()
  if extensions.ui_pause_actions then extensions.ui_pause_actions.unregisterModButton('hotw.calibration') end
  if extensions.ui_topBar_config and extensions.ui_topBar_config.TopBarEntries and extensions.ui_topBar_config.TopBarEntries['hotw'] then
    guihooks.trigger('HotwCloseMenu')
    extensions.ui_topBar_config.TopBarEntries['hotw']=nil
    if extensions.ui_topBar and extensions.ui_topBar.requestEntries then
      extensions.ui_topBar.requestEntries()
    end
  end
end
function M.clearSession()
  require('hotw/editorCamera').stop(true)
  if editor then require('hotw/targetPicker').finish(player,'wheel',editor.id) end
  activeKey,activeAsset,applied,drag,report,poseConfig=nil,nil,nil,nil,nil,nil
  activeVehicleKey,activeVehicleId=nil,nil
  editor=nil; previewOnly=false
  require('hotw/animatedActor').setPreview(nil)
  require('hotw/handGizmo').hide()
  require('hotw/rigCache').clean()
end
M.validate=validate
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
