# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Anatomical forearms through steering, lever, paddle and interrupted horn poses."""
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
lua.globals().readFile=lambda p:(ROOT/'mod'/p.lstrip('/')).read_text(encoding='utf-8')
lua.globals().jsonReadFile=lambda p:table(json.loads((ROOT/'mod'/p.lstrip('/')).read_text(encoding='utf-8')))
rig=lua.eval("require('hotw/fullBodyRig')");alignment=lua.eval("require('hotw/armAlignment')")
apply=alignment.apply;alignment.apply=lua.eval('function()end')
source=(ROOT/'mod/hotw/motion/driver.dae').read_text();meta=json.loads((ROOT/'mod/hotw/motion/skeleton.json').read_text())
identity=table(np.eye(4).ravel().tolist());neutral=(meta['neutral']-1)/(meta['frames']-1)
def matrix(v):return np.array([v[i]for i in range(1,17)]).reshape(4,4)
def snapshot(p):return [matrix(p[i]).copy()for i in range(1,len(p)+1)]
cases=0;beforeGap=0;examples={}
for size in (.8,1,1.2):
 spec=rig.prepare(source,None,table({'body':size,'hands':1.13,'feet':1}));workspace=rig.workspace()
 arms={s:[spec.names['motion.'+part+'.'+s]for part in ('forearm','forearm_end','hand')]for s in ('L','R')}
 changed={i for arm in arms.values()for i in arm[:2]}|{spec.names['motion.upper_arm.'+s]for s in ('L','R')}
 for phase in (neutral-.05,neutral,neutral+.05):
  for width in (0,.15):
   gestures=[('wheel',None),('paddle',{'L':{},'R':{'clip':'up','duration':.42,'time':.21}})]
   for side in ('L','R'):
    hand=matrix(spec.rest[arms[side][2]])[:3,3]
    state={'L':{},'R':{},'target':(hand+np.array([0,-.08,-.16])).tolist(),'up':[0,0,1],'closure':.5}
    state[side]={'clip':'lever','duration':1,'time':.5,'weight':1,'transition':1}
    gestures.append(('lever'+side,state))
   for p in (.44,.6,.8):gestures.append(('horn'+str(p),{'L':{},'R':{},'horn':{'active':True,'phase':p}}))
   for label,state in gestures:
    alignment.apply=lua.eval('function()end')
    old=snapshot(rig.pose(spec,phase,identity,None,None,0,width,None,None,workspace,table(state)if state else None)[1])
    alignment.apply=apply
    current=snapshot(rig.pose(spec,phase,identity,None,None,0,width,None,None,workspace,table(state)if state else None)[1])
    for i,(a,b)in enumerate(zip(old,current),1):
     if i not in changed:np.testing.assert_allclose(a,b,atol=2e-7,err_msg=label+meta['bones'][i-1]['name'])
    for side,(f,h,w)in arms.items():
     fore,helper,hand=current[f-1],current[h-1],current[w-1]
     bindFore,bindHelper,bindHand=[matrix(spec.bind[i])for i in (f,h,w)]
     axis=hand[:3,3]-fore[:3,3];length=np.linalg.norm(axis)
     fraction=np.linalg.norm(bindHelper[:3,3]-bindFore[:3,3])/np.linalg.norm(bindHand[:3,3]-bindFore[:3,3])
     np.testing.assert_allclose(helper[:3,3],fore[:3,3]+axis*fraction,atol=2e-7)
     localAxis=bindFore[:3,:3].T@(bindHand[:3,3]-bindFore[:3,3])
     posed=fore[:3,:3]@localAxis;np.testing.assert_allclose(posed/np.linalg.norm(posed),axis/length,atol=2e-7)
     helperRelative=np.linalg.inv(bindFore)@bindHelper
     np.testing.assert_allclose(helper[:3,:3],fore[:3,:3]@helperRelative[:3,:3],atol=2e-7)
     oldPoint=old[h-1][:3,3]-old[f-1][:3,3];oldAxis=old[w-1][:3,3]-old[f-1][:3,3]
     beforeGap=max(beforeGap,float(np.linalg.norm(np.cross(oldPoint,oldAxis))/np.linalg.norm(oldAxis)))
     np.testing.assert_allclose(fore[:3,3],old[f-1][:3,3],atol=2e-7)
     upper=spec.names['motion.upper_arm.'+side]-1
     np.testing.assert_allclose(current[upper][:3,3],old[upper][:3,3],atol=2e-7)
     turn=np.arccos(np.clip((np.trace(old[upper][:3,:3].T@current[upper][:3,:3])-1)/2,-1,1))
     assert turn<=np.deg2rad(30)+1e-6,'Excessive shoulder compensation'
    if size==1 and phase==neutral and width==.15 and label in ('wheel','horn0.6'):
     examples[label]={'before':[p.ravel().tolist()for p in old],'after':[p.ravel().tolist()for p in current]}
    cases+=1
assert beforeGap>.01,'Fixture did not reproduce the intermediate forearm displacement'
folder=ROOT/'experiments/arm-alignment';folder.mkdir(exist_ok=True)
report={'cases':cases,'beforeMaxHelperGapMM':beforeGap*1000,'afterHelperGapMM':0,'preservedHandsAndBody':True}
(folder/'validation.json').write_text(json.dumps(report,indent=2))
(folder/'preview-poses.json').write_text(json.dumps({'bones':meta['bones'],'poses':examples}))
print('PASS: fixed forearm axis/helper, unchanged elbow/hand/fingers/body:',json.dumps(report))
