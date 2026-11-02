# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Read-only Blender reference for comparing actual glove skin, not just bones."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Matrix
root=Path(__file__).resolve().parents[1]
path=root.parent/'Animation/HOTW_Shift_Transition/HOTW_Shift_Transition_Both_Hands.blend'
digest=hashlib.sha256(path.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(path))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
names=meta['runtimeBoneNames'];matrix=lambda a:Matrix([a[i:i+4]for i in range(0,16,4)])
correction={name:matrix(meta['blenderRest'][name]).inverted()@matrix(meta['runtimeBind'][i])for i,name in enumerate(names)}
result={'bind':meta['runtimeBind'],'names':names,'sides':{},'sourceHash':digest}
for side,label in (('R','RIGHT'),('L','LEFT')):
    rig.animation_data.action=next(a for a in bpy.data.actions if a.name.endswith(label))
    obj=next(o for o in bpy.context.scene.objects if o.type=='MESH'and'gloves_'+side in o.name)
    entry={'vertices':[list(v.co)for v in obj.data.vertices],'faces':[list(p.vertices)for p in obj.data.polygons],
        'weights':[[[obj.vertex_groups[g.group].name,g.weight]for g in v.groups]for v in obj.data.vertices],'poses':{}}
    for p in (0,.1,.25,.4,.5,.6,.75,.9,1):
        frame=1+p*30;bpy.context.scene.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update()
        deps=bpy.context.evaluated_depsgraph_get();evaluated=rig.evaluated_get(deps)
        pose={name:evaluated.pose.bones[name].matrix@correction[name]for name in names}
        hand=pose['DRIVER:RIG_HAND_'+side]
        evaluated_mesh=obj.evaluated_get(deps)
        transform=hand.inverted()@rig.matrix_world.inverted()@obj.matrix_world
        entry['poses'][str(p)]={'bones':[[float(v)for row in pose[name]for v in row]for name in names],
            'points':[list(transform@v.co)for v in evaluated_mesh.data.vertices]}
    result['sides'][side]=entry
folder=root/'experiments/shift-skin';folder.mkdir(parents=True,exist_ok=True)
(folder/'blender.json').write_text(json.dumps(result,separators=(',',':')),encoding='utf-8')
assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
print('HOTW_SKIN_REFERENCE',json.dumps({side:len(data['vertices'])for side,data in result['sides'].items()}))
