# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Render the delivered passenger rig without modifying the user's blend."""
import bpy,json
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
source=root/'animations/HOTW_Passengers/HOTW_Passengers_Pose_and_Idle.blend'
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene;scene.frame_set(1)
rig=next(o for o in scene.objects if o.type=='ARMATURE')
meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
points=[rig.matrix_world@rig.pose.bones[name].matrix.translation for name in meta['runtimeBoneNames']]
lo=Vector(tuple(min(p[i]for p in points)for i in range(3)));hi=Vector(tuple(max(p[i]for p in points)for i in range(3)))
focus=(lo+hi)*.5
camera=scene.camera
camera.location=focus+Vector((-1.5,-2.2,1.0));camera.rotation_euler=(focus-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=1.7
for obj in scene.objects:
    if obj.type=='LIGHT':obj.data.energy=350
scene.render.engine='CYCLES';scene.cycles.samples=24
scene.render.resolution_x=960;scene.render.resolution_y=960;scene.render.resolution_percentage=100
scene.render.filepath=str(root/'experiments/passengers/authoring-preview.png')
bpy.ops.render.render(write_still=True)
print('Passenger authoring preview rendered.')
