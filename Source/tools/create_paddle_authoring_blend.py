# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Create an isolated finger-animation workspace from the existing HOTW rig."""
import bpy, json, hashlib, math
from pathlib import Path
from mathutils import Matrix, Vector

root = Path(__file__).resolve().parents[1]
source = root/'animations/HOTW_Shift_Transition/HOTW_Shift_Transition_Both_Hands.blend'
folder = root/'animations/HOTW_Paddle_Shift'
target = folder/'HOTW_Paddle_Shift_Both_Hands.blend'
assert not target.exists(), 'Refusing to overwrite user animation: '+str(target)
source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
data = json.loads((root/'experiments/paddle-authoring/poses.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
rig = next(o for o in scene.objects if o.type=='ARMATURE')
if rig.mode!='OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
metadata = json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
names = metadata['runtimeBoneNames']
assert names == [b['name'] for b in data['bones']]
matrix = lambda a: Matrix([a[i:i+4] for i in range(0,16,4)])
correction = {name:matrix(metadata['runtimeBind'][i]).inverted()@matrix(metadata['blenderRest'][name]) for i,name in enumerate(names)}
index = {name:i for i,name in enumerate(names)}
parents = {b['name']:names[b['parent']-1] if b['parent'] else None for b in data['bones']}

scene.frame_set(1);bpy.context.view_layer.update()
rig.animation_data_clear()
# Remove inherited actions and lever drivers only in the new in-memory file.
for action in list(bpy.data.actions): bpy.data.actions.remove(action)
for obj in scene.objects:
    if obj.name.startswith(('Gear lever','Gear knob')):
        obj.animation_data_clear();obj.hide_render=True;obj.hide_set(True)
for pb in rig.pose.bones:
    for constraint in pb.constraints: constraint.mute=True

# Static driver/wrist baseline matches the game. Paddle edits are all local
# finger rotations, so they remain additive over the player's steering grip.
for name in names:
    rig.pose.bones[name].matrix=matrix(data['base'][index[name]])@correction[name]
    bpy.context.view_layer.update()
baseline={pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones}
scene.frame_start=1;scene.frame_end=31;scene.render.fps=30;scene.render.fps_base=1
scene.use_preview_range=True;scene.frame_preview_start=1;scene.frame_preview_end=31
scene.tool_settings.use_keyframe_insert_auto=False
actions={}
finger_names={side:[name for i,name in enumerate(names) if name.startswith('DRIVER:HAND_') and data['sides'][i]==side] for side in ('R','L')}
assert all(len(v)==15 for v in finger_names.values())
for side,label in (('R','RIGHT - UPSHIFT'),('L','LEFT - DOWNSHIFT')):
    action=bpy.data.actions.new('HOTW - Paddle - '+label);action.use_fake_user=True
    rig.animation_data_create();rig.animation_data.action=action;actions[side]=action.name
    previous={}
    for frame,values in enumerate(data['clips'][side],1):
        scene.frame_set(frame)
        # Key both hands so switching Actions always restores the other hand.
        for hand in ('R','L'):
            for name in finger_names[hand]:
                pb=rig.pose.bones[name]
                pb.rotation_mode='XYZ'
                runtime=matrix(values[index[name]])@correction[name]
                parent=parents[name]
                parent_runtime=matrix(values[index[parent]])@correction[parent]
                local=parent_runtime.inverted()@runtime
                local_rest=rig.data.bones[parent].matrix_local.inverted()@rig.data.bones[name].matrix_local
                pb.matrix_basis=local_rest.inverted()@local
                # Preserve an unwrapped Euler path across 180-degree boundaries.
                if frame>1: pb.rotation_euler=pb.matrix_basis.to_euler('XYZ',previous[name])
                previous[name]=pb.rotation_euler.copy()
                pb.keyframe_insert('rotation_euler',frame=frame,group='Fingers - '+('RIGHT' if hand=='R' else 'LEFT'))
                # Imported paddles contain rotations only; retain bind lengths.
                pb.location=baseline[name].translation
                pb.scale=baseline[name].to_scale()
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points: key.interpolation='LINEAR'

for group in rig.data.collections_all:
    if hasattr(group,'is_solo'): group.is_solo=False
    group.is_visible=group.name.startswith('Fingers')
for side in ('R','L'):
    for name in finger_names[side]:
        bone=rig.data.bones[name];bone.hide=False;bone.hide_select=False
        bone.color.palette='THEME04' if side=='R' else 'THEME03'
        pb=rig.pose.bones[name];pb.lock_location=(True,True,True);pb.lock_scale=(True,True,True)
        pb.lock_rotation=(False,False,False);pb.custom_shape=None
rig.show_in_front=True;rig.data.display_type='STICK'

# Generic paddles behind the reference wheel; only visual guides, not targets.
reference=next(c for c in scene.collection.children if c.name.startswith('02'))
mat=bpy.data.materials.new('Paddle reference - dark metal');mat.diffuse_color=(.08,.09,.11,1)
mat.use_nodes=True;bsdf=mat.node_tree.nodes.get('Principled BSDF')
bsdf.inputs['Base Color'].default_value=(.08,.09,.11,1);bsdf.inputs['Metallic'].default_value=.7;bsdf.inputs['Roughness'].default_value=.4
for side in ('R','L'):
    sign=-1 if side=='R' else 1
    bpy.ops.mesh.primitive_cube_add(size=1,location=(.145*sign,.045,.015))
    obj=bpy.context.object;obj.name='Reference paddle - '+side;obj.dimensions=(.048,.009,.12)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    for c in list(obj.users_collection): c.objects.unlink(obj)
    reference.objects.link(obj);obj.data.materials.append(mat)
    bevel=obj.modifiers.new('Rounded reference paddle','BEVEL');bevel.width=.009;bevel.segments=3

scene.timeline_markers.clear()
scene.timeline_markers.new('START - steering grip',frame=1)
scene.timeline_markers.new('PADDLE - pull',frame=16)
scene.timeline_markers.new('END - steering grip',frame=31)
metadata.update({'purpose':'paddle shift finger authoring','frames':[1,31],'fps':30,
                 'runtimeDuration':.24,'includesRuntimeEnvelope':True,'actions':actions,
                 'paddleSourceHash':data['sourceHash'],'referencePose':data['base'],
                 'fingerBones':finger_names,'sourceBlendHash':source_hash})
text=bpy.data.texts['HOTW • rig metadata (preserve)'];text.clear();text.write(json.dumps(metadata,indent=2))
guide='''HOTW — PADDLE SHIFT / DUAS MÃOS

Actions:
  HOTW - Paddle - RIGHT - UPSHIFT: mão direita, sobe marcha.
  HOTW - Paddle - LEFT - DOWNSHIFT: mão esquerda, reduz marcha.

Os frames 1–31 já contêm a animação atual do jogo, com o retorno ao volante.
A prévia foi desacelerada para 1 segundo para facilitar o trabalho; no jogo
a duração atual é 0,24 segundo. Podemos ajustar a duração na integração.
Mantenha os frames 1 e 31 como a pegada inicial no volante.

As coleções Fingers • RIGHT / LEFT estão visíveis e selecionáveis.
Todos os 15 ossos dos dedos de cada mão estão disponíveis, incluindo polegar
e as três falanges de cada dedo. Há chaves de rotação nas duas mãos em cada
Action, para alternar sem deixar resíduos da outra animação.

O corpo, braços e pulsos ficam na pose de referência. Os constraints de IK
herdados estão silenciados neste arquivo: a animação de paddle altera os
dedos e será aplicada sobre o volante/IK do jogo. Os paddles são genéricos.
As texturas estão empacotadas. Preserve o texto de metadados do rig.
Salve este .blend quando terminar; suas duas Actions serão reimportadas.
'''
text=bpy.data.texts.get('LEIA-ME • como animar');text.clear();text.write(guide)
folder.mkdir(parents=True,exist_ok=True)
(folder/'LEIA-ME.txt').write_text(guide,encoding='utf-8')
rig.animation_data.action=bpy.data.actions[actions['R']];scene.frame_set(1)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='DOPESHEET_EDITOR': area.spaces.active.mode='ACTION'
        if area.type=='VIEW_3D':
            space=area.spaces.active;space.overlay.show_relationship_lines=False;space.shading.type='MATERIAL'
            space.region_3d.view_location=(0,.025,-.04);space.region_3d.view_distance=.85
            space.region_3d.view_rotation=Vector((.25,-1,.45)).to_track_quat('Z','Y')
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='POSE');bpy.ops.pose.select_all(action='DESELECT')
bone=rig.data.bones['DRIVER:HAND_Index4'];rig.data.bones.active=bone
if hasattr(rig.pose.bones[bone.name],'select'): rig.pose.bones[bone.name].select=True
else: bone.select=True
bpy.context.view_layer.update();bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
assert hashlib.sha256(source.read_bytes()).hexdigest()==source_hash, 'Original authoring file changed'
print('HOTW_PADDLE_CREATED',str(target))
