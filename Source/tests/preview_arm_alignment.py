# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Render the runtime forearm correction without changing authoring files."""
from pathlib import Path
import hashlib,json
import sys
import bpy
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1];FOLDER=ROOT/'experiments/arm-alignment'
if '--elbow'in sys.argv:FOLDER=ROOT/'experiments/elbow-twist'
SOURCE=ROOT/'animations/HOTW_Hand_Closure/HOTW_Hand_Closure.blend'
def mat(a):return Matrix([a[i:i+4]for i in range(0,16,4)])
before=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE');rig.animation_data_clear()
if rig.mode!='OBJECT':bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='OBJECT')
meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
correction={n:mat(meta['runtimeBind'][i]).inverted()@mat(meta['blenderRest'][n])for i,n in enumerate(meta['runtimeBoneNames'])}
payload=json.loads((FOLDER/'preview-poses.json').read_text());names={b['name']:i for i,b in enumerate(payload['bones'])}
for pb in rig.pose.bones:
 for constraint in pb.constraints:constraint.mute=True
for obj in scene.objects:
 if obj.type=='MESH':obj.hide_render=not obj.name.startswith('rig_')
scene.render.engine='CYCLES';scene.cycles.samples=16
scene.render.resolution_x=1000;scene.render.resolution_y=750;scene.render.resolution_percentage=100
scene.camera.data.type='ORTHO';scene.camera.data.ortho_scale=.55
for label,poses in payload['poses'].items():
 reference=poses['after'];elbow=Vector([reference[names['DRIVER:RIG_ForeArm_R']][i]for i in (3,7,11)])
 wrist=Vector([reference[names['DRIVER:RIG_HAND_R']][i]for i in (3,7,11)])
 index=Vector([reference[names['DRIVER:HAND_Index4']][i]for i in (3,7,11)])
 pinkie=Vector([reference[names['DRIVER:HAND_Pinkie4']][i]for i in (3,7,11)])
 axis=(wrist-elbow).normalized();across=(index-pinkie).normalized();normal=axis.cross(across).normalized()
 if normal.z<0:normal.negate()
 focus=elbow.lerp(wrist,.2 if '--elbow'in sys.argv else .7);scene.camera.location=focus+normal*.7+across*.1-axis*.1
 scene.camera.rotation_euler=(focus-scene.camera.location).to_track_quat('-Z','Y').to_euler()
 for version,pose in poses.items():
  for name in meta['runtimeBoneNames']:
   rig.pose.bones[name].matrix=mat(pose[names[name]])@correction[name];bpy.context.view_layer.update()
  scene.render.filepath=str(FOLDER/(label+'-'+version+'.png'));bpy.ops.render.render(write_still=True)
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==before
print('ARM_ALIGNMENT_PREVIEWS',FOLDER)
