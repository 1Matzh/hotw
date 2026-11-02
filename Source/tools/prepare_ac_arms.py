# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Extract sleeves and gloves without changing the source animation."""
import bpy
import bmesh
from pathlib import Path
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
output = root/'experiments/ac_driver'
bpy.ops.wm.open_mainfile(filepath=str(output/'driver_animated.blend'))
rig = bpy.data.objects['hotw_ac_driver']
arm_bones = set()
for name in ['DRIVER:RIG_Arm_L', 'DRIVER:RIG_Arm_R', 'DRIVER:RIG_Shoulder_L', 'DRIVER:RIG_Shoulder_R']:
    bone = rig.data.bones[name]
    arm_bones.add(name)
    arm_bones.update(b.name for b in bone.children_recursive)
mesh_objects = [o for o in bpy.context.scene.objects if o.type=='MESH']
for obj in mesh_objects:
    groups = {g.index for g in obj.vertex_groups if g.name in arm_bones}
    retained = {v.index for v in obj.data.vertices
                if sum(g.weight for g in v.groups if g.group in groups) >= 0.5}
    if not retained:
        bpy.data.objects.remove(obj, do_unlink=True)
        continue
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in retained], context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    obj.parent = rig
    obj.name = 'hotw_ac_' + ('gloves' if 'Gloves' in obj.data.materials[0].name else 'sleeves')
scene = bpy.context.scene
assert sum(len(o.data.vertices) for o in scene.objects if o.type=='MESH') > 1000
scene.frame_set((scene.frame_start+scene.frame_end)//2)
bpy.ops.object.select_all(action='DESELECT')
for obj in scene.objects:
    if obj.type in ('MESH','ARMATURE'):
        obj.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=str(output/'arms_animated.glb'), use_selection=True,
                          export_animations=True, export_force_sampling=True)
camera = scene.camera
camera.location = (1.3,-2.0,1.4)
target = Vector((0,-0.2,0.75))
camera.rotation_euler = (target-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.ortho_scale = 0.95
bpy.ops.wm.save_as_mainfile(filepath=str(output/'arms_animated.blend'))
for frame in [scene.frame_start,(scene.frame_start+scene.frame_end)//2,scene.frame_end]:
    scene.frame_set(frame)
    scene.render.filepath = str(output/f'arms_{frame:03}.png')
    bpy.ops.render.render(write_still=True)
print('HOTW_ARMS', [(o.name,len(o.data.vertices),len(o.data.polygons)) for o in scene.objects if o.type=='MESH'])
