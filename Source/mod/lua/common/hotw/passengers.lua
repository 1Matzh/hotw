-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local bindings=require('hotw/seatBindings')
local renderer=require('hotw/passengerActors')
local cameraPolicy=require('hotw/cameraPolicy')
local path='/settings/hotw/passengers.json'
local settings,contexts=nil,{}
local owner,suspended
local fields={animation={'eyes','headPhysics','headStraight','headMovement','headTilt'},visibility={'head','upperBody','lowerBody','hands','arms'}}
local function slot(seat)
  if seat.row==1 then return seat.column==2 and 'front:center'or 'front'end
  return 'row:'..seat.row..':'..seat.column
end
local function links(value)
  local result={}
  for group,keys in pairs(fields)do
    result[group]={};local source=type(value)=='table'and type(value[group])=='table'and value[group]or {}
    for _,key in ipairs(keys)do result[group][key]=source[key]~=false end
  end
  return result
end
local resolved,resolvedDriver,resolvedSettings
local function options()
  local driver=require('hotw/uiSettings').get()
  if resolved and resolvedDriver==driver and resolvedSettings==settings then return resolved end
  local validated=require('hotw/uiSettings').validate(driver)
  resolved={animation={},visibility={}}
  for group,keys in pairs(fields)do for _,key in ipairs(keys)do
    resolved[group][key]=settings.links[group][key]and validated[group][key]or(key=='headTilt'and 0 or false)
  end end
  resolvedDriver,resolvedSettings=driver,settings
  return resolved
end
local function load()
  if settings then return end
  local saved=jsonReadFile(path)
  settings=type(saved)=='table'and saved.schema==1 and deepcopy(saved)or {schema=1}
  if type(settings.allowed)~='table'then settings.allowed={}end
  if type(settings.seats)~='table'then
    if type(settings.vehicles)~='table'or not next(settings.vehicles)then settings.seats={};settings.vehicles=nil end
  else settings.vehicles=nil end
  settings.links=links(settings.links);settings.options=nil
  for _,field in ipairs({'frontHeight','rearHeight'})do
    local height=tonumber(settings[field])
    settings[field]=height and height==height and math.max(-.3,math.min(.3,height))or 0
  end
end
local function save(nextSettings)
  local previous=readFile(path)
  FS:directoryCreate('/settings/hotw',true)
  local ok,err=pcall(function()
    assert(jsonWriteFile(path,nextSettings,true)~=false,'Could not save passengers.')
    local check=jsonReadFile(path);assert(check and check.schema==1,'Could not verify passenger settings.')
  end)
  if not ok then
    if previous then writeFile(path,previous)elseif FS:fileExists(path)then FS:removeFile(path)end
    error(err)
  end
  settings=nextSettings
end
local function key(vehicle,data)return tostring(data.vehicleDirectory or '/vehicles/'..vehicle:getJBeamFilename()..'/')end
local function discard(context)
  require('hotw/cameraPolicy').restoreOccupants(context.vehicle)
  for _,actor in pairs(context.actors)do renderer.remove(actor)end
end
local function context(vehicle,data)
  local id=vehicle:getID();local value=contexts[id]
  if value and value.data~=data then discard(value);contexts[id]=nil;value=nil end
  if not value then
    local seats,rows=bindings.discover(vehicle,data)
    value={vehicle=id,data=data,key=key(vehicle,data),seats=seats,rows=rows,actors={},cameraSeats={}}
    contexts[id]=value
    if not settings.seats and #seats>0 then
      local migrated=deepcopy(settings);migrated.seats={}
      local old=(settings.vehicles or {})[value.key]or {}
      for _,seat in ipairs(seats)do if not seat.driver and type(old[seat.id])=='string'then migrated.seats[slot(seat)]=old[seat.id]end end
      migrated.vehicles=nil
      local ok,err=pcall(save,migrated)
      if not ok then settings=migrated;if log then log('W','hotw.passengers','Passenger preferences migrated in memory: '..tostring(err))end end
    end
  end
  return value
end
local function current()
  -- Walking has its own player vehicle. Keep the last seated vehicle until
  -- the player enters another car, without transferring passengers to it.
  if gameplay_walk and gameplay_walk.isWalking()then
    local vehicle=owner and be:getObjectByID(owner)
    if vehicle then return contexts[owner],vehicle end
    owner=nil;return
  end
  local vehicle=be:getPlayerVehicle(0)
  local bundle=vehicle and core_vehicle_manager.getVehicleData(vehicle:getID())
  if vehicle and bundle and bundle.vdata then owner=vehicle:getID();return context(vehicle,bundle.vdata),vehicle end
end
local function allowed()
  local out={}
  for _,character in ipairs(require('hotw/characters').state().characters)do
    if settings.allowed[character.id]~=false then out[#out+1]=character.id end
  end
  return out
end
local function reconcile(value,vehicle,visible,dt,dtReal)
  value.active=visible
  local saved=settings.seats or {}
  local driverRenderer=require('hotw/fullBodyRenderer')
  local driverFrame=driverRenderer.getPresentationFrame()
  local driver
  for _,seat in ipairs(value.seats)do if seat.driver then driver=seat;break end end
  if driverFrame and driverFrame.vehicleId==value.vehicle and driver then
    local position,rotation=bindings.world(vehicle,driver)
    if position then
      value.driverOffset=rotation:inversed()*(driverFrame.origin-position)
      value.driverRotation=driverFrame.rotation*rotation:inversed()
      value.driverCalibration=driverFrame.calibrationOffset and rotation:inversed()*driverFrame.calibrationOffset or nil
    end
  end
  local shared=options()
  local showPassengers=visible and cameraPolicy.hasVisibleCharacterParts(shared.visibility)
  for _,seat in ipairs(value.seats)do
    local id=not seat.driver and saved[slot(seat)];local actor=value.actors[seat.id]
    local character=type(id)=='string'and require('hotw/characters').find(id)or nil
    local show=showPassengers and value.driverOffset~=nil and not seat.driver and not seat.blocked and seat.available and character~=nil
    value.cameraSeats[seat.id]=seat.driver or seat.blocked or show
    if actor and (actor.character~=id or not character)then renderer.remove(actor);value.actors[seat.id]=nil;actor=nil end
    if show then
      if not actor then actor=renderer.create(character,seat);value.actors[seat.id]=actor end
      local position,rotation=bindings.world(vehicle,seat)
      if position then
        local origin=position+rotation*value.driverOffset
        local bodyRotation=value.driverRotation*rotation
        if seat.legacy then
          -- Place the pelvis over the actual cushion, even when a mod's wheel
          -- reference is on the opposite side. Explicit Body offsets still apply.
          local hips=actor.base[actor.spec.names['DRIVER:RIG_Hips']]
          local lateral=rotation*vec3(1,0,0)
          local desired=position+(value.driverCalibration and rotation*value.driverCalibration or vec3())
          local pelvis=origin+bodyRotation*vec3(hips[4],hips[8],hips[12])
          origin=origin+lateral*(desired-pelvis):dot(lateral)
        end
        local height=seat.row==1 and settings.frontHeight or settings.rearHeight
        if height~=0 then origin=origin+vehicle:getDirectionVectorUp()*height end
        renderer.draw(actor,origin,bodyRotation,vehicle,value.data,seat,shared,dt,dtReal)else renderer.hide(actor)end
    else renderer.hide(actor)end
  end
  local driverVisibility=require('hotw/uiSettings').get().visibility
  if visible and cameraPolicy.hasVisibleCharacterParts(driverVisibility) then
    cameraPolicy.updateOccupants(value.vehicle,value.seats,value.cameraSeats)
  else
    cameraPolicy.restoreOccupants(value.vehicle)
  end
end
function M.state()
  load();local value=current();local seats={};M.presenceChanged()
  local eligible={};for _,id in ipairs(allowed())do eligible[id]=true end
  if value then
    local saved=settings.seats or {}
    for _,seat in ipairs(value.seats)do
      local character=not seat.driver and require('hotw/characters').find(saved[slot(seat)])or nil
      seats[#seats+1]={id=seat.id,label=seat.label,driver=seat.driver,blocked=seat.blocked and not seat.driver,
        available=seat.available,row=seat.row,column=seat.column,enabled=seat.driver or character~=nil,
        character=character and character.name or nil}
    end
  end
  return {success=true,key=value and value.key,vehicleId=value and value.vehicle,rows=value and value.rows or 0,seats=seats,allowed=eligible,links=deepcopy(settings.links),frontHeight=settings.frontHeight,rearHeight=settings.rearHeight}
end
function M.setSeat(id,enabled)
  load();local value,vehicle=current()
  if not value then return {success=false,message='No vehicle available.'}end
  M.presenceChanged()
  local target
  for _,seat in ipairs(value.seats)do if seat.id==id then target=seat;break end end
  if not target or target.driver or not target.available or (enabled==true and target.blocked)then return {success=false,message='This seat is unavailable.'}end
  local nextSettings=deepcopy(settings);local saved=nextSettings.seats or {};nextSettings.seats=saved;nextSettings.vehicles=nil
  local selected=slot(target)
  if enabled~=true then
    saved[selected]=nil
  elseif not require('hotw/characters').find(saved[selected]) then
    local pool=allowed()
    if #pool==0 then return {success=false,message='Allow at least one passenger character.'}end
    saved[selected]=pool[math.random(#pool)]
  end
  local previous=settings
  local ok,err=pcall(function()
    save(nextSettings)
    reconcile(value,vehicle,require('hotw/uiSettings').get().general.enabled)
  end)
  if not ok then
    pcall(save,previous)
    local actor=value.actors[id];renderer.remove(actor);value.actors[id]=nil
    return {success=false,message='Could not change passenger: '..tostring(err)}
  end
  return M.state()
end
function M.setAllowed(id,enabled)
  load()
  if not require('hotw/characters').find(id)or type(enabled)~='boolean'then return {success=false,message='Unknown passenger character.'}end
  local nextSettings=deepcopy(settings);nextSettings.allowed[id]=enabled
  local ok,err=pcall(save,nextSettings)
  return ok and M.state()or {success=false,message=tostring(err)}
end
function M.setOptionLink(group,key,enabled)
  load()
  if type(enabled)~='boolean'or not settings.links[group]or settings.links[group][key]==nil then return {success=false,message='Unknown passenger option.'}end
  local nextSettings=deepcopy(settings);nextSettings.links[group][key]=enabled
  local ok,err=pcall(save,nextSettings)
  return ok and M.state()or {success=false,message=tostring(err)}
end
local function setHeight(field,label,value)
  load()
  if type(value)~='number'or value~=value or value<-.3 or value>.3 then return {success=false,message=label..' passenger height must be between -30 and 30 cm.'}end
  local nextSettings=deepcopy(settings);nextSettings[field]=value
  local ok,err=pcall(save,nextSettings)
  return ok and M.state()or {success=false,message=tostring(err)}
end
function M.setFrontHeight(value)return setHeight('frontHeight','Front',value)end
function M.setRearHeight(value)return setHeight('rearHeight','Rear',value)end
function M.presenceChanged()
  local native=gameplay_seatOccupants
  if not(native and native.getSeats)then return end
  for _,value in pairs(contexts)do
    local entries=native.getSeats(value.vehicle)
    for _,seat in ipairs(value.seats)do
      seat.blocked,seat.localPlayer=false,false
      for _,entry in ipairs(entries)do if entry.seatId==seat.id then
        seat.blocked=bindings.blocked(entry);seat.localPlayer=entry.occupied==true and entry.player==0
        seat.partPath=entry.partPath
        break
      end end
    end
  end
end
function M.step(dt,dtReal)
  load()
  if not require('hotw/uiSettings').get().general.enabled then
    if not suspended then renderer.hideAll();require('hotw/cameraPolicy').clearOccupants();suspended=true end
    return
  end
  suspended=false
  local focused,focusedVehicle=current()
  for id,value in pairs(contexts)do
    -- Cached inactive cars have no animation, native calls or data scans.
    -- Destruction/reset hooks dispose their actors when the vehicle changes.
    local active=focused~=nil and id==focused.vehicle
    if active or value.active then
      local vehicle=active and focusedVehicle or be:getObjectByID(id)
      if not vehicle then discard(value);contexts[id]=nil
      else
        local bundle=core_vehicle_manager.getVehicleData(id)
        if not bundle or bundle.vdata~=value.data then discard(value);contexts[id]=nil
        else reconcile(value,vehicle,active,dt,dtReal)end
      end
    end
  end
end
function M.reset(id)if contexts[id]then discard(contexts[id]);contexts[id]=nil end;if owner==id then owner=nil end end
function M.clear()require('hotw/cameraPolicy').clearOccupants();renderer.clear();contexts={};owner,suspended=nil,nil;settings=nil;resolved,resolvedDriver,resolvedSettings=nil,nil,nil end
function M.diagnostics()
  load()
  local result=renderer.diagnostics();result.seats={}
  for id,value in pairs(contexts)do for seat,actor in pairs(value.actors)do
    result.seats[#result.seats+1]={vehicle=id,seat=seat,character=actor.character,visible=actor.visible,
      position=actor.position and {actor.position.x,actor.position.y,actor.position.z},nativeHead=renderer.inspect and renderer.inspect(actor,'joint_4'),
      idle=actor.animation and deepcopy(actor.animation.diagnostics()),physics=actor.physics and deepcopy(actor.physics.diagnostics()),eyes=actor.eyes and deepcopy(actor.eyes.diagnostics()),
      nativeEyeL=renderer.inspect and renderer.inspect(actor,'joint_55'),nativeEyeR=renderer.inspect and renderer.inspect(actor,'joint_56'),baseLegError=renderer.baseLegError and renderer.baseLegError(actor),updates=actor.updates,nodeWrites=actor.nodeWrites,transformWrites=actor.transformWrites,
      legs=renderer.fixedFootPose and renderer.fixedFootPose(actor),
      forward=actor.rotation and (actor.rotation*vec3(0,-1,0)):toTable(),up=actor.rotation and (actor.rotation*vec3(0,0,1)):toTable()}
  end end
  result.options=deepcopy(options());result.frontHeight=settings.frontHeight;result.rearHeight=settings.rearHeight
  return result
end
return M
