# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Native clavicles retain their anatomical length while hands keep their contacts."""
import json,sys,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Source/tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(value):
 if isinstance(value,dict):return lua.table_from({k:table(v)for k,v in value.items()})
 if isinstance(value,list):return lua.table_from([table(v)for v in value])
 return value
def matrix(value):return np.array([value[i]for i in range(1,17)]).reshape(4,4)
lua.execute("package.path=.....'/?.lua;'..package.path",str(ROOT/'Source/mod/lua/common').replace('\\','/'))
adapter=lua.eval("require('hotw/humanoidRig')")
profile=json.loads((ROOT/'Source/assets/hotw_driver/runtime-rig.json').read_text())
source=json.loads((ROOT/'Source/animations/Imported_Reference/motion-samples.json').read_text())
names={node['name']:i for i,node in enumerate(profile['nodes'])};checks=0
for body,hands,feet in ((1.,1.,1.),(.8,1.25,.9),(1.25,.8,1.1)):
 spec=table({'sizes':{'body':body,'hands':hands,'feet':feet}});adapter.prepare(spec,table(profile))
 for clip in source['clips'].values():
  for index in sorted({0,len(clip['poses'])//2,len(clip['poses'])-1}):
   pose=clip['poses'][index];_,world=adapter.pose(spec,table(pose))
   for side in ('L','R'):
    clavicle=names['clavicle.'+side];arm=names['upper_arm.'+side]
    bind=[np.array(profile['nodes'][i]['bind']).reshape(4,4)for i in(clavicle,arm)]
    length=np.linalg.norm(bind[1][:3,3]-bind[0][:3,3])*body
    actual=np.linalg.norm(matrix(world[arm+1])[:3,3]-matrix(world[clavicle+1])[:3,3])
    np.testing.assert_allclose(actual,length,atol=1e-7)
    calibration=profile['calibration'][side.lower()];hand=matrix(world[names['hand.'+side]+1])
    source_hand=np.array(pose[profile['sourceSlots']['wrist.'+side.lower()]-1]).reshape(4,4)
    delta=source_hand[:3,:3]@np.linalg.inv(np.array(calibration['sourceHandRotation']).reshape(3,3))
    wanted=source_hand[:3,3]+delta@(np.array(calibration['sourceKnuckle'])*hands)
    actual=hand[:3,3]+hand[:3,:3]@(np.array(calibration['knuckleVector'])*hands)
    np.testing.assert_allclose(actual,wanted,atol=1e-7)
    checks+=1
print('PASS:',checks,'clavicle lengths and hand contacts across eight clips and three body/hand/foot size combinations.')
