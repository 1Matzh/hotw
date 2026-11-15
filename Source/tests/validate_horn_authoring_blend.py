# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Blender: read-only evaluated QA of all 61 horn samples and editable controls."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'experiments/horn-authoring'
TARGET = ROOT / 'animations/HOTW_Horn/HOTW_Horn_Right_Hand.blend'


def matrix(a):
    return Matrix([a[i:i + 4] for i in range(0, 16, 4)])


def error(a, b):
    return max(abs(a[r][c] - b[r][c]) for r in range(4) for c in range(4))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assets(rig):
    """Hash inherited mesh geometry/UVs/skin and packed image bytes."""
    meshes = {}
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH' or obj.parent != rig:
            continue
        value = {'vertices': [list(v.co) for v in obj.data.vertices],
                 'faces': [list(p.vertices) for p in obj.data.polygons],
                 'uvs': [[list(u.uv) for u in layer.data] for layer in obj.data.uv_layers],
                 'weights': [[(g.group, g.weight) for g in v.groups] for v in obj.data.vertices],
                 'groups': [g.name for g in obj.vertex_groups],
                 'materials': [m.name for m in obj.data.materials]}
        meshes[obj.name] = hashlib.sha256(json.dumps(value).encode()).hexdigest()
    images = {i.name: hashlib.sha256(bytes(i.packed_file.data)).hexdigest()
              for i in bpy.data.images if i.source == 'FILE' and i.packed_file}
    wheel = next(o for o in bpy.context.scene.objects if o.name.startswith('Steering wheel'))
    return {'meshes': meshes, 'images': images,
            'wheelMatrix': [v for row in wheel.matrix_world for v in row],
            'wheelVertices': [list(v.co) for v in wheel.data.vertices]}


def main():
    before = sha(TARGET)
    data = json.loads((FOLDER / 'poses.json').read_text(encoding='utf-8'))
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / data['sourceBlend']))
    source_assets = assets(next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE'))
    bpy.ops.wm.open_mainfile(filepath=str(TARGET))
    scene = bpy.context.scene
    rig = next(o for o in scene.objects if o.type == 'ARMATURE')
    meta = json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
    assert assets(rig) == source_assets, 'Original meshes, weights, UVs, materials, wheel or packed textures changed'
    assert all(i.packed_file for i in bpy.data.images if i.source == 'FILE')
    assert scene.render.fps==30 and scene.render.fps_base==1
    assert meta['holdFrame'] == 16 and meta['holdPhase'] == .5
    assert len(bpy.data.actions) == 1
    action = bpy.data.actions[meta['actions']['R']]
    start,end=map(int,action.frame_range);hold=meta['holdFrame']
    count=(end-start)*2+1;hold_sample=(hold-start)*2
    assert start==1 and end==35
    rig.animation_data.action = action
    names = meta['runtimeBoneNames']
    correction = {n: matrix(meta['blenderRest'][n]).inverted() @ matrix(meta['runtimeBind'][i]) for i, n in enumerate(names)}
    iks = [c for pb in rig.pose.bones for c in pb.constraints if c.type == 'IK' and not c.mute]
    assert len(iks) == 1
    ik = iks[0]
    assert ik.chain_count == 2 and not ik.use_stretch and ik.influence == 1
    assert ik.subtarget == 'CTRL_Hand.R' and ik.pole_subtarget == 'CTRL_Elbow.R'
    assert all(pb.ik_stretch == 0 for pb in rig.pose.bones)
    keys = {}
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    keys.setdefault(curve.data_path, set()).update(k.co.x for k in curve.keyframe_points)
    assert all(1. in v for v in keys.values())
    assert 35. in keys['pose.bones["CTRL_Hand.R"].location']
    for n in meta['editableControls']:
        bone, pb = rig.data.bones[n], rig.pose.bones[n]
        assert not bone.hide and not bone.hide_select and not bone.use_connect
        assert any(c.is_visible for c in bone.collections)
        assert not any(pb.lock_location) and not any(pb.lock_rotation) and not pb.lock_rotation_w
        assert {1., 16.} <= keys['pose.bones["' + n + '"].location']
    export = json.loads((ROOT / 'mod/hotw/rigged/horn.json').read_text(encoding='utf-8'))
    assert export['schema'] == 1 and export['frames'] == count and export['fps'] == 60
    assert export['duration'] == (end-start)/30 and export['side']=='R' and export['holdPhase']==(hold-start)/(end-start)
    assert abs(export['returnDuration']-.28*19/15)<1e-9
    assert export['sourceHash'] == before and export['referenceWheel'] == [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
    tracks = [export[k] for k in ('hand', 'elbow', 'forearm', 'forearmEnd')] + list(export['fingers'].values())
    assert len(export['fingers']) == 15
    assert all(len(t) == count * 16 and all(math.isfinite(v) for v in t) and t[:16] == t[-16:] for t in tracks)
    first = None
    maxima = {'nativeBoneLengthError': 0., 'nativeScaleError': 0., 'wristGap': 0.,
              'targetError': 0., 'staticPoseError': 0., 'exportMatrixError': 0., 'startReferenceError': 0.,
              'startJointPositionError': 0., 'helperLocalError': 0., 'fingerLinkLengthChange': 0.,
              'fingerNativeLengthError': 0., 'fingerScaleError': 0.}
    finger_links = {}
    skeleton = json.loads((ROOT / 'mod/hotw/rigged/skeleton.json').read_text())['bones']
    parents = {b['name']: skeleton[b['parent'] - 1]['name'] if b['parent'] else None for b in skeleton}
    samples = []
    moving = {'DRIVER:RIG_Arm_R', 'DRIVER:RIG_ForeArm_R', 'DRIVER:RIG_ForeArm_END_R', 'DRIVER:RIG_HAND_R', *meta['fingerBones']['R']}
    for sample in range(count):
        frame = start + .5 * sample
        scene.frame_set(int(frame), subframe=frame % 1)
        bpy.context.view_layer.update()
        evaluated = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
        pose = {n: evaluated.pose.bones[n].matrix @ correction[n] for n in names}
        if first is None:
            first = {n: p.copy() for n, p in pose.items()}
            # Native IK recomputes the arm's axial rotation from its pole. The
            # wheel hand/fingers and all static references must remain exact.
            native_arm = {'DRIVER:RIG_Arm_R', 'DRIVER:RIG_ForeArm_R', 'DRIVER:RIG_ForeArm_END_R'}
            reference_error = max(error(pose[n], matrix(meta['referencePose'][i]))
                                  for i, n in enumerate(names) if n not in native_arm)
            maxima['startReferenceError'] = reference_error
            assert reference_error < 2e-5, ('Neutral wheel hand/fingers/body changed', reference_error)
            for n in ('DRIVER:RIG_Arm_R', 'DRIVER:RIG_ForeArm_R', 'DRIVER:RIG_HAND_R'):
                expected = matrix(meta['referencePose'][names.index(n)])
                delta = (pose[n].translation - expected.translation).length
                maxima['startJointPositionError'] = max(maxima['startJointPositionError'], delta)
                # The shipping animation has a 0.43mm elbow mismatch. Native
                # no-stretch IK fits its shoulder/wrist exactly, then its elbow.
                assert delta < .0005, ('Neutral joint moved', n, delta)
        for n in ('DRIVER:RIG_Arm_R', 'DRIVER:RIG_ForeArm_R'):
            pb = evaluated.pose.bones[n]
            length_error = abs((pb.tail - pb.head).length - rig.data.bones[n].length)
            scale_error = max(abs(x - 1) for x in pb.matrix.to_scale())
            maxima['nativeBoneLengthError'] = max(maxima['nativeBoneLengthError'], length_error)
            maxima['nativeScaleError'] = max(maxima['nativeScaleError'], scale_error)
            assert length_error < 2e-5, ('Native IK stretched a bone', frame, n, length_error)
            assert scale_error < 2e-5, ('Native IK bone has scale', frame, n, scale_error)
        wrist_gap = (evaluated.pose.bones['DRIVER:RIG_ForeArm_R'].tail - evaluated.pose.bones['DRIVER:RIG_HAND_R'].head).length
        target_error = (evaluated.pose.bones['DRIVER:RIG_HAND_R'].head - evaluated.pose.bones['CTRL_Hand.R'].head).length
        maxima['wristGap'] = max(maxima['wristGap'], wrist_gap)
        maxima['targetError'] = max(maxima['targetError'], target_error)
        assert wrist_gap < .001, ('Unreachable wrist curve / broken native IK chain', frame, wrist_gap)
        assert target_error < 2e-5
        for n in names:
            assert all(math.isfinite(v) for row in pose[n] for v in row)
            if n not in moving:
                maxima['staticPoseError'] = max(maxima['staticPoseError'], error(pose[n], first[n]))
        assert maxima['staticPoseError'] < 2e-5, ('Left hand/body drift', frame, maxima)
        values = {'hand': pose['DRIVER:RIG_HAND_R'], 'elbow': pose['DRIVER:RIG_ForeArm_R'],
                  'forearm': pose['DRIVER:RIG_ForeArm_R'],
                  'forearmEnd': pose['DRIVER:RIG_ForeArm_R'].inverted() @ pose['DRIVER:RIG_ForeArm_END_R']}
        helper_bind = matrix(meta['runtimeBind'][names.index('DRIVER:RIG_ForeArm_R')]).inverted() @ matrix(meta['runtimeBind'][names.index('DRIVER:RIG_ForeArm_END_R')])
        maxima['helperLocalError'] = max(maxima['helperLocalError'], error(values['forearmEnd'], helper_bind))
        assert maxima['helperLocalError'] < 2e-5, ('Helper is not rigid relative to forearm', frame)
        for track, value in values.items():
            maxima['exportMatrixError'] = max(maxima['exportMatrixError'], error(value, matrix(export[track][sample * 16:(sample + 1) * 16])))
        assert maxima['exportMatrixError'] < 2e-5
        for n in meta['fingerBones']['R']:
            local = pose[parents[n]].inverted() @ pose[n]
            length = local.translation.length
            if sample == 0:
                finger_links[n] = length
            maxima['fingerLinkLengthChange'] = max(maxima['fingerLinkLengthChange'], abs(length - finger_links[n]))
            pb = evaluated.pose.bones[n]
            maxima['fingerNativeLengthError'] = max(maxima['fingerNativeLengthError'], abs((pb.tail - pb.head).length - rig.data.bones[n].length))
            maxima['fingerScaleError'] = max(maxima['fingerScaleError'], max(abs(v - 1) for v in pb.matrix.to_scale()))
            encoded = matrix(export['fingers'][n][sample * 16:(sample + 1) * 16])
            assert error(local, encoded) < 2e-5, ('Finger local export differs from Blender', n, frame)
        assert maxima['fingerLinkLengthChange'] < 2e-5, ('Finger/thumb joint spacing stretched', frame, maxima)
        assert maxima['fingerNativeLengthError'] < 2e-5, ('Finger/thumb bone stretched', frame, maxima)
        assert maxima['fingerScaleError'] < 2e-5, ('Finger/thumb bone scaled', frame, maxima)
        for obj in (o for o in scene.objects if o.type == 'MESH' and o.parent == rig):
            assert all(math.isfinite(v) and abs(v) < 4 for corner in obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).bound_box for v in corner)
        if sample == hold_sample:
            palm = pose['DRIVER:RIG_HAND_R'] @ Vector(meta['gripOffset'])
            assert (palm - Vector(export['contact'])).length < 2e-6
            travel = (pose['DRIVER:RIG_HAND_R'].translation - first['DRIVER:RIG_HAND_R'].translation).length
            assert travel > .035, ('Horn gesture has no meaningful wrist motion', travel)
        if sample == count-1:
            endpoint = max(error(first[n], pose[n]) for n in names)
            assert endpoint < 2e-5, ('Return is not the exact neutral pose', endpoint)
        samples.append({'frame': frame, 'wristGap': wrist_gap, 'hand': list(pose['DRIVER:RIG_HAND_R'].translation)})
    # Exercise actual editable transforms on the evaluated saved scene.
    checks = []
    for n in meta['editableControls']:
        scene.frame_set(16)
        bpy.context.view_layer.update()
        pb = rig.pose.bones[n]
        original = pb.matrix_basis.copy()
        start = pb.matrix.copy()
        pb.location.x += .006
        bpy.context.view_layer.update()
        assert (pb.matrix.translation - start.translation).length > .004, ('G blocked', n)
        pb.matrix_basis = original
        if pb.rotation_mode == 'XYZ':
            pb.rotation_euler.x += .15
        else:
            from mathutils import Quaternion
            pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion((1, 0, 0), .15)
        bpy.context.view_layer.update()
        assert error(pb.matrix, start) > .01, ('R blocked', n)
        pb.matrix_basis = original
        checks.append(n)
    for relative, expected in meta['originalBlendHashes'].items():
        assert sha(ROOT.parent / relative) == expected, ('Original blend changed', relative)
    assert sha(TARGET) == before
    report = {'file': str(TARGET), 'sha256': before, 'samples': count, 'nativeIK': True, 'noStretch': True,
              'maxima': maxima, 'exactEndpointsError': endpoint, 'handTravelMeters': travel,
              'contact': export['contact'], 'editableControlChecks': checks,
              'packedImages': len(source_assets['images']), 'preservedMeshes': len(source_assets['meshes']),
              'originalBlendsPreserved': len(meta['originalBlendHashes']), 'poses': samples}
    (FOLDER / 'validation.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('HOTW_HORN_VALIDATED', json.dumps({k: report[k] for k in ('samples', 'maxima', 'exactEndpointsError', 'originalBlendsPreserved')}))
    if '--render' in sys.argv:
        scene.frame_set(16)
        scene.camera.location = (-.7, -.85, .5)
        scene.camera.rotation_euler = (Vector((0, .08, -.07)) - scene.camera.location).to_track_quat('-Z', 'Y').to_euler()
        scene.camera.data.type = 'ORTHO'
        scene.camera.data.ortho_scale = .8
        scene.render.resolution_x, scene.render.resolution_y = 900, 700
        scene.render.resolution_percentage = 100
        scene.render.engine = 'CYCLES'
        scene.cycles.samples = 12
        scene.render.filepath = str(FOLDER / 'contact-preview.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
