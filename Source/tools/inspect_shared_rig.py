# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
import bpy,json,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];W=ROOT/'temp/skeleton-migration'
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Source/assets/hotw_driver/substance-painter/HOTW_Driver_SharedRig.blend'),load_ui=False)
data=json.loads((W/'profile.json').read_text());motion=json.loads((W/'shared-motion.json').read_text());rig=bpy.data.objects['HOTW_Driver_Rig'];rig.animation_data.action=bpy.data.actions['HOTW • Steering'];rig.data.pose_position='POSE';bpy.context.scene.frame_set(100);bpy.context.view_layer.update()
for i,n in enumerate(data['nodes']):
 if not n['authoring']:continue
 bind=np.array(rig.data.bones[n['authoring']].matrix_local);target=np.array(n['bind']).reshape(4,4);actual=np.array(rig.pose.bones[n['authoring']].matrix);wanted=np.array(motion['clips']['Steering']['poses'][-1][i]).reshape(4,4)
 if np.max(np.abs(bind-target))>1e-5 or np.max(np.abs(actual-wanted))>1e-4:print('MISMATCH',n['name'],'bind',np.max(np.abs(bind-target)),'pose',np.max(np.abs(actual-wanted)),flush=True)
for side in('L','R'):
 matrices={n['name']:np.array(motion['clips']['Steering']['poses'][-1][i]).reshape(4,4)for i,n in enumerate(data['nodes'])}
 for a,b in(('forearm','forearm_twist.01'),('forearm_twist.01','forearm_twist.02'),('shin','shin_endpoint')):
  aa,bb=matrices[a+'.'+side],matrices[b+'.'+side];angle=np.degrees(np.arccos(np.clip((np.trace(aa[:3,:3].T@bb[:3,:3])-1)*.5,-1,1)));print('SEGMENT',side,a,b,'degrees',angle,'distance',np.linalg.norm(aa[:3,3]-bb[:3,3]),flush=True)
