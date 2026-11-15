-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Camera look in the seated rig's axes: X left, Y back, Z up.
-- Conservative animation limits, in radians; camera roll never twists the neck.
local m=require('hotw/clipIK').rigMath
local yawLimit=math.rad(70)
local function new()
local M={}
local owner,yaw,pitch,yawSpeed,pitchSpeed=nil,0,0,0,0
local angles={yaw=0,pitch=0}
local function clamp(v,lo,hi) return math.max(lo,math.min(hi,v)) end
function M.direction(interior,forward,camera,head)
  if interior then return forward end
  -- External views look at the camera's position, not along its lens axis.
  -- Both points are in body space; camera roll/orientation cannot change this.
  local x,y,z=camera.x-head[1],camera.y-head[2],camera.z-head[3]
  if x*x+y*y<1e-8 then return nil end
  -- Rest throughout the rear 120-degree cone. Fade in over the next 30
  -- degrees on either side, reaching full tracking at the side of the driver.
  -- This also removes the +/-180-degree yaw seam behind the head.
  local azimuth=math.abs(math.atan2(x,-y))
  local weight=clamp((math.rad(120)-azimuth)/math.rad(30),0,1)
  weight=weight*weight*(3-2*weight)
  if weight==0 then return nil end
  return {x=x,y=y,z=z,weight=weight}
end
function M.followEnabled(interior,cameraFollow,viewFollow)
  if interior then return viewFollow==true end
  return cameraFollow==true
end
function M.select(direction,forward,up,follow,straight)
  if not straight then return follow and direction or nil end
  -- Combined mode follows only azimuth around the VEHICLE up axis. Camera
  -- height/pitch and a rotated Body must not tilt the head up or down.
  local x=up.y*forward.z-up.z*forward.y
  local y=up.z*forward.x-up.x*forward.z
  local z=up.x*forward.y-up.y*forward.x
  local turn=0
  if follow and direction then
    local side=direction.x*x+direction.y*y+direction.z*z
    local front=direction.x*forward.x+direction.y*forward.y+direction.z*forward.z
    if side*side+front*front>1e-8 then
      local weight=type(direction)=='table' and direction.weight or 1
      turn=clamp(math.atan2(side,front),-yawLimit,yawLimit)*weight
    end
  end
  local c,s=math.cos(turn),math.sin(turn)
  return {x=forward.x*c+x*s,y=forward.y*c+y*s,z=forward.z*c+z*s}
end
function M.reset()
  owner,yaw,pitch,yawSpeed,pitchSpeed=nil,0,0,0,0
  angles.yaw,angles.pitch=0,0
  angles.up=nil
  angles.tilt=nil
end
local function damp(value,speed,target,dt)
  -- Exact critically damped response: no overshoot, stable across frame rates.
  local frequency=28
  local delta=value-target
  local velocity=speed+frequency*delta
  local decay=math.exp(-frequency*dt)
  local nextValue=target+(delta+velocity*dt)*decay
  local nextSpeed=(speed-frequency*velocity*dt)*decay
  if math.abs(nextValue-target)<math.rad(.03) and math.abs(nextSpeed)<math.rad(.25) then return target,0 end
  return nextValue,nextSpeed
end
function M.update(direction,dt,vehicle,tilt)
  if owner~=vehicle then M.reset();owner=vehicle end
  local targetYaw,targetPitch=0,0
  if direction then
    local x,y,z=direction.x,direction.y,direction.z
    local horizontal=math.sqrt(x*x+y*y)
    -- At the camera's vertical pole, preserve yaw instead of choosing an
    -- arbitrary heading. Keep the same turn direction when looking behind.
    targetYaw=horizontal>1e-6 and math.atan2(x,-y) or yaw
    if y>0 and math.abs(x)<1e-5 then targetYaw=yaw<0 and -math.pi or math.pi end
    targetPitch=math.atan2(-z,horizontal)
  end
  targetYaw=clamp(targetYaw,-yawLimit,yawLimit)
  targetPitch=clamp(targetPitch,math.rad(-35),math.rad(45))
  -- First-person supplies BeamNG's FFI vec3, which rejects unknown fields.
  local weight=type(direction)=='table' and direction.weight or 1
  targetYaw,targetPitch=targetYaw*weight,targetPitch*weight
  -- Positive UI tilt looks up; apply the static offset even with tracking off.
  targetPitch=clamp(targetPitch-math.rad(tilt or 0),math.rad(-35),math.rad(45))
  local step=clamp(tonumber(dt) or 0,0,.1)
  yaw,yawSpeed=damp(yaw,yawSpeed,targetYaw,step)
  pitch,pitchSpeed=damp(pitch,pitchSpeed,targetPitch,step)
  -- A reversal can retain a little angular velocity; enforce the envelope
  -- on the resulting pose too, rather than only on its destination.
  yaw=clamp(yaw,-yawLimit,yawLimit)
  pitch=clamp(pitch,math.rad(-35),math.rad(45))
  angles.yaw,angles.pitch=yaw,pitch
  angles.up=nil
  angles.tilt=nil
  return angles
end
local function rotation(y,p)
  local c,s,a,b=math.cos(y),math.sin(y),math.cos(p),math.sin(p)
  return {c,-s*a,s*b,s,c*a,-c*b,0,b,a}
end
function M.apply(spec,out,look)
  if not look then return end
  local neck=spec.names['DRIVER:RIG_Nek']
  local head=spec.names['DRIVER:RIG_Head']
  local pivot=m.pos(spec.rest[neck])
  if not spec.headAim then
    -- The authored head already has an upward pitch. Camera angles are
    -- absolute gaze angles in body space, not additional rotations on top
    -- of that bind orientation. Remove its facing offset, retaining roll.
    local forward=m.apply(m.rot(spec.rest[head]),{0,-1,0})
    local y=math.atan2(forward[1],-forward[2])
    local p=math.atan2(-forward[3],math.sqrt(forward[1]^2+forward[2]^2))
    spec.headAim={yaw=y,pitch=p,inverse=m.inverse(rotation(y,p))}
  end
  local aim=spec.headAim
  -- Share movement across the existing neck/head joints. The neck stays
  -- attached to the chest; its small arc carries the head without stretching.
  local neckRotation=rotation((look.yaw-aim.yaw)*.35,(look.pitch-aim.pitch)*.35)
  out[neck]=m.matrix(m.mul(neckRotation,m.rot(spec.rest[neck])),pivot)
  local headPosition=m.add(pivot,m.apply(neckRotation,m.sub(m.pos(spec.rest[head]),pivot)))
  local headRotation=m.mul(rotation(look.yaw,look.pitch),aim.inverse)
  if look.up then
    -- Straight-ahead mode also removes authored head roll and compensates a
    -- rotated Body, keeping the head upright relative to the vehicle's up axis.
    local forward=m.apply(rotation(look.yaw,look.pitch),{0,-1,0})
    local up=look.up
    if look.tilt~=nil then
      local vertical=forward[1]*up[1]+forward[2]*up[2]+forward[3]*up[3]
      local flat={forward[1]-up[1]*vertical,forward[2]-up[2]*vertical,forward[3]-up[3]*vertical}
      local length=m.length(flat)
      if length>1e-7 then
        local c,s=math.cos(look.tilt)/length,math.sin(look.tilt)
        forward={flat[1]*c+up[1]*s,flat[2]*c+up[2]*s,flat[3]*c+up[3]*s}
      end
    end
    local x={up[2]*forward[3]-up[3]*forward[2],up[3]*forward[1]-up[1]*forward[3],up[1]*forward[2]-up[2]*forward[1]}
    local length=m.length(x)
    if length>1e-7 then
      x=m.scale(x,1/length)
      local y=m.scale(forward,-1)
      local z={x[2]*y[3]-x[3]*y[2],x[3]*y[1]-x[1]*y[3],x[1]*y[2]-x[2]*y[1]}
      local desired={x[1],y[1],z[1],x[2],y[2],z[2],x[3],y[3],z[3]}
      headRotation=m.mul(desired,m.inverse(m.rot(spec.rest[head])))
    end
  end
  out[head]=m.matrix(m.mul(headRotation,m.rot(spec.rest[head])),headPosition)
end
return M
end
local default=new()
default.new=new
return default
