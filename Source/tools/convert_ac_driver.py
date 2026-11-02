# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Build an animated Blender armature from the user's local SDK KN5/KSANIM."""
import bpy
import json
import sys
import shutil
from pathlib import Path
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
from read_kn5 import read, Reader

root = Path(__file__).resolve().parents[1]
sdk = Path(r'G:\SteamLibrary\steamapps\common\assettocorsa\sdk\dev\content')
assets = root / 'assets' / 'ac_sdk'
output = root / 'experiments' / 'ac_driver'
assets.mkdir(parents=True, exist_ok=True)
output.mkdir(parents=True, exist_ok=True)
for source, name in [(sdk/'old_v1.4_driver/driver.kn5', 'driver.kn5'),
                     (Path(r'G:\SteamLibrary\steamapps\common\assettocorsa\content\cars\bmw_1m\animations\steer.ksanim'), 'steer.ksanim')]:
    shutil.copy2(source, assets/name)
model = read(assets/'driver.kn5')
reader = Reader(assets/'steer.ksanim')
version, count = reader.unpack('2I')
assert version == 1, 'Only uncompressed KSANIM v1 is supported'
animation = {}
for _ in range(count):
    name, frames = reader.text(), reader.integer()
    animation[name] = [reader.unpack('16f') for _ in range(frames)]
assert reader.offset == len(reader.data)
frame_count = len(next(iter(animation.values())))
assert all(len(values) == frame_count for values in animation.values())
fbx_samples = json.loads((output/'fbx_world_poses.json').read_text()) if '--fbx' in sys.argv else None
if fbx_samples:
    frame_count = len(fbx_samples)

def mat(values):
    return Matrix([values[i:i+4] for i in range(0,16,4)]).transposed()

conversion = Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
inverse_conversion = conversion.inverted()
nodes = {n['name']: n for n in model['nodes']}
skin_nodes = [n for n in model['nodes'] if n['kind'] == 3]
binds = {}
for n in skin_nodes:
    for bone in n['bones']:
        binds[bone['name']] = mat(bone['inverse_bind']).inverted()
assert all(name in nodes for name in binds)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
armature = bpy.data.armatures.new('hotw_ac_driver_rig')
rig = bpy.data.objects.new('hotw_ac_driver', armature)
bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for name, bind in binds.items():
    bone = armature.edit_bones.new(name)
    bone.length = 0.06
    bone.matrix = conversion @ bind @ inverse_conversion
for bone in armature.edit_bones:
    parent = nodes[bone.name]['parent']
    if parent in binds:
        bone.parent = armature.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')

materials = []
texture_dir = assets/'kn5_textures'
texture_dir.mkdir(exist_ok=True)
for name, data in model['textures'].items():
    if Path(name).name != name or '\\' in name:
        raise ValueError('Unsafe embedded texture path')
    (texture_dir/name).write_bytes(data)
for source in model['materials']:
    material = bpy.data.materials.new('hotw_' + source['name'])
    material.use_nodes = True
    shader = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value = 0.75
    texture = source['mappings'].get('txDiffuse')
    if texture and (texture_dir/texture).exists():
        tex = material.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(texture_dir/texture), check_existing=True)
        material.node_tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    materials.append(material)

meshes = []
for node in skin_nodes:
    verts = [conversion.to_3x3() @ Vector(v[:3]) for v in node['vertices']]
    indices = node['indices']
    mesh = bpy.data.meshes.new(node['name'])
    mesh.from_pydata(verts, [], [indices[i:i+3] for i in range(0,len(indices),3)])
    mesh.update()
    obj = bpy.data.objects.new(node['name'], mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(materials[node['material']])
    uv = mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        poly.use_smooth = True
        for index in poly.loop_indices:
            v = node['vertices'][mesh.loops[index].vertex_index]
            uv.data[index].uv = (v[6], 1-v[7])
    groups = [obj.vertex_groups.new(name=b['name']) for b in node['bones']]
    for index, vertex in enumerate(node['vertices']):
        weights, ids = vertex[11:15], vertex[15:19]
        assert abs(sum(weights)-1) < 0.002
        for weight, bone_id in zip(weights, ids):
            if weight > 0:
                assert bone_id == int(bone_id) and 0 <= bone_id < len(groups)
                groups[int(bone_id)].add([index], weight, 'REPLACE')
    modifier = obj.modifiers.new('Original AC skin weights', 'ARMATURE')
    modifier.object = rig
    meshes.append(obj)

def globals_at(frame):
    if fbx_samples:
        result = {}
        for name, values in fbx_samples[frame].items():
            matrix = Matrix(values)
            location, rotation, scale = matrix.decompose()
            assert max(abs(abs(s)-0.01) for s in scale) < 0.0001, (name, scale)
            matrix = rotation.to_matrix().to_4x4()
            matrix.translation = location*100
            result[name] = inverse_conversion @ matrix @ conversion
        return result
    result = {}
    for n in model['nodes']:
        local = mat(animation[n['name']][frame]) if n['name'] in animation else mat(n['matrix']) if n['kind']==1 else Matrix.Identity(4)
        result[n['name']] = result.get(n['parent'], Matrix.Identity(4)) @ local
    return result

scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, frame_count
for frame in range(frame_count):
    scene.frame_set(frame+1)
    globals_ = globals_at(frame)
    for node in model['nodes']:
        if node['name'] not in binds:
            continue
        bone = rig.pose.bones[node['name']]
        target = conversion @ globals_[bone.name] @ inverse_conversion
        # Derive local delta from the parent's target rather than dependency-graph timing.
        if bone.parent:
            parent_target = conversion @ globals_[bone.parent.name] @ inverse_conversion
            rest_relative = bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
            bone.matrix_basis = rest_relative.inverted() @ parent_target.inverted() @ target
        else:
            bone.matrix_basis = bone.bone.matrix_local.inverted() @ target
        bone.rotation_mode = 'QUATERNION'
        bone.keyframe_insert('location', frame=frame+1)
        bone.keyframe_insert('rotation_quaternion', frame=frame+1)
        bone.keyframe_insert('scale', frame=frame+1)
scene.frame_set(frame_count//2)
# Verify deformation is real, finite and changes across sample frames.
samples = {}
for frame in [1, frame_count//4, frame_count//2, frame_count]:
    scene.frame_set(frame)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    samples[frame] = {}
    for obj in meshes:
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        samples[frame][obj.name] = [list(v.co) for v in mesh.vertices]
        evaluated.to_mesh_clear()
report = {'bones': len(binds), 'frames': frame_count,
          'meshes': {o.name: len(o.data.vertices) for o in meshes}, 'max_vertex_movement_m': {}}
scene.frame_set(frame_count//2)
world = globals_at(frame_count//2-1)
for name in ['DRIVER:RIG_Center', 'DRIVER:RIG_Head', 'DRIVER:RIG_HAND_L']:
    rest = conversion @ binds[name] @ inverse_conversion
    target = conversion @ world[name] @ inverse_conversion
    bone = rig.pose.bones[name]
    print('BONE_CHECK', name, 'rest', max(abs(rest[i][j]-bone.bone.matrix_local[i][j]) for i in range(4) for j in range(4)),
          'pose', max(abs(target[i][j]-bone.matrix[i][j]) for i in range(4) for j in range(4)),
          'det', rest.determinant(), target.determinant())
errors = {}
for node in skin_nodes:
    transforms = [conversion @ world[b['name']] @ mat(b['inverse_bind']) for b in node['bones']]
    maximum = 0
    for index, vertex in enumerate(node['vertices']):
        expected = Vector((0,0,0))
        for weight, bone_id in zip(vertex[11:15], vertex[15:19]):
            if weight > 0:
                expected += (transforms[int(bone_id)] @ Vector(vertex[:3])) * weight
        maximum = max(maximum, (expected-Vector(samples[frame_count//2][node['name']][index])).length)
    errors[node['name']] = maximum
report['skin_reference_error_m'] = errors
print('SKIN_REFERENCE_ERROR', errors)
assert max(errors.values()) < 0.0001, 'Armature differs from original linear skinning'
for obj in meshes:
    change = max((Vector(a)-Vector(b)).length for f in samples for a,b in zip(samples[1][obj.name],samples[f][obj.name]))
    report['max_vertex_movement_m'][obj.name] = change
assert max(report['max_vertex_movement_m'].values()) > 0.05
(output/'conversion.json').write_text(json.dumps(report, indent=2), encoding='utf-8')

scene.frame_set(frame_count//2)
camera_data = bpy.data.cameras.new('hotw_preview_camera')
camera = bpy.data.objects.new('hotw_preview_camera', camera_data)
bpy.context.collection.objects.link(camera)
camera.location = (1.9,-2.7,1.6)
target = Vector((0,-0.1,0.8))
camera.rotation_euler = (target-camera.location).to_track_quat('-Z','Y').to_euler()
camera_data.type = 'ORTHO'
camera_data.ortho_scale = 1.8
scene.camera = camera
for name, location, energy, size in [('key',(1,-3,4),550,4),('fill',(-3,0,2),300,3)]:
    light_data = bpy.data.lights.new(name, 'AREA')
    light_data.energy, light_data.shape, light_data.size = energy, 'DISK', size
    light = bpy.data.objects.new(name, light_data)
    bpy.context.collection.objects.link(light)
    light.location = location
    light.rotation_euler = (target-light.location).to_track_quat('-Z','Y').to_euler()
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.render.resolution_x, scene.render.resolution_y = 700, 700
scene.render.resolution_percentage = 100
scene.world.color = (0.15,0.15,0.15)
scene.render.image_settings.file_format = 'PNG'
bpy.ops.wm.save_as_mainfile(filepath=str(output/'driver_animated.blend'))
for frame in [1, frame_count//2, frame_count]:
    scene.frame_set(frame)
    scene.render.filepath = str(output/f'pose_{frame:03}.png')
    bpy.ops.render.render(write_still=True)
print('HOTW_CONVERSION', json.dumps(report))
