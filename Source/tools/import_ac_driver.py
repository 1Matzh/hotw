# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Run with Blender --background --factory-startup --python this_file.
Import the locally installed AC SDK sample into an isolated project file.
"""
import bpy
import json
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sdk = Path(r'G:\SteamLibrary\steamapps\common\assettocorsa\sdk\dev\car_pipeline_2.0rev\Driver animation')
assets = root / 'assets' / 'ac_sdk'
output = root / 'experiments' / 'ac_driver'
assets.mkdir(parents=True, exist_ok=True)
output.mkdir(parents=True, exist_ok=True)
shutil.copy2(sdk / 'DRIVE_BASE.fbx', assets / 'DRIVE_BASE.fbx')
shutil.copytree(sdk / 'Texture', assets / 'Texture', dirs_exist_ok=True)
# This process is started with factory-startup; it has no user scene to preserve.
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.fbx(filepath=str(assets / 'DRIVE_BASE.fbx'), use_anim=True)
scene = bpy.context.scene
report = {'blender': bpy.app.version_string, 'source': str(sdk / 'DRIVE_BASE.fbx'),
          'objects': [], 'actions': []}
for obj in scene.objects:
    entry = {'name': obj.name, 'type': obj.type, 'parent': obj.parent.name if obj.parent else None}
    if obj.type == 'MESH':
        entry.update(vertices=len(obj.data.vertices), polygons=len(obj.data.polygons),
                     materials=[m.name for m in obj.data.materials if m],
                     modifiers=[m.type for m in obj.modifiers],
                     vertex_groups=[g.name for g in obj.vertex_groups])
    if obj.type == 'ARMATURE':
        entry['bones'] = [b.name for b in obj.data.bones]
    report['objects'].append(entry)
for action in bpy.data.actions:
    report['actions'].append({'name': action.name, 'range': list(action.frame_range)})
if bpy.data.actions:
    scene.frame_start = int(min(a.frame_range[0] for a in bpy.data.actions))
    scene.frame_end = int(max(a.frame_range[1] for a in bpy.data.actions))
scene.frame_set((scene.frame_start + scene.frame_end)//2)
report['frame_range'] = [scene.frame_start, scene.frame_end]
samples = {}
for frame in [scene.frame_start, (scene.frame_start+scene.frame_end)//2, scene.frame_end]:
    scene.frame_set(frame)
    samples[str(frame)] = {}
    for obj in scene.objects:
        if obj.type == 'ARMATURE':
            samples[str(frame)][obj.name] = {b.name: [list(row) for row in b.matrix]
                                            for b in obj.pose.bones}
report['pose_samples'] = samples
scene.frame_set((scene.frame_start + scene.frame_end)//2)
(output / 'inspection.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
bpy.ops.wm.save_as_mainfile(filepath=str(output / 'driver_import.blend'))
print('HOTW_IMPORT', json.dumps({
    'blender': report['blender'], 'objects': [(o['name'], o['type']) for o in report['objects']],
    'actions': report['actions'], 'frame_range': report['frame_range']}))
