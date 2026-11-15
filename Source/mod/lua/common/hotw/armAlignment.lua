-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local m=require('hotw/clipIK').rigMath
local function prepare(spec)
  if spec.armAlignment and spec.armAlignment.bind==spec.bind then return spec.armAlignment end
  local cache={bind=spec.bind,arms={}}
  for _,side in ipairs({'L','R'})do
    local upper=spec.names['DRIVER:RIG_Arm_'..side]
    local f=spec.names['DRIVER:RIG_ForeArm_'..side]
    local h=spec.names['DRIVER:RIG_HAND_'..side]
    local helper=spec.names['DRIVER:RIG_ForeArm_END_'..side]
    local a,b,c=spec.bind[f],spec.bind[h],spec.bind[helper]
    local length=m.length(m.sub(m.pos(b),m.pos(a)))
    cache.arms[#cache.arms+1]={upper=upper,fore=f,hand=h,helper=helper,
      upperAxis=m.apply(m.inverse(m.rot(spec.bind[upper])),m.sub(m.pos(a),m.pos(spec.bind[upper]))),
      upperFromFore=m.mul(m.inverse(m.rot(a)),m.rot(spec.bind[upper])),
      axis=m.apply(m.inverse(m.rot(a)),m.sub(m.pos(b),m.pos(a))),
      fromHand=m.mul(m.inverse(m.rot(b)),m.rot(a)),helperRotation=m.rot(m.relative(a,c)),
      fraction=m.length(m.sub(m.pos(c),m.pos(a)))/math.max(1e-9,length),
      handRotation={},rotation={},turn={},result={},helperResult={},upperRotation={},upperGoal={},upperResult={},pair={{}},
      scratch={a={},b={},next={},inverse={},delta={},axis={},turn={},rotation={}}}
  end
  spec.armAlignment=cache;return cache
end
function M.apply(spec,out,workspace)
  for _,arm in ipairs(prepare(spec).arms)do
    local fore,hand=out[arm.fore],out[arm.hand]
    local elbow,wrist=m.pos(fore),m.pos(hand)
    local direction=m.sub(wrist,elbow)
    if m.length(direction)>1e-8 then
      m.mul(m.rot(hand,arm.handRotation),arm.fromHand,arm.rotation)
      m.mul(m.between(m.apply(arm.rotation,arm.axis),direction),arm.rotation,arm.turn)
      out[arm.fore]=m.matrix(arm.turn,elbow,workspace and arm.result)
      local position=m.add(elbow,m.scale(direction,arm.fraction))
      out[arm.helper]=m.matrix(m.mul(arm.turn,arm.helperRotation),position,workspace and arm.helperResult)
      -- Share axial roll with the upper arm instead of concentrating all of
      -- the hand's pronation at the elbow. Keep the shoulder and elbow fixed;
      -- bound the extra shoulder rotation so the collar retains its volume.
      local upper=out[arm.upper];local shoulder=m.pos(upper)
      m.mul(arm.turn,arm.upperFromFore,arm.upperRotation)
      m.mul(m.between(m.apply(arm.upperRotation,arm.upperAxis),m.sub(elbow,shoulder)),arm.upperRotation,arm.upperGoal)
      local old=m.rot(upper);local delta=m.mul(arm.upperGoal,m.inverse(old))
      local angle=math.acos(math.max(-1,math.min(1,(delta[1]+delta[5]+delta[9]-1)*.5)))
      local weight=math.min(.5,math.rad(30)/math.max(1e-9,angle))
      local values=arm.pair[1];local goal=m.matrix(arm.upperGoal,shoulder,arm.upperResult)
      for n=1,16 do values[n]=upper[n];values[n+16]=goal[n]end
      out[arm.upper]=m.sample(arm.pair,1,2,weight,workspace and arm.upperResult,arm.scratch)
    end
  end
end
return M
