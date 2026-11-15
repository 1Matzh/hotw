# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Blender background: create the NEW horn workspace; never overwrite a blend."""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'animations/HOTW_Horn'
TARGET = FOLDER / 'HOTW_Horn_Right_Hand.blend'
DATA = json.loads((ROOT / 'experiments/horn-authoring/poses.json').read_text(encoding='utf-8'))
SOURCE = ROOT / DATA['sourceBlend']


def matrix(a):
    return Matrix([a[i:i + 4] for i in range(0, 16, 4)])


def flat(value):
    return [v for row in value for v in row]


def main():
    assert not TARGET.exists(), 'Refusing to overwrite user horn animation: ' + str(TARGET)
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == DATA['sourceBlendHash']
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    rig = next(o for o in scene.objects if o.type == 'ARMATURE')
    if rig.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    meta = json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
    names = meta['runtimeBoneNames']
    data_names = [b['name'] for b in DATA['bones']]
    assert set(names) <= set(data_names), (set(names) - set(data_names), set(data_names) - set(names))
    data_index = {n: i for i, n in enumerate(data_names)}
    correction = {n: matrix(meta['runtimeBind'][i]).inverted() @ matrix(meta['blenderRest'][n])
                  for i, n in enumerate(names)}
    base = {n: matrix(DATA['base'][data_index[n]]) @ correction[n] for n in names}
    press = {n: matrix(DATA['press'][data_index[n]]) @ correction[n] for n in names}
    scene.frame_set(1)
    rig.animation_data_clear()
    for action in list(bpy.data.actions):
        bpy.data.actions.remove(action)
    for pb in rig.pose.bones:
        for c in pb.constraints:
            c.mute = True
        pb.rotation_mode = 'XYZ' if pb.name.startswith('DRIVER:HAND_') else 'QUATERNION'
        pb.ik_stretch = 0
    for obj in scene.objects:
        if obj.name.startswith(('Gear lever', 'Gear knob')):
            obj.animation_data_clear()
            obj.hide_render = True
            obj.hide_set(True)
    for n in names:
        rig.pose.bones[n].matrix = base[n]
        bpy.context.view_layer.update()
    for side in ('R', 'L'):
        for kind, prefix in (('Hand', 'DRIVER:RIG_HAND_'), ('Elbow', 'DRIVER:RIG_ForeArm_'),
                             ('Foot', 'DRIVER:RIG_Hill_'), ('Knee', 'DRIVER:RIG_Shin_')):
            pb = rig.pose.bones['CTRL_' + kind + '.' + side]
            pb.matrix = base[prefix + side] if kind in ('Hand', 'Foot') else Matrix.Translation(base[prefix + side].translation)
            bpy.context.view_layer.update()
    forearm = rig.pose.bones['DRIVER:RIG_ForeArm_R']
    ik = next(c for c in forearm.constraints if c.type == 'IK')
    ik.mute = False
    ik.use_stretch = False
    ik.chain_count = 2
    ik.influence = 1
    for c in rig.pose.bones['DRIVER:RIG_HAND_R'].constraints:
        if c.type in ('COPY_LOCATION', 'COPY_ROTATION'):
            c.mute = False
            c.influence = 1
    # Calibrate the pole angle to the exact shipping steering bend plane.
    expected = base['DRIVER:RIG_ForeArm_R'].translation
    def error(angle):
        ik.pole_angle = angle
        bpy.context.view_layer.update()
        return (forearm.matrix.translation - expected).length
    best = min((-math.pi + i * math.tau / 144 for i in range(144)), key=error)
    lo, hi = best - math.tau / 144, best + math.tau / 144
    for _ in range(32):
        a, b = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        if error(a) < error(b):
            hi = b
        else:
            lo = a
    ik.pole_angle = (lo + hi) / 2
    bpy.context.view_layer.update()
    action = bpy.data.actions.new('HOTW - Horn - RIGHT - Reach Hold Return')
    action.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = action
    scene.frame_start, scene.frame_end = 1, 31
    scene.render.fps, scene.render.fps_base = 30, 1
    scene.use_preview_range = True
    scene.frame_preview_start, scene.frame_preview_end = 1, 31
    scene.tool_settings.use_keyframe_insert_auto = False
    hand_name, elbow_name, helper_name = 'DRIVER:RIG_HAND_R', 'DRIVER:RIG_ForeArm_R', 'DRIVER:RIG_ForeArm_END_R'
    hand = rig.pose.bones['CTRL_Hand.R']
    elbow = rig.pose.bones['CTRL_Elbow.R']
    fingers = DATA['fingerBones']
    # Sparse, editable keys: withdraw, open, approach, press; separate return.
    beats = [(1, 0, 0), (5, .10, .035), (11, .80, .025), (16, 1, 0),
             (21, .85, .045), (27, .10, .035), (31, 0, 0)]
    parents = {b['name']: data_names[b['parent'] - 1] if b['parent'] else None for b in DATA['bones']}
    previous = {}
    for frame, weight, clearance in beats:
        scene.frame_set(frame)
        target = base[hand_name].lerp(press[hand_name], weight)
        target.translation.y += clearance
        hand.matrix = target
        elbow.matrix = Matrix.Translation(base[elbow_name].translation.lerp(press[elbow_name].translation, weight))
        bpy.context.view_layer.update()
        # Rigid forearm skin helper: keep the anatomical bind local constant.
        # The shipping wheel's helper has a baked twist; inheriting that twist
        # while moving the wrist produces a kink in the glove.
        rig.pose.bones[helper_name].matrix_basis = Matrix.Identity(4)
        for n in fingers:
            parent = parents[n]
            first = base[parent].inverted() @ base[n]
            last = press[parent].inverted() @ press[n]
            local = first.lerp(last, weight)
            rest = rig.data.bones[parent].matrix_local.inverted() @ rig.data.bones[n].matrix_local
            pb = rig.pose.bones[n]
            pb.matrix_basis = rest.inverted() @ local
            if pb.rotation_mode == 'XYZ':
                pb.rotation_euler = pb.matrix_basis.to_euler('XYZ', previous.get(n)) if n in previous else pb.matrix_basis.to_euler('XYZ')
                previous[n] = pb.rotation_euler.copy()
            bpy.context.view_layer.update()
        # Full static reference keys keep the left hand/body completely steady.
        for pb in rig.pose.bones:
            if pb.name in ('DRIVER:RIG_Arm_R', elbow_name, hand_name):
                continue
            group = 'RIGHT hand + elbow IK' if pb.name in (hand.name, elbow.name) else 'RIGHT fingers' if pb.name in fingers else 'Reference pose'
            for path in ('location', 'rotation_euler' if pb.rotation_mode == 'XYZ' else 'rotation_quaternion', 'scale'):
                pb.keyframe_insert(path, frame=frame, group=group)
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = 'BEZIER'
                        key.handle_left_type = key.handle_right_type = 'AUTO_CLAMPED'
    editable = ['CTRL_Hand.R', 'CTRL_Elbow.R'] + fingers
    for group in rig.data.collections_all:
        if hasattr(group, 'is_solo'):
            group.is_solo = False
        group.is_visible = group.name.startswith(('Fingers', 'IK controls'))
    for n in editable:
        pb, bone = rig.pose.bones[n], rig.data.bones[n]
        pb.lock_location = pb.lock_rotation = (False, False, False)
        pb.lock_rotation_w = pb.lock_rotations_4d = False
        pb.lock_scale = (True, True, True)
        bone.hide = bone.hide_select = False
        assert not bone.use_connect
    scene.timeline_markers.clear()
    for frame, label in ((1, 'VOLANTE - inicio'), (5, 'SOLTAR aro / abrir dedos'),
                         (16, 'BUZINA - segurar no jogo'), (21, 'SOLTAR buzina'), (31, 'VOLANTE - retorno exato')):
        scene.timeline_markers.new(label, frame=frame)
    meta['sourceAuthoringActions'] = meta.get('actions')
    meta.update({'purpose': 'horn right hand reach hold return', 'actions': {'R': action.name},
                 'frames': [1, 31], 'fps': 30, 'holdFrame': 16, 'holdPhase': .5, 'side': 'R',
                 'referencePose': [DATA['base'][data_index[n]] for n in names], 'referenceWheel': DATA['referenceWheel'],
                 'gripOffset': DATA['gripOffset'], 'contact': DATA['contact'],
                 'sourceBlend': DATA['sourceBlend'], 'sourceBlendHash': DATA['sourceBlendHash'],
                 'originalBlendHashes': DATA['originalBlendHashes'], 'fingerBones': {'R': fingers},
                 'editableTransforms': ['location', 'rotation'], 'editableControls': editable,
                 'helperMode': 'constant forearm-local bind',
                 'reachDuration': .24, 'returnDuration': .28})
    text = bpy.data.texts['HOTW • rig metadata (preserve)']
    text.clear()
    text.write(json.dumps(meta, indent=2))
    guide = '''HOTW — BUZINA / MÃO DIREITA

Action: HOTW - Horn - RIGHT - Reach Hold Return (30 fps, frames 1–31).
1: pegada neutra no volante. 2–16: soltar o aro, abrir a mão e pressionar
o centro. 16: contato/hold; o jogo congela esta pose enquanto a buzina
estiver pressionada. 17–31: retorno separado. 31 deve ser idêntico ao 1.
A primeira versão já contém um gesto utilizável. A mão fica aberta,
com leve inclinação para alcançar o centro sem esticar o braço padrão.

Pose Mode: CTRL_Hand.R → G / R para posição/orientação da mão.
CTRL_Elbow.R → G para orientar o cotovelo; G / R estão desbloqueados.
A rotação do pole não muda o IK; sua posição define o plano do braço.
Fingers • RIGHT: 15 falanges, incluindo polegar; G / R desbloqueados.
Grave Location e Rotation (I) após editar. Scale fica travado.
O IK do braço direito está ativo, com chain_count=2 e sem stretch.
A mão esquerda, corpo e pernas preservam a pose neutra de referência.
O helper ForeArm_END acompanha o antebraço para preservar a luva.

Rig, pesos, materiais, texturas empacotadas e volante são da mesma cena
HOTW_Shift_Transition_Both_Hands.blend. Volante genérico: origem (0,0,0),
plano XZ, eixo Y. O ponto de semente da buzina é (0,-0.025,0) metros;
contact no JSON é calculado da palma no frame 16, com gripOffset do runtime.
Não apague/renomeie os ossos, a Action ou o texto de metadados do rig.
Preserve “HOTW • rig metadata (preserve)” e os frames de referência.

Exportação (Blender background):
  blender.exe --background --python-exit-code 1 --python Source/tools/export_horn_animation.py
Validação (somente leitura do .blend):
  blender.exe --background --python-exit-code 1 --python Source/tests/validate_horn_authoring_blend.py
Preparação inicial: Python 3.12 com numpy e Source/tools/vendor/lupa:
  python Source/tools/prepare_horn_authoring.py
  blender.exe --background --python-exit-code 1 --python Source/tools/create_horn_authoring_blend.py
O criador recusa sobrescrever o .blend existente. Após editar e salvar,
execute exportação e validação; não recrie o arquivo do usuário.

Runtime: schema 1, 61 amostras a 60 fps, 1 segundo de autoria, side R,
holdPhase=0.5 (amostra 31 / frame 16), referenceWheel identidade.
As metades possuem curvas próprias. Durações de reprodução padrão:
ida 0.24 s e volta 0.28 s, ajustáveis no runtime. O início é adaptado
à mão calibrada e o contato ao centro do volante atual.
hand/elbow/forearm: matrizes globais no espaço do armature, row-major.
forearmEnd: matriz local relativa ao forearm; fingers: locais ao pai.
Cada track contém 61×16 floats; referencePose guarda todas as poses
globais por nome. Não são matrizes do objeto Blender nem eixos de seus ossos.
Nenhum .blend anterior é salvo pelos scripts; hashes ficam no relatório.
'''
    text = bpy.data.texts.get('LEIA-ME • como animar') or bpy.data.texts.new('LEIA-ME • como animar')
    text.clear()
    text.write(guide)
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / 'LEIA-ME.txt').write_text(guide, encoding='utf-8')
    scene.frame_set(1)
    rig.show_in_front = True
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'DOPESHEET_EDITOR':
                area.spaces.active.mode = 'ACTION'
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.overlay.show_relationship_lines = False
                space.shading.type = 'MATERIAL'
                space.region_3d.view_location = (0, .07, -.07)
                space.region_3d.view_distance = .9
                space.region_3d.view_rotation = Vector((-.3, -1, .55)).to_track_quat('Z', 'Y')
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.select_all(action='DESELECT')
    bone = rig.data.bones['CTRL_Hand.R']
    rig.data.bones.active = bone
    if hasattr(rig.pose.bones[bone.name], 'select'):
        rig.pose.bones[bone.name].select = True
    else:
        bone.select = True
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(TARGET), compress=True)
    for relative, expected in DATA['originalBlendHashes'].items():
        assert hashlib.sha256((ROOT.parent / relative).read_bytes()).hexdigest() == expected
    print('HOTW_HORN_CREATED', str(TARGET))


if __name__ == '__main__':
    main()
