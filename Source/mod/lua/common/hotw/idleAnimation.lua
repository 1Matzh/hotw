-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Small authored motion layered over live steering and camera aim.
local function newInstance(require,player)
local M={}
local m=require('hotw/clipIK').rigMath
local clip,owner,time,playing=nil,nil,0,false
local state={phase=0,enabled=true}
local identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local function load()
  if clip then return clip end
  clip=assert(jsonReadFile('/hotw/motion/idle.json'),'Missing idle animation')
  assert(clip.schema==1 and clip.stride==7 and clip.frames>1 and clip.duration>0,'Invalid idle animation')
  return clip
end
function M.reset()owner=nil;time=0;playing=false;state.phase=0;state.enabled=true end
function M.step(dt,id,editing)
  local data=load()
  if owner~=id then M.reset();owner=id end
  local replay=core_replay and core_replay.state
  if replay and replay.state=='playback' then
    local now=replay.framePositionSeconds or replay.positionSeconds
    if type(now)=='number'and now==now then time=math.max(0,now)end
    playing=true
  else
    if playing then time=0;playing=false end
    if not editing and type(dt)=='number'and dt==dt then time=time+math.max(0,math.min(dt,1))end
  end
  state.enabled=not editing;state.phase=(time%data.duration)/data.duration
  return state
end
local function smooth(x)x=math.max(0,math.min(1,x));return x*x*(3-2*x)end
local function handWeight(shift,side)
  if side=='R'and shift and shift.horn and shift.horn.active then return 0 end
  local c=shift and shift[side]
  if not c or not c.clip then return 1 end
  if c.clip=='lever'then return 1-smooth(c.transition or c.weight or 1)end
  local p=math.max(0,math.min(1,c.time/c.duration))
  return 1-smooth(p/.2)*smooth((1-p)/.25)
end
local function prepare(spec)
  if spec.idleAnimation then return spec.idleAnimation end
  local data=load()
  local cache={arms={},fingers={},head={},pose={},mask={}}
  for i,b in ipairs(spec.nodes)do
    if data.arms[b.name]then cache.arms[#cache.arms+1]={index=i,side=spec.sides[i],track=data.arms[b.name],sample={},result={}}end
    if b.name:match('^motion%.%a+%.0[123]%.[LR]$')then
      cache.fingers[#cache.fingers+1]={index=i,parent=b.parent,side=spec.sides[i],track=data.joints[b.name],localPose={},sample={},result={}}
    elseif b.name=='motion.neck'or b.name=='motion.head'then
      cache.head[#cache.head+1]={index=i,parent=b.parent,track=data.joints[b.name],localPose={},sample={},result={}}
    end
  end
  spec.idleAnimation=cache;return cache
end
local function quaternion(x,y,z,w,a,b,c,d,t)
  local dot=x*a+y*b+z*c+w*d
  if dot<0 then a,b,c,d=-a,-b,-c,-d;dot=-dot end
  local first,second=1-t,t
  if dot<.9995 then
    local angle=math.acos(math.max(-1,math.min(1,dot)));local sine=math.sin(angle)
    first,second=math.sin((1-t)*angle)/sine,math.sin(t*angle)/sine
  end
  x,y,z,w=x*first+a*second,y*first+b*second,z*first+c*second,w*first+d*second
  local scale=1/math.sqrt(x*x+y*y+z*z+w*w)
  return x*scale,y*scale,z*scale,w*scale
end
function M.sample(track,frames,phase,result,weight)
  weight=weight or 1
  if not track or weight<=0 then return identity end
  -- Quaternion interpolation retains sub-degree motion that rounded rotation
  -- matrices can lose near identity, especially at the loop seam.
  local frame=math.max(0,math.min(frames-1,phase*(frames-1)))
  local a=math.floor(frame);local t=frame-a;local b=math.min(frames-1,a+1)*7;a=a*7
  local v=track
  local x,y,z,w=quaternion(v[a+4],v[a+5],v[a+6],v[a+7],v[b+4],v[b+5],v[b+6],v[b+7],t)
  local px,py,pz=v[a+1]*(1-t)+v[b+1]*t,v[a+2]*(1-t)+v[b+2]*t,v[a+3]*(1-t)+v[b+3]*t
  if weight<1 then x,y,z,w=quaternion(0,0,0,1,x,y,z,w,weight);px,py,pz=px*weight,py*weight,pz*weight end
  result=result or {}
  result[1],result[2],result[3],result[4]=1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),px
  result[5],result[6],result[7],result[8]=2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),py
  result[9],result[10],result[11],result[12]=2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),pz
  result[13],result[14],result[15],result[16]=0,0,0,1
  return result
end
local function delta(entry,phase,weight)return M.sample(entry.track,clip.frames,phase,entry.sample,weight)end
function M.authored(spec,base,idle,shift)
  if not idle or not idle.enabled or idle.phase==0 then return base end
  local cache=prepare(spec);local pose=cache.pose
  cache.mask.L=handWeight(shift,'L');cache.mask.R=handWeight(shift,'R')
  for i,a in ipairs(base)do pose[i]=a end
  for _,entry in ipairs(cache.arms)do
    local value=delta(entry,idle.phase,cache.mask[entry.side])
    pose[entry.index]=m.compose(base[entry.index],value,entry.result)
  end
  -- Local finger deltas retain segment lengths at every wheel calibration.
  -- Unanimated fingers still follow their parent's authored idle motion.
  for _,entry in ipairs(cache.fingers)do
    local localPose=m.relative(base[entry.parent],base[entry.index],entry.localPose)
    m.compose(localPose,delta(entry,idle.phase,cache.mask[entry.side]),localPose)
    pose[entry.index]=m.compose(pose[entry.parent],localPose,entry.result)
  end
  return pose
end
function M.head(spec,out,idle)
  if not idle or not idle.enabled or idle.phase==0 then return end
  local cache=prepare(spec)
  for _,entry in ipairs(cache.head)do m.relative(out[entry.parent],out[entry.index],entry.localPose)end
  for _,entry in ipairs(cache.head)do
    local localPose=m.compose(entry.localPose,delta(entry,idle.phase,1),entry.localPose)
    out[entry.index]=m.compose(out[entry.parent],localPose,entry.result)
  end
end
function M.diagnostics()
  local data=load()
  return {phase=state.phase,frame=1+state.phase*(data.frames-1),frames=data.frames,duration=data.duration,enabled=state.enabled}
end
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
