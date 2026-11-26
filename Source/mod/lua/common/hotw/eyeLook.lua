-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Shared eye pivots are fixed in head space; only their rotations animate.
local M={}
local mathRig=require('hotw/clipIK').rigMath
local profiles
local identity={1,0,0,0,1,0,0,0,1}
local sides={'L','R'}
-- Reach 95% of a new gaze direction in about 50 ms. Hold timing is separate:
-- eyes should dart between targets rather than slowly track across the face.
local gazeResponse=60
local function clamp(x,a,b)return math.max(a,math.min(b,x))end
function M.prepare(spec,character)
  local head=spec.names['motion.head']
  local left,right=spec.names['motion.eye.L'],spec.names['motion.eye.R']
  if not(head and left and right)then return end
  if not profiles then local data=jsonReadFile('/hotw/eyeRig.json');profiles=data and data.characters or {}end
  local profile=profiles[character or 'default']
  local eyes={head=head,enabled=profile and profile.enabled==true,rows={}}
  for _,side in ipairs(sides)do
    local index=side=='L'and left or right
    local localPose=mathRig.relative(spec.bind[head],spec.bind[index])
    if profile and profile.eyes[side]then local p=profile.eyes[side].position;localPose=mathRig.matrix(identity,p)end
    spec.bind[index]=mathRig.compose(spec.bind[head],localPose)
    spec.rest[index]=mathRig.compose(spec.rest[head],localPose)
    eyes.rows[side]={index=index,localPose=localPose}
  end
  spec.eyes=eyes
end
function M.attach(spec,out)
  if not spec.eyes then return end
  for _,side in ipairs(sides)do
    local row=spec.eyes.rows[side];local a={};for n=1,16 do a[n]=row.localPose[n]end
    local scale=spec.sizes and spec.sizes.body or 1;a[4],a[8],a[12]=a[4]*scale,a[8]*scale,a[12]*scale
    out[row.index]=mathRig.compose(out[spec.eyes.head],a)
  end
end
function M.new(seed)
  local A={};local previousSpec,owner,time=nil,nil,0
  local rows={L={yaw=0,pitch=0,localPose={},world={}},R={yaw=0,pitch=0,localPose={},world={}}}
  local status={enabled=false,following=false,L={},R={}}
  function A.reset()
    previousSpec,owner,time=nil,nil,0
    for _,side in ipairs(sides)do rows[side].yaw,rows[side].pitch=0,0 end
  end
  function A.apply(spec,out,camera,forward,follow,dt,id,idleDt,enabled)
    local eyes=spec.eyes;if not eyes then return end
    if previousSpec~=spec or owner~=id then A.reset();previousSpec,owner=spec,id end
    if enabled==false then
      status.enabled,status.following=false,false
      local scale=spec.sizes and spec.sizes.body or 1
      for _,side in ipairs(sides)do
        local definition,state=eyes.rows[side],rows[side]
        local pose=state.localPose
        for n=1,16 do pose[n]=definition.localPose[n]end
        pose[4],pose[8],pose[12]=pose[4]*scale,pose[8]*scale,pose[12]*scale
        out[definition.index]=mathRig.compose(out[eyes.head],pose,state.world)
        state.yaw,state.pitch=0,0
        status[side].yaw,status[side].pitch=0,0
      end
      return
    end
    dt=clamp(tonumber(dt)or 0,0,.1);time=time+clamp(tonumber(idleDt)or dt,0,.1)
    local phase=math.floor(time/2.7);local offset=(seed or 0)*1.731+(tonumber(id)or 0)%29
    local idleYaw=math.rad(3.8)*math.sin(phase*2.399+offset)
    local idlePitch=math.rad(1.1)*math.sin(phase*1.713+offset*.7)
    local h=out[eyes.head];local scale=spec.sizes and spec.sizes.body or 1
    status.enabled=eyes.enabled;status.following=eyes.enabled and follow==true
    for _,side in ipairs(sides)do
      local definition=eyes.rows[side];local state=rows[side];local localPose=state.localPose
      local p=definition.localPose;local px,py,pz=p[4]*scale,p[8]*scale,p[12]*scale
      local yaw,pitch=0,0
      if eyes.enabled then
        yaw,pitch=idleYaw,idlePitch
        if follow and(camera or forward)then
          local x,y,z
          if forward then x,y,z=forward.x,forward.y,forward.z
          else
            x=camera.x-(h[4]+h[1]*px+h[2]*py+h[3]*pz)
            y=camera.y-(h[8]+h[5]*px+h[6]*py+h[7]*pz)
            z=camera.z-(h[12]+h[9]*px+h[10]*py+h[11]*pz)
          end
          local a,b,c=h[1]*x+h[5]*y+h[9]*z,h[2]*x+h[6]*y+h[10]*z,h[3]*x+h[7]*y+h[11]*z
          if b<-.0001 then
            yaw=clamp(math.atan2(a,-b),math.rad(-28),math.rad(28))
            pitch=clamp(math.atan2(-c,math.sqrt(a*a+b*b)),math.rad(-20),math.rad(18))
          end
        end
      end
      local alpha=1-math.exp(-dt*gazeResponse)
      state.yaw=state.yaw+(yaw-state.yaw)*alpha;state.pitch=state.pitch+(pitch-state.pitch)*alpha
      local c,s,a,b=math.cos(state.yaw),math.sin(state.yaw),math.cos(state.pitch),math.sin(state.pitch)
      localPose[1],localPose[2],localPose[3],localPose[4]=c,-s*a,s*b,px
      localPose[5],localPose[6],localPose[7],localPose[8]=s,c*a,-c*b,py
      localPose[9],localPose[10],localPose[11],localPose[12]=0,b,a,pz
      localPose[13],localPose[14],localPose[15],localPose[16]=0,0,0,1
      out[definition.index]=mathRig.compose(h,localPose,state.world)
      status[side].yaw,status[side].pitch=math.deg(state.yaw),math.deg(state.pitch)
    end
  end
  function A.diagnostics()return status end
  return A
end
return M
