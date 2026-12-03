-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Imported joint deltas layered over steering, with live lever contact IK.
local function newInstance(require,player)
local M={}
local m=require('hotw/clipIK').rigMath
local clips
local identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local function loadPoses()
  if clips then return end
  local data=assert(jsonReadFile('/hotw/motion/shifts.json'))
  clips=data.clips
end
local channels={L={},R={}}
local vehicleId,binding,leaseTime
local observerLoaded=false
local leverSide='R'
local sequentialLever=false
local hasPaddles=false
function M.hasPaddles() return hasPaddles end
local hasClutch=false
local eventCount=0
local target=require('hotw/shifterTarget')
local picker=require('hotw/targetPicker')
local manualTarget,manualSide
local leverSettings=require('hotw/leverSettings')
local previewActive=false
local animationEnabled=true
local relaxedSetting
local replay=require('hotw/replayShifts')
local curlAngles={12,28,18}
-- Give authored wrist/finger motion time to read at normal playback speed.
local reachDuration,returnDuration=.22,.28
M.leverTiming={reach=reachDuration,hold=.18,release=returnDuration}
local function smooth(x) x=math.max(0,math.min(1,x));return x*x*(3-2*x) end
function M.reset()
  require('hotw/paddleProps').reset()
  for _,side in ipairs({'L','R'}) do local c=channels[side];for key in pairs(c)do c[key]=nil end;c.time=0 end
  vehicleId,binding,leaseTime=nil,nil,nil
  observerLoaded=false
  hasClutch=false
  target.reset();channels.target=nil;channels.contactError=nil;channels.reachLimited=nil;channels.reachError=nil
  channels.rawTarget=nil;channels.handRotation=nil;channels.up=nil;channels.gripRotation=nil;channels.closure=nil;channels.column=nil
  leverSettings.detach();previewActive=false
  relaxedSetting=nil
  replay.reset()
end
local function startLever(c,token)
  local from=c.clip=='lever'and(c.weight or 0)or 0
  local transition=c.clip=='lever'and(c.transition or from)or 0
  c.clip='lever';c.pending=nil;c.time=0;c.duration=reachDuration+.18+returnDuration;c.stage='reach'
  c.elapsed=0;c.from=from;c.weight=from;c.posePhase=.5;c.holdLeft=.18;c.age=0;c.token=token
  c.transition=transition;c.transitionFrom=transition
  c.preparing=nil;c.prepareLease=nil;c.prepareRenewed=nil;c.relaxed=nil
end
local function startPaddle(c,side)
  c.clip=side=='R'and'up'or'down';c.time=0;c.duration=.42
  c.stage=nil;c.weight=nil;c.posePhase=nil;c.token=nil;c.pending=nil
  c.transition=nil;c.transitionFrom=nil
  c.preparing=nil;c.prepareLease=nil;c.prepareRenewed=nil;c.relaxed=nil
end
local function event(id,kind,direction,token,phase)
  if not animationEnabled then return end
  if id~=vehicleId or (direction~=1 and direction~=-1) then return end
  if kind~='lever' and kind~='paddle' and kind~='sequential' then return end
  if kind=='sequential' then kind=(sequentialLever or not hasPaddles) and 'lever' or 'paddle' end
  if kind=='paddle' and (sequentialLever or (not hasPaddles and target.isPresent())) then kind='lever' end
  if kind=='lever' and not target.isPresent() then return end
  local side=kind=='lever' and leverSide or (direction>0 and 'R' or 'L')
  local c=channels[side]
  if phase=='prepare' then
    if kind~='lever' then return end
    if token and c.lastToken==token then
      if c.clip=='lever'and c.token==token then c.preparing=true;c.prepareLease=.3;c.prepareRenewed=true;c.holdLeft=.18 end
      return
    end
    c.lastToken=token;eventCount=eventCount+1;channels.contactError=nil
    startLever(c,token);c.preparing=true;c.prepareLease=.3;c.prepareRenewed=true
    return
  end
  if phase and phase~='begin' then
    if kind=='lever' and c.clip=='lever'and c.token==token then
      if c.preparing then c.preparing=nil;c.age=0 end
      if phase=='end'then c.holdLeft=math.min(c.holdLeft or .12,.12)
      else c.holdLeft=.18 end
    end
    return
  end
  if token and c.lastToken==token then return end
  c.lastToken=token;eventCount=eventCount+1
  if kind=='lever' then
    channels.contactError=nil
    if c.clip=='lever'and c.stage~='return'and c.stage~='editor'then
      c.holdLeft=.18;c.token=token;c.age=0
    else startLever(c,token)end
    return
  end
  -- Coalesce repeated events while this hand is busy, rather than snapping
  -- its current pose back to the first frame or accumulating a long queue.
  if c.clip then
    c.pending=kind
    if c.stage=='relaxed'then c.stage='return';c.elapsed=0;c.from=c.weight or 1;c.transitionFrom=c.transition or 1 end
    return
  end
  startPaddle(c,side)
  channels.contactError=nil
end
function M.event(id,kind,direction,token,phase)
  if not replay.active()then event(id,kind,direction,token,phase)end
end
local function replayEvent(kind,direction,token,phase)event(vehicleId,kind,direction,token,phase)end
function M.bind(vehicle,data,wheelOrigin,clutch,handbrake)
  local id=vehicle:getID()
  local manual,assignedSide=picker.get(data,'lever')
  if vehicleId~=id or binding~=data or manualTarget~=manual or manualSide~=assignedSide then
    M.reset();vehicleId=id;binding=data;leaseTime=0
    manualTarget,manualSide=manual,assignedSide
    local right=vehicle:getDirectionVector():cross(vehicle:getDirectionVectorUp())
    local best,score
    sequentialLever=false
    hasPaddles=false
    for _,p in pairs(data.props or {}) do
      local name=(p.hotwPaddleSource or p.originalMesh or p.mesh or ''):lower()
      if not p.disabled and not p.hidden and (p.hotwPaddleSide or name:find('paddle',1,true)) then hasPaddles=true end
      if not p.disabled and not p.hidden and p.pid and not name:find('paddle',1,true) then
        if p.func=='sequentialLeverY' then sequentialLever=true end
        local rank=(p.func=='sequentialLeverY' or (p.func or ''):match('^hPatternAxis[XY]$')) and 3
          or (name:find('shifter',1,true) or name:find('gearlever',1,true) or name:find('gear_lever',1,true)) and 2
          or ((p.func or ''):match('^gear_[xy]$') and 1 or nil)
        if rank and (not score or rank>score) then
          local prop=vehicle:getProp(p.pid)
          if prop then
            local p=prop:getLiveTransformWorld():getColumn(3)
            if p and p.x==p.x and p.y==p.y and p.z==p.z and math.abs(p.x)<100 and math.abs(p.y)<100 and math.abs(p.z)<100 then best=p+vehicle:getPosition();score=rank end
          end
        end
      end
    end
    for _,controller in pairs(data.controller or {}) do
      if controller.fileName=='propAnimation/sequentialLever' then sequentialLever=true end
    end
    -- If a mod supplies no lever prop, infer the centre-console side from
    -- the driver's wheel position. It is a fallback, not an IK target.
    local offset=(best or vehicle:getPosition())-wheelOrigin
    target.bind(data,vehicle,manual)
    local contact=target.position(vehicle)
    if contact then offset=contact-wheelOrigin end
    leverSide=assignedSide or (offset:dot(right)<0 and 'L' or 'R')
    leverSettings.bind(target.key(),id,leverSide)
    replay.bind(vehicle,data)
  end
  if clutch~=nil and hasClutch~=(clutch==true)then hasClutch=clutch==true;leaseTime=0 end
  if not replay.active()and leaseTime<=0 then
    local command="if extensions.hotw_shiftEvents then extensions.hotw_shiftEvents.renew("..tostring(hasClutch)..","..tostring(handbrake==true)..") end"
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
function M.setLeverContact(state,point,origin,inverse,cabin,settings)
  state.target=nil
  if not point then return end
  point=inverse*(point-origin)
  state.rawTarget={point.x,point.y,point.z}
  local x,y,z=inverse*cabin:getColumn(0),inverse*cabin:getColumn(1),inverse*cabin:getColumn(2)
  local basis={x.x,y.x,z.x,x.y,y.y,z.y,x.z,y.z,z.z}
  state.target=m.add(state.rawTarget,m.apply(basis,settings.position))
  local rotation,grip=settings.rotation,settings.gripRotation
  -- Preserve the original cabin pitch/yaw and interpret stored Y as roll.
  state.handRotation=m.mul(m.mul(basis,euler({rotation[1],0,rotation[3]})),m.inverse(basis))
  state.gripRotation=(grip or rotation[2]~=0) and {grip and grip[1]or 0,(grip and grip[2]or 0)+rotation[2],grip and grip[3]or 0}or nil
  state.closure=settings.closure or 0
  state.up={z.x,z.y,z.z}
end
function M.updateTarget(vehicle,origin,inverse,cabin)
  channels.target=nil
  local debug=require('hotw/uiSettings').get().debug.enabled
  if channels.L.clip~='lever' and channels.R.clip~='lever' and not debug then return end
  local preview=leverSettings.editing() and picker.pending(binding,'lever',player)
  local point=preview and picker.position(vehicle,preview) or target.position(vehicle)
  M.setLeverContact(channels,point,origin,inverse,cabin,leverSettings.current())
  channels.column=not preview and target.isColumn()
end
function M.step(dt,editing,enabled,relaxed,hornActive)
  if enabled~=nil then animationEnabled=enabled~=false end
  local discontinuity
  dt,discontinuity=replay.update(dt or 0,replayEvent)
  if discontinuity then
    for _,c in pairs({channels.L,channels.R})do for k in pairs(c)do c[k]=nil end;c.time=0 end
    observerLoaded=false;leaseTime=0
  end
  dt=math.max(0,math.min(dt or 0,replay.active()and .5 or .1))
  for index=1,2 do
    local c=index==1 and channels.L or channels.R
    if c.prepareRenewed and c.preparing then c.prepareLease=math.max(.3,dt+.1)end
    c.prepareRenewed=nil
  end
  leaseTime=(leaseTime or 0)-dt
  if leverSettings.editing() then
    for _,s in ipairs({'L','R'}) do channels[s].clip=nil;channels[s].pending=nil end
    local c=channels[leverSide];c.clip='lever';c.time=.36;c.duration=.72;c.stage='editor';c.weight=1;c.posePhase=.5
    c.transition=1
    previewActive=true;return channels
  elseif previewActive then
    previewActive=false
    local c=channels[leverSide];c.stage='return';c.elapsed=0;c.from=c.weight or 1
    c.transitionFrom=c.transition or 1
  end
  local resting=relaxed==true and not editing and target.isPresent()and not(hornActive and leverSide=='R')
  -- An explicit preference change must be visible in the paused settings
  -- menu. Simulation/replay time still controls every normal gesture.
  local instant=relaxedSetting~=(relaxed==true)and not editing
    and(dt<=1e-8 or(simTimeAuthority and simTimeAuthority.getPause and simTimeAuthority.getPause()))
  relaxedSetting=relaxed==true
  local rest=channels[leverSide]
  if resting and not rest.clip then
    startLever(rest);rest.stage='relaxed';rest.weight=0;rest.transition=0;rest.elapsed=0;rest.relaxed=true
  elseif not resting and rest.stage=='relaxed'then
    rest.stage='return';rest.elapsed=0;rest.from=rest.weight or 0;rest.transitionFrom=rest.transition or 0
  end
  if instant then
    if resting and rest.relaxed then
      rest.stage='relaxed';rest.elapsed=.4;rest.from=1;rest.weight=1;rest.transition=1;rest.transitionFrom=1
    elseif not resting and rest.relaxed then
      local pending=rest.pending
      rest.clip=nil;rest.stage=nil;rest.weight=nil;rest.posePhase=nil;rest.token=nil;rest.pending=nil
      rest.transition=nil;rest.transitionFrom=nil;rest.relaxed=nil
      if pending then startPaddle(rest,leverSide)end
    end
  end
  local remaining=dt
  repeat
  local step=math.min(remaining,.05);remaining=remaining-step
  for _,side in ipairs({'L','R'}) do
    local c=channels[side]
    if editing or(not animationEnabled and not c.relaxed)then c.clip=nil;c.pending=nil;c.stage=nil;c.weight=nil;c.posePhase=nil;c.token=nil;c.preparing=nil;c.prepareLease=nil;c.prepareRenewed=nil;c.transition=nil;c.transitionFrom=nil;c.relaxed=nil end
    if c.clip then
      if c.clip=='lever'and c.stage then
        c.elapsed=(c.elapsed or 0)+step;c.age=(c.age or 0)+step;c.time=c.time+step
        if c.preparing then
          c.prepareLease=(c.prepareLease or 0)-step
          if c.prepareLease<=0 then c.preparing=nil;c.holdLeft=0 end
        end
        if c.stage=='relaxed'then
          c.weight=c.from+(1-c.from)*smooth(c.elapsed/.4)
          c.transition=c.transitionFrom+(1-c.transitionFrom)*math.min(1,c.elapsed/.4)
        elseif c.stage=='reach'then
          c.weight=c.from+(1-c.from)*smooth(c.elapsed/reachDuration)
          c.transition=c.transitionFrom+(1-c.transitionFrom)*math.min(1,c.elapsed/reachDuration)
          if c.elapsed>=reachDuration then c.stage='hold';c.elapsed=0;c.weight=1;c.transition=1 end
        elseif c.stage=='hold'then
          if not c.preparing then
            c.holdLeft=c.holdLeft-step
            if c.holdLeft<=0 or c.age>2.5 then
              c.relaxed=resting and side==leverSide or nil
              c.stage=c.relaxed and 'relaxed'or'return';c.elapsed=0;c.from=1;c.transitionFrom=1
            end
          end
        elseif c.stage=='return'then
          c.weight=c.from*(1-smooth(c.elapsed/returnDuration))
          c.transition=c.transitionFrom*(1-math.min(1,c.elapsed/returnDuration))
          if c.elapsed>=returnDuration then
            local pending=c.pending
            c.clip=nil;c.stage=nil;c.weight=nil;c.posePhase=nil;c.token=nil;c.pending=nil
            c.transition=nil;c.transitionFrom=nil
            if pending then startPaddle(c,side)end
          end
        end
      else
      c.time=c.time+step
      if c.time>=c.duration then
        local pending=c.pending;c.clip=nil;c.pending=nil
        if pending then startPaddle(c,side)end
      end
      end
    end
  end
  until remaining<=0
  return channels
end
local function prepare(spec)
  loadPoses()
  if spec.shiftRest and spec.fingerChains and spec.fingerLinks then return end
  spec.shiftRest={};spec.shiftBuffers={};spec.shiftResult={}
  spec.shiftGoals={};spec.gripFrames={};spec.fingerResult={};spec.fingerChains={};spec.fingerLinks={L={},R={}}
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
    spec.fingerResult[i]={}
    local parent=spec.nodes[b.parent]
    if b.name:match('^motion%.%a+%.0[123]%.[LR]$')then
      local side=spec.sides[i]
      spec.fingerLinks[side][#spec.fingerLinks[side]+1]={index=i,parent=b.parent,child=parent and parent.name:match('^motion%.%a+%.0[123]%.[LR]$')~=nil,
        reference=m.pos(m.relative(spec.bind[b.parent],spec.bind[i])),localPose={},departure={},result={}}
    end
  end
  -- Reflection in the driver's sagittal plane, derived from the rig itself.
  local n=spec.lateral;spec.shiftMirror={}
  for r=1,3 do for c=1,3 do spec.shiftMirror[(r-1)*3+c]=(r==c and 1 or 0)-2*n[r]*n[c] end end
  for _,side in ipairs({'L','R'})do
    spec.fingerChains[side]={}
    for _,name in ipairs({'index','middle','ring','pinky'})do
      local chain={}
      for j=1,3 do chain[j]=assert(spec.names['motion.'..name..'.0'..j..'.'..side])end
      local last,previous=spec.bind[chain[3]],spec.bind[chain[2]]
      chain.tip=m.scale(m.apply(m.inverse(m.rot(last)),m.sub(m.pos(last),m.pos(previous))),.65)
      spec.fingerChains[side][#spec.fingerChains[side]+1]=chain
    end
  end
end
local function blend(spec,a,b,weight,out)
  local values=spec.shiftPair[1]
  for n=1,16 do values[n]=a[n];values[n+16]=b[n] end
  return m.sample(spec.shiftPair,1,2,weight,out,spec.shiftScratch)
end
local function counterpart(name)
  if name:match('%.L$')then return(name:gsub('%.L$','.R'))end
  if name:match('%.R$')then return(name:gsub('%.R$','.L'))end
  return name
end
function M.gripOffset(spec,side)
  local hand=spec.names['motion.hand.'..side]
  local middle=spec.names['motion.middle.01.'..side]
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
  local h=spec.rest[spec.names['motion.hand.'..side]]
  local index=spec.rest[spec.names['motion.index.01.'..side]]
  local pinkie=spec.rest[spec.names['motion.pinky.01.'..side]]
  local across=m.apply(m.inverse(m.rot(h)),m.sub(m.pos(index),m.pos(pinkie)))
  spec.gripFrames[side]=m.inverse(gripBasis(M.gripOffset(spec,side),across))
  return spec.gripFrames[side]
end
-- Local grip axes: X bends up/down, Y is thumb-up, -Z is finger-forward.
-- Compose yaw, pitch and axial roll without ever extracting Euler angles.
function M.gripRotation(v)
  return m.mul(m.mul(euler({0,v[3],0}),euler({v[1],0,0})),euler({0,0,v[2]}))
end
local function closeGrip(spec,out,side,weight)
  if weight<=1e-8 then return end
  local hand=out[spec.names['motion.hand.'..side]]
  local center=m.add(m.pos(hand),m.apply(m.rot(hand),M.gripOffset(spec,side)))
  local chains=spec.fingerChains[side]
  local across=unit(m.sub(m.pos(out[chains[1][1]]),m.pos(out[chains[4][1]])))
  for _,chain in ipairs(chains)do
    for j,index in ipairs(chain)do
      local pivot=m.pos(out[index]);local last=out[chain[3]]
      local tip=m.add(m.pos(last),m.apply(m.rot(last),chain.tip))
      local angle=math.rad(curlAngles[j])*weight
      local positive=m.axisAngle(across,angle);local negative=m.axisAngle(across,-angle)
      local delta=m.sub(tip,pivot)
      local pd=m.length(m.sub(m.add(pivot,m.apply(positive,delta)),center))
      local nd=m.length(m.sub(m.add(pivot,m.apply(negative,delta)),center))
      if math.abs(nd-.026)<math.abs(pd-.026)then angle=-angle end
      -- Stop short of the nominal knob surface instead of curling through it.
      local turn=m.axisAngle(across,angle)
      for attempt=1,3 do
        if m.length(m.sub(m.add(pivot,m.apply(turn,delta)),center))>=.024 then break end
        angle=angle*.5;turn=m.axisAngle(across,angle)
      end
      for n=j,3 do
        local child=chain[n];local value=out[child]
        out[child]=m.matrix(m.mul(turn,m.rot(value)),m.add(pivot,m.apply(turn,m.sub(m.pos(value),pivot))),spec.fingerResult[child])
      end
    end
  end
end
local function reach(spec,out,side,point,weight,up,adjustment,gripAdjustment,authored,columnReach,gripTarget)
  if weight<=1e-8 then return end
  local u=spec.names['motion.upper_arm.'..side]
  local f=spec.names['motion.forearm.'..side]
  local h=spec.names['motion.hand.'..side]
  local a,b,c=out[u],out[f],out[h]
  local s,e,w=m.pos(a),m.pos(b),m.pos(c)
  local upper=m.length(m.sub(m.pos(spec.rest[f]),m.pos(spec.rest[u])))
  local lower=m.length(m.sub(m.pos(spec.rest[h]),m.pos(spec.rest[f])))
  -- Keep the bend below the shoulder and slightly outside the torso. The
  -- steering clip's pole is not a valid pole for a console-level contact.
  local pole=authored and authored.elbow or m.add(s,{side=='R' and -.08 or .08,.1,-.28})
  local solve=require('hotw/fullBodyRig').solveArmElbow
  local rotation,wrist,elbow
  if authored then
    rotation=authored.rotation;wrist=authored.wrist
    if not columnReach then
      elbow=solve(s,s,pole,wrist,upper,lower)
      elbow=m.add(e,m.scale(m.sub(elbow,e),authored.blend))
    end
  else
    -- Handbrake placement moves the contact without redefining the base
    -- grip angle. Explicit rotation still applies in the same grip axes.
    local aim=gripTarget or point
    local hint=solve(s,s,pole,aim,upper,lower)
    up=up or {0,0,1}
    local forward=m.sub(aim,hint)
    if m.length(cross(forward,up))<1e-5 then forward={0,-1,0} end
    local basis=gripBasis(forward,up)
    -- Apply grip rotation in the anatomical frame after the cabin adjustment.
    if adjustment then basis=m.mul(adjustment,basis) end
    if gripAdjustment then basis=m.mul(basis,M.gripRotation(gripAdjustment)) end
    rotation=m.mul(basis,gripFrame(spec,side))
    local desiredHand=blend(spec,c,m.matrix(rotation,w),weight,spec.shiftLocal)
    rotation=m.rot(desiredHand)
    local desired=m.sub(point,m.apply(rotation,M.gripOffset(spec,side)))
    wrist=m.add(w,m.scale(m.sub(desired,w),weight))
    if not columnReach then
      elbow=solve(s,s,pole,wrist,upper,lower)
      elbow=m.add(e,m.scale(m.sub(elbow,e),weight))
    end
  end
  if columnReach then
    local t=authored and authored.blend or 1
    local limit=require('hotw/reachLimits').solveArm
    local upperLength=m.length(m.sub(m.pos(spec.bind[f]),m.pos(spec.bind[u])))
    local lowerLength=m.length(m.sub(m.pos(spec.bind[h]),m.pos(spec.bind[f])))
    upper=m.length(m.sub(e,s))*(1-t)+upperLength*t
    lower=m.length(m.sub(w,e))*(1-t)+lowerLength*t
    -- Let the shoulder follow a long reach a few centimetres. The native
    -- rig swings the clavicle toward the extended wrist while the elbow
    -- solve keeps both arm segments at their anatomical lengths.
    local direction=m.sub(wrist,s)
    local distance=m.length(direction)
    local available=math.sqrt(upper*upper+lower*lower+2*upper*lower*math.cos(math.rad(5)))
    local shoulderAdvance=math.min(.055*(spec.sizes and spec.sizes.body or 1)*t,math.max(0,distance-available))
    if shoulderAdvance>0 then s=m.add(s,m.scale(direction,shoulderAdvance/distance)) end
    elbow,wrist=limit(s,pole,wrist,upper,lower,w)
  end
  local upperTurn=m.between(m.sub(e,m.pos(a)),m.sub(elbow,s))
  local lowerTurn=m.between(m.sub(w,e),m.sub(wrist,elbow))
  -- The glove is weighted to ForeArm, ForeArm_END and HAND. Turning only
  -- HAND pinches/collapses it. Carry axial roll into the forearm while
  -- preserving its elbow-to-wrist direction and the exact palm contact.
  local bind=spec.bind
  local fore=authored and authored.forearm or m.mul(rotation,m.rot(m.relative(bind[h],bind[f])))
  local localAxis=m.apply(m.inverse(m.rot(bind[f])),m.sub(m.pos(bind[h]),m.pos(bind[f])))
  fore=m.mul(m.between(m.apply(fore,localAxis),m.sub(wrist,elbow)),fore)
  local oldFore=m.mul(lowerTurn,m.rot(b))
  local rollWeight=authored and authored.blend or weight
  fore=m.rot(blend(spec,m.matrix(oldFore,elbow),m.matrix(fore,elbow),rollWeight,spec.shiftDelta))
  -- Share axial roll across the arm instead of moving the entire twist
  -- discontinuity from the glove to the elbow seam. Bone endpoints stay put.
  local axis=unit(m.sub(wrist,elbow))
  local x=m.apply(oldFore,{1,0,0});x=unit(m.sub(x,m.scale(axis,dot(x,axis))))
  local y=m.apply(fore,{1,0,0});y=unit(m.sub(y,m.scale(axis,dot(y,axis))))
  local roll=math.atan2(dot(axis,cross(x,y)),dot(x,y))
  local expected=gripAdjustment and -math.rad(gripAdjustment[2])or 0
  roll=roll+2*math.pi*math.floor((expected-roll)/(2*math.pi)+.5)
  local upperRotation=m.mul(m.axisAngle(m.sub(elbow,s),roll*.5*rollWeight),m.mul(upperTurn,m.rot(a)))
  local handTurn=m.mul(rotation,m.inverse(m.rot(c)))
  for i,bone in ipairs(spec.nodes) do
    if spec.sides[i]==side then
      if i==u then out[i]=m.matrix(upperRotation,s)
      elseif i==f then out[i]=m.matrix(fore,elbow)
      elseif i<h then
        -- ForeArm_END is halfway along the forearm, not a wrist joint.
        -- Giving it the steering wrist's bend kinks the middle of the glove.
        -- Keep its skin deformation rigid with the forearm in bind space.
        local localBind=m.relative(bind[f],bind[i])
        local along=m.pos(localBind)
        local factor=m.length(m.sub(wrist,elbow))/math.max(1e-9,m.length(localAxis))
        local goal
        if authored and authored.helper then
          goal=m.compose(out[f],authored.helper)
        else goal=m.matrix(m.mul(fore,m.rot(localBind)),m.add(elbow,m.apply(fore,m.scale(along,factor))))end
        out[i]=blend(spec,out[i],goal,rollWeight,spec.shiftResult[i])
      else out[i]=m.matrix(m.mul(handTurn,m.rot(out[i])),m.add(wrist,m.apply(handTurn,m.sub(m.pos(out[i]),w)))) end
    end
  end
end
function M.reach(spec,...) prepare(spec);return reach(spec,...)end
local function alignFingerLinks(spec,out,side,weight)
  if weight<=0 then return end
  local links=spec.fingerLinks[side]
  for _,entry in ipairs(links)do m.relative(out[entry.parent],out[entry.index],entry.localPose)end
  for _,entry in ipairs(links)do
    local pose=entry.localPose
    if entry.child then
      local scale=spec.handFactor or 1
      pose[4]=entry.departure[4]+(entry.reference[1]*scale-entry.departure[4])*weight
      pose[8]=entry.departure[8]+(entry.reference[2]*scale-entry.departure[8])*weight
      pose[12]=entry.departure[12]+(entry.reference[3]*scale-entry.departure[12])*weight
    end
    out[entry.index]=m.compose(out[entry.parent],pose,entry.result)
  end
end
function M.apply(spec,out,state,workspace,wheel)
  if not state or (not state.L.clip and not state.R.clip) then return end
  prepare(spec)
  for _,side in ipairs({'R','L'}) do
    local c=state[side]
    if c.clip then
      if c.clip=='lever'then
        for _,entry in ipairs(spec.fingerLinks[side])do m.relative(out[entry.parent],out[entry.index],entry.departure)end
      end
      if c.clip=='lever' and state.target and c.transition~=nil then
        require('hotw/leverTransition').apply(spec,out,side,c.transition,state,reach,wheel)
        if c.transition>=1-1e-8 then
          local hand=out[spec.names['motion.hand.'..side]]
          state.contactError=m.length(m.sub(m.add(m.pos(hand),m.apply(m.rot(hand),M.gripOffset(spec,side))),state.target))
        end
      else
      local clip=clips[c.clip];local phase=c.posePhase or math.min(1,c.time/c.duration)
      -- Authored paddle tracks already include their press/release envelope.
      local weight=c.weight or (clip.envelope=='baked' and 1 or smooth(phase/.2)*smooth((1-phase)/.25))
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
            -- An authored paddle pose owns its finger rotations. Blend
            -- to/from the live wheel grip while retaining joint lengths
            -- and wrist contact.
            local parent=out[b.parent]
            local localPose=m.relative(parent,out[i],spec.shiftLocal)
            if clip.poseMode=='absolute'and values then
              for n=1,16 do spec.shiftDelta[n]=delta[n]end
              spec.shiftDelta[4],spec.shiftDelta[8],spec.shiftDelta[12]=localPose[4],localPose[8],localPose[12]
              local envelope=smooth(c.time/.12)*smooth((c.duration-c.time)/.14)
              localPose=blend(spec,localPose,spec.shiftDelta,envelope,spec.shiftSample)
            else
              local blended=blend(spec,identity,delta,weight,spec.shiftDelta)
              localPose=m.compose(localPose,blended,spec.shiftSample)
            end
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
      local hand=spec.names['motion.hand.'..side]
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
        reach(spec,out,side,state.target,weight,state.up,state.handRotation,state.gripRotation,nil,nil,state.gripTarget)
        closeGrip(spec,out,side,weight)
        if weight>=1-1e-8 then
          local hand=out[spec.names['motion.hand.'..side]]
          state.contactError=m.length(m.sub(m.add(m.pos(hand),m.apply(m.rot(hand),M.gripOffset(spec,side))),state.target))
        end
      end
      end
      if c.clip=='lever'then
        local phase=c.posePhase or math.min(1,c.time/c.duration)
        local weight=c.transition or c.weight or smooth(phase/.2)*smooth((1-phase)/.25)
        alignFingerLinks(spec,out,side,weight)
        require('hotw/handClosure').apply(spec,out,side,state.closure or 0,'lever',weight)
      end
    end
  end
end
function M.diagnostics()local c=channels[leverSide];return {vehicleId=vehicleId,leverSide=leverSide,sequentialLever=sequentialLever,hasPaddles=hasPaddles,hasClutch=hasClutch,preparing=c.preparing==true,events=eventCount,left=channels.L.clip,right=channels.R.clip,stage=c.stage,weight=c.weight,transition=c.transition,target=target.diagnostics(),contact=channels.target,contactError=channels.contactError,replay=replay.diagnostics()} end
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
