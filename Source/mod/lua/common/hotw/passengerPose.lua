-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local m=require('hotw/clipIK').rigMath
local function unit(a)return m.scale(a,1/math.max(1e-8,m.length(a)))end
local function dot(a,b)return a[1]*b[1]+a[2]*b[2]+a[3]*b[3]end
local function solve(a,b,c,target,pole)
  local upper,lower=m.length(m.sub(b,a)),m.length(m.sub(c,b))
  local delta=m.sub(target,a);local distance=math.max(1e-6,math.min(m.length(delta),upper+lower-.002))
  distance=math.max(distance,math.abs(upper-lower)+.002)
  local direction=unit(delta);target=m.add(a,m.scale(direction,distance))
  local along=(upper*upper-lower*lower+distance*distance)/(2*distance)
  local hint=unit(m.sub(pole,m.scale(direction,dot(pole,direction))))
  return m.add(a,m.add(m.scale(direction,along),m.scale(hint,math.sqrt(math.max(0,upper*upper-along*along))))),target
end
function M.prepare(character)
  local rig=require('hotw/fullBodyRig')
  local spec=rig.prepare(assert(readFile('/hotw/rigged/driver.dae')),character.feet)
  local rest=spec.rest;local names=spec.names
  local hip=m.scale(m.add(m.pos(rest[names['DRIVER:RIG_Leg_L']]),m.pos(rest[names['DRIVER:RIG_Leg_R']])),.5)
  local shoulder=m.scale(m.add(m.pos(rest[names['DRIVER:RIG_Arm_L']]),m.pos(rest[names['DRIVER:RIG_Arm_R']])),.5)
  local spine=m.sub(shoulder,hip)
  local upright=m.axisAngle({1,0,0},math.atan2(spine[2],spine[3]))
  local pose={}
  for i,a in ipairs(rest)do pose[i]=m.matrix(m.mul(upright,m.rot(a)),m.add(m.apply(upright,m.sub(m.pos(a),hip)),{0,0,.055}))end
  local initial={};for i,a in ipairs(pose)do initial[i]=a end
  for _,side in ipairs({'L','R'})do
    local sign=side=='L'and 1 or -1
    local arm,elbow,wrist=names['DRIVER:RIG_Arm_'..side],names['DRIVER:RIG_ForeArm_'..side],names['DRIVER:RIG_HAND_'..side]
    local a,b,c=m.pos(initial[arm]),m.pos(initial[elbow]),m.pos(initial[wrist])
    local joint,target=solve(a,b,c,{sign*.17,-.28,.13},{sign,0,-1})
    local upper=m.between(m.sub(b,a),m.sub(joint,a))
    local lower=m.between(m.sub(c,b),m.sub(target,joint))
    pose[arm]=m.matrix(m.mul(upper,m.rot(initial[arm])),a)
    for i=elbow,wrist-1 do
      pose[i]=m.matrix(m.mul(lower,m.rot(initial[i])),m.add(joint,m.apply(lower,m.sub(m.pos(initial[i]),b))))
    end
    local palm=m.mul(lower,m.rot(initial[wrist]))
    pose[wrist]=m.matrix(palm,target)
    for i=wrist+1,#spec.nodes do
      if spec.handBones[i]==side then pose[i]=m.compose(pose[wrist],m.relative(initial[wrist],initial[i]))end
    end

  end
  -- Keep the driver's model space. The temporary upright space above is only
  -- used for the lap targets, never as a second vehicle orientation.
  local inverse=m.inverse(upright)
  for i,a in ipairs(pose)do
    pose[i]=m.matrix(m.mul(inverse,m.rot(a)),m.add(hip,m.apply(inverse,m.sub(m.pos(a),{0,0,.055}))))
  end
  for _,side in ipairs({'L','R'})do
    local leg=spec.legs[side]
    for _,i in ipairs({leg.hip,leg.knee,leg.ankle,leg.toe})do pose[i]=rest[i]end
  end
  local locals={}
  for i,b in ipairs(spec.nodes)do locals[i]=b.parent>0 and m.relative(pose[b.parent],pose[i])or pose[i]end
  return spec,locals,pose
end
return M
