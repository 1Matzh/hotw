# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Create a separate 300-frame idle workspace without changing shift animation."""
import bpy,json,hashlib,math
from pathlib import Path

root=Path(__file__).resolve().parents[1]
source=root.parent/'Animation/HOTW_Shift_Transition/HOTW_Shift_Transition_Both_Hands.blend'
folder=root.parent/'Animation/HOTW_Idle'
target=folder/'HOTW_Idle_300_Frames.blend'
assert not target.exists(),'Refusing to overwrite an existing idle animation'
source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
folder.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
arm=rig.data
rig.animation_data.action=next(a for a in bpy.data.actions if a.name.endswith('RIGHT'))
scene.frame_set(1);bpy.context.view_layer.update()

def pose_snapshot():
    bpy.context.view_layer.update()
    evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return {p.name:[float(v)for row in p.matrix for v in row]for p in evaluated.pose.bones}

original=pose_snapshot()
rig.animation_data_clear()
for action in list(bpy.data.actions):bpy.data.actions.remove(action)
action=bpy.data.actions.new('HOTW • Idle • 300 frames • LOOP')
action.use_fake_user=True
rig.animation_data_create();rig.animation_data.action=action
scene.frame_start=1;scene.frame_end=300;scene.render.fps=30;scene.render.fps_base=1
scene.use_preview_range=True;scene.frame_preview_start=1;scene.frame_preview_end=300
scene.tool_settings.use_keyframe_insert_auto=False
if hasattr(scene.tool_settings,'use_keyframe_cycle_aware'):scene.tool_settings.use_keyframe_cycle_aware=True

for group in arm.collections_all:
    if hasattr(group,'is_solo'):group.is_solo=False
    group.is_visible=group.name.startswith('Fingers')or group.name.startswith('IK controls')
head_group=arm.collections.new('Head & neck • rotate these')
head_names=('DRIVER:RIG_Nek','DRIVER:RIG_Head')
for name in head_names:
    pb=rig.pose.bones[name];basis=pb.matrix_basis.copy()
    pb.rotation_mode='XYZ';pb.matrix_basis=basis
    pb.lock_location=(True,True,True);pb.lock_scale=(True,True,True)
    bone=arm.bones[name];head_group.assign(bone);bone.color.palette='THEME03'
head_group.is_visible=True
for group in arm.collections_all:
    if group.is_visible:
        for bone in group.bones:bone.hide=False;bone.hide_select=False
rig.show_in_front=True

# The lever belongs to the shifting workspace; keep the wheel reference here.
for obj in scene.objects:
    if obj.name.startswith('Gear lever')or obj.name.startswith('Gear knob'):
        obj.hide_render=True;obj.hide_set(True)

controlled={part+side for side in ('L','R')for part in ('DRIVER:RIG_Arm_','DRIVER:RIG_ForeArm_','DRIVER:RIG_HAND_','DRIVER:RIG_Leg_','DRIVER:RIG_Shin_','DRIVER:RIG_Hill_')}
for frame in (1,300):
    scene.frame_set(frame)
    for pb in rig.pose.bones:
        if pb.name in controlled:continue
        group='Head & neck'if pb.name in head_names else 'Fingers • RIGHT'if any(c.name.startswith('Fingers')and'RIGHT'in c.name for c in pb.bone.collections)else 'Fingers • LEFT'if any(c.name.startswith('Fingers')and'LEFT'in c.name for c in pb.bone.collections)else'IK controls'if pb.name.startswith('CTRL_')else'Body baseline'
        for path in ('location','rotation_euler'if pb.rotation_mode=='XYZ'else'rotation_quaternion','scale'):
            pb.keyframe_insert(path,frame=frame,group=group)
for layer in action.layers:
    for strip in layer.strips:
        bag=strip.channelbag(rig.animation_data.action_slot)
        if bag:
            for curve in bag.fcurves:
                for key in curve.keyframe_points:
                    key.interpolation='BEZIER';key.handle_left_type='AUTO_CLAMPED';key.handle_right_type='AUTO_CLAMPED'
                cycle=curve.modifiers.new('CYCLES');cycle.mode_before='REPEAT';cycle.mode_after='REPEAT'
scene.timeline_markers.clear()
scene.timeline_markers.new('LOOP START • keep this pose',frame=1)
scene.timeline_markers.new('LOOP END • same pose as frame 1',frame=300)

guide='''HOTW — IDLE EM LOOP / 300 FRAMES

Action: HOTW • Idle • 300 frames • LOOP
Intervalo: frames 1–300, a 30 fps.
Frames 1 e 300: mesma pose no volante, já com keyframes.
Anime somente os frames 2–299; mantenha os extremos iguais.
O arquivo começa estático: os movimentos intermediários serão criados por você.

CABEÇA E PESCOÇO
A coleção Head & neck • rotate these está visível.
DRIVER:RIG_Head: cabeça. DRIVER:RIG_Nek: pescoço.
Em Pose Mode, selecione o osso e use R para girar; insira Rotation.
Os dois usam rotações XYZ. A posição e a escala ficam travadas.

DEDOS DAS DUAS MÃOS
Fingers • RIGHT e Fingers • LEFT estão visíveis desde o início.
Selecione as falanges e use R; insira keyframes de Rotation.
Use movimentos pequenos para manter a pegada no volante.

IK
CTRL_Hand.R / .L: posição e orientação das mãos (G / R).
CTRL_Elbow.R / .L: direção dos cotovelos (G).
CTRL_Foot e CTRL_Knee mantêm as pernas em IK.
CTRL_Body move o conjunto.

LOOP
A timeline está limitada a 1–300. Use Space para visualizar em loop.
As curvas já têm Cycles/Repeat. Ao criar seus keyframes, mantenha também
uma transição suave perto do início/fim para não haver uma parada perceptível.
O esqueleto de deformação restante fica oculto; cabeça, pescoço e dedos
estão nas coleções visíveis. As texturas estão empacotadas no .blend.

Este é um arquivo separado. A animação de troca de marcha foi preservada.
Quando terminar, salve o .blend para que a idle possa ser integrada ao jogo.
'''
text=bpy.data.texts.get('LEIA-ME • como animar')or bpy.data.texts.new('LEIA-ME • como animar')
text.clear();text.write(guide)
metadata_text=bpy.data.texts['HOTW • rig metadata (preserve)']
metadata=json.loads(metadata_text.as_string())
metadata.update({'frames':[1,300],'fps':30,'purpose':'looped idle authoring','sourceHash':source_hash})
metadata_text.clear();metadata_text.write(json.dumps(metadata,indent=2))
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='DOPESHEET_EDITOR':area.spaces.active.mode='ACTION'
if bpy.context.object and bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='POSE');bpy.ops.pose.select_all(action='DESELECT')
arm.bones.active=arm.bones['DRIVER:RIG_Head']
pb=rig.pose.bones['DRIVER:RIG_Head']
if hasattr(pb,'select'):pb.select=True
else:arm.bones['DRIVER:RIG_Head'].select=True
scene.frame_set(1);bpy.context.view_layer.update();bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(target))
(folder/'LEIA-ME.txt').write_text(guide,encoding='utf-8')

# Reopen the delivered file and verify the endpoints and all visible controls.
bpy.ops.wm.open_mainfile(filepath=str(target))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');scene=bpy.context.scene;arm=rig.data
assert scene.frame_start==1 and scene.frame_end==300
assert len(bpy.data.actions)==1 and rig.animation_data.action.name=='HOTW • Idle • 300 frames • LOOP'
assert sum(c.type=='IK'for p in rig.pose.bones for c in p.constraints)==4
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
keys=set();curves=0
for layer in rig.animation_data.action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for curve in bag.fcurves:
                keys.update(float(k.co.x)for k in curve.keyframe_points);curves+=1
                assert any(m.type=='CYCLES'for m in curve.modifiers)
assert keys=={1.,300.}
for frame in (1,75,150,225,300):
    scene.frame_set(frame);pose=pose_snapshot()
    assert max(abs(pose[name][n]-values[n])for name,values in original.items()for n in range(16))<.00001,'Starting pose changed'
    assert all(math.isfinite(v)for values in pose.values()for v in values)
counts={side:len(next(c for c in arm.collections_all if c.name.startswith('Fingers')and side in c.name).bones)for side in ('RIGHT','LEFT')}
assert counts=={'RIGHT':15,'LEFT':15}
for group in arm.collections_all:
    if group.name.startswith(('Fingers','Head & neck','IK controls')):
        assert group.is_visible and all(not b.hide and not b.hide_select for b in group.bones)
assert hashlib.sha256(source.read_bytes()).hexdigest()==source_hash
report={'file':str(target),'frames':[1,300],'fps':30,'visibleFingers':counts,'headBones':list(head_names),'ikConstraints':4,'curves':curves,'keyframes':sorted(keys),'sourceUnchanged':True,'blender':bpy.app.version_string}
(folder/'Validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('HOTW_IDLE_READY',json.dumps(report))
