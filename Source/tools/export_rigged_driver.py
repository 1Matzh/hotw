# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Export one shared AC skeleton, original skin weights and steering clip to Collada.
Offline only. Matrix serialization follows COLLADA row-major text convention.
"""
import bpy, sys, json
import numpy as np
import xml.etree.ElementTree as E
from pathlib import Path
from mathutils import Matrix
sys.path.insert(0,str(Path(__file__).parent))
from ac_wheel_reference import wheel_reference
root=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(root/'experiments/ac_driver/arms_animated.blend'))
rig=bpy.data.objects['hotw_ac_driver']; scene=bpy.context.scene
bones=list(rig.data.bones); ids={b.name:'joint_'+str(i) for i,b in enumerate(bones)}
center,basis,radius,_=wheel_reference()
transform=np.eye(4)
transform[:3,:3]=np.array([[-1,0,0],[0,0,1],[0,1,0]])@basis.T*(.19/radius)
transform[:3,3]=-transform[:3,:3]@center
T=Matrix(transform.tolist())
ns='http://www.collada.org/2005/11/COLLADASchema'; E.register_namespace('',ns)
def el(parent,tag,text=None,**attrs):
    n=E.SubElement(parent,'{'+ns+'}'+tag,attrs)
    if text is not None: n.text=str(text)
    return n
def numbers(values): return ' '.join(f'{float(v):.9g}' for v in values)
def flat(m): return [v for row in m for v in row]
def source(parent,name,values,stride,params,kind='float'):
    n=el(parent,'source',id=name)
    el(n,kind+'_array',numbers(values) if kind=='float' else ' '.join(values),id=name+'_array',count=str(len(values)))
    a=el(el(n,'technique_common'),'accessor',source='#'+name+'_array',count=str(len(values)//stride),stride=str(stride))
    for p,t in params: el(a,'param',name=p,type=t)
doc=E.Element('{'+ns+'}COLLADA',version='1.4.1')
a=el(doc,'asset'); el(a,'created','2026-09-23T00:00:00Z'); el(a,'modified','2026-09-23T00:00:00Z')
el(a,'unit',name='meter',meter='1'); el(a,'up_axis','Z_UP')
effects=el(doc,'library_effects'); materials=el(doc,'library_materials')
for name in ('hotw_gloves','hotw_sleeves'):
    f=el(effects,'effect',id=name+'_fx'); tech=el(el(f,'profile_COMMON'),'technique',sid='common')
    el(el(el(tech,'phong'),'diffuse'),'color','1 1 1 1')
    el(el(materials,'material',id=name,name=name),'instance_effect',url='#'+name+'_fx')
geos=el(doc,'library_geometries'); controllers=el(doc,'library_controllers')
visual=el(el(doc,'library_visual_scenes'),'visual_scene',id='Scene',name='Scene')
arm=el(visual,'node',id='driverRig',name='driverRig')
joint_nodes={}
for b in bones:
    parent=joint_nodes[b.parent.name] if b.parent else arm
    node=el(parent,'node',id=ids[b.name],sid=ids[b.name],name=ids[b.name],type='JOINT')
    local=b.parent.matrix_local.inverted()@b.matrix_local if b.parent else T@b.matrix_local
    el(node,'matrix',numbers(flat(local)),sid='transform'); joint_nodes[b.name]=node
mesh_data=[]
for obj in sorted((o for o in scene.objects if o.type=='MESH'),key=lambda o:o.name):
    mesh=obj.data; mesh.calc_loop_triangles()
    name='rig_'+obj.name+'0'; mat='hotw_gloves' if 'gloves' in obj.name else 'hotw_sleeves'
    geo=el(geos,'geometry',id=name,name=name); g=el(geo,'mesh')
    points=[T@v.co for v in mesh.vertices]
    source(g,name+'_pos',[v for p in points for v in p],3,[(k,'float') for k in 'XYZ'])
    normalMatrix=T.to_3x3().inverted().transposed()
    normals=[(normalMatrix@v.normal).normalized() for v in mesh.vertices]
    source(g,name+'_norm',[v for n in normals for v in n],3,[(k,'float') for k in 'XYZ'])
    source(g,name+'_uv',[v for loop in mesh.uv_layers.active.data for v in loop.uv],2,[('S','float'),('T','float')])
    el(el(g,'vertices',id=name+'_verts'),'input',semantic='POSITION',source='#'+name+'_pos')
    tri=el(g,'triangles',count=str(len(mesh.loop_triangles)),material=mat)
    for semantic,suffix,offset in [('VERTEX','verts',0),('NORMAL','norm',1),('TEXCOORD','uv',2)]:
        attrs=dict(semantic=semantic,source='#'+name+'_'+suffix,offset=str(offset))
        if semantic=='TEXCOORD': attrs['set']='0'
        el(tri,'input',**attrs)
    indices=[]
    for triangle in mesh.loop_triangles:
        for vertex,loop in zip(triangle.vertices,triangle.loops): indices.extend([vertex,vertex,loop])
    el(tri,'p',' '.join(map(str,indices)))
    skin=el(el(controllers,'controller',id=name+'_skin'),'skin',source='#'+name)
    el(skin,'bind_shape_matrix',numbers(flat(Matrix.Identity(4))))
    source(skin,name+'_joints',[ids[b.name] for b in bones],1,[('JOINT','Name')],'Name')
    inverse=[(T@b.matrix_local).inverted() for b in bones]
    source(skin,name+'_binds',[v for m in inverse for v in flat(m)],16,[('TRANSFORM','float4x4')])
    groups={g.index:next(i for i,b in enumerate(bones) if b.name==g.name) for g in obj.vertex_groups if g.name in ids}
    weights=[]; pairs=[]; counts=[]; influences=[]
    for v in mesh.vertices:
        entries=[(groups[g.group],g.weight) for g in v.groups if g.group in groups and g.weight>0]
        assert abs(sum(w for _,w in entries)-1)<.002
        total=sum(w for _,w in entries); entries=[(j,w/total) for j,w in entries]
        influences.append(entries); counts.append(len(entries))
        for joint,weight in entries:
            pairs.extend([joint,len(weights)]); weights.append(weight)
    source(skin,name+'_weights',weights,1,[('WEIGHT','float')])
    joints=el(skin,'joints')
    el(joints,'input',semantic='JOINT',source='#'+name+'_joints')
    el(joints,'input',semantic='INV_BIND_MATRIX',source='#'+name+'_binds')
    vw=el(skin,'vertex_weights',count=str(len(counts)))
    el(vw,'input',semantic='JOINT',source='#'+name+'_joints',offset='0')
    el(vw,'input',semantic='WEIGHT',source='#'+name+'_weights',offset='1')
    el(vw,'vcount',' '.join(map(str,counts))); el(vw,'v',' '.join(map(str,pairs)))
    inst=el(el(visual,'node',id=name+'_node',name=name),'instance_controller',url='#'+name+'_skin')
    for b in bones:
        if not b.parent: el(inst,'skeleton','#'+ids[b.name])
    el(el(el(inst,'bind_material'),'technique_common'),'instance_material',symbol=mat,target='#'+mat)
    mesh_data.append((obj,points,inverse,influences))
poses={b.name:[] for b in bones}; max_error=0; source_grip_angles=[]
for frame in range(1,101):
    scene.frame_set(frame)
    hand=np.array(rig.pose.bones['DRIVER:RIG_HAND_R'].matrix.translation)-center
    source_grip_angles.append(float(np.arctan2(hand@basis[:,1],hand@basis[:,0])))
    for b in bones:
        pb=rig.pose.bones[b.name]
        local=pb.parent.matrix.inverted()@pb.matrix if pb.parent else T@pb.matrix
        poses[b.name].extend(flat(local))
    if frame in (1,50,100):
        for obj,points,inverse,influences in mesh_data:
            evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); mesh=evaluated.to_mesh()
            for i,point in enumerate(points):
                predicted=sum((np.array(T@rig.pose.bones[bones[j].name].matrix@inverse[j]@point)*w for j,w in influences[i]),np.zeros(3))
                max_error=max(max_error,float(np.linalg.norm(predicted-np.array(T@mesh.vertices[i].co))))
            evaluated.to_mesh_clear()
assert max_error<.0001,max_error
animations=el(doc,'library_animations')
for b in bones:
    name=ids[b.name]+'_anim'; anim=el(animations,'animation',id=name)
    source(anim,name+'_time',[i/30 for i in range(100)],1,[('TIME','float')])
    source(anim,name+'_pose',poses[b.name],16,[('TRANSFORM','float4x4')])
    source(anim,name+'_interp',['LINEAR']*100,1,[('INTERPOLATION','Name')],'Name')
    sampler=el(anim,'sampler',id=name+'_sampler')
    for semantic,suffix in [('INPUT','time'),('OUTPUT','pose'),('INTERPOLATION','interp')]:
        el(sampler,'input',semantic=semantic,source='#'+name+'_'+suffix)
    el(anim,'channel',source='#'+name+'_sampler',target=ids[b.name]+'/transform')
clip=el(el(doc,'library_animation_clips'),'animation_clip',id='hotw_steer',name='hotw_steer',start='0',end=str(99/30))
for b in bones: el(clip,'instance_animation',url='#'+ids[b.name]+'_anim')
el(el(doc,'scene'),'instance_visual_scene',url='#Scene')
output=root/'mod/hotw/rigged/driver.dae'; output.parent.mkdir(exist_ok=True)
E.ElementTree(doc).write(output,encoding='utf-8',xml_declaration=True)
report={'bones':len(bones),'frames':100,'max_skin_error_m':max_error,'bone_names':ids,'source':'arms_animated.blend','clip':'hotw_steer'}
grip_degrees=np.degrees(np.unwrap(source_grip_angles))
degrees_per_frame=float(np.median(np.diff(grip_degrees[46:53])))
assert 2 < abs(degrees_per_frame) < 15
(output.parent/'steering.json').write_text(json.dumps({'neutral_frame':50,'frame_count':100,'degrees_per_frame':degrees_per_frame,'clip':'hotw_steer','note':'Central source wrist trajectory calibration; clamp at clip endpoints.'}))
(root/'experiments/ac_driver/rigged_export.json').write_text(json.dumps(report,indent=2))
print('RIGGED_EXPORT',json.dumps({k:v for k,v in report.items() if k!='bone_names'}))

from prepare_eye_rig import ensure_shared
ensure_shared()
