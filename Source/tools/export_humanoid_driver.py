# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Export the customized native humanoid, preserving all imported influences."""
import bpy,json,sys,hashlib,argparse,re
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver';WORK=ROOT/'temp/humanoid-export'
sys.path.insert(0,str(Path(__file__).parent));from humanoid_materials import material_info
def flat(m):return [float(x)for row in m for x in row]

def runtime_material(mat):
 info=material_info(mat)
 painter_names={'01_Uniform':'Body','02_Gloves':'Gloves','03_Boots':'Shoes','04_Helmet_Fittings':'HelmetExtra','05_Helmet_Shell':'HelmetBody','06_Visor':'HelmetGlass'}
 if info['name']in painter_names:
  info['authoringName']=info['name'];info['name']='HOTW_'+painter_names[info['name']]
 # Review materials share the same six runtime domains. Translate names only
 # in the export; retain the approved Blender and every shader parameter.
 if info['name'].startswith('HOTW_Reference_'):
  match=re.fullmatch(r'HOTW_Reference_(Body|Gloves|Shoes|HelmetExtra|HelmetBody|HelmetGlass)(?:\.\d{3})?',info['name'])
  assert match,info['name'];domain=match.group(1)
  info['authoringName']=info['name'];info['name']='HOTW_'+domain
 return info
def bake_painter_sets(obj,rig,folder):
 """Evaluate the approved shader trees on their independent UV sets."""
 from material_nodes import Nodes
 from retouch_painter_driver import socket_value
 folder.mkdir(parents=True,exist_ok=True);rig.data.pose_position='REST'
 bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
 obj.data.uv_layers.active=obj.data.uv_layers['UVMap'];obj.data.uv_layers['UVMap'].active_render=True
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=1;scene.render.bake.margin=8;scene.render.bake.margin_type='EXTEND';scene.render.bake.use_clear=True
 result={}
 for mat in obj.data.materials:
  bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');result[runtime_material(mat)['name']]={'authoringName':mat.name,'constants':{k:float(bs.inputs[k].default_value)for k in('Metallic','Coat Weight','Coat Roughness','Alpha')},'maps':{}}
 for role in('BaseColor','Normal','Roughness'):
  targets=[];restore=[]
  for mat in obj.data.materials:
   tree=mat.node_tree;t=Nodes(tree);image=bpy.data.images.new('Runtime '+mat.name+' '+role,width=1024,height=1024,alpha=False);image.colorspace_settings.name='sRGB'if role=='BaseColor'else'Non-Color'
   node=t.node('TexImage');node.image=image;tree.nodes.active=node;targets.append((tree,node,image,mat))
   if role!='Normal':
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED');out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL');original=out.inputs['Surface'].links[0].from_socket;emission=t.node('Emission');value=socket_value(bs.inputs['Base Color'if role=='BaseColor'else'Roughness'])
    if role=='Roughness'and not isinstance(value,bpy.types.NodeSocket):value=(value,value,value,1.)
    t.set(emission,'Color',value);t.set(out,'Surface',emission.outputs[0]);restore.append((tree,out,original,emission))
  print('EXPORT PBR',role,'six independent 1K sets',flush=True);bpy.ops.object.bake(type='NORMAL'if role=='Normal'else'EMIT',normal_space='TANGENT')
  for tree,node,image,mat in targets:
   path=folder/(mat.name+'_'+role+'.png');image.filepath_raw=str(path);image.file_format='PNG';image.save();result[runtime_material(mat)['name']]['maps'][role]=str(path.resolve());tree.nodes.remove(node)
  for tree,out,original,emission in restore:tree.links.new(original,out.inputs['Surface']);tree.nodes.remove(emission)
 return result

def run(input_path,pbr_output=None):
 WORK.mkdir(parents=True,exist_ok=True)
 bpy.ops.wm.open_mainfile(filepath=str(input_path),load_ui=False,use_scripts=False)
 obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];profile=json.loads((ASSET/'runtime-rig.json').read_text())
 bones=[]
 for n in profile['nodes']:
  matrix=rig.data.bones[n['authoring']].matrix_local if n['authoring']else Matrix.Identity(4)
  bones.append({'name':n['name'],'parent':n['parent']-1,'authoring':n['authoring'],'bind':flat(matrix),'inverse_bind':flat(matrix.inverted())})
 names={g.index:g.name for g in obj.vertex_groups};index={n['authoring']:i for i,n in enumerate(profile['nodes'])if n['authoring']};weights=[]
 for v in obj.data.vertices:
  entries=sorted([(index[names[g.group]],float(g.weight))for g in v.groups if g.weight>1e-8 and names[g.group]in index],key=lambda v:-v[1]);total=sum(w for _,w in entries)
  assert 1<=len(entries)<=8 and abs(total-1)<1e-5
  weights.append([[i,w/total]for i,w in entries])
 mesh=obj.data;mesh.calc_loop_triangles();normals=[list(n.vector)for n in mesh.corner_normals];positions=[list(v.co)for v in mesh.vertices]
 layer=mesh.uv_layers.get('UVMap')or mesh.uv_layers['HOTW_UV']
 uv=[list(v.uv)for v in layer.data];cuff=mesh.attributes.get('HOTW_cuff_visibility');triangles=[{'vertices':list(t.vertices),'loops':list(t.loops),'material':t.material_index,'cuffVisibility':cuff.data[t.polygon_index].value if cuff else 0}for t in mesh.loop_triangles]
 rig.data.pose_position='POSE';rig.animation_data.action=bpy.data.actions['HOTW • Steering'];bpy.context.scene.frame_set(50);bpy.context.view_layer.update()
 pose=[flat(rig.pose.bones[b['authoring']].matrix)if b['authoring']else flat(Matrix.Identity(4))for b in bones]
 evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());posed=evaluated.to_mesh();expected=[list(v.co)for v in posed.vertices];evaluated.to_mesh_clear()
 assert len(expected)==len(positions)
 raw={'schema':profile['schema'],'joint_prefix':'hotw_v4_'if profile['schema']==4 else'hotw_v3_','max_influences':8,'source_blend':str(input_path.resolve()),'skeleton_path':str((ASSET/'runtime-rig.json').resolve()),'source_sha256':hashlib.sha256(input_path.read_bytes()).hexdigest(),'skeleton_sha256':hashlib.sha256((ASSET/'runtime-rig.json').read_bytes()).hexdigest(),'bones':bones,'materials':[runtime_material(s.material)for s in obj.material_slots],'positions':positions,'normals':normals,'uv':uv,'triangles':triangles,'weights':weights,'validation_pose':pose,'validation_positions':expected,'nativeWeightsPreserved':True,'bind_profile_max_error':0}
 raw['native_vertex_ids']=[v.value for v in mesh.attributes['HOTW_NATIVE_VERTEX'].data]
 raw['gloveCuffCuts']=json.loads(obj.get('HOTW_cuff_seams','[]'))
 raw['nativeWeightsPreserved']=not bool(obj.get('HOTW_skin_repair_version'))
 raw['nativeWeightsUnchangedOutsideRepairs']=True
 if obj.data.materials[0].name=='01_Uniform'and pbr_output is None:pbr_output=WORK/'painter-pbr'
 if pbr_output:raw['painterTextures']=bake_painter_sets(obj,rig,pbr_output)
 assert hashlib.sha256(input_path.read_bytes()).hexdigest()==raw['source_sha256']
 (WORK/'bind.json').write_text(json.dumps(raw,separators=(',',':')));print('EXPORTED NATIVE',len(bones),'nodes',len(positions),'vertices',len(triangles),'triangles;',max(map(len,weights)),'influences',flush=True)
if __name__=='__main__':
 review=ASSET/'active-review.json';default_input=ASSET/json.loads(review.read_text())['blend']if review.is_file()else ASSET/'driver-final.blend'
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=default_input);p.add_argument('--pbr-output',type=Path);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]if'--'in sys.argv else[]);run(a.input,a.pbr_output)
