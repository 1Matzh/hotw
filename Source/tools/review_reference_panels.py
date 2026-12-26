# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Non-destructive garment reference workbench based on the user's edited blend."""
import bpy,json,sys,hashlib,argparse,shutil,math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver';OUT=ASSET/'reference-panels'
SOURCE=ASSET/'pose-shoulders/driver-shoulder-pose.blend'
sys.path.insert(0,str(ROOT/'Source/tools'))
from material_nodes import Nodes,layout,tailoring

def smooth(a,b,v):
 f=np.clip((v-a)/(b-a),0,1);return f*f*(3-2*f)
def band(t,value,a,b,edge=.0015):
 return t.mul(t.ramp(value,a-edge,a),t.math('SUBTRACT',1,t.ramp(value,b,b+edge)))
def separate(t,vector):
 node=t.node('SeparateXYZ');t.set(node,0,vector);return [node.outputs[k]for k in('X','Y','Z')]
def ridge(t,distance,width,amplitude):
 square=t.math('POWER',t.math('DIVIDE',distance,width),2)
 peak=t.math('EXPONENT',t.mul(square,-1.))
 valley=t.math('EXPONENT',t.mul(square,-.22))
 return t.mul(amplitude,t.add(peak,t.mul(valley,-.38)))

def build():
 bpy.ops.wm.open_mainfile(filepath=str(OUT/'user-edited-source.blend'),load_ui=False,use_scripts=False)
 if bpy.context.object and bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
 obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];mesh=obj.data
 selected=rig.animation_data.action;rig.data.pose_position='REST';bpy.context.view_layer.update()
 original=np.array([v.co[:]for v in mesh.vertices]);positions=original.copy();domains=np.zeros_like(original);legcoords=np.zeros_like(original)
 groups={g.index:g.name for g in obj.vertex_groups}
 body={i for f in mesh.polygons if f.material_index==0 for i in f.vertices};changes=[]
 for v in mesh.vertices:
  weights={groups[g.group]:g.weight for g in v.groups};p=original[v.index];z=p[2]
  torso=sum(w for n,w in weights.items()if n.endswith(('Hips','Spine','Spine1','Spine2','Neck')))
  arm=sum(w for n,w in weights.items()if n.endswith(('Shoulder','Arm','ForeArm')))
  leg=sum(w for n,w in weights.items()if n.endswith(('UpLeg','Leg','Foot')))
  domains[v.index]=[torso,arm,leg]
  if v.index in body:
   # Subtle tailoring around the existing joints: retain the user's shoulders,
   # contact locations, skeleton, fingers, helmet and garment construction.
   waist=math.exp(-((z-1.105)/.13)**2)*torso
   positions[v.index,0]*=1-.075*waist
   positions[v.index,1]*=1-.045*waist
   chest=math.exp(-((z-1.32)/.12)**2)*torso
   positions[v.index,1]*=1-.022*chest
   for side in('Left','Right'):
    for stem,next_stem,amount in [('UpLeg','Leg',.023),('Leg','Foot',.043),('Arm','ForeArm',.018),('ForeArm','Hand',.018)]:
     name='mixamorig6_'+side+stem;weight=weights.get(name,0)
     if weight<1e-8:continue
     a=np.array(rig.data.bones[name].head_local);b=np.array(rig.data.bones['mixamorig6_'+side+next_stem].head_local)
     axis=b-a;fraction=np.dot(p-a,axis)/np.dot(axis,axis);along=np.clip(fraction,0,1);radial=p-a-axis*along
     gate=smooth(.06,.24,fraction)*(1-smooth(.77,.96,fraction))
     positions[v.index]-=radial*amount*weight*gate
  side='Left'if p[0]>=0 else'Right';sign=1 if p[0]>=0 else-1
  hip=np.array(rig.data.bones['mixamorig6_'+side+'UpLeg'].head_local);knee=np.array(rig.data.bones['mixamorig6_'+side+'Leg'].head_local)
  axis=knee-hip;fraction=np.dot(p-hip,axis)/np.dot(axis,axis);radial=p-hip-axis*fraction
  legcoords[v.index]=[radial[0]*sign,-radial[1],fraction]
 for vertex,position in zip(mesh.vertices,positions):vertex.co=position
 mesh.update();corners=[n.vector.copy()for n in mesh.corner_normals]
 edited=set(np.flatnonzero(np.linalg.norm(positions-original,axis=1)>1e-7))
 for loop in mesh.loops:
  if loop.vertex_index in edited:corners[loop.index]=mesh.vertices[loop.vertex_index].normal.copy()
 mesh.normals_split_custom_set(corners);mesh.update()
 for name,data in [('HOTW_PANEL_REST',positions),('HOTW_PANEL_DOMAINS',domains),('HOTW_PANEL_LEG',legcoords)]:
  attribute=mesh.attributes.get(name)or mesh.attributes.new(name,'FLOAT_VECTOR','POINT');attribute.data.foreach_set('vector',data.reshape(-1))
 for slot in range(3):
  mat=obj.data.materials[slot].copy();obj.data.materials[slot]=mat;t=Nodes(mat.node_tree)
  bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
  previous=bs.inputs['Base Color'].links[0].from_socket
  old_normal=bs.inputs['Normal'].links[0].from_socket
  p=t.attr('HOTW_PANEL_REST','Vector');x,y,z=separate(t,p);ax=t.math('ABSOLUTE',x)
  torso,arm,leg=separate(t,t.attr('HOTW_PANEL_DOMAINS','Vector'));outer,forward,along_leg=separate(t,t.attr('HOTW_PANEL_LEG','Vector'))
  gray=t.node('RGBToBW','Existing cloth folds and original colored marks');t.set(gray,'Color',previous)
  grain=t.add(.78,t.mul(gray.outputs[0],.35),t.mul(t.noise(p,700,1),.10))
  dark=t.vector('SCALE',(.014,.017,.021),grain)
  height=0.;seams=[]
  if slot==0:
   # Front/back triangular shoulder yokes flow into side gussets. All masks
   # use one metric rest field, so atlas island boundaries cannot cut them.
   inner=t.add(.055,t.mul(t.math('SUBTRACT',1.53,z),.80))
   shoulder_d=t.math('SUBTRACT',ax,inner)
   yoke=t.mul(t.ramp(shoulder_d,-.0015,.0015),band(t,z,1.34,1.57,.008),t.math('SUBTRACT',1.,t.ramp(ax,.207,.230)))
   side_edge=t.add(.133,t.mul(t.ramp(z,1.12,1.37),.030))
   side_d=t.math('SUBTRACT',ax,side_edge)
   side_panel=t.mul(t.ramp(side_d,-.002,.002),band(t,z,1.105,1.390,.008),torso)
   belt=band(t,z,1.020,1.113,.0014)
   belt=t.mul(belt,torso)
   # Outside thigh reinforcement: tapered lower end and no spill into the
   # inner legs, knee fold, boot material or mirrored UV islands.
   thigh_edge=t.add(.045,t.mul(t.ramp(along_leg,.62,.88),.034),t.mul(t.math('ABSOLUTE',forward),.12))
   thigh_d=t.math('SUBTRACT',outer,thigh_edge)
   thigh_gate=t.mul(band(t,along_leg,-.30,.88,.025),band(t,z,.53,1.03,.008))
   thigh=t.mul(t.ramp(thigh_d,-.0015,.0015),thigh_gate)
   gauntlet=t.ramp(ax,.604,.606)
   panel=t.maximum(yoke,side_panel,belt,thigh,gauntlet)
   color=t.mix(panel,previous,dark,'Charcoal yoke, side gussets, waist and outer-thigh reinforcement')
   seams.extend([(shoulder_d,t.add(z,y),band(t,z,1.35,1.55)),(side_d,z,t.mul(band(t,z,1.12,1.37),torso)),(t.math('SUBTRACT',z,1.024),t.add(x,y),torso),(t.math('SUBTRACT',z,1.109),t.add(x,y),torso),(thigh_d,z,thigh_gate),(t.math('SUBTRACT',ax,.608),t.add(y,z),band(t,z,1.30,1.62))])
   # Shallow radiating reinforcement darts in each dark shoulder panel.
   darts=[]
   for slope in(.35,.65,1.0):
    distance=t.add(y,t.mul(t.math('SUBTRACT',ax,.065),slope))
    darts.append(t.mul(t.line(distance,.0008,.0005),yoke,band(t,ax,.075,.18,.008)))
   dart=t.maximum(*darts);color=t.mix(t.mul(dart,.35),color,(.06,.065,.07,1));height=t.add(height,t.mul(dart,.00020))
   front=t.math('SUBTRACT',1.,t.ramp(y,-.025,.030));back=t.ramp(y,.005,.055)
   core=t.mul(t.math('SUBTRACT',1.,t.ramp(ax,.13,.20)),band(t,z,1.08,1.47,.025),torso)
   folds=[]
   for j,(level,amplitude,width,slope)in enumerate([(1.145,.0014,.010,.02),(1.204,.0018,.014,-.07),(1.258,.0015,.013,.035),(1.320,.0018,.014,-.045),(1.377,.0010,.012,.07),(1.420,.0007,.011,-.035)]):
    curve=t.add(level,t.mul(x,slope),t.mul(t.math('SINE',t.add(t.mul(x,19),j*1.3)),.012))
    gate=t.mul(core,front,t.add(.55,t.mul(t.math('SINE',t.add(t.mul(x,13),j)),.35)))
    folds.append(t.mul(ridge(t,t.math('SUBTRACT',z,curve),width,amplitude),gate))
   for j in range(5):
    curve=t.add(1.13+j*.064,t.mul(x,(-1 if j%2 else 1)*.29),t.mul(t.math('SINE',t.add(t.mul(x,16),j)),.009))
    folds.append(t.mul(ridge(t,t.math('SUBTRACT',z,curve),.013,.00125),core,back))
   # Sleeve relief follows the arm direction, with denser compression folds
   # at the elbow/cuff and longer broken folds on the upper arm.
   sleeve=t.mul(arm,band(t,ax,.24,.68,.03))
   modulation=t.mul(t.noise(t.vector('MULTIPLY',p,(1.,3.,3.)),23,2),.020)
   phase=t.add(t.mul(ax,145),t.mul(y,27),t.mul(z,19),modulation)
   folded=t.mul(t.math('SINE',phase),.00065,sleeve)
   height=t.add(height,*folds,folded)
   # Relocate the small rear repair-shop mark above the new belt. Other
   # colored sponsor artwork and the author's mark stay in the white panels.
   from style_reference_driver import stamp
   normals=t.attr('HOTW_REFERENCE_NORMAL','Vector')
   color=stamp(t,p,normals,color,'aj-auto-color.png',(0,.14,1.178),(-1,0,0),(0,0,1),.148,.023,(0,1,0))
   rough=t.add(.76,t.mul(panel,-.08));bs.inputs['Sheen Weight'].default_value=.22
  else:
   # Re-dye the existing glove/shoe construction; retain its laces, palms,
   # perforations, folds and all existing tangent-space normal detail.
   color=t.vector('SCALE',(.015,.018,.022),t.add(.40,t.mul(gray.outputs[0],1.15)))
   rough=.67 if slot==1 else .56
   if slot==1:
    cuff=t.mul(band(t,ax,.620,.742,.015),t.math('SUBTRACT',1.,t.ramp(z,1.58,1.62)))
    for level in(.655,.695,.730):seams.append((t.math('SUBTRACT',ax,level),t.add(y,z),cuff))
    height=t.add(height,t.mul(t.noise(t.vector('MULTIPLY',p,(1.,2.,3.)),45,2),.00028))
   else:
    color=t.vector('SCALE',(.025,.028,.032),t.add(.35,t.mul(gray.outputs[0],1.2)))
    color=t.mix(t.math('SUBTRACT',1.,t.ramp(z,.017,.029)),color,(.006,.008,.010,1),'Dark charcoal uppers and black rubber sole')
    bs.inputs['Coat Weight'].default_value=.035
  groove=[];thread=[]
  for distance,along,gate in seams:
   g=t.mul(t.line(distance,.0003,.00018),gate)
   row=t.line(t.math('SUBTRACT',t.math('ABSOLUTE',distance),.0019),.00036,.0002)
   dash=t.ramp(t.math('SINE',t.mul(along,math.tau/.0044)),-.25,.20)
   st=t.mul(row,dash,gate);groove.append(g);thread.append(st)
  if groove:
   g=t.maximum(*groove);st=t.maximum(*thread)
   color=t.mix(t.mul(g,.60),color,(.006,.008,.010,1),'Recessed panel joins')
   color=t.mix(t.mul(st,.70),color,(.20,.22,.23,1),'Two sewn rows around reinforcement panels')
   height=t.add(height,t.mul(g,-.00026),t.mul(st,.00024))
  weave=t.mul(t.math('SINE',t.mul(x,4400)),t.math('SINE',t.mul(z,4400)),.000020)
  height=t.add(height,weave)
  bump=t.node('Bump','Directional cloth folds and sewn relief over retained normal map');bump.inputs['Strength'].default_value=.78;bump.inputs['Distance'].default_value=1
  t.set(bump,'Height',height);t.set(bump,'Normal',old_normal);t.set(bs,'Normal',bump.outputs[0]);t.set(bs,'Base Color',color);t.set(bs,'Roughness',rough)
  layout(mat.node_tree)
 rig.data.pose_position='POSE';rig.animation_data.action=selected;bpy.context.view_layer.update()
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'driver-panels-authoring.blend'))
 report={'source':'user-edited-source.blend','sourceSha256':hashlib.sha256((OUT/'user-edited-source.blend').read_bytes()).hexdigest(),'vertices':len(mesh.vertices),'triangles':len(mesh.loop_triangles),'topologyUnchanged':True,'weightsUnchanged':True,'bonesUnchanged':True,'uvUnchanged':True,'helmetUnchanged':True,'meshChangedVertices':len(edited),'maximumMeshDisplacementMm':float(np.linalg.norm(positions-original,axis=1).max()*1000),'textureLimit':2048,'darkPanels':['shoulder yokes','torso side gussets','waist reinforcement','outer thighs','gloves','boots'],'normalRelief':'Existing tangent normal plus directional cloth folds, recessed seams and twin stitching'}
 (OUT/'design.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)

def bake():
 bpy.ops.wm.open_mainfile(filepath=str(OUT/'driver-panels-authoring.blend'),load_ui=False,use_scripts=False)
 if bpy.context.object and bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
 obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];selected=rig.animation_data.action;rig.data.pose_position='REST'
 bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj;obj.data.uv_layers.active=obj.data.uv_layers['HOTW_UV']
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=1;scene.render.bake.margin=12;scene.render.bake.margin_type='EXTEND';scene.render.bake.use_clear=True
 maps={};mats=list(obj.data.materials);(OUT/'textures').mkdir(exist_ok=True)
 for role in('basecolor','normal','roughness'):
  image=bpy.data.images.new('HOTW panels '+role,width=2048,height=2048,alpha=False);image.colorspace_settings.name='sRGB'if role=='basecolor'else'Non-Color';saved=[];targets=[]
  for mat in mats:
   tree=mat.node_tree;t=Nodes(tree);target=t.node('TexImage','2K bake target');target.image=image;tree.nodes.active=target;targets.append((tree,target))
   if role!='normal':
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED');output=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL');saved.append((tree,output,output.inputs['Surface'].links[0].from_socket));em=t.node('Emission');socket=bs.inputs['Base Color'if role=='basecolor'else'Roughness'];value=socket.links[0].from_socket if socket.is_linked else socket.default_value
    if role=='roughness'and not socket.is_linked:value=(value,value,value,1)
    t.set(em,'Color',value);t.set(output,'Surface',em.outputs[0])
  print('BAKING PANELS',role,'2048',flush=True);bpy.ops.object.bake(type='NORMAL'if role=='normal'else'EMIT',normal_space='TANGENT')
  image.filepath_raw=str(OUT/'textures'/('driver_'+role+'.png'));image.file_format='PNG';image.save();image.pack();maps[role]=image
  for tree,output,socket in saved:
   em=output.inputs['Surface'].links[0].from_node;tree.links.new(socket,output.inputs['Surface']);tree.nodes.remove(em)
  for tree,target in targets:tree.nodes.remove(target)
 for mat in mats:
  tree=mat.node_tree;old=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED');constants={k:old.inputs[k].default_value for k in('Metallic','Coat Weight','Roughness','Sheen Weight','Specular IOR Level')};tree.nodes.clear();t=Nodes(tree);bs=t.node('BsdfPrincipled');output=t.node('OutputMaterial');t.set(output,'Surface',bs.outputs[0]);uv=t.node('UVMap');uv.uv_map='HOTW_UV'
  for key,value in constants.items():bs.inputs[key].default_value=value
  for role in('basecolor','normal','roughness'):
   tex=t.node('TexImage',role);tex.image=maps[role];t.set(tex,'Vector',uv.outputs[0])
   if role=='normal':n=t.node('NormalMap');n.uv_map='HOTW_UV';t.set(n,'Color',tex.outputs['Color']);t.set(bs,'Normal',n.outputs[0])
   else:t.set(bs,'Base Color'if role=='basecolor'else'Roughness',tex.outputs['Color'])
 rig.data.pose_position='POSE';rig.animation_data.action=selected;bpy.context.view_layer.update();bpy.data.orphans_purge(do_recursive=True);bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'driver-panels.blend'));print('PACKED 2K PANELS READY',flush=True)

def inspect():
 OUT.mkdir(parents=True,exist_ok=True)
 backup=OUT/'user-edited-source.blend'
 if not backup.exists():shutil.copy2(SOURCE,backup)
 assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==hashlib.sha256(backup.read_bytes()).hexdigest(),'User source changed; retain the backup and review the new edits explicitly'
 bpy.ops.wm.open_mainfile(filepath=str(backup),load_ui=False,use_scripts=False)
 obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];mesh=obj.data
 selected=rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None
 profile=json.loads((ASSET/'runtime-rig.json').read_text());errors={}
 for n in profile['nodes']:
  if n['authoring']:
   errors[n['name']]=float(np.max(np.abs(np.array(rig.data.bones[n['authoring']].matrix_local)-np.array(n['bind']).reshape(4,4))))
 points=np.array([v.co[:]for v in mesh.vertices]);vertex_material={i:f.material_index for f in mesh.polygons for i in f.vertices}
 mesh.calc_loop_triangles()
 report={'source':str(SOURCE),'backup':str(backup),'sha256':hashlib.sha256(backup.read_bytes()).hexdigest(),'vertices':len(points),'triangles':len(mesh.loop_triangles),'activeAction':selected,'frame':bpy.context.scene.frame_current,'bounds':[points.min(0).tolist(),points.max(0).tolist()],'boneBindErrors':errors,'materials':[m.name for m in mesh.materials],'images':[{'name':i.name,'size':list(i.size),'packed':bool(i.packed_file),'path':i.filepath}for i in bpy.data.images if i.type=='IMAGE'],'uvLayers':[u.name for u in mesh.uv_layers]}
 (OUT/'source-inspection.json').write_text(json.dumps(report,indent=2)+'\n')
 data={'positions':points.tolist(),'triangles':[list(t.vertices)for t in mesh.loop_triangles],'materials':[t.material_index for t in mesh.loop_triangles],'vertexMaterial':[vertex_material[i]for i in range(len(points))],'weights':[[[obj.vertex_groups[g.group].name,g.weight]for g in v.groups]for v in mesh.vertices],'bones':{b.name:np.array(b.matrix_local).reshape(-1).tolist()for b in rig.data.bones}}
 (OUT/'source-geometry.json').write_text(json.dumps(data,separators=(',',':')))
 print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('action',choices=['inspect','build','bake'],default='inspect',nargs='?');args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]if'--'in sys.argv else[])
 {'inspect':inspect,'build':build,'bake':bake}[args.action]()
