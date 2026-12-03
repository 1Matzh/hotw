# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Horn input state, native/replay signal and pose retargeting contracts."""
from pathlib import Path
import sys,json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
 if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
 if isinstance(v,list):return lua.table_from([table(x)for x in v])
 return v
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
reads={}
def load(p):
 reads[p]=reads.get(p,0)+1
 path=root/'mod'/p.lstrip('/')
 return table(json.loads(path.read_text(encoding='utf-8-sig'))) if path.is_file() else None
lua.globals().jsonReadFile=load
lua.globals().hornHold=json.loads((root/'mod/hotw/motion/horn.json').read_text())['holdPhase']
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text(encoding='utf-8-sig')
lua.execute('''
local horn=require('hotw/hornAnimation');local hold=hornHold
local value=0
local prop={getDataValue=function()return value end}
local vehicle={getID=function()return 1 end,getProp=function(_,id)assert(id==0);return prop end}
local data={props={{pid=0,hotwHornSignal=1}}}
local function step(n,dt,edit,enabled)local s;for i=1,n do s=horn.step(vehicle,data,dt or 1/60,edit,enabled)end;return s end
assert(not step(1).active)
value=1;assert(step(1).active)
local held=step(100);assert(held.active and held.stage=='hold'and held.phase==hold)
local phase=held.phase;assert(step(30,0).phase==phase,'Pause advanced horn')
value=0;assert(step(1).active);assert(not step(60).active,'Release left hand on horn')
value=1;step(100);value=0;step(1)
assert(step(18).active,'The authored frame-35 return was truncated to the old duration')
assert(not step(10).active,'Extended horn return did not finish')
-- A short tap completes its approach and return rather than snapping back.
value=1;assert(step(1).active);value=0
local approached=false
for i=1,70 do local s=step(1);approached=approached or s.stage=='hold'end
assert(approached and not step(1).active)
-- Re-pressing reverses the current return pose, without visiting the wheel.
for _,delay in ipairs({1,7,16})do
 value=1;step(60);value=0;step(1);local returning=step(delay)
 assert(returning.stage=='return'and returning.phase>hold)
 local phase=returning.phase
 value=1;local resumed=step(1,0)
 assert(resumed.stage=='repress'and resumed.phase==phase,'New press snapped to the wheel')
 resumed=step(1)
 assert(resumed.phase<phase and resumed.phase>=hold,'New press kept returning instead of honking')
 assert(step(30).stage=='hold','Held re-press failed to reach horn')
 value=0;step(60);assert(not step(1).active)
end
-- Rapid h/release/h still reaches contact if the second tap is short too.
value=1;step(60);value=0;step(1);step(8);value=1;step(1);value=0
local contacted=false
for i=1,60 do local s=step(1);contacted=contacted or s.stage=='hold'end
assert(contacted and not step(1).active,'Short re-press was ignored')
value=1;step(50);assert(not step(1,nil,true).active,'Editor must suppress horn')
assert(not step(1,nil,false,false).active,'Disabled horn animated')
assert(step(1).active,'Re-enabled horn did not resume')
value=0/0;assert(not step(80).active,'Nonfinite input remained pressed')
-- Replay time, pause, seeks and vehicle changes.
value=1;core_replay={state={state='playback',framePositionSeconds=5,loadedFile='test'}}
local s=step(1);assert(s.stage=='hold'and s.phase==hold)
value=0;core_replay.state.paused=true;core_replay.state.framePositionSeconds=5.1
assert(step(1).phase==hold,'Paused replay progressed')
core_replay.state.paused=false
for i=1,40 do core_replay.state.framePositionSeconds=5.1+i/60;step(1)end
assert(not step(1).active)
core_replay.state.framePositionSeconds=0;assert(not step(1).active,'Seek retained old gesture')
value=1;core_replay.state.framePositionSeconds=9;assert(step(1).stage=='hold','Seek into honk lost hold')
local other={getID=function()return 2 end,getProp=vehicle.getProp}
assert(not horn.step(other,{props={}},.1).active,'Horn leaked to vehicle without signal')
core_replay=nil;horn.reset()
''')
assert reads['/hotw/motion/horn.json']==1,reads
print('PASS: horn tap/hold/release, no input writes, disabled/editing, pause, replay seeks, invalid signals and vehicle changes.')
# Horn retargeting uses actual character matrices, not mock arm solvers.
import numpy as np
rig=lua.eval("require('hotw/fullBodyRig')")
source=(root/'mod/hotw/motion/driver.dae').read_text()
meta=json.loads((root/'mod/hotw/motion/skeleton.json').read_text())
phase=(meta['neutral']-1)/(meta['frames']-1)
clip=json.loads((root/'mod/hotw/motion/horn.json').read_text())
def mat(value):return np.array([value[n]for n in range(1,17)]).reshape(4,4)
reference=np.array(clip['hand'][round((clip['frames']-1)*clip['holdPhase'])*16:][:16]).reshape(4,4)
cases=0
for body,hands in ((1,1),(.8,1.1),(1.2,.9)):
 spec=rig.prepare(source,None,table({'body':body,'hands':hands,'feet':1}))
 for angle in (0,.5,-.8):
  c,s=np.cos(angle),np.sin(angle)
  wheel=np.array([[c,-s,0,.02],[s,c,0,-.04],[0,0,1,.03],[0,0,0,1]])
  baseline=rig.pose(spec,phase,table(wheel.ravel().tolist()),None,None,0)[1]
  previous=None
  for p in np.unique(np.append(np.linspace(0,1,clip['frames']),clip['holdPhase'])):
   state=table({'L':{},'R':{},'horn':{'active':0<p<1,'phase':float(p)}})
   out=rig.pose(spec,phase,table(wheel.ravel().tolist()),None,None,0,None,None,None,None,state)[1]
   for i in range(1,len(spec.nodes)+1):
    value=mat(out[i]);assert np.isfinite(value).all()
    np.testing.assert_allclose(value[:3,:3].T@value[:3,:3],np.eye(3),atol=2e-5)
    if spec.sides[i]!='R':np.testing.assert_allclose(value,mat(baseline[i]),atol=2e-7)
   wrist=mat(out[spec.names['motion.hand.R']])
   if p==clip['holdPhase']:
    np.testing.assert_allclose(wrist,wheel@reference,atol=5e-6)
   if p in (0,1):np.testing.assert_allclose(wrist,mat(baseline[spec.names['motion.hand.R']]),atol=2e-7)
   if previous is not None:assert np.linalg.norm(wrist[:3,3]-previous)<.04,'Horn wrist path snapped'
   previous=wrist[:3,3].copy();cases+=1
print(f'PASS: {cases} horn poses, body/hand sizes, tilted wheels, exact native contact/return, unchanged left arm/body, finite rigid transforms and continuous wrist path.')
# A different physical horn reference translates the authored contact at hold.
spec=rig.prepare(source,None,table({'body':1,'hands':1,'feet':1}))
offset=np.array([.03,.01,.015])
target=(np.array(clip['contact'])+offset).tolist()
state=table({'L':{},'R':{},'horn':{'active':True,'phase':clip['holdPhase'],'contact':target}})
_,poses=rig.pose(spec,phase,table(np.eye(4).ravel().tolist()),None,None,0,None,None,None,None,state)
np.testing.assert_allclose(mat(poses[spec.names['motion.hand.R']])[:3,3],reference[:3,3]+offset,atol=5e-6)
# The wheel frame is X left, Y toward the driver, Z up. Positive UI twist
# must therefore turn clockwise (-Y), while the horn grid uses -X / +Z.
settings=lua.eval("require('hotw/hornSettings')")
original_current=settings.current
spec=rig.prepare(source,None,table({'body':1,'hands':1,'feet':1}))
wheel=np.eye(4)
held=table({'L':{},'R':{},'horn':{'active':True,'phase':clip['holdPhase']}})
baseline=mat(rig.pose(spec,phase,table(wheel.ravel().tolist()),None,None,0,None,None,None,None,held)[1][spec.names['motion.hand.R']])
try:
 for axis,degrees in ((0,-15),(2,15),(1,-20)):
  angles=[0,0,0];angles[axis]=degrees
  settings.current=lambda:table({'position':[0,0,0],'rotation':[0,0,0],'gripRotation':angles})
  actual=mat(rig.pose(spec,phase,table(wheel.ravel().tolist()),None,None,0,None,None,None,None,held)[1][spec.names['motion.hand.R']])
  a=np.deg2rad(degrees);c,s=np.cos(a),np.sin(a)
  expected=(np.array([[1,0,0],[0,c,-s],[0,s,c]])if axis==0 else
            np.array([[c,0,s],[0,1,0],[-s,0,c]])if axis==1 else
            np.array([[c,-s,0],[s,c,0],[0,0,1]]))
  delta=actual[:3,:3]@baseline[:3,:3].T
  np.testing.assert_allclose(delta,expected,atol=5e-6)
  np.testing.assert_allclose(actual[:3,3],baseline[:3,3],atol=5e-6)
  if axis==1:assert (delta@np.array([0,0,1]))[0]<0,'Positive twist turned counterclockwise from the driver'
finally:
 settings.current=original_current
print('PASS: horn pitch/yaw directions, clockwise positive twist and fixed wrist during rotation.')
