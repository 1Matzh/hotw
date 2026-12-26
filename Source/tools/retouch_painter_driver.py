# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Original game marks and metric grip detail over the artist's 1K paint."""
import bpy,json,sys,argparse,hashlib,math,re
from pathlib import Path
from mathutils import Matrix,Vector
import numpy as np
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver';FOLDER=ASSET/'substance-painter';WORK=ROOT/'temp/driver-retouch'
SOURCE=FOLDER/'HOTW_Driver_Painted.blend';FINAL=FOLDER/'HOTW_Driver_Detailed.blend';DECALS=ASSET/'reference-suit/decals'
sys.path.insert(0,str(ROOT/'Source/tools'));from material_nodes import Nodes,layout

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def band(t,v,a,b,edge=.001):return t.mul(t.ramp(v,a-edge,a),t.math('SUBTRACT',1,t.ramp(v,b,b+edge)))
def xyz(t,value):
 node=t.node('SeparateXYZ');t.set(node,0,value);return [node.outputs[k]for k in('X','Y','Z')]
def dot(t,a,b):return t.vector('DOT_PRODUCT',a,b)
def socket_value(socket):return socket.links[0].from_socket if socket.is_linked else socket.default_value
def point_key(p):return tuple(round(float(x),6)for x in p)
def face_key(mesh,face):return tuple(sorted(point_key(mesh.vertices[i].co)for i in face.vertices))

def stamp(t,p,n,color,image_path,center,width,height=None,u=(1,0,0),v=(0,0,1),facing=(0,-1,0),gate=1):
 image=bpy.data.images.load(str(image_path),check_existing=True);image.colorspace_settings.name='sRGB'
 if height is None:height=width*image.size[1]/image.size[0]
 assert Vector(u).cross(Vector(v)).dot(Vector(facing))>.99,'Logo projector must not mirror its lettering'
 relative=t.vector('SUBTRACT',p,center);xx=dot(t,relative,u);yy=dot(t,relative,v);depth=dot(t,relative,facing)
 combine=t.node('CombineXYZ');t.set(combine,'X',t.add(.5,t.math('DIVIDE',xx,width)));t.set(combine,'Y',t.add(.5,t.math('DIVIDE',yy,height)))
 node=t.node('TexImage','Original game artwork • '+image_path.stem);node.image=image;node.extension='CLIP';t.set(node,'Vector',combine.outputs[0])
 alpha=t.mul(node.outputs['Alpha'],t.ramp(dot(t,n,facing),.20,.55),band(t,depth,-.075,.075,.005),gate)
 return t.mix(alpha,color,node.outputs['Color'],'Printed original-color '+image_path.stem),alpha,{'logo':image_path.stem,'center':list(center),'width':width,'height':height}

def build():
 WORK.mkdir(parents=True,exist_ok=True)
 legacy=ASSET/'pose-shoulders/driver-shoulder-pose.blend'
 bpy.ops.wm.open_mainfile(filepath=str(legacy),load_ui=False,use_scripts=False)
 old=bpy.data.objects['HOTW_Driver'].data
 old_faces={face_key(old,f):{point_key(old.vertices[old.loops[i].vertex_index].co):old.uv_layers['HOTW_UV'].data[i].uv[:]for i in f.loop_indices}for f in old.polygons if f.material_index>=3}
 bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
 if bpy.context.object and bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
 obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];mesh=obj.data;action=rig.animation_data.action
 missing=[f.index for f in mesh.polygons if f.material_index>=3 and face_key(mesh,f)not in old_faces]
 assert not missing,('Legacy helmet spatial registration mismatch',len(missing))
 before={'positions':np.array([v.co[:]for v in mesh.vertices]),'uv':np.array([u.uv[:]for u in mesh.uv_layers['UVMap'].data]),'weights':[[[g.group,g.weight]for g in v.groups]for v in mesh.vertices],'bones':{b.name:np.array(b.matrix_local).tolist()for b in rig.data.bones}}
 rig.data.pose_position='REST';bpy.context.view_layer.update();mesh.update()
 layer=mesh.uv_layers.new(name='HELMET_LEGACY',do_init=False)
 for face in mesh.polygons:
  if face.material_index<3:continue
  values=old_faces[face_key(mesh,face)]
  for i in face.loop_indices:layer.data[i].uv=values[point_key(mesh.vertices[mesh.loops[i].vertex_index].co)]
 mesh.uv_layers.active=mesh.uv_layers['UVMap'];mesh.uv_layers['UVMap'].active_render=True
 profile=json.loads((ASSET/'runtime-rig.json').read_text());by_name={n['name']:np.array(n['bind']).reshape(4,4)for n in profile['nodes']}
 attributes={name:np.zeros((len(mesh.vertices),3))for name in('RET_REST','RET_NORMAL','RET_GLOVE','RET_PALM_NORMAL','RET_FINGER','RET_FOOT','RET_SOLE_NORMAL')}
 attributes['RET_REST']=before['positions'];attributes['RET_NORMAL']=np.array([v.normal[:]for v in mesh.vertices])
 glove_ids={i for f in mesh.polygons if f.material_index==1 for i in f.vertices};foot_ids={i for f in mesh.polygons if f.material_index==2 for i in f.vertices}
 groups={g.index:g.name for g in obj.vertex_groups}
 for side,sign in(('L',1),('R',-1)):
  word='Left'if side=='L'else'Right';hand=by_name['hand.'+side];offset=np.array(profile['calibration'][side.lower()]['handOffset']).reshape(3,3)
  palm=hand[:3,:3]@offset.T
  for i in glove_ids:
   p=before['positions'][i]
   if p[0]*sign<0:continue
   attributes['RET_GLOVE'][i]=(p-hand[:3,3])@palm;attributes['RET_PALM_NORMAL'][i]=palm[:,2]
   weights={groups[g.group]:g.weight for g in mesh.vertices[i].groups};fingers=[(w,name)for name,w in weights.items()if re.search(r'Hand(?:Thumb|Index|Middle|Ring|Pinky)[123]$',name)]
   if fingers:
    weight,name=max(fingers);bone=rig.data.bones[name];children=list(bone.children);end=np.array(children[0].head_local if children else bone.tail_local);start=np.array(bone.head_local);axis=end-start;length=np.linalg.norm(axis);along=float(np.dot(p-start,axis/max(length,1e-9)))
    attributes['RET_FINGER'][i]=[min(abs(along),abs(length-along)),min(1.,sum(w for w,_ in fingers)),along]
  origin=by_name['foot.'+side][:3,3];forward=by_name['toe.'+side][:3,3]-origin;forward[2]=0;forward/=np.linalg.norm(forward);up=np.array([0.,0.,1.]);right=np.cross(forward,up);axes=np.column_stack((right,forward,up))
  for i in foot_ids:
   p=before['positions'][i]
   if p[0]*sign<0:continue
   attributes['RET_FOOT'][i]=(p-origin)@axes;attributes['RET_SOLE_NORMAL'][i]=up
 for name,values in attributes.items():
  attribute=mesh.attributes.get(name)or mesh.attributes.new(name,'FLOAT_VECTOR','POINT');attribute.data.foreach_set('vector',values.reshape(-1))
 placements=[]
 for slot in(0,1,2,4):
  mat=mesh.materials[slot];t=Nodes(mat.node_tree);bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
  color=socket_value(bs.inputs['Base Color']);rough=socket_value(bs.inputs['Roughness']);old_normal=socket_value(bs.inputs['Normal'])
  p=t.attr('RET_REST','Vector');normal=t.attr('RET_NORMAL','Vector');height=0.
  if slot==0:
   gray=t.node('RGBToBW','Protect artist dark shoulder panels');t.set(gray,'Color',color);white=t.ramp(gray.outputs[0],.075,.22)
   specs=[(WORK/'nomi-orange.png',(-.073,-.135,1.388),.086),(DECALS/'apex-color.png',(.075,-.135,1.385),.046),(WORK/'gripall-orange.png',(-.070,-.135,1.305),.085),(DECALS/'clockwise-color.png',(.071,-.135,1.305),.090),(WORK/'etk-orange.png',(-.345,-.075,1.465),.070),(DECALS/'folk-color.png',(.345,-.075,1.465),.083),(DECALS/'aj-auto-color.png',(0,-.135,1.195),.145)]
   alphas=[]
   for path,center,width in specs:
    color,alpha,entry=stamp(t,p,normal,color,path,center,width,gate=white);placements.append(entry);alphas.append(alpha)
   beam=WORK/'beamngdrive.png';color,alpha,entry=stamp(t,p,normal,color,beam,(0,-.135,1.078),.150);placements.append(entry);alphas.append(alpha)
   color,alpha,entry=stamp(t,p,normal,color,WORK/'author-original.png',(0,-.135,1.024),.084);placements.append(entry);alphas.append(alpha)
   for path,z,width,gate in((WORK/'nomi-orange.png',1.405,.180,white),(WORK/'gripall-orange.png',1.305,.140,white),(DECALS/'clockwise-color.png',1.195,.160,white),(beam,1.078,.150,1),(WORK/'author-original.png',1.024,.084,1)):
    color,alpha,entry=stamp(t,p,normal,color,path,(0,.115,z),width,u=(-1,0,0),v=(0,0,1),facing=(0,1,0),gate=gate);entry['side']='back';placements.append(entry);alphas.append(alpha)
   for sign in(-1,1):
    color,alpha,entry=stamp(t,p,normal,color,WORK/'nomi-orange.png',(sign*.110,-.105,.735),.185,u=(0,0,-1),v=(1,0,0),gate=white);placements.append(entry);alphas.append(alpha)
   ink=t.maximum(*alphas);height=t.mul(ink,.000025);rough=t.add(t.mul(rough,t.math('SUBTRACT',1.,t.mul(ink,.12))),t.mul(ink,.075))
  elif slot==4:
   uv=t.node('UVMap','Preserved original helmet paint registration');uv.uv_map='HELMET_LEGACY'
   old_image=bpy.data.images.load(str(ASSET/'reference-suit/textures/driver_basecolor.png'),check_existing=True);old_image.colorspace_settings.name='sRGB'
   old=t.node('TexImage','Earlier HOTW helmet artwork');old.image=old_image;t.set(old,'Vector',uv.outputs['UV'])
   channels=t.node('SeparateColor');t.set(channels,0,old.outputs['Color']);r,g,b=[channels.outputs[k]for k in('Red','Green','Blue')]
   orange=t.ramp(t.math('SUBTRACT',r,t.maximum(g,b)),.035,.13)
   bright=t.ramp(t.math('MINIMUM',r,t.math('MINIMUM',g,b)),.25,.55)
   blue=t.ramp(t.math('SUBTRACT',b,r),.055,.16)
   # Preserve the full rectangular APEX artwork, including its dark field and
   # fine lettering, rather than selecting just its bright/blue fragments.
   uu,vv,_=xyz(t,uv.outputs['UV']);logo_fields=[]
   for x0,y0,x1,y1 in((1237,205,1278,248),(191,348,232,394)):
    logo_fields.append(t.mul(band(t,uu,x0/2048,x1/2048,.0004),band(t,vv,1-y1/2048,1-y0/2048,.0004)))
   paint=t.maximum(orange,bright,blue,*logo_fields);color=t.mix(paint,color,old.outputs['Color'],'Old orange/white graphics on current Painter shell finish')
   rough=t.add(t.mul(rough,t.math('SUBTRACT',1.,t.mul(paint,.20))),t.mul(paint,.055))
  elif slot==2:
   x,y,z=xyz(t,t.attr('RET_FOOT','Vector'));rest_z=xyz(t,p)[2]
   down=t.ramp(t.mul(dot(t,normal,t.attr('RET_SOLE_NORMAL','Vector')),-1.),.25,.65)
   edge=t.mul(band(t,x,-.054,.054,.003),band(t,y,-.075,.220,.004));sole=t.mul(down,t.math('SUBTRACT',1.,t.ramp(rest_z,.026,.040)),edge)
   v=t.add(y,t.mul(t.math('ABSOLUTE',x),.70));waves=t.math('SINE',t.mul(v,math.tau/.019))
   grooves=t.math('SUBTRACT',1.,t.ramp(waves,-.25,.15));center_channel=t.line(x,.002,.0006)
   cross=t.line(t.math('SUBTRACT',t.math('ABSOLUTE',x),.034),.0018,.0005)
   groove=t.maximum(grooves,center_channel,cross);height=t.mul(sole,t.add(.00035,t.mul(groove,-.00110)))
   shade=t.add(.006,t.mul(t.noise(t.vector('SCALE',p,1.),350,1),.004));rubber=t.vector('SCALE',(.85,.95,1.),shade)
   color=t.mix(sole,color,rubber,'Textured charcoal rubber tread');rough=t.add(t.mul(rough,t.math('SUBTRACT',1.,sole)),t.mul(sole,.82))
  elif slot==1:
   x,y,z=xyz(t,t.attr('RET_GLOVE','Vector'));joint,finger,_=xyz(t,t.attr('RET_FINGER','Vector'))
   palm=t.ramp(dot(t,normal,t.attr('RET_PALM_NORMAL','Vector')),.05,.50)
   ellipse=t.add(t.math('POWER',t.math('DIVIDE',x,.037),2),t.math('POWER',t.math('DIVIDE',t.add(y,-.035),.049),2))
   pad=t.math('SUBTRACT',1.,t.ramp(ellipse,.78,1.05));crease=t.line(joint,.0020,.0008)
   grip=t.mul(palm,t.maximum(pad,t.mul(finger,.94)),t.math('SUBTRACT',1.,t.mul(crease,finger)))
   cx=t.add(t.math('FRACT',t.math('DIVIDE',x,.0046)),-.5);cy=t.add(t.math('FRACT',t.math('DIVIDE',y,.0046)),-.5)
   radius=t.math('SQRT',t.add(t.mul(cx,cx),t.mul(cy,cy)));dots=t.math('SUBTRACT',1.,t.ramp(radius,.22,.32))
   rim=t.line(t.math('SUBTRACT',ellipse,1.),.035,.018);stitch=t.mul(rim,t.ramp(t.math('SINE',t.mul(y,math.tau/.0038)),-.1,.2),palm)
   height=t.add(t.mul(grip,t.add(.00007,t.mul(dots,.00016))),t.mul(stitch,.00016),t.mul(crease,finger,palm,-.00012))
   silicon=t.mix(dots,(.009,.011,.014,1),(.018,.021,.025,1));color=t.mix(t.mul(grip,.68),color,silicon,'Palm and fingertip silicone grip')
   color=t.mix(t.mul(stitch,.45),color,(.10,.11,.12,1),'Reinforced palm stitching');rough=t.add(t.mul(rough,t.math('SUBTRACT',1.,grip)),t.mul(grip,.80))
  t.set(bs,'Base Color',color);t.set(bs,'Roughness',rough)
  if slot in(0,1,2):
   bump=t.node('Bump','Metric print / grip detail over original Painter normal');bump.inputs['Strength'].default_value=.80;bump.inputs['Distance'].default_value=1.;t.set(bump,'Height',height);t.set(bump,'Normal',old_normal);t.set(bs,'Normal',bump.outputs['Normal'])
  layout(mat.node_tree)
 rig.data.pose_position='POSE';rig.animation_data.action=action;bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(WORK/'authoring.blend'),compress=True)
 (WORK/'source-snapshot.json').write_text(json.dumps({'sourceSha256':digest(SOURCE),'sourcePositions':before['positions'].tolist(),'sourceUV':before['uv'].tolist(),'weights':before['weights'],'bones':before['bones'],'placements':placements},separators=(',',':')))
 print('RETOUCH AUTHORING READY',len(placements),'logo placements; source mesh and UVs unchanged',flush=True)

def bake():
 bpy.ops.wm.open_mainfile(filepath=str(WORK/'authoring.blend'),load_ui=False,use_scripts=False)
 if bpy.context.object and bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
 obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];rig.data.pose_position='REST';mesh=obj.data;mesh.uv_layers.active=mesh.uv_layers['UVMap'];mesh.uv_layers['UVMap'].active_render=True
 bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=1;scene.render.bake.margin=16;scene.render.bake.margin_type='EXTEND';scene.render.bake.use_clear=True
 images={};constants={}
 for slot,mat in enumerate(mesh.materials):
  bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');constants[slot]={k:bs.inputs[k].default_value for k in('Metallic','Coat Weight','Coat Roughness','Sheen Roughness','Specular IOR Level','Alpha')}
 for role in('BaseColor','Normal','Roughness'):
  targets=[];saved=[]
  for slot,mat in enumerate(mesh.materials):
   size=2048 if (slot,role) in {(0,'BaseColor'),(0,'Normal'),(4,'BaseColor')} else 1024
   tree=mat.node_tree;t=Nodes(tree);image=bpy.data.images.new(mat.name+' • detailed '+role,width=size,height=size,alpha=False);image.colorspace_settings.name='sRGB'if role=='BaseColor'else'Non-Color'
   image.filepath_raw=str(WORK/(mat.name+'_'+role+'.png'));image.file_format='PNG';images[slot,role]=image
   node=t.node('TexImage','Independent texture-set bake target');node.image=image;tree.nodes.active=node;targets.append((tree,node))
   if role!='Normal':
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED');out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL');old=out.inputs['Surface'].links[0].from_socket;saved.append((tree,out,old))
    emission=t.node('Emission');value=socket_value(bs.inputs['Base Color'if role=='BaseColor'else'Roughness'])
    if role=='Roughness'and not isinstance(value,bpy.types.NodeSocket):value=(value,value,value,1.)
    t.set(emission,'Color',value);t.set(out,'Surface',emission.outputs['Emission'])
  print('BAKING SIX INDEPENDENT SETS',role,flush=True);bpy.ops.object.bake(type='NORMAL'if role=='Normal'else'EMIT',normal_space='TANGENT')
  for slot,mat in enumerate(mesh.materials):
   image=images[slot,role];image.save();image.pack();image.filepath='//packed/'+mat.name+'_'+role+'.png'
  for tree,out,old in saved:
   node=out.inputs['Surface'].links[0].from_node;tree.links.new(old,out.inputs['Surface']);tree.nodes.remove(node)
  for tree,node in targets:tree.nodes.remove(node)
 for slot in(0,1,2,4):
  mat=mesh.materials[slot];tree=mat.node_tree;tree.nodes.clear();t=Nodes(tree);bs=t.node('BsdfPrincipled','Retouched '+mat.name);out=t.node('OutputMaterial');t.set(out,'Surface',bs.outputs['BSDF']);uv=t.node('UVMap');uv.uv_map='UVMap'
  for name,value in constants[slot].items():bs.inputs[name].default_value=value
  color=None
  for role in('BaseColor','Normal','Roughness'):
   node=t.node('TexImage',role);node.image=images[slot,role];t.set(node,'Vector',uv.outputs['UV'])
   if role=='Normal':
    normal=t.node('NormalMap','Combined Painter and new relief • OpenGL');normal.uv_map='UVMap';t.set(normal,'Color',node.outputs['Color']);t.set(bs,'Normal',normal.outputs['Normal'])
   else:
    t.set(bs,'Base Color'if role=='BaseColor'else'Roughness',node.outputs['Color'])
    if role=='BaseColor':color=node.outputs['Color']
  if slot in(0,1):
   gray=t.node('RGBToBW');t.set(gray,'Color',color);t.set(bs,'Sheen Weight',t.mul(t.ramp(gray.outputs[0],.09,.22),.12))
  layout(tree)
 mesh.uv_layers.remove(mesh.uv_layers['HELMET_LEGACY']);mesh.uv_layers.active=mesh.uv_layers['UVMap'];mesh.uv_layers['UVMap'].active_render=True
 rig.data.pose_position='POSE';rig.animation_data.action=bpy.data.actions['Reference • Standing'];bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 bpy.data.orphans_purge(do_recursive=True)
 for image in list(bpy.data.images):
  if image.type=='IMAGE'and not image.users:bpy.data.images.remove(image)
 assert all(i.packed_file and max(i.size)<=2048 for i in bpy.data.images if i.type=='IMAGE')
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(FINAL),compress=True)
 print('DETAILED DRIVER READY',FINAL,flush=True)

def validate():
 snapshot=json.loads((WORK/'source-snapshot.json').read_text())
 assert digest(SOURCE)==snapshot['sourceSha256'],'Artist source changed during retouch'
 bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
 source=bpy.data.objects['HOTW_Driver'];source_rig=bpy.data.objects['HOTW_Driver_Rig']
 topology=[(list(f.vertices),f.material_index)for f in source.data.polygons]
 source_groups=[g.name for g in source.vertex_groups]
 parents={b.name:b.parent.name if b.parent else None for b in source_rig.data.bones}
 source_actions=sorted(a.name for a in bpy.data.actions)
 spp=FOLDER/'HOTW_Driver_Painter.spp';spp_hash=digest(spp)
 bpy.ops.wm.open_mainfile(filepath=str(FINAL),load_ui=False,use_scripts=False)
 obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];mesh=obj.data
 assert np.array_equal(np.array([v.co[:]for v in mesh.vertices]),np.array(snapshot['sourcePositions']))
 assert np.array_equal(np.array([u.uv[:]for u in mesh.uv_layers['UVMap'].data]),np.array(snapshot['sourceUV']))
 assert [layer.name for layer in mesh.uv_layers]==['UVMap']
 assert [[list((g.group,g.weight))for g in v.groups]for v in mesh.vertices]==snapshot['weights']
 assert source_groups==[g.name for g in obj.vertex_groups]
 assert topology==[(list(f.vertices),f.material_index)for f in mesh.polygons]
 assert parents=={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
 assert all(np.array_equal(np.array(b.matrix_local),np.array(snapshot['bones'][b.name]))for b in rig.data.bones)
 assert source_actions==sorted(a.name for a in bpy.data.actions)
 images=[{'name':i.name,'size':list(i.size),'packed':bool(i.packed_file)}for i in bpy.data.images if i.type=='IMAGE']
 assert all(i['packed']and max(i['size'])<=1024 for i in images)
 mesh.calc_loop_triangles()
 report={'file':str(FINAL.relative_to(ASSET)),'sha256':digest(FINAL),'bytes':FINAL.stat().st_size,'artistSourceUnchanged':True,'artistSourceSha256':snapshot['sourceSha256'],'painterProjectSha256':spp_hash,'vertices':len(mesh.vertices),'triangles':len(mesh.loop_triangles),'bones':len(rig.data.bones),'unchanged':['Vertex positions','Topology and material assignments','UVMap','Weights and groups','Skeleton rest matrices and hierarchy','Actions'],'textureResolutionMaximum':1024,'images':images,'materials':[m.name for m in mesh.materials],'logoPlacements':snapshot['placements'],'printPolicy':json.loads((WORK/'print-policy.json').read_text()),'features':['Legacy helmet graphics registered spatially over current Painter finish','Blue visor retained','Palm and finger grip with stitch relief','Charcoal herringbone rubber sole'],'installed':False}
 (FOLDER/'detailed-validation.json').write_text(json.dumps(report,indent=2)+'\n')
 print('VALIDATED',len(mesh.vertices),'vertices,',len(images),'packed 1K images; geometry, UV, rig and weights unchanged',flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('action',choices=['build','bake','validate']);args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);{'build':build,'bake':bake,'validate':validate}[args.action]()
