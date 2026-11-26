-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Authored Blender motion, retargeted between live wheel and lever endpoints.
-- Returning uses the same phase backwards, including every finger keyframe.
local M={}
local m=require('hotw/clipIK').rigMath
local clips
local identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local function sample(c,track,p,out,scratch)return m.sample(track,1,c.frames,p,out,scratch)end
local function prepare(spec)
  if spec.leverTransition then return spec.leverTransition end
  if not clips then
    clips=assert(jsonReadFile('/hotw/motion/shift-transition.json')).clips
    for _,c in pairs(clips)do
      c.hand={c.hand};c.elbow={c.elbow}
      if c.forearm then c.forearm={c.forearm};c.forearmEnd={c.forearmEnd}end
      for name,values in pairs(c.fingers)do c.fingers[name]={values}end
    end
  end
  local cache={scratch={a={},b={},next={},inverse={},delta={},axis={},turn={},rotation={}},pair={{}}}
  for _,side in ipairs({'L','R'})do
    local c=clips[side];local s={base={},result={},fingers={}}
    s.hand=spec.names['motion.hand.'..side];s.elbow=spec.names['motion.forearm.'..side]
    s.firstHand=sample(c,c.hand,0);s.lastHand=sample(c,c.hand,1)
    s.firstElbow=sample(c,c.elbow,0);s.lastElbow=sample(c,c.elbow,1)
    if c.forearm then
      s.firstForearm=sample(c,c.forearm,0);s.lastForearm=sample(c,c.forearm,1)
      s.firstHelper=sample(c,c.forearmEnd,0);s.lastHelper=sample(c,c.forearmEnd,1)
      s.helper=spec.names['motion.forearm_end.'..side]
    end
    for i,b in ipairs(spec.nodes)do
      if spec.sides[i]==side then
        s.base[i]={};s.result[i]={}
        if c.fingers[b.name]then s.fingers[i]={track=c.fingers[b.name],first=sample(c,c.fingers[b.name],0),localPose={},sample={}}end
      end
    end
    cache[side]=s
  end
  spec.leverTransition=cache;return cache
end
local function blend(cache,a,b,p,out)
  local pair=cache.pair[1]
  for n=1,16 do pair[n]=a[n];pair[n+16]=b[n]end
  return m.sample(cache.pair,1,2,p,out,cache.scratch)
end
local function position(authored,first,last,liveFirst,liveLast,frame,weight)
  local start=m.pos(liveFirst)
  local path=m.add(start,m.apply(frame,m.sub(m.pos(authored),m.pos(first))))
  local finish=m.add(start,m.apply(frame,m.sub(m.pos(last),m.pos(first))))
  return m.add(path,m.scale(m.sub(m.pos(liveLast),finish),weight))
end
local function columnGoal(cache,p,side,wheel,firstHand,lastHand,firstElbow,lastElbow)
  local blendWeight=p*p*(3-2*p)
  local grip=blend(cache,firstHand,lastHand,blendWeight)
  -- Pass the rim on the outside. The console motion would send the elbow
  -- down towards the seat while the wrist is reaching around the wheel.
  local frame=wheel and m.rot(wheel)
  local arc={side=='L' and .05 or -.05,.025,0}
  if frame then arc=m.apply(frame,arc) end
  local wrist=m.add(m.pos(grip),m.scale(arc,math.sin(math.pi*blendWeight)))
  local elbow=m.add(m.pos(firstElbow),m.scale(m.sub(m.pos(lastElbow),m.pos(firstElbow)),blendWeight))
  return {rotation=m.rot(grip),wrist=wrist,elbow=elbow,blend=blendWeight}
end
function M.apply(spec,out,side,p,state,reach,wheel)
  p=math.max(0,math.min(1,p))
  if p<=0 then return end -- exact current steering, without an endpoint snap
  local cache=prepare(spec);local s=cache[side];local c=clips[side]
  for i,base in pairs(s.base)do for n=1,16 do base[n]=out[i][n]end end
  -- Resolve the physical knob, cabin and saved wrist rotation first. This is
  -- the endpoint, not a second animation layered on the user's finger poses.
  reach(spec,out,side,state.target,1,state.up,state.handRotation,state.gripRotation,nil,state.column,state.gripTarget)
  local firstHand,lastHand=s.base[s.hand],out[s.hand]
  local firstElbow,lastElbow=s.base[s.elbow],out[s.elbow]
  local goal
  if state.column then
    goal=columnGoal(cache,p,side,wheel,firstHand,lastHand,firstElbow,lastElbow)
  else
    local hand=sample(c,c.hand,p,s.handSample,cache.scratch);s.handSample=hand
    local elbow=sample(c,c.elbow,p,s.elbowSample,cache.scratch);s.elbowSample=elbow
    local start=m.mul(m.rot(firstHand),m.inverse(m.rot(s.firstHand)))
    local finish=m.mul(m.rot(lastHand),m.inverse(m.rot(s.lastHand)))
    -- Frames 1–7 withdraw from the wheel before reaching for the knob. Linear
    -- endpoint warping injected the knob offset immediately, reversing that
    -- withdrawal on some calibrations. Preserve the release in wheel space,
    -- then ease the endpoint correction in with zero velocity/acceleration.
    local release=c.releasePhase or .2
    local t=math.max(0,math.min(1,(p-release)/(1-release)))
    local weight=t*t*t*(t*(t*6-15)+10)
    local frame=wheel and m.rot(wheel)or start
    local correction=blend(cache,m.matrix(start,{0,0,0}),m.matrix(finish,{0,0,0}),weight)
    goal={rotation=m.mul(m.rot(correction),m.rot(hand)),
      wrist=position(hand,s.firstHand,s.lastHand,firstHand,lastHand,frame,weight),
      elbow=position(elbow,s.firstElbow,s.lastElbow,firstElbow,lastElbow,frame,weight),blend=p*p*(3-2*p)}
    if c.forearm then
      local forearm=sample(c,c.forearm,p,s.forearmSample,cache.scratch);s.forearmSample=forearm
      local begin=m.mul(m.rot(firstElbow),m.inverse(m.rot(s.firstForearm)))
      local ending=m.mul(m.rot(lastElbow),m.inverse(m.rot(s.lastForearm)))
      local turn=blend(cache,m.matrix(begin,{0,0,0}),m.matrix(ending,{0,0,0}),weight)
      goal.forearm=m.mul(m.rot(turn),m.rot(forearm))
      local helper=sample(c,c.forearmEnd,p,s.helperSample,cache.scratch);s.helperSample=helper
      local first=m.relative(firstElbow,s.base[s.helper]);local last=m.relative(lastElbow,out[s.helper])
      begin=m.mul(m.rot(first),m.inverse(m.rot(s.firstHelper)))
      ending=m.mul(m.rot(last),m.inverse(m.rot(s.lastHelper)))
      turn=blend(cache,m.matrix(begin,{0,0,0}),m.matrix(ending,{0,0,0}),weight)
      local body=spec.sizes and spec.sizes.body or 1
      local point=m.add(m.scale(m.pos(helper),body),m.add(m.scale(m.sub(m.pos(first),m.scale(m.pos(s.firstHelper),body)),1-weight),m.scale(m.sub(m.pos(last),m.scale(m.pos(s.lastHelper),body)),weight)))
      goal.helper=m.matrix(m.mul(m.rot(turn),m.rot(helper)),point)
      -- The pole already describes the animated bend. Delaying it throughout
      -- the full gesture stretches the forearm/palm skin by several centimetres.
      local entry=math.min(1,p/.12);goal.blend=entry*entry*(3-2*entry)
    end
  end
  for i,base in pairs(s.base)do out[i]=base end
  -- Keep anatomical arm roll/cuff deformation and the fixed shoulder solve,
  -- using the authored wrist path and elbow direction as the IK guides.
  reach(spec,out,side,state.target,1,state.up,state.handRotation,state.gripRotation,goal,state.column)
  for i,bone in ipairs(spec.nodes)do
    local f=s.fingers[i]
    if f then
      local value=sample(c,f.track,p,f.sample,cache.scratch)
      local live=m.relative(s.base[bone.parent],s.base[i],f.localPose)
      local offset=m.mul(m.rot(live),m.inverse(m.rot(f.first)))
      local turn=blend(cache,m.matrix(offset,{0,0,0}),identity,p)
      local factor=spec.handFactor or 1
      local pos=m.add(m.scale(m.pos(value),factor),m.scale(m.sub(m.pos(live),m.scale(m.pos(f.first),factor)),1-p))
      local localPose=m.matrix(m.mul(m.rot(turn),m.rot(value)),pos,f.localPose)
      out[i]=m.compose(out[bone.parent],localPose,s.result[i])
    end
  end
end
return M
