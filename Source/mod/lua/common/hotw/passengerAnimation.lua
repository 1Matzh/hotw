-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- The same local additive sampling as the driver, with an independent seat clock.
local M={}
local m=require('hotw/clipIK').rigMath
local sample=require('hotw/idleAnimation').sample
local clip
local identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
function M.load()
  if not clip then
    clip=assert(jsonReadFile('/hotw/rigged/passengers.json'),'Missing passenger animation')
    assert(clip.schema==1 and clip.stride==7 and clip.frames>1 and clip.duration>0,'Invalid passenger animation')
  end
  return clip
end
function M.new(spec,base,seed)
  local A={};local data=M.load();local clock=0;local playing=false
  local offset=((seed or 0)%11)/11*data.duration
  local neck,head=spec.names['DRIVER:RIG_Nek'],spec.names['DRIVER:RIG_Head']
  local rows,moving={},{};A.dynamic={}
  local status={phase=0,frames=data.frames,duration=data.duration,enabled=true}
  for i,b in ipairs(spec.nodes)do
    rows[i]={base=b.parent>0 and m.relative(base[b.parent],base[i])or base[i],track=data.joints[b.name],localPose={},delta={}}
    moving[i]=rows[i].track~=nil or i==neck or i==head or moving[b.parent]==true
    if not moving[i]then rows[i].fixed=base[i]end
    if rows[i].track or i==neck or i==head or b.parent==neck or b.parent==head then A.dynamic[#A.dynamic+1]=i end
  end
  function A.apply(out,aim,dt)
    local replay=core_replay and core_replay.state
    if replay and replay.state=='playback'then
      local now=replay.framePositionSeconds or replay.positionSeconds
      if type(now)=='number'and now==now then clock=math.max(0,now)end;playing=true
    else
      if playing then clock=0;playing=false end
      if type(dt)=='number'and dt==dt then clock=clock+math.max(0,math.min(dt,1))end
    end
    status.phase=((clock+offset)%data.duration)/data.duration
    for i,b in ipairs(spec.nodes)do
      local row=rows[i];local localPose=row.base
      if i==neck or i==head then localPose=m.relative(aim[b.parent],aim[i],row.localPose)end
      if row.track then localPose=m.compose(localPose,sample(row.track,data.frames,status.phase,row.delta),row.localPose)end
      if row.fixed then for n=1,16 do out[i][n]=row.fixed[n]end
      else out[i]=b.parent>0 and m.compose(out[b.parent],localPose,out[i])or m.compose(localPose,identity,out[i])end
    end
    return out
  end
  function A.diagnostics()return status end
  return A
end
return M
