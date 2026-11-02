# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Reopen the hand-pose workspace, compare references and verify editability."""
import bpy,json,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector

root=Path(__file__).resolve().parents[1]
folder=root/'animations/HOTW_Hand_Poses'
target=folder/'HOTW_Hand_Poses_Wheel_and_Lever.blend'
bpy.ops.wm.open_mainfile(filepath=str(target))
scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
matrix=lambda a:Matrix([a[i:i+4]for i in range(0,16,4)])
names=meta['runtimeBoneNames']
correction={name:matrix(meta['blenderRest'][name]).inverted()@matrix(meta['runtimeBind'][i])for i,name in enumerate(names)}
assert scene.frame_start==scene.frame_end==1
assert len(bpy.data.actions)==3
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
maximum=0
for key,action_name in meta['actions'].items():
    rig.animation_data.action=bpy.data.actions[action_name];scene.frame_set(1);bpy.context.view_layer.update()
    evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
    for i,name in enumerate(names):
        actual=evaluated.pose.bones[name].matrix@correction[name];expected=matrix(meta['referencePoses'][key][i])
        error=max(abs(actual[r][c]-expected[r][c])for r in range(4)for c in range(4))
        maximum=max(maximum,error);assert error<.00005,(key,name,error)
    for side in ('R','L'):
        assert len(meta['fingerBones'][side])==15
        for name in meta['fingerBones'][side]:
            bone=rig.data.bones[name];pb=rig.pose.bones[name]
            assert not bone.hide and not bone.hide_select and any(c.is_visible for c in bone.collections)
            old=pb.rotation_euler.copy();original=pb.matrix.copy();pb.rotation_euler.x+=.1
            bpy.context.view_layer.update()
            assert max(abs(pb.matrix[r][c]-original[r][c])for r in range(3)for c in range(3))>.001
            pb.rotation_euler=old;bpy.context.view_layer.update()
    for obj in (o for o in scene.objects if o.type=='MESH'and o.parent==rig):
        bound=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).bound_box
        assert all(math.isfinite(v)and abs(v)<4 for corner in bound for v in corner)
    lever=next(o for o in scene.objects if o.name.startswith('Gear lever •'))
    assert lever.hide_viewport==(key=='wheel'), 'Lever visibility did not follow Action'
    if key!='wheel':assert lever.location.x>0 if key.endswith('L')else lever.location.x<0
    for layer in rig.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:assert len(curve.keyframe_points)==1 and curve.keyframe_points[0].co.x==1
report={'file':str(target),'actions':meta['actions'],'frames':[1,1],'fingerBones':{'R':15,'L':15},
        'maxRuntimeMatrixError':maximum,'packedImages':sum(bool(i.packed_file)for i in bpy.data.images),
        'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
(folder/'Validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('HOTW_HAND_POSES_VALIDATED',json.dumps(report))

# Review image only. Never save over the editable deliverable during QA.
rig.animation_data.action=bpy.data.actions[meta['actions']['wheel']];scene.frame_set(1)
scene.camera.location=(-.8,-1,.5);focus=Vector((0,.03,-.08))
scene.camera.rotation_euler=(focus-scene.camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera.data.type='ORTHO';scene.camera.data.ortho_scale=.9
scene.render.resolution_x=900;scene.render.resolution_y=700;scene.render.resolution_percentage=100
scene.render.engine='CYCLES';scene.cycles.samples=12
scene.render.filepath=str(root/'experiments/hand-pose-authoring/preview.png')
bpy.ops.render.render(write_still=True)
