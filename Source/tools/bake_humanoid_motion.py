# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Bake validated HOTW motion onto the existing native humanoid hierarchy."""
import bpy,json,sys,argparse
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver';WORK=ROOT/'temp/playermod-driver'
def run(input_path,output_path,display_action=None):
 bpy.ops.wm.open_mainfile(filepath=str(input_path),load_ui=False,use_scripts=False)
 rig=bpy.data.objects['HOTW_Driver_Rig'];obj=bpy.data.objects['HOTW_Driver'];obj.hide_set(True);rig.data.pose_position='POSE'
 motion=json.loads((WORK/'motion.json').read_text());nodes=motion['nodes'];rest={b.name:b.matrix_local.copy()for b in rig.data.bones}
 for a in list(bpy.data.actions):
  if a.name.startswith('HOTW • '):bpy.data.actions.remove(a)
 for clip,row in motion['clips'].items():
  action=bpy.data.actions.new('HOTW • '+clip);action.use_fake_user=True;rig.animation_data.action=action;previous={}
  for pb in rig.pose.bones:pb.rotation_mode='QUATERNION';pb.matrix_basis.identity()
  for j,poses in enumerate(row['poses']):
   world=[Matrix([m[i:i+4]for i in range(0,16,4)])for m in poses];frame=1+j*30/row['fps']
   for i,node in enumerate(nodes):
    name=node['authoring']
    if name is None:continue
    pb=rig.pose.bones[name];parent=node['parent']-1
    basis=rest[name].inverted()@(rest[nodes[parent]['authoring']]@world[parent].inverted()@world[i]if nodes[parent]['authoring']else world[i])
    pb.location=basis.translation;pb.rotation_quaternion=basis.to_quaternion();pb.scale=(1,1,1)
    if name in previous and previous[name].dot(pb.rotation_quaternion)<0:pb.rotation_quaternion.negate()
    previous[name]=pb.rotation_quaternion.copy()
    pb.keyframe_insert('location',frame=frame,group=name);pb.keyframe_insert('rotation_quaternion',frame=frame,group=name)
  for layer in action.layers:
   for strip in layer.strips:
    for bag in strip.channelbags:
     for curve in bag.fcurves:
      for point in curve.keyframe_points:point.interpolation='LINEAR'
  print('BAKED NATIVE',clip,len(row['poses']),flush=True)
 rig.animation_data.action=bpy.data.actions['HOTW • Steering'];frame=1+49*30/motion['clips']['Steering']['fps'];bpy.context.scene.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update();obj.hide_set(False)
 expected=motion['clips']['Steering']['poses'][49];error=0
 for i,node in enumerate(nodes):
  if node['authoring']:
   actual=rig.pose.bones[node['authoring']].matrix;target=Matrix([expected[i][j:j+4]for j in range(0,16,4)]);error=max(error,(actual.translation-target.translation).length)
 assert error<.0001,('Blender retarget mismatch',error)
 if display_action:
  rig.animation_data.action=bpy.data.actions[display_action];bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 rig['HOTW_adapter']='Native humanoid; source hierarchy with documented skin repairs';rig['HOTW_native_weights_unchanged']=not bool(obj.get('HOTW_skin_repair_version'));rig['HOTW_native_weights_unchanged_outside_repairs']=True
 bpy.context.scene.render.fps=30;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(output_path));print('NATIVE BLENDER MATCH',error,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=ASSET/'driver-materials.blend');p.add_argument('--output',type=Path,default=ASSET/'driver-retarget.blend');p.add_argument('--display-action');a=p.parse_args(sys.argv[sys.argv.index('--')+1:]if'--'in sys.argv else[]);run(a.input,a.output,a.display_action)
