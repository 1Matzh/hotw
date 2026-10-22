-- Imported joint deltas layered over steering, with live lever contact IK.
local M={}
local m=require('hotw/clipIK').rigMath
local clips
local identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local channels={L={},R={}}
local vehicleId,binding,leaseTime
local observerLoaded=false
local leverSide='R'
local sequentialLever=false
local hasPaddles=false
local eventCount=0
local target=require('hotw/shifterTarget')
local leverSettings=require('hotw/leverSettings')
local previewActive=false
local function smooth(x) x=math.max(0,math.min(1,x));return x*x*(3-2*x) end
function M.reset()
  for _,side in ipairs({'L','R'}) do local c=channels[side];c.clip=nil;c.pending=nil;c.time=0 end
  vehicleId,binding,leaseTime=nil,nil,nil
  observerLoaded=false
  target.reset();channels.target=nil;channels.contactError=nil
  channels.rawTarget=nil;channels.handRotation=nil;channels.up=nil;channels.gripRotation=nil
  leverSettings.detach();previewActive=false
end
function M.event(id,kind,direction)
  if id~=vehicleId or (direction~=1 and direction~=-1) then return end
  if kind~='lever' and kind~='paddle' and kind~='sequential' then return end
  if kind=='sequential' then kind=(sequentialLever or not hasPaddles) and 'lever' or 'paddle' end
  if kind=='paddle' and (sequentialLever or (not hasPaddles and target.isPresent())) then kind='lever' end
  if kind=='lever' and not target.isPresent() then return end
  eventCount=eventCount+1
  local side=kind=='lever' and leverSide or (direction>0 and 'R' or 'L')
  local c=channels[side]
  -- Coalesce repeated events while this hand is busy, rather than snapping
  -- its current pose back to the first frame or accumulating a long queue.
  if c.clip then c.pending=kind;return end
  c.clip=kind=='lever' and 'lever' or (side=='R' and 'up' or 'down')
  channels.contactError=nil
  c.time=0;c.duration=kind=='lever' and .72 or .24
end
function M.bind(vehicle,data,wheelOrigin)
  local id=vehicle:getID()
  if vehicleId~=id or binding~=data then
    M.reset();vehicleId=id;binding=data;leaseTime=0
    local right=vehicle:getDirectionVector():cross(vehicle:getDirectionVectorUp())
    local best,score
    sequentialLever=false
    hasPaddles=false
    for _,p in pairs(data.props or {}) do
      local name=(p.originalMesh or p.mesh or ''):lower()
      if not p.disabled and not p.hidden and name:find('paddle',1,true) then hasPaddles=true end
      if not p.disabled and not p.hidden and p.pid and not name:find('paddle',1,true) then
        if p.func=='sequentialLeverY' then sequentialLever=true end
        local rank=(p.func=='sequentialLeverY' or (p.func or ''):match('^hPatternAxis[XY]$')) and 3
          or (name:find('shifter',1,true) or name:find('gearlever',1,true) or name:find('gear_lever',1,true)) and 2
          or ((p.func or ''):match('^gear_[xy]$') and 1 or nil)
        if rank and (not score or rank>score) then
          local prop=vehicle:getProp(p.pid)
          if prop then best=prop:getLiveTransformWorld():getColumn(3)+vehicle:getPosition();score=rank end
        end
      end
    end
    for _,controller in pairs(data.controller or {}) do
      if controller.fileName=='propAnimation/sequentialLever' then sequentialLever=true end
    end
    -- If a mod supplies no lever prop, infer the centre-console side from
    -- the driver's wheel position. It is a fallback, not an IK target.
    local offset=(best or vehicle:getPosition())-wheelOrigin
    target.bind(data)
    local contact=target.position(vehicle)
    if contact then offset=contact-wheelOrigin end
    leverSide=offset:dot(right)<0 and 'L' or 'R'
    leverSettings.bind(target.key(),id,leverSide)
  end
  if leaseTime<=0 then
    local command="if extensions.hotw_shiftEvents then extensions.hotw_shiftEvents.renew() end"
    if not observerLoaded then command="extensions.load('hotw_shiftEvents'); "..command;observerLoaded=true end
    vehicle:queueLuaCommand(command)
    leaseTime=2
  end
end
local function euler(v)
  local a,b,c=math.rad(v[1]),math.rad(v[2]),math.rad(v[3])
  local sa,ca,sb,cb,sc,cc=math.sin(a),math.cos(a),math.sin(b),math.cos(b),math.sin(c),math.cos(c)
  return {cc*cb,cc*sb*sa-sc*ca,cc*sb*ca+sc*sa,sc*cb,sc*sb*sa+cc*ca,sc*sb*ca-cc*sa,-sb,cb*sa,cb*ca}
end
function M.updateTarget(vehicle,origin,inverse,cabin)
  channels.target=nil
  local debug=require('hotw/uiSettings').get().debug.enabled
  if channels.L.clip~='lever' and channels.R.clip~='lever' and not debug then return end
  local point=target.position(vehicle)
  if point then
    point=inverse*(point-origin)
    channels.rawTarget={point.x,point.y,point.z}
    local axes={}
    for i=0,2 do axes[i+1]=inverse*cabin:getColumn(i) end
    local basis={axes[1].x,axes[2].x,axes[3].x,axes[1].y,axes[2].y,axes[3].y,axes[1].z,axes[2].z,axes[3].z}
    local settings=leverSettings.current()
    channels.target=m.add(channels.rawTarget,m.apply(basis,settings.position))
    channels.handRotation=m.mul(m.mul(basis,euler(settings.rotation)),m.inverse(basis))
    channels.gripRotation=settings.gripRotation
    local up=axes[3]
    channels.up={up.x,up.y,up.z}
  end
end
function M.step(dt,editing)
  dt=math.max(0,math.min(dt or 0,.1))
  leaseTime=(leaseTime or 0)-dt
  if leverSettings.editing() then
    for _,s in ipairs({'L','R'}) do channels[s].clip=nil;channels[s].pending=nil end
    local c=channels[leverSide];c.clip='lever';c.time=.36;c.duration=.72
    previewActive=true;return channels
  elseif previewActive then
    previewActive=false
    local c=channels[leverSide];c.time=(c.duration or .72)*.76
  end
  for _,side in ipairs({'L','R'}) do
    local c=channels[side]
    if editing then c.clip=nil;c.pending=nil end
    if c.clip then
      c.time=c.time+dt
      if c.time>=c.duration then
        local pending=c.pending;c.clip=nil;c.pending=nil
        if pending then
          c.clip=pending=='lever' and 'lever' or (c==channels.R and 'up' or 'down')
          c.time=0;c.duration=pending=='lever' and .72 or .24
        end
      end
    end
  end
  return channels
end
local function prepare(spec)
  clips=clips or assert(jsonReadFile('/hotw/rigged/shifts.json')).clips
  if spec.shiftRest then return end
  spec.shiftRest={};spec.shiftBuffers={};spec.shiftResult={}
  spec.shiftGoals={};spec.gripFrames={}
  spec.shiftScratch={a={},b={},next={},inverse={},delta={},axis={},turn={},rotation={}}
  spec.shiftPair={{}};spec.shiftSample={};spec.shiftLocal={};spec.shiftDelta={}
  for _,clip in pairs(clips) do
    if not clip.wrapped then clip.wrapped={};for name,values in pairs(clip.joints) do clip.wrapped[name]={values} end end
  end
  for i,b in ipairs(spec.nodes) do
    spec.shiftRest[i]=b.parent>0 and m.relative(spec.rest[b.parent],spec.rest[i]) or spec.rest[i]
    spec.shiftBuffers[i]={}
    spec.shiftResult[i]={}
    spec.shiftGoals[i]={}
  end
  -- Reflection in the driver's sagittal plane, derived from the rig itself.
  local n=spec.lateral;spec.shiftMirror={}
  for r=1,3 do for c=1,3 do spec.shiftMirror[(r-1)*3+c]=(r==c and 1 or 0)-2*n[r]*n[c] end end
end
local function blend(spec,a,b,weight,out)
  local values=spec.shiftPair[1]
  for n=1,16 do values[n]=a[n];values[n+16]=b[n] end
  return m.sample(spec.shiftPair,1,2,weight,out,spec.shiftScratch)
end
local function counterpart(name)
  if name:match('_L$') then return name:gsub('_L$','_R') end
  if name:find('HAND_L_',1,true) then return (name:gsub('HAND_L_','HAND_R_')) end
  local prefix,digit=name:match('^(DRIVER:HAND_%a+)([123])$')
  return prefix and prefix..tostring(tonumber(digit)+3) or name
end
function M.gripOffset(spec,side)
  local hand=spec.names['DRIVER:RIG_HAND_'..side]
  local middle=spec.names['DRIVER:HAND_Middle'..(side=='R' and '4' or '1')]
  return m.scale(m.pos(m.relative(spec.rest[hand],spec.rest[middle])),.65)
end
local function dot(a,b)return a[1]*b[1]+a[2]*b[2]+a[3]*b[3]end
local function cross(a,b)return {a[2]*b[3]-a[3]*b[2],a[3]*b[1]-a[1]*b[3],a[1]*b[2]-a[2]*b[1]}end
local function unit(v)return m.scale(v,1/math.max(1e-9,m.length(v)))end
local function gripBasis(forward,thumb)
  local z=m.scale(unit(forward),-1)
  local y=unit(m.sub(thumb,m.scale(z,dot(thumb,z))))
  local x=unit(cross(y,z))
  return {x[1],y[1],z[1],x[2],y[2],z[2],x[3],y[3],z[3]}
end
local function gripFrame(spec,side)
  if spec.gripFrames[side] then return spec.gripFrames[side] end
  local h=spec.rest[spec.names['DRIVER:RIG_HAND_'..side]]
  local suffix=side=='R' and '4' or '1'
  local index=spec.rest[spec.names['DRIVER:HAND_Index'..suffix]]
  local pinkie=spec.rest[spec.names['DRIVER:HAND_Pinkie'..suffix]]
  local across=m.apply(m.inverse(m.rot(h)),m.sub(m.pos(index),m.pos(pinkie)))
  spec.gripFrames[side]=m.inverse(gripBasis(M.gripOffset(spec,side),across))
  return spec.gripFrames[side]
end
-- Local grip axes: X bends up/down, Y is thumb-up, -Z is finger-forward.
-- Compose yaw, pitch and axial roll without ever extracting Euler angles.
function M.gripRotation(v)
  return m.mul(m.mul(euler({0,v[3],0}),euler({v[1],0,0})),euler({0,0,v[2]}))
end
local function reach(spec,out,side,point,weight,up,adjustment,gripAdjustment)
  if weight<=1e-8 then return end
  local u=spec.names['DRIVER:RIG_Arm_'..side]
  local f=spec.names['DRIVER:RIG_ForeArm_'..side]
  local h=spec.names['DRIVER:RIG_HAND_'..side]
  local a,b,c=out[u],out[f],out[h]
  local s,e,w=m.pos(a),m.pos(b),m.pos(c)
  local upper=m.length(m.sub(m.pos(spec.rest[f]),m.pos(spec.rest[u])))
  local lower=m.length(m.sub(m.pos(spec.rest[h]),m.pos(spec.rest[f])))
  -- Keep the bend below the shoulder and slightly outside the torso. The
  -- steering clip's pole is not a valid pole for a console-level contact.
  local pole=m.add(s,{side=='R' and -.08 or .08,.1,-.28})
  local solve=require('hotw/fullBodyRig').solveArmElbow
  local hint=solve(s,s,pole,point,upper,lower)
  up=up or {0,0,1}
  local forward=m.sub(point,hint)
  if m.length(cross(forward,up))<1e-5 then forward={0,-1,0} end
  local basis=gripBasis(forward,up)
  -- Preserve early 0.4 cabin-space calibrations as a base, adding edits in
  -- the grip's anatomical frame rather than mislabelled cabin Euler axes.
  if adjustment then basis=m.mul(adjustment,basis) end
  if gripAdjustment then basis=m.mul(basis,M.gripRotation(gripAdjustment)) end
  local rotation=m.mul(basis,gripFrame(spec,side))
  local desiredHand=blend(spec,c,m.matrix(rotation,w),weight,spec.shiftLocal)
  rotation=m.rot(desiredHand)
  local desired=m.sub(point,m.apply(rotation,M.gripOffset(spec,side)))
  local wrist=m.add(w,m.scale(m.sub(desired,w),weight))
  local elbow=solve(s,s,pole,wrist,upper,lower)
  elbow=m.add(e,m.scale(m.sub(elbow,e),weight))
  local upperTurn=m.between(m.sub(e,s),m.sub(elbow,s))
  local lowerTurn=m.between(m.sub(w,e),m.sub(wrist,elbow))
  -- The glove is weighted to ForeArm, ForeArm_END and HAND. Turning only
  -- HAND pinches/collapses it. Carry axial roll into the forearm while
  -- preserving its elbow-to-wrist direction and the exact palm contact.
  local fore=m.mul(rotation,m.rot(m.relative(spec.rest[h],spec.rest[f])))
  local localAxis=m.apply(m.inverse(m.rot(spec.rest[f])),m.sub(m.pos(spec.rest[h]),m.pos(spec.rest[f])))
  fore=m.mul(m.between(m.apply(fore,localAxis),m.sub(wrist,elbow)),fore)
  local oldFore=m.mul(lowerTurn,m.rot(b))
  fore=m.rot(blend(spec,m.matrix(oldFore,elbow),m.matrix(fore,elbow),weight,spec.shiftDelta))
  local handTurn=m.mul(rotation,m.inverse(m.rot(c)))
  local newHand=m.matrix(rotation,wrist)
  for i,bone in ipairs(spec.nodes) do
    if spec.sides[i]==side then
      if i==u then out[i]=m.matrix(m.mul(upperTurn,m.rot(a)),s)
      elseif i==f then out[i]=m.matrix(fore,elbow)
      elseif i<h then
        local helper=m.compose(newHand,m.relative(c,out[i]))
        -- Keep the cuff helper on the forearm, not orbiting the wrist when
        -- the grip pitches. Its orientation still blends into the hand.
        local along=m.pos(m.relative(b,out[i]))
        out[i]=m.matrix(m.rot(helper),m.add(elbow,m.apply(fore,along)))
      else out[i]=m.matrix(m.mul(handTurn,m.rot(out[i])),m.add(wrist,m.apply(handTurn,m.sub(m.pos(out[i]),w)))) end
    end
  end
end
function M.apply(spec,out,state,workspace)
  if not state or (not state.L.clip and not state.R.clip) then return end
  prepare(spec)
  for _,side in ipairs({'R','L'}) do
    local c=state[side]
    if c.clip then
      local clip=clips[c.clip];local phase=math.min(1,c.time/c.duration)
      local weight=smooth(phase/.2)*smooth((1-phase)/.25)
      local sourceSide=c.clip=='lever' and 'R' or side
      local buffers=spec.shiftBuffers
      for i,b in ipairs(spec.nodes) do
        if spec.sides[i]==sourceSide then
          local values=clip.wrapped[b.name]
          local delta=values and m.sample(values,1,clip.frames,phase,spec.shiftSample,spec.shiftScratch) or identity
          if c.clip=='lever' then
            local localPose=m.compose(spec.shiftRest[i],delta,spec.shiftLocal)
            buffers[i]=m.compose(spec.sides[b.parent]==sourceSide and buffers[b.parent] or spec.rest[b.parent],localPose,buffers[i])
          else
            -- Only the finger chains change. Preserve live wrist contact,
            -- including steering regrips and the player's calibration.
            local parent=out[b.parent]
            local localPose=m.relative(parent,out[i],spec.shiftLocal)
            local blended=blend(spec,identity,delta,weight,spec.shiftDelta)
            localPose=m.compose(localPose,blended,spec.shiftSample)
            buffers[i]=m.compose(spec.sides[b.parent]==side and buffers[b.parent] or parent,localPose,buffers[i])
          end
        end
      end
      for i,b in ipairs(spec.nodes) do
        if spec.sides[i]==side then
          local target
          if c.clip~='lever' then target=buffers[i]
          elseif side=='R' then target=buffers[i]
          else
            local j=spec.names[counterpart(b.name)]
            if j then
              local reflection=spec.shiftMirror
              local rotation=m.mul(m.mul(reflection,m.mul(m.rot(buffers[j]),m.inverse(m.rot(spec.rest[j])))),reflection)
              target=m.matrix(m.mul(rotation,m.rot(spec.rest[i])),m.add(m.pos(spec.rest[i]),m.apply(reflection,m.sub(m.pos(buffers[j]),m.pos(spec.rest[j])))))
            end
          end
          if target then
            local goal=spec.shiftGoals[i];for n=1,16 do goal[n]=target[n] end
          end
        end
      end
      local hand=spec.names['DRIVER:RIG_HAND_'..side]
      local liveHand=out[hand]
      for i,b in ipairs(spec.nodes) do
        if spec.sides[i]==side then
          local target=spec.shiftGoals[i]
          if c.clip=='lever' and state.target then
            if i<hand then target=out[i]
            else target=m.compose(liveHand,m.relative(spec.shiftGoals[hand],target)) end
          end
          if target then
            if c.clip=='lever' then
              target=blend(spec,out[i],target,weight,spec.shiftResult[i])
            end
            -- Do not mutate spec.rest or cached authored steering matrices.
            out[i]=workspace and target or {unpack(target)}
          end
        end
      end
      if c.clip=='lever' and state.target then
        reach(spec,out,side,state.target,weight,state.up,state.handRotation,state.gripRotation)
        if weight>=1-1e-8 then
          local hand=out[spec.names['DRIVER:RIG_HAND_'..side]]
          state.contactError=m.length(m.sub(m.add(m.pos(hand),m.apply(m.rot(hand),M.gripOffset(spec,side))),state.target))
        end
      end
    end
  end
end
function M.diagnostics() return {vehicleId=vehicleId,leverSide=leverSide,sequentialLever=sequentialLever,hasPaddles=hasPaddles,events=eventCount,left=channels.L.clip,right=channels.R.clip,target=target.diagnostics(),contact=channels.target,contactError=channels.contactError} end
return M
