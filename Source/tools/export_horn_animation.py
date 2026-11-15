# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Blender background: export evaluated horn poses; never save the source blend."""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'animations/HOTW_Horn/HOTW_Horn_Right_Hand.blend'
OUTPUT = ROOT / 'mod/hotw/rigged/horn.json'
FOLDER = ROOT / 'experiments/horn-authoring'


def matrix(a):
    return Matrix([a[i:i + 4] for i in range(0, 16, 4)])


def values(value):
    result = [round(float(x), 9) for row in value for x in row]
    assert all(math.isfinite(x) for x in result)
    return result


def export():
    source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    rig = next(o for o in scene.objects if o.type == 'ARMATURE')
    meta = json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
    names = meta['runtimeBoneNames']
    correction = {n: matrix(meta['blenderRest'][n]).inverted() @ matrix(meta['runtimeBind'][i])
                  for i, n in enumerate(names)}
    bones = json.loads((ROOT / 'mod/hotw/rigged/skeleton.json').read_text())['bones']
    parents = {b['name']: bones[b['parent'] - 1]['name'] if b['parent'] else None for b in bones}
    action = bpy.data.actions[meta['actions']['R']]
    rig.animation_data.action = action
    start=int(action.frame_range[0]);end=int(action.frame_range[1])
    hold=meta['holdFrame'];assert start==1 and end>hold>start
    count=(end-start)*2+1;hold_sample=(hold-start)*2
    assert scene.render.fps == 30 and scene.render.fps_base == 1
    result = {'schema': 1, 'frames': count, 'fps': 60, 'duration': (end-start)/30, 'holdPhase': (hold-start)/(end-start), 'side': 'R',
              'sourceFrames': [start,end], 'holdFrame': hold,
              'sourceHash': source_hash, 'sourceAction': action.name,
              'referenceWheel': meta['referenceWheel'], 'referencePose': {},
              'reachDuration': meta.get('reachDuration', .24), 'returnDuration': meta.get('returnDuration', .28)*(end-hold)/(meta['frames'][-1]-hold),
              'hand': [], 'elbow': [], 'forearm': [], 'forearmEnd': [],
              'fingers': {n: [] for n in meta['fingerBones']['R']}}
    snapshots = {}
    for sample in range(count):
        frame = start + sample * .5
        scene.frame_set(int(frame), subframe=frame % 1)
        bpy.context.view_layer.update()
        evaluated = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
        pose = {n: evaluated.pose.bones[n].matrix @ correction[n] for n in names}
        if sample == 0:
            result['referencePose'] = {n: values(pose[n]) for n in names}
        for track, name in (('hand', 'DRIVER:RIG_HAND_R'), ('elbow', 'DRIVER:RIG_ForeArm_R'),
                            ('forearm', 'DRIVER:RIG_ForeArm_R')):
            result[track].extend(values(pose[name]))
        result['forearmEnd'].extend(values(pose['DRIVER:RIG_ForeArm_R'].inverted() @ pose['DRIVER:RIG_ForeArm_END_R']))
        for n in result['fingers']:
            result['fingers'][n].extend(values(pose[parents[n]].inverted() @ pose[n]))
        if sample in (0, hold_sample, count-1):
            snapshots[str(frame)] = {n: values(pose[n]) for n in ('DRIVER:RIG_Arm_R', 'DRIVER:RIG_ForeArm_R', 'DRIVER:RIG_HAND_R')}
        if sample == hold_sample:
            contact = pose['DRIVER:RIG_HAND_R'] @ Vector(meta['gripOffset'])
            result['contact'] = [round(x, 9) for x in contact]
    tracks = [result[k] for k in ('hand', 'elbow', 'forearm', 'forearmEnd')] + list(result['fingers'].values())
    assert all(len(t) == count * 16 for t in tracks)
    endpoint_error = max(abs(t[i] - t[-16 + i]) for t in tracks for i in range(16))
    assert endpoint_error < 2e-5, ('Return endpoint differs from wheel start', endpoint_error)
    # Export literal equal endpoints; evaluated float noise is checked above.
    for track in tracks:
        track[-16:] = track[:16]
    OUTPUT.write_text(json.dumps(result, separators=(',', ':')), encoding='utf-8')
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == source_hash
    report = {'source': str(SOURCE), 'output': str(OUTPUT), 'sourceHash': source_hash,
              'samples': count, 'fps': 60, 'sourceFrames': [start,end], 'holdFrame': hold, 'holdSample': hold_sample+1, 'returnDuration': result['returnDuration'], 'contact': result['contact'],
              'evaluatedEndpointError': endpoint_error, 'snapshots': snapshots, 'bytes': OUTPUT.stat().st_size}
    (FOLDER / 'export.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('HOTW_HORN_EXPORTED', json.dumps({k: report[k] for k in ('samples', 'contact', 'evaluatedEndpointError', 'bytes')}))


if __name__ == '__main__':
    export()
