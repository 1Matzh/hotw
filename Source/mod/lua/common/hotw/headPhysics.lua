-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local m=require('hotw/clipIK').rigMath
local function new(seatId,seatPath,inertialOnly)
local M={}
local binding
local state={source='inactive',rotation={1,0,0,0,1,0,0,0,1}}
local live,expected,chassis,temp,inverted={},{},{},{},{}
local function identity(out)
  for i=1,9 do out[i]=(i==1 or i==5 or i==9)and 1 or 0 end
  return out
end
local function frame(a,b,c,out)
  local x,y,z=b.x-a.x,b.y-a.y,b.z-a.z
  local length=math.sqrt(x*x+y*y+z*z)
  if not(length>1e-7 and length<10)then return end
  x,y,z=x/length,y/length,z/length
  local u,v,w=c.x-a.x,c.y-a.y,c.z-a.z
  local nx,ny,nz=y*w-z*v,z*u-x*w,x*v-y*u
  length=math.sqrt(nx*nx+ny*ny+nz*nz)
  if not(length>1e-7 and length<10)then return end
  nx,ny,nz=nx/length,ny/length,nz/length
  out=out or {}
  out[1],out[2],out[3]=x,ny*z-nz*y,nx
  out[4],out[5],out[6]=y,nz*x-nx*z,ny
  out[7],out[8],out[9]=z,nx*y-ny*x,nz
  return out
end
function M.reset()binding=nil;state.source='inactive';state.ref,state.head=nil,nil;identity(state.rotation)end
local function bind(vehicle,data)
  local path=seatPath
  local occupants=gameplay_seatOccupants
  if not path and occupants and occupants.getSeats then
    local presence=occupants.getPlayerPresence and occupants.getPlayerPresence(0)
    for _,seat in ipairs(occupants.getSeats(vehicle:getID()))do
      if (seatId and seat.seatId==seatId)or(not seatId and seat.isDriver and(not presence or presence.vehicleId~=vehicle:getID()or seat.seatId==presence.seatId))then path=seat.partPath;break end
    end
  end
  local selected
  for _,prop in pairs(data.props or {})do
    if not inertialOnly and(prop.originalMesh or prop.mesh)=='character_head'and(not path or prop.partPath==path)then
      local nodes=data.nodes or {}
      local a,b,c=nodes[prop.idRef],nodes[prop.idX],nodes[prop.idY]
      if a and b and c then
        local rest=frame(a.pos,b.pos,c.pos)
        if rest then selected={ref=prop.idRef,x=prop.idX,y=prop.idY,rest=rest};break end
      end
    end
  end
  return {owner=vehicle:getID(),data=data,native=selected,pitch=0,roll=0,pitchSpeed=0,rollSpeed=0}
end
local function spring(value,speed,target,dt)
  local frequency,damping=14,10
  local steps=math.max(1,math.ceil(dt*240));local h=dt/steps
  for _=1,steps do speed=speed+((target-value)*frequency*frequency-2*damping*speed)*h;value=value+speed*h end
  return value,speed
end
function M.update(vehicle,data,inverse,dt,enabled,editing)
  if not enabled or editing then M.reset();return end
  if not binding or binding.owner~=vehicle:getID()or binding.data~=data then
    binding=bind(vehicle,data)
    state.ref=binding.native and binding.native.ref or nil
    state.head=binding.native and binding.native.x or nil
  end
  local f,u=vehicle:getDirectionVector(),vehicle:getDirectionVectorUp()
  local l=u:cross(f)
  l,f,u=inverse*l,inverse*(-f),inverse*u
  chassis[1],chassis[2],chassis[3]=l.x,f.x,u.x
  chassis[4],chassis[5],chassis[6]=l.y,f.y,u.y
  chassis[7],chassis[8],chassis[9]=l.z,f.z,u.z
  local native=binding.native
  if native then
    local a=inverse*vehicle:getNodePosition(native.ref)
    local b=inverse*vehicle:getNodePosition(native.x)
    local c=inverse*vehicle:getNodePosition(native.y)
    if frame(a,b,c,live)then
      m.mul(chassis,native.rest,expected)
      m.inverse(expected,inverted)
      m.mul(live,inverted,state.rotation)
      state.source='native occupant';return state.rotation
    end
    state.source='unavailable';return
  end
  -- Older vehicles have no physical occupant. Use a small inertial response
  -- without adding nodes, changing vehicle mass or installing vehicle hooks.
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
M.frame=frame
return M
end
local default=new()
default.new=new
return default
