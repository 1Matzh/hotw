# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Natural limb lengths for reachable/unreachable wheel, lever and foot targets."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x)for x in v])
    return v
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text(encoding='utf-8')))
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text(encoding='utf-8')
lua.globals().source=(root/'mod/hotw/motion/driver.dae').read_text(encoding='utf-8')
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
package.loaded['hotw/calibrationFiles']={get=function()return{wheels={}}end}
local rig=require('hotw/fullBodyRig');local m=require('hotw/clipIK').rigMath
local limits=require('hotw/reachLimits');local prefs=require('hotw/uiSettings')
assert(not prefs.validate({}).general.limitLimbStretch,'Reach limit must default off for new and existing players')
assert(prefs.validate({general={limitLimbStretch=true}}).general.limitLimbStretch,'Saved reach-limit choice was lost')
assert(not prefs.validate({general={limitLimbStretch=false}}).general.limitLimbStretch,'Reach limit cannot be disabled')
local identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local function copy(p)local out={};for i,a in ipairs(p)do out[i]={unpack(a)}end;return out end
local function length(a,b)return m.length(m.sub(m.pos(a),m.pos(b)))end
local cases=0;local capped=0
for _,scale in ipairs({.65,1,1.35})do
 local spec=rig.prepare(source,nil,{body=scale,hands=1,feet=1});local workspace=rig.workspace()
 for _,offset in ipairs({{0,0,0},{0,-.25,.1},{.3,-1.5,.8},{-.4,.8,-.6}})do
  local wheel=m.matrix(m.rot(identity),offset)
  for _,extension in ipairs({0,.5,1})do
   local feet={}
   for _,side in ipairs({'L','R'})do
    local rest=spec.rest[spec.legs[side].ankle]
    feet[side]={ankle=m.matrix(m.rot(rest),m.add(m.pos(rest),offset))}
   end
   local animation={legExtension=extension}
   local _,raw=rig.pose(spec,.5,wheel,nil,nil,0,.08,feet,nil,nil,nil,nil,nil,false,animation);raw=copy(raw)
   local _,pose=rig.pose(spec,.5,wheel,nil,nil,0,.08,feet,nil,workspace,nil,nil,nil,true,animation)
   local report=limits.diagnostics(spec);assert(report.enabled)
   for _,side in ipairs({'L','R'})do
    local u=spec.names['motion.upper_arm.'..side];local f=spec.names['motion.forearm.'..side];local h=spec.names['motion.hand.'..side]
    local upper=length(spec.bind[u],spec.bind[f]);local lower=length(spec.bind[f],spec.bind[h])
    assert(math.abs(length(pose[u],pose[f])-upper)<.000001,'Upper arm stretched')
    assert(math.abs(length(pose[f],pose[h])-lower)<.000001,'Forearm stretched')
    assert(length(pose[u],spec.rest[u])<1e-8,'Limiter moved shoulder')
    if report.arms[side].error<1e-8 then assert(length(pose[h],raw[h])<1e-8,'Reachable steering contact was lost')end
    local leg=spec.legs[side]
    assert(math.abs(length(pose[leg.hip],pose[leg.knee])-leg.upper)<.000001,'Thigh stretched')
    assert(math.abs(length(pose[leg.knee],pose[leg.ankle])-leg.lower)<.000001,'Calf stretched')
    assert(length(pose[leg.hip],spec.rest[leg.hip])<1e-8,'Limiter moved hip')
    if report.legs[side].error<1e-8 then assert(length(pose[leg.ankle],raw[leg.ankle])<1e-8,'Reachable pedal contact was lost')end
    for i,b in ipairs(spec.nodes)do
     if spec.handBones[i]==side then
      local before=m.relative(raw[h],raw[i]);local after=m.relative(pose[h],pose[i])
      for n=1,16 do assert(math.abs(before[n]-after[n])<.000001,'Limiter changed fingers or saved twist')end
     end
    end
    for _,group in ipairs({report.arms,report.legs})do if group[side].limited then capped=capped+1 end end
   end
   for i,b in ipairs(spec.nodes)do
    for n=1,16 do assert(pose[i][n]==pose[i][n]and math.abs(pose[i][n])<10,'Invalid limited pose')end
   end
   local _,off=rig.pose(spec,.5,wheel,nil,nil,0,.08,feet,nil,workspace,nil,nil,nil,false,animation)
   for i in ipairs(spec.nodes)do for n=1,16 do assert(math.abs(off[i][n]-raw[i][n])<1e-8,'Disabled limit changed legacy calibration')end end
   cases=cases+1
  end
 end
 -- Exact/near targets at the hip must bend safely, never divide by zero.
 for _,distance in ipairs({0,.000001,.01,.2,2})do
  local feet={}
  for _,side in ipairs({'L','R'})do
   local leg=spec.legs[side];local hip=m.pos(spec.rest[leg.hip])
   feet[side]={ankle=m.matrix(m.rot(spec.rest[leg.ankle]),m.add(hip,{0,-distance,0}))}
  end
  local _,pose=rig.pose(spec,.5,identity,nil,nil,0,0,feet,nil,workspace,nil,nil,nil,true,{legExtension=1})
  for _,side in ipairs({'L','R'})do
   local leg=spec.legs[side]
   assert(math.abs(length(pose[leg.hip],pose[leg.knee])-leg.upper)<.000001)
   assert(math.abs(length(pose[leg.knee],pose[leg.ankle])-leg.lower)<.000001)
  end
 end
 local state={L={},R={},target={-2,1,-1},up={0,0,1},gripRotation={0,90,0}}
 state.R={clip='lever',transition=1,weight=1,duration=1,time=.5}
 rig.pose(spec,.5,identity,nil,nil,0,0,nil,nil,workspace,state,nil,nil,true,{legExtension=0})
 assert(state.reachLimited and state.reachError>0 and state.contactError>.1,'Debug contact error hides unreachable shifter')
end
assert(capped>0,'No unreachable target was limited')
print('PASS: '..cases..' scaled poses, fixed upper/lower limb lengths, natural joint bending, near-zero/far targets, unchanged fingers/twist, accurate reach diagnostics and legacy opt-out.')
''')
