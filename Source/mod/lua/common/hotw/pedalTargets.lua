-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Follow the actual animated props; geometry is optional, not a prerequisite.
local function newInstance(require,player)
local M={}
local contacts,overrides,binding,soleLength,defaults
local m=require('hotw/clipIK').rigMath
local settings=require('hotw/pedalSettings')
local picker=require('hotw/targetPicker')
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
  local foot=((jsonReadFile(require('hotw/characters').current().feet) or {}).contacts or {}).R
  soleLength=foot and vector(foot.heel) and m.length(m.sub(foot.position,foot.heel)) or .24
  local base=jsonReadFile('/hotw/feetDefaults.json')
  if type(base)=='table' and base.schema==1 and type(base.poses)=='table' then
    local ok=true
    for _,signal in ipairs({'throttle','brake','clutch'}) do
      local p=base.poses[signal]
      ok=ok and type(p)=='table' and vector(p.position) and type(p.rotation)=='table'
        and finite(p.width) and p.width>0 and finite(p.length) and p.length>0
      if ok then
        for i=1,9 do if not finite(p.rotation[i]) then ok=false end end
        if ok then
          local x,y,z=m.apply(p.rotation,{1,0,0}),m.apply(p.rotation,{0,1,0}),m.apply(p.rotation,{0,0,1})
          ok=math.abs(dot(x,x)-1)<.001 and math.abs(dot(y,y)-1)<.001 and math.abs(dot(z,z)-1)<.001
            and math.abs(dot(x,y))<.001 and dot(cross(x,y),z)>.999
        end
      end
    end
    if ok then defaults=base.poses end
  end
  local file=require('hotw/calibrationFiles').get('feet')
  overrides=type(file)=='table' and type(file.pedals)=='table' and file.pedals or {}
end
function M.reset() binding=nil end
function M.clear() binding,contacts,overrides,soleLength,defaults=nil,nil,nil,nil,nil;settings.clear() end
function M.defaultContact(contact,signal)
  load()
  local base=defaults and defaults[signal]
  if not base or not valid(contact) then return contact,false end
  local frame=basis(contact)
  local area=finite(contact.area) and contact.area>0 and finite(base.area) and base.area>0
    and math.sqrt(contact.area/base.area) or 1
  local width=finite(contact.width) and contact.width>0 and contact.width/base.width or area
  local length=finite(contact.length) and contact.length>0 and contact.length/base.length or area
  local offset={base.position[1]*width,base.position[2]*length,base.position[3]}
  local rotation=m.mul(frame,base.rotation)
  return {position=m.add(contact.position,m.apply(frame,offset)),
    normal=m.apply(rotation,{0,0,1}),forward=m.apply(rotation,{0,1,0}),
    width=contact.width,length=contact.length,area=contact.area},true
end
local function candidate(p)
  local name=p.originalMesh or p.mesh
  if type(name)~='string' or name=='' or not signals[p.func] or p.pid==nil or p.disabled or p.hidden then return end
  local lower=name:lower()
  for _,word in ipairs({'shaft','rod','_arm','needle','gauge','light','lamp','disc','handbrake'}) do if lower:find(word,1,true) then return end end
  return name,signals[p.func]
end
local function select(vehicle,data,throttle,brake,clutch)
  load()
  -- Bundled contacts and manual calibrations are optional. An animated prop
  -- is enough to create an editable reference, without a geometry search.
  local selected={}
  for _,p in pairs(data.props or {}) do
    local name,signal=candidate(p)
    if name then
      local c=p.hotwPedalContact or overrides[name] or contacts[name]
      do
        local automatic=valid(c) and true or false
        local score=(name:find('_pad',1,true) and 2 or 1)+(automatic and 10 or 0)
        local id=tostring(name)..':'..tostring(p.pid)
        local old=selected[signal]
        if not old or score>old.score or (score==old.score and id<old.id) then
          selected[signal]={pid=p.pid,contact=automatic and c or nil,mesh=name,score=score,id=id,
            automatic=automatic,signal=signal,key=settings.keyFor(data,name,signal)}
        end
      end
    end
  end
  if throttle or brake or clutch then
    local inputs={}
    for _,p in pairs(data.props or {})do
      local signal=signals[p.func]
      if signal and p.pid~=nil and not p.disabled and (inputs[signal]==nil or p.hotwControlSignal) then inputs[signal]=p.pid end
    end
    for signal,point in pairs({throttle=throttle,brake=brake,clutch=clutch})do
      local automatic=selected[signal]
      selected[signal]={target=point,mesh=point.label,signal=signal,key=settings.keyFor(data,picker.key(data,point),signal),
        inputPid=automatic and automatic.pid or inputs[signal]}
    end
  end
  -- Start unknown contacts at the real prop pivot, facing the driver. Both
  -- driving and editing use this same frame, even without readable geometry.
  local cabin=quatFromDir(-vehicle:getDirectionVector(),vehicle:getDirectionVectorUp())
  for _,p in pairs(selected) do
    p.poseContact,p.hasDefault=M.defaultContact(p.contact,p.signal)
    local rotation
    if p.target then
      local _
      _,rotation=picker.frame(vehicle,p.target)
    else
      local obj=vehicle:getProp(p.pid)
      if obj then rotation=quat(obj:getLiveTransformWorld():toQuatF())end
    end
    if rotation then
      local inverse=rotation:inversed()
      local normal,forward=inverse*(cabin*vec3(0,1,0)),inverse*(cabin*vec3(0,0,1))
      p.fallback={position={0,0,0},normal={normal.x,normal.y,normal.z},forward={forward.x,forward.y,forward.z}}
      if not valid(p.contact) then p.contact=p.fallback;p.propReference=true end
      -- Freeze editor axes in the cabin, independently of the pad's mesh
      -- orientation. Stored offsets still use the original contact frame.
      local axes={}
      for i=0,2 do
        local v=cabin:inversed()*(rotation*vec3(i==0 and 1 or 0,i==1 and 1 or 0,i==2 and 1 or 0))
        axes[i+1]={v.x,v.y,v.z}
      end
      p.cabinAxes={axes[1][1],axes[2][1],axes[3][1],axes[1][2],axes[2][2],axes[3][2],axes[1][3],axes[2][3],axes[3][3]}
    else
      p.waiting=true
    end
  end
  -- A missing pedal still exposes a cabin-relative resting-foot editor. These
  -- references never enter native prop lookup or pretend a clutch is fitted.
  local function resting(side,signal)
    local contact={position={0,0,0},normal={0,0,1},forward={0,1,0}}
    selected[signal]={resting=true,signal=signal,mesh='Resting position',key='rest:'..tostring(data.vehicleDirectory or '')..':'..side,
      contact=contact,fallback=contact,cabinAxes={1,0,0,0,1,0,0,0,1}}
  end
  if not selected.clutch then resting('L','clutch')end
  if not selected.throttle and not selected.brake then resting('R','throttle')end
  return selected
end
local function current(vehicle,data)
  local ready=false
  if binding and binding.waiting then
    for _,p in pairs(binding.props) do
      if p.waiting and (p.target and picker.frame(vehicle,p.target) or p.pid~=nil and vehicle:getProp(p.pid)) then ready=true;break end
    end
  end
  local throttle,brake,clutch=picker.get(data,'throttle'),picker.get(data,'brake'),picker.get(data,'clutch')
  if not binding or ready or binding.owner~=vehicle:getID() or binding.data[1]~=data
    or binding.throttle~=throttle or binding.brake~=brake or binding.clutch~=clutch then
    binding={owner=vehicle:getID(),data=setmetatable({data},{__mode='v'}),props=select(vehicle,data,throttle,brake,clutch),
      throttle=throttle,brake=brake,clutch=clutch}
    binding.signature=settings.signature(vehicle,binding.props)
    binding.hasClutch=binding.props.clutch~=nil and not binding.props.clutch.resting
    for _,p in pairs(binding.props) do if p.waiting then binding.waiting=true end end
  end
  settings.checkOwner(binding.signature)
  return binding.props
end
function M.editorProps(vehicle,data) return current(vehicle,data) end
function M.restCalibration(side)
  local p=binding and binding.props[side=='L'and'clutch'or'throttle']
  return p and p.resting and settings.calibration(p.key)or nil
end
function M.adjustRest(ankle,floor,value,editorAxes)
  if not value then return ankle end
  local rotation=editorAxes or m.rot(floor)
  local pad={position=m.pos(ankle),normal=m.apply(rotation,{0,0,1}),forward=m.apply(rotation,{0,1,0})}
  M.adjust(pad,value)
  return m.matrix(m.mul(m.mul(basis(pad),m.inverse(rotation)),m.rot(ankle)),pad.position)
end
function M.editorBasis(p,contact)
  if not p.cabinAxes or not valid(contact) then return end
  return m.mul(p.cabinAxes,basis(contact))
end
function M.adjust(pad,value)
  if not value then return pad end
  if value.position[1]==0 and value.position[2]==0 and value.position[3]==0
    and value.rotation[1]==0 and value.rotation[2]==0 and value.rotation[3]==0 then return pad end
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
  local goal=settings.calibration(p.key,p.preview and p.signal)
  local contact=goal and valid(goal.contact) and goal.contact or p.poseContact or p.contact
  if not valid(contact) then p.smooth=nil;return goal end
  local requested=goal or p.zero
  if not requested then requested={position={0,0,0},rotation={0,0,0}};p.zero=requested end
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
  s.result=s.result or {position=s.value.position,rotation=s.value.rotation,contact=contact}
  s.result.custom=goal~=nil
  return s.result
end
local function clutchMotion(p,position,normal,forward,cabin,dt)
  local inverse=cabin:inversed()
  local point=inverse*position;local up=inverse*normal;local along=inverse*forward
  local goal=p.motionGoal or {};p.motionGoal=goal
  goal[1],goal[2],goal[3],goal[4],goal[5],goal[6],goal[7],goal[8],goal[9]=point.x,point.y,point.z,up.x,up.y,up.z,along.x,along.y,along.z
  local state=p.motion
  if not state or (state[1]-goal[1])^2+(state[2]-goal[2])^2+(state[3]-goal[3])^2>1 then
    state={unpack(goal)};state.speed={0,0,0,0,0,0,0,0,0};p.motion=state
  end
  -- Critically damped contact motion in cabin space: no vehicle-motion lag,
  -- no first-frame snap when a keyboard/automatic clutch jumps from 0 to 1.
  local frequency=40;local decay=math.exp(-frequency*dt)
  for i=1,9 do
    local delta=state[i]-goal[i];local step=state.speed[i]+frequency*delta
    state[i]=goal[i]+(delta+step*dt)*decay
    state.speed[i]=(state.speed[i]-frequency*step*dt)*decay
  end
  local n=unit({state[4],state[5],state[6]})or {goal[4],goal[5],goal[6]}
  local f={state[7],state[8],state[9]};f=unit(m.sub(f,m.scale(n,dot(f,n))))or {goal[7],goal[8],goal[9]}
  return cabin*vec3(state[1],state[2],state[3]),cabin*vec3(n),cabin*vec3(f)
end
local function target(vehicle,p,origin,inverse,dt,motionDt)
  if not p or p.resting then return end
  -- Ease only calibration offsets, in prop-local coordinates. The native
  -- pedal motion and chassis movement remain exact, with no world-space lag.
  local calibration=calibration(p,dt)
  local contact=calibration and valid(calibration.contact) and calibration.contact or p.contact
  if not valid(contact) then return end
  -- Resolve fresh native handles; a reset may reuse the ID with a new prop.
  local pivot,rotation,obj
  if p.target then
    pivot,rotation=picker.frame(vehicle,p.target)
    if not pivot then return end
    if p.inputPid~=nil then obj=vehicle:getProp(p.inputPid) end
  else
    obj=vehicle:getProp(p.pid)
    if not obj then return end
    local live=obj:getLiveTransformWorld()
    pivot=live:getColumn(3)
    if pivot:squaredLength()<.0001 then return end -- replay/spawn placeholder
    rotation=quat(live:toQuatF())
  end
  local position=pivot+rotation*vec3(contact.position)
  local normal,forward=rotation*vec3(contact.normal),rotation*vec3(contact.forward)
  if p.signal=='clutch' then
    if settings.selected()then p.motion=nil
    else position,normal,forward=clutchMotion(p,position,normal,forward,quatFromDir(-vehicle:getDirectionVector(),vehicle:getDirectionVectorUp()),motionDt)end
  end
  position=position+vehicle:getPosition();normal,forward=inverse*normal,inverse*forward
  local localPosition=inverse*(position-origin)
  local point={localPosition.x,localPosition.y,localPosition.z}
  local facing,along=unit({normal.x,normal.y,normal.z}),unit({forward.x,forward.y,forward.z})
  -- Broken/missing vehicle meshes can expose invalid live transforms. Keep
  -- that foot resting rather than passing NaNs into the shared character.
  if not vector(point) or not facing or not along or math.abs(dot(facing,along))>.95 then return end
  local value=require('hotw/propSignals').getValue(vehicle,obj,p.signal or 'throttle') or 0
  local pad=M.adjust({position=point,
    normal=facing,forward=along,
    value=math.max(0,math.min(1,value)),mesh=p.mesh},calibration)
  pad.calibrated=calibration and calibration.custom==true
  -- Shoe calibration can turn the accelerator foot diagonally. That is not
  -- the physical pedal's length axis: using it for the heel contact pulls
  -- the heel back under the brake instead of swinging it onto the throttle.
  local surface=valid(p.contact) and p.contact or p.fallback
  if surface then
    local f=inverse*(rotation*vec3(surface.forward))
    pad.surfaceForward=unit({f.x,f.y,f.z})
  end
  -- Keep the unedited surface separately, so Reset and opening the editor
  -- use the same automatic stance without incorporating saved offsets.
  local automatic
  if valid(p.contact) then
    local base=p.hasDefault and p.poseContact or p.contact
    local v=inverse*(pivot+vehicle:getPosition()+rotation*vec3(base.position)-origin)
    local n=inverse*(rotation*vec3(base.normal));local f=inverse*(rotation*vec3(base.forward))
    automatic={position={v.x,v.y,v.z},normal={n.x,n.y,n.z},forward={f.x,f.y,f.z}}
  end
  local axes={}
  for i=0,2 do
    local v=inverse*(rotation*vec3(i==0 and 1 or 0,i==1 and 1 or 0,i==2 and 1 or 0))
    axes[i+1]={v.x,v.y,v.z}
  end
  p.bodyRotation={axes[1][1],axes[2][1],axes[3][1],axes[1][2],axes[2][2],axes[3][2],axes[1][3],axes[2][3],axes[3][3]}
  return pad,automatic
end
-- A common heel support behind the brake makes accelerating a diagonal
-- turn of the toe, rather than a parallel translation of the whole boot.
-- A wide/high pedal may require a small heel shift: toe contact wins over
-- stretching the shoe. Pitch always leaves the heel behind the toe.
function M.pivot(throttle,brake,up,front,length)
  up=unit(up);front=unit(m.sub(front,m.scale(up,dot(front,up))))
  local side=unit(cross(front,up))
  local function inclination(pad)
    return math.asin(math.max(math.sin(math.rad(15)),math.min(math.sin(math.rad(80)),dot(unit(pad.forward),up))))
  end
  local pitch=inclination(brake)
  local straight=m.add(m.scale(front,math.cos(pitch)),m.scale(up,math.sin(pitch)))
  local heel=m.sub(brake.position,m.scale(straight,length))
  for _,pad in ipairs({throttle,brake}) do
    local delta=m.sub(pad.position,heel)
    -- A fixed heel can demand 60-90 degrees of yaw on a short shoe or wide
    -- pedalbox. Allow support to slide instead of forcing that rotation.
    -- This 25-degree visual limit is a mod tuning choice, not a universal
    -- anatomical threshold. Each pedal retains its live inclination.
    local yaw=pad==brake and 0 or math.atan2(dot(delta,side),dot(delta,front))
    yaw=math.max(-math.rad(25),math.min(math.rad(25),yaw))
    local along=m.add(m.scale(front,math.cos(yaw)),m.scale(side,math.sin(yaw)))
    local angle=inclination(pad)
    local direction=m.add(m.scale(along,math.cos(angle)),m.scale(up,math.sin(angle)))
    -- Do not flatten the leg/foot to match a pedal face: the ball of the
    -- sole touches the pad while the heel remains on its shared support.
    local normal=direction and unit(m.sub(up,m.scale(direction,dot(up,direction))))
    if direction and normal then pad.forward,pad.normal=direction,normal;pad.heelPivot=heel end
  end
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
  local editing=settings.selected()
  local props=binding.props
  if editing then
    local point,changed=picker.pending(data,editing,player)
    if changed then
      local pending=binding.preview
      if not pending or pending.signal~=editing or pending.point~=point then
        local throttle,brake,clutch=binding.throttle,binding.brake,binding.clutch
        if editing=='throttle' then throttle=point
        elseif editing=='brake' then brake=point
        else clutch=point end
        local p=select(vehicle,data,throttle,brake,clutch)[editing]
        if p then p.preview=true end
        pending={signal=editing,point=point,prop=p}
        binding.preview=pending
      end
      props={throttle=props.throttle,brake=props.brake,clutch=props.clutch}
      props[editing]=pending.prop
    end
  else binding.preview=nil end
  local replay=core_replay and core_replay.state
  if replay and replay.state=='playback' then
    local time=replay.framePositionSeconds or replay.positionSeconds
    if finite(time) then
      local elapsed=binding.replayTime and time-binding.replayTime
      if binding.replayFile~=replay.loadedFile or not elapsed or elapsed<0 or elapsed>.25 then
        binding.mix,binding.transfer,binding.heelToe,binding.heelToeActive=nil,nil,nil,nil
        for _,p in pairs(binding.props) do p.smooth=nil;p.motion=nil end
      else dt=elapsed end
      binding.replayTime,binding.replayFile=time,replay.loadedFile
    end
  else binding.replayTime,binding.replayFile=nil,nil end
  dt=math.max(0,math.min(.25,dt or 0))
  dtReal=math.max(0,math.min(.25,dtReal or dt))
  local pads,automatic={},{}
  for signal,p in pairs(props) do pads[signal],automatic[signal]=target(vehicle,p,origin,inverse,dtReal,dt) end
  if automatic.throttle and automatic.brake and not (props.throttle.hasDefault or props.brake.hasDefault) then
    local up=inverse*vehicle:getDirectionVectorUp();local front=inverse*vehicle:getDirectionVector()
    M.pivot(automatic.throttle,automatic.brake,{up.x,up.y,up.z},{front.x,front.y,front.z},soleLength)
  end
  for signal,pad in pairs(automatic) do
    local p=props[signal]
    if not p.hasDefault then
      local inverseRotation=m.inverse(p.bodyRotation)
      p.poseContact={position={unpack(p.contact.position)},normal=m.apply(inverseRotation,pad.normal),forward=m.apply(inverseRotation,pad.forward)}
    end
    if pads[signal] and not pads[signal].calibrated then
      pads[signal].normal,pads[signal].forward=pad.normal,pad.forward
      pads[signal].heelPivot=pad.heelPivot
    end
  end
  local throttle,brake=pads.throttle,pads.brake
  local desired=brake and ((brake.value>(binding.braking and .01 or .03)) or not throttle) or false
  binding.braking=desired
  -- Selecting a pedal uses the same transfer as driving; leaving the editor
  -- also returns smoothly to the pedal selected by the vehicle's input.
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
  -- Both native pedal values are available in driving and replay. Keep the
  -- brake-toe transfer above, and smoothly turn its heel toward the throttle.
  -- Editors must still show the selected pedal's independent calibration.
  local both=not editing and throttle and brake and desired and
    throttle.value>(binding.heelToeActive and .01 or .03)
  binding.heelToeActive=not not both
  local heelGoal=both and 1 or 0
  local heelToe=binding.heelToe
  if not heelToe then heelToe={weight=0,from=0,goal=heelGoal,elapsed=0};binding.heelToe=heelToe end
  if heelToe.goal~=heelGoal then heelToe.from=heelToe.weight;heelToe.goal=heelGoal;heelToe.elapsed=0 end
  heelToe.elapsed=math.min(.18,heelToe.elapsed+(editing and dtReal or dt))
  heelToe.weight=heelToe.from+(heelGoal-heelToe.from)*ease(heelToe.elapsed/.18)
  if right and throttle and brake and heelToe.weight>1e-7 and not editing then
    right.heelToe={position=throttle.position,forward=throttle.surfaceForward or throttle.forward,weight=heelToe.weight*binding.mix}
  end
  return {L=pads.clutch,R=right,pads=pads,braking=desired,hasClutch=binding.hasClutch}
end
M.candidate=candidate
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
