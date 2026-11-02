-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Persistent ownership: hands belong to a wheel, bodies to a vehicle model,
-- feet to a pedal. Legacy files are archived only after verified migration.
local M={}
local root='/settings/hotw/'
local names={hands='hands.json',body='body.json',feet='feet.json'}
local documents,migration,migrationError
local function same(a,b)
  if type(a)~=type(b) then return false end
  if type(a)=='number' then return math.abs(a-b)<=1e-6*math.max(1,math.abs(a),math.abs(b)) end
  if type(a)~='table' then return a==b end
  for k,v in pairs(a) do if not same(v,b[k]) then return false end end
  for k in pairs(b) do if a[k]==nil then return false end end
  return true
end
local function read(path)
  local value=jsonReadFile(path)
  return type(value)=='table' and value or nil
end
local function write(path,value)
  assert(jsonWriteFile(path,value,true)~=false,'Could not write '..path)
  assert(same(value,read(path)),'Could not verify '..path)
end
local function vehicleKey(value)
  if type(value)~='string' or value=='' then return nil end
  if value:match('^/vehicles/[^/]+/$') then return value end
  if value:match('^[%w_-]+$') then return '/vehicles/'..value..'/' end
end
local function migrateBody(wheels)
  local result={schema=1,vehicles={},legacyWheels={}}
  local catalog=read('/hotw/wheelCatalog.json') or {}
  local owners={}
  for _,entry in ipairs(catalog.wheels or {}) do owners[entry.key]=entry.vehicles or {} end
  local candidates={}
  local keys={};for k in pairs(wheels) do keys[#keys+1]=k end;table.sort(keys)
  for _,key in ipairs(keys) do
    local value=wheels[key]
    if type(value)=='table' and type(value.arms)=='table' then
      local prefix,mesh=key:match('^(.-)::([^:]+)$');mesh=mesh or key
      -- Explicit mesh identities take priority over old vehicle-qualified keys.
      if not result.legacyWheels[mesh] or mesh==key then result.legacyWheels[mesh]=deepcopy(value.arms) end
      local car=vehicleKey(prefix)
      local vehicles=car and {car} or #((owners[mesh]) or {})==1 and {vehicleKey(owners[mesh][1])} or {}
      for _,vehicle in ipairs(vehicles) do
        if candidates[vehicle]==nil then candidates[vehicle]=deepcopy(value.arms)
        elseif not same(candidates[vehicle],value.arms) then candidates[vehicle]=false end
      end
    end
  end
  for key,value in pairs(candidates) do if value then result.vehicles[key]=value end end
  for mesh,value in pairs(result.legacyWheels) do
    local vehicles=owners[mesh] or {}
    if #vehicles==1 and same(result.vehicles[vehicleKey(vehicles[1])],value) then result.legacyWheels[mesh]=nil end
  end
  if not next(result.legacyWheels) then result.legacyWheels=nil end
  return result
end
local function migrateFeet(value)
  local result=deepcopy(value);result.poses={}
  local keys={};for key in pairs(value.poses or {}) do keys[#keys+1]=key end;table.sort(keys)
  -- Explicit pedal identities win over old vehicle-qualified aliases.
  for _,key in ipairs(keys) do
    local shared=key:match('::([^:]+::[^:]+)$') or key
    if result.poses[shared]==nil or shared==key then result.poses[shared]=deepcopy(value.poses[key]) end
  end
  return result
end
local function attemptMigration()
  if not migration then return true end
  local snapshots={}
  local function snapshot(path)
    snapshots[#snapshots+1]={path=path,value=read(path)}
  end
  local ok,err=pcall(function()
    FS:directoryCreate(root,true);FS:directoryCreate(root..'migration-backup',true)
    for _,entry in ipairs(migration.outputs) do snapshot(entry.path);write(entry.path,entry.value) end
    for _,entry in ipairs(migration.sources) do
      local backup=root..'migration-backup/'..entry.name
      -- Retain the earliest backup as well as later legacy input, if present.
      local old=read(backup)
      if old and not same(old,entry.value) then backup=backup..'.'..os.time()..'.json' end
      snapshot(backup);write(backup,entry.value)
    end
    -- Every replacement and backup is valid before removing any legacy file.
    for _,entry in ipairs(migration.sources) do if not entry.keep then snapshot(entry.path);assert(FS:removeFile(entry.path)~=false,'Could not archive '..entry.path) end end
  end)
  if not ok then
    for i=#snapshots,1,-1 do
      local entry=snapshots[i]
      if entry.value then pcall(jsonWriteFile,entry.path,entry.value,true) else pcall(FS.removeFile,FS,entry.path) end
    end
    migrationError=tostring(err)
    if log then log('E','hotw','Calibration migration deferred; originals retained: '..migrationError) end
    return false
  end
  migration,migrationError=nil,nil
  return true
end
local function load()
  if documents then return end
  local hands,body,feet=read(root..names.hands),read(root..names.body),read(root..names.feet)
  local wheels,pedals=read(root..'wheels.json'),read(root..'pedals.json')
  local normalizedFeet=feet and migrateFeet(feet) or nil
  documents={hands=hands or {schema=1,wheels={}},body=body or {schema=1,vehicles={},legacyWheels={}},feet=normalizedFeet or {poses={}}}
  local plan={outputs={},sources={}}
  if feet and not same(feet,normalizedFeet) then
    plan.outputs[#plan.outputs+1]={path=root..names.feet,value=normalizedFeet}
    plan.sources[#plan.sources+1]={path=root..names.feet,name='feet-vehicle-keys.json',value=feet,keep=true}
  end
  if wheels then
    assert(type(wheels.wheels)=='table','Invalid legacy wheel settings; original file was retained.')
    if not hands then
      local next=deepcopy(wheels);next.schema=1
      for _,value in pairs(next.wheels) do if type(value)=='table' then value.arms=nil end end
      documents.hands=next;plan.outputs[#plan.outputs+1]={path=root..names.hands,value=next}
    end
    if not body then
      documents.body=migrateBody(wheels.wheels)
      plan.outputs[#plan.outputs+1]={path=root..names.body,value=documents.body}
    end
    plan.sources[#plan.sources+1]={path=root..'wheels.json',name='wheels.json',value=wheels}
  end
  if pedals then
    assert(type(pedals.poses)=='table','Invalid legacy pedal settings; original file was retained.')
    if not feet then documents.feet=migrateFeet(pedals);plan.outputs[#plan.outputs+1]={path=root..names.feet,value=documents.feet} end
    plan.sources[#plan.sources+1]={path=root..'pedals.json',name='pedals.json',value=pedals}
  end
  if #plan.sources>0 then migration=plan;attemptMigration() end
end
function M.get(kind,fresh)
  load()
  if fresh then documents[kind]=read(root..assert(names[kind],'Invalid calibration group')) or documents[kind] end
  assert(documents[kind],'Invalid calibration group')
  return documents[kind]
end
function M.save(kind,value)
  load()
  assert(not migration or attemptMigration(),migrationError or 'Could not migrate old settings.')
  local path=root..assert(names[kind],'Invalid calibration group')
  local original=read(path)
  local ok,err=pcall(function() FS:directoryCreate(root,true);write(path,value) end)
  if not ok then
    if original then jsonWriteFile(path,original,true) else FS:removeFile(path) end
    error(err)
  end
  documents[kind]=deepcopy(value)
  return documents[kind]
end
function M.bodyFor(car,mesh)
  local body=M.get('body');body.vehicles=body.vehicles or {}
  if body.vehicles[car] then return body.vehicles[car] end
  local legacy=body.legacyWheels and body.legacyWheels[mesh]
  if legacy and car~='' then
    local next=deepcopy(body);next.vehicles[car]=deepcopy(legacy)
    -- Ambiguous/shared legacy wheels are associated once, when the actual
    -- vehicle is known. Further wheel changes keep that vehicle's body pose.
    local ok,result=pcall(M.save,'body',next)
    if ok then return result.vehicles[car] end
    body.vehicles[car]=deepcopy(legacy)
    if log then log('E','hotw','Body migration remains in memory: '..tostring(result)) end
    return body.vehicles[car]
  end
end
function M.clear() documents,migration,migrationError=nil,nil,nil end
M.same=same
return M
