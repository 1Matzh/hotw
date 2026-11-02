# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Reopen the delivered scene and compare both Actions to sampled game poses."""
import bpy, json, math, hashlib
from pathlib import Path
from mathutils import Matrix, Vector

root=Path(__file__).resolve().parents[1]
folder=root/'animations/HOTW_Paddle_Shift'
target=folder/'HOTW_Paddle_Shift_Both_Hands.blend'
data=json.loads((root/'experiments/paddle-authoring/poses.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(target))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');scene=bpy.context.scene
metadata=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
names=metadata['runtimeBoneNames']
matrix=lambda a:Matrix([a[i:i+4]for i in range(0,16,4)])
correction={name:matrix(metadata['blenderRest'][name]).inverted()@matrix(metadata['runtimeBind'][i])for i,name in enumerate(names)}
assert scene.frame_start==1 and scene.frame_end==31
assert len(bpy.data.actions)==2
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
maximum=0;counts={};motion={}
for side,action_name in metadata['actions'].items():
    action=bpy.data.actions[action_name];rig.animation_data.action=action
    names_side=metadata['fingerBones'][side];assert len(names_side)==15
    assert all(not rig.data.bones[n].hide and not rig.data.bones[n].hide_select for n in names_side)
    assert all(any(c.is_visible for c in rig.data.bones[n].collections)for n in names_side)
    curves=[]
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:curves.extend(bag.fcurves)
    assert len(curves)==90 and all(len(c.keyframe_points)==31 for c in curves)
    counts[side]=len(names_side)
    for sample,reference in enumerate(data['clips'][side],1):
        scene.frame_set(sample);bpy.context.view_layer.update()
        evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
        for i,name in enumerate(names):
            actual=evaluated.pose.bones[name].matrix@correction[name]
            expected=matrix(reference[i])
            error=max(abs(actual[r][c]-expected[r][c])for r in range(4)for c in range(4))
            maximum=max(maximum,error)
            assert error<.00005,(side,sample,name,error)
        for obj in (o for o in scene.objects if o.type=='MESH' and o.parent==rig):
            bound=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).bound_box
            assert all(math.isfinite(v) and abs(v)<4 for corner in bound for v in corner)
    # Confirm that every visible finger can be adjusted independently, including
    # the second/third phalanges absent from the original AC paddle clips.
    scene.frame_set(16);bpy.context.view_layer.update()
    for name in names_side:
        pb=rig.pose.bones[name];saved=pb.rotation_euler.copy()
        original=pb.matrix.copy();pb.rotation_euler.x+=.1;bpy.context.view_layer.update()
        assert max(abs(pb.matrix[r][c]-original[r][c])for r in range(3)for c in range(3))>.001
        pb.rotation_euler=saved;bpy.context.view_layer.update()
    first=matrix(data['clips'][side][0][names.index(names_side[0])])
    peak=matrix(data['clips'][side][15][names.index(names_side[0])])
    motion[side]=max(abs(first[r][c]-peak[r][c])for r in range(4)for c in range(4))
    assert motion[side]>.05

report={'file':str(target),'actions':metadata['actions'],'fingerBones':counts,'frames':[1,31],
        'comparedPoses':62,'maxRuntimeMatrixError':maximum,'packedImages':sum(bool(i.packed_file)for i in bpy.data.images),
        'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'motion':motion}
(folder/'Validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('HOTW_PADDLE_VALIDATED',json.dumps(report))

# QA renders are separate from the user's .blend; validation never saves it.
scene.render.resolution_x=900;scene.render.resolution_y=700;scene.render.resolution_percentage=100
scene.render.engine='CYCLES';scene.cycles.samples=12
for side in ('R','L'):
    rig.animation_data.action=bpy.data.actions[metadata['actions'][side]];scene.frame_set(16)
    focus=Vector((-.17 if side=='R' else .17,.01,-.01))
    scene.camera.location=(focus.x*1.5,-.65,.38)
    scene.camera.rotation_euler=(focus-scene.camera.location).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.type='ORTHO';scene.camera.data.ortho_scale=.46
    scene.render.filepath=str(root/'experiments/paddle-authoring'/('preview-'+side+'.png'))
    bpy.ops.render.render(write_still=True)
