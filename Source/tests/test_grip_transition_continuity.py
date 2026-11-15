# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Measure closed-grip paddle entry/exit and anatomical lever joint continuity."""
from pathlib import Path
import json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
 if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
 if isinstance(v,list):return lua.table_from([table(x)for x in v])
 return v
lua.execute("package.path=.....'/?.lua;'..package.path",(ROOT/'mod/lua/common').as_posix())
lua.globals().jsonReadFile=lambda p:table(json.loads((ROOT/'mod'/p.lstrip('/')).read_text(encoding='utf-8-sig')))
lua.globals().readFile=lambda p:(ROOT/'mod'/p.lstrip('/')).read_text(encoding='utf-8-sig')
rig=lua.eval("require('hotw/fullBodyRig')");source=(ROOT/'mod/hotw/rigged/driver.dae').read_text();meta=json.loads((ROOT/'mod/hotw/rigged/skeleton.json').read_text())
identity=table(np.eye(4).ravel().tolist());neutral=(meta['neutral']-1)/(meta['frames']-1)
def matrix(v):return np.array([v[i]for i in range(1,17)]).reshape(4,4)
def matrices(p):return [None]+[matrix(p[i])for i in range(1,len(p)+1)]
def angle(a,b):return float(np.arccos(np.clip((np.trace(a[:3,:3].T@b[:3,:3])-1)/2,-1,1)))
peak=boundary=0;cases=leverCases=0
for size in (.7,1,1.3):
 spec=rig.prepare(source,None,table({'body':1,'hands':size,'feet':1}))
 for phase in (neutral-.05,neutral,neutral+.05):
  for amount in (-1,0,1):
   values={s:{'position':[0,0,0],'rotation':[0,0,0],'closure':amount}for s in ('L','R')}
   edit=lua.eval("require('hotw/clipIK').liveEditor")(table(values),'R','position')
   def pose(state=None):return matrices(rig.pose(spec,phase,identity,edit,None,0,None,None,None,None,table(state)if state else None)[1])
   baseline=pose()
   for side,kind in (('L','down'),('R','up')):
    hand=spec.names['DRIVER:RIG_HAND_'+side];finger=[i for i,b in enumerate(meta['bones'],1)if b['name'].startswith('DRIVER:HAND_')and spec.sides[i]==side]
    times=list(np.arange(0,.42,1/60))+[.42];previous=None
    for step,t in enumerate(times):
     state={'L':{},'R':{}};state[side]={'clip':kind,'duration':.42,'time':float(t)}
     current=pose(state)
     np.testing.assert_allclose(current[hand],baseline[hand],atol=2e-7)
     for i,b in enumerate(meta['bones'],1):
      if spec.sides[i]!=side:np.testing.assert_allclose(current[i],baseline[i],atol=2e-7)
     if previous:
      for i in finger:
       parent=meta['bones'][i-1]['parent']
       a=np.linalg.inv(previous[parent])@previous[i];b=np.linalg.inv(current[parent])@current[i]
       change=angle(a,b);peak=max(peak,change)
       assert change<np.deg2rad(35),(side,amount,t,np.rad2deg(change))
       if step in (1,len(times)-1):
        boundary=max(boundary,change);assert change<np.deg2rad(12),(side,amount,'boundary',np.rad2deg(change))
     if t in (0,.42):
      for i in finger:np.testing.assert_allclose(current[i],baseline[i],atol=3e-7)
     previous=current
    cases+=1
    target=(baseline[hand][:3,3]+np.array([0,-.04,-.15])).tolist()
    for progress in (0,.1,.5,.9,1):
     state={'L':{},'R':{},'target':target,'up':[0,0,1],'closure':amount};state[side]={'clip':'lever','duration':1,'time':.5,'weight':1,'transition':progress}
     current=pose(state)
     for i in finger:
      parent=meta['bones'][i-1]['parent']
      if not meta['bones'][parent-1]['name'].startswith('DRIVER:HAND_'):continue
      bind=np.linalg.inv(matrix(spec.bind[parent]))@matrix(spec.bind[i])
      departure=np.linalg.inv(baseline[parent])@baseline[i]
      expected=departure[:3,3]*(1-progress)+bind[:3,3]*size*progress
      actual=np.linalg.inv(current[parent])@current[i]
      np.testing.assert_allclose(actual[:3,3],expected,atol=2e-6,err_msg=side+meta['bones'][i-1]['name'])
     leverCases+=1
report={'paddleCases':cases,'leverCases':leverCases,'maxPerFrameDegrees':float(np.rad2deg(peak)),'maxBoundaryDegrees':float(np.rad2deg(boundary))}
(ROOT/'experiments/hand-closure-authoring/transition-continuity.json').write_text(json.dumps(report,indent=2))
print('PASS: smooth paddle entry/return and fixed lever joint links:',json.dumps(report))
