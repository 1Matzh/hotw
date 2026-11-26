# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Exercise the shipped Lua sampler, calibrated IK, reverse phase and authored fingers."""
from pathlib import Path
import json,sys,hashlib
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x)for x in v])
    return v
payload=json.loads((root/'mod/hotw/motion/shift-transition.json').read_text())
source=root/'animations/HOTW_Shift_Transition/HOTW_Shift_Transition_Both_Hands.blend'
assert payload['sourceHash']==hashlib.sha256(source.read_bytes()).hexdigest()
for clip in payload['clips'].values():
    assert clip['frames']==61 and len(clip['fingers'])==15
    assert all(len(values)==61*16 for values in [clip['hand'],clip['elbow'],*clip['fingers'].values()])
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text(encoding='utf-8')))
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text(encoding='utf-8')
lua.globals().source=(root/'mod/hotw/motion/driver.dae').read_text()
lua.globals().authored=table(payload['clips'])
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
package.loaded['hotw/calibrationFiles']={get=function()return {wheels={}}end}
local rig=require('hotw/fullBodyRig');local shifts=require('hotw/shiftAnimation');local m=require('hotw/clipIK').rigMath
local identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local grips=jsonReadFile('/hotw/motion/hand-closure.json').clips.lever
local function gripNeutral(expected,side,name,weight,size)
 local delta=m.sample({grips[side].fingers[name]},1,101,.5)
 local pair={unpack(identity)};for n=1,16 do pair[n+16]=delta[n]end
 delta=m.sample({pair},1,2,weight);delta[4],delta[8],delta[12]=delta[4]*size,delta[8]*size,delta[12]*size
 return m.compose(expected,delta)
end
local function copy(a)local out={};for i,x in ipairs(a)do out[i]={unpack(x)}end;return out end
local cases=0
for _,side in ipairs({'L','R'})do
 for _,sizes in ipairs({{body=1,hands=1,feet=1},{body=.7,hands=1.3,feet=1},{body=1.3,hands=.6,feet=1}})do
  local spec=rig.prepare(source,nil,sizes)
  local workspace=rig.workspace()
  for _,angle in ipairs({.15,(spec.neutral-1)/(spec.frames-1),.85})do
   local _,baseline=rig.pose(spec,angle,identity);baseline=copy(baseline)
   for _,target in ipairs({{side=='R'and-.3 or .3,.18,-.28},{side=='R'and-.2 or .2,-.02,.05}})do
    local state={L={},R={},target=target,up={0,0,1},gripRotation={15,125,-10}}
    state[side]={clip='lever',duration=1,time=.5,posePhase=.5,weight=1,transition=0}
    local samples={}
    for _,p in ipairs({0,.00001,.1,.1999,.2,.2001,.25,.5,.75,.9,.99999,1,.99999,.9,.75,.5,.25,.2001,.2,.1999,.1,.00001,0})do
     state[side].transition=p
     local _,pose=rig.pose(spec,angle,identity,nil,nil,0,nil,nil,nil,workspace,state)
     for i,bone in ipairs(spec.nodes)do
      for n=1,16 do
       assert(pose[i][n]==pose[i][n]and math.abs(pose[i][n])<10,'Invalid authored pose')
       if spec.sides[i]~=side or p==0 then assert(math.abs(pose[i][n]-baseline[i][n])<1e-8,'Wrong limb or wheel endpoint changed')end
       if p==.00001 then assert(math.abs(pose[i][n]-baseline[i][n])<.001,'Snap entering authored animation: '..bone.name)end
       if samples[p]then assert(math.abs(pose[i][n]-samples[p][i][n])<1e-8,'Return did not reverse the same authored pose')end
      end
     end
     samples[p]=copy(pose)
     if sizes.body==1 and sizes.hands==1 and math.abs(angle-(spec.neutral-1)/(spec.frames-1))<1e-8 and p>0 then
      for name,values in pairs(authored[side].fingers)do
       local i=spec.names[name];local actual=m.relative(pose[spec.nodes[i].parent],pose[i])
       local expected=m.sample({values},1,authored[side].frames,p)
       -- The edited steering grip replaces the departure endpoint. Its
       -- correction must fade away, preserving the existing lever arrival.
       local live=m.relative(baseline[spec.nodes[i].parent],baseline[i])
       local first=m.sample({values},1,authored[side].frames,0)
       local correction=m.matrix(m.mul(m.rot(live),m.inverse(m.rot(first))),{0,0,0})
       local pair={unpack(correction)};for n=1,16 do pair[n+16]=identity[n]end
       local turn=m.rot(m.sample({pair},1,2,p))
       expected=m.matrix(m.mul(turn,m.rot(expected)),m.add(m.pos(expected),m.scale(m.sub(m.pos(live),m.pos(first)),1-p)))
       if not spec.nodes[spec.nodes[i].parent].name:match('^motion%.hand%.') then
        local bind=m.pos(m.relative(spec.bind[spec.nodes[i].parent],spec.bind[i]))
        expected[4]=live[4]+(bind[1]-live[4])*p;expected[8]=live[8]+(bind[2]-live[8])*p;expected[12]=live[12]+(bind[3]-live[12])*p
       end
       expected=gripNeutral(expected,side,name,p,1)
       for n=1,16 do assert(math.abs(actual[n]-expected[n])<.002,'Authored intermediate finger keyframe was lost: '..name..' side='..side..' p='..p..' n='..n..' actual='..actual[n]..' expected='..expected[n])end
      end
     end
     if p==1 then
      assert(state.contactError and state.contactError<.00001,'Saved lever contact missed')
      for name,values in pairs(authored[side].fingers)do
       local i=spec.names[name];local actual=m.relative(pose[spec.nodes[i].parent],pose[i])
       local expected=m.sample({values},1,authored[side].frames,1)
       if not spec.nodes[spec.nodes[i].parent].name:match('^motion%.hand%.') then
        local bind=m.pos(m.relative(spec.bind[spec.nodes[i].parent],spec.bind[i]));expected[4],expected[8],expected[12]=bind[1],bind[2],bind[3]
       end
       expected[4],expected[8],expected[12]=expected[4]*spec.handFactor,expected[8]*spec.handFactor,expected[12]*spec.handFactor
       expected=gripNeutral(expected,side,name,1,spec.handFactor)
       for n=1,16 do assert(math.abs(actual[n]-expected[n])<.00001,'Authored finger endpoint changed: '..name)end
      end
     end
    end
    assert(m.length(m.sub(m.pos(samples[.5][spec.names['motion.hand.'..side]]),m.pos(baseline[spec.names['motion.hand.'..side]])))>.01,'No authored reach')
    cases=cases+1
   end
  end
 end
end
print('PASS: '..cases..' calibrated cases, both authored hands, 61 samples, reverse identity, fixed other limbs, exact finger/knob endpoints and continuous entry.')

-- Changing the knob location must not pull the release through the wheel.
-- Compare the actual wrist against the user's original release in wheel
-- space, including tilted wheels and a saved lever far ahead of the demo.
for _,side in ipairs({'R','L'})do
 local spec=rig.prepare(source);local h=spec.names['motion.hand.'..side]
 local clip=authored[side];local first=m.sample({clip.hand},1,clip.frames,0)
 for _,tilt in ipairs({0,.45,-.35})do
  local wheel=m.matrix(m.axisAngle({1,0,0},tilt),{.02,-.06,.04})
  local _,base=rig.pose(spec,(spec.neutral-1)/(spec.frames-1),wheel)
  for _,offset in ipairs({-.25,0,.25})do
   local state={L={},R={},target={side=='R'and-.35 or .35,offset,-.28},up={0,0,1},gripRotation={20,75,-15}}
   state[side]={clip='lever',duration=1,time=.5,weight=1}
   for _,p in ipairs({1/60,.05,.1,.15,.2})do
    state[side].transition=p
    local _,pose=rig.pose(spec,(spec.neutral-1)/(spec.frames-1),wheel,nil,nil,0,nil,nil,nil,nil,state)
    local source=m.sample({clip.hand},1,clip.frames,p)
    local expected=m.apply(m.rot(wheel),m.sub(m.pos(source),m.pos(first)))
    local actual=m.sub(m.pos(pose[h]),m.pos(base[h]))
    assert(m.length(m.sub(actual,expected))<.00001,'Live lever calibration changed authored wheel release: '..side..' phase='..p)
    local turn=m.mul(m.rot(base[h]),m.inverse(m.rot(first)))
    local expectedRotation=m.mul(turn,m.rot(source));local actualRotation=m.rot(pose[h])
    for n=1,9 do assert(math.abs(actualRotation[n]-expectedRotation[n])<.00001,'Lever rotation changed authored release orientation: '..side..' phase='..p)end
   end
  end
 end
end
print('PASS: authored wheel release direction survives both hands, tilted wheels and lever calibration; return follows the same path backwards.')

-- A high or distant column lever must use the same arm lengths throughout
-- the reach, including when a grip lies beyond the character's reach.
for _,side in ipairs({'L','R'})do
 local spec=rig.prepare(source)
 local u,f,h=spec.names['motion.upper_arm.'..side],spec.names['motion.forearm.'..side],spec.names['motion.hand.'..side]
 local p0=(spec.neutral-1)/(spec.frames-1)
 local _,baseline=rig.pose(spec,p0,identity)
 local function length(pose,a,b)return m.length(m.sub(m.pos(pose[a]),m.pos(pose[b])))end
 local sign=side=='L' and 1 or -1
 for _,distance in ipairs({0,.6})do
  local point=m.add(m.pos(baseline[h]),{sign*.08,-.055-distance,.075})
  local state={L={},R={},column=true,target=point,up={0,0,1}}
  state[side]={clip='lever',transition=0,time=.5,duration=1}
  local previous=baseline
  for i=0,60 do
   local p=i/60;state[side].transition=p
   local _,pose=rig.pose(spec,p0,identity,nil,nil,0,nil,nil,nil,nil,state)
   local t=p*p*(3-2*p)
   for _,pair in ipairs({{u,f},{f,h}})do
    local a,b=unpack(pair)
    local expected=length(baseline,a,b)*(1-t)+length(spec.bind,a,b)*t
    assert(math.abs(length(pose,a,b)-expected)<.00001,'Column shifter stretched a limb: '..side)
   end
   assert(length({pose[h],previous[h]},1,2)<.03,'Column wrist jumped: '..side)
   previous=pose
  end
  if distance==0 then assert(state.contactError<.00001,'Reachable column grip was missed: '..side)
  else assert(state.contactError>.05,'Distant column grip ignored anatomical reach: '..side) end
 end
end
print('PASS: both column shifter hands reach nearby grips with stable arm lengths and limit distant grips.')
''')
