# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Rename authoring bones/groups while preserving the evaluated character."""
from pathlib import Path
import bpy,json,hashlib,numpy as np
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver';WORK=ROOT/'temp/release-1.0'
path=ASSET/'substance-painter/HOTW_Driver_SharedRig.blend';mapping=json.loads((WORK/'authoring-names.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];scene=bpy.context.scene
scene.frame_set(50);bpy.context.view_layer.update()
before=np.array([v.co[:]for v in obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices])
for old,new in mapping.items():
    if old in rig.data.bones:rig.data.bones[old].name=new
    if old in obj.vertex_groups:obj.vertex_groups[old].name=new
for action in bpy.data.actions:
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for old,new in mapping.items():curve.data_path=curve.data_path.replace('pose.bones["'+old+'"]','pose.bones["'+new+'"]')
scene.frame_set(49);scene.frame_set(50);bpy.context.view_layer.update()
after=np.array([v.co[:]for v in obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices])
error=float(np.max(np.linalg.norm(after-before,axis=1)));assert error<1e-7,error
assert all(b.name.startswith('HOTW_')for b in rig.data.bones)
for block in (obj,rig,rig.data,obj.data):
    for key in list(block.keys()):
        if any(word in key.lower()for word in('playermod','mixamo')):del block[key]
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
active_path=ASSET/'active-review.json';active=json.loads(active_path.read_text());active['sha256']=hashlib.sha256(path.read_bytes()).hexdigest();active['installed']=False
active_path.write_text(json.dumps(active,indent=2)+'\n',encoding='utf-8')
profile=ASSET/'runtime-rig.json';info_path=ROOT/'Source/mod/hotw/humanoid/fullbody.json';info=json.loads(info_path.read_text());info['sourceSha256']=active['sha256'];info['skeletonSha256']=hashlib.sha256(profile.read_bytes()).hexdigest();info_path.write_text(json.dumps(info,indent=2)+'\n')
(WORK/'authoring-validation.json').write_text(json.dumps({'bones':len(rig.data.bones),'vertices':len(before),'evaluatedSurfaceErrorMetres':error,'blendSha256':active['sha256']},indent=2)+'\n')
print('HOTW authoring names validated; surface error',error,flush=True)
