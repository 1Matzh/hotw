-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local function newInstance(require,player)
local M={}
local m=require('hotw/clipIK').rigMath
local picker=require('hotw/targetPicker')
local owner,binding,signal,replayTime,replayFile,wasReplay
local clip
local settings=require('hotw/hornSettings')
local state={phase=0,active=false,pressed=false}
local function finite(v)return type(v)=='number'and v==v and math.abs(v)<math.huge end
local function smooth(x)x=math.max(0,math.min(1,x));return x*x*(3-2*x)end
local function load()
  if clip then return clip end
  clip=assert(jsonReadFile('/hotw/motion/horn.json'),'Missing horn animation')
  assert(clip.schema==1 and clip.frames>1 and clip.holdPhase>0 and clip.holdPhase<1,'Invalid horn animation')
  for _,key in ipairs({'hand','elbow','forearm','forearmEnd'})do clip[key]={clip[key]}end
  for name,track in pairs(clip.fingers)do clip.fingers[name]={track}end
  return clip
end
function M.reset()
  owner,binding,signal,replayTime,replayFile,wasReplay=nil,nil,nil,nil,nil,nil
  state.phase=0;state.active=false;state.pressed=false;state.stage=nil;state.preview=nil;settings.detach()
end
function M.step(vehicle,data,dt,editing,enabled,origin,inverse)
  if owner~=vehicle:getID()or binding~=data then
    M.reset();owner=vehicle:getID();binding=data
    for _,p in pairs(data.props or{})do if p.hotwHornSignal==1 then signal=p.pid;break end end
  end
  local wheel=require('hotw/wheelSettings').currentKey()
  local key,selected=settings.targetKey(wheel,data)
  settings.bind(key,owner)
  if settings.editing()then
    local pending,changed=picker.pending(data,'horn',player)
    if changed then selected=pending end
  end
  local point=selected and picker.position(vehicle,selected)
  state.contact=nil
  if point and origin and inverse then
    point=inverse*(point-origin)
    state.contact={point.x,point.y,point.z}
  end
  if settings.editing()then
    state.phase=load().holdPhase;state.stage='hold';state.active=true;state.preview=true;return state
  elseif state.preview then
    state.preview=nil;state.phase=0;state.stage=nil;state.active=false
  end
  local prop=signal~=nil and vehicle:getProp(signal)
  local raw=require('hotw/propSignals').getValue(vehicle,prop,'horn')
  local pressed=finite(raw)and raw>.5 or false
  local replay=core_replay and core_replay.state
  local seek=false
  if replay and replay.state=='playback'then
    local now=replay.framePositionSeconds or replay.positionSeconds
    local delta=finite(now)and replayTime and now-replayTime
    seek=not wasReplay or replayFile~=replay.loadedFile or not delta or delta<0 or delta>math.max(.25,(dt or 0)*4)
    dt=not seek and not replay.paused and delta or 0
    replayTime=now;replayFile=replay.loadedFile;wasReplay=true
  else
    if wasReplay then state.phase=0;state.active=false;state.stage=nil end
    replayTime,replayFile,wasReplay=nil,nil,false
  end
  state.pressed=pressed
  if editing or enabled==false or not prop then
    state.phase=0;state.active=false;state.stage=nil;return state
  end
  local c=load();local hold=c.holdPhase
  if seek then state.phase=pressed and hold or 0;state.stage=pressed and 'hold'or nil end
  if not state.stage and pressed then state.stage='reach';state.phase=0 end
  if state.stage=='return'and pressed then state.stage='repress'end
  local remaining=math.max(0,math.min(tonumber(dt)or 0,.5))
  repeat
    local elapsed=math.min(remaining,.025);remaining=remaining-elapsed
    if state.stage=='reach'then
      state.phase=math.min(hold,state.phase+elapsed*hold/(c.reachDuration or .24))
      if state.phase>=hold then state.stage='hold'end
    elseif state.stage=='hold'then
      if not pressed then state.stage='return'end
    elseif state.stage=='return'then
      state.phase=math.min(1,state.phase+elapsed*(1-hold)/(c.returnDuration or .28))
      if state.phase>=1 then state.phase=0;state.stage=nil end
    elseif state.stage=='repress'then
      state.phase=math.max(hold,state.phase-elapsed*(1-hold)/(c.returnDuration or .28))
      if state.phase<=hold then state.stage='hold'end
    end
  until remaining<=0
  state.active=state.stage~=nil and state.phase>0
  return state
end
local function sample(c,track,p,out,scratch)return m.sample(track,1,c.frames,p,out,scratch)end
local function blend(cache,a,b,p,out)
  local pair=cache.pair[1]
  for n=1,16 do pair[n]=a[n];pair[n+16]=b[n]end
  return m.sample(cache.pair,1,2,p,out,cache.scratch)
end
local function prepare(spec,c)
  if spec.hornAnimation then return spec.hornAnimation end
  local cache={base={},result={},fingers={},scratch={a={},b={},next={},inverse={},delta={},axis={},turn={},rotation={}},pair={{}}}
  cache.hand=spec.names['motion.hand.R'];cache.elbow=spec.names['motion.forearm.R']
  cache.firstHand=sample(c,c.hand,0);cache.firstElbow=sample(c,c.elbow,0)
  for i,bone in ipairs(spec.nodes)do
    if spec.sides[i]=='R'then
      cache.base[i]={};cache.result[i]={}
      if c.fingers[bone.name]then cache.fingers[i]={track=c.fingers[bone.name],first=sample(c,c.fingers[bone.name],0),sample={},localPose={}}end
    end
  end
  spec.hornAnimation=cache;return cache
end
function M.apply(spec,out,horn,wheel)
  if not horn or not horn.active then return end
  local c=load();local p=horn.phase;local hold=c.holdPhase
  local weight=smooth(p<=hold and p/hold or(1-p)/(1-hold))
  local cache=prepare(spec,c)
  for i,base in pairs(cache.base)do for n=1,16 do base[n]=out[i][n]end end
  local hand=sample(c,c.hand,p,cache.handSample,cache.scratch);cache.handSample=hand
  local elbow=sample(c,c.elbow,p,cache.elbowSample,cache.scratch);cache.elbowSample=elbow
  local rotation=m.rot(wheel);local origin=m.pos(wheel)
  local targetDelta=horn.contact and m.sub(horn.contact,m.add(origin,m.apply(rotation,c.contact)))
  local function point(value,first,live)
    local offset=settings.current()
    local position=m.add(m.add(origin,m.apply(rotation,m.pos(value))),m.scale(m.sub(m.pos(live),m.add(origin,m.apply(rotation,m.pos(first)))),1-weight))
    if targetDelta then position=m.add(position,m.scale(targetDelta,weight)) end
    return offset and m.add(position,m.scale(m.apply(rotation,offset.position),weight))or position
  end
  local live=cache.base[cache.hand]
  local correction=m.mul(m.rot(live),m.inverse(m.rot(cache.firstHand)))
  local turn=blend(cache,m.matrix(correction,{0,0,0}),m.matrix(rotation,{0,0,0}),weight)
  local forearm=sample(c,c.forearm,p,cache.forearmSample,cache.scratch);cache.forearmSample=forearm
  local helper=sample(c,c.forearmEnd,p,cache.helperSample,cache.scratch);cache.helperSample=helper
  local goal={wrist=point(hand,cache.firstHand,live),rotation=m.mul(m.rot(turn),m.rot(hand)),
    elbow=point(elbow,cache.firstElbow,cache.base[cache.elbow]),blend=weight,
    forearm=m.mul(m.rot(turn),m.rot(forearm)),helper=m.matrix(m.rot(helper),m.scale(m.pos(helper),spec.sizes.body))}
  local adjustment=settings.current()
  if adjustment then
    local r=adjustment.gripRotation or adjustment.rotation
    if r[1]~=0 or r[2]~=0 or r[3]~=0 then
    local a,b,c=math.rad(r[1]),math.rad(r[2]),math.rad(r[3])
    local sa,ca,sb,cb,sc,cc=math.sin(a),math.cos(a),math.sin(b),math.cos(b),math.sin(c),math.cos(c)
    local localRotation={cc*cb,cc*sb*sa-sc*ca,cc*sb*ca+sc*sa,sc*cb,sc*sb*sa+cc*ca,sc*sb*ca-cc*sa,-sb,cb*sa,cb*ca}
    local identity={1,0,0,0,1,0,0,0,1}
    local offset=blend(cache,m.matrix(identity,{0,0,0}),m.matrix(m.mul(m.mul(rotation,localRotation),m.inverse(rotation)),{0,0,0}),weight)
    goal.rotation=m.mul(m.rot(offset),goal.rotation)
    goal.forearm=m.mul(m.rot(offset),goal.forearm)
    end
  end
  require('hotw/shiftAnimation').reach(spec,out,'R',nil,1,nil,nil,nil,goal)
  for i,bone in ipairs(spec.nodes)do
    local finger=cache.fingers[i]
    if finger then
      local authored=sample(c,finger.track,p,finger.sample,cache.scratch)
      local baseline=m.relative(cache.base[bone.parent],cache.base[i],finger.localPose)
      local offset=m.mul(m.rot(baseline),m.inverse(m.rot(finger.first)))
      local adjust=blend(cache,m.matrix(offset,{0,0,0}),m.matrix({1,0,0,0,1,0,0,0,1},{0,0,0}),weight)
      local size=spec.handFactor or 1
      local position=m.add(m.scale(m.pos(authored),size),m.scale(m.sub(m.pos(baseline),m.scale(m.pos(finger.first),size)),1-weight))
      local localPose=m.matrix(m.mul(m.rot(adjust),m.rot(authored)),position,finger.localPose)
      out[i]=m.compose(out[bone.parent],localPose,cache.result[i])
    end
  end
end
function M.diagnostics()return {vehicleId=owner,signal=signal,pressed=state.pressed,active=state.active,stage=state.stage,phase=state.phase}end
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
