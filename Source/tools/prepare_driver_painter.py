# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Prepare the user's native driver for original Substance Painter texturing."""
import bpy,bmesh,json,sys,argparse,hashlib,math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver';OUT=ASSET/'substance-painter'
SOURCE=ASSET/'pose-shoulders/driver-shoulder-pose.blend'
SETS=['01_Uniform','02_Gloves','03_Boots','04_Helmet_Fittings','05_Helmet_Shell','06_Visor']

def smooth(a,b,value):
 f=np.clip((value-a)/(b-a),0,1);return f*f*(3-2*f)

def snapshot(obj,rig):
 return {'positions':np.array([v.co[:]for v in obj.data.vertices]),'weights':[[[g.group,g.weight]for g in v.groups]for v in obj.data.vertices],'polygons':[(tuple(f.vertices),f.material_index)for f in obj.data.polygons],'bones':{b.name:np.array(b.matrix_local).tolist()for b in rig.data.bones}}

def shape(obj,rig):
 original=np.array([v.co[:]for v in obj.data.vertices]);points=original.copy();names={g.index:g.name for g in obj.vertex_groups}
 protected={i for f in obj.data.polygons if f.material_index!=0 for i in f.vertices}
 body={i for f in obj.data.polygons if f.material_index==0 for i in f.vertices}-protected
 levels=[.82,.92,1.01,1.105,1.20,1.30,1.39,1.47,1.53]
 width=[1.,.97,.92,.84,.91,1.025,1.040,1.010,1.]
 depth=[1.,.98,.95,.90,.95,1.010,1.025,1.,1.]
 # Cubic smooth interpolation avoids station rings in the cloth silhouette.
 def factor(z,values):
  i=int(np.clip(np.searchsorted(levels,z)-1,0,len(levels)-2));f=smooth(levels[i],levels[i+1],z)
  return values[i]*(1-f)+values[i+1]*f
 for i in body:
  p=original[i];weights={names[g.group]:g.weight for g in obj.data.vertices[i].groups}
  torso=sum(w for n,w in weights.items()if n.endswith(('Hips','Spine','Spine1','Spine2')))
  points[i,0]*=1+(factor(p[2],width)-1)*torso
  points[i,1]*=1+(factor(p[2],depth)-1)*torso
  for side in('Left','Right'):
   for stem,child in [('Arm','ForeArm'),('ForeArm','Hand'),('UpLeg','Leg'),('Leg','Foot')]:
    name='mixamorig6_'+side+stem;w=weights.get(name,0)
    if w<1e-8:continue
    a=np.array(rig.data.bones[name].head_local);b=np.array(rig.data.bones['mixamorig6_'+side+child].head_local);axis=b-a
    f=np.dot(p-a,axis)/np.dot(axis,axis);radial=p-a-axis*np.clip(f,0,1)
    gate=smooth(.06,.20,f)*(1-smooth(.80,.96,f))
    if stem=='Arm':scale=.035*math.exp(-((f-.37)/.24)**2)-.012*smooth(.50,.90,f)
    elif stem=='ForeArm':scale=-.025*smooth(.35,.82,f)
    elif stem=='UpLeg':scale=-.020*smooth(.15,.75,f)
    else:scale=.012*math.exp(-((f-.22)/.13)**2)-.062*smooth(.35,.85,f)
    points[i]+=radial*scale*w*gate
 for v,p in zip(obj.data.vertices,points):v.co=p
 obj.data.update();corners=[n.vector.copy()for n in obj.data.corner_normals];changed=set(np.flatnonzero(np.linalg.norm(points-original,axis=1)>1e-7))
 for loop in obj.data.loops:
  if loop.vertex_index in changed:corners[loop.index]=obj.data.vertices[loop.vertex_index].normal.copy()
 obj.data.normals_split_custom_set(corners);obj.data.update()
 return {'changedVertices':len(changed),'maximumDisplacementMm':float(np.linalg.norm(points-original,axis=1).max()*1000),'shape':'Defined chest, tapered waist and anatomical limb taper; existing articulation and user edits retained'}

def chart_count(mesh,layer_name,material=None):
 bm=bmesh.new();bm.from_mesh(mesh);uv=bm.loops.layers.uv[layer_name];remaining={f for f in bm.faces if material is None or f.material_index==material};sizes=[]
 while remaining:
  seed=remaining.pop();stack=[seed];size=0
  while stack:
   face=stack.pop();size+=1
   for loop in face.loops:
    for other in loop.edge.link_loops:
     if other.face not in remaining:continue
     a={x.vert.index:tuple(round(v,6)for v in x[uv].uv)for x in(loop,loop.link_loop_next)}
     b={x.vert.index:tuple(round(v,6)for v in x[uv].uv)for x in(other,other.link_loop_next)}
     if a==b:remaining.remove(other.face);stack.append(other.face)
  sizes.append(size)
 bm.free();return len(sizes)

def unwrap_set(obj,slot,target):
 source=obj.data;faces=[f for f in source.polygons if f.material_index==slot]
 # Weld only the temporary UV-solving cage. The original render mesh, its
 # vertex order, skin weights, user edits and polygon topology stay untouched.
 keys={};points=[];polygons=[]
 for face in faces:
  polygon=[]
  for i in face.vertices:
   p=source.vertices[i].co;key=tuple(round(v,8)for v in p)
   if key not in keys:keys[key]=len(points);points.append(p[:])
   polygon.append(keys[key])
  assert len(set(polygon))==len(polygon),('Degenerate UV cage face',slot,face.index)
  polygons.append(polygon)
 mesh=bpy.data.meshes.new('UV solving cage '+SETS[slot]);mesh.from_pydata(points,[],polygons);mesh.update()
 assert len(mesh.polygons)==len(faces)
 temp=bpy.data.objects.new('UV solving cage',mesh);bpy.context.collection.objects.link(temp)
 uv=mesh.uv_layers.new(name='UVMap')
 for a,b in zip(faces,mesh.polygons):
  assert len(a.loop_indices)==len(b.loop_indices)
  for old,new in zip(a.loop_indices,b.loop_indices):uv.data[new].uv=source.uv_layers['HOTW_UV'].data[old].uv
 before=chart_count(mesh,'UVMap')
 if slot==4:
  # The old helmet atlas contained thousands of detached triangular charts.
  # Cut each welded physical component along its centre meridian instead.
  bm=bmesh.new();bm.from_mesh(mesh);remaining=set(bm.faces)
  while remaining:
   seed=remaining.pop();stack=[seed];component=[]
   while stack:
    face=stack.pop();component.append(face)
    for edge in face.edges:
     for neighbour in edge.link_faces:
      if neighbour in remaining:remaining.remove(neighbour);stack.append(neighbour)
   vertices={v for f in component for v in f.verts};cx=(min(v.co.x for v in vertices)+max(v.co.x for v in vertices))*.5
   signs={f:f.calc_center_median().x>=cx for f in component}
   for f in component:
    for edge in f.edges:
     if len(edge.link_faces)!=2 or signs.get(edge.link_faces[0])!=signs.get(edge.link_faces[1]):edge.seam=True
  bm.to_mesh(mesh);bm.free()
 else:
  # Preserve the source garment's natural panel cuts, while solving its
  # distorted/flipped interiors again instead of merely repacking old UVs.
  bm=bmesh.new();bm.from_mesh(mesh);layer=bm.loops.layers.uv['UVMap']
  for edge in bm.edges:
   if len(edge.link_faces)!=2:edge.seam=True;continue
   loops=list(edge.link_loops)
   a={l.vert.index:tuple(round(v,6)for v in l[layer].uv)for l in(loops[0],loops[0].link_loop_next)}
   b={l.vert.index:tuple(round(v,6)for v in l[layer].uv)for l in(loops[1],loops[1].link_loop_next)}
   edge.seam=a!=b
  bm.to_mesh(mesh);bm.free()
 bpy.ops.object.select_all(action='DESELECT');temp.select_set(True);bpy.context.view_layer.objects.active=temp
 bpy.context.scene.tool_settings.use_uv_select_sync=False
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT')
 if slot in(2,4):bpy.ops.uv.unwrap(method='MINIMUM_STRETCH',no_flip=True,iterations=30,margin=.001,correct_aspect=False)
 elif slot!=3:bpy.ops.uv.unwrap(method='ANGLE_BASED',margin=.001,correct_aspect=False)
 bpy.ops.uv.average_islands_scale()
 bpy.ops.uv.align_rotation(method='GEOMETRY',axis='Z',correct_aspect=False)
 bpy.ops.uv.pack_islands(udim_source='ACTIVE_UDIM',rotate=True,rotate_method='AXIS_ALIGNED',scale=True,merge_overlap=False,margin_method='FRACTION',margin=16/2048,pin=False,shape_method='CONCAVE')
 bpy.ops.uv.select_all(action='DESELECT');bpy.ops.uv.select_overlap(extend=False)
 edit=bmesh.from_edit_mesh(mesh);edit_uv=edit.loops.layers.uv.active
 overlap_faces=[f.index for f in edit.faces if any(loop.uv_select_vert for loop in f.loops)]
 overlaps=len(overlap_faces)
 bpy.ops.object.mode_set(mode='OBJECT')
 # Edit-mode conversion and BMesh writes can replace CustomData storage.
 # Reacquire RNA layer handles before reading the solved coordinates.
 uv=mesh.uv_layers['UVMap'];target=source.uv_layers['PainterUV']
 for a,b in zip(faces,mesh.polygons):
  for old,new in zip(a.loop_indices,b.loop_indices):target.data[old].uv=uv.data[new].uv
 coords=np.array([v.uv[:]for v in uv.data]);after=chart_count(mesh,'UVMap')
 mesh.calc_loop_triangles()
 (OUT/'uv-guides'/(SETS[slot]+'.json')).write_text(json.dumps({'uv':coords.tolist(),'triangles':[list(t.loops)for t in mesh.loop_triangles],'polygonIndices':[t.polygon_index for t in mesh.loop_triangles],'overlapSelectedPolygons':overlap_faces},separators=(',',':')))
 assert np.isfinite(coords).all()and coords.min()>=-1e-5 and coords.max()<=1+1e-5,(slot,'UV bounds',coords.min(0).tolist(),coords.max(0).tolist())
 # Editable vector guide; no texture image or raster material is created.
 svg=['<svg xmlns="http://www.w3.org/2000/svg" width="2048" height="2048" viewBox="0 0 2048 2048">','<rect width="2048" height="2048" fill="#f4f4f4"/>','<g fill="none" stroke="#263746" stroke-width="0.35">']
 for face in mesh.polygons:
  points_string=' '.join(f'{uv.data[i].uv.x*2048:.3f},{(1-uv.data[i].uv.y)*2048:.3f}'for i in face.loop_indices)
  svg.append('<polygon points="'+points_string+'"/>')
 svg.extend(['</g>','</svg>']);(OUT/'uv-guides'/(SETS[slot]+'.svg')).write_text('\n'.join(svg))
 bpy.data.objects.remove(temp,do_unlink=True);bpy.data.meshes.remove(mesh)
 print('PAINTER UV',SETS[slot],before,'->',after,'charts;',overlaps,'overlap-selected faces',flush=True)
 return {'name':SETS[slot],'faces':len(faces),'chartsBefore':before,'charts':after,'overlapSelectedFaces':overlaps,'bounds':[coords.min(0).tolist(),coords.max(0).tolist()],'paddingAt2K':16}

def build():
 OUT.mkdir(parents=True,exist_ok=True);(OUT/'uv-guides').mkdir(exist_ok=True)
 bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
 if bpy.context.object and bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
 obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];rig.data.pose_position='REST';bpy.context.view_layer.update()
 bm=bmesh.new();bm.from_mesh(obj.data);collapsed=[f for f in bm.faces if f.calc_area()<1e-12]
 removed_faces=len(collapsed)
 bmesh.ops.delete(bm,geom=collapsed,context='FACES_ONLY');bm.to_mesh(obj.data);bm.free();obj.data.update()
 before=snapshot(obj,rig)
 report=shape(obj,rig);report['removedZeroAreaFaces']=removed_faces;mesh=obj.data
 target=mesh.uv_layers.new(name='PainterUV',do_init=False)
 report['textureSets']=[unwrap_set(obj,slot,target)for slot in range(6)]
 for name in [u.name for u in mesh.uv_layers if u.name!='PainterUV']:mesh.uv_layers.remove(mesh.uv_layers[name])
 mesh.uv_layers['PainterUV'].name='UVMap';mesh.uv_layers.active_index=0;mesh.uv_layers[0].active_render=True
 for i,name in enumerate(SETS):
  mat=bpy.data.materials.new(name);mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.50,.50,.50,1);bs.inputs['Roughness'].default_value=.68
  mat.diffuse_color=(.62,.62,.62,1);mesh.materials[i]=mat
 after=snapshot(obj,rig)
 assert before['weights']==after['weights'];assert before['polygons']==after['polygons'];assert before['bones']==after['bones']
 protected={i for f in mesh.polygons if f.material_index!=0 for i in f.vertices}
 np.testing.assert_array_equal(before['positions'][sorted(protected)],after['positions'][sorted(protected)])
 report.update({'source':str(SOURCE),'sourceSha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'vertices':len(mesh.vertices),'triangles':len(mesh.loop_triangles),'weightsUnchanged':True,'skeletonUnchanged':True,'topologyUnchanged':True,'helmetHandsFeetUnchanged':True,'uvLayers':['UVMap'],'textureImages':0,'exportPose':'Rest T-pose','reviewPose':'Reference • Standing','gameInstalled':False})
 # Export only the mesh in its rest pose, with six blank material IDs. Painter
 # receives no armature animation, packed pictures or procedural shader data.
 bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
 bpy.ops.export_scene.fbx(filepath=str(OUT/'HOTW_Driver_Painter.fbx'),use_selection=True,object_types={'MESH'},use_mesh_modifiers=True,mesh_smooth_type='FACE',add_leaf_bones=False,bake_anim=False,path_mode='AUTO',axis_forward='-Z',axis_up='Y')
 rig.data.pose_position='POSE';rig.animation_data.action=bpy.data.actions['Reference • Standing'];bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 for image in list(bpy.data.images):
  if image.type=='IMAGE':bpy.data.images.remove(image,do_unlink=True)
 bpy.data.orphans_purge(do_recursive=True)
 assert not [i for i in bpy.data.images if i.type=='IMAGE']
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'HOTW_Driver_Painter.blend'))
 (OUT/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)

def repair_boots():
 audit=json.loads((OUT/'uv-audit.json').read_text())['03_Boots'];guide=json.loads((OUT/'uv-guides/03_Boots.json').read_text())
 bad={guide['polygonIndices'][i]for row in audit['pairs']for i in row[:2]}
 assert bad,'No boot UV repair needed'
 bpy.ops.wm.open_mainfile(filepath=str(OUT/'HOTW_Driver_Painter.blend'),load_ui=False,use_scripts=False)
 if bpy.context.object and bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
 obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];rig.data.pose_position='REST';mesh=obj.data
 boot_faces=[f for f in mesh.polygons if f.material_index==2];bad_global={boot_faces[i].index for i in bad}
 bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='DESELECT');bm=bmesh.from_edit_mesh(mesh);bm.faces.ensure_lookup_table();bm.select_mode={'FACE'}
 selected={bm.faces[i]for i in bad_global};expanded=set(selected)
 for face in selected:
  for edge in face.edges:expanded.update(f for f in edge.link_faces if f.material_index==2)
 for face in expanded:face.select_set(True)
 bm.select_flush_mode();bmesh.update_edit_mesh(mesh)
 bpy.context.scene.tool_settings.use_uv_select_sync=False;bpy.ops.uv.select_all(action='SELECT')
 # Repair only the overlapping lace/upper patches. Main boot panels remain
 # continuous rather than projecting the entire object into small fragments.
 bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.003,area_weight=0.,correct_aspect=False,scale_to_bounds=False)
 bpy.ops.mesh.select_all(action='DESELECT');bm=bmesh.from_edit_mesh(mesh)
 for face in bm.faces:
  if face.material_index==2:face.select_set(True)
 bm.select_flush_mode();bmesh.update_edit_mesh(mesh);bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale()
 bpy.ops.uv.pack_islands(udim_source='ACTIVE_UDIM',rotate=True,rotate_method='AXIS_ALIGNED',scale=True,merge_overlap=False,margin_method='FRACTION',margin=16/2048,pin=False,shape_method='CONCAVE')
 bpy.ops.uv.select_all(action='DESELECT');bpy.ops.uv.select_overlap(extend=False)
 bm=bmesh.from_edit_mesh(mesh);overlaps={f.index for f in bm.faces if f.material_index==2 and any(l.uv_select_vert for l in f.loops)}
 bpy.ops.object.mode_set(mode='OBJECT');uv=mesh.uv_layers['UVMap'];mesh.calc_loop_triangles();boot_faces=[f for f in mesh.polygons if f.material_index==2]
 polygon_map={f.index:i for i,f in enumerate(boot_faces)};loops=[i for f in boot_faces for i in f.loop_indices];loop_map={old:i for i,old in enumerate(loops)}
 coords=[list(uv.data[i].uv)for i in loops];triangles=[t for t in mesh.loop_triangles if t.material_index==2]
 (OUT/'uv-guides/03_Boots.json').write_text(json.dumps({'uv':coords,'triangles':[[loop_map[i]for i in t.loops]for t in triangles],'polygonIndices':[polygon_map[t.polygon_index]for t in triangles],'overlapSelectedPolygons':[polygon_map[i]for i in overlaps]},separators=(',',':')))
 svg=['<svg xmlns="http://www.w3.org/2000/svg" width="2048" height="2048" viewBox="0 0 2048 2048">','<rect width="2048" height="2048" fill="#f4f4f4"/>','<g fill="none" stroke="#263746" stroke-width="0.35">']
 for face in boot_faces:
  values=' '.join(f'{uv.data[i].uv.x*2048:.3f},{(1-uv.data[i].uv.y)*2048:.3f}'for i in face.loop_indices);svg.append('<polygon points="'+values+'"/>')
 (OUT/'uv-guides/03_Boots.svg').write_text('\n'.join(svg+['</g>','</svg>']))
 report=json.loads((OUT/'validation.json').read_text());entry=report['textureSets'][2];entry['charts']=chart_count(mesh,'UVMap',2);entry['overlapSelectedFaces']=len(overlaps);entry['locallyRepairedPolygons']=len(expanded)
 coords=np.array(coords);entry['bounds']=[coords.min(0).tolist(),coords.max(0).tolist()]
 bpy.ops.export_scene.fbx(filepath=str(OUT/'HOTW_Driver_Painter.fbx'),use_selection=True,object_types={'MESH'},use_mesh_modifiers=True,mesh_smooth_type='FACE',add_leaf_bones=False,bake_anim=False,path_mode='AUTO',axis_forward='-Z',axis_up='Y')
 rig.data.pose_position='POSE';bpy.context.scene.frame_set(1);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'HOTW_Driver_Painter.blend'));(OUT/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
 print('LOCAL BOOT UV REPAIR',len(expanded),'polygons;',entry['charts'],'charts;',len(overlaps),'selected candidates',flush=True)

def inspect():
 bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
 if bpy.context.object and bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
 obj=bpy.data.objects['HOTW_Driver'];mesh=obj.data
 uv=mesh.uv_layers['HOTW_UV'];bm=bmesh.new();bm.from_mesh(mesh);layer=bm.loops.layers.uv['HOTW_UV']
 remaining=set(bm.faces);counts={}
 while remaining:
  seed=remaining.pop();stack=[seed];size=0
  while stack:
   face=stack.pop();size+=1
   for loop in face.loops:
    for other in loop.edge.link_loops:
     if other.face not in remaining or other.face.material_index!=face.material_index:continue
     a={x.vert.index:tuple(round(v,6)for v in x[layer].uv)for x in(loop,loop.link_loop_next)}
     b={x.vert.index:tuple(round(v,6)for v in x[layer].uv)for x in(other,other.link_loop_next)}
     if a==b:remaining.remove(other.face);stack.append(other.face)
  counts.setdefault(seed.material_index,[]).append(size)
 print('UV LOOP API',dir(next(iter(bm.faces)).loops[0][layer]),flush=True)
 bm.free()
 print('UV CHARTS',json.dumps({k:{'charts':len(v),'largestFaces':sorted(v,reverse=True)[:15]}for k,v in counts.items()}),flush=True)
 for op in (bpy.ops.uv.pack_islands,bpy.ops.uv.align_rotation,bpy.ops.uv.select_overlap,bpy.ops.wm.obj_export):
  print(str(op),[(p.identifier,p.description)for p in op.get_rna_type().properties if p.identifier!='rna_type'],flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('action',choices=['inspect','build','repair-boots'],default='inspect',nargs='?');args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]if'--'in sys.argv else[])
 {'inspect':inspect,'build':build,'repair-boots':repair_boots}[args.action]()
