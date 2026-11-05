# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Independent passenger pose and 300-frame idle workspace with four IK chains."""
import bpy,json,math,hashlib,sys,argparse
from pathlib import Path
from mathutils import Matrix,Vector
root=Path(__file__).resolve().parents[1]
source=root/'animations/HOTW_Idle/HOTW_Idle_300_Frames.blend'
folder=root/'animations/HOTW_Passengers'
target=folder/'HOTW_Passengers_Pose_and_Idle.blend'
parser=argparse.ArgumentParser();parser.add_argument('--replace-generated');args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else [])
if target.exists():assert args.replace_generated==hashlib.sha256(target.read_bytes()).hexdigest(),'Refusing to overwrite edited passenger animation: '+str(target)
source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
data=json.loads((root/'experiments/passengers/authoring-reference.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
rig=next(o for o in scene.objects if o.type=='ARMATURE')
if rig.mode!='OBJECT':bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='OBJECT')
meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
names=meta['runtimeBoneNames']
reference={bone['name']:i for i,bone in enumerate(data['bones'])}
assert names==[b['name']for b in data['bones'][:len(names)]]
assert all(b['name']in {'DRIVER:RIG_Eye_L','DRIVER:RIG_Eye_R'}for b in data['bones'][len(names):])
matrix=lambda a:Matrix([a[i:i+4]for i in range(0,16,4)])
index={name:i for i,name in enumerate(names)}
correction={name:matrix(meta['runtimeBind'][i]).inverted()@matrix(meta['blenderRest'][name])for i,name in enumerate(names)}
desired={name:matrix(data['pose'][reference[name]])@correction[name]for name in names}
scene.frame_set(1);rig.animation_data_clear()
for action in list(bpy.data.actions):bpy.data.actions.remove(action)
for obj in scene.objects:
    if obj.name.startswith(('Gear lever','Gear knob','Steering wheel','Wheel rim','Wheel spoke','Wheel hub')):
        obj.animation_data_clear();obj.hide_render=True;obj.hide_set(True)
for collection in bpy.data.collections:
    if collection.name.startswith('02 • Wheel and gear lever'):collection.hide_render=True;collection.hide_viewport=True
definitions={}
for file in ('fullbody.materials.json','main.materials.json'):definitions.update(json.loads((root/'mod/hotw'/file).read_text()))
for entry in json.loads((root/'mod/hotw/rigged/fullbody.json').read_text())['meshes']:
    obj=bpy.data.objects.get(entry['name'])
    if not obj:continue
    definition=definitions[entry['material']];stage=definition.get('Stages',[{}])[0]
    mat=bpy.data.materials.get(entry['material'])or bpy.data.materials.new(entry['material']);mat.use_nodes=True
    nodes=mat.node_tree.nodes;nodes.clear();shader=nodes.new('ShaderNodeBsdfPrincipled');output=nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(shader.outputs['BSDF'],output.inputs['Surface'])
    shader.inputs['Roughness'].default_value=stage.get('roughnessFactor',.65);shader.inputs['Metallic'].default_value=stage.get('metallicFactor',0)
    shader.inputs['Base Color'].default_value=stage.get('baseColorFactor',[1,1,1,1])
    color_ref=stage.get('baseColorMap')or stage.get('diffuseMap')
    if color_ref:
        image=bpy.data.images.load(str(root/'mod'/color_ref.lstrip('/')),check_existing=True);image.pack()
        texture=nodes.new('ShaderNodeTexImage');texture.image=image;mat.node_tree.links.new(texture.outputs['Color'],shader.inputs['Base Color'])
    obj.data.materials.clear();obj.data.materials.append(mat)
for pb in rig.pose.bones:
    for c in pb.constraints:c.mute=True
    pb.matrix_basis=Matrix.Identity(4)
    pb.lock_location=(False,False,False);pb.lock_rotation=(False,False,False);pb.lock_scale=(True,True,True)
    pb.rotation_mode='XYZ'
rig.pose.bones['CTRL_Body'].matrix=rig.data.bones['CTRL_Body'].matrix_local
for name in names:
    rig.pose.bones[name].matrix=desired[name];bpy.context.view_layer.update()
for side in ('L','R'):
    for kind,bone in (('Hand','DRIVER:RIG_HAND_'),('Foot','DRIVER:RIG_Hill_')):
        rig.pose.bones['CTRL_'+kind+'.'+side].matrix=desired[bone+side]
    for kind,bone in (('Elbow','DRIVER:RIG_ForeArm_'),('Knee','DRIVER:RIG_Shin_')):
        rig.pose.bones['CTRL_'+kind+'.'+side].matrix=Matrix.Translation(desired[bone+side].translation)
bpy.context.view_layer.update()
for side in ('L','R'):
    for mid in ('DRIVER:RIG_ForeArm_','DRIVER:RIG_Shin_'):
        pb=rig.pose.bones[mid+side]
        ik=next(c for c in pb.constraints if c.type=='IK');ik.mute=False;ik.use_stretch=False
        expected=desired[mid+side].translation;best=(1e9,0)
        for step in range(72):
            ik.pole_angle=-math.pi+step*math.tau/72;bpy.context.view_layer.update()
            error=(pb.matrix.translation-expected).length
            if error<best[0]:best=(error,ik.pole_angle)
        lo,hi=best[1]-math.tau/72,best[1]+math.tau/72
        for _ in range(22):
            a=lo+(hi-lo)/3;b=hi-(hi-lo)/3
            ik.pole_angle=a;bpy.context.view_layer.update();ea=(pb.matrix.translation-expected).length
            ik.pole_angle=b;bpy.context.view_layer.update();eb=(pb.matrix.translation-expected).length
            if ea<eb:hi=b
            else:lo=a
        ik.pole_angle=(lo+hi)/2
    for part in ('DRIVER:RIG_HAND_','DRIVER:RIG_Hill_'):
        for c in rig.pose.bones[part+side].constraints:c.mute=False
bpy.context.view_layer.update()
scene.frame_start=1;scene.frame_end=300;scene.render.fps=30;scene.render.fps_base=1
scene.use_preview_range=True;scene.frame_preview_start=1;scene.frame_preview_end=300
scene.tool_settings.use_keyframe_insert_auto=False
scene.timeline_markers.clear()
scene.timeline_markers.new('POSE / LOOP START',frame=1);scene.timeline_markers.new('LOOP END - match frame 1',frame=300)
action=bpy.data.actions.new('HOTW - Passenger - Pose and Idle (300 frames)');action.use_fake_user=True
rig.animation_data_create();rig.animation_data.action=action
controlled={part+side for side in ('L','R')for part in ('DRIVER:RIG_Arm_','DRIVER:RIG_ForeArm_','DRIVER:RIG_HAND_','DRIVER:RIG_Leg_','DRIVER:RIG_Shin_','DRIVER:RIG_Hill_')}
for frame in (1,300):
    scene.frame_set(frame)
    for pb in rig.pose.bones:
        if pb.name in controlled:continue
        for path in ('location','rotation_euler','scale'):pb.keyframe_insert(path,frame=frame,group='IK controls'if pb.name.startswith('CTRL_')else 'Body and fingers')
for layer in action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for curve in bag.fcurves:
                for k in curve.keyframe_points:k.interpolation='BEZIER';k.handle_left_type='AUTO_CLAMPED';k.handle_right_type='AUTO_CLAMPED'
                cycle=curve.modifiers.new('CYCLES');cycle.mode_before='REPEAT';cycle.mode_after='REPEAT'
for group in rig.data.collections_all:
    if hasattr(group,'is_solo'):group.is_solo=False
    group.is_visible=group.name.startswith(('Fingers','Head & neck','IK controls'))
body_group=rig.data.collections.new('Passenger body - spine and shoulders')
for name in names:
    if any(t in name for t in ('RIG_Center','RIG_Hips','RIG_Cest','RIG_Nek','RIG_Head','RIG_Clave_')):body_group.assign(rig.data.bones[name])
for group in rig.data.collections_all:
    if group.is_visible:
        for bone in group.bones:bone.hide=False;bone.hide_select=False
rig.show_in_front=True
guide='''HOTW — PASSAGEIROS / POSE E IDLE

Arquivo independente. O motorista, sua idle, transição e paddle shifts foram preservados.
O rig e as texturas são do personagem padrão do HOTW, com as texturas empacotadas.

Action: HOTW - Passenger - Pose and Idle (300 frames)
Timeline: frames 1–300, 30 FPS. Início e fim têm a mesma pose provisória.

POSE
Ajuste a pose no frame 1 e atualize os keyframes de Location e Rotation.
Copie as chaves da pose para o frame 300 para manter os extremos iguais.
Depois anime o movimento suave entre os frames 2–299.

CTRL_Hand.R / .L: mover e girar as mãos, livremente; não há volante/alavanca.
CTRL_Elbow.R / .L: posicionar a direção dos cotovelos.
CTRL_Foot.R / .L: mover e girar os pés; não há pedais.
CTRL_Knee.R / .L: direcionar os joelhos.
CTRL_Body: mover o conjunto. A escala permanece travada.
As quatro cadeias IK não esticam os membros.

As duas coleções Fingers permitem mover/rotacionar os dedos.
Head & neck e Passenger body permitem ajustar cabeça, pescoço, tronco e ombros.
Os canais dos ossos que são controlados por IK não precisam ser animados diretamente.

Esta pose usa o mesmo espaço de referência do motorista no jogo.
Preserve os nomes dos ossos e o texto HOTW • rig metadata (preserve).
Salve este .blend quando terminar para importarmos a pose e a idle dos passageiros.
'''
text=bpy.data.texts.get('LEIA-ME • como animar')or bpy.data.texts.new('LEIA-ME • como animar');text.clear();text.write(guide)
meta.update({'purpose':'passenger pose and idle','frames':[1,300],'fps':30,'modelSpace':'driver calibrated reference','sourceBlendHash':source_hash,'poseReferenceHash':hashlib.sha256((root/'experiments/passengers/authoring-reference.json').read_bytes()).hexdigest()})
text=bpy.data.texts['HOTW • rig metadata (preserve)'];text.clear();text.write(json.dumps(meta,indent=2))
scene.frame_set(1);bpy.context.view_layer.update()
head=rig.pose.bones['DRIVER:RIG_Head'].matrix.translation
hips=(rig.pose.bones['DRIVER:RIG_Leg_L'].matrix.translation+rig.pose.bones['DRIVER:RIG_Leg_R'].matrix.translation)*.5
focus=(head+hips)*.5
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_location=rig.matrix_world@focus
            area.spaces.active.region_3d.view_distance=1.9
            area.spaces.active.overlay.show_relationship_lines=False
        elif area.type=='DOPESHEET_EDITOR':area.spaces.active.mode='ACTION'
if bpy.context.object and bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='POSE');bpy.ops.pose.select_all(action='DESELECT');rig.data.bones.active=rig.data.bones['CTRL_Hand.R']
bpy.ops.file.pack_all();folder.mkdir(parents=True,exist_ok=True)
scene.frame_set(1);bpy.context.view_layer.update()
baseline={pb.name:pb.matrix.copy()for pb in rig.pose.bones}
bpy.ops.wm.save_as_mainfile(filepath=str(target))
(folder/'LEIA-ME.txt').write_text(guide,encoding='utf-8')
bpy.ops.wm.open_mainfile(filepath=str(target))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');scene=bpy.context.scene
maximum=0
for frame in (1,75,150,225,300):
    scene.frame_set(frame);bpy.context.view_layer.update()
    for pb in rig.pose.bones:
        maximum=max(maximum,max(abs(pb.matrix[r][c]-baseline[pb.name][r][c])for r in range(4)for c in range(4)))
assert maximum<1e-5,'Saved loop endpoints differ'
assert sum(c.type=='IK'and not c.mute and not c.use_stretch for pb in rig.pose.bones for c in pb.constraints)==4
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
assert hashlib.sha256(source.read_bytes()).hexdigest()==source_hash
scene.frame_set(1)
pose_errors={}
for name in names:
    actual=rig.pose.bones[name].matrix@correction[name].inverted()
    expected=matrix(data['pose'][reference[name]])
    pose_errors[name]={'position':(actual.translation-expected.translation).length,'matrix':max(abs(actual[r][c]-expected[r][c])for r in range(4)for c in range(4))}
for side in ('L','R'):
    for part in ('Leg_','Shin_'):assert pose_errors['DRIVER:RIG_'+part+side]['position']<.003,'Leg IK does not match runtime reference'
    for part in ('Hill_','Foot_'):assert pose_errors['DRIVER:RIG_'+part+side]['position']<.00001,'Foot IK does not match runtime reference'
report={'poseErrors':pose_errors,'file':str(target),'frames':[1,300],'fps':30,'ikChains':4,'loopError':maximum,'sourceUnchanged':True,'blender':bpy.app.version_string}
(folder/'Validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('HOTW_PASSENGER_AUTHORING_READY',json.dumps(report))
