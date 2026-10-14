-- One pose for one skinned character. Sample the beta's calibrated steering
-- locals continuously, solve arms from fixed shoulders, retain exact palms.
local M={}
local ik=require('hotw/clipIK')
local m=ik.rigMath
local meta
local function normalized(a,scale)
  local r=m.rot(a); for n=1,9 do r[n]=r[n]/scale end
  return m.matrix(r,m.pos(a))
end
local function globals(poses,phase)
  local out={}
  for i,b in ipairs(meta.bones) do
    local a=m.sample(poses,i,meta.frames,phase)
    out[i]=b.parent>0 and m.compose(out[b.parent],a) or a
  end
  return out
end
function M.prepare(calibrated)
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
  local left=spec.rest[spec.names['DRIVER:RIG_Arm_L']]
  local right=spec.rest[spec.names['DRIVER:RIG_Arm_R']]
  local lateral=m.sub(m.pos(left),m.pos(right))
  spec.lateral=m.scale(lateral,1/m.length(lateral))
  spec.feet=assert(jsonReadFile('/hotw/rigged/feet.json'),'Missing sole contacts').contacts
  spec.legs={}
  for _,side in ipairs({'L','R'}) do
    spec.legs[side]={hip=spec.names['DRIVER:RIG_Leg_'..side],knee=spec.names['DRIVER:RIG_Shin_'..side],
      ankle=spec.names['DRIVER:RIG_Hill_'..side],toe=spec.names['DRIVER:RIG_Foot_'..side]}
  end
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
  return m.matrix(rotation,m.sub(pad.position,m.apply(rotation,contact.position)))
end
local function legs(spec,out,targets)
  for _,side in ipairs({'L','R'}) do
    local target=targets and targets[side]
    if target then
      local indices=spec.legs[side]
      local b,c=spec.rest[indices.knee],spec.rest[indices.ankle]
      local knee,w=m.pos(b),m.pos(c)
      local ankle=target.ankle or M.footFrame(spec,side,target)
      if not target.resting then
        -- A small lateral response from the original seated knee, rather
        -- than a new whole-leg posture or a fixed knee twisting in place.
        local lateral=spec.lateral
        local delta=m.pos(ankle);local displacement=dot(m.sub(delta,w),lateral)
        local shift=math.max(-.06,math.min(.06,displacement*.35))
        knee=m.add(knee,m.scale(lateral,shift))
        local hip=spec.rest[indices.hip]
        local h=m.pos(hip)
        out[indices.hip]=m.matrix(m.mul(m.between(m.sub(m.pos(b),h),m.sub(knee,h)),m.rot(hip)),h)
        target.kneeOffset=shift
      end
      target.originalCalfLength=m.length(m.sub(w,m.pos(b)))
      target.calfLength=m.length(m.sub(m.pos(ankle),knee))
      local contact=m.pos(ankle)
      -- Keep the seated bend/height, letting the knee follow laterally by a
      -- bounded amount. The continuous skin adapts from this knee to the foot.
      -- Carry the boot's roll into the calf, then swing it toward the ankle.
      -- A shortest swing of the calf alone left its cuff twisted relative to
      -- the boot. Matching roll keeps their shared weighted skin coherent.
      local carry=m.mul(m.rot(ankle),m.inverse(m.rot(c)))
      local shin=m.mul(carry,m.rot(b))
      local direction=m.sub(contact,knee)
      if m.length(direction)>1e-7 then shin=m.mul(m.between(m.apply(carry,m.sub(w,m.pos(b))),direction),shin) end
      out[indices.knee]=m.matrix(shin,knee)
      out[indices.ankle]=ankle
      out[indices.toe]=m.compose(ankle,m.relative(c,spec.rest[indices.toe]))
    end
  end
end
function M.pose(spec,phase,wheel,edit,positions,angle,elbowWidth,feet)
  -- The authored clip depends on steering/editor values, not wheel movement.
  -- Keep that sampling while still solving contact against the live wheel.
  local key=edit and angle or phase
  local cached=spec.sampleCache
  local changed=not cached or cached.edit~=edit or cached.key~=key
  if not changed and edit then
    for slot in ipairs(edit.clips) do
      if cached.positions[slot]~=(positions[slot] or .5) then changed=true; break end
    end
  end
  if changed then
    local pose=edit and ik.debugEditorSkeleton(edit,positions,angle).globals or globals(spec.poses,phase)
    if edit then for i,a in ipairs(pose) do pose[i]=normalized(a,spec.scale) end end
    cached={edit=edit,key=key,pose=pose,positions={}}
    if edit then for slot in ipairs(edit.clips) do cached.positions[slot]=positions[slot] or .5 end end
    spec.sampleCache=cached
  end
  local authored=cached.pose
  local out,locals={},{}
  local elbows={}
  for _,side in ipairs({'L','R'}) do
    local u=spec.names['DRIVER:RIG_Arm_'..side]
    local f=spec.names['DRIVER:RIG_ForeArm_'..side]
    local h=spec.names['DRIVER:RIG_HAND_'..side]
    local s=m.pos(spec.rest[u]); local a=m.compose(wheel,authored[u])
    local b=m.compose(wheel,authored[f]); local c=m.compose(wheel,authored[h])
    local upper=m.length(m.sub(m.pos(b),m.pos(a)))
    local lower=m.length(m.sub(m.pos(c),m.pos(b)))
    local target=m.pos(c); local reach=m.length(m.sub(target,s))
    local elbow
    if reach>=upper+lower-1e-6 then
      -- Contact takes priority beyond normal reach after a crash. Stretch both
      -- segments together instead of moving the seated body or releasing hands.
      elbow=m.add(s,m.scale(m.sub(target,s),upper/(upper+lower)))
    else
      elbow=ik.solve(s,m.pos(b),target,target,m.sub(m.pos(b),s))
    end
    -- Width is measured in the seated driver's frame, so a tilted/deformed
    -- wheel cannot reverse it. Move only the elbow; fixed shoulders and exact
    -- palms take priority, with the continuous sleeve stretching as needed.
    local width=tonumber(elbowWidth) or 0
    elbow=m.add(elbow,m.scale(spec.lateral,width*(side=='L' and 1 or -1)))
    elbows[side]={s=s,e=elbow,w=target,
      upper=m.mul(m.between(m.sub(m.pos(b),m.pos(a)),m.sub(elbow,s)),m.rot(a)),
      lower=m.mul(m.between(m.sub(target,m.pos(b)),m.sub(target,elbow)),m.rot(b))}
  end
  for i,b in ipairs(meta.bones) do
    local side=spec.sides[i]
    if not side then out[i]=spec.rest[i]
    elseif b.name=='DRIVER:RIG_Arm_'..side then out[i]=m.matrix(elbows[side].upper,elbows[side].s)
    elseif b.name=='DRIVER:RIG_ForeArm_'..side then out[i]=m.matrix(elbows[side].lower,elbows[side].e)
    else out[i]=m.compose(wheel,authored[i]) end
  end
  legs(spec,out,feet)
  for i,b in ipairs(spec.nodes) do locals[i]=b.parent>0 and m.relative(out[b.parent],out[i]) or out[i] end
  return locals,out
end
function M.skeleton(spec,pose) return m.skeleton(pose) end
function M.shape()
  -- Only an unused clock node has animation. Moving its thread marks the
  -- native pose dirty; character bones use the controller's default transforms.
  local source=assert(readFile('/hotw/rigged/fullbody.dae'))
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
  return (source:gsub('<scene>',function() return animations..'<scene>' end))
end
return M
