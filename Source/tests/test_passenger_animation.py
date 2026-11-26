# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Compare passenger additive playback against evaluated Blender samples."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
root=Path(__file__).resolve().parents[1];mod=root/'mod'
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
 if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
 if isinstance(v,list):return lua.table_from([table(x)for x in v])
 return v
reads={}
def read_json(p):
 reads[p]=reads.get(p,0)+1
 return table(json.loads((mod/p.lstrip('/')).read_text(encoding='utf-8')))
lua.globals().jsonReadFile=read_json
lua.globals().readFile=lambda p:(mod/p.lstrip('/')).read_text(encoding='utf-8')
lua.execute("package.path=.....'/?.lua;'..package.path",str(mod/'lua/common').replace('\\','/'))
pose=lua.eval("require('hotw/passengerPose')");animation=lua.eval("require('hotw/passengerAnimation')");head=lua.eval("require('hotw/headLook')")
clip=json.loads((mod/'hotw/motion/passengers.json').read_text())
assert clip['sourceHash']==hashlib.sha256((root/'animations/HOTW_Passengers/HOTW_Passengers_Pose_and_Idle.blend').read_bytes()).hexdigest()
assert clip['frames']==300 and clip['fps']==30
for values in clip['joints'].values():assert values[:7]==values[-7:]==[0,0,0,0,0,0,1]
character=table(json.loads((mod/'hotw/characters.json').read_text())['characters'][0])
spec,locals_,base=pose.prepare(character)
def matrix(v):return np.array([v[i]for i in range(1,17)]).reshape(4,4)
def copy_pose(v):return table([matrix(v[i]).ravel().tolist()for i in range(1,len(v)+1)])
samples=json.loads((root/'experiments/passengers/idle-samples.json').read_text())
name_map=json.loads((root/'tests/fixtures/motion-name-map.json').read_text())
lua.globals().core_replay=table({'state':{'state':'playback','framePositionSeconds':0}})
a=animation.new(spec,base,0);out=copy_pose(base);base_before=[matrix(base[i]).copy()for i in range(1,len(base)+1)]
for frame,reference in samples.items():
 lua.globals().core_replay.state.framePositionSeconds=(int(frame)-1)/30
 a.apply(out,base,0)
 for name,values in reference.items():
  if any(x in name for x in ('RIG_Leg_','RIG_Shin_','RIG_Hill_','RIG_Foot_')):continue
  name=name_map.get(name,name)
  np.testing.assert_allclose(matrix(out[spec.names[name]]),np.array(values).reshape(4,4),atol=4e-6,err_msg=name+' frame '+frame)
 for side in ('L','R'):
  leg=spec.legs[side]
  for i in (leg.hip,leg.knee,leg.ankle,leg.toe):np.testing.assert_allclose(matrix(out[i]),matrix(spec.rest[i]),atol=4e-6)
# No accumulation; pause and independent per-seat phase.
lua.globals().core_replay=None
b=animation.new(spec,base,3);p=copy_pose(base);q=copy_pose(base)
a=animation.new(spec,base,0)
for _ in range(60):a.apply(p,base,1/60);b.apply(q,base,1/60)
assert abs(a.diagnostics().phase-b.diagnostics().phase)>.1
before=[matrix(p[i]).copy()for i in range(1,len(p)+1)]
for _ in range(120):a.apply(p,base,0)
for i,v in enumerate(before,1):np.testing.assert_array_equal(matrix(p[i]),v)
# Camera aim layers under the authored idle, matching the driver's order.
a=animation.new(spec,base,0);aim=copy_pose(base);aimspec=table({'names':spec.names,'rest':base})
head.apply(aimspec,aim,table({'yaw':.5,'pitch':0}))
a.apply(p,aim,1/60);a.apply(q,base,0)
chest=spec.names['motion.chest'];hi=spec.names['motion.head']
np.testing.assert_allclose(matrix(p[chest]),matrix(q[chest]),atol=1e-12)
assert np.max(abs(matrix(p[hi])-matrix(q[hi])))>.1
assert reads['/hotw/motion/passengers.json']==1
for i,v in enumerate(base_before,1):np.testing.assert_array_equal(v,matrix(base[i]))
print('PASS: six evaluated Blender poses, additive torso/head and hands, exact driver legs, loop, pause, replay seeks, independent seats, camera layering and one cached asset read.')
