# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Add roll/length support joints and skin weights to the painted driver."""
import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver';WORK=ROOT/'temp/skeleton-migration';FOLDER=ASSET/'substance-painter'
sys.path.insert(0,str(ROOT/'Source/tools'));from migrate_character_skeleton import split_weights
data=json.loads((ROOT/'Source/mod/hotw/humanoid/rig.json').read_text());source=FOLDER/'HOTW_Driver_Detailed.blend';output=FOLDER/'HOTW_Driver_SharedRig.blend'
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];rig.data.pose_position='REST'
if bpy.context.object and bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for node in data['nodes'][66:]:
 bone=rig.data.edit_bones.new(node['authoring']);bind=Matrix(np.array(node['bind']).reshape(4,4).tolist());bone.head=bind.translation;bone.tail=bone.head+bind.to_3x3().col[1].normalized()*.02;bone.align_roll(bind.to_3x3().col[2]);bone.parent=rig.data.edit_bones[data['nodes'][node['parent']-1]['authoring']];bone.use_connect=False
bpy.ops.object.mode_set(mode='OBJECT')
names={n['authoring']:i for i,n in enumerate(data['nodes'])if n['authoring']};old={g.index:g.name for g in obj.vertex_groups};points=np.array([v.co[:]for v in obj.data.vertices]);uv=np.array([v.uv[:]for v in obj.data.uv_layers['UVMap'].data])
rows=[{names[old[g.group]]:g.weight for g in v.groups if old[g.group]in names and g.weight>1e-8}for v in obj.data.vertices];rows=split_weights(rows,points,data)
for group in list(obj.vertex_groups):obj.vertex_groups.remove(group)
groups={i:obj.vertex_groups.new(name=node['authoring'])for i,node in enumerate(data['nodes'])if node['authoring']}
for i,row in enumerate(rows):
 for j,w in row.items():groups[j].add([i],w,'REPLACE')
assert np.array_equal(points,np.array([v.co[:]for v in obj.data.vertices]));assert np.array_equal(uv,np.array([v.uv[:]for v in obj.data.uv_layers['UVMap'].data]))
# Bake the preserved source motions onto all support joints, including the
# calf endpoints, so Blender review and runtime deformation use the same pose.
from bake_humanoid_motion import run
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
import bake_humanoid_motion
bake_humanoid_motion.WORK=WORK
(WORK/'motion.json').write_bytes((WORK/'shared-motion.json').read_bytes())
run(output,output,display_action='Reference • Standing')
print('SHARED DRIVER',output,'bones',len(bpy.data.objects['HOTW_Driver_Rig'].data.bones),flush=True)
