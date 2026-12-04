-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Retarget HOTW contacts onto an existing humanoid hierarchy and native skin.
local M={}
local m=require('hotw/clipIK').rigMath
local identity={1,0,0,0,1,0,0,0,1}
local function dot(a,b)return a[1]*b[1]+a[2]*b[2]+a[3]*b[3]end
local function cross(a,b)return {a[2]*b[3]-a[3]*b[2],a[3]*b[1]-a[1]*b[3],a[1]*b[2]-a[2]*b[1]}end
local function unit(a)local n=m.length(a);return n>1e-9 and m.scale(a,1/n)or{0,1,0}end
local function column(r,i)return{r[i],r[i+3],r[i+6]}end
local function frame(direction,normal)
 local y=unit(direction);local z=m.sub(normal,m.scale(y,dot(normal,y)))
 if m.length(z)<1e-7 then z=cross({1,0,0},y);if m.length(z)<1e-7 then z=cross({0,1,0},y)end end
 z=unit(z);local x=unit(cross(y,z));z=cross(x,y)
 return{x[1],y[1],z[1],x[2],y[2],z[2],x[3],y[3],z[3]}
end
local function solve(origin,goal,hint,upper,lower)
 local delta=m.sub(goal,origin);local distance=m.length(delta);local axis=unit(delta)
 local stretch=math.max(1,distance/(upper+lower)*1.0000001);upper=upper*stretch;lower=lower*stretch
 local reach=math.max(math.abs(upper-lower)+1e-7,math.min(distance,upper+lower-1e-7))
 local along=(upper*upper-lower*lower+reach*reach)/(2*reach)
 local pole=m.sub(hint,origin);pole=m.sub(pole,m.scale(axis,dot(pole,axis)))
 if m.length(pole)<1e-7 then pole=cross(axis,{1,0,0});if m.length(pole)<1e-7 then pole=cross(axis,{0,1,0})end end
 return m.add(m.add(origin,m.scale(axis,along)),m.scale(unit(pole),math.sqrt(math.max(0,upper*upper-along*along)))),stretch
end
local function blendRotation(a,b,t)
 local first,second=m.matrix(a,{0,0,0}),m.matrix(b,{0,0,0});local values={}
 for i=1,16 do values[i]=first[i];values[i+16]=second[i]end
 return m.rot(m.sample({values},1,2,t))
end
function M.prepare(spec,data)
 local state={data=data,adapter='hotw-humanoid',kind='hotw-humanoid-v4',nodes=data.nodes,names={},rest={},out={},locals={},relative={},offsets={},relativeRotations={},inheritPose={},lengths={},sizes=spec.sizes or{body=1,hands=1,feet=1},controlRest={['c_root_master.x']=data.controls['c_root_master.x'].bind}}
 local sizes=state.sizes
 state.sourceHeadInverse=m.inverse(data.sourceHeadRotation)
 state.eyeBasis=m.mul(m.inverse(data.headReference),data.sourceHeadRotation)
 for i,n in ipairs(data.nodes)do state.names[n.name]=i;state.rest[i]=n.bind end
 for i,n in ipairs(data.nodes)do
  if n.parent>0 then
   local relative=m.relative(data.nodes[n.parent].bind,n.bind)
   local name=n.name
   local hand=name:match('^hand%.')or name:match('^thumb%.')or name:match('^index%.')or name:match('^middle%.')or name:match('^ring%.')or name:match('^pinky%.')
   local foot=name:match('^foot%.')or name:match('^toe%.')
   state.relative[i]=relative
   state.relativeRotations[i]=m.rot(relative)
   state.offsets[i]=m.scale(m.pos(relative),hand and sizes.hands or foot and sizes.feet or sizes.body)
   state.inheritPose[i]=name=='head.end'or name:match('%.04%.')or name:match('^toe%.end%.')
  end
 end
 for _,side in ipairs({'L','R'})do
  local lengths={}
  for a,b in pairs({clavicle='upper_arm',upper_arm='forearm',forearm='hand',thigh='shin',shin='foot'})do lengths[a]=m.length(m.sub(m.pos(data.nodes[state.names[b..'.'..side]].bind),m.pos(data.nodes[state.names[a..'.'..side]].bind)))end
  state.lengths[side]=lengths
 end
 spec.skin=state;return state
end
function M.pose(spec,source)
 local state=spec.skin;local d,out,names,s=state.data,state.out,state.names,state.sizes
 local function src(role)return source[d.sourceSlots[role]]end
 local function p(role)return m.pos(src(role))end
 local function put(name,rotation,position)local i=assert(names[name],name);out[i]=m.matrix(rotation,position,out[i]);return out[i]end
 local function inherit(i)
  local parent,offset=out[d.nodes[i].parent],state.offsets[i]
  local x,y,z=offset[1],offset[2],offset[3]
  return {
   parent[4]+(parent[1]*x+parent[2]*y+parent[3]*z),
   parent[8]+(parent[5]*x+parent[6]*y+parent[7]*z),
   parent[12]+(parent[9]*x+parent[10]*y+parent[11]*z),
  }
 end
 put('root',identity,{0,0,0})
 local hipCenter=m.scale(m.add(p('hip.l'),p('hip.r')),.5)
 local right=m.sub(p('hip.l'),p('hip.r'));local up=m.sub(p('neck'),hipCenter);local front=unit(cross(right,up))
 local bodyR=frame(up,front)
 if d.spineArcFractions then
  -- The old torso follows a curved lumbar/chest chain. A straight hip-neck
  -- interpolation moves the waist forward and compresses the native skin.
  local points={hipCenter,p('hips'),p('chest'),p('neck')};local lengths={};local total=0
  for i=1,3 do lengths[i]=m.length(m.sub(points[i+1],points[i]));total=total+lengths[i]end
  local positions={}
  for name,fraction in pairs(d.spineArcFractions)do
   local distance=fraction*total
   for i=1,3 do
    if distance<=lengths[i]or i==3 then positions[name]=m.add(points[i],m.scale(m.sub(points[i+1],points[i]),math.min(1,distance/lengths[i])));break end
    distance=distance-lengths[i]
   end
  end
  local pelvisR=m.mul(frame(m.sub(positions['spine.01'],positions.pelvis),front),d.spineAxisOffsets.pelvis)
  positions.pelvis=m.sub(hipCenter,m.apply(pelvisR,m.scale(d.hipOffsetInPelvis,s.body)))
  put('pelvis',pelvisR,positions.pelvis)
  for _,row in ipairs({{'spine.01','spine.02'},{'spine.02','spine.03'},{'spine.03','neck'}})do put(row[1],m.mul(frame(m.sub(positions[row[2]],positions[row[1]]),front),d.spineAxisOffsets[row[1]]),positions[row[1]])end
  local neck=positions.neck;local headDirection=unit(m.sub(p('head'),neck));local head=m.add(neck,m.scale(headDirection,m.length(d.neckVector)*s.body))
  put('neck',m.mul(frame(m.sub(head,neck),front),d.spineAxisOffsets.neck),neck)
  put('head',m.mul(m.mul(m.rot(src('head')),state.sourceHeadInverse),d.headReference),head)
 else
 local pelvis=m.sub(hipCenter,m.apply(bodyR,m.scale(d.hipCenterOffset,s.body)))
 put('pelvis',m.mul(bodyR,d.bodyOffsets.pelvis),pelvis)
 local neck=m.add(p('neck'),m.apply(bodyR,m.scale(d.neckPositionOffset,s.body)))
 for _,name in ipairs({'spine.01','spine.02','spine.03'})do put(name,m.mul(bodyR,d.bodyOffsets[name]),m.add(pelvis,m.scale(m.sub(neck,pelvis),d.spineFractions[name])))end
 put('neck',m.mul(bodyR,d.bodyOffsets.neck),neck)
 local headDelta=m.mul(m.rot(src('head')),state.sourceHeadInverse)
 put('head',m.mul(headDelta,d.headReference),m.add(neck,m.apply(bodyR,m.scale(d.neckVector,s.body))))
 end
 for _,side in ipairs({'L','R'})do
  local lower=side:lower();local c=d.calibration[lower];local offsets=d.limbOffsets[side];local lengths=state.lengths[side]
  local handDelta=m.mul(m.rot(src('wrist.'..lower)),m.inverse(c.sourceHandRotation))
  local palm=m.mul(handDelta,c.palmReference);local handR=m.mul(palm,c.handOffset)
  local knuckles=m.add(p('wrist.'..lower),m.apply(handDelta,m.scale(c.sourceKnuckle,s.hands)))
  local wrist=m.sub(knuckles,m.apply(handR,m.scale(c.knuckleVector,s.hands)))
  local clavIndex=names['clavicle.'..side];local clavPosition=inherit(clavIndex)
  -- Keep the native shoulder attachment relative to the chest. The legacy
  -- shoulder point can overstretch the jacket; the wrist remains the contact
  -- target, and the clavicle swings only when the arm needs more reach.
  local clavLength=lengths.clavicle*s.body
  local restClavicle=m.sub(m.pos(d.nodes[names['upper_arm.'..side]].bind),m.pos(d.nodes[clavIndex].bind))
  local nativeClavicle=m.apply(m.inverse(d.bodyBindRotation),restClavicle)
  local shoulder=m.add(clavPosition,m.apply(bodyR,m.scale(nativeClavicle,s.body)))
  local armReach=(lengths.upper_arm+lengths.forearm)*s.body
  if m.length(m.sub(wrist,shoulder))>armReach then
   if m.length(m.sub(wrist,clavPosition))<=clavLength+armReach then
    shoulder=solve(clavPosition,wrist,shoulder,clavLength,armReach)
   else
    shoulder=m.add(clavPosition,m.scale(unit(m.sub(wrist,clavPosition)),clavLength))
   end
  end
  local elbow=solve(shoulder,wrist,p('elbow.'..lower),lengths.upper_arm*s.body,lengths.forearm*s.body)
  put('clavicle.'..side,m.mul(frame(m.sub(shoulder,clavPosition),front),offsets.clavicle),clavPosition)
  local upperDirection=m.sub(elbow,shoulder);local lowerDirection=m.sub(wrist,elbow)
  -- Both segments share one anatomical hinge. Following the palm normal
  -- here can rotate them in opposite directions and collapse the elbow skin.
  put('upper_arm.'..side,m.mul(frame(upperDirection,lowerDirection),offsets.upper_arm),shoulder)
  local foreR=m.mul(frame(lowerDirection,m.scale(upperDirection,-1)),offsets.forearmHinge)
  put('forearm.'..side,foreR,elbow)
  put('hand.'..side,handR,wrist)
  if names['forearm_twist.01.'..side]then
   local foreBind=m.rot(d.nodes[names['forearm.'..side]].bind)
   local handBind=m.rot(d.nodes[names['hand.'..side]].bind)
   local endR=m.mul(handR,m.mul(m.inverse(handBind),foreBind))
   -- Keep the hand's pronation, with its swing removed. Two intermediate
   -- skin joints distribute roll instead of pinching the knitted wrist.
   endR=m.mul(m.between(column(endR,2),lowerDirection),endR)
   for j=1,2 do local t=j*.5;put('forearm_twist.0'..j..'.'..side,blendRotation(foreR,endR,t),m.add(elbow,m.scale(lowerDirection,t)))end
  end
  for _,digit in ipairs({'thumb','index','middle','ring','pinky'})do
   for segment=1,3 do
    local name=digit..'.0'..segment..'.'..side;local i=names[name];local key=digit..segment..'.'..lower
    local rotation
    if digit=='thumb'then rotation=m.mul(m.rot(src(key)),c.thumbOffsets[tostring(segment)])
    else
     local direction
     if segment<3 then direction=m.sub(p(digit..(segment+1)..'.'..lower),p(key))
     else
      local axis=m.sub(m.pos(d.sourceBind[key]),m.pos(d.sourceBind[digit..(segment-1)..'.'..lower]))
      direction=m.apply(m.mul(m.rot(src(key)),m.inverse(m.rot(d.sourceBind[key]))),axis)
     end
     local y=unit(direction);local hinge=m.apply(handR,c.fingerAxes[digit..segment]);local x=unit(m.sub(hinge,m.scale(y,dot(hinge,y))))
     local z=unit(cross(x,y));x=cross(y,z)
     rotation={x[1],y[1],z[1],x[2],y[2],z[2],x[3],y[3],z[3]}
    end
    put(name,rotation,inherit(i))
   end
  end
  local hip=p('hip.'..lower);local ankle=p('ankle.'..lower)
  -- The pedal solver already includes the knee-extension preference. A second
  -- fixed-length solve here discarded it and raised the native character's knees.
  local knee=p('knee.'..lower)
  -- Seated knees can rise above the hip. A fixed forward normal flips the
  -- thigh's axial rotation across that angle, folding the groin inside out.
  -- Keep the kneecap on the upper side of the thigh throughout a seated pose.
  put('thigh.'..side,m.mul(frame(m.sub(knee,hip),column(bodyR,2)),offsets.thigh),hip)
  local shinBind=d.nodes[names['shin.'..side]].bind
  local shinR=m.mul(m.mul(m.rot(src('knee.'..lower)),m.inverse(m.rot(d.sourceBind['knee.'..lower]))),m.rot(shinBind))
  local bindAxis=m.sub(m.pos(d.nodes[names['foot.'..side]].bind),m.pos(shinBind))
  local axis=m.apply(m.mul(shinR,m.inverse(m.rot(shinBind))),bindAxis)
  shinR=m.mul(m.between(axis,m.sub(ankle,knee)),shinR)
  put('shin.'..side,shinR,knee)
  if names['shin_endpoint.'..side]then put('shin_endpoint.'..side,shinR,ankle)end
  local footBind=d.nodes[names['foot.'..side]].bind
  local footR=m.mul(m.mul(m.rot(src('ankle.'..lower)),m.inverse(c.sourceFootRotation)),m.rot(footBind))
  put('foot.'..side,footR,ankle)
  local toeIndex=names['toe.'..side];put('toe.'..side,m.mul(footR,state.relativeRotations[toeIndex]),inherit(toeIndex))
 end
 for _,side in ipairs({'L','R'})do
  if names['eye.'..side]then
   local sourceEye=d.sourceSlots['eye.'..side:lower()]
   local relative=sourceEye and m.relative(src('head'),source[sourceEye])or state.relative[names['eye.'..side]]
   if sourceEye then
    -- The native head has a different local basis from the retained motion
    -- channels. Preserve optical axes and pivots in the head's physical frame.
    local basis=state.eyeBasis
    relative=m.matrix(m.mul(basis,m.rot(relative)),m.apply(basis,m.pos(relative)))
   end
   put('eye.'..side,m.mul(m.rot(out[names.head]),m.rot(relative)),m.pos(m.compose(out[names.head],relative)))
  end
 end
 -- Native end markers remain attached to their parent. No imported driver
 -- constraints or procedural changes to the existing vertex weights are used.
 for i,node in ipairs(d.nodes)do
  if not out[i]or state.inheritPose[i]then
   local parent=out[node.parent];out[i]=m.matrix(m.mul(m.rot(parent),state.relativeRotations[i]),inherit(i),out[i])
  end
 end
 for i,node in ipairs(d.nodes)do state.locals[i]=node.parent>0 and m.relative(out[node.parent],out[i],state.locals[i])or out[i]end
 return state.locals,out
end
return M
