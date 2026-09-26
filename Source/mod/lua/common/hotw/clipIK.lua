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
function M.solve(s,e,w,t)
  local upper,lower=length(sub(e,s)),length(sub(w,e)); assert(math.min(upper,lower)>1e-6,'Degenerate arm')
  local delta=sub(t,s); local distance=length(delta)
  local dir=unit(distance>1e-8 and delta or sub(w,s))
  local reach=math.max(math.abs(upper-lower)+1e-6,math.min(upper+lower-1e-6,distance))
  local hint=sub(e,s); local pole=sub(hint,scale(dir,dot(hint,dir)))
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
function M.build(settings)
  load()
  local byName={}; for i,b in ipairs(meta.bones) do byName[b.name]=i end
  local neutral=globals(meta.neutral); local out={}; for i=1,#meta.bones do out[i]={} end
  local report={maxReachError=0,neutral={}}
  for frame=1,meta.frames do
    local g=globals(frame)
    for _,side in ipairs({'L','R'}) do
      local cfg=settings[side]; local u=byName['DRIVER:RIG_Arm_'..side]; local f=byName['DRIVER:RIG_ForeArm_'..side]; local h=byName['DRIVER:RIG_HAND_'..side]
      local s,e,w=pos(g[u]),pos(g[f]),pos(g[h])
      local motion=mul(rot(g[h]),inverse(rot(neutral[h])))
      local target=add(w,apply(motion,cfg.position))
      local ne,nw=M.solve(s,e,w,target)
      report.maxReachError=math.max(report.maxReachError,length(sub(target,nw)))
      local ru,rf=between(sub(e,s),sub(ne,s)),between(sub(w,e),sub(nw,ne))
      local rd=ident()
      for axis=1,3 do local v={0,0,0}; v[axis]=1; rd=mul(axisAngle(v,math.rad(cfg.rotation[axis])),rd) end
      local rh=mul(mul(motion,rd),inverse(motion))
      g[u]=matrix(mul(ru,rot(g[u])),s)
      for i=1,#meta.bones do
        if descendant(i,h) then g[i]=matrix(mul(rh,rot(g[i])),add(nw,apply(rh,sub(pos(g[i]),w))))
        elseif descendant(i,f) then g[i]=matrix(mul(rf,rot(g[i])),add(ne,apply(rf,sub(pos(g[i]),e)))) end
      end
      if frame==meta.neutral then report.neutral[side]=nw end
    end
    for i,b in ipairs(meta.bones) do
      local localM=b.parent>0 and relative(g[b.parent],g[i]) or g[i]
      for n=1,16 do out[i][#out[i]+1]=string.format('%.9g',localM[n]) end
    end
  end
  local xml=source
  for i,b in ipairs(meta.bones) do
    local count
    xml,count=xml:gsub('(id="'..b.id..'_anim_pose_array"[^>]*>).-('..'</float_array>)',function(prefix,suffix) return prefix..table.concat(out[i],' ')..suffix end)
    assert(count==1,'Animation replacement failed')
  end
  return xml,report
end
return M
