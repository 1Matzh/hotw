-- Correct skeletal animation samples on Apply, never vertices in the render loop.
local M={}
local source,meta,poses
local function add(a,b) return {a[1]+b[1],a[2]+b[2],a[3]+b[3]} end
local function sub(a,b) return {a[1]-b[1],a[2]-b[2],a[3]-b[3]} end
local function scale(a,s) return {a[1]*s,a[2]*s,a[3]*s} end
local function dot(a,b) return a[1]*b[1]+a[2]*b[2]+a[3]*b[3] end
local function cross(a,b) return {a[2]*b[3]-a[3]*b[2],a[3]*b[1]-a[1]*b[3],a[1]*b[2]-a[2]*b[1]} end
local function length(a) return math.sqrt(dot(a,a)) end
local function unit(a) local n=length(a); assert(n>1e-10,'Degenerate rig vector'); return scale(a,1/n) end
local function ident() return {1,0,0,0,1,0,0,0,1} end
local function rot(m) return {m[1],m[2],m[3],m[5],m[6],m[7],m[9],m[10],m[11]} end
local function pos(m) return {m[4],m[8],m[12]} end
local function apply(r,v) return {r[1]*v[1]+r[2]*v[2]+r[3]*v[3],r[4]*v[1]+r[5]*v[2]+r[6]*v[3],r[7]*v[1]+r[8]*v[2]+r[9]*v[3]} end
local function mul(a,b)
  local c={}; for i=0,2 do for j=0,2 do c[3*i+j+1]=a[3*i+1]*b[j+1]+a[3*i+2]*b[j+4]+a[3*i+3]*b[j+7] end end; return c
end
local function inverse(a)
  local c={a[5]*a[9]-a[6]*a[8],a[3]*a[8]-a[2]*a[9],a[2]*a[6]-a[3]*a[5],a[6]*a[7]-a[4]*a[9],a[1]*a[9]-a[3]*a[7],a[3]*a[4]-a[1]*a[6],a[4]*a[8]-a[5]*a[7],a[2]*a[7]-a[1]*a[8],a[1]*a[5]-a[2]*a[4]}
  local d=a[1]*c[1]+a[2]*c[4]+a[3]*c[7]; assert(math.abs(d)>1e-12,'Singular rig matrix')
  for i=1,9 do c[i]=c[i]/d end; return c
end
local function matrix(r,p) return {r[1],r[2],r[3],p[1],r[4],r[5],r[6],p[2],r[7],r[8],r[9],p[3],0,0,0,1} end
local function compose(a,b) return matrix(mul(rot(a),rot(b)),add(pos(a),apply(rot(a),pos(b)))) end
local function relative(a,b) local inv=inverse(rot(a)); return matrix(mul(inv,rot(b)),apply(inv,sub(pos(b),pos(a)))) end
local function axisAngle(axis,angle)
  local x,y,z=unpack(unit(axis)); local c,s=math.cos(angle),math.sin(angle); local t=1-c
  return {t*x*x+c,t*x*y-s*z,t*x*z+s*y,t*x*y+s*z,t*y*y+c,t*y*z-s*x,t*x*z-s*y,t*y*z+s*x,t*z*z+c}
end
local function between(a,b)
  a,b=unit(a),unit(b); local c=math.max(-1,math.min(1,dot(a,b))); local v=cross(a,b)
  if length(v)<1e-8 then
    if c>0 then return ident() end
    return axisAngle(cross(a,math.abs(a[1])<.8 and {1,0,0} or {0,1,0}),math.pi)
  end
  return axisAngle(v,math.acos(c))
end
function M.solve(s,e,w,t,poleHint)
  local upper,lower=length(sub(e,s)),length(sub(w,e)); assert(math.min(upper,lower)>1e-6,'Degenerate arm')
  local delta=sub(t,s); local distance=length(delta)
  local dir=unit(distance>1e-8 and delta or sub(w,s))
  local reach=math.max(math.abs(upper-lower)+1e-6,math.min(upper+lower-1e-6,distance))
  local hint=poleHint or sub(e,s); local pole=sub(hint,scale(dir,dot(hint,dir)))
  if length(pole)<1e-7 then pole=cross(dir,math.abs(dir[1])<.8 and {1,0,0} or {0,1,0}) end
  local along=(upper*upper-lower*lower+reach*reach)/(2*reach)
  return add(add(s,scale(dir,along)),scale(unit(pole),math.sqrt(math.max(0,upper*upper-along*along)))),add(s,scale(dir,reach))
end
local function load()
  if poses then return end
  source=assert(readFile('/hotw/rigged/driver.dae'),'Missing source rig')
  meta=assert(jsonReadFile('/hotw/rigged/skeleton.json'),'Missing skeleton metadata'); poses={}
  for i,b in ipairs(meta.bones) do
    local values=assert(source:match('id="'..b.id..'_anim_pose_array"[^>]*>(.-)</float_array>'),'Missing bone samples')
    local a={}; for n in values:gmatch('%S+') do a[#a+1]=assert(tonumber(n)) end
    assert(#a==meta.frames*16,'Wrong bone sample count'); poses[i]=a
  end
end
local function globals(frame)
  local result={}
  for i,b in ipairs(meta.bones) do
    local m={}; for n=1,16 do m[n]=poses[i][(frame-1)*16+n] end
    result[i]=b.parent>0 and compose(result[b.parent],m) or m
  end
  return result
end
local function descendant(index,ancestor)
  while index>0 do if index==ancestor then return true end; index=meta.bones[index].parent end
  return false
end
local function solveArm(side,s,e,w,target,weight)
  local elbow,wrist=M.solve(s,e,w,target)
  if (weight or 1)<1e-6 then return elbow,wrist end
  local outward=side=='L' and 1 or -1
  -- Keep the source elbow whenever possible. Otherwise choose the closest
  -- point on its actual reach circle, instead of pulling toward a lateral pole
  -- which can lift the elbow above the glove. Fade constraints during regrips.
  -- A crossing arm may bring its elbow inboard of the shoulder; the torso
  -- centerline, not the shoulder X, is the limit that keeps it on its own side.
  local lowerX=math.min(.04,outward*elbow[1])*(1-weight)+.04*weight
  local upperZ=math.max(wrist[3]-.02,elbow[3])*(1-weight)+(wrist[3]-.02)*weight
  local function valid(p)
    return outward*p[1]>=lowerX-1e-8 and p[3]<=upperZ+1e-8
  end
  if valid(elbow) then return elbow,wrist end
  local dir=unit(sub(wrist,s)); local along=dot(sub(elbow,s),dir)
  local center=add(s,scale(dir,along)); local radius=length(sub(elbow,center))
  if radius<1e-8 then return elbow,wrist end
  local a=unit(sub(elbow,center)); local b=cross(dir,a)
  local function point(t) return add(center,scale(add(scale(a,math.cos(t)),scale(b,math.sin(t))),radius)) end
  local candidates={0,math.pi,-math.pi}
  local function boundary(axis,value)
    local amplitude=radius*math.sqrt(a[axis]^2+b[axis]^2)
    if amplitude<1e-10 then return end
    local v=(value-center[axis])/amplitude
    if math.abs(v)>1 then return end
    local phase=math.atan2(b[axis],a[axis]); local arc=math.acos(v)
    for _,t in ipairs({phase-arc,phase+arc}) do
      candidates[#candidates+1]=(t+math.pi)%(2*math.pi)-math.pi
    end
  end
  boundary(1,outward*lowerX); boundary(3,upperZ)
  local best,bestAngle
  for _,t in ipairs(candidates) do
    local p=point(t)
    if valid(p) and (not bestAngle or math.abs(t)<bestAngle) then best,bestAngle=p,math.abs(t) end
  end
  if best then return best,wrist end
  -- Some released/extreme editor targets have no anatomically feasible point.
  -- Keep the hand target and bone lengths, choosing the least violation.
  local score=math.huge
  for n=0,95 do
    local t=(n/96*2-1)*math.pi; local p=point(t)
    local violation=math.max(0,lowerX-outward*p[1])^2+math.max(0,p[3]-upperZ)^2
    local cost=violation+1e-8*t*t
    if cost<score then best,score=p,cost end
  end
  return best,wrist
end
local function shoulderCorrection(settings,s,e,w,target)
  local arms=type(settings.arms)=='table' and settings.arms or {}
  if arms.natural==false then return {0,0,0} end
  local upper,lower=length(sub(e,s)),length(sub(w,e))
  local bend=math.max(0,math.min(.25,tonumber(arms.bend) or .08))
  local maximum=(upper+lower)*(1-bend)
  local delta=sub(target,s); local distance=length(delta)
  if distance<=maximum or distance<1e-8 then return {0,0,0} end
  return sub(sub(target,scale(delta,maximum/distance)),s)
end
-- Contact intervals belong to this source clip. They leave its release/regrip
-- passages authored, while the held portions follow the actual wheel angle.
local function smooth(a,b,x)
  local t=math.max(0,math.min(1,(x-a)/(b-a))); return t*t*(3-2*t)
end
local function contact(side,angle)
  local leading=(angle>=0 and side=='R') or (angle<0 and side=='L')
  local a=math.abs(angle)
  return 1-smooth(leading and 140 or 110,leading and 185 or 155,a)+smooth(285,345,a)
end
local function blendRotation(a,b,t)
  if t<=0 then return a end
  if t>=1 then return b end
  local d=mul(b,inverse(a)); local angle=math.acos(math.max(-1,math.min(1,(d[1]+d[5]+d[9]-1)/2)))
  if angle<1e-7 then return a end
  local axis={d[8]-d[6],d[3]-d[7],d[4]-d[2]}
  if length(axis)<1e-7 then
    axis={math.sqrt(math.max(0,(d[1]+1)/2)),math.sqrt(math.max(0,(d[5]+1)/2)),math.sqrt(math.max(0,(d[9]+1)/2))}
    if d[2]<0 then axis[2]=-axis[2] end
    if d[3]<0 then axis[3]=-axis[3] end
  end
  return mul(axisAngle(axis,angle*t),a)
end
local function rotationDistance(a,b)
  local d=mul(b,inverse(a))
  return math.acos(math.max(-1,math.min(1,(d[1]+d[5]+d[9]-1)/2)))
end
local function forearmGrip(rf,authored,grip,axis)
  -- Pronation is roll along the forearm, not wrist flexion. Move that roll
  -- into the sleeve; never rotate the glove away from its calibrated contact.
  local d=mul(grip,inverse(mul(rf,authored)))
  local q={}; local trace=d[1]+d[5]+d[9]
  if trace>0 then
    local n=2*math.sqrt(1+trace)
    q={(d[8]-d[6])/n,(d[3]-d[7])/n,(d[4]-d[2])/n,n/4}
  else
    local i=d[1]>d[5] and 1 or 2
    if d[9]>d[(i-1)*3+i] then i=3 end
    local j=i%3+1; local k=j%3+1
    local function at(a,b) return d[(a-1)*3+b] end
    local n=2*math.sqrt(math.max(0,1+at(i,i)-at(j,j)-at(k,k)))
    q[i]=n/4; q[j]=(at(i,j)+at(j,i))/n; q[k]=(at(i,k)+at(k,i))/n
    q[4]=(at(k,j)-at(j,k))/n
  end
  axis=unit(axis)
  local axial=q[1]*axis[1]+q[2]*axis[2]+q[3]*axis[3]
  local roll=2*math.atan2(axial,q[4])
  rf=mul(axisAngle(axis,roll),rf)
  return rf,rotationDistance(mul(rf,authored),grip)
end
function M.rotateSettings(angles,direction,degrees)
  local r=ident()
  for axis=1,3 do local v={0,0,0}; v[axis]=1; r=mul(axisAngle(v,math.rad(angles[axis])),r) end
  r=mul(axisAngle(direction,math.rad(degrees)),r)
  local y=math.asin(math.max(-1,math.min(1,-r[7])))
  if math.abs(math.cos(y))<1e-7 then return {0,math.deg(y),math.deg(math.atan2(-r[2],r[5]))} end
  return {math.deg(math.atan2(r[8],r[9])),math.deg(y),math.deg(math.atan2(r[4],r[1]))}
end
function M.neutralHands()
  load(); local g=globals(meta.neutral); local r={}
  for i,b in ipairs(meta.bones) do
    for _,s in ipairs({'L','R'}) do if b.name=='DRIVER:RIG_HAND_'..s then r[s]=pos(g[i]) end end
  end
  return r
end
local function render(settings,preview,frames)
  load()
  local byName={}; for i,b in ipairs(meta.bones) do byName[b.name]=i end
  local neutral=globals(meta.neutral); local out={}; for i=1,#meta.bones do out[i]={} end
  local report={maxReachError=0,maxShoulderCorrection=0,maxWristBend=0,neutral={}}
  frames=frames or (preview and preview.fixed and 1 or meta.frames)
  for frame=1,frames do
    local g=globals(preview and meta.neutral or frame)
    local angle=preview and 0 or (frame-meta.neutral)/(frame>=meta.neutral and (meta.frames-meta.neutral) or (meta.neutral-1))*360
    local wheel=axisAngle({0,1,0},math.rad(angle))
    for _,side in ipairs({'L','R'}) do
      local cfg=settings[side]
      if preview and preview.side==side then
        cfg={position={unpack(cfg.position)},rotation={unpack(cfg.rotation)}}
        local value=preview.min+(preview.max-preview.min)*(frames==1 and 0 or (frame-1)/(frames-1))
        if preview.direction then
          if preview.field=='position' then cfg.position=add(cfg.position,scale(preview.direction,value))
          else cfg.rotation=M.rotateSettings(cfg.rotation,preview.direction,value) end
        else cfg[preview.field][preview.axis]=value end
      end
      local u=byName['DRIVER:RIG_Arm_'..side]; local f=byName['DRIVER:RIG_ForeArm_'..side]; local h=byName['DRIVER:RIG_HAND_'..side]
      local s,e,w=pos(g[u]),pos(g[f]),pos(g[h])
      local motion=mul(rot(g[h]),inverse(rot(neutral[h])))
      local weight=contact(side,angle)
      local authored=add(w,apply(motion,cfg.position))
      local held=apply(wheel,add(pos(neutral[h]),cfg.position))
      local target=add(scale(authored,1-weight),scale(held,weight))
      local correction=shoulderCorrection(settings,s,e,w,target)
      if length(correction)>1e-8 then
        for i=1,#meta.bones do
          if descendant(i,u) then g[i]=matrix(rot(g[i]),add(pos(g[i]),correction)) end
        end
        s,e,w=pos(g[u]),pos(g[f]),pos(g[h])
        report.maxShoulderCorrection=math.max(report.maxShoulderCorrection,length(correction))
      end
      local ne,nw=solveArm(side,s,e,w,target,weight)
      report.maxReachError=math.max(report.maxReachError,length(sub(target,nw)))
      local ru,rf=between(sub(e,s),sub(ne,s)),between(sub(w,e),sub(nw,ne))
      local rd=ident()
      for axis=1,3 do local v={0,0,0}; v[axis]=1; rd=mul(axisAngle(v,math.rad(cfg.rotation[axis])),rd) end
      local authoredRotation=mul(mul(mul(motion,rd),inverse(motion)),rot(g[h]))
      local heldRotation=mul(mul(wheel,rd),rot(neutral[h]))
      local gripRotation=blendRotation(authoredRotation,heldRotation,weight)
      local wristBend
      rf,wristBend=forearmGrip(rf,authoredRotation,gripRotation,sub(nw,ne))
      report.maxWristBend=math.max(report.maxWristBend,wristBend)
      local handInverse,neutralInverse=inverse(rot(g[h])),inverse(rot(neutral[h]))
      g[u]=matrix(mul(ru,rot(g[u])),s)
      for i=1,#meta.bones do
        if descendant(i,h) then
          -- The source fingers start releasing before our calibrated contact
          -- ends. Blend their pose too, or an exact wrist still leaves an open
          -- glove floating beside the rim at a quarter turn.
          local localRotation=blendRotation(mul(handInverse,rot(g[i])),mul(neutralInverse,rot(neutral[i])),weight)
          local localPosition=add(scale(apply(handInverse,sub(pos(g[i]),w)),1-weight),scale(apply(neutralInverse,sub(pos(neutral[i]),pos(neutral[h]))),weight))
          g[i]=matrix(mul(gripRotation,localRotation),add(nw,apply(gripRotation,localPosition)))
        elseif descendant(i,f) then g[i]=matrix(mul(rf,rot(g[i])),add(ne,apply(rf,sub(pos(g[i]),e)))) end
      end
      if frame==meta.neutral then report.neutral[side]=nw end
    end
    for i,b in ipairs(meta.bones) do
      local localM=b.parent>0 and relative(g[b.parent],g[i]) or g[i]
      for n=1,16 do out[i][#out[i]+1]=string.format('%.9g',localM[n]) end
    end
  end
  return out,report
end
local function replacePoses(xml,out)
  local frames=#out[1]/16
  for i,b in ipairs(meta.bones) do
    local count
    xml,count=xml:gsub('(id="'..b.id..'_anim_pose_array"[^>]*>).-('..'</float_array>)',function(prefix,suffix) return prefix..table.concat(out[i],' ')..suffix end)
    assert(count==1,'Animation replacement failed')
    xml,count=xml:gsub('(id="'..b.id..'_anim_pose_array" count=")%d+("[^>]*>)',function(prefix,suffix) return prefix..tostring(frames*16)..suffix end)
    assert(count==1,'Animation pose count replacement failed')
    xml,count=xml:gsub('(accessor source="#'..b.id..'_anim_pose_array" count=")%d+("[^>]*>)',function(prefix,suffix) return prefix..tostring(frames)..suffix end)
    assert(count==1,'Animation pose accessor replacement failed')
  end
  return xml
end
function M.debugSkeleton(settings,steeringAngle)
  load()
  local byName={}; for i,b in ipairs(meta.bones) do byName[b.name]=i end
  local angle=tonumber(steeringAngle) or 0
  angle=(math.abs(angle)%360)*(angle<0 and -1 or 1)
  local span=angle>=0 and (meta.frames-meta.neutral) or (meta.neutral-1)
  local frame=math.max(1,math.min(meta.frames,math.floor(meta.neutral+angle/360*span+.5)))
  local neutral=globals(meta.neutral); local g=globals(frame)
  local wheel=axisAngle({0,1,0},math.rad(angle)); local result={bones={},angle=angle,frame=frame}
  for _,side in ipairs({'L','R'}) do
    local cfg=settings[side]
    local u=byName['DRIVER:RIG_Arm_'..side]; local f=byName['DRIVER:RIG_ForeArm_'..side]; local h=byName['DRIVER:RIG_HAND_'..side]
    local s,e,w=pos(g[u]),pos(g[f]),pos(g[h])
    local motion=mul(rot(g[h]),inverse(rot(neutral[h])))
    local weight=contact(side,angle)
    local authored=add(w,apply(motion,cfg.position))
    local held=apply(wheel,add(pos(neutral[h]),cfg.position))
    local target=add(scale(authored,1-weight),scale(held,weight))
    local correction=shoulderCorrection(settings,s,e,w,target)
    if length(correction)>1e-8 then
      for i=1,#meta.bones do if descendant(i,u) then g[i]=matrix(rot(g[i]),add(pos(g[i]),correction)) end end
      s,e,w=pos(g[u]),pos(g[f]),pos(g[h])
    end
    local elbow,wrist=solveArm(side,s,e,w,target,weight)
    local ru,rf=between(sub(e,s),sub(elbow,s)),between(sub(w,e),sub(wrist,elbow))
    local rd=ident()
    for axis=1,3 do local v={0,0,0}; v[axis]=1; rd=mul(axisAngle(v,math.rad(cfg.rotation[axis])),rd) end
    local authoredRotation=mul(mul(mul(motion,rd),inverse(motion)),rot(g[h]))
    local heldRotation=mul(mul(wheel,rd),rot(neutral[h]))
    local gripRotation=blendRotation(authoredRotation,heldRotation,weight)
    rf=forearmGrip(rf,authoredRotation,gripRotation,sub(wrist,elbow))
    local handInverse,neutralInverse=inverse(rot(g[h])),inverse(rot(neutral[h]))
    g[u]=matrix(mul(ru,rot(g[u])),s)
    for i=1,#meta.bones do
      if descendant(i,h) then
        local localRotation=blendRotation(mul(handInverse,rot(g[i])),mul(neutralInverse,rot(neutral[i])),weight)
        local localPosition=add(scale(apply(handInverse,sub(pos(g[i]),w)),1-weight),scale(apply(neutralInverse,sub(pos(neutral[i]),pos(neutral[h]))),weight))
        g[i]=matrix(mul(gripRotation,localRotation),add(wrist,apply(gripRotation,localPosition)))
      elseif descendant(i,f) then g[i]=matrix(mul(rf,rot(g[i])),add(elbow,apply(rf,sub(pos(g[i]),e)))) end
    end
    result[side]={shoulder=s,elbow=elbow,wrist=wrist,target=target,correction=correction}
  end
  for i,b in ipairs(meta.bones) do
    local side=(b.name:find('_L') or b.name:find('L_Thumb') or b.name:match('[123]$')) and 'L' or
      ((b.name:find('_R') or b.name:find('R_Thumb') or b.name:match('[456]$')) and 'R' or nil)
    result.bones[i]={name=b.name,parent=b.parent,position=pos(g[i]),side=side,
      major=b.name:find('RIG_Arm_')~=nil or b.name:find('RIG_ForeArm_')~=nil or b.name:find('RIG_HAND_')~=nil or b.name:find('Shoulder_')~=nil}
  end
  return result
end
function M.build(settings,preview)
  load()
  local out,report=render(settings,preview)
  if preview and preview.fixed then
    for i=1,#meta.bones do
      local sample=table.concat(out[i],' '); out[i]={}
      for frame=1,meta.frames do out[i][frame]=sample end
    end
  end
  return replacePoses(source,out),report
end
-- Build one actor asset with the exact steering clip plus three additive editor
-- sequences. Pointer movement then only scrubs native animation threads; the
-- DAE is not regenerated until the user changes hand/mode or closes the menu.
function M.buildEditor(settings,side,field)
  load()
  assert(side=='L' or side=='R','Invalid editor hand')
  assert(field=='position' or field=='rotation','Invalid editor mode')
  local out,report=render(settings,nil,meta.frames)
  local clips={}; local total=meta.frames; local samples=21
  local limit=field=='position' and .25 or 180
  for axis=1,3 do
    local direction={0,0,0}; direction[axis]=1
    local spec={side=side,field=field,axis=axis,min=-2*limit,max=2*limit,direction=direction}
    local addition=render(settings,spec,samples)
    for bone=1,#meta.bones do for _,value in ipairs(addition[bone]) do out[bone][#out[bone]+1]=value end end
    local name='hotw_edit_'..side..'_'..field..'_'..axis
    clips[#clips+1]={name=name,start=total,finish=total+samples-1,min=spec.min,max=spec.max,axis=axis,samples=samples,poses=addition}
    total=total+samples
  end
  local xml=replacePoses(source,out)
  local times={}; local interp={}
  for frame=0,total-1 do times[#times+1]=string.format('%.9g',frame/30); interp[#interp+1]='LINEAR' end
  local timeText,interpText=table.concat(times,' '),table.concat(interp,' ')
  for _,b in ipairs(meta.bones) do
    local count
    xml,count=xml:gsub('(<float_array id="'..b.id..'_anim_time_array" count=")%d+("[^>]*>).-</float_array>',function(prefix,suffix) return prefix..tostring(total)..suffix..timeText..'</float_array>' end)
    assert(count==1,'Animation time replacement failed')
    xml,count=xml:gsub('(accessor source="#'..b.id..'_anim_time_array" count=")%d+("[^>]*>)',function(prefix,suffix) return prefix..tostring(total)..suffix end)
    assert(count==1,'Animation time accessor replacement failed')
    xml,count=xml:gsub('(<Name_array id="'..b.id..'_anim_interp_array" count=")%d+("[^>]*>).-</Name_array>',function(prefix,suffix) return prefix..tostring(total)..suffix..interpText..'</Name_array>' end)
    assert(count==1,'Animation interpolation replacement failed')
    xml,count=xml:gsub('(accessor source="#'..b.id..'_anim_interp_array" count=")%d+("[^>]*>)',function(prefix,suffix) return prefix..tostring(total)..suffix end)
    assert(count==1,'Animation interpolation accessor replacement failed')
  end
  local instances=assert(source:match('<animation_clip id="hotw_steer"[^>]*>(.-)</animation_clip>'),'Missing source animation clip')
  local clipXml='<animation_clip id="hotw_steer" name="hotw_steer" start="0" end="'..string.format('%.9g',(meta.frames-1)/30)..'">'..instances..'</animation_clip>'
  for _,clip in ipairs(clips) do
    clipXml=clipXml..'<animation_clip id="'..clip.name..'" name="'..clip.name..'" start="'..string.format('%.9g',clip.start/30)..'" end="'..string.format('%.9g',clip.finish/30)..'">'..instances..'</animation_clip>'
  end
  local count
  xml,count=xml:gsub('<animation_clip id="hotw_steer"[^>]*>.-</animation_clip>',clipXml)
  assert(count==1,'Animation clip replacement failed')
  return xml,report,{steering={name='hotw_steer',start=0,finish=meta.frames-1,neutral=meta.neutral-1,frames=meta.frames},clips=clips,side=side,field=field,poses=out}
end

local function sampledMatrix(data,bone,count,position)
  local frame=math.max(0,math.min(count-1,(tonumber(position) or 0)*(count-1)))
  local first=math.floor(frame); local second=math.min(count-1,first+1); local t=frame-first
  local function sample(index)
    local value={}; local offset=index*16
    for n=1,16 do value[n]=tonumber(data[bone][offset+n]) end
    return value
  end
  local a=sample(first)
  if second==first or t<1e-8 then return a end
  local b=sample(second)
  return matrix(blendRotation(rot(a),rot(b),t),add(scale(pos(a),1-t),scale(pos(b),t)))
end

-- TSShape::setSequenceBlend converts every imported keyframe to a delta before
-- TSShapeInstance interpolates it. Interpolating absolute poses first and only
-- then calculating the delta gives a different rotation (and therefore a
-- different skinned-mesh position) between keyframes.
local function sampledBlendMatrix(data,bone,count,position,reference)
  local frame=math.max(0,math.min(count-1,(tonumber(position) or 0)*(count-1)))
  local first=math.floor(frame); local second=math.min(count-1,first+1); local t=frame-first
  local function delta(index)
    local value={}; local offset=index*16
    for n=1,16 do value[n]=tonumber(data[bone][offset+n]) end
    return relative(reference,value)
  end
  local a=delta(first)
  if second==first or t<1e-8 then return a end
  local b=delta(second)
  return matrix(blendRotation(rot(a),rot(b),t),add(scale(pos(a),1-t),scale(pos(b),t)))
end

local function steeringPosition(edit,angle)
  angle=tonumber(angle) or 0
  angle=(math.abs(angle)%360)*(angle<0 and -1 or 1)
  local frames=edit.steering.frames; local neutral=edit.steering.neutral/(frames-1)
  local fraction=(math.abs(angle)%360)/360
  if angle<0 then fraction=-fraction end
  return math.max(.00001,math.min(.99999,neutral+fraction*(fraction>=0 and (1-neutral) or neutral)))
end

local function skeletonFromGlobals(g)
  local byName={}; for i,b in ipairs(meta.bones) do byName[b.name]=i end
  local result={bones={}}
  for _,side in ipairs({'L','R'}) do
    local shoulder=pos(g[byName['DRIVER:RIG_Arm_'..side]])
    local elbow=pos(g[byName['DRIVER:RIG_ForeArm_'..side]])
    local wrist=pos(g[byName['DRIVER:RIG_HAND_'..side]])
    result[side]={shoulder=shoulder,elbow=elbow,wrist=wrist,target=wrist,correction={0,0,0}}
  end
  for i,b in ipairs(meta.bones) do
    local side=(b.name:find('_L') or b.name:find('L_Thumb') or b.name:match('[123]$')) and 'L' or
      ((b.name:find('_R') or b.name:find('R_Thumb') or b.name:match('[456]$')) and 'R' or nil)
    result.bones[i]={name=b.name,parent=b.parent,position=pos(g[i]),side=side,
      major=b.name:find('RIG_Arm_')~=nil or b.name:find('RIG_ForeArm_')~=nil or b.name:find('RIG_HAND_')~=nil or b.name:find('Shoulder_')~=nil}
  end
  return result
end

-- Reproduce TSShapeInstance::handleBlendSequence: the steering local transform
-- is multiplied by each additive delta in thread order. This is the pose the
-- mesh actually receives while the editor is active.
function M.debugEditorSkeleton(edit,positions,steeringAngle)
  load()
  if not edit or not edit.poses then return nil end
  local locals={}; local g={}
  local basePosition=steeringPosition(edit,steeringAngle)
  local referencePosition=edit.steering.neutral/(edit.steering.frames-1)
  for bone=1,#meta.bones do
    local localM=sampledMatrix(edit.poses,bone,edit.steering.frames,basePosition)
    local reference=sampledMatrix(edit.poses,bone,edit.steering.frames,referencePosition)
    for slot,clip in ipairs(edit.clips) do
      local delta=sampledBlendMatrix(clip.poses,bone,clip.samples,positions[slot] or .5,reference)
      localM=compose(localM,delta)
    end
    locals[bone]=localM
    g[bone]=meta.bones[bone].parent>0 and compose(g[meta.bones[bone].parent],localM) or localM
  end
  local result=skeletonFromGlobals(g); result.angle=steeringAngle or 0; return result
end

local function solve3(matrix3,value)
  local a={}
  for row=1,3 do a[row]={matrix3[row][1],matrix3[row][2],matrix3[row][3],value[row]} end
  for column=1,3 do
    local pivot=column
    for row=column+1,3 do if math.abs(a[row][column])>math.abs(a[pivot][column]) then pivot=row end end
    if math.abs(a[pivot][column])<1e-8 then return nil end
    a[column],a[pivot]=a[pivot],a[column]
    local divisor=a[column][column]; for n=column,4 do a[column][n]=a[column][n]/divisor end
    for row=1,3 do if row~=column then
      local factor=a[row][column]; for n=column,4 do a[row][n]=a[row][n]-factor*a[column][n] end
    end end
  end
  return {a[1][4],a[2][4],a[3][4]}
end

-- Convert the requested Cartesian hand target to thread positions whose
-- multiplied additive pose lands on that target. Direct per-axis mapping is
-- not sufficient because two-bone IK rotations are non-commutative.
function M.editorPositions(edit,values,steeringAngle)
  local positions={}
  local base=edit.values[edit.side][edit.field]; local current=values[edit.side][edit.field]
  for slot,clip in ipairs(edit.clips) do
    positions[slot]=math.max(.00001,math.min(.99999,(current[clip.axis]-base[clip.axis]-clip.min)/(clip.max-clip.min)))
  end
  if edit.field~='position' or not edit.poses then return positions end
  local desired=M.debugSkeleton(values,steeringAngle)[edit.side].wrist
  for _=1,4 do
    local actual=M.debugEditorSkeleton(edit,positions,steeringAngle)[edit.side].wrist
    local error=sub(desired,actual)
    if length(error)<.00005 then break end
    local jacobian={{0,0,0},{0,0,0},{0,0,0}}; local epsilon=.001
    for column=1,3 do
      local low={positions[1],positions[2],positions[3]}; local high={positions[1],positions[2],positions[3]}
      low[column]=math.max(.00001,low[column]-epsilon); high[column]=math.min(.99999,high[column]+epsilon)
      local a=M.debugEditorSkeleton(edit,low,steeringAngle)[edit.side].wrist
      local b=M.debugEditorSkeleton(edit,high,steeringAngle)[edit.side].wrist
      local divisor=high[column]-low[column]
      for row=1,3 do jacobian[row][column]=(b[row]-a[row])/divisor end
    end
    local adjustment=solve3(jacobian,error)
    if not adjustment then break end
    for axis=1,3 do positions[axis]=math.max(.00001,math.min(.99999,positions[axis]+adjustment[axis])) end
  end
  return positions
end
return M
