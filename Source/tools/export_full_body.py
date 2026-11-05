# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Add the complete local driver mesh to the existing, verified steering rig.

Uses the same source coordinates and inverse binds as the arms exporter. Does
not require Blender, modify the released rig, or remove triangles at arm seams.
"""
from pathlib import Path
import json
import shutil
import xml.etree.ElementTree as E
import numpy as np
from read_kn5 import read
from ac_wheel_reference import wheel_reference
from neck_cover import build_cover
from leg_skin import calf_skin

root=Path(__file__).resolve().parents[1]
ns='http://www.collada.org/2005/11/COLLADASchema'
E.register_namespace('',ns)
q=lambda name:'{'+ns+'}'+name
tree=E.parse(root/'mod/hotw/rigged/driver.dae')
doc=tree.getroot()
model=read(root/'assets/ac_sdk/driver.kn5')
meta=json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())
ids={b['name']:b['id'] for b in meta['bones']}
center,basis,radius,_=wheel_reference()
conversion=np.array([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]])
transform=np.eye(4)
transform[:3,:3]=np.array([[-1,0,0],[0,0,1],[0,1,0]])@basis.T*(.19/radius)
transform[:3,3]=-transform[:3,:3]@center
transform=transform@conversion
nodes={n['name']:n for n in model['nodes'] if n['kind']==1}
binds={}
world={}
for n in model['nodes']:
    local=np.array(n['matrix']).reshape(4,4).T if n['kind']==1 else np.eye(4)
    world[n['name']]=world.get(n['parent'],np.eye(4))@local
    for b in n.get('bones',[]):
        binds[b['name']]=np.linalg.inv(np.array(b['inverse_bind']).reshape(4,4).T)

def el(parent,tag,text=None,**attrs):
    n=E.SubElement(parent,q(tag),attrs)
    if text is not None:n.text=str(text)
    return n
def nums(values):return ' '.join(f'{float(v):.9g}' for v in values)
def source(parent,name,values,stride,params,kind='float'):
    n=el(parent,'source',id=name)
    el(n,kind+'_array',nums(values) if kind=='float' else ' '.join(values),id=name+'_array',count=str(len(values)))
    a=el(el(n,'technique_common'),'accessor',source='#'+name+'_array',count=str(len(values)//stride),stride=str(stride))
    for p,t in params:el(a,'param',name=p,type=t)
geos=doc.find(q('library_geometries')); controllers=doc.find(q('library_controllers'))
visual=doc.find('.//'+q('visual_scene'))
# Replace the cut sleeve mesh with a complete, seam-preserving suit partition.
for container in (geos,controllers,visual):
    for child in list(container):
        if child.get('id','').startswith(('rig_hotw_ac_sleeves','rig_hotw_ac_gloves')):container.remove(child)
materials={}
report={'meshes':[],'source':'assets/ac_sdk/driver.kn5','armSeamTrianglesDropped':0}
neutral={}
clip_ids={element.get('id'):element for element in doc.iter() if element.get('id')}
for bone in meta['bones']:
    local=np.fromstring(clip_ids[bone['id']+'_anim_pose_array'].text,sep=' ').reshape(-1,4,4)[meta['neutral']-1]
    neutral[bone['name']]=(neutral[meta['bones'][bone['parent']-1]['name']]@local) if bone['parent'] else local
report['calfSkin']={'method':'linear axial stretch using existing shin/foot nodes; ankle twist only at cuff; authored neutral preserved','footNodeRole':'calf_extension','vertices':0,'newBones':0}

def export_mesh(node,indices,name,material):
    if not indices:return
    used=sorted(set(indices)); remap={old:new for new,old in enumerate(used)}
    vertices=[node['vertices'][i] for i in used]
    rigid=node['kind']==2
    parent=node['parent']
    ancestors=set()
    while rigid and parent not in ids:
        assert parent not in ancestors, f'Cyclic rigid attachment: {node["name"]}, {parent}'
        ancestors.add(parent)
        parent=nodes[parent]['parent']
    point_transform=(transform@binds[parent]@np.linalg.inv(world[parent])@world[node['name']]) if rigid else transform
    positions=[(point_transform@np.array([*v[:3],1]))[:3] for v in vertices]
    normal_transform=np.linalg.inv(point_transform[:3,:3]).T
    normals=[normal_transform@np.array(v[3:6]) for v in vertices]
    normals=[n/max(1e-12,np.linalg.norm(n)) for n in normals]
    geo=el(geos,'geometry',id=name,name=name); mesh=el(geo,'mesh')
    source(mesh,name+'_pos',np.array(positions).ravel(),3,[(k,'float') for k in 'XYZ'])
    source(mesh,name+'_norm',np.array(normals).ravel(),3,[(k,'float') for k in 'XYZ'])
    source(mesh,name+'_uv',[x for v in vertices for x in (v[6],1-v[7])],2,[('S','float'),('T','float')])
    el(el(mesh,'vertices',id=name+'_verts'),'input',semantic='POSITION',source='#'+name+'_pos')
    tri=el(mesh,'triangles',count=str(len(indices)//3),material=material)
    for semantic,suffix,offset in [('VERTEX','verts',0),('NORMAL','norm',1),('TEXCOORD','uv',2)]:
        attrs=dict(semantic=semantic,source='#'+name+'_'+suffix,offset=str(offset))
        if semantic=='TEXCOORD':attrs['set']='0'
        el(tri,'input',**attrs)
    el(tri,'p',' '.join(str(remap[i]) for i in indices for _ in range(3)))
    bone_names=[parent] if rigid else [b['name'] for b in node['bones']]
    skin=el(el(controllers,'controller',id=name+'_skin'),'skin',source='#'+name)
    el(skin,'bind_shape_matrix',nums(np.eye(4).ravel()))
    source(skin,name+'_joints',[ids[b] for b in bone_names],1,[('JOINT','Name')],'Name')
    # Skeleton local axes were converted as C * bind * inverse(C).
    # Vertices use T * C, but inverse binds also need the trailing inverse(C).
    inverse=[np.linalg.inv(transform@binds[b]@np.linalg.inv(conversion)) for b in bone_names]
    vertex_influences=[[(0,1.)] if rigid else [(int(j),w) for j,w in zip(vertex[15:19],vertex[11:15]) if w>0] for vertex in vertices]
    if not rigid and material=='hotw_sleeves':
        report['calfSkin']['vertices']+=calf_skin(positions,normals,vertex_influences,bone_names,inverse,neutral)
    mesh.find(q('source')+'[@id="'+name+'_pos"]/'+q('float_array')).text=nums(np.array(positions).ravel())
    mesh.find(q('source')+'[@id="'+name+'_norm"]/'+q('float_array')).text=nums(np.array(normals).ravel())
    source(skin,name+'_binds',np.array(inverse).ravel(),16,[('TRANSFORM','float4x4')])
    weights=[]; pairs=[]; counts=[]
    for influences in vertex_influences:
        assert abs(sum(w for _,w in influences)-1)<.002
        counts.append(len(influences))
        for bone,w in influences:
            pairs.extend([bone,len(weights)]);weights.append(w)
    source(skin,name+'_weights',weights,1,[('WEIGHT','float')])
    joints=el(skin,'joints')
    el(joints,'input',semantic='JOINT',source='#'+name+'_joints')
    el(joints,'input',semantic='INV_BIND_MATRIX',source='#'+name+'_binds')
    vw=el(skin,'vertex_weights',count=str(len(vertices)))
    el(vw,'input',semantic='JOINT',source='#'+name+'_joints',offset='0')
    el(vw,'input',semantic='WEIGHT',source='#'+name+'_weights',offset='1')
    el(vw,'vcount',' '.join(map(str,counts)));el(vw,'v',' '.join(map(str,pairs)))
    inst=el(el(visual,'node',id=name+'_node',name=name),'instance_controller',url='#'+name+'_skin')
    el(inst,'skeleton','#'+meta['bones'][0]['id'])
    el(el(el(inst,'bind_material'),'technique_common'),'instance_material',symbol=material,target='#'+material)
    report['meshes'].append({'name':name,'vertices':len(vertices),'triangles':len(indices)//3,'material':material})

arm_names=set(); bone_side={}
for b in meta['bones']:
    if 'RIG_Arm_' in b['name'] or 'RIG_Shoulder_' in b['name'] or (b['parent'] and meta['bones'][b['parent']-1]['name'] in arm_names):arm_names.add(b['name'])
    if any(part in b['name'] for part in ('RIG_Clave_','RIG_Shoulder_','RIG_Arm_')):bone_side[b['name']]=b['name'][-1]
    elif b['parent']:bone_side[b['name']]=bone_side.get(meta['bones'][b['parent']-1]['name'])
def split_sides(n,indices):
    sides={'L':[],'R':[]}
    for i in range(0,len(indices),3):
        face=indices[i:i+3]; scores={'L':0,'R':0}
        for index in face:
            v=n['vertices'][index]
            for j,w in zip(v[15:19],v[11:15]):
                if w>0:
                    side=bone_side.get(n['bones'][int(j)]['name'])
                    if side:scores[side]+=w
        sides[max(scores,key=scores.get)].extend(face)
    return sides
for n in model['nodes']:
    if n['kind']==1:continue
    mat=model['materials'][n['material']]
    if mat['name']=='RT_Gloves':
        for side,indices in split_sides(n,n['indices']).items():export_mesh(n,indices,'rig_hotw_gloves_'+side+'0','hotw_gloves')
        continue
    if mat['name']=='RT_DriverSuit':
        arm=[]; body=[]; neck=[]
        arm_weight=[sum(w for j,w in zip(v[15:19],v[11:15]) if w>0 and n['bones'][int(j)]['name'] in arm_names) for v in n['vertices']]
        neck_weight=[sum(w for j,w in zip(v[15:19],v[11:15]) if w>0 and n['bones'][int(j)]['name'] in ('DRIVER:RIG_Head','DRIVER:RIG_Nek')) for v in n['vertices']]
        for i in range(0,len(n['indices']),3):
            face=n['indices'][i:i+3]
            # Keep the neck and its transition faces independently hideable in
            # the driver camera. Preserve every face; calf weights are prepared
            # separately below, with neutral geometry preserved.
            part=neck if max(neck_weight[j] for j in face)>=.5 else arm if min(arm_weight[j] for j in face)>=.5 else body
            part.extend(face)
        for side,indices in split_sides(n,arm).items():export_mesh(n,indices,'rig_hotw_sleeves_'+side+'0','hotw_sleeves')
        export_mesh(n,neck,'rig_hotw_neck0','hotw_sleeves')
        export_mesh(n,body,'rig_hotw_body0','hotw_sleeves')
        cover=build_cover(n,body,neck)
        export_mesh(cover,cover['indices'],'rig_hotw_neck_cover0','hotw_sleeves')
        assert len(arm)+len(body)+len(neck)==len(n['indices'])
    else:
        material='hotw_full_'+str(n['material'])
        texture=mat['mappings']['txDiffuse']
        from PIL import Image
        texture_source=root/'assets/ac_sdk/kn5_textures'/texture
        texture=Path(texture).with_suffix('.png').name
        Image.open(texture_source).convert('RGBA').save(root/'mod/hotw/textures'/texture)
        materials[material]={'class':'Material','mapTo':material,'name':material,'doubleSided':True,
            'Stages':[{'diffuseMap':'/hotw/textures/'+texture,'diffuseColor':[1,1,1,1],'specularPower':16}]}
        part='collar' if 'HANS' in n['name'] else 'head'
        export_mesh(n,n['indices'],'rig_hotw_'+part+'_'+str(n['material'])+'_'+str(len(report['meshes']))+'0',material)
for name in materials:
    fx=el(doc.find(q('library_effects')),'effect',id=name+'_fx')
    tech=el(el(fx,'profile_COMMON'),'technique',sid='common')
    el(el(el(tech,'phong'),'diffuse'),'color','1 1 1 1')
    el(el(doc.find(q('library_materials')),'material',id=name,name=name),'instance_effect',url='#'+name+'_fx')
# The runtime reuses the calibrated driver's animation library.
# Keep this asset as geometry/rest skeleton only, without a duplicate clip.
for tag in ('library_animations','library_animation_clips'):
    element=doc.find(q(tag))
    if element is not None: doc.remove(element)
tree.write(root/'mod/hotw/rigged/fullbody.dae',encoding='utf-8',xml_declaration=True)
(root/'mod/hotw/fullbody.materials.json').write_text(json.dumps(materials,indent=2))
(root/'mod/hotw/rigged/fullbody.json').write_text(json.dumps(report,indent=2))
(root/'experiments/ac_driver/fullbody_export.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
from split_body_visibility import split
split(root/'mod/hotw/rigged/fullbody.dae',root/'mod/hotw/rigged/fullbody.json')

from prepare_eye_rig import prepare_character
prepare_character('default')
