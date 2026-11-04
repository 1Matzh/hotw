# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Enable bone translation/rotation in existing user files without reposing them."""
import bpy,json,hashlib
from pathlib import Path

root=Path(__file__).resolve().parents[1]
paths=[root/'animations/HOTW_Hand_Poses/HOTW_Hand_Poses_Wheel_and_Lever.blend']
reports=[]
def curves(rig):
    result={}
    for action in bpy.data.actions:
        entries=[]
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        entries.append([curve.data_path,curve.array_index,
                          [[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation]for k in curve.keyframe_points]])
        result[action.name]=entries
    return json.dumps(result,sort_keys=True)
def poses(rig,scene,meta):
    result={}
    for key,name in meta['actions'].items():
        rig.animation_data.action=bpy.data.actions[name]
        for frame in sorted({scene.frame_start,(scene.frame_start+scene.frame_end)//2,scene.frame_end}):
            scene.frame_set(frame);bpy.context.view_layer.update()
            evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
            result[key+str(frame)]={n:[v for row in evaluated.pose.bones[n].matrix for v in row]for n in meta['runtimeBoneNames']}
    return result

for path in paths:
    source_hash=hashlib.sha256(path.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(path));scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
    active=rig.animation_data.action.name;frame=scene.frame_current
    before_curves=curves(rig);before=poses(rig,scene,meta)
    for pb in rig.pose.bones:
        pb.lock_location=(False,False,False);pb.lock_rotation=(False,False,False)
        pb.lock_rotation_w=False;pb.lock_rotations_4d=False
    for group in rig.data.collections_all:
        if hasattr(group,'is_solo'):group.is_solo=False
        if group.name.startswith('Fingers'):
            group.name=group.name.replace('(rotate these)','(move / rotate)');group.is_visible=True
    wrists=rig.data.collections.get('Hands • Wrists (move / rotate)')or rig.data.collections.new('Hands • Wrists (move / rotate)')
    wrists.is_visible=True
    editable=meta['fingerBones']['L']+meta['fingerBones']['R']+['DRIVER:RIG_HAND_L','DRIVER:RIG_HAND_R']
    for name in editable:
        bone=rig.data.bones[name];bone.hide=False;bone.hide_select=False
        assert not bone.use_connect,('Connected bone would still block translation',name)
        if name.startswith('DRIVER:RIG_HAND_'):
            wrists.assign(bone);bone.color.palette='THEME04'if name.endswith('_R')else'THEME03'
    checks=0
    for name in meta['actions'].values():
        rig.animation_data.action=bpy.data.actions[name];scene.frame_set(scene.frame_start)
        for bone_name in ('DRIVER:HAND_Index1','DRIVER:HAND_Index4','DRIVER:RIG_HAND_L','DRIVER:RIG_HAND_R'):
            pb=rig.pose.bones[bone_name];original=pb.location.copy();start=pb.matrix.translation.copy()
            pb.location.x+=.012;bpy.context.view_layer.update()
            distance=(pb.matrix.translation-start).length
            assert distance>.009,('Translation blocked',path.name,name,bone_name,distance)
            pb.location=original;bpy.context.view_layer.update();checks+=1
    after=poses(rig,scene,meta)
    error=max(abs(before[k][n][i]-after[k][n][i])for k in before for n in before[k]for i in range(16))
    assert error<.000001,('Unlocking changed a user pose',error)
    assert before_curves==curves(rig),'Unlocking changed keyframes'
    meta['editableTransforms']=['location','rotation']
    meta['editableHandBones']=editable
    text=bpy.data.texts['HOTW • rig metadata (preserve)'];text.clear();text.write(json.dumps(meta,indent=2))
    guide=bpy.data.texts.get('LEIA-ME • como animar')
    text=guide.as_string()
    text=text.replace('O corpo, os braços e os pulsos são referências fixas.', 'O corpo e os braços são referências. Os pulsos também podem ser movidos.')
    text=text.replace('Ajuste as rotações\ndos dedos;', 'Ajuste a posição e a rotação\ndos dedos e das mãos;')
    text=text.replace('Atualize os keyframes de Rotation no frame 1','Atualize os keyframes de Location e Rotation no frame 1')
    text+='''\nMOVIMENTAÇÃO E ROTAÇÃO LIBERADAS\n\nUse G para mover e R para rotacionar os ossos em Pose Mode.\nOs dedos e os pulsos das duas mãos aceitam Location e Rotation.\nA coleção Hands • Wrists (move / rotate) mostra os ossos das mãos/pulsos.\nAo gravar as alterações, inclua Location e Rotation nos keyframes.\nOs demais ossos podem ser acessados pelas coleções do esqueleto.\n'''
    guide.clear();guide.write(text);(path.parent/'LEIA-ME.txt').write_text(text,encoding='utf-8')
    rig.animation_data.action=bpy.data.actions[active];scene.frame_set(frame)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==source_hash,'Source changed while being unlocked'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path));rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    for name in editable:
        pb=rig.pose.bones[name]
        assert not any(pb.lock_location)and not any(pb.lock_rotation)and not rig.data.bones[name].use_connect
    reports.append({'file':str(path),'unlockedHandBones':len(editable),'translationChecks':checks,
      'maxPoseChange':error,'unchangedKeyframes':True,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
folder=root/'experiments/hand-authoring-movement';folder.mkdir(parents=True,exist_ok=True)
(folder/'validation.json').write_text(json.dumps(reports,indent=2))
print('HOTW_HAND_TRANSLATION_ENABLED',json.dumps(reports))
