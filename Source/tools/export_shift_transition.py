# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Bake the user's Blender Actions into HOTW's original runtime bone axes."""
import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Matrix

root=Path(__file__).resolve().parents[1]
source=root.parent/'Animation/HOTW_Shift_Transition/HOTW_Shift_Transition_Both_Hands.blend'
bpy.ops.wm.open_mainfile(filepath=str(source))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
metadata=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
names=metadata['runtimeBoneNames']
matrix=lambda a:Matrix([a[i:i+4]for i in range(0,16,4)])
correction={name:matrix(metadata['blenderRest'][name]).inverted()@matrix(metadata['runtimeBind'][i])for i,name in enumerate(names)}
parents={b['name']:names[b['parent']-1] if b['parent'] else None for b in json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())['bones']}
result={'schema':1,'sourceHash':hashlib.sha256(source.read_bytes()).hexdigest(),'clips':{}}
report={'source':str(source),'actions':{}}
for side,label in (('R','RIGHT'),('L','LEFT')):
    action=next(a for a in bpy.data.actions if a.name.startswith('HOTW • Wheel to lever')and a.name.endswith(label))
    rig.animation_data.action=action
    keys=set();tracks={'hand':[],'elbow':[],'forearm':[],'forearmEnd':[]};fingers={}
    suffixes=('456'if side=='R'else'123')
    finger_names=[name for name in names if name.startswith('DRIVER:HAND_')and (name.startswith('DRIVER:HAND_'+side+'_Thumb')if '_Thumb'in name else name[-1]in suffixes)]
    assert len(finger_names)==15
    fingers={name:[]for name in finger_names}
    for layer in action.layers:
        for strip in layer.strips:
            bag=strip.channelbag(rig.animation_data.action_slot)
            if bag:
                for curve in bag.fcurves:
                    keys.update(float(k.co.x)for k in curve.keyframe_points)
    start,end=metadata['frames']
    for sample in range((end-start)*2+1):
        frame=start+sample*.5;bpy.context.scene.frame_set(int(frame),subframe=frame%1)
        bpy.context.view_layer.update()
        deps=bpy.context.evaluated_depsgraph_get();evaluated=rig.evaluated_get(deps)
        pose={name:evaluated.pose.bones[name].matrix@correction[name]for name in names}
        for key,name in (('hand','DRIVER:RIG_HAND_'+side),('elbow','DRIVER:RIG_ForeArm_'+side),('forearm','DRIVER:RIG_ForeArm_'+side)):
            value=pose[name]
            assert all(math.isfinite(x)for row in value for x in row)
            tracks[key].extend(round(x,8)for row in value for x in row)
        helper=pose['DRIVER:RIG_ForeArm_'+side].inverted()@pose['DRIVER:RIG_ForeArm_END_'+side]
        tracks['forearmEnd'].extend(round(x,8)for row in helper for x in row)
        for name in finger_names:
            value=pose[parents[name]].inverted()@pose[name]
            fingers[name].extend(round(x,8)for row in value for x in row)
    count=(end-start)*2+1
    result['clips'][side]={'frames':count,'duration':(end-start)/bpy.context.scene.render.fps*float(bpy.context.scene.render.fps_base),**tracks,'fingers':fingers}
    report['actions'][side]={'name':action.name,'keyframes':sorted(keys),'samples':count,'duration':result['clips'][side]['duration']}
output=root/'mod/hotw/rigged/shift-transition.json'
output.write_text(json.dumps(result,separators=(',',':')),encoding='utf-8')
report['output']=str(output);report['bytes']=output.stat().st_size
(root/'experiments/shift-authoring/export.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('HOTW_TRANSITION_EXPORTED',json.dumps(report))
