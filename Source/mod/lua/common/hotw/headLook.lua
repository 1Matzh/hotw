-- Camera look in the seated rig's axes: X left, Y back, Z up.
-- Conservative animation limits, in radians; camera roll never twists the neck.
local M={}
local m=require('hotw/clipIK').rigMath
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
function M.reset()
  owner,yaw,pitch,yawSpeed,pitchSpeed=nil,0,0,0,0
  angles.yaw,angles.pitch=0,0
end
local function damp(value,speed,target,dt)
  -- Exact critically damped response: no overshoot, stable across frame rates.
  local frequency=18
  local delta=value-target
  local velocity=speed+frequency*delta
  local decay=math.exp(-frequency*dt)
  local nextValue=target+(delta+velocity*dt)*decay
  if math.abs(nextValue-target)<1e-5 and math.abs(speed)<1e-4 then return target,0 end
  return nextValue,(speed-frequency*velocity*dt)*decay
end
function M.update(direction,dt,vehicle)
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
  targetYaw=clamp(targetYaw,math.rad(-45),math.rad(45))
  targetPitch=clamp(targetPitch,math.rad(-35),math.rad(45))
  -- First-person supplies BeamNG's FFI vec3, which rejects unknown fields.
  local weight=type(direction)=='table' and direction.weight or 1
  targetYaw,targetPitch=targetYaw*weight,targetPitch*weight
  local step=clamp(tonumber(dt) or 0,0,.1)
  yaw,yawSpeed=damp(yaw,yawSpeed,targetYaw,step)
  pitch,pitchSpeed=damp(pitch,pitchSpeed,targetPitch,step)
  -- A reversal can retain a little angular velocity; enforce the envelope
  -- on the resulting pose too, rather than only on its destination.
  yaw=clamp(yaw,math.rad(-45),math.rad(45))
  pitch=clamp(pitch,math.rad(-35),math.rad(45))
  angles.yaw,angles.pitch=yaw,pitch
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
  out[head]=m.matrix(m.mul(headRotation,m.rot(spec.rest[head])),headPosition)
end
return M
