local M={}
local path='/settings/hotw/wheels.json'
local saved,defaults,applied,activeKey,activeAsset
local report
local drag
local editor,editorSerial,previewOnly=nil,0,false
function M.keyFor(p) return tostring(p.originalMesh or p.mesh) end
local function zero()
  return {
    L={position={0,0,0},rotation={0,0,0}},
    R={position={0,0,0},rotation={0,0,0}},
    arms={position={0,0,0},rotation={0,0,0},natural=true,bend=.08,elbowWidth=0}
  }
end
local function load()
  if saved then return end
  local file=jsonReadFile(path)
  saved=(type(file)=='table' and (file.schema==1 or file.schema==2 or file.schema==3) and type(file.wheels)=='table') and file.wheels or {}
  -- Migrate 0.4 profiles without losing their original entries. A shared wheel
  -- must keep its settings even when another vehicle uses a different slot ID.
  local keys={}; for k in pairs(saved) do keys[#keys+1]=k end; table.sort(keys)
  for _,key in ipairs(keys) do
    local mesh=key:match('::(.+)$')
    if mesh and not saved[mesh] then saved[mesh]=deepcopy(saved[key]) end
  end
  defaults=jsonReadFile('/hotw/wheelDefaults.json') or {}
end
function M.resolve()
  if gameplay_walk and gameplay_walk.isWalking() then return nil,'Enter a vehicle to adjust your hands.' end
  local v=be:getPlayerVehicle(0); if not v then return nil,'Enter a vehicle to adjust your hands.' end
  local bundle=core_vehicle_manager.getVehicleData(v:getID())
  local data=bundle and bundle.vdata
  local found=require('hotw/wheelSelector').select(data and data.props,true)
  if not found then return nil,'No steering wheel found.' end
  local mesh=found.originalMesh or found.mesh
  if type(mesh)~='string' then return nil,'This steering wheel is not supported.' end
  return {key=M.keyFor(found),mesh=mesh,part=found.partOrigin,vehicleId=v:getID()},found,data,v
end
local function validate(value)
  assert(type(value)=='table','Invalid settings.')
  local clean=zero()
  for _,side in ipairs({'L','R'}) do
    assert(type(value[side])=='table','Missing hand settings.')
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
  return clean
end
local function choose(key) return saved[key] or defaults[key] or zero() end
local function same(a,b)
  for _,s in ipairs({'L','R'}) do for _,f in ipairs({'position','rotation'}) do for i=1,3 do
    if not a[s] or not a[s][f] or type(a[s][f][i])~='number' or math.abs(a[s][f][i]-b[s][f][i])>1e-7 then return false end
  end end end
  if not a.arms or not b.arms then return false end
  for _,f in ipairs({'position','rotation'}) do for i=1,3 do
    if type(a.arms[f])~='table' or type(a.arms[f][i])~='number' or math.abs(a.arms[f][i]-b.arms[f][i])>1e-7 then return false end
  end end
  if a.arms.natural~=b.arms.natural or math.abs((a.arms.bend or 0)-(b.arms.bend or 0))>1e-7 then return false end
  if math.abs((a.arms.elbowWidth or 0)-(b.arms.elbowWidth or 0))>1e-7 then return false end
  return true
end
local function prepare(c,preview)
  local xml,r=require('hotw/clipIK').build(c,preview)
  local asset=require('hotw/rigCache').write(xml,activeAsset)
  return asset,r
end
local function prepareEditor(c,side,field)
  local xml,r,edit=require('hotw/clipIK').buildEditor(c,side,field)
  edit.values=deepcopy(c)
  local asset=require('hotw/rigCache').write(xml,activeAsset)
  return asset,r,edit
end
function M.activate(key)
  load()
  if activeKey==key then return activeAsset end
  require('hotw/editorCamera').stop(false)
  require('hotw/animatedActor').setPreview(nil); drag=nil
  editor=nil; previewOnly=false
  local c=validate(choose(key)); local asset,r=prepare(c)
  applied=c; activeKey=key; activeAsset=asset; report=r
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
  local value=activeKey==c.key and applied or choose(c.key)
  local stored=validate(choose(c.key))
  local dirty=activeKey==c.key and not same(value,stored)
  return {available=true,key=c.key,mesh=c.mesh,part=c.part,values=value,
    hasSavedConfiguration=saved[c.key]~=nil,
    hasDefaultConfiguration=defaults[c.key]~=nil,
    origin=dirty and 'Unsaved changes' or saved[c.key] and 'Saved' or 'Default',dirty=dirty,
    maxReachError=activeKey==c.key and report and report.maxReachError or 0}
end
function M.apply(key,value,save)
  local ok,result=pcall(function()
    load(); local c=assert(M.resolve(),'No steering wheel found.')
    assert(c.key==key,'Steering wheel changed. Reopen Hand placement.')
    local clean=validate(value)
    if previewOnly or drag or activeKey~=key or not applied or not same(clean,applied) then
      local asset,r=prepare(clean)
      require('hotw/animatedActor').setAsset(asset)
      applied=clean; activeKey=key; activeAsset=asset; report=r; previewOnly=false
    end
    require('hotw/animatedActor').setPreview(nil); drag=nil
    if save then
      require('hotw/handGizmo').hide()
      local nextSaved=deepcopy(saved); nextSaved[key]=clean
      FS:directoryCreate('/settings/hotw',true)
      jsonWriteFile(path,{schema=3,wheels=nextSaved},true)
      local verify=assert(jsonReadFile(path),'Could not save your settings.')
      assert(verify.schema==3 and verify.wheels and verify.wheels[key] and same(validate(verify.wheels[key]),clean),'Could not verify saved settings.')
      saved=verify.wheels
    end
    return M.state()
  end)
  if not ok then return {success=false,message=tostring(result)} end
  result.success=true; result.message=save and 'Saved for this wheel.' or ''
  return result
end
function M.restore(key)
  load(); return M.apply(key,defaults[key] or zero(),false)
end
function M.discard(key)
  load(); return M.apply(key,choose(key),false)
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
    activeKey=key; activeAsset=asset; applied=values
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
function M.openEditor()
  local state=M.state()
  if not state.available then return state end
  if editor then M.finishEditing(editor.key) end
  M.activate(state.key)
  local values=validate(M.state().values)
  local asset,r,edit=prepareEditor(values,'L','position')
  require('hotw/animatedActor').setAsset(asset,edit)
  activeAsset=asset; applied=values; report=r; previewOnly=true
  editorSerial=editorSerial+1
  editor={id=editorSerial,key=state.key,side='L',field='position',base=deepcopy(values),edit=edit}
  require('hotw/handGizmo').hide()
  local result=M.edit(state.key); result.session=editor.id
  return result
end
function M.currentValues()
  return applied
end
function M.currentEditorConfig()
  return editor and editor.edit or nil
end
local function validEditor(id)
  local current=M.resolve()
  return editor and editor.id==id and current and current.key==editor.key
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
    side=side or editor.side; field=field or editor.field
    assert(side=='L' or side=='R','Invalid editor hand.')
    assert(field=='position' or field=='rotation','Invalid editor mode.')
    local rebuilt=side~=editor.side or field~=editor.field or not sameOutside(clean,editor.base,side,field)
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
    local rebuild=not applied or clean.arms.natural~=applied.arms.natural or math.abs(clean.arms.bend-applied.arms.bend)>1e-7
    if rebuild then
      local asset,r,edit=prepareEditor(clean,editor.side,editor.field)
      require('hotw/animatedActor').setAsset(asset,edit)
      activeAsset=asset; report=r; editor.base=deepcopy(clean); editor.edit=edit
    end
    applied=clean; previewOnly=true
    require('hotw/animatedActor').setPreview(nil)
    local state=M.state(); state.rebuilt=rebuild; return state
  end)
  return ok and result or {success=false,message=tostring(result)}
end
function M.resetEditor(id)
  if not validEditor(id) then return {success=false,message='This editor is no longer active.'} end
  return M.previewEditor(id,defaults[editor.key] or zero(),editor.side,editor.field)
end
function M.resetArmEditor(id)
  if not validEditor(id) then return {success=false,message='This editor is no longer active.'} end
  local value=validate(applied or M.state().values)
  value.arms=validate(defaults[editor.key] or zero()).arms
  return M.previewArmEditor(id,value)
end
function M.closeEditor(id,save)
  if not editor or editor.id~=id then return {success=true} end
  require('hotw/editorCamera').stop(true)
  local key=editor.key
  editor=nil -- invalidate before restoring; no late update may resurrect this lease
  if save then return M.apply(key,applied,true) end
  return M.finishEditing(key)
end
function M.register()
  extensions.load('ui_pause_actions')
  return extensions.ui_pause_actions.registerModButton({
    id='hotw.calibration',
    tabId='mods',
    label='HOTW Settings',
    icon='steeringWheelCommon',
    componentName='/ui/ui-vue/mods/hotw/CalibrationMain.vue'
  })
end
function M.unregister()
  if extensions.ui_pause_actions then extensions.ui_pause_actions.unregisterModButton('hotw.calibration') end
end
function M.clearSession()
  require('hotw/editorCamera').stop(true)
  activeKey,activeAsset,applied,drag,report=nil,nil,nil,nil,nil
  editor=nil; previewOnly=false
  require('hotw/animatedActor').setPreview(nil)
  require('hotw/handGizmo').hide()
  require('hotw/rigCache').clean()
end
M.validate=validate
return M
