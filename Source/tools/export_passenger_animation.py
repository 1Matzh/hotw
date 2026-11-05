# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Bake the passenger's edited base and additive local idle without editing Blender."""
import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Matrix
root=Path(__file__).resolve().parents[1]
source=root/'animations/HOTW_Passengers/HOTW_Passengers_Pose_and_Idle.blend'
source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
assert (scene.frame_start,scene.frame_end)==(1,300)
assert rig.animation_data and rig.animation_data.action
names=meta['runtimeBoneNames'];bones=json.loads((root/'mod/hotw/rigged/skeleton.json').read_text(encoding='utf-8'))['bones']
assert names==[b['name']for b in bones[:len(names)]]
assert all(b['name']in {'DRIVER:RIG_Eye_L','DRIVER:RIG_Eye_R'}for b in bones[len(names):])
matrix=lambda a:Matrix([a[i:i+4]for i in range(0,16,4)])
correction={n:matrix(meta['blenderRest'][n]).inverted()@matrix(meta['runtimeBind'][i])for i,n in enumerate(names)}
parents={b['name']:bones[b['parent']-1]['name']if b['parent']else None for b in bones[:len(names)]}
samples={}
identity=Matrix.Identity(4);reference={};base={};tracks={n:[]for n in names};maximum={n:0 for n in names};errors={}
# Keep the unedited legs at the exact runtime driver baseline, avoiding IK rounding.
authored_reference=json.loads((root/'experiments/passengers/authoring-reference.json').read_text(encoding='utf-8'))
leg_names={n for n in names if any(p in n for p in ('RIG_Leg_','RIG_Shin_','RIG_Hill_','RIG_Foot_'))}
for frame in range(1,301):
 scene.frame_set(frame);bpy.context.view_layer.update();evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
 pose={n:evaluated.pose.bones[n].matrix@correction[n]for n in names}
 if frame in (1,55,105,160,220,300):samples[str(frame)]={n:[float(v)for row in a for v in row]for n,a in pose.items()}
 for i,n in enumerate(names):
  parent=parents[n];local=pose[parent].inverted()@pose[n]if parent else pose[n]
  if frame==1:
   reference[n]=local.copy();base[n]=[round(v,10)for row in pose[n]for v in row]
   if n in leg_names:base[n]=authored_reference['pose'][i]
  delta=reference[n].inverted()@local
  assert all(math.isfinite(v)for row in delta for v in row)
  deviation=max(abs(delta[r][c]-identity[r][c])for r in range(4)for c in range(4));maximum[n]=max(maximum[n],deviation)
  if frame==300:errors[n]=deviation;assert deviation<.0001,'Idle loop endpoints differ: '+n
  if frame in (1,300):delta=identity
  q=delta.to_quaternion().normalized()
  tracks[n].extend(round(v,11)for v in (*delta.translation,q.x,q.y,q.z,q.w))
fps=scene.render.fps/scene.render.fps_base
payload={'schema':1,'stride':7,'sourceHash':source_hash,'frames':300,'fps':fps,'duration':299/fps,'base':base,'joints':{n:tracks[n]for n in names if maximum[n]>1e-5}}
output=root/'mod/hotw/rigged/passengers.json';output.write_text(json.dumps(payload,separators=(',',':'))+'\n',encoding='utf-8')
report={'source':str(source),'sourceHash':source_hash,'action':rig.animation_data.action.name,'frames':300,'fps':fps,'duration':299/fps,'bytes':output.stat().st_size,'loopError':max(errors.values()),'movingBones':{n:maximum[n]for n in payload['joints']}}
(root/'experiments/passengers/idle-samples.json').write_text(json.dumps(samples,separators=(',',':')),encoding='utf-8')
(root/'experiments/passengers/idle-export.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
assert hashlib.sha256(source.read_bytes()).hexdigest()==source_hash
print('PASS_PASSENGER_IDLE_EXPORT',json.dumps(report))
