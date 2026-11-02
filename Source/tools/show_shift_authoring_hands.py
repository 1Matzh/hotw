# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Expose both finger collections in a COPY of an existing authored Blender file."""
import bpy, json, hashlib
from pathlib import Path

folder=Path(__file__).resolve().parents[2]/'Animation/HOTW_Shift_Transition'
source=folder/'HOTW_Shift_Transition.blend'
target=folder/'HOTW_Shift_Transition_Both_Hands.blend'
assert not target.exists(), 'Refusing to overwrite an existing corrected animation'
source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source))

def animation_snapshot():
    result=[]
    for action in bpy.data.actions:
        curves=[]
        for layer in action.layers:
            for strip in layer.strips:
                for bag in getattr(strip,'channelbags',[]):
                    for curve in bag.fcurves:
                        curves.append((curve.data_path,curve.array_index,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type)for k in curve.keyframe_points]))
        result.append((action.name,curves))
    return result

before=animation_snapshot()
assert any(curves for _,curves in before), 'No animation data found'
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
counts={}
for side in ('RIGHT','LEFT'):
    group=next(c for c in rig.data.collections_all if c.name.startswith('Fingers')and side in c.name)
    group.is_visible=True
    if hasattr(group,'is_solo'):group.is_solo=False
    for bone in group.bones:
        bone.hide=False;bone.hide_select=False
    counts[side]=len(group.bones)
    assert counts[side]>0
for group in rig.data.collections_all:
    if hasattr(group,'is_solo'):group.is_solo=False
assert animation_snapshot()==before, 'Animation changed before save'
frame=bpy.context.scene.frame_current
action=rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None
bpy.ops.wm.save_as_mainfile(filepath=str(target))
bpy.ops.wm.open_mainfile(filepath=str(target))
assert animation_snapshot()==before, 'Animation changed after reopening'
assert hashlib.sha256(source.read_bytes()).hexdigest()==source_hash, 'Original file changed'
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
for side in ('RIGHT','LEFT'):
    group=next(c for c in rig.data.collections_all if c.name.startswith('Fingers')and side in c.name)
    assert group.is_visible and all(not b.hide and not b.hide_select for b in group.bones)
report={'source':str(source),'copy':str(target),'sourceHash':source_hash,'visibleFingerBones':counts,'preservedActions':[name for name,_ in before],'preservedFCurves':sum(len(curves)for _,curves in before),'frame':frame,'activeAction':action}
(folder/'Both_Hands_Validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('HOTW_BOTH_HANDS_READY',json.dumps(report))
