-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local m=require('hotw/clipIK').rigMath
local clip
local identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local function load()
  if clip then return clip end
  clip=assert(jsonReadFile('/hotw/rigged/hand-closure.json'),'Missing authored hand closure')
  assert(clip.schema==1 and clip.frames==101,'Invalid hand closure data')
  for context,kind in pairs(clip.clips)do for _,side in pairs(kind)do
    assert(context~='wheel'or side.neutralIdentity,'Wheel closure must preserve the neutral grip')
    for name,track in pairs(side.fingers)do
      assert(#track==clip.frames*16,'Incomplete hand closure track: '..name)
      side.fingers[name]={track}
    end
  end end
  return clip
end
local function prepare(spec,side,context,c)
  spec.handClosure=spec.handClosure or{}
  local key=context..side;local cached=spec.handClosure[key]
  if cached and cached.source==c then return cached end
  cached={source=c,entries={}}
  for i,bone in ipairs(spec.nodes)do
    local track=c.clips[context][side].fingers[bone.name]
    if track then
      cached.entries[#cached.entries+1]={index=i,parent=bone.parent,track=track,base={},delta={},localPose={},result={},pair={{}},
        scratch={a={},b={},next={},inverse={},delta={},axis={},turn={},rotation={}}}
    end
  end
  assert(#cached.entries==15,'Hand closure skeleton mismatch')
  spec.handClosure[key]=cached;return cached
end
function M.apply(spec,out,side,amount,context,strength)
  if type(amount)~='number'or amount~=amount then return end
  context=context or 'wheel'
  if context=='wheel'and math.abs(amount)<1e-8 then return end
  strength=math.max(0,math.min(1,strength or 1));if strength<1e-8 then return end
  amount=math.max(-1,math.min(1,amount))
  local c=load();local cache=prepare(spec,side,context,c)
  -- Snapshot every local before editing its parent, so child joints inherit
  -- the authored bend rather than cancelling their parent's rotation.
  for _,entry in ipairs(cache.entries)do m.relative(out[entry.parent],out[entry.index],entry.base)end
  for _,entry in ipairs(cache.entries)do
    local delta=m.sample(entry.track,1,c.frames,(amount+1)*.5,entry.delta,entry.scratch)
    if strength<1 then
      local pair=entry.pair[1]
      for n=1,16 do pair[n]=identity[n];pair[n+16]=delta[n]end
      delta=m.sample(entry.pair,1,2,strength,entry.delta,entry.scratch)
    end
    local size=spec.handFactor or 1
    delta[4],delta[8],delta[12]=delta[4]*size,delta[8]*size,delta[12]*size
    m.compose(entry.base,delta,entry.localPose)
    out[entry.index]=m.compose(out[entry.parent],entry.localPose,entry.result)
  end
end
return M
