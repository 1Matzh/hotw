-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local m=require('hotw/clipIK').rigMath
local function new()
local M={}
local binding
local state={source='inactive',rotation={1,0,0,0,1,0,0,0,1}}
local live,chassis,temp,inverted={},{},{},{}
local function identity(out)
  for i=1,9 do out[i]=(i==1 or i==5 or i==9)and 1 or 0 end
  return out
end
function M.reset()binding=nil;state.source='inactive';state.ref,state.head=nil,nil;identity(state.rotation)end
local function bind(vehicle,data)
  return {owner=vehicle:getID(),data=data,pitch=0,roll=0,pitchSpeed=0,rollSpeed=0}
end
local function spring(value,speed,target,dt)
  local frequency=14
  local delta=value-target;local velocity=speed+frequency*delta;local decay=math.exp(-frequency*dt)
  return target+(delta+velocity*dt)*decay,(speed-frequency*velocity*dt)*decay
end
function M.update(vehicle,data,inverse,dt,enabled,editing)
  if not enabled or editing then M.reset();return end
  if not binding or binding.owner~=vehicle:getID()or binding.data~=data then
    binding=bind(vehicle,data)
  end
  local f,u=vehicle:getDirectionVector(),vehicle:getDirectionVectorUp()
  local l=u:cross(f)
  l,f,u=inverse*l,inverse*(-f),inverse*u
  chassis[1],chassis[2],chassis[3]=l.x,f.x,u.x
  chassis[4],chassis[5],chassis[6]=l.y,f.y,u.y
  chassis[7],chassis[8],chassis[9]=l.z,f.z,u.z
  -- Acceleration drives a critically damped spring for every character.
  -- Native Bob nodes never influence the animation or require hidden dummies.
  local velocity,position=vehicle:getVelocity(),vehicle:getPosition()
  dt=tonumber(dt)or 0
  local previous=binding.velocity
  if not previous or dt>.2 or(binding.position and(position-binding.position):length()>math.max(2,velocity:length()*dt*3))then
    binding.pitch,binding.roll,binding.pitchSpeed,binding.rollSpeed=0,0,0,0
  elseif dt>0 then
    local acceleration=(velocity-previous)/dt
    local forward=vehicle:getDirectionVector();local left=vehicle:getDirectionVectorUp():cross(forward)
    local pitch=math.max(-.35,math.min(.35,acceleration:dot(forward)*-.014))
    local roll=math.max(-.3,math.min(.3,acceleration:dot(left)*.018))
    binding.pitch,binding.pitchSpeed=spring(binding.pitch,binding.pitchSpeed,pitch,dt)
    binding.roll,binding.rollSpeed=spring(binding.roll,binding.rollSpeed,roll,dt)
  end
  binding.velocity,binding.position=velocity,position
  local a,b=math.cos(binding.pitch),math.sin(binding.pitch)
  local c,d=math.cos(binding.roll),math.sin(binding.roll)
  live[1],live[2],live[3],live[4],live[5],live[6],live[7],live[8],live[9]=c,d*b,d*a,0,a,-b,-d,c*b,c*a
  m.mul(chassis,live,temp);m.inverse(chassis,inverted);m.mul(temp,inverted,state.rotation)
  state.source='inertia';return state.rotation
end
function M.apply(spec,out,rotation)
  if not rotation then return end
  local neck,head=spec.names['DRIVER:RIG_Nek'],spec.names['DRIVER:RIG_Head']
  local n,h=out[neck],out[head]
  local x,y,z=n[4],n[8],n[12]
  local dx,dy,dz=h[4]-x,h[8]-y,h[12]-z
  for index=1,2 do
    local pose=index==1 and n or h
    for col=1,3 do
      local a,b,c=pose[col],pose[col+4],pose[col+8]
      pose[col]=rotation[1]*a+rotation[2]*b+rotation[3]*c
      pose[col+4]=rotation[4]*a+rotation[5]*b+rotation[6]*c
      pose[col+8]=rotation[7]*a+rotation[8]*b+rotation[9]*c
    end
  end
  h[4]=x+rotation[1]*dx+rotation[2]*dy+rotation[3]*dz
  h[8]=y+rotation[4]*dx+rotation[5]*dy+rotation[6]*dz
  h[12]=z+rotation[7]*dx+rotation[8]*dy+rotation[9]*dz
end
function M.diagnostics()return state end
return M
end
local default=new()
default.new=new
return default
