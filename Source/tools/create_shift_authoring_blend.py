# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Blender background: portable, editable HOTW driver with IK and two endpoints."""
import bpy,json,math,xml.etree.ElementTree as ET
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion

ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/'experiments/shift-authoring/poses.json').read_text())
OUT=ROOT.parent/'Animation/HOTW_Shift_Transition'
OUT.mkdir(parents=True,exist_ok=True)
Q=lambda n:'{http://www.collada.org/2005/11/COLLADASchema}'+n
matrix=lambda a:Matrix([a[i:i+4]for i in range(0,16,4)])
bind=[matrix(a)for a in DATA['bind']]
wheel=[matrix(a)for a in DATA['wheel']]
names=[b['name']for b in DATA['bones']]
index={name:i for i,name in enumerate(names)}
by_id={b['id']:b['name']for b in DATA['bones']}
assert DATA['commonBindDeviation']<.0001,'Incompatible geometry bind'

bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=31;scene.render.fps=30
scene.unit_settings.system='METRIC';scene.unit_settings.length_unit='METERS'
def collection(name):
    result=bpy.data.collections.new(name);scene.collection.children.link(result);return result
character=collection('01 • HOTW driver')
references=collection('02 • Wheel and gear lever reference')
widgets=collection('03 • Control shapes (hidden)');widgets.hide_render=True
stage=collection('04 • Camera and lighting')
def move(obj,destination):
    for owner in list(obj.users_collection):owner.objects.unlink(obj)
    destination.objects.link(obj);return obj
arm=bpy.data.armatures.new('HOTW shared skeleton + animation controls')
rig=bpy.data.objects.new('HOTW Driver • select controls in Pose Mode',arm);character.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);rig.show_in_front=True;arm.display_type='STICK'
bpy.ops.object.mode_set(mode='EDIT')
edits={}
special={}
for side in ('L','R'):
    special.update({'DRIVER:RIG_Arm_'+side:'DRIVER:RIG_ForeArm_'+side,
        'DRIVER:RIG_ForeArm_'+side:'DRIVER:RIG_HAND_'+side,
        'DRIVER:RIG_Leg_'+side:'DRIVER:RIG_Shin_'+side,
        'DRIVER:RIG_Shin_'+side:'DRIVER:RIG_Hill_'+side})
children={name:[]for name in names}
for bone in DATA['bones']:
    if bone['parent']:children[names[bone['parent']-1]].append(bone['name'])
for i,bone in enumerate(DATA['bones']):
    e=arm.edit_bones.new(bone['name']);e.head=bind[i].translation
    child=special.get(bone['name'])or next(iter(children[bone['name']]),None)
    direction=bind[index[child]].translation-e.head if child else bind[i].to_3x3()@Vector((0,.045,0))
    if direction.length<.005:direction=bind[i].to_3x3()@Vector((0,.035,0))
    e.tail=e.head+direction;e.align_roll(bind[i].to_3x3()@Vector((0,0,1)));e.use_connect=False
    if bone['parent']:e.parent=edits[names[bone['parent']-1]]
    edits[e.name]=e
def control(name,head,rotation=None,length=.08,parent=None):
    e=arm.edit_bones.new(name);e.head=head;e.tail=e.head+Vector((0,length,0))
    if rotation is not None:e.matrix=Matrix.Translation(head)@rotation.to_4x4();e.length=length
    e.use_deform=False;e.parent=parent;return e
root=control('CTRL_Body',Vector((0,.5,-.55)),length=.16)
for b in DATA['bones']:
    if not b['parent']:edits[b['name']].parent=root
for side in ('L','R'):
    for kind,bone in (('Hand','DRIVER:RIG_HAND_'),('Foot','DRIVER:RIG_Hill_')):
        e=edits[bone+side]
        control('CTRL_'+kind+'.'+side,e.head,e.matrix.to_3x3(),parent=root)
    for kind,bone in (('Elbow','DRIVER:RIG_ForeArm_'),('Knee','DRIVER:RIG_Shin_')):
        p=wheel[index[bone+side]].translation
        control('CTRL_'+kind+'.'+side,p,length=.07,parent=root)
bpy.ops.object.mode_set(mode='OBJECT')
rest={name:arm.bones[name].matrix_local.copy()for name in names}
correction={name:bind[i].inverted()@rest[name]for i,name in enumerate(names)}
def desired(pose,name):return pose[index[name]]@correction[name]
def assign_pose(pose):
    for name in names:
        rig.pose.bones[name].matrix=desired(pose,name);bpy.context.view_layer.update()
    bpy.context.view_layer.update()
for pb in rig.pose.bones:
    pb.rotation_mode='XYZ'if pb.name.startswith('DRIVER:HAND_')else'QUATERNION'
assign_pose(wheel)

# Reuse the exact shipped meshes, UVs and original normalized skin weights.
doc=ET.parse(ROOT/'mod/hotw/rigged/fullbody.dae')
ids={node.get('id'):node for node in doc.iter()if node.get('id')}
skins={node.get('source')[1:]:node for node in doc.iter(Q('skin'))}
material_data=json.loads((ROOT/'mod/hotw/fullbody.materials.json').read_text())
materials={}
for name,definition in material_data.items():
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get('Principled BSDF');settings=definition.get('Stages',[{}])[0]
    bsdf.inputs['Base Color'].default_value=settings.get('baseColorFactor',[1,1,1,1])
    bsdf.inputs['Metallic'].default_value=settings.get('metallicFactor',0)
    bsdf.inputs['Roughness'].default_value=settings.get('roughnessFactor',.65)
    bsdf.inputs['Coat Weight'].default_value=settings.get('clearCoatFactor',0)
    if settings.get('baseColorMap'):
        path=ROOT/'mod'/settings['baseColorMap'].lstrip('/')
        image=bpy.data.images.load(str(path),check_existing=True);image.pack()
        tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image
        mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
    materials[name]=mat
mesh_objects=[]
for geometry in doc.iter(Q('geometry')):
    name=geometry.get('id');skin=skins.get(name)
    if skin is None:continue
    mesh=geometry.find(Q('mesh'))
    sources={node.get('id'):node for node in mesh.findall(Q('source'))}
    source_id=mesh.find(Q('vertices')+'/'+Q('input')+'[@semantic="POSITION"]').get('source')[1:]
    raw=list(map(float,sources[source_id].find(Q('float_array')).text.split()))
    vertices=[raw[n:n+3]for n in range(0,len(raw),3)]
    faces=[];uv_loops=[];material=None
    for triangles in mesh.findall(Q('triangles')):
        inputs=triangles.findall(Q('input'));stride=max(int(x.get('offset'))for x in inputs)+1
        vi=int(triangles.find(Q('input')+'[@semantic="VERTEX"]').get('offset'))
        uv_input=triangles.find(Q('input')+'[@semantic="TEXCOORD"]')
        values=list(map(int,triangles.find(Q('p')).text.split()))
        entries=[values[n:n+stride]for n in range(0,len(values),stride)]
        faces.extend([[entries[n+j][vi]for j in range(3)]for n in range(0,len(entries),3)])
        if uv_input is not None:
            uv=list(map(float,sources[uv_input.get('source')[1:]].find(Q('float_array')).text.split()))
            offset=int(uv_input.get('offset'));uv_loops.extend([uv[e[offset]*2:e[offset]*2+2]for e in entries])
        material=triangles.get('material')
    data=bpy.data.meshes.new(name);data.from_pydata(vertices,[],faces);data.update()
    if uv_loops:
        layer=data.uv_layers.new(name='UVMap')
        for loop,value in zip(layer.data,uv_loops):loop.uv=value
    for poly in data.polygons:poly.use_smooth=True
    obj=bpy.data.objects.new(name,data);character.objects.link(obj);obj.parent=rig
    if material in materials:data.materials.append(materials[material])
    skin_sources={node.get('id'):node for node in skin.findall(Q('source'))}
    joint_input=skin.find(Q('joints')+'/'+Q('input')+'[@semantic="JOINT"]')
    joint_names=[by_id[n]for n in skin_sources[joint_input.get('source')[1:]].find(Q('Name_array')).text.split()]
    groups=[obj.vertex_groups.new(name=n)for n in joint_names]
    vw=skin.find(Q('vertex_weights'));inputs=vw.findall(Q('input'))
    stride=max(int(x.get('offset'))for x in inputs)+1
    ji=int(vw.find(Q('input')+'[@semantic="JOINT"]').get('offset'))
    wi_node=vw.find(Q('input')+'[@semantic="WEIGHT"]');wi=int(wi_node.get('offset'))
    weights=list(map(float,skin_sources[wi_node.get('source')[1:]].find(Q('float_array')).text.split()))
    values=list(map(int,vw.find(Q('v')).text.split()));at=0
    for vertex,count in enumerate(map(int,vw.find(Q('vcount')).text.split())):
        for _ in range(count):
            entry=values[at:at+stride];at+=stride
            if weights[entry[wi]]>0:groups[entry[ji]].add([vertex],weights[entry[wi]],'REPLACE')
    modifier=obj.modifiers.new('HOTW original skin weights','ARMATURE');modifier.object=rig
    modifier.use_deform_preserve_volume=False;mesh_objects.append(obj)

def control_matrix(pose,kind,side):
    bone={'Hand':'DRIVER:RIG_HAND_','Foot':'DRIVER:RIG_Hill_','Elbow':'DRIVER:RIG_ForeArm_','Knee':'DRIVER:RIG_Shin_'}[kind]+side
    return desired(pose,bone)if kind in ('Hand','Foot')else Matrix.Translation(pose[index[bone]].translation)
def set_controls(pose):
    rig.pose.bones['CTRL_Body'].matrix=arm.bones['CTRL_Body'].matrix_local
    for side in ('L','R'):
        for kind in ('Hand','Foot','Elbow','Knee'):rig.pose.bones['CTRL_'+kind+'.'+side].matrix=control_matrix(pose,kind,side)
    bpy.context.view_layer.update()
set_controls(wheel)
constraints=[]
for side in ('L','R'):
    for mid,control_name,pole_name in (('DRIVER:RIG_ForeArm_','Hand','Elbow'),('DRIVER:RIG_Shin_','Foot','Knee')):
        pb=rig.pose.bones[mid+side]
        ik=pb.constraints.new('IK');ik.name='IK • '+control_name+' reach';ik.target=rig;ik.subtarget='CTRL_'+control_name+'.'+side
        ik.pole_target=rig;ik.pole_subtarget='CTRL_'+pole_name+'.'+side;ik.chain_count=2;ik.use_stretch=False
        # Match the authored bend plane, avoiding the conventional 90° pole pop.
        expected=wheel[index[mid+side]].translation
        best=(1e9,0)
        for step in range(72):
            angle=-math.pi+step*math.tau/72;ik.pole_angle=angle;bpy.context.view_layer.update()
            error=(pb.matrix.translation-expected).length
            if error<best[0]:best=(error,angle)
        lo,hi=best[1]-math.tau/72,best[1]+math.tau/72
        for _ in range(26):
            a=lo+(hi-lo)/3;b=hi-(hi-lo)/3
            ik.pole_angle=a;bpy.context.view_layer.update();ea=(pb.matrix.translation-expected).length
            ik.pole_angle=b;bpy.context.view_layer.update();eb=(pb.matrix.translation-expected).length
            if ea<eb:hi=b
            else:lo=a
        ik.pole_angle=(lo+hi)/2;constraints.append(ik)
    for bone,kind in (('DRIVER:RIG_HAND_','Hand'),('DRIVER:RIG_Hill_','Foot')):
        pb=rig.pose.bones[bone+side]
        c=pb.constraints.new('COPY_LOCATION');c.name='Exact '+kind.lower()+' target';c.target=rig;c.subtarget='CTRL_'+kind+'.'+side
        c=pb.constraints.new('COPY_ROTATION');c.name=kind+' orientation';c.target=rig;c.subtarget='CTRL_'+kind+'.'+side

# Controls are bones in the same action, so auto-key and hand/finger edits stay
# together. Two endpoint keys only; frames 2–30 are the user's transition.
controlled={part+side for side in ('L','R')for part in ('DRIVER:RIG_Arm_','DRIVER:RIG_ForeArm_','DRIVER:RIG_HAND_','DRIVER:RIG_Leg_','DRIVER:RIG_Shin_','DRIVER:RIG_Hill_')}
rig.animation_data_create();actions={};checks={}
for side in ('R','L'):
    action=bpy.data.actions.new('HOTW • Wheel to lever • '+('RIGHT'if side=='R'else'LEFT'));action.use_fake_user=True
    rig.animation_data.action=action;actions[side]=action
    for frame,pose in ((1,wheel),(31,[matrix(a)for a in DATA['lever'][side]['pose']])):
        scene.frame_set(frame);set_controls(pose)
        for name in names:
            if name not in controlled:
                rig.pose.bones[name].matrix=desired(pose,name);bpy.context.view_layer.update()
        bpy.context.view_layer.update()
        for pb in rig.pose.bones:
            if pb.name in controlled:continue
            for path in ('location','rotation_euler'if pb.rotation_mode=='XYZ'else'rotation_quaternion','scale'):
                pb.keyframe_insert(path,frame=frame,group='IK controls'if pb.name.startswith('CTRL_')else'Finger / body pose')
        rig['shifter_side']=-1. if side=='R'else 1.;rig.keyframe_insert('["shifter_side"]',frame=frame,group='Reference')
        checks[side+str(frame)]={}
        for hand in ('L','R'):
            name='DRIVER:RIG_HAND_'+hand
            checks[side+str(frame)][hand]=(rig.pose.bones[name].matrix.translation-pose[index[name]].translation).length
    # Keep interpolation smooth and bounded; no hidden middle-frame motion.
    for layer in action.layers:
        for strip in layer.strips:
            bag=strip.channelbag(rig.animation_data.action_slot)
            if bag:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:key.interpolation='BEZIER';key.handle_left_type='AUTO_CLAMPED';key.handle_right_type='AUTO_CLAMPED'
scene.timeline_markers.new('STEERING WHEEL • start pose',frame=1)
scene.timeline_markers.new('GEAR LEVER • end pose',frame=31)
rig.animation_data.action=actions['R'];scene.frame_set(1);bpy.context.view_layer.update()

deform=arm.collections.new('Deform skeleton (normally hidden)')
finger_r=arm.collections.new('Fingers • RIGHT (rotate these)');finger_l=arm.collections.new('Fingers • LEFT (rotate these)')
controls=arm.collections.new('IK controls • hands, elbows and feet')
for i,name in enumerate(names):
    bone=arm.bones[name]
    if name.startswith('DRIVER:HAND_'):
        (finger_r if DATA['sides'][i]=='R'else finger_l).assign(bone)
        rig.pose.bones[name].lock_location=(True,True,True);rig.pose.bones[name].lock_scale=(True,True,True)
    else:deform.assign(bone)
for bone in arm.bones:
    if bone.name.startswith('CTRL_'):
        controls.assign(bone);pb=rig.pose.bones[bone.name];pb.lock_scale=(True,True,True)
        bone.color.palette='THEME04'if 'Elbow'not in bone.name and 'Knee'not in bone.name else'THEME03'
        if 'Elbow'in bone.name or'Knee'in bone.name:pb.lock_rotation=(True,True,True);pb.lock_rotation_w=True
deform.is_visible=False;finger_r.is_visible=True;finger_l.is_visible=True

def simple_material(name,color,metallic=0,roughness=.5):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metallic;p.inputs['Roughness'].default_value=roughness;return m
rubber=simple_material('Reference • wheel rubber',(.025,.032,.04))
metal=simple_material('Reference • brushed metal',(.25,.3,.34),.8,.3)
bpy.ops.mesh.primitive_torus_add(major_radius=.19,minor_radius=.014,major_segments=64,minor_segments=12,rotation=(math.pi/2,0,0))
obj=move(bpy.context.object,references);obj.name='Steering wheel • reference only';obj.data.materials.append(rubber)
for angle in (0,math.tau/3,math.tau*2/3):
    direction=Vector((math.cos(angle),0,math.sin(angle)));center=direction*.09
    bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=.008,depth=.17,location=center)
    obj=move(bpy.context.object,references);obj.rotation_euler=direction.to_track_quat('Z','Y').to_euler();obj.data.materials.append(metal)
lever=bpy.data.objects.new('Gear lever • follows active action side',None);references.objects.link(lever);lever.location=(0,.18,-.28)
driver=lever.driver_add('location',0).driver;variable=driver.variables.new();variable.name='side';variable.targets[0].id=rig;variable.targets[0].data_path='["shifter_side"]';driver.expression='.30*side'
bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=.025)
knob=move(bpy.context.object,references);knob.name='Gear knob • palm contact';knob.parent=lever;knob.location=(0,0,0);knob.data.materials.append(rubber)
bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.009,depth=.25)
stem=move(bpy.context.object,references);stem.name='Gear lever stem';stem.parent=lever;stem.location=(0,0,-.125);stem.data.materials.append(metal)

def widget(name,radius):
    vertices=[(math.cos(i*math.tau/32)*radius,math.sin(i*math.tau/32)*radius,0)for i in range(32)]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[(i,(i+1)%32)for i in range(32)],[])
    obj=bpy.data.objects.new(name,mesh);widgets.objects.link(obj);obj.hide_render=True;obj.hide_set(True);return obj
hand_widget=widget('WGT • hand orientation ring',.055);pole_widget=widget('WGT • elbow/knee pole',.025)
for pb in rig.pose.bones:
    if pb.name.startswith('CTRL_'):
        pb.custom_shape=pole_widget if'Elbow'in pb.name or'Knee'in pb.name else hand_widget
        pb.use_custom_shape_bone_size=False

world=bpy.data.worlds.new('HOTW studio');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.13,.16,.2,1);world.node_tree.nodes['Background'].inputs[1].default_value=.5
for name,location,power,size in (('Key',(-2,-2,3),500,3),('Fill',(2,-1,1),260,2),('Rim',(0,2,2),500,2)):
    light=bpy.data.lights.new(name,'AREA');light.energy=power;light.shape='DISK';light.size=size
    obj=bpy.data.objects.new(name,light);stage.objects.link(obj);obj.location=location;obj.rotation_euler=(Vector((0,.3,-.3))-obj.location).to_track_quat('-Z','Y').to_euler()
camera=bpy.data.cameras.new('HOTW camera');cam=bpy.data.objects.new('HOTW camera',camera);stage.objects.link(cam)
cam.location=(-1.25,-1.6,.85);focus=Vector((0,.3,-.3));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();camera.type='ORTHO';camera.ortho_scale=1.9;scene.camera=cam
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.render.resolution_x=1200;scene.render.resolution_y=1200;scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'

guide='''HOTW — TRANSIÇÃO VOLANTE / ALAVANCA

Frame 1: pose no volante. Frame 31: pose na alavanca.
Os frames 2–30 ficam para você criar a transição (30 fps).

G / R nos controles CTRL_Hand.R e CTRL_Hand.L: posição e rotação da mão.
G nos controles CTRL_Elbow.R / .L: direção do cotovelo (pole do IK).
Os controles CTRL_Foot e CTRL_Knee mantêm as pernas em IK.
CTRL_Body move o conjunto; os alvos acompanham o corpo.

Para animar os dedos, abra a coleção de ossos Fingers • RIGHT ou LEFT.
Selecione as falanges e use R; insira keyframes de Rotation.
As mãos usam controles de rotação quaternion; não há trava de Euler no twist.

Há duas Actions: HOTW • Wheel to lever • RIGHT / LEFT.
Escolha a action no Action Editor. A referência da alavanca troca de lado.
O esqueleto de deformação está oculto; ative sua coleção apenas se precisar.
Os controles não deformam a malha. O personagem usa as malhas, UVs e pesos
do mod e todas as texturas estão empacotadas neste arquivo.

A alavanca e o volante são referências genéricas de autoria, não um carro.
As poses de origem foram calculadas pela mesma implementação de IK do mod.
Salve sua animação em uma cópia do .blend; o jogo não é alterado por este arquivo.
'''
bpy.data.texts.new('LEIA-ME • como animar').write(guide)
metadata={'schema':1,'source':'HOTW 0.4.1 beta','runtimeBoneNames':names,'runtimeBind':DATA['bind'],
    'blenderRest':{name:[v for row in rest[name]for v in row]for name in names},'frames':[1,31],'fps':30,
    'note':'Runtime global pose = Blender deform pose @ inverse(bind correction). Bake constraints before exporting.'}
bpy.data.texts.new('HOTW • rig metadata (preserve)').write(json.dumps(metadata,indent=2))
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active;space.shading.type='MATERIAL';space.overlay.show_relationship_lines=False
            space.region_3d.view_location=focus;space.region_3d.view_distance=2.0;space.region_3d.view_rotation=cam.rotation_euler.to_quaternion();space.clip_end=100
        elif area.type=='DOPESHEET_EDITOR':area.spaces.active.mode='ACTION'
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='POSE');bpy.ops.pose.select_all(action='DESELECT')
arm.bones.active=arm.bones['CTRL_Hand.R']
selected=rig.pose.bones['CTRL_Hand.R']
if hasattr(selected,'select'):selected.select=True
elif hasattr(arm.bones['CTRL_Hand.R'],'select'):arm.bones['CTRL_Hand.R'].select=True
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'HOTW_Shift_Transition.blend'))
(OUT/'LEIA-ME.txt').write_text(guide,encoding='utf-8')
(ROOT/'experiments/shift-authoring/build-report.json').write_text(json.dumps({'blender':bpy.app.version_string,'meshes':len(mesh_objects),'actions':[a.name for a in actions.values()],'hands':checks,'file':str(OUT/'HOTW_Shift_Transition.blend')},indent=2))
print('HOTW_AUTHORING_READY',json.dumps(checks))
