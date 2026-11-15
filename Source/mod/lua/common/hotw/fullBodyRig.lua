-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- One pose for one skinned character. Sample calibrated steering
-- locals continuously, solve arms from fixed shoulders, retain exact palms.
local M={}
local ik=require('hotw/clipIK')
local m=ik.rigMath
local meta
local function normalized(a,scale,out)
  out=out or{}
  out[1],out[2],out[3],out[4],out[5],out[6],out[7],out[8],out[9],out[10],out[11],out[12],out[13],out[14],out[15],out[16]=
    a[1]/scale,a[2]/scale,a[3]/scale,a[4],a[5]/scale,a[6]/scale,a[7]/scale,a[8],a[9]/scale,a[10]/scale,a[11]/scale,a[12],0,0,0,1
  return out
end
local function globals(poses,phase,workspace)
  local out=workspace and workspace.globals or {}
  for i,b in ipairs(meta.bones) do
    local a=m.sample(poses,i,meta.frames,phase,workspace and workspace.sample,workspace)
    if b.parent>0 then out[i]=m.compose(out[b.parent],a,workspace and out[i])
    elseif workspace then
      out[i]=out[i] or {};for n=1,16 do out[i][n]=a[n] end
    else out[i]=a end
  end
  return out
end
function M.prepare(calibrated,feetPath,sizes,character)
  meta=meta or assert(jsonReadFile('/hotw/rigged/skeleton.json'))
  local spec={frames=meta.frames,neutral=meta.neutral,meta=meta,nodes=meta.bones,poses={},names={},sides={}}
  for i,b in ipairs(meta.bones) do
    local raw=assert(calibrated:match('id="'..b.id..'_anim_pose_array"[^>]*>(.-)</float_array>'))
    local values={}; for v in raw:gmatch('%S+') do values[#values+1]=assert(tonumber(v)) end
    assert(#values>=meta.frames*16,'Missing calibrated steering pose')
    spec.poses[i]=values; spec.names[b.name]=i
    spec.sides[i]=b.name:match('RIG_Arm_([LR])$') or (b.parent>0 and spec.sides[b.parent] or nil)
  end
  -- COLLADA steering contains a constant uniform scale on the root. Native
  -- default-node setters carry only position/rotation. Bake that scale into
  -- child translations and matching inverse binds instead of losing it.
  local rootPose=spec.poses[1]
  spec.scale=m.length({rootPose[1],rootPose[5],rootPose[9]})
  for i,b in ipairs(meta.bones) do
    local values=spec.poses[i]
    for offset=0,#values-16,16 do
      if b.parent==0 then
        for _,n in ipairs({1,2,3,5,6,7,9,10,11}) do values[offset+n]=values[offset+n]/spec.scale end
      else for _,n in ipairs({4,8,12}) do values[offset+n]=values[offset+n]*spec.scale end end
    end
  end
  spec.rest=globals(spec.poses,(meta.neutral-1)/(meta.frames-1))
  -- Skin bind matrices describe a straight forearm. The steering clip's
  -- neutral frame already bends the wrist and must not be its bind reference.
  spec.bind={}
  for i,b in ipairs(meta.bones)do
    local raw=assert(calibrated:match('<node[^>]*id="'..b.id..'"[^>]*>%s*<matrix[^>]*>(.-)</matrix>'))
    local a={};for v in raw:gmatch('%S+')do a[#a+1]=assert(tonumber(v))end
    local global=b.parent>0 and m.compose(spec.bind[b.parent],a)or a
    -- Keep source transforms for child composition, then normalize globals.
    spec.bind[i]=global
  end
  for i,a in ipairs(spec.bind)do spec.bind[i]=normalized(a,spec.scale)end
  local left=spec.rest[spec.names['DRIVER:RIG_Arm_L']]
  local right=spec.rest[spec.names['DRIVER:RIG_Arm_R']]
  local lateral=m.sub(m.pos(left),m.pos(right))
  spec.lateral=m.scale(lateral,1/m.length(lateral))
  spec.feet=assert(jsonReadFile(feetPath or '/hotw/rigged/feet.json'),'Missing sole contacts').contacts
  spec.legs={}
  for _,side in ipairs({'L','R'}) do
    spec.legs[side]={hip=spec.names['DRIVER:RIG_Leg_'..side],knee=spec.names['DRIVER:RIG_Shin_'..side],
      ankle=spec.names['DRIVER:RIG_Hill_'..side],toe=spec.names['DRIVER:RIG_Foot_'..side]}
  end
  require('hotw/eyeLook').prepare(spec,character)
  require('hotw/sizeRig').prepare(spec,sizes)
  for _,leg in pairs(spec.legs) do
    local h,k,a=m.pos(spec.rest[leg.hip]),m.pos(spec.rest[leg.knee]),m.pos(spec.rest[leg.ankle])
    leg.upper=m.length(m.sub(k,h));leg.lower=m.length(m.sub(a,k));leg.length=leg.upper+leg.lower
    leg.maximumReach=math.sqrt(leg.upper*leg.upper+leg.lower*leg.lower+2*leg.upper*leg.lower*math.cos(math.rad(12)))
  end
  return spec
end
function M.resize(spec,sizes)
  require('hotw/sizeRig').prepare(spec,sizes)
  for _,leg in pairs(spec.legs)do
    local h,k,a=m.pos(spec.rest[leg.hip]),m.pos(spec.rest[leg.knee]),m.pos(spec.rest[leg.ankle])
    leg.upper=m.length(m.sub(k,h));leg.lower=m.length(m.sub(a,k));leg.length=leg.upper+leg.lower
    leg.maximumReach=math.sqrt(leg.upper*leg.upper+leg.lower*leg.lower+2*leg.upper*leg.lower*math.cos(math.rad(12)))
  end
  spec.sampleCache,spec.editorReference,spec.stillFeet,spec.shiftRest,spec.liveRestOriginal=nil,nil,nil,nil,nil
  spec.idleAnimation,spec.leverTransition,spec.reachLimits=nil,nil,nil
  return spec
end
local function dot(a,b) return a[1]*b[1]+a[2]*b[2]+a[3]*b[3] end
local function unit(v) return m.scale(v,1/math.max(1e-12,m.length(v))) end
local function cross(a,b) return {a[2]*b[3]-a[3]*b[2],a[3]*b[1]-a[1]*b[3],a[1]*b[2]-a[2]*b[1]} end
function M.restFoot(spec,side,floor,hasClutch)
  local ankle=m.compose(floor,spec.rest[spec.legs[side].ankle])
  if side=='L' and not hasClutch then
    local offset=m.apply(m.rot(floor),m.scale(spec.lateral,.12))
    ankle=m.matrix(m.rot(ankle),m.add(m.pos(ankle),offset))
  end
  return ankle
end
local function basis(forward,up)
  if m.length(up)<1e-7 then up=cross(forward,math.abs(forward[1])<.8 and {1,0,0} or {0,1,0}) end
  up=unit(up)
  forward=m.sub(forward,m.scale(up,dot(forward,up)))
  if m.length(forward)<1e-7 then forward=cross(up,math.abs(up[1])<.8 and {1,0,0} or {0,1,0}) end
  forward=unit(forward)
  local x=unit(cross(forward,up))
  return {x[1],forward[1],up[1],x[2],forward[2],up[2],x[3],forward[3],up[3]}
end
-- Match the measured ball/sole contact to a moving pad, not the ankle to its
-- pivot. The foot's forward direction follows the pad's length, toes upward.
function M.footFrame(spec,side,pad)
  local contact=spec.feet[side]
  local rotation=m.mul(basis(pad.forward,pad.normal),m.inverse(basis(contact.forward,contact.up)))
  local heelToe=side=='R'and pad.heelToe
  pad.heelToeWeight=nil
  if heelToe and contact.heel and heelToe.weight>1e-7 then
    local heel=m.sub(contact.heel,contact.position);local length=m.length(heel)
    local delta=m.sub(heelToe.position,pad.position);local axis=heelToe.forward
    local axisLength=axis and m.length(axis)or 0
    if length>1e-7 and axisLength>1e-7 and m.length(delta)<length*1.5 then
      axis=m.scale(axis,1/axisLength)
      local projection=dot(delta,axis)
      local perpendicular=math.max(0,dot(delta,delta)-projection*projection)
      if perpendicular<length*length then
        -- Intersect the accelerator's length axis with the rigid shoe's
        -- reach sphere around the brake toe. Use the lower contact on that
        -- axis, rather than stretching the boot to two arbitrary pad centers.
        local offset=-projection-math.sqrt(length*length-perpendicular)
        local goal=m.add(delta,m.scale(axis,offset))
        local original=m.apply(rotation,heel)
        local turn=m.between(original,goal)
        local weight=math.max(0,math.min(1,heelToe.weight))
        -- Fade at the physical reach boundary, where the intersection's
        -- derivative becomes steep. Wide pedalboxes keep the brake pose.
        local t=math.max(0,math.min(1,(math.sqrt(perpendicular)/length-.9)/.1))
        weight=weight*(1-t*t*(3-2*t))
        if weight<1 then
          local identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
          local pair={};for n=1,16 do pair[n]=identity[n]end
          local target=m.matrix(turn,{0,0,0});for n=1,16 do pair[n+16]=target[n]end
          turn=m.rot(m.sample({pair},1,2,weight))
        end
        rotation=m.mul(turn,rotation)
        pad.heelToeWeight=weight
      end
    end
  end
  return m.matrix(rotation,m.sub(pad.position,m.apply(rotation,contact.position)))
end
function M.freezeFeet(spec,feet,floor,enabled,editing)
  if enabled~=false or editing then spec.stillFeet=nil;return feet end
  if not spec.stillFeet then
    spec.stillFeet={}
    for _,side in ipairs({'L','R'}) do
      local target=feet[side]
      local ankle=target.ankle or M.footFrame(spec,side,target)
      spec.stillFeet[side]={ankle=m.relative(floor,ankle),mesh=target.mesh}
    end
  end
  -- Freeze in the physical cabin, never in world or rotated Body space.
  for _,side in ipairs({'L','R'}) do
    local still=spec.stillFeet[side];local ankle=m.compose(floor,still.ankle)
    feet[side]={ankle=ankle,resting=true,mesh=still.mesh,
      position=m.add(m.pos(ankle),m.apply(m.rot(ankle),spec.feet[side].position))}
  end
  return feet
end
local function extendedKnee(leg,hip,restKnee,ankle,seated)
  local upper,lower,total=leg.upper,leg.lower,leg.length
  local delta=m.sub(ankle,hip);local distance=m.length(delta)
  -- The slider blends into the two-bone solution at every contact distance.
  -- Do not gate it on reach: nearby pedals must respond to repeated edits too.
  if distance<1e-7 or total<1e-7 then return seated,0 end
  local direction=m.scale(delta,1/distance)
  local hint=m.sub(restKnee,hip)
  local pole=m.sub(hint,m.scale(direction,dot(hint,direction)))
  if m.length(pole)<1e-7 then
    pole=m.sub({0,0,1},m.scale(direction,direction[3]))
    if m.length(pole)<1e-7 then pole=cross(direction,{1,0,0}) end
  end
  -- A 12-degree bend prevents a locked or inverted knee. Beyond physical
  -- reach, stretch both segments proportionally and leave the foot on target.
  local maximum=leg.maximumReach
  local soft=total*.01;local reach=distance
  if reach>maximum-soft then reach=maximum-soft*math.exp(-(reach-(maximum-soft))/soft) end
  reach=math.max(math.abs(upper-lower)+1e-7,reach)
  local along=(upper*upper-lower*lower+reach*reach)/(2*reach)
  local height=math.sqrt(math.max(0,upper*upper-along*along))
  local solved=m.add(hip,m.scale(m.add(m.scale(direction,along),m.scale(unit(pole),height)),distance/reach))
  return solved,1
end
local function legs(spec,out,targets,extension)
  for _,side in ipairs({'L','R'}) do
    local target=targets and targets[side]
    if target then
      target.kneeExtension=0
      target.reachLimited=nil;target.reachError=nil
      local indices=spec.legs[side]
      local b,c=spec.rest[indices.knee],spec.rest[indices.ankle]
      local knee,w=m.pos(b),m.pos(c)
      local ankle=target.ankle or M.footFrame(spec,side,target)
      local hip=spec.rest[indices.hip];local h=m.pos(hip)
      local upper=indices.upper
      if not target.resting or m.length(m.sub(m.pos(ankle),w))>1e-7 then
        local contact=m.pos(ankle)
        -- Nearby contacts retain the authored ankle-led seated posture.
        local sole=spec.feet[side]
        local toe=m.add(contact,m.apply(m.rot(ankle),sole.position))
        local originalToe=m.add(w,m.apply(m.rot(c),sole.position))
        local lateral=dot(m.sub(toe,originalToe),spec.lateral)*.2
        local depth=(contact[2]-w[2])*.15
        local rise=math.max(0,(contact[3]-w[3])*.15+(contact[2]-w[2])*.1)
        knee={b[4]+math.max(-.03,math.min(.03,lateral)),
          b[8]+math.max(-.025,math.min(.025,depth)),b[12]+math.min(.02,rise)}
        if extension>0 then
          local solved,weight=extendedKnee(indices,h,m.pos(b),contact,knee)
          knee=m.add(knee,m.scale(m.sub(solved,knee),extension));target.kneeExtension=weight*extension
        end
        out[indices.hip]=m.matrix(m.mul(m.between(m.sub(m.pos(b),h),m.sub(knee,h)),m.rot(hip)),h)
        target.kneeOffset=dot(m.sub(knee,m.pos(b)),spec.lateral)
        target.thighLength=m.length(m.sub(knee,h));target.originalThighLength=upper
      end
      target.kneeRiseLimit=.02;target.kneeDepthLimit=.025;target.kneeLateralLimit=.03
      target.originalCalfLength=indices.lower
      target.calfLength=m.length(m.sub(m.pos(ankle),knee))
      local contact=m.pos(ankle)
      -- Keep the proximal calf's authored roll; the prepared skin blends
      -- progressively into the ankle so its cuff follows the shoe's twist.
      -- Calf length changes are absorbed by those fixed asset weights.
      local shin=m.rot(b)
      local direction=m.sub(contact,knee)
      if m.length(direction)>1e-7 then shin=m.mul(m.between(m.sub(w,m.pos(b)),direction),shin) end
      out[indices.knee]=m.matrix(shin,knee)
      out[indices.ankle]=ankle
      -- The prepared boot is rigidly weighted to Hill. Reuse its existing
      -- Foot node as a positional calf endpoint with the same rotation delta
      -- as Shin. Linear skin weights then stretch the calf along its length
      -- without folding it when the pedal rotates the shoe.
      local delta=m.mul(shin,m.inverse(m.rot(b)))
      local toe=spec.rest[indices.toe]
      out[indices.toe]=m.matrix(m.mul(delta,m.rot(toe)),
        m.add(contact,m.apply(delta,m.sub(m.pos(toe),w))))
    end
  end
end
local function armElbow(shoulder,a,b,target,upper,lower)
  local delta=m.sub(target,shoulder);local distance=m.length(delta)
  local authored=m.sub(target,a)
  local direction=unit(distance>1e-8 and delta or authored)
  -- Transport the authored bend plane to the new shoulder/contact axis.
  -- Using b-shoulder as the pole also changes the inferred bone lengths when
  -- Body moves, and disagrees with the straight-arm reach test.
  local hint=m.apply(m.between(authored,direction),m.sub(b,a))
  local pole=m.sub(hint,m.scale(direction,dot(hint,direction)))
  if m.length(pole)<1e-7 then pole=cross(direction,math.abs(direction[1])<.8 and {1,0,0} or {0,1,0}) end
  -- Soft reach approaches full extension continuously. Stretch both segments
  -- together to keep the hand exact instead of abruptly switching to a line.
  local total=upper+lower;local soft=total*.08;local start=total-soft
  local reach=distance
  if reach>start then reach=start+soft*(1-math.exp(-(reach-start)/soft)) end
  reach=math.max(math.abs(upper-lower)+1e-6,math.min(total-1e-6,reach))
  local stretch=math.max(1,distance/reach)
  local along=(upper*upper-lower*lower+reach*reach)/(2*reach)
  local height=math.sqrt(math.max(0,upper*upper-along*along))
  return m.add(shoulder,m.scale(m.add(m.scale(direction,along),m.scale(unit(pole),height)),stretch))
end
-- The live renderer owns these buffers. Callers without a workspace retain
M.solveArmElbow=armElbow
-- independent pose snapshots (tools, comparisons and editor diagnostics).
function M.workspace()
  return {globals={},sample={},next={},a={},b={},inverse={},delta={},axis={},turn={},rotation={},locals={},out={},matrices={},
    editor={out={},position={},sample={},a={},b={},inverse={},delta={},axis={},turn={},rotation={}}}
end
function M.pose(spec,phase,wheel,edit,positions,angle,elbowWidth,feet,look,workspace,shift,animation,idle,limitStretch,body)
  local extension=tonumber(body and body.legExtension or edit and edit.values and edit.values.arms and edit.values.arms.legExtension)or 0
  -- The authored clip depends on steering/editor values, not wheel movement.
  -- Keep that sampling while still solving contact against the live wheel.
  local key=edit and angle or phase
  local cached=spec.sampleCache
  local changed=not cached or cached.edit~=edit or cached.key~=key or cached.revision~=(edit and edit.revision)
  if not changed and edit then
    for slot in ipairs(edit.clips) do
      if cached.positions[slot]~=(positions[slot] or .5) then changed=true; break end
    end
  end
  if changed then
    local pose=edit and(edit.live and ik.liveEditorPose(edit,angle,workspace and workspace.editor)or ik.debugEditorSkeleton(edit,positions,angle).globals)or globals(spec.poses,phase,workspace)
    if edit then for i,a in ipairs(pose) do pose[i]=normalized(a,spec.scale,workspace and a) end end
    cached={edit=edit,key=key,pose=pose,positions={},revision=edit and edit.revision}
    if edit then for slot in ipairs(edit.clips) do cached.positions[slot]=positions[slot] or .5 end end
    spec.sampleCache=cached
  end
  local liveReference
  if edit and edit.live then
    liveReference=spec.editorReference
    if not liveReference or liveReference.edit~=edit or liveReference.revision~=edit.revision then
      -- Natural elbow compensation can change a shoulder in the neutral pose.
      -- Refresh neutral references without reparsing/reloading the character,
      -- so live placement and separately baked clips have the same roots.
      local neutral=ik.liveEditorPose(edit,0);local shoulders={};local pivot=m.pos(spec.rest[1])
      spec.liveRestOriginal=spec.liveRestOriginal or{rest=spec.rest,lateral=spec.lateral}
      local rest={};for i,a in ipairs(spec.liveRestOriginal.rest)do rest[i]=a end
      -- Shift grips/paddles use the calibrated neutral locals too. Refresh
      -- their small reference tables, not the character mesh/source clip.
      for i,side in pairs(spec.sides)do
        local p=m.pos(neutral[i]);local hand=spec.names['DRIVER:RIG_HAND_'..side]
        if spec.handBones[i]then
          local wrist=m.pos(neutral[hand])
          p=m.add(m.add(pivot,m.scale(m.sub(wrist,pivot),spec.sizes.body)),m.scale(m.sub(p,wrist),spec.sizes.hands))
        else p=m.add(pivot,m.scale(m.sub(p,pivot),spec.sizes.body))end
        rest[i]=m.matrix(m.rot(normalized(neutral[i],spec.scale)),p)
      end
      spec.rest=rest
      for _,side in ipairs({'L','R'})do
        local p=m.pos(neutral[spec.names['DRIVER:RIG_Arm_'..side]])
        shoulders[side]=m.add(pivot,m.scale(m.sub(p,pivot),spec.sizes.body))
      end
      local lateral=m.sub(shoulders.L,shoulders.R)
      liveReference={edit=edit,revision=edit.revision,shoulders=shoulders,lateral=unit(lateral)}
      spec.editorReference=liveReference
      spec.lateral=liveReference.lateral
      spec.shiftRest,spec.idleAnimation,spec.leverTransition,spec.reachLimits=nil,nil,nil,nil
    end
  else
    spec.editorReference=nil
    if spec.liveRestOriginal then
      spec.rest,spec.lateral=spec.liveRestOriginal.rest,spec.liveRestOriginal.lateral
      spec.liveRestOriginal=nil
      spec.shiftRest,spec.idleAnimation,spec.leverTransition,spec.reachLimits=nil,nil,nil,nil
    end
  end
  local authored=idle and require('hotw/idleAnimation').authored(spec,cached.pose,idle,shift)or cached.pose
  local out,locals=workspace and workspace.out or {},workspace and workspace.locals or {}
  local matrices=workspace and workspace.matrices
  local elbows={}
  for _,side in ipairs({'L','R'}) do
    local u=spec.names['DRIVER:RIG_Arm_'..side]
    local f=spec.names['DRIVER:RIG_ForeArm_'..side]
    local h=spec.names['DRIVER:RIG_HAND_'..side]
    local s=liveReference and liveReference.shoulders[side]or m.pos(spec.rest[u]); local a=m.compose(wheel,authored[u])
    local b=m.compose(wheel,authored[f]); local c=m.compose(wheel,authored[h])
    local upper=m.length(m.sub(m.pos(b),m.pos(a)))*spec.sizes.body
    local lower=m.length(m.sub(m.pos(c),m.pos(b)))*spec.sizes.body
    local target=m.pos(c)
    local sourceWrist=target
    if spec.handFactor~=1 then target=m.add(target,m.apply(m.rot(c),m.scale(spec.wheelGrips[side],1-spec.handFactor)))end
    local elbow=armElbow(s,m.pos(a),m.pos(b),target,upper,lower)
    -- Width is measured in the seated driver's frame, so a tilted/deformed
    -- wheel cannot reverse it. Move only the elbow; fixed shoulders and exact
    -- palms take priority, with the continuous sleeve stretching as needed.
    local width=tonumber(elbowWidth) or 0
    elbow=m.add(elbow,m.scale(liveReference and liveReference.lateral or spec.lateral,width*(side=='L' and 1 or -1)))
    elbows[side]={s=s,e=elbow,w=target,sourceWrist=sourceWrist,
      upper=m.mul(m.between(m.sub(m.pos(b),m.pos(a)),m.sub(elbow,s)),m.rot(a)),
      lower=m.mul(m.between(m.sub(target,m.pos(b)),m.sub(target,elbow)),m.rot(b))}
  end
  for i,b in ipairs(meta.bones) do
    local side=spec.sides[i]
    if side and matrices and not matrices[i] then matrices[i]={} end
    local destination=matrices and matrices[i]
    if not side then out[i]=spec.rest[i]
    elseif b.name=='DRIVER:RIG_Arm_'..side then out[i]=m.matrix(elbows[side].upper,elbows[side].s,destination)
    elseif b.name=='DRIVER:RIG_ForeArm_'..side then out[i]=m.matrix(elbows[side].lower,elbows[side].e,destination)
    elseif spec.handBones[i] and spec.handFactor~=1 then
      local wrist,goal=elbows[side].sourceWrist,elbows[side].w
      local value=m.compose(wheel,authored[i],destination)
      value[4]=goal[1]+(value[4]-wrist[1])*spec.handFactor
      value[8]=goal[2]+(value[8]-wrist[2])*spec.handFactor
      value[12]=goal[3]+(value[12]-wrist[3])*spec.handFactor
      out[i]=value
    elseif b.name=='DRIVER:RIG_ForeArm_END_'..side and(spec.sizes.body~=1 or spec.handFactor~=1)then
      local f=spec.names['DRIVER:RIG_ForeArm_'..side];local h=spec.names['DRIVER:RIG_HAND_'..side]
      local offset=m.relative(authored[f],authored[i])
      local length=m.length(m.sub(m.pos(authored[h]),m.pos(authored[f])))
      local stretch=m.length(m.sub(elbows[side].w,elbows[side].e))/math.max(1e-9,length)
      out[i]=m.matrix(m.mul(elbows[side].lower,m.rot(offset)),m.add(elbows[side].e,m.apply(elbows[side].lower,m.scale(m.pos(offset),stretch))),destination)
    else out[i]=m.compose(wheel,authored[i],destination) end
  end
  if edit and edit.values then
    local closure=require('hotw/handClosure')
    for _,side in ipairs({'L','R'})do closure.apply(spec,out,side,edit.values[side].closure or 0)end
  end
  if shift then require('hotw/shiftAnimation').apply(spec,out,shift,workspace,wheel) end
  if shift and shift.horn then require('hotw/hornAnimation').apply(spec,out,shift.horn,wheel)end
  legs(spec,out,feet,extension)
  require('hotw/headLook').apply(spec,out,look)
  if idle then require('hotw/idleAnimation').head(spec,out,idle)end
  if look and look.physics then require('hotw/headPhysics').apply(spec,out,look.physics)end
  if look and look.eyeState then look.eyeState.apply(spec,out,look.eyeCamera,look.eyeForward,look.eyeFollow,look.eyeDt,look.eyeOwner,look.eyeIdleDt,look.eyeEnabled)
  else require('hotw/eyeLook').attach(spec,out)end
  spec.limbLimitsEnabled=limitStretch==true
  if spec.limbLimitsEnabled then require('hotw/reachLimits').apply(spec,out,feet,shift,extension)
  elseif shift then shift.reachLimited=false;shift.reachError=0 end
  require('hotw/armAlignment').apply(spec,out,workspace)
  for i,b in ipairs(spec.nodes) do locals[i]=b.parent>0 and m.relative(out[b.parent],out[i],workspace and locals[i]) or out[i] end
  return locals,out
end
function M.skeleton(spec,pose)
  local result=m.skeleton(pose)
  for _,side in ipairs({'L','R'}) do
    local indices=spec.legs[side]
    -- Display the physical boot endpoint, not the reused calf-extension node.
    local toe=m.compose(pose[indices.ankle],m.relative(spec.rest[indices.ankle],spec.rest[indices.toe]))
    result.bones[indices.toe].position=m.pos(toe)
  end
  return result
end
local shapeCache
function M.invalidateShape(path)
  if shapeCache and shapeCache.path==path then shapeCache=nil end
end
function M.shape(modelPath,nativeReady,sizeFactors)
  -- Only an unused clock node has animation. Moving its thread marks the
  -- native pose dirty; character bones use the controller's default transforms.
  local path=modelPath or '/hotw/rigged/fullbody.dae'
  if shapeCache and shapeCache.path==path and shapeCache.nativeReady==nativeReady then
    return require('hotw/sizeRig').shape(shapeCache.source,sizeFactors)
  end
  local source=assert(readFile(path))
  if nativeReady then shapeCache={path=path,nativeReady=nativeReady,source=source}end
  if nativeReady then return require('hotw/sizeRig').shape(source,sizeFactors) end
  local bind,normBind={},{ }
  local scale
  for i,b in ipairs(meta.bones) do
    local raw=assert(source:match('<node[^>]*id="'..b.id..'"[^>]*>%s*<matrix[^>]*>(.-)</matrix>'))
    local a={}; for value in raw:gmatch('%S+') do a[#a+1]=assert(tonumber(value)) end
    bind[i]=b.parent>0 and m.compose(bind[b.parent],a) or a
    scale=scale or m.length({bind[i][1],bind[i][5],bind[i][9]})
    normBind[i]=normalized(bind[i],scale)
  end
  for i,b in ipairs(meta.bones) do
    local a=b.parent>0 and m.relative(normBind[b.parent],normBind[i]) or normBind[i]
    local values={}; for n=1,16 do values[n]=string.format('%.9g',a[n]) end
    source=source:gsub('(<node[^>]*id="'..b.id..'"[^>]*>%s*<matrix[^>]*>).-</matrix>',function(prefix) return prefix..table.concat(values,' ')..'</matrix>' end)
  end
  source=source:gsub('(<float_array[^>]*id="[^"]+_binds_array"[^>]*>)(.-)</float_array>',function(prefix,raw)
    local values={}; for value in raw:gmatch('%S+') do
      local n=#values; values[n+1]=string.format('%.9g',tonumber(value)*(n%16<12 and scale or 1))
    end
    return prefix..table.concat(values,' ')..'</float_array>'
  end)
  local clock='<node id="hotw_pose_clock" name="hotw_pose_clock" type="JOINT"><matrix sid="transform">1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1</matrix></node>'
  source=source:gsub('</visual_scene>',clock..'</visual_scene>')
  local animations=[[<library_animations><animation id="hotw_clock_anim">
<source id="hotw_clock_time"><float_array id="hotw_clock_time_array" count="2">0 1</float_array><technique_common><accessor source="#hotw_clock_time_array" count="2" stride="1"><param name="TIME" type="float"/></accessor></technique_common></source>
<source id="hotw_clock_pose"><float_array id="hotw_clock_pose_array" count="32">1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 1 0 0 0.001 0 1 0 0 0 0 1 0 0 0 0 1</float_array><technique_common><accessor source="#hotw_clock_pose_array" count="2" stride="16"><param name="TRANSFORM" type="float4x4"/></accessor></technique_common></source>
<source id="hotw_clock_interp"><Name_array id="hotw_clock_interp_array" count="2">LINEAR LINEAR</Name_array><technique_common><accessor source="#hotw_clock_interp_array" count="2" stride="1"><param name="INTERPOLATION" type="Name"/></accessor></technique_common></source>
<sampler id="hotw_clock_sampler"><input semantic="INPUT" source="#hotw_clock_time"/><input semantic="OUTPUT" source="#hotw_clock_pose"/><input semantic="INTERPOLATION" source="#hotw_clock_interp"/></sampler><channel source="#hotw_clock_sampler" target="hotw_pose_clock/transform"/>
</animation></library_animations><library_animation_clips><animation_clip id="hotw_pose" name="hotw_pose" start="0" end="1"><instance_animation url="#hotw_clock_anim"/></animation_clip></library_animation_clips>]]
  source=(source:gsub('<scene>',function() return animations..'<scene>' end))
  shapeCache={path=path,nativeReady=nativeReady,source=source}
  return require('hotw/sizeRig').shape(source,sizeFactors)
end
return M
