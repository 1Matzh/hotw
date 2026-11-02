# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Run in Blender: reopen deliverable, verify endpoint/middle IK and render both poses."""
import bpy,json,math
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1]
folder=ROOT.parent/'Animation/HOTW_Shift_Transition'
bpy.ops.wm.open_mainfile(filepath=str(folder/'HOTW_Shift_Transition.blend'))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
scene=bpy.context.scene
actions=[a for a in bpy.data.actions if a.name.startswith('HOTW • Wheel to lever')]
assert len(actions)==2
assert len(rig.data.bones)==64
assert sum(c.type=='IK'for p in rig.pose.bones for c in p.constraints)==4
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
result={'frames':[],'packedImages':sum(bool(i.packed_file)for i in bpy.data.images),'actions':[a.name for a in actions]}
for action in actions:
    rig.animation_data.action=action
    for frame in (1,8,16,24,31):
        scene.frame_set(frame);bpy.context.view_layer.update()
        entry={'action':action.name,'frame':frame,'gaps':{}}
        for side in ('L','R'):
            for name,target in (('DRIVER:RIG_ForeArm_','CTRL_Hand.'),('DRIVER:RIG_Shin_','CTRL_Foot.')):
                p=rig.pose.bones[name+side];goal=rig.pose.bones[target+side].matrix.translation
                gap=(p.tail-goal).length;entry['gaps'][name+side]=gap
                assert gap<.002,(action.name,frame,name+side,gap)
        for obj in (o for o in scene.objects if o.type=='MESH'and o.parent==rig):
            evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            for corner in evaluated.bound_box:
                assert all(math.isfinite(v)and abs(v)<4 for v in corner),'Invalid deformed character'
        result['frames'].append(entry)
rig.animation_data.action=next(a for a in actions if a.name.endswith('RIGHT'))
scene.render.resolution_x=800;scene.render.resolution_y=800;scene.cycles.samples=16
for frame,name in ((1,'01_Wheel'),(31,'31_Gear_Lever')):
    scene.frame_set(frame);scene.render.filepath=str(folder/(name+'.png'));bpy.ops.render.render(write_still=True)
(ROOT/'experiments/shift-authoring/validation.json').write_text(json.dumps(result,indent=2))
print('HOTW_AUTHORING_VALIDATED',json.dumps({'actions':len(actions),'poses':len(result['frames']),'packedImages':result['packedImages']}))
