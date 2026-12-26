# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Reviewable white/orange suit with fitted shoulders and a woven stand collar."""
import bpy,json,sys,argparse,math,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver';OUT=ASSET/'reference-suit'
sys.path.insert(0,str(Path(__file__).parent));from material_nodes import Nodes,layout,tailoring

def smooth(a,b,v):
 x=np.clip((v-a)/(b-a),0,1);return x*x*(3-2*x)
def band(t,value,a,b,edge=.002):return t.mul(t.ramp(value,a-edge,a),t.math('SUBTRACT',1.,t.ramp(value,b,b+edge)))
def xyz(t,value):
 n=t.node('SeparateXYZ');t.set(n,0,value);return [n.outputs[k]for k in('X','Y','Z')]
def component(t,p,axis):return t.vector('DOT_PRODUCT',p,axis)

def orange_details(t,color):
 # Recolor the unbranded textile only; sponsor RGBA is layered afterwards.
 channels=t.node('SeparateColor');t.set(channels,0,color)
 r,g,b=[channels.outputs[k]for k in('Red','Green','Blue')]
 gate=t.mul(t.ramp(t.math('SUBTRACT',r,t.maximum(g,b)),.025,.14),t.math('SUBTRACT',1.,t.ramp(t.math('DIVIDE',g,t.add(r,.001)),.12,.25)))
 tint=t.vector('SCALE',(.956,.159,.00182),t.math('MINIMUM',1.08,t.add(.18,t.mul(r,1.25))))
 return t.mix(gate,color,tint,'Helmet-orange textile accents')

def fit_reviewed_shoulders(obj,rig,positions):
 # Sculpt the upper yoke in the actual driving pose, then solve each
 # displacement back through the existing linear skin into the rest mesh.
 rig.data.pose_position='POSE';rig.animation_data.action=bpy.data.actions['HOTW • Steering']
 bpy.context.scene.frame_set(50);bpy.context.view_layer.update()
 neck=np.array(rig.pose.bones['mixamorig6_Neck'].head);hips=np.array(rig.pose.bones['mixamorig6_Hips'].head)
 up=neck-hips;up/=np.linalg.norm(up)
 right=np.array(rig.pose.bones['mixamorig6_LeftArm'].head)-np.array(rig.pose.bones['mixamorig6_RightArm'].head)
 right-=up*np.dot(right,up);right/=np.linalg.norm(right)
 basis=np.array([right,np.cross(up,right),up]).T
 skin={g.index:np.array(rig.pose.bones[g.name].matrix@rig.data.bones[g.name].matrix_local.inverted())for g in obj.vertex_groups if g.name in rig.data.bones}
 body=sorted({i for face in obj.data.polygons if face.material_index==0 for i in face.vertices});changed=[];matrices={};local=[]
 for i in body:
  matrix=sum((skin[g.group]*g.weight for g in obj.data.vertices[i].groups if g.group in skin),np.zeros((4,4)));matrices[i]=matrix
  local.append(((matrix@np.r_[positions[i],1])[:3]-neck)@basis)
 local=np.array(local);stations=np.arange(.055,.281,.005);tops=[]
 for station in stations:
  mask=(abs(abs(local[:,0])-station)<.014)&(abs(local[:,1]+.015)<.075)&(local[:,2]<.085)&(local[:,2]>-.16)
  tops.append(float(np.quantile(local[mask,2],.98))if mask.any()else np.nan)
 tops=np.array(tops);tops=np.interp(stations,stations[np.isfinite(tops)],tops[np.isfinite(tops)])
 tops=np.convolve(np.pad(tops,(2,2),mode='edge'),np.array([1,2,3,2,1])/9,mode='valid')
 displacement=np.zeros(len(body));gates=np.zeros(len(body))
 for row,(i,(x,y,z))in enumerate(zip(body,local)):
  # Match a shallow, almost straight shoulder line instead of adding a
  # rounded pad. Lower the inner crest and fill the outer dip together.
  target_top=.014-.25*(abs(x)-.08);envelope=float(np.interp(abs(x),stations,tops))
  gate=smooth(.058,.095,abs(x))*(1-smooth(.18,.255,abs(x)))*smooth(-.14,-.030,z)*(1-smooth(.065,.14,abs(y+.015)))
  # The original flared nape also protruded beyond the helmet. Flatten its
  # base separately; an outer-shoulder edit cannot reach these central points.
  nape=(1-smooth(.10,.14,abs(y)))*smooth(-.04,.020,z)*(1-smooth(.065,.115,z))*(1-smooth(.060,.115,abs(x)))
  base_shift=float(np.clip(target_top-envelope,-.045,.045))*gate
  displacement[row]=min(base_shift,-.030*nape)if nape>1e-5 else base_shift;gates[row]=max(gate,nape)
 # Fair the edited height field across welded cloth seams. Smoothing in the
 # pose's vertical axis avoids shrinking the arm or shifting its contact.
 keys={};weld={};members={};lookup={i:row for row,i in enumerate(body)}
 for row,i in enumerate(body):
  key=keys.setdefault(tuple(np.round(positions[i],5)),len(keys));weld[i]=key;members.setdefault(key,[]).append(row)
 adjacency={key:set()for key in members}
 for face in obj.data.polygons:
  if face.material_index!=0:continue
  ids=list(face.vertices)
  for a,b in zip(ids,ids[1:]+ids[:1]):
   if a in weld and b in weld and weld[a]!=weld[b]:adjacency[weld[a]].add(weld[b]);adjacency[weld[b]].add(weld[a])
 for iteration in range(3):
  heights=local[:,2]+displacement;average={key:float(np.mean(heights[rows]))for key,rows in members.items()};next_delta=displacement.copy()
  for key,rows in members.items():
   near=adjacency[key]
   if not near:continue
   desired=float(np.mean([average[n]for n in near]))
   for row in rows:next_delta[row]+=.25*gates[row]*(desired-heights[row])
  displacement=next_delta
 for row,i in enumerate(body):
  if abs(displacement[row])<1e-6:continue
  positions[i]+=np.linalg.solve(matrices[i][:3,:3],up*displacement[row]);changed.append(i)
 rig.data.pose_position='REST';bpy.context.view_layer.update()
 return changed

def stamp(t,p,normals,color,image,center,u,v,width,height,facing):
 # Keep glyphs readable on either side; a reflected projector basis mirrors
 # the image even when the PNG itself has the correct orientation.
 if Vector(u).cross(Vector(v)).dot(Vector(facing))<0:v=tuple(-q for q in v)
 local=t.vector('SUBTRACT',p,center);x=component(t,local,u);y=component(t,local,v)
 combine=t.node('CombineXYZ');t.set(combine,'X',t.add(.5,t.math('DIVIDE',x,width)));t.set(combine,'Y',t.add(.5,t.math('DIVIDE',y,height)))
 node=t.node('TexImage','Original-color mark • '+image);node.image=bpy.data.images.load(str(OUT/'decals'/image),check_existing=True);node.image.colorspace_settings.name='sRGB';node.extension='CLIP';t.set(node,'Vector',combine.outputs[0])
 gate=t.mul(t.ramp(component(t,normals,facing),.15,.45),band(t,component(t,local,facing),-.10,.07,.005))
 return t.mix(t.mul(node.outputs['Alpha'],gate),color,node.outputs['Color'],'Original logo RGB with alpha and outside keyline')
def build():
 bpy.ops.wm.open_mainfile(filepath=str(ASSET/'driver-final.blend'),load_ui=False,use_scripts=False)
 obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];rig.data.pose_position='REST';bpy.context.view_layer.update();mesh=obj.data
 original=np.array([list(v.co)for v in mesh.vertices]);positions=original.copy();groups={g.index:g.name for g in obj.vertex_groups}
 profile=json.loads((ASSET/'runtime-rig.json').read_text());nodes={n['name']:np.array(n['bind']).reshape(4,4)for n in profile['nodes']}
 cuff_data=np.zeros((len(mesh.vertices),3));cuff_side=np.zeros(len(mesh.vertices));glove_assign={};native={i for f in mesh.polygons if f.material_index<3 for i in f.vertices}
 # Use a flared gauntlet over the existing sleeve. No extra overlapping skin,
 # new topology, or weight transfer is needed for the longer glove cuff.
 for side,sign in(('L',1),('R',-1)):
  wrist=nodes['hand.'+side][:3,3];elbow=nodes['forearm.'+side][:3,3];axis=elbow-wrist;axis/=np.linalg.norm(axis)
  palm=nodes['hand.'+side][:3,:3]@np.array(profile['calibration'][side.lower()]['handOffset']).reshape(3,3).T
  for i in native:
   if original[i,0]*sign<.40:continue
   rel=original[i]-wrist;along=np.dot(rel,axis);radial=rel-axis*along
   if -.23<along<.15 and np.linalg.norm(radial)<.13:
    cuff_data[i]=[np.dot(rel,palm[:,0]),along,np.dot(rel,-palm[:,2])];cuff_side[i]=sign
    gate=smooth(.005,.025,along)*(1-smooth(.105,.14,along))
    width=.034+.014*np.clip(along/.115,0,1);depth=.026+.010*np.clip(along/.115,0,1)
    rx,rz=np.dot(radial,palm[:,0]),np.dot(radial,-palm[:,2]);ellipse=np.sqrt((rx/width)**2+(rz/depth)**2)
    structured=radial/max(ellipse,1e-6);positions[i]=wrist+axis*along+radial*(1-gate*.78)+structured*gate*.78
    if 0<along<.115:glove_assign[i]=True
 # Soften the liner's pinched silhouette into a continuous neck underneath
 # a white stand collar; retain the existing skin and helmet attachment.
 neck=nodes['neck'][:3,3];head=nodes['head'][:3,3]
 for i in native:
  p=positions[i];fraction=np.clip((p[2]-neck[2])/(head[2]-neck[2]),0,1);axis=neck+(head-neck)*fraction;radial=p[:2]-axis[:2];r=np.linalg.norm(radial)
  gate=smooth(neck[2]-.025,neck[2]+.015,p[2])
  if r<.095 and p[2]>neck[2]-.025 and r>.002:
   desired=.047-.003*fraction;positions[i,:2]=axis[:2]+radial*((1-gate)+gate*desired/r)
 shoulder_vertices=fit_reviewed_shoulders(obj,rig,positions)
 # The native front collar was an open folded ribbon. Keep that underlayer
 # inside the new continuous lining instead of leaving its loose flap exposed.
 for i in native:
  p=positions[i];blend=np.clip((p[2]-neck[2])/(head[2]-neck[2]),0,1);axis=neck+(head-neck)*blend;radial=p[:2]-axis[:2];radius=np.linalg.norm(radial)
  gate=smooth(1.525,1.548,p[2])*(1-smooth(.075,.095,radius))
  if gate>0 and radius>.025:positions[i,:2]=axis[:2]+radial*((1-gate)+gate*.025/radius)
 # Lower the complete rigid shell, visor and fittings together. Joint binds,
 # head controls and the animation clips remain exactly as approved.
 helmet={i for face in mesh.polygons if face.material_index>=3 for i in face.vertices}
 for i in helmet:positions[i,2]-=.024
 for v,p in zip(mesh.vertices,positions):v.co=Vector(p)
 for face in mesh.polygons:
  if face.material_index!=0:continue
  if sum(i in glove_assign for i in face.vertices)>len(face.vertices)/2:face.material_index=1
 # Pants and boots shared a material in the source. Use physical connected
 # surfaces to keep the trouser hem white instead of dyeing it shoe-red.
 keys={};weld=[]
 for p in original:weld.append(keys.setdefault(tuple(np.round(p,5)),len(keys)))
 parents=list(range(len(keys)))
 def root(i):
  while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
  return i
 for face in mesh.polygons:
  ids=list(face.vertices)
  for a,b in zip(ids,ids[1:]+ids[:1]):parents[root(weld[a])]=root(weld[b])
 sole_components={root(weld[i])for i in native if original[i,2]<.025}
 for face in mesh.polygons:
  if face.material_index==2 and root(weld[face.vertices[0]])not in sole_components:face.material_index=0
 for name,values in(('HOTW_REFERENCE_REST',positions),('HOTW_REFERENCE_DELTA',positions-original),('HOTW_REFERENCE_GLOVE',cuff_data)):
  attr=mesh.attributes.get(name)or mesh.attributes.new(name,'FLOAT_VECTOR','POINT');attr.data.foreach_set('vector',values.reshape(-1))
 mesh.update()
 # The imported split normals describe the old shoulder slope. Refresh only
 # edited cloth corners so highlights agree with the new garment surface.
 edited=set(shoulder_vertices);corners=[n.vector.copy()for n in mesh.corner_normals]
 for loop in mesh.loops:
  if loop.vertex_index in edited:corners[loop.index]=mesh.vertices[loop.vertex_index].normal.copy()
 mesh.normals_split_custom_set(corners);mesh.update()
 attr=mesh.attributes.get('HOTW_REFERENCE_NORMAL')or mesh.attributes.new('HOTW_REFERENCE_NORMAL','FLOAT_VECTOR','POINT');attr.data.foreach_set('vector',[x for v in mesh.vertices for x in v.normal])
 from complete_reference_collar import add_lining
 lining_vertices=add_lining(obj,rig,OUT);mesh=obj.data
 orange=(.956,.159,.00182,1);black=(.018,.020,.023,1);white=(.76,.77,.765,1)
 for slot,kind in enumerate(('Body','Gloves','Shoes','HelmetExtra','HelmetBody','HelmetGlass')):
  mat=bpy.data.materials.new('HOTW_Reference_'+kind);mat.use_nodes=True;obj.data.materials[slot]=mat;mat.node_tree.nodes.clear();t=Nodes(mat.node_tree);bs=t.node('BsdfPrincipled',kind);output=t.node('OutputMaterial');t.set(output,'Surface',bs.outputs[0])
  p=t.attr('HOTW_REFERENCE_REST','Vector');normal=t.attr('HOTW_REFERENCE_NORMAL','Vector');x,y,z=xyz(t,p);ax=t.math('ABSOLUTE',x)
  height=0.;rough=.72;metal=0.;coat=0.;color=white
  if slot<3:
   uv=t.node('UVMap');uv.uv_map='SOURCE_UV';tex=t.node('TexImage','Single registered textile source');tex.image=bpy.data.images.load(str(OUT/'cloth-source.png'),check_existing=True);t.set(tex,'Vector',uv.outputs['UV']);color=orange_details(t,tex.outputs['Color'])
   gray=t.node('RGBToBW');t.set(gray,'Color',color)
   # Keep broad folds in the cloth source. Relief is deliberately restrained;
   # there is no second wrinkle projection or retained old normal atlas.
   height=t.add(t.mul(gray.outputs[0],.00032),t.mul(t.noise(p,400,1),.000018))
  if slot==0:
   torso=t.math('SUBTRACT',1.,t.ramp(ax,.17,.22));front=t.math('SUBTRACT',1.,t.ramp(y,-.02,.015));back=t.ramp(y,.025,.065);seams=[]
   # Chest/back dark piping follows the reference's horizontal yoke and its
   # short downward side sections. The suit remains white below the layers.
   upper=t.add(1.365,t.mul(t.ramp(ax,.12,.18),-.04));lower=1.105
   pipe=t.maximum(t.mul(t.line(t.math('SUBTRACT',z,upper),.0020),torso),t.mul(t.line(t.math('SUBTRACT',z,lower),.0015),torso),t.mul(t.line(t.math('SUBTRACT',z,lower-.026),.0013),torso))
   pipe=t.mul(pipe,t.maximum(front,back));color=t.mix(pipe,color,black,'Fine black chest/waist piping');height=t.add(height,t.mul(pipe,.00012))
   seams.append((x,z,t.mul(front,band(t,z,.94,1.50),torso)))
   for boundary in(.107,.15):seams.append((t.math('SUBTRACT',ax,boundary),z,t.mul(band(t,z,.26,.91),t.ramp(ax,.055,.075))))
   seams.append((t.math('SUBTRACT',z,1.485),x,t.mul(torso,t.maximum(front,back))))
   for distance,along,gate in seams:
    groove,thread=tailoring(t,distance,along,gate,.0025);color=t.mix(t.mul(groove,.2),color,(.31,.32,.32,1));color=t.mix(t.mul(thread,.4),color,(.87,.88,.86,1));height=t.add(height,t.mul(thread,.00012),t.mul(groove,-.00010))
   # Shoulder cloth stays continuous; the former strap-like panels are gone.
   # White stand collar, black soft liner above it, a fine top seam.
   collar=t.mul(t.math('SUBTRACT',1.,t.ramp(ax,.07,.10)),t.ramp(z,1.50,1.515));liner=t.mul(collar,t.ramp(z,1.580,1.587))
   warp=t.math('SINE',t.mul(x,math.tau*650));weft=t.math('SINE',t.mul(z,math.tau*650));weave=t.mul(warp,weft)
   folds=t.noise(t.vector('MULTIPLY',p,(1.,1.,2.8)),48,2)
   cloth_shade=t.add(.87,t.mul(folds,.16),t.mul(weave,.045),t.mul(t.noise(p,530,1),.05))
   collar_cloth=t.vector('SCALE',white[:3],cloth_shade)
   color=t.mix(collar,color,collar_cloth,'Woven collar with continuous cloth detail');color=t.mix(liner,color,t.vector('SCALE',(.05,.055,.06),cloth_shade),'Textured soft balaclava beneath helmet')
   height=t.add(height,t.mul(collar,t.add(t.mul(weave,.00006),t.mul(folds,.00016))))
   color=t.mix(t.mul(collar,t.line(t.math('SUBTRACT',z,1.575),.0008)),color,(.36,.37,.36,1))
   groove,thread=tailoring(t,t.math('SUBTRACT',z,1.542),x,collar,.0013)
   color=t.mix(t.mul(groove,.22),color,(.30,.31,.30,1));color=t.mix(t.mul(thread,.48),color,(.87,.88,.86,1));height=t.add(height,t.mul(thread,.00012))
   color=stamp(t,p,normal,color,'author-color.png',(0,-.14,1.270),(1,0,0),(0,0,1),.158,.086,(0,-1,0))
   color=stamp(t,p,normal,color,'author-color.png',(0,.14,1.285),(-1,0,0),(0,0,1),.151,.082,(0,1,0))
   color=stamp(t,p,normal,color,'nomi-color.png',(-.085,-.14,1.416),(1,0,0),(0,0,1),.095,.025,(0,-1,0))
   color=stamp(t,p,normal,color,'apex-color.png',(.107,-.14,1.410),(1,0,0),(0,0,1),.047,.047,(0,-1,0))
   color=stamp(t,p,normal,color,'gripall-color.png',(0,.14,1.455),(-1,0,0),(0,0,1),.115,.041,(0,1,0))
   color=stamp(t,p,normal,color,'aj-auto-color.png',(0,.14,1.052),(-1,0,0),(0,0,1),.148,.023,(0,1,0))
   color=stamp(t,p,normal,color,'clockwise-color.png',(0,-.14,1.145),(1,0,0),(0,0,1),.120,.029,(0,-1,0))
   color=stamp(t,p,normal,color,'folk-color.png',(.360,-.075,1.475),(1,0,0),(0,0,1),.100,.050,(0,-1,0))
   color=stamp(t,p,normal,color,'etk-color.png',(-.365,-.075,1.475),(-1,0,0),(0,0,1),.082,.051,(0,-1,0))
   rough=.76;bs.inputs['Sheen Weight'].default_value=.22
  elif slot==1:
   gx,gv,gw=xyz(t,t.attr('HOTW_REFERENCE_GLOVE','Vector'));cuff=band(t,gv,-.012,.14);color=t.mix(cuff,color,white,'Long white gauntlet')
   outer=t.line(t.math('SUBTRACT',gv,.115),.0015);curve=t.add(.070,t.mul(t.math('ABSOLUTE',gx),.18));edge=t.line(t.math('SUBTRACT',gv,curve),.0009)
   color=t.mix(outer,color,black);color=t.mix(t.mul(cuff,edge),color,orange)
   # Leave the cuff white: no black rectangular insert or red border.
   rough=.63
  elif slot==2:
   # Orange leather upper matches the helmet; retain native boot construction.
   source=t.node('TexImage','Registered native red leather construction');source.image=bpy.data.images.load(str(ASSET/'Ch20_1001_Diffuse.png'),check_existing=True);t.set(source,'Vector',uv.outputs['UV'])
   channels=t.node('SeparateColor');t.set(channels,0,source.outputs['Color']);r,g,b=[channels.outputs[k]for k in('Red','Green','Blue')];red_area=t.ramp(t.math('SUBTRACT',r,t.maximum(g,b)),.025,.16)
   leather=t.mix(t.ramp(r,.08,.75),(.26,.025,.0007,1),orange);color=t.mix(red_area,color,leather,'Helmet-orange leather uppers')
   color=t.mix(t.math('SUBTRACT',1.,t.ramp(z,.017,.026)),color,(.018,.020,.021,1),'Black rubber outsole')
   rough=.48;coat=.08
  elif slot==4:
   # Reuse only the approved helmet's registered charcoal/orange paint.
   # Its atlas never contributes fabric, folds, or normals to the new suit.
   uv=t.node('UVMap');uv.uv_map='HOTW_UV';paint=t.node('TexImage','Approved HOTW helmet paint');paint.image=bpy.data.images.load(str(ASSET/'textures/driver_basecolor.png'),check_existing=True);t.set(paint,'Vector',uv.outputs['UV']);color=orange_details(t,paint.outputs['Color']);rough=.21;coat=.65
  elif slot==3:color=(.22,.24,.25,1);metal=.85;rough=.26
  else:
   # Reflective cyan/teal visor rather than a painted old visor silhouette.
   color=t.mix(t.ramp(z,1.665,1.765),(.012,.075,.13,1),(.025,.43,.46,1));metal=.88;rough=.13;coat=.85
  t.set(bs,'Base Color',color);t.set(bs,'Roughness',rough);bs.inputs['Metallic'].default_value=metal;bs.inputs['Coat Weight'].default_value=coat;bs.inputs['Specular IOR Level'].default_value=.35
  if slot<3:
   bump=t.node('Bump','Fine cloth / leather relief');bump.inputs['Strength'].default_value=.28;bump.inputs['Distance'].default_value=1.;t.set(bump,'Height',height);t.set(bs,'Normal',bump.outputs[0])
  layout(mat.node_tree)
 # Store a standing presentation pose as well as all eight driving motions.
 rig.data.pose_position='POSE';grip={b.name:b.rotation_quaternion.copy()for b in rig.pose.bones};rig.animation_data.action=None
 for b in rig.pose.bones:b.matrix_basis.identity()
 bpy.context.view_layer.update()
 # The previous display pose left the head in its backward tilted bind
 # orientation. Correct that standing pose while retaining driving clips.
 head_pb=rig.pose.bones['mixamorig6_Head'];head_pose=head_pb.matrix.copy();pivot=head_pose.translation
 head_pb.matrix=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(10),4,'X')@Matrix.Translation(-pivot)@head_pose
 bpy.context.view_layer.update()
 for side,sign in(('Left',1),('Right',-1)):
  pb=rig.pose.bones['mixamorig6_'+side+'Arm'];rest=pb.bone.matrix_local.copy();pivot=rest.translation
  pb.matrix=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(72*sign),4,'Y')@Matrix.Translation(-pivot)@rest
 bpy.context.view_layer.update()
 for b in rig.pose.bones:
  if 'Hand'in b.name and any(d in b.name for d in('Thumb','Index','Middle','Ring','Pinky')):b.rotation_mode='QUATERNION';b.rotation_quaternion=Quaternion().slerp(grip[b.name],.20)
 action=bpy.data.actions.new('Reference • Standing');action.use_fake_user=True;rig.animation_data.action=action
 for pb in rig.pose.bones:
  pb.keyframe_insert('location',frame=1);pb.keyframe_insert('rotation_quaternion',frame=1);pb.keyframe_insert('scale',frame=1)
 bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 from limit_humanoid_textures import limit_images
 bpy.data.orphans_purge(do_recursive=True);limit_images();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'driver-reference-authoring.blend'))
 report={'source':'../driver-final.blend','maximumTextureSize':2048,'nativeVertexCount':len(mesh.vertices),'topologyUnchanged':True,'weightsUnchanged':True,'geometryChanges':['Long structured gauntlet','Smooth native neck liner beneath a stand collar','Straightened shoulder yoke; inner crest lowered and outer dip filled','Complete helmet lowered 24 mm'],'shoulderEditedVertices':len(shoulder_vertices),'shoulderShape':'Shallow straight line, without a rounded raised pad','helmetVerticalOffsetMetres':-.024,'wovenCollar':True,'accentColorSRGB':[250,111,6],'generatedCloth':'cloth-source.png','gameMarks':['NOMI','APEX','Gripall','FOLK','ETK','Clockwise','AJ Auto Repairs'],'originalLogoColors':True,'whiteLogoBlackOutlines':True,'authorLogo':'Original white supplied 1M logo with black outside keyline','shoeMarks':False,'shoulderPanels':False,'gloveWristPanel':False,'standingHeadPitchDegrees':10,'drivingClipsUnchanged':True,'helmetPaint':'Approved HOTW charcoal/orange atlas; red trim changed to matching orange','notes':'Reference reconstruction from supplied photographs, not the original texture files.'}
 report.update(nativeVertexCount=len(original),meshVertexCount=len(mesh.vertices),topologyUnchanged=False,originalBodyTopologyUnchanged=True,addedNeckLiningVertices=lining_vertices,neckUnderlayer='Native open ribbon tucked beneath a continuous woven lining',shoulderShape='Natural descending shoulder curve, gentle rise to neck and rounded outer cap',maximumRestEditMetres=float(np.linalg.norm(positions-original,axis=1).max()))
 (OUT/'design.json').write_text(json.dumps(report,indent=2)+'\n');print('REFERENCE MATERIALS READY',flush=True)

def bake():
 bpy.ops.wm.open_mainfile(filepath=str(OUT/'driver-reference-authoring.blend'),load_ui=False,use_scripts=False);obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];rig.data.pose_position='REST'
 bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj;obj.data.uv_layers.active=obj.data.uv_layers['HOTW_UV']
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=1;scene.render.bake.margin=12;scene.render.bake.margin_type='EXTEND';scene.render.bake.use_clear=True
 maps={};mats=list(obj.data.materials);(OUT/'textures').mkdir(exist_ok=True)
 for role in('basecolor','normal','roughness','ao'):
  factor=2 if role=='basecolor'else 1;resolution=2048*factor
  image=bpy.data.images.new('Reference '+role,width=resolution,height=resolution,alpha=False);image.colorspace_settings.name='sRGB'if role=='basecolor'else'Non-Color';saved=[];targets=[]
  for mat in mats:
   tree=mat.node_tree;t=Nodes(tree);target=t.node('TexImage','Final 2K bake target');target.image=image;tree.nodes.active=target;targets.append((tree,target))
   if role in('basecolor','roughness'):
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED');output=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL');saved.append((tree,output,output.inputs['Surface'].links[0].from_socket));em=t.node('Emission');socket=bs.inputs['Base Color'if role=='basecolor'else'Roughness'];value=socket.links[0].from_socket if socket.is_linked else socket.default_value
    if role=='roughness'and not socket.is_linked:value=(value,value,value,1)
    t.set(em,'Color',value);t.set(output,'Surface',em.outputs[0])
  scene.cycles.samples=8 if role=='ao'else 1;print('BAKING REFERENCE',role,flush=True);bpy.ops.object.bake(type='NORMAL'if role=='normal'else'AO'if role=='ao'else'EMIT',normal_space='TANGENT')
  if factor>1:
   pixels=np.empty(resolution*resolution*4,dtype=np.float32);image.pixels.foreach_get(pixels);filtered=pixels.reshape(2048,factor,2048,factor,4).mean(axis=(1,3));del pixels
   image.scale(2048,2048);image.pixels.foreach_set(filtered.reshape(-1));image.update()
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
 rig.data.pose_position='POSE';bpy.data.orphans_purge(do_recursive=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'driver-reference.blend'));print('REFERENCE PBR READY',flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('action',choices=['build','bake']);args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]if'--'in sys.argv else[])
 build()if args.action=='build'else bake()
