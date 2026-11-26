# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Render a fitted humanoid from consistent full and close review angles."""
import bpy,sys,argparse
from pathlib import Path
from mathutils import Vector,Matrix
from math import radians
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=ROOT/'Source/assets/hotw_driver/driver-hotw.blend');p.add_argument('--output',type=Path,default=ROOT/'Source/assets/hotw_driver/review');p.add_argument('--rest',action='store_true');p.add_argument('--views',default='front,left-front,side,top,bottom');p.add_argument('--neck',action='store_true');p.add_argument('--head-yaw',type=float,default=0);p.add_argument('--clip');p.add_argument('--sample',type=int,default=49);p.add_argument('--detail',choices=['torso','chest','elbow.L','elbow.R','hand.L','hand.R','foot.L','foot.R'])
p.add_argument('--upper-body',action='store_true',help='Hide lower-body faces in memory for unobstructed shoulder diagnostics; never save the source.')
p.add_argument('--action',help='Explicit native/reference action, without HOTW retargeting')
p.add_argument('--overlay-original',action='store_true',help='Overlay the unmodified PlayerMOD body as a cyan wire surface for comparison')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]if'--'in sys.argv else[])
bpy.ops.wm.open_mainfile(filepath=str(a.input),load_ui=False,use_scripts=False)
obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];rig.data.pose_position='REST'if a.rest else'POSE';bpy.context.view_layer.update()
if a.upper_body:
 import bmesh
 bm=bmesh.new();bm.from_mesh(obj.data)
 bmesh.ops.delete(bm,geom=[f for f in bm.faces if all(v.co.z<1.0 for v in f.verts)],context='FACES')
 bm.to_mesh(obj.data);bm.free();obj.data.update();bpy.context.view_layer.update()
if a.clip:
 import json
 motion=json.loads((ROOT/'temp/playermod-driver/motion.json').read_text());rig.animation_data.action=bpy.data.actions['HOTW • '+a.clip]
 f=1+a.sample*30/motion['clips'][a.clip]['fps'];bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
if a.action:
 rig.animation_data.action=bpy.data.actions[a.action];frame=float(rig.animation_data.action.frame_range[1]);bpy.context.scene.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update()
if a.head_yaw:
 basis={pb.name:pb.matrix_basis.copy()for pb in rig.pose.bones}
 rig.animation_data.action=None
 for pb in rig.pose.bones:pb.matrix_basis=basis[pb.name]
 bpy.context.view_layer.update()
 head=rig.pose.bones['mixamorig6_Head'];pose=head.matrix.copy();pivot=pose.translation
 head.matrix=Matrix.Translation(pivot)@Matrix.Rotation(radians(a.head_yaw),4,'Z')@Matrix.Translation(-pivot)@pose;bpy.context.view_layer.update()
overlay=None
if a.overlay_original:
 import bmesh
 with bpy.data.libraries.load(str(ROOT/'Source/assets/hotw_driver/driver-native.blend'),link=False)as(source,destination):destination.objects=['HOTW_Player_Driver','HOTW_Player_Rig']
 original,original_rig=destination.objects
 for item in destination.objects:
  if not item.users_collection:bpy.context.collection.objects.link(item)
 original_rig.animation_data.action=rig.animation_data.action
 retained={obj.data.attributes['HOTW_NATIVE_VERTEX'].data[i].value for face in obj.data.polygons if face.material_index<3 for i in face.vertices}
 bm=bmesh.new();bm.from_mesh(original.data);bm.verts.ensure_lookup_table()
 bmesh.ops.delete(bm,geom=[face for face in bm.faces if any(v.index not in retained for v in face.verts)],context='FACES');bm.to_mesh(original.data);bm.free();bpy.context.view_layer.update()
 overlay=bpy.data.objects.new('HOTW_Original_Overlay',bpy.data.meshes.new_from_object(original.evaluated_get(bpy.context.evaluated_depsgraph_get())))
 bpy.context.collection.objects.link(overlay);overlay.matrix_world=original.matrix_world.copy();overlay.data.materials.clear()
 material=bpy.data.materials.new('Original source cyan wire');material.use_nodes=True;bs=material.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.005,.45,.7,1);bs.inputs['Emission Color'].default_value=(.005,.45,.7,1);bs.inputs['Emission Strength'].default_value=.4;overlay.data.materials.append(material)
 for face in overlay.data.polygons:face.material_index=0
 wire=overlay.modifiers.new('Exact original body wire','WIREFRAME');wire.thickness=.0006;wire.offset=1;wire.use_replace=True
for other in list(bpy.data.objects):
 if other.type in ('LIGHT','CAMERA'):bpy.data.objects.remove(other,do_unlink=True)
 elif other.type=='MESH'and other not in(obj,overlay):other.hide_render=True
evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());points=[obj.matrix_world@Vector(v)for v in evaluated.bound_box];center=sum(points,Vector())/8
size=max((points[i]-points[j]).length for i in range(8)for j in range(8))
if a.neck:center=rig.pose.bones['mixamorig6_Head'].matrix.translation+Vector((0,0,.055))
if a.detail=='chest':center=(rig.pose.bones['mixamorig6_Neck'].head+rig.pose.bones['mixamorig6_Spine2'].head)*.5
elif a.detail=='torso':center=(rig.pose.bones['mixamorig6_Neck'].head+rig.pose.bones['mixamorig6_Hips'].head)*.5
elif a.detail and a.detail.startswith('elbow.'):center=rig.pose.bones['mixamorig6_'+('Left'if a.detail.endswith('L')else'Right')+'ForeArm'].head.copy()
detail_views={}
if a.detail and a.detail.startswith(('hand.','foot.')):
 import json
 side=a.detail[-1];hand=a.detail.startswith('hand.');slot=1 if hand else 2;sign=1 if side=='L'else -1
 indices={i for f in obj.data.polygons if f.material_index==slot for i in f.vertices if obj.data.vertices[i].co.x*sign>0 and(not hand or abs(obj.data.vertices[i].co.x)>.74)}
 posed=evaluated.to_mesh();part=[posed.vertices[i].co.copy()for i in indices];evaluated.to_mesh_clear()
 center=Vector(tuple((min(v[k]for v in part)+max(v[k]for v in part))*.5 for k in range(3)))
 name='mixamorig6_'+('Left'if side=='L'else'Right')+('Hand'if hand else'Foot');bone=rig.pose.bones[name]
 if hand:
  profile=json.loads((ROOT/'Source/assets/hotw_driver/runtime-rig.json').read_text());offset=profile['calibration'][side.lower()]['handOffset'];offset=Matrix([offset[i:i+3]for i in range(0,9,3)])
  orientation=bone.matrix.to_3x3()@offset.inverted();detail_views={'palm':orientation.col[2],'knuckles':-orientation.col[2],'edge':orientation.col[0]}
 else:
  skin=bone.matrix.to_3x3()@bone.bone.matrix_local.to_3x3().inverted();detail_views={'laces':skin@Vector((0,0,1)),'outside':skin@Vector((sign,0,.3)),'sole':skin@Vector((0,0,-1))}
scene=bpy.context.scene;cam=bpy.data.objects.new('Review camera',bpy.data.cameras.new('Review camera'));bpy.context.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO'
for name,delta,power in [('Key',(1.5,-2,2.5),450),('Fill',(-2,-1,1),230),('Rim',(0,2,2),350)]:
 light=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));scene.collection.objects.link(light);light.location=center+Vector(delta);light.data.energy=power;light.data.size=2.5;light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
if 'sole' in a.views.split(','):
 light=bpy.data.objects.new('Sole review fill',bpy.data.lights.new('Sole review fill','AREA'));scene.collection.objects.link(light);light.location=center+Vector((1,-1,-2));light.data.energy=280;light.data.size=1.5;light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
scene.world=scene.world or bpy.data.worlds.new('Review world');scene.world.color=(.08,.08,.08)
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.resolution_x=900;scene.render.resolution_y=1000;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.view_settings.exposure=-.5
views={'front':(0,-3,0),'left-front':(2,-3,1.1),'low':(2,-3,-.9),'side':(3,0,0),'back':(0,3,0),'top':(0,-.01,3),'bottom':(0,-.01,-3)}
views.update(detail_views)
a.output.mkdir(parents=True,exist_ok=True)
for name in a.views.split(','):
 cam.location=center+Vector(views[name]);cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
 inverse=cam.rotation_euler.to_quaternion().inverted();local=[inverse@(v-center)for v in points]
 width=max(v.x for v in local)-min(v.x for v in local);height=max(v.y for v in local)-min(v.y for v in local);cam.data.ortho_scale=max(height,width*1000/900)*1.10
 if a.neck:cam.data.ortho_scale=.48
 if a.detail:cam.data.ortho_scale=.76 if a.detail=='torso'else .43 if a.detail=='chest'else .24 if a.detail.startswith('hand.')else .36 if a.detail.startswith('foot.')else .31
 scene.render.filepath=str(a.output/(name+('-rest'if a.rest else'')+'.png'));bpy.ops.render.render(write_still=True)
