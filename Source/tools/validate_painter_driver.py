# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Verify the editable blank driver and its static FBX painting handoff."""
import bpy,json,sys,re
from pathlib import Path
import numpy as np
from mathutils import Vector,kdtree
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'Source/assets/hotw_driver/substance-painter'
sys.path.insert(0,str(ROOT/'Source/tools'))
from prepare_driver_painter import snapshot,SETS

def run():
 bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Source/assets/hotw_driver/pose-shoulders/driver-shoulder-pose.blend'),load_ui=False,use_scripts=False)
 original=bpy.data.objects['HOTW_Driver'];original_rig=bpy.data.objects['HOTW_Driver_Rig']
 reference={'positions':[v.co[:]for v in original.data.vertices],'weights':[[[original.vertex_groups[g.group].name,g.weight]for g in v.groups]for v in original.data.vertices],'bones':{b.name:np.array(b.matrix_local).reshape(-1).tolist()for b in original_rig.data.bones}}
 bpy.ops.wm.open_mainfile(filepath=str(OUT/'HOTW_Driver_Painter.blend'),load_ui=False,use_scripts=False)
 obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];current=snapshot(obj,rig);mesh=obj.data;mesh.calc_loop_triangles()
 assert [m.name for m in mesh.materials]==SETS
 assert [u.name for u in mesh.uv_layers]==['UVMap']
 assert not [i for i in bpy.data.images if i.type=='IMAGE']
 assert not [n for m in mesh.materials for n in m.node_tree.nodes if n.type=='TEX_IMAGE']
 assert len(current['positions'])==len(reference['positions'])
 for i,row in enumerate(current['weights']):
  actual={obj.vertex_groups[j].name:w for j,w in row}
  expected=dict(reference['weights'][i]);assert actual==expected,('skin changed',i)
 for name,matrix in current['bones'].items():np.testing.assert_array_equal(matrix,np.array(reference['bones'][name]).reshape(4,4))
 # Canonical mesh positions are in the rest T-pose. The review action is kept
 # only in the editable blend, never baked into the static painting export.
 points=np.array([list(obj.matrix_world@Vector(p))for p in current['positions']])
 expected_uv={name:[]for name in SETS}
 for f in mesh.polygons:
  expected_uv[SETS[f.material_index]].extend([mesh.uv_layers[0].data[i].uv[:]for i in f.loop_indices])
 triangles=len(mesh.loop_triangles)
 for other in list(bpy.data.objects):bpy.data.objects.remove(other,do_unlink=True)
 bpy.ops.import_scene.fbx(filepath=str(OUT/'HOTW_Driver_Painter.fbx'),use_anim=False)
 imported=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(imported)==1
 assert not [o for o in bpy.context.scene.objects if o.type=='ARMATURE']
 other=imported[0];other.data.calc_loop_triangles();assert len(other.data.loop_triangles)==triangles
 actual_points=np.array([list(other.matrix_world@v.co)for v in other.data.vertices]);tree=kdtree.KDTree(len(points))
 for i,p in enumerate(points):tree.insert(p,i)
 tree.balance();maximum=max(tree.find(p)[2]for p in actual_points);assert maximum<1e-5,('FBX geometry mismatch',maximum)
 actual_uv={name:[]for name in SETS}
 for f in other.data.polygons:
  name=re.sub(r'\.\d{3}$','',other.data.materials[f.material_index].name);assert name in SETS
  actual_uv[name].extend([other.data.uv_layers[0].data[i].uv[:]for i in f.loop_indices])
 uv_error=0
 for name in SETS:
  a=np.array(expected_uv[name]);b=np.array(actual_uv[name]);assert a.shape==b.shape,(name,a.shape,b.shape)
  a=a[np.lexsort((a[:,1],a[:,0]))];b=b[np.lexsort((b[:,1],b[:,0]))]
  error=float(np.max(np.abs(a-b)));uv_error=max(uv_error,error);assert error<1e-6,(name,error)
 report=json.loads((OUT/'validation.json').read_text());report.update({'vertices':len(points),'triangles':triangles,'fbxReimportVerified':True,'fbxMaximumPositionErrorMm':maximum*1000,'fbxMaximumUVError':uv_error,'allSourceSkinWeightsVerified':True,'allSourceBoneBindsVerified':True,'textureImages':0})
 (OUT/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
 print('PAINTER VERIFIED',json.dumps({'triangles':triangles,'textureSets':len(SETS),'maxFbxPositionErrorMm':maximum*1000,'maxFbxUVError':uv_error,'textureImages':0}),flush=True)

if __name__=='__main__':run()
