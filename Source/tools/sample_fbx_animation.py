# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import bpy
import json
from pathlib import Path

root=Path(__file__).resolve().parents[1]
output=root/'experiments/ac_driver'
bpy.ops.wm.open_mainfile(filepath=str(output/'driver_import.blend'))
scene=bpy.context.scene
samples=[]
for frame in range(1,202):
    scene.frame_set(frame)
    samples.append({o.name:[list(row) for row in o.matrix_world] for o in scene.objects if o.type=='EMPTY'})
(output/'fbx_world_poses.json').write_text(json.dumps(samples,separators=(',',':')),encoding='utf-8')
for frame in [0,100,200]:
    print(frame+1, {name:[row[3] for row in samples[frame][name]][:3]
                   for name in ['DRIVER:RIG_HAND_L','DRIVER:RIG_HAND_R','DRIVER:RIG_Arm_L']})
