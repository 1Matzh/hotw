# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Bake the finished 300-frame idle as additive local runtime-bone motion."""
import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Matrix

root=Path(__file__).resolve().parents[1]
source=root.parent/'Animation/HOTW_Idle/HOTW_Idle_300_Frames.blend'
source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
action=next(a for a in bpy.data.actions if a.name.startswith('HOTW • Idle'))
rig.animation_data.action=action
meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
assert meta['frames']==[1,300]
bones=json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())['bones']
names=meta['runtimeBoneNames']
matrix=lambda a:Matrix([a[i:i+4]for i in range(0,16,4)])
correction={name:matrix(meta['blenderRest'][name]).inverted()@matrix(meta['runtimeBind'][i])for i,name in enumerate(names)}
arm_names=[name for name in names if any(part in name for part in ('RIG_Arm_','RIG_ForeArm_','RIG_HAND_'))]
reference={};tracks={name:[]for name in names};maximum={name:0 for name in names}
global_reference={};global_tracks={name:[]for name in arm_names};global_maximum={name:0 for name in arm_names};hand_travel={}
identity=Matrix.Identity(4)
for frame in range(1,301):
    bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
    evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pose={name:evaluated.pose.bones[name].matrix@correction[name]for name in names}
    for bone in bones:
        name=bone['name'];parent=names[bone['parent']-1]if bone['parent']else None
        local=pose[parent].inverted()@pose[name]if parent else pose[name]
        if frame==1:reference[name]=local.copy()
        delta=reference[name].inverted()@local
        assert all(math.isfinite(v)for row in delta for v in row)
        deviation=max(abs(delta[r][c]-identity[r][c])for r in range(4)for c in range(4))
        maximum[name]=max(maximum[name],deviation)
        if frame in (1,300):
            assert deviation<.0001,'Idle endpoints differ: '+name
            delta=identity
        # Remove roundoff scale/shear from IK matrix evaluation.
        q=delta.to_quaternion().normalized()
        tracks[name].extend(round(v,11)for v in (*delta.translation,q.x,q.y,q.z,q.w))
    for name in arm_names:
        if frame==1:global_reference[name]=pose[name].copy()
        delta=global_reference[name].inverted()@pose[name]
        global_maximum[name]=max(global_maximum[name],max(abs(delta[r][c]-identity[r][c])for r in range(4)for c in range(4)))
        if 'RIG_HAND_'in name:hand_travel[name]=max(hand_travel.get(name,0),delta.translation.length)
        if frame in (1,300):delta=identity
        q=delta.to_quaternion().normalized()
        global_tracks[name].extend(round(v,11)for v in (*delta.translation,q.x,q.y,q.z,q.w))
moving={name:track for name,track in tracks.items()if maximum[name]>.00001}
arm_motion={name:track for name,track in global_tracks.items()if global_maximum[name]>.00001}
fps=bpy.context.scene.render.fps/bpy.context.scene.render.fps_base
keys=set()
for layer in action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for curve in bag.fcurves:keys.update(float(k.co.x)for k in curve.keyframe_points)
local_motion={name:track for name,track in moving.items()if name not in arm_names}
payload={'schema':1,'stride':7,'sourceHash':source_hash,'frames':300,'fps':fps,'duration':299/fps,'joints':local_motion,'arms':arm_motion}
output=root/'mod/hotw/rigged/idle.json'
output.write_text(json.dumps(payload,separators=(',',':')),encoding='utf-8')
folder=root/'experiments/idle-authoring';folder.mkdir(parents=True,exist_ok=True)
report={'source':str(source),'output':str(output),'action':action.name,'frames':300,'fps':fps,'duration':299/fps,'bytes':output.stat().st_size,'keyframes':sorted(keys),'movingBones':{name:maximum[name]for name in moving},'armBones':list(arm_motion),'handTravel':hand_travel}
(folder/'export.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
assert hashlib.sha256(source.read_bytes()).hexdigest()==source_hash
print('HOTW_IDLE_EXPORTED',json.dumps(report))
