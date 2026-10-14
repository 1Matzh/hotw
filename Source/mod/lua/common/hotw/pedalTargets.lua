-- Follow the actual animated pads, never the vehicle root or an input proxy.
local M={}
local contacts,overrides,binding
local m=require('hotw/clipIK').rigMath
local geometry=require('hotw/pedalGeometry')
local settings=require('hotw/pedalSettings')
local signals={throttle='throttle',throttle_input='throttle',brake='brake',brake_input='brake',clutch='clutch',clutch_input='clutch'}
local function dot(a,b) return a[1]*b[1]+a[2]*b[2]+a[3]*b[3] end
local function unit(v)
  for i=1,3 do if type(v[i])~='number' or v[i]~=v[i] or math.abs(v[i])>=1e6 then return nil end end
  local n=m.length(v);if n<1e-8 then return nil end;return m.scale(v,1/n)
end
local function finite(v)
  return type(v)=='number' and v==v and math.abs(v)<1e6
end
local function vector(v)
  return type(v)=='table' and finite(v[1]) and finite(v[2]) and finite(v[3])
end
local function cross(a,b) return {a[2]*b[3]-a[3]*b[2],a[3]*b[1]-a[1]*b[3],a[1]*b[2]-a[2]*b[1]} end
local function basis(contact)
  local up=unit(contact.normal)
  local forward=unit(m.sub(contact.forward,m.scale(up,dot(contact.forward,up))))
  local x=unit(cross(forward,up))
  return {x[1],forward[1],up[1],x[2],forward[2],up[2],x[3],forward[3],up[3]}
end
local function valid(c)
  if type(c)~='table' or not vector(c.position) or not vector(c.normal) or not vector(c.forward) then return false end
  local normal,forward=unit(c.normal),unit(c.forward)
  return normal and forward and math.abs(dot(normal,forward))<.95
end
local function load()
  if contacts then return end
  contacts=(jsonReadFile('/hotw/pedalContacts.json') or {}).pedals or {}
  local file=FS:fileExists('/settings/hotw/pedals.json') and jsonReadFile('/settings/hotw/pedals.json')
  overrides=type(file)=='table' and type(file.pedals)=='table' and file.pedals or {}
end
function M.reset() binding=nil end
function M.clear() binding,contacts,overrides=nil,nil,nil;geometry.clear();settings.clear() end
local function candidate(p)
  local name=p.originalMesh or p.mesh
  if type(name)~='string' or name=='' or not signals[p.func] or p.pid==nil or p.disabled or p.hidden then return end
  local lower=name:lower()
  for _,word in ipairs({'shaft','rod','_arm','needle','gauge','light','lamp','disc','handbrake'}) do if lower:find(word,1,true) then return end end
  return name,signals[p.func]
end
local function select(vehicle,data)
  load()
  local unknown={}
  for _,p in pairs(data.props or {}) do
    local name,signal=candidate(p)
    if name and not valid(p.hotwPedalContact or overrides[name] or contacts[name]) then
      local calibrated=settings.calibration(settings.keyFor(data,name,signal))
      if not (calibrated and valid(calibrated.contact)) then unknown[name]=true end
    end
  end
  local contexts={}
  if next(unknown) then
    -- A prop's JBeam rotation can override the DAE's authored orientation.
    -- Measure faces in the real cabin axes (Y rearward, Z up), also for RHD.
    local cabin=quatFromDir(-vehicle:getDirectionVector(),vehicle:getDirectionVectorUp()):inversed()
    for _,p in pairs(data.props or {}) do
      local name=candidate(p)
      if name and unknown[name] and not contexts[name] then
        local prop=vehicle:getProp(p.pid)
        if prop then
          local live=prop:getLiveTransformWorld();local axes={}
          for i=0,2 do local v=cabin*live:getColumn(i);axes[i+1]=unit({v.x,v.y,v.z}) end
          if axes[1] and axes[2] and axes[3] then contexts[name]={axes[1][1],axes[2][1],axes[3][1],axes[1][2],axes[2][2],axes[3][2],axes[1][3],axes[2][3],axes[3][3]} end
        end
      end
    end
  end
  local discovered=next(unknown) and geometry.request(data,unknown,contexts) or {}
  local selected={}
  for _,p in pairs(data.props or {}) do
    local name,signal=candidate(p)
    if name then
      local c=p.hotwPedalContact or overrides[name] or contacts[name] or discovered[name]
      do
        local automatic=valid(c) and true or false
        local score=(name:find('_pad',1,true) and 2 or 1)+(automatic and 10 or 0)
        local id=tostring(name)..':'..tostring(p.pid)
        local old=selected[signal]
        if not old or score>old.score or (score==old.score and id<old.id) then
          selected[signal]={pid=p.pid,contact=automatic and c or nil,mesh=name,score=score,id=id,
            automatic=automatic,key=settings.keyFor(data,name,signal)}
        end
      end
    end
  end
  -- An unrecognized surface is still editable. Start at the real prop pivot,
  -- facing the driver, and let the player move the toe onto its pad.
  local cabin=quatFromDir(-vehicle:getDirectionVector(),vehicle:getDirectionVectorUp())
  for _,p in pairs(selected) do
    local obj=vehicle:getProp(p.pid)
    if obj then
      local inverse=quat(obj:getLiveTransformWorld():toQuatF()):inversed()
      local normal,forward=inverse*(cabin*vec3(0,1,0)),inverse*(cabin*vec3(0,0,1))
      p.fallback={position={0,0,0},normal={normal.x,normal.y,normal.z},forward={forward.x,forward.y,forward.z}}
      -- Freeze editor axes in the cabin, independently of the pad's mesh
      -- orientation. Stored offsets still use the original contact frame.
      local axes={}
      for i=0,2 do
        local v=cabin:inversed()*(quat(obj:getLiveTransformWorld():toQuatF())*vec3(i==0 and 1 or 0,i==1 and 1 or 0,i==2 and 1 or 0))
        axes[i+1]={v.x,v.y,v.z}
      end
      p.cabinAxes={axes[1][1],axes[2][1],axes[3][1],axes[1][2],axes[2][2],axes[3][2],axes[1][3],axes[2][3],axes[3][3]}
    end
  end
  return selected
end
local function current(vehicle,data)
  if not binding or binding.owner~=vehicle:getID() or binding.data[1]~=data or binding.revision~=geometry.revision() then
    binding={owner=vehicle:getID(),data=setmetatable({data},{__mode='v'}),props=select(vehicle,data),revision=geometry.revision()}
  end
  settings.checkOwner(settings.signature(vehicle,binding.props))
  return binding.props
end
function M.editorProps(vehicle,data) return current(vehicle,data) end
function M.editorBasis(p,contact)
  if not p.cabinAxes or not valid(contact) then return end
  return m.mul(p.cabinAxes,basis(contact))
end
function M.adjust(pad,value)
  if not value then return pad end
  local frame=basis(pad)
  pad.position=m.add(pad.position,m.apply(frame,value.position))
  local a,b,c=math.rad(value.rotation[1]),math.rad(value.rotation[2]),math.rad(value.rotation[3])
  local sa,ca,sb,cb,sc,cc=math.sin(a),math.cos(a),math.sin(b),math.cos(b),math.sin(c),math.cos(c)
  local rotation=m.mul(frame,{cc*cb,cc*sb*sa-sc*ca,cc*sb*ca+sc*sa,
    sc*cb,sc*sb*sa+cc*ca,sc*sb*ca-cc*sa,-sb,cb*sa,cb*ca})
  pad.forward=m.apply(rotation,{0,1,0});pad.normal=m.apply(rotation,{0,0,1})
  return pad
end
local function ease(t) return math.max(0,math.min(1,t*t*t*(t*(t*6-15)+10))) end
local function sameContact(a,b)
  if not a or not b then return a==b end
  for _,field in ipairs({'position','normal','forward'}) do for i=1,3 do
    if math.abs(a[field][i]-b[field][i])>1e-8 then return false end
  end end
  return true
end
local function calibration(p,dt)
  local goal=settings.calibration(p.key)
  local contact=goal and valid(goal.contact) and goal.contact or p.contact
  if not valid(contact) then p.smooth=nil;return goal end
  local requested={position=goal and goal.position or {0,0,0},rotation=goal and goal.rotation or {0,0,0}}
  local s=p.smooth
  if not s or not sameContact(s.contact,contact) then
    s={value={position={unpack(requested.position)},rotation={unpack(requested.rotation)}},contact=contact}
    p.smooth=s
  end
  local changed=not s.goal
  if s.goal then for _,field in ipairs({'position','rotation'}) do for i=1,3 do
    if s.goal[field][i]~=requested[field][i] then changed=true end
  end end end
  if changed then
    s.from={position={unpack(s.value.position)},rotation={unpack(s.value.rotation)}}
    s.goal={position={unpack(requested.position)},rotation={unpack(requested.rotation)}};s.elapsed=0
  end
  s.elapsed=math.min(.12,s.elapsed+dt)
  local w=ease(s.elapsed/.12)
  for _,field in ipairs({'position','rotation'}) do for i=1,3 do
    local delta=s.goal[field][i]-s.from[field][i]
    if field=='rotation' then delta=(delta+180)%360-180 end
    s.value[field][i]=s.elapsed==.12 and s.goal[field][i] or s.from[field][i]+delta*w
  end end
  return {position=s.value.position,rotation=s.value.rotation,contact=contact}
end
local function target(vehicle,p,origin,inverse,dt)
  if not p then return end
  -- Ease only calibration offsets, in prop-local coordinates. The native
  -- pedal motion and chassis movement remain exact, with no world-space lag.
  local calibration=calibration(p,dt)
  local contact=calibration and valid(calibration.contact) and calibration.contact or p.contact
  if not valid(contact) then return end
  -- Resolve fresh native handles; a reset may reuse the ID with a new prop.
  local obj=vehicle:getProp(p.pid)
  if not obj then return end
  local live=obj:getLiveTransformWorld()
  local pivot=live:getColumn(3)
  if pivot:squaredLength()<.0001 then return end -- replay/spawn placeholder
  local rotation=quat(live:toQuatF())
  local position=pivot+vehicle:getPosition()+rotation*vec3(contact.position)
  local normal=inverse*(rotation*vec3(contact.normal))
  local forward=inverse*(rotation*vec3(contact.forward))
  local localPosition=inverse*(position-origin)
  local point={localPosition.x,localPosition.y,localPosition.z}
  local facing,along=unit({normal.x,normal.y,normal.z}),unit({forward.x,forward.y,forward.z})
  -- Broken/missing vehicle meshes can expose invalid live transforms. Keep
  -- that foot resting rather than passing NaNs into the shared character.
  if not vector(point) or not facing or not along or math.abs(dot(facing,along))>.95 then return end
  local value=tonumber(obj:getDataValue()) or 0
  return M.adjust({position=point,
    normal=facing,forward=along,
    value=math.max(0,math.min(1,value)),mesh=p.mesh},calibration)
end
local function blend(a,b,t)
  local weight=t
  return {position=m.add(m.scale(a.position,1-weight),m.scale(b.position,weight)),
    normal=unit(m.add(m.scale(a.normal,1-weight),m.scale(b.normal,weight))) or a.normal,
    forward=unit(m.add(m.scale(a.forward,1-weight),m.scale(b.forward,weight))) or a.forward,
    mesh=t==0 and a.mesh or t==1 and b.mesh or 'transfer',transfer=t}
end
function M.update(vehicle,data,origin,inverse,dt,dtReal)
  current(vehicle,data)
  local replay=core_replay and core_replay.state
  if replay and replay.state=='playback' then
    local time=replay.framePositionSeconds or replay.positionSeconds
    if finite(time) then
      local elapsed=binding.replayTime and time-binding.replayTime
      if binding.replayFile~=replay.loadedFile or not elapsed or elapsed<0 or elapsed>.25 then
        binding.mix,binding.transfer=nil,nil
        for _,p in pairs(binding.props) do p.smooth=nil end
      else dt=elapsed end
      binding.replayTime,binding.replayFile=time,replay.loadedFile
    end
  else binding.replayTime,binding.replayFile=nil,nil end
  dt=math.max(0,math.min(.25,dt or 0))
  dtReal=math.max(0,math.min(.25,dtReal or dt))
  local pads={}
  for signal,p in pairs(binding.props) do pads[signal]=target(vehicle,p,origin,inverse,dtReal) end
  local throttle,brake=pads.throttle,pads.brake
  local desired=brake and ((brake.value>(binding.braking and .01 or .03)) or not throttle) or false
  binding.braking=desired
  -- Selecting a pedal uses the same transfer as driving; leaving the editor
  -- also returns smoothly to the pedal selected by the vehicle's input.
  local editing=settings.selected()
  local goal=(editing=='throttle' or editing=='brake') and (editing=='brake' and 1 or 0) or (desired and 1 or 0)
  if binding.mix==nil then binding.mix=goal end
  if not binding.transfer or binding.transfer.goal~=goal then
    binding.transfer={from=binding.mix,goal=goal,elapsed=0,editor=editing~=nil or binding.wasEditing}
  end
  local transfer=binding.transfer
  -- Editing remains responsive in the pause menu. Driving/replay transfers
  -- advance with simulation time and freeze when playback is paused.
  transfer.elapsed=math.min(.24,transfer.elapsed+(transfer.editor and dtReal or dt))
  binding.mix=transfer.from+(goal-transfer.from)*ease(transfer.elapsed/.24)
  binding.wasEditing=editing~=nil
  local right
  if throttle and brake then right=blend(throttle,brake,binding.mix)
  else right=throttle or brake end
  local hasClutch=false
  for _,p in pairs(data.props or {}) do local _,signal=candidate(p);if signal=='clutch' then hasClutch=true;break end end
  return {L=pads.clutch,R=right,pads=pads,braking=desired,hasClutch=hasClutch}
end
M.candidate=candidate
return M
