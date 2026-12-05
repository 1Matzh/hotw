-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Fixed anatomical lengths; unreachable targets stop at the reachable shell.
local M={}
local m=require('hotw/clipIK').rigMath
local function dot(a,b)return a[1]*b[1]+a[2]*b[2]+a[3]*b[3]end
local function cross(a,b)return{a[2]*b[3]-a[3]*b[2],a[3]*b[1]-a[1]*b[3],a[1]*b[2]-a[2]*b[1]}end
local function solve(origin,joint,target,upper,lower,bend,fallback)
  local delta=m.sub(target,origin);local distance=m.length(delta)
  local direction=distance>1e-8 and m.scale(delta,1/distance)or m.sub(fallback,origin)
  if m.length(direction)<1e-8 then direction={0,-1,0}end
  direction=m.scale(direction,1/m.length(direction))
  local maximum=math.sqrt(upper*upper+lower*lower+2*upper*lower*math.cos(bend))
  local reach=math.max(math.abs(upper-lower)+1e-6,math.min(maximum,distance))
  local point=m.add(origin,m.scale(direction,reach))
  local hint=m.sub(joint,origin);local pole=m.sub(hint,m.scale(direction,dot(hint,direction)))
  if m.length(pole)<1e-7 then pole=cross(direction,math.abs(direction[1])<.8 and{1,0,0}or{0,1,0})end
  pole=m.scale(pole,1/m.length(pole))
  local along=(upper*upper-lower*lower+reach*reach)/(2*reach)
  local height=math.sqrt(math.max(0,upper*upper-along*along))
  return m.add(origin,m.add(m.scale(direction,along),m.scale(pole,height))),point,m.length(m.sub(point,target))
end
function M.solveArm(shoulder,pole,wrist,upper,lower,fallback)
  return solve(shoulder,pole,wrist,upper,lower,math.rad(5),fallback)
end
local function prepare(spec)
  if spec.reachLimits then return spec.reachLimits end
  local result={arms={},report={enabled=true,arms={L={},R={}},legs={L={},R={}}}}
  for _,side in ipairs({'L','R'})do
    local u=spec.names['motion.upper_arm.'..side];local f=spec.names['motion.forearm.'..side];local h=spec.names['motion.hand.'..side]
    result.arms[side]={root=u,joint=f,tip=h,helper=spec.names['motion.forearm_end.'..side],
      upper=m.length(m.sub(m.pos(spec.bind[f]),m.pos(spec.bind[u]))),lower=m.length(m.sub(m.pos(spec.bind[h]),m.pos(spec.bind[f])))}
  end
  spec.reachLimits=result;return result
end
local function report(stats,error,upper,lower)
  stats.limited=error>1e-5;stats.error=error;stats.upperLength=upper;stats.lowerLength=lower
end
local function changed(a,b)return m.length(m.sub(a,b))>1e-7 end
local function turn(a,b,fallback)
  if m.length(a)<1e-8 then a=fallback end
  return m.between(a,b)
end
function M.apply(spec,out,feet,shift,extension)
  local cache=prepare(spec);cache.report.enabled=true
  if shift then shift.reachLimited=false;shift.reachError=0 end
  for _,side in ipairs({'L','R'})do
    local arm=cache.arms[side];local upper,fore,hand=out[arm.root],out[arm.joint],out[arm.tip]
    local s,e,w=m.pos(upper),m.pos(fore),m.pos(hand)
    local elbow,wrist,error=M.solveArm(s,e,w,arm.upper,arm.lower,m.pos(spec.rest[arm.tip]))
    report(cache.report.arms[side],error,arm.upper,arm.lower)
    if changed(e,elbow)or changed(w,wrist)then
      local upperTurn=turn(m.sub(e,s),m.sub(elbow,s),m.sub(m.pos(spec.bind[arm.joint]),m.pos(spec.bind[arm.root])))
      local lowerTurn=turn(m.sub(w,e),m.sub(wrist,elbow),m.sub(m.pos(spec.bind[arm.tip]),m.pos(spec.bind[arm.joint])))
      local helper=out[arm.helper];local ratio=arm.lower/math.max(1e-7,m.length(m.sub(w,e)))
      out[arm.root]=m.matrix(m.mul(upperTurn,m.rot(upper)),s)
      out[arm.joint]=m.matrix(m.mul(lowerTurn,m.rot(fore)),elbow)
      out[arm.helper]=m.matrix(m.mul(lowerTurn,m.rot(helper)),m.add(elbow,m.apply(lowerTurn,m.scale(m.sub(m.pos(helper),e),ratio))))
      local offset=m.sub(wrist,w)
      for i in ipairs(spec.nodes)do
        if spec.handBones[i]==side then out[i]=m.matrix(m.rot(out[i]),m.add(m.pos(out[i]),offset))end
      end
    end
    local c=shift and shift[side]
    if c and c.clip=='lever'and shift.target then
      local grip=require('hotw/shiftAnimation').gripOffset(spec,side);local actual=out[arm.tip]
      shift.contactError=m.length(m.sub(m.add(m.pos(actual),m.apply(m.rot(actual),grip)),shift.target))
      shift.reachLimited=shift.reachLimited or error>1e-5;shift.reachError=math.max(shift.reachError,error)
    end
    local leg=spec.legs[side];local hip,knee,ankle=out[leg.hip],out[leg.knee],out[leg.ankle]
    local origin,oldJoint,oldTip=m.pos(hip),m.pos(knee),m.pos(ankle)
    local bend=math.rad(12-10*math.max(0,math.min(1,extension or 0)))
    local joint,tip,footError=solve(origin,oldJoint,oldTip,leg.upper,leg.lower,bend,m.pos(spec.rest[leg.ankle]))
    report(cache.report.legs[side],footError,leg.upper,leg.lower)
    if changed(oldJoint,joint)or changed(oldTip,tip)then
      local top=turn(m.sub(oldJoint,origin),m.sub(joint,origin),m.sub(m.pos(spec.rest[leg.knee]),m.pos(spec.rest[leg.hip])))
      local bottom=turn(m.sub(oldTip,oldJoint),m.sub(tip,joint),m.sub(m.pos(spec.rest[leg.ankle]),m.pos(spec.rest[leg.knee])))
      out[leg.hip]=m.matrix(m.mul(top,m.rot(hip)),origin)
      out[leg.knee]=m.matrix(m.mul(bottom,m.rot(knee)),joint)
      out[leg.ankle]=m.matrix(m.rot(ankle),tip)
      if not spec.originalSkin then
        local oldEnd=out[leg.toe]
        out[leg.toe]=m.matrix(m.mul(bottom,m.rot(oldEnd)),m.add(tip,m.apply(bottom,m.sub(m.pos(oldEnd),oldTip))))
      end
    end
    local target=feet and feet[side]
    if target then target.thighLength=leg.upper;target.calfLength=leg.lower;target.kneeOffset=dot(m.sub(joint,m.pos(spec.rest[leg.knee])),spec.lateral);target.reachLimited=footError>1e-5;target.reachError=footError end
  end
end
function M.diagnostics(spec)
  if not spec or not spec.limbLimitsEnabled then return{enabled=false}end
  return prepare(spec).report
end
return M
