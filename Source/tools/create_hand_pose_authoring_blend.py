# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Three editable one-frame hand poses on the exact shipping default rig."""
import bpy, json, hashlib
from pathlib import Path
from mathutils import Matrix, Vector

root=Path(__file__).resolve().parents[1]
source=root/'animations/HOTW_Shift_Transition/HOTW_Shift_Transition_Both_Hands.blend'
folder=root/'animations/HOTW_Hand_Poses'
target=folder/'HOTW_Hand_Poses_Wheel_and_Lever.blend'
assert not target.exists(), 'Refusing to overwrite user poses: '+str(target)
source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
data=json.loads((root/'experiments/hand-pose-authoring/reference-poses.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
if rig.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
names=meta['runtimeBoneNames'];assert names==[b['name']for b in data['bones']]
matrix=lambda a:Matrix([a[i:i+4]for i in range(0,16,4)])
correction={name:matrix(meta['runtimeBind'][i]).inverted()@matrix(meta['blenderRest'][name])for i,name in enumerate(names)}
scene.frame_set(1);rig.animation_data_clear()
for action in list(bpy.data.actions):bpy.data.actions.remove(action)
for pb in rig.pose.bones:
    for constraint in pb.constraints:constraint.mute=True
    pb.rotation_mode='XYZ'if pb.name.startswith('DRIVER:HAND_')else'QUATERNION'
finger_names={side:[name for i,name in enumerate(names)if name.startswith('DRIVER:HAND_')and data['sides'][i]==side]for side in ('R','L')}
assert all(len(v)==15 for v in finger_names.values())
for group in rig.data.collections_all:
    if hasattr(group,'is_solo'):group.is_solo=False
    group.is_visible=group.name.startswith('Fingers')
for side in ('R','L'):
    for name in finger_names[side]:
        bone=rig.data.bones[name];bone.hide=False;bone.hide_select=False
        bone.color.palette='THEME04'if side=='R'else'THEME03'
        pb=rig.pose.bones[name];pb.custom_shape=None;pb.lock_location=(False,False,False)
        pb.lock_scale=(True,True,True);pb.lock_rotation=(False,False,False)
rig.show_in_front=True;rig.data.display_type='STICK'
wrists=rig.data.collections.new('Hands • Wrists (move / rotate)')
for side in ('L','R'):
    name='DRIVER:RIG_HAND_'+side;bone=rig.data.bones[name]
    wrists.assign(bone);bone.hide=False;bone.hide_select=False
    pb=rig.pose.bones[name];pb.lock_location=(False,False,False);pb.lock_rotation=(False,False,False)
    pb.lock_rotation_w=False;pb.lock_rotations_4d=False

# Every Action keys the full reference pose, so switching between the wheel
# and either lever cannot retain the other Action's elbow/wrist transforms.
actions={}
for key,label in (('wheel','HOTW - Hand pose - WHEEL - BOTH HANDS'),
                  ('lever_R','HOTW - Hand pose - LEVER - RIGHT'),
                  ('lever_L','HOTW - Hand pose - LEVER - LEFT')):
    action=bpy.data.actions.new(label);action.use_fake_user=True
    rig.animation_data_create();rig.animation_data.action=action;actions[key]=action.name
    scene.frame_set(1)
    for i,name in enumerate(names):
        pb=rig.pose.bones[name];pb.matrix=matrix(data['poses'][key][i])@correction[name]
        bpy.context.view_layer.update()
        group='Fingers - RIGHT'if name in finger_names['R']else'Fingers - LEFT'if name in finger_names['L']else'Reference skeleton'
        for path in ('location','rotation_euler'if pb.rotation_mode=='XYZ'else'rotation_quaternion','scale'):
            pb.keyframe_insert(path,frame=1,group=group)
    rig['pose_reference']=0. if key=='wheel'else 1.
    rig['shifter_side']=1. if key=='lever_L'else -1.
    rig.keyframe_insert('["pose_reference"]',frame=1,group='References')
    rig.keyframe_insert('["shifter_side"]',frame=1,group='References')

# The existing lever reference follows the selected hand automatically.
for obj in scene.objects:
    if obj.name.startswith(('Gear lever','Gear knob')):
        obj.hide_set(False)
        for field in ('hide_viewport','hide_render'):
            setattr(obj,field,False)
            driver=obj.driver_add(field).driver;driver.type='SCRIPTED'
            variable=driver.variables.new();variable.name='reference'
            variable.targets[0].id=rig;variable.targets[0].data_path='["pose_reference"]'
            driver.expression='reference < 0.5'

scene.frame_start=1;scene.frame_end=1;scene.render.fps=30;scene.render.fps_base=1
scene.use_preview_range=False;scene.tool_settings.use_keyframe_insert_auto=False
scene.timeline_markers.clear();scene.timeline_markers.new('POSE - frame 1',frame=1)
meta.update({'purpose':'alternative wheel and lever finger poses','frames':[1,1],'fps':30,'actions':actions,
             'fingerBones':finger_names,'referencePoses':data['poses'],'sourceBlendHash':source_hash,
             'poseIds':{'wheel':'closed','lever_R':'column','lever_L':'column'},
             'exportNote':'Export hand/finger local position and rotation corrections; preserve the arm/body references.'})
text=bpy.data.texts['HOTW • rig metadata (preserve)'];text.clear();text.write(json.dumps(meta,indent=2))
guide='''HOTW — POSES ALTERNATIVAS DAS MÃOS

Três Actions, todas no frame 1:
  HOTW - Hand pose - WHEEL - BOTH HANDS
  HOTW - Hand pose - LEVER - RIGHT
  HOTW - Hand pose - LEVER - LEFT

As Actions começam nas poses atuais do mod. Crie a pegada alternativa nelas:
dedos mais fechados no volante; pegada para alavanca na coluna nas outras.
No volante, ajuste as duas mãos na mesma Action. Na alavanca, ajuste a mão
indicada no nome da Action. Atualize os keyframes de Location e Rotation no frame 1
antes de trocar de Action e salve o .blend ao terminar.

Todos os 15 ossos de dedos por mão estão visíveis e selecionáveis.
Use as coleções Fingers • RIGHT / LEFT; o restante do rig é referência.
São poses estáticas: não é necessário criar uma animação ou novos frames.
As referências de braço e corpo vêm do rig atual do jogo; a pose da
alavanca já inclui o último frame da transição criada anteriormente.

As novas poses serão opções adicionais. A pose atual continuará disponível.
A escolha do volante ficará salva por volante. A escolha da alavanca ficará
salva por alavanca e por mão, junto aos ajustes existentes em hands.json.
A posição e o ângulo do pulso continuarão sendo ajustados pelo jogo.

As texturas estão empacotadas. Preserve o texto de metadados do rig para a
exportação. Este arquivo é separado da idle, transição e paddle shift.
'''
text=bpy.data.texts.get('LEIA-ME • como animar');text.clear();text.write(guide)
folder.mkdir(parents=True,exist_ok=True);(folder/'LEIA-ME.txt').write_text(guide,encoding='utf-8')
rig.animation_data.action=bpy.data.actions[actions['wheel']];scene.frame_set(1)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='DOPESHEET_EDITOR':area.spaces.active.mode='ACTION'
        if area.type=='VIEW_3D':
            space=area.spaces.active;space.overlay.show_relationship_lines=False;space.shading.type='MATERIAL'
            space.region_3d.view_location=(0,.08,-.08);space.region_3d.view_distance=1.15
            space.region_3d.view_rotation=Vector((.25,-1,.45)).to_track_quat('Z','Y')
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='POSE');bpy.ops.pose.select_all(action='DESELECT')
bone=rig.data.bones['DRIVER:HAND_Index4'];rig.data.bones.active=bone
if hasattr(rig.pose.bones[bone.name],'select'):rig.pose.bones[bone.name].select=True
else:bone.select=True
bpy.context.view_layer.update();bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
assert hashlib.sha256(source.read_bytes()).hexdigest()==source_hash
print('HOTW_HAND_POSES_CREATED',str(target))
