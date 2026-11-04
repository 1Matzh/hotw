# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Export only the edited WHEEL Action, retaining hand/finger positions and rotations."""
import bpy,hashlib,json,math
from pathlib import Path
from mathutils import Matrix

def hand_transform(delta):
    assert all(math.isfinite(v)for row in delta for v in row),'Invalid hand/finger transform'
    assert max(abs(v-1)for v in delta.to_scale())<.0001,'Hand/finger scaled'
    result=delta.to_quaternion().normalized().to_matrix().to_4x4()
    result.translation=delta.translation
    return result

root=Path(__file__).resolve().parents[1]
source=root/'animations/HOTW_Hand_Poses/HOTW_Hand_Poses_Wheel_and_Lever.blend'
source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
bones=json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())['bones']
names=[b['name']for b in bones];assert names==meta['runtimeBoneNames']
matrix=lambda a:Matrix([a[i:i+4]for i in range(0,16,4)])
correction={name:matrix(meta['blenderRest'][name]).inverted()@matrix(meta['runtimeBind'][i])for i,name in enumerate(names)}
parents={b['name']:names[b['parent']-1]if b['parent']else None for b in bones}
reference={name:matrix(meta['referencePoses']['wheel'][i])for i,name in enumerate(names)}
action=bpy.data.actions[meta['actions']['wheel']]
rig.animation_data.action=action;scene.frame_set(1);bpy.context.view_layer.update()
evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
pose={name:evaluated.pose.bones[name].matrix@correction[name]for name in names}
finger_names=meta['fingerBones']['L']+meta['fingerBones']['R']
assert len(set(finger_names))==30
editable=finger_names+['DRIVER:RIG_HAND_L','DRIVER:RIG_HAND_R']
unchanged=max(abs(pose[n][r][c]-reference[n][r][c])for n in names if n not in editable for r in range(4)for c in range(4))
assert unchanged<.0001,('The wheel Action moved an arm/body reference',unchanged)
joints={};noise=0;maximum=0
for name in editable:
    parent=parents[name]
    baseline=reference[parent].inverted()@reference[name]
    local=pose[parent].inverted()@pose[name]
    delta=baseline.inverted()@local
    noise=max(noise,delta.translation.length)
    rigid=hand_transform(delta)
    if max(abs(rigid[r][c]-(1 if r==c else 0))for r in range(4)for c in range(4))<.00001:
        rigid=Matrix.Identity(4)
    for axis in range(3):
        if abs(rigid[axis][3])<.000001:rigid[axis][3]=0
    maximum=max(maximum,max(abs(rigid[r][c]-(1 if r==c else 0))for r in range(4)for c in range(4)))
    joints[name]=[round(v,9)for row in rigid for v in row]
assert maximum>.01,'No changes in the wheel finger pose'
folder=root/'experiments/hand-pose-authoring'
candidate=root/'experiments/paddle-authoring/export-candidate.json'
output=json.loads((root/'mod/hotw/rigged/shifts.json').read_text())
clips=json.dumps(output['clips'],sort_keys=True)
output['wheelGrip']={'sourceHash':source_hash,'sourceAction':action.name,'joints':joints}
assert clips==json.dumps(output['clips'],sort_keys=True),'Static grip changed an animation'
candidate.write_text(json.dumps(output,separators=(',',':')),encoding='utf-8')
(folder/'wheel-export-poses.json').write_text(json.dumps({'names':names,'pose':[[round(v,9)for row in pose[n]for v in row]for n in names],'base':meta['referencePoses']['wheel']},separators=(',',':')))
report={'source':str(source),'sourceHash':source_hash,'action':action.name,'hands':2,'joints':32,
        'maxTranslation':noise,'maxReferenceError':unchanged,'maxTransformChange':maximum,
        'importedLeverActions':[]}
(folder/'wheel-export-report.json').write_text(json.dumps(report,indent=2))
assert hashlib.sha256(source.read_bytes()).hexdigest()==source_hash
print('HOTW_WHEEL_GRIP_EXPORTED',json.dumps(report))
