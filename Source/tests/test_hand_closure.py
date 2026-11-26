# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Rigid finger flexion, per-hand controls and separate wheel/lever gestures."""
from pathlib import Path
import json,sys
import numpy as np
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
 if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
 if isinstance(v,list):return lua.table_from([table(x)for x in v])
 return v
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text(encoding='utf-8-sig')))
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text(encoding='utf-8-sig')
rig=lua.eval("require('hotw/fullBodyRig')");closure=lua.eval("require('hotw/handClosure')")
source=(root/'mod/hotw/motion/driver.dae').read_text();meta=json.loads((root/'mod/hotw/motion/skeleton.json').read_text())
neutral=(meta['neutral']-1)/(meta['frames']-1);identity=table(np.eye(4).ravel().tolist())
def matrix(v):return np.array([v[i]for i in range(1,17)]).reshape(4,4)
def is_finger(name):return any(name.startswith('motion.'+d+'.')for d in('thumb','index','middle','ring','pinky'))
def clone(p):return table([matrix(p[i]).ravel().tolist()for i in range(1,len(p)+1)])
clips=json.loads((root/'mod/hotw/motion/hand-closure.json').read_text())['clips']
cases=0
for handsize in (.6,1,1.4):
 spec=rig.prepare(source,None,table({'body':1,'hands':handsize,'feet':1}))
 for phase in (neutral,neutral-.05,neutral+.05):
  base=rig.pose(spec,phase,identity,None,None,0)[1]
  for side in ('L','R'):
   hand=spec.names['motion.hand.'+side]
   for amount in np.unique(np.append(np.linspace(-1,1,21),.34)):
    pose=clone(base);closure.apply(spec,pose,side,float(amount))
    for i,bone in enumerate(meta['bones'],1):
     value=matrix(pose[i]);original=matrix(base[i]);assert np.isfinite(value).all()
     assert abs(np.linalg.det(value[:3,:3])-1)<3e-5
     moving=any(bone['name'].startswith('motion.'+d+'.')for d in('thumb','index','middle','ring','pinky'))and spec.sides[i]==side
     if not moving:np.testing.assert_allclose(value,original,atol=2e-8)
     else:
      parent=bone['parent']
      np.testing.assert_allclose(np.linalg.norm(value[:3,3]-matrix(pose[parent])[:3,3]),np.linalg.norm(original[:3,3]-matrix(base[parent])[:3,3]),atol=2e-7)
    tracks=clips['wheel'][side]['fingers']
    frame=round((float(amount)+1)*50)
    for name,track in tracks.items():
     i=spec.names[name];parent=meta['bones'][i-1]['parent']
     original=np.linalg.inv(matrix(base[parent]))@matrix(base[i])
     current=np.linalg.inv(matrix(pose[parent]))@matrix(pose[i])
     expected=np.array(track[frame*16:(frame+1)*16]).reshape(4,4)
     expected[:3,3]*=handsize
     np.testing.assert_allclose(np.linalg.inv(original)@current,expected,atol=4e-5,err_msg=side+name)
    if amount==0:
     for i in range(1,len(pose)+1):np.testing.assert_array_equal(matrix(pose[i]),matrix(base[i]))
    cases+=1
# Live wheel closure must not override the authored paddle or horn contact.
spec=rig.prepare(source)
zero={'L':{'position':[0,0,0],'rotation':[0,0,0],'closure':0},'R':{'position':[0,0,0],'rotation':[0,0,0],'closure':0}}
edit=lua.eval("require('hotw/clipIK').liveEditor")(table(zero),'R','position')
plain=rig.pose(spec,neutral,identity,edit,None,0)[1]
zero['R']['closure']=.8;edit=lua.eval("require('hotw/clipIK').liveEditor")(table(zero),'R','position')
closed=rig.pose(spec,neutral,identity,edit,None,0)[1]
assert np.max(np.abs(matrix(plain[spec.names['motion.index.02.R']])-matrix(closed[spec.names['motion.index.02.R']])))>.05
for kind in ('up','horn'):
 state={'L':{},'R':{'clip':'up','duration':.42,'time':.21}} if kind=='up'else {'L':{},'R':{},'horn':{'active':True,'phase':.5}}
 zero['R']['closure']=0;baselineEdit=lua.eval("require('hotw/clipIK').liveEditor")(table(zero),'R','position')
 a=rig.pose(spec,neutral,identity,baselineEdit,None,0,None,None,None,None,table(state))[1]
 b=rig.pose(spec,neutral,identity,edit,None,0,None,None,None,None,table(state))[1]
 for i,bone in enumerate(meta['bones'],1):
  if is_finger(bone['name'])and spec.sides[i]=='R':np.testing.assert_allclose(matrix(a[i]),matrix(b[i]),atol=4e-6,err_msg=kind+bone['name'])
# Lever closure changes fingers, never the knob contact, at entry/hold/return.
for side in ('L','R'):
 hand=spec.names['motion.hand.'+side]
 target=matrix(spec.rest[hand])[:3,3]+np.array([0,-.04,-.15])
 for progress in (0,.25,.5,.75,1):
  state={'L':{},'R':{},'target':target.tolist(),'up':[0,0,1],'closure':0}
  state[side]={'clip':'lever','time':.5,'duration':1,'weight':1,'transition':progress}
  a=clone(rig.pose(spec,neutral,identity,None,None,0,None,None,None,None,table(state))[1])
  state['closure']=.75
  b=rig.pose(spec,neutral,identity,None,None,0,None,None,None,None,table(state))[1]
  np.testing.assert_allclose(matrix(a[hand]),matrix(b[hand]),atol=2e-8)
  moving=[]
  for j,bone in enumerate(meta['bones'],1):
   delta=np.max(np.abs(matrix(a[j])-matrix(b[j])))
   if is_finger(bone['name'])and spec.sides[j]==side:moving.append(delta)
   else:assert delta<2e-8,side+bone['name']
  assert (max(moving)>.01 if progress else max(moving)<2e-8),(side,progress,max(moving))
print(f'PASS: {cases} closure poses, both hands, sizes, rigid finger lengths, exact neutral, untouched wrists/body, exact imported hand curves, live controls, separate lever flexion/contact and authored paddle/horn priority.')
