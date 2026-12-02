# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Create an independent, editable hand-closure blend; preserve user work."""
from pathlib import Path
import hashlib,json
import bpy
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'animations/HOTW_Hand_Closure'
TARGET=FOLDER/'HOTW_Hand_Closure.blend'
def matrix(a):return Matrix([a[i:i+4]for i in range(0,16,4)])
def main():
 assert not TARGET.exists(),'Refusing to overwrite existing hand authoring file'
 data=json.loads((ROOT/'experiments/hand-closure-authoring/poses.json').read_text(encoding='utf-8'))
 source=ROOT/data['sourceBlend'];assert hashlib.sha256(source.read_bytes()).hexdigest()==data['sourceHash']
 bpy.ops.wm.open_mainfile(filepath=str(source))
 scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
 if rig.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
 meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
 names=meta['runtimeBoneNames'];lookup={b['name']:i for i,b in enumerate(data['bones'])}
 correction={n:matrix(meta['runtimeBind'][i]).inverted()@matrix(meta['blenderRest'][n])for i,n in enumerate(names)}
 rig.animation_data_clear()
 for action in list(bpy.data.actions):bpy.data.actions.remove(action)
 for pb in rig.pose.bones:
  for c in pb.constraints:c.mute=True
  pb.rotation_mode='XYZ' if pb.name.startswith('DRIVER:HAND_')else 'QUATERNION'
  pb.ik_stretch=0
 for obj in scene.objects:
  if obj.name.startswith(('Gear lever','Gear knob')):
   obj.animation_data_clear();obj.hide_render=True;obj.hide_set(True)
 actions={}
 for kind,entry in data['actions'].items():
  action=bpy.data.actions.new(entry['name']);action.use_fake_user=True
  rig.animation_data_create();rig.animation_data.action=action
  previous={}
  for frame in data['frames']:
   scene.frame_set(frame)
   for n in names:
    pb=rig.pose.bones[n];pb.matrix=matrix(entry['samples'][str(frame)][lookup[n]])@correction[n]
    if pb.rotation_mode=='XYZ':
     pb.rotation_euler=pb.matrix_basis.to_euler('XYZ',previous[n])if n in previous else pb.matrix_basis.to_euler('XYZ')
     previous[n]=pb.rotation_euler.copy()
    bpy.context.view_layer.update()
   for n in names:
    pb=rig.pose.bones[n]
    group=('RIGHT fingers' if '_R_'in n or n.endswith(('4','5','6'))else 'LEFT fingers')if n.startswith('DRIVER:HAND_')else 'Fixed reference'
    for path in ('location','rotation_euler'if pb.rotation_mode=='XYZ'else 'rotation_quaternion','scale'):pb.keyframe_insert(path,frame=frame,group=group)
  for layer in action.layers:
   for strip in layer.strips:
    for bag in strip.channelbags:
     for curve in bag.fcurves:
      for key in curve.keyframe_points:key.interpolation='LINEAR'
  actions[kind]=action.name
 fingers=[n for n in names if n.startswith('DRIVER:HAND_')]
 for pb in rig.pose.bones:
  finger=pb.name in fingers
  pb.bone.hide=pb.bone.hide_select=not finger
  if finger:
   pb.lock_location=pb.lock_rotation=(False,False,False);pb.lock_scale=(True,True,True)
   pb.lock_rotation_w=pb.lock_rotations_4d=False
 for collection in rig.data.collections_all:
  if hasattr(collection,'is_solo'):collection.is_solo=False
  collection.is_visible=collection.name.startswith('Fingers')
 scene.frame_start,scene.frame_end=1,101;scene.render.fps=30
 scene.use_preview_range=True;scene.frame_preview_start,scene.frame_preview_end=1,101
 scene.tool_settings.use_keyframe_insert_auto=False
 scene.timeline_markers.clear()
 for f,label in ((1,'OPEN -100%'),(51,'BASE 0%'),(101,'CLOSED +100%')):scene.timeline_markers.new(label,frame=f)
 guide='''HOTW HAND CLOSURE

Use the wheel, right lever, or left lever action in the Action Editor.
The three runtime endpoints are open at frame 1 (-100%), the base pose at
frame 51 (0%), and closed at frame 101 (+100%). Blender interpolates between
them for preview. The file opens at frame 101.

Select a finger or thumb in Pose Mode and use G or R. Key Location and
Rotation at the edited frame. To change only the closed thumb pose, edit
the thumb at frame 101. Use the body and wrists as fixed references.
Preserve the rig, weights, action names, and rig metadata. Textures are
packed. Save the file before re-exporting the endpoints.
'''
 for text in list(bpy.data.texts):
  if text.name.startswith(('LEIA-ME','HOTW • Animation guide')):bpy.data.texts.remove(text)
 bpy.data.texts.new('HOTW • Animation guide').write(guide)
 meta.update({'purpose':'hand closure endpoints','actions':actions,'frames':data['frames'],'fingerBones':fingers,
              'referencePoses':{k:v['samples']['51']for k,v in data['actions'].items()},
              'sourceBlend':data['sourceBlend'],'sourceBlendHash':data['sourceHash'],'editableTransforms':['location','rotation']})
 text=bpy.data.texts['HOTW • rig metadata (preserve)'];text.clear();text.write(json.dumps(meta,indent=2))
 rig.animation_data.action=bpy.data.actions[actions['WHEEL']];scene.frame_set(101);bpy.context.view_layer.update()
 rig.show_in_front=True
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='DOPESHEET_EDITOR':area.spaces.active.mode='ACTION'
   if area.type=='VIEW_3D':
    space=area.spaces.active;space.overlay.show_relationship_lines=False;space.shading.type='MATERIAL'
    space.region_3d.view_location=(0,.03,-.05);space.region_3d.view_distance=.65
    space.region_3d.view_rotation=Vector((.1,-1,.4)).to_track_quat('Z','Y')
 bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
 bpy.ops.object.mode_set(mode='POSE');bpy.ops.pose.select_all(action='DESELECT')
 for side in ('L','R'):
  bone=rig.data.bones['DRIVER:HAND_'+side+'_Thumb1']
  if hasattr(rig.pose.bones[bone.name],'select'):rig.pose.bones[bone.name].select=True
  else:bone.select=True
 rig.data.bones.active=rig.data.bones['DRIVER:HAND_R_Thumb1']
 FOLDER.mkdir(parents=True,exist_ok=True);(FOLDER/'README.txt').write_text(guide,encoding='utf-8')
 bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(TARGET),compress=True)
 for name,sha in data['originalBlends'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha,name
 print('HAND_CLOSURE_CREATED',TARGET)
if __name__=='__main__':main()
