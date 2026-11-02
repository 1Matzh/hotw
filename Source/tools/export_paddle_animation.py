# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Bake edited paddle Actions into additive finger deltas in runtime axes."""
import bpy, json, hashlib, math
from pathlib import Path
from mathutils import Matrix

root=Path(__file__).resolve().parents[1]
source=root/'animations/HOTW_Paddle_Shift/HOTW_Paddle_Shift_Both_Hands.blend'
source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
names=meta['runtimeBoneNames']
bones=json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())['bones']
assert names==[b['name']for b in bones], 'Authoring skeleton does not match the shipping driver'
matrix=lambda a:Matrix([a[i:i+4]for i in range(0,16,4)])
correction={name:matrix(meta['blenderRest'][name]).inverted()@matrix(meta['runtimeBind'][i])for i,name in enumerate(names)}
reference={name:matrix(meta['referencePose'][i])for i,name in enumerate(names)}
parents={b['name']:names[b['parent']-1]if b['parent']else None for b in bones}
baseline={name:reference[parents[name]].inverted()@reference[name]for side in ('L','R')for name in meta['fingerBones'][side]}
original=json.loads((root/'mod/hotw/rigged/shifts.json').read_text())
output=json.loads(json.dumps(original))
report={'source':str(source),'sourceHash':source_hash,'clips':{}}
# Reference poses allow a direct Blender/runtime comparison after export.
expected={'schema':1,'base':meta['referencePose'],'clips':{}}
identity=Matrix.Identity(4)
start,end=meta['frames'];samples=(end-start)*2+1
for side,kind in (('R','up'),('L','down')):
    action=bpy.data.actions.get(meta['actions'][side])
    assert action, 'Missing paddle Action for '+side
    rig.animation_data.action=action
    tracks={name:[]for name in meta['fingerBones'][side]};maximum={name:0 for name in tracks}
    poses=[];endpoints={};translation=0;wrist_motion=0
    keyframes=set()
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:keyframes.update(float(k.co.x)for k in curve.keyframe_points)
    for sample in range(samples):
        frame=start+sample*.5;scene.frame_set(int(frame),subframe=frame%1)
        bpy.context.view_layer.update()
        evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
        pose={name:evaluated.pose.bones[name].matrix@correction[name]for name in names}
        poses.append([[round(v,9)for row in pose[name]for v in row]for name in names])
        hand='DRIVER:RIG_HAND_'+side
        wrist_motion=max(wrist_motion,max(abs(pose[hand][r][c]-reference[hand][r][c])for r in range(4)for c in range(4)))
        endpoint_error=0
        for name,track in tracks.items():
            local=pose[parents[name]].inverted()@pose[name]
            delta=baseline[name].inverted()@local
            assert all(math.isfinite(v)for row in delta for v in row), 'Invalid finger transform: '+name
            translation=max(translation,delta.translation.length)
            # Finger lengths are fixed. Blender float noise must not introduce
            # additive stretching, scale or shear when different grips are used.
            rigid=delta.to_quaternion().normalized().to_matrix().to_4x4()
            deviation=max(abs(rigid[r][c]-identity[r][c])for r in range(4)for c in range(4))
            maximum[name]=max(maximum[name],deviation);endpoint_error=max(endpoint_error,deviation)
            if sample in (0,samples-1):
                assert deviation<.002, ('Paddle endpoints must match the steering grip',side,frame,name,deviation)
                rigid=identity
            track.extend(round(v,9)for row in rigid for v in row)
        if sample in (0,samples-1):endpoints[str(frame)]=endpoint_error
    assert translation<.0001, ('Paddle animation moved finger joints instead of rotating them',side,translation)
    assert wrist_motion<.0001, ('Only fingers can be exported by the paddle workspace',side,wrist_motion)
    assert max(maximum.values())>.01, 'No finger movement in '+action.name
    clip={'frames':samples,'joints':tracks,'envelope':'baked','duration':meta['runtimeDuration'],
          'sourceHash':source_hash,'sourceAction':action.name}
    output['clips'][kind]=clip;expected['clips'][side]=poses
    report['clips'][side]={'action':action.name,'frames':samples,'duration':clip['duration'],'keyframes':sorted(keyframes),
                          'maxTranslationNoise':translation,'maxWristError':wrist_motion,'endpoints':endpoints,
                          'movingBones':{name:value for name,value in maximum.items()if value>.0001}}
assert output['clips']['lever']==original['clips']['lever'], 'Lever animation changed during paddle export'
assert hashlib.sha256(source.read_bytes()).hexdigest()==source_hash, 'User .blend changed'
folder=root/'experiments/paddle-authoring';folder.mkdir(parents=True,exist_ok=True)
(folder/'export-candidate.json').write_text(json.dumps(output,separators=(',',':')),encoding='utf-8')
(folder/'export-poses.json').write_text(json.dumps(expected,separators=(',',':')),encoding='utf-8')
(folder/'export-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('HOTW_PADDLE_EXPORTED',json.dumps(report))
