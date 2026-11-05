# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Read-only inspection of the existing passenger authoring blend."""
import bpy,json,hashlib
from mathutils import Matrix
from pathlib import Path
root=Path(__file__).resolve().parents[1]
source=root/'animations/HOTW_Passengers/HOTW_Passengers_Pose_and_Idle.blend'
before=hashlib.sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
assert (scene.frame_start,scene.frame_end)==(1,300)
assert scene.render.fps==30
assert rig.animation_data and rig.animation_data.action
for side in ('L','R'):
 for kind in ('Hand','Foot','Elbow','Knee'):
  bone=rig.pose.bones['CTRL_'+kind+'.'+side];assert not any(bone.lock_location)
chains=[c for pb in rig.pose.bones for c in pb.constraints if c.type=='IK'and not c.mute]
assert len(chains)==4 and all(not c.use_stretch for c in chains)
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
scene.frame_set(1);bpy.context.view_layer.update();start={b.name:b.matrix.copy()for b in rig.pose.bones}
scene.frame_set(300);bpy.context.view_layer.update()
error=max(abs(b.matrix[i][j]-start[b.name][i][j])for b in rig.pose.bones for i in range(4)for j in range(4))
assert error<1e-5
meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
reference_path=root/'experiments/passengers/authoring-reference.json'
reference=json.loads(reference_path.read_text(encoding='utf-8'))
assert meta['poseReferenceHash']==hashlib.sha256(reference_path.read_bytes()).hexdigest()
lookup={b['name']:i for i,b in enumerate(reference['bones'])}
matrix=lambda a:Matrix([a[i:i+4]for i in range(0,16,4)])
pose_errors={}
for name in meta['runtimeBoneNames']:
 i=meta['runtimeBoneNames'].index(name)
 correction=matrix(meta['blenderRest'][name]).inverted()@matrix(meta['runtimeBind'][i])
 actual=rig.pose.bones[name].matrix@correction
 wanted=matrix(reference['pose'][lookup[name]])
 pose_errors[name]=(actual.translation-wanted.translation).length
for side in ('L','R'):
 for part in ('Leg_','Shin_'):assert pose_errors['DRIVER:RIG_'+part+side]<.003
 for part in ('Hill_','Foot_'):assert pose_errors['DRIVER:RIG_'+part+side]<.00001
assert max(pose_errors.values())<.007
assert hashlib.sha256(source.read_bytes()).hexdigest()==before
report={'runtimeReferenceMatched':True,'maxPositionError':max(pose_errors.values()),'footPositionError':max(v for n,v in pose_errors.items()if 'RIG_Hill_'in n or 'RIG_Foot_'in n),'file':str(source),'frames':[1,300],'fps':30,'action':rig.animation_data.action.name,'ikChains':4,'loopError':error,'sha256':before,'unchanged':True,'bones':len(rig.data.bones)}
(root/'experiments/passengers/authoring-inspection.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('PASS_PASSENGER_AUTHORING',json.dumps(report))
