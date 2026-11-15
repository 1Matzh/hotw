# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Repair lever finger joint positions, keeping wheel curves and all rotations."""
from pathlib import Path
import bpy,json,hashlib
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/'animations/HOTW_Hand_Closure/HOTW_Hand_Closure.blend'
FOLDER=ROOT/'experiments/hand-closure-authoring'
def matrix(a):return Matrix([a[i:i+4]for i in range(0,16,4)])
def flat(m):return [float(v)for row in m for v in row]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def signature(action,rotations=False):
 rows=[]
 for layer in action.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    for curve in bag.fcurves:
     if rotations and '.rotation_'not in curve.data_path:continue
     rows.append((curve.data_path,curve.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation)for k in curve.keyframe_points]))
 return hashlib.sha256(json.dumps(rows).encode()).hexdigest()
def main():
 before=sha(TARGET);others={p:sha(p)for p in (ROOT/'animations').rglob('*.blend')if p!=TARGET}
 bpy.ops.wm.open_mainfile(filepath=str(TARGET));rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');scene=bpy.context.scene
 if rig.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
 meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string());names=meta['runtimeBoneNames']
 data=json.loads((FOLDER/'poses.json').read_text(encoding='utf-8'));lookup={b['name']:i for i,b in enumerate(data['bones'])}
 correction={n:matrix(meta['blenderRest'][n]).inverted()@matrix(meta['runtimeBind'][i])for i,n in enumerate(names)}
 wheel=bpy.data.actions[meta['actions']['WHEEL']];wheel_before=signature(wheel);report={'sourceBefore':before,'actions':{}}
 for kind,side in (('LEVER RIGHT','R'),('LEVER LEFT','L')):
  action=bpy.data.actions[meta['actions'][kind]];rotationBefore=signature(action,True);rig.animation_data.action=action
  fingers=[n for n in names if n.startswith('DRIVER:HAND_')and ('_'+side+'_'in n or ('Thumb'not in n and n.endswith(('4','5','6')if side=='R'else ('1','2','3'))))]
  children=[n for n in fingers if rig.pose.bones[n].parent.name.startswith('DRIVER:HAND_')]
  original={};gapBefore=0
  for f in range(1,102):
   scene.frame_set(f);bpy.context.view_layer.update();original[f]={n:rig.pose.bones[n].matrix.copy()for n in fingers}
   gapBefore=max(gapBefore,max((rig.pose.bones[n].head-rig.pose.bones[n].parent.tail).length for n in children))
  gapAfter=0;rotationError=0
  for f in range(1,102):
   scene.frame_set(f)
   for n in fingers:
    pb=rig.pose.bones[n];value=original[f][n].copy()
    if n in children:value.translation=pb.parent.tail
    pb.matrix=value;bpy.context.view_layer.update()
    if n in children:
     for axis in range(3):
      if abs(pb.location[axis])<2e-6:pb.location[axis]=0
     pb.keyframe_insert('location',frame=f,group='RIGHT fingers'if side=='R'else 'LEFT fingers')
     bpy.context.view_layer.update()
    rotationError=max(rotationError,max(abs(pb.matrix[r][c]-original[f][n][r][c])for r in range(3)for c in range(3)))
   gapAfter=max(gapAfter,max((rig.pose.bones[n].head-rig.pose.bones[n].parent.tail).length for n in children))
  assert gapAfter<2e-6 and rotationError<3e-5,(kind,gapAfter,rotationError)
  assert signature(action,True)==rotationBefore,'User rotation curves changed'
  for f in (1,51,101):
   scene.frame_set(f);bpy.context.view_layer.update()
   values=data['actions'][kind]['samples'][str(f)]
   for name in names:values[lookup[name]]=flat(rig.pose.bones[name].matrix@correction[name])
   data['actions'][kind]['samples'][str(f)]=values
  meta['referencePoses'][kind]=data['actions'][kind]['samples']['51']
  report['actions'][kind]={'beforeGap':gapBefore,'afterGap':gapAfter,'rotationError':rotationError,'rotationCurvesPreserved':True}
 assert signature(wheel)==wheel_before,'User wheel curves changed'
 meta['fingerLinks']='continuous lever phalanges; finger rotations remain editable'
 text=bpy.data.texts['HOTW • rig metadata (preserve)'];text.clear();text.write(json.dumps(meta,indent=2))
 rig.animation_data.action=wheel;scene.frame_set(101);bpy.context.view_layer.update()
 rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='POSE')
 assert sha(TARGET)==before,'Source changed during repair'
 bpy.context.preferences.filepaths.save_version=1
 bpy.ops.wm.save_as_mainfile(filepath=str(TARGET),compress=True)
 (FOLDER/'poses.json').write_text(json.dumps(data),encoding='utf-8')
 for p,digest in others.items():assert sha(p)==digest,p
 report.update({'sourceAfter':sha(TARGET),'wheelCurvesPreserved':True,'wheelCurveHash':wheel_before})
 (FOLDER/'joint-gap-repair.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
if __name__=='__main__':main()
