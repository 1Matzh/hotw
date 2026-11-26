# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Sample the native retargeter and verify contacts, lengths and closed transforms."""
import json,sys,time,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver';WORK=ROOT/'temp/playermod-driver'
sys.path.insert(0,str(ROOT/'Source/tools/vendor'));from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
 if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
 if isinstance(v,list):return lua.table_from([table(x)for x in v])
 return v
lua.execute("package.path=.....'/?.lua;'..package.path",str(ROOT/'Source/mod/lua/common').replace('\\','/'))
rig=lua.eval("require('hotw/humanoidRig')")
def matrix(v):return np.array([v[i]for i in range(1,17)]).reshape(4,4)
def run():
 data=json.loads((ASSET/'runtime-rig.json').read_text());source=json.loads((ROOT/'temp/driver-rig/animation-samples.json').read_text());names={n['name']:i for i,n in enumerate(data['nodes'])}
 spec=table({'sizes':{'body':1,'hands':1,'feet':1}});rig.prepare(spec,table(data));clips={};start=time.perf_counter();sample_count=0;max_neck_error=0;min_elbow_volume=1.;min_wrist_volume=1.
 for name,row in source['clips'].items():
  poses=[]
  for old in row['poses']:
   locals_,world=rig.pose(spec,table(old));pose=np.array([matrix(world[i+1])for i in range(len(data['nodes']))])
   assert np.isfinite(pose).all(),name
   np.testing.assert_allclose(pose[:,:3,:3].transpose(0,2,1)@pose[:,:3,:3],np.broadcast_to(np.eye(3),(len(pose),3,3)),atol=1e-4)
   for i,n in enumerate(data['nodes']):
    parent=pose[n['parent']-1]if n['parent']else np.eye(4)
    np.testing.assert_allclose(parent@matrix(locals_[i+1]),pose[i],atol=1e-6)
   neck=np.linalg.norm(pose[names['head'],:3,3]-pose[names['neck'],:3,3]);max_neck_error=max(max_neck_error,abs(neck-np.linalg.norm(data['neckVector'])))
   assert max_neck_error<1e-7,'Native neck length changed'
   for side in ('L','R'):
    # Equal arm/forearm influences reproduce the vulnerable elbow ring.
    # A relative half-turn crushes this blend to zero volume, even when all
    # joints are finite and both hand contacts remain correct.
    skin=[]
    for part in ('upper_arm.','forearm.'):
     i=names[part+side];bind=np.array(data['nodes'][i]['bind']).reshape(4,4)
     skin.append(pose[i,:3,:3]@np.linalg.inv(bind[:3,:3]))
    volume=float(np.linalg.det((skin[0]+skin[1])*.5));min_elbow_volume=min(min_elbow_volume,volume)
    assert volume>.20,('Elbow collapses',name,sample_count,side,volume)
    wrist_index=names['hand.'+side];wrist_bind=np.array(data['nodes'][wrist_index]['bind']).reshape(4,4)
    wrist_skin=pose[wrist_index,:3,:3]@np.linalg.inv(wrist_bind[:3,:3])
    wrist_volume=float(np.linalg.det((skin[1]+wrist_skin)*.5));min_wrist_volume=min(min_wrist_volume,wrist_volume)
    assert wrist_volume>.20,('Wrist collapses',name,sample_count,side,wrist_volume)
    c=data['calibration'][side.lower()];hand=pose[names['hand.'+side]]
    old_hand=np.array(old[data['sourceSlots']['wrist.'+side.lower()]-1]).reshape(4,4)
    delta=old_hand[:3,:3]@np.linalg.inv(np.array(c['sourceHandRotation']).reshape(3,3))
    wanted=old_hand[:3,3]+delta@c['sourceKnuckle']
    actual=hand[:3,3]+hand[:3,:3]@c['knuckleVector']
    np.testing.assert_allclose(actual,wanted,atol=1e-7)
    ankle=np.array(old[data['sourceSlots']['ankle.'+side.lower()]-1]).reshape(4,4)[:3,3]
    np.testing.assert_allclose(pose[names['foot.'+side],:3,3],ankle,atol=1e-7)
   poses.append(pose.reshape(-1,16).tolist());sample_count+=1
  clips[name]={'fps':row['fps'],'poses':poses}
  print('NATIVE RETARGET',name,len(poses),flush=True)
 output={'schema':1,'nodes':data['nodes'],'clips':clips,'validation':{'samples':sample_count,'maxNeckLengthError':max_neck_error,'minElbowBlendVolume':min_elbow_volume,'minWristBlendVolume':min_wrist_volume,'seconds':time.perf_counter()-start,'retargetEditsSkinWeights':False}}
 (WORK/'motion.json').write_text(json.dumps(output,separators=(',',':')))
 print('NATIVE MOTION VALIDATED',output['validation'],flush=True)
if __name__=='__main__':run()
