# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Prepare local KN5 drivers and their source credits for the shared HOTW rig.

No character geometry is generated in the game. Each character has its own materials,
inverse-bind adaptation, visibility partitions and measured toe contacts.
"""
from pathlib import Path
from io import BytesIO
import json
import xml.etree.ElementTree as E
import numpy as np
from PIL import Image
from read_kn5 import read
from ac_wheel_reference import wheel_reference
from neck_cover import build_cover
from leg_skin import calf_skin
from export_pedal_contacts import foot_contacts

ROOT = Path(__file__).resolve().parents[1]
Q = lambda tag: '{http://www.collada.org/2005/11/COLLADASchema}'+tag
E.register_namespace('', 'http://www.collada.org/2005/11/COLLADASchema')


def element(parent, tag, text=None, **attributes):
    node = E.SubElement(parent, Q(tag), attributes)
    if text is not None:
        node.text = str(text)
    return node


def numbers(values):
    return ' '.join(f'{float(v):.9g}' for v in np.asarray(values).ravel())


def source(parent, name, values, stride, params, names=False):
    node = element(parent, 'source', id=name)
    values = list(values) if names else np.asarray(values).ravel()
    kind = 'Name' if names else 'float'
    element(node, kind+'_array', ' '.join(values) if names else numbers(values),
            id=name+'_array', count=str(len(values)))
    accessor = element(element(node, 'technique_common'), 'accessor',
                       source='#'+name+'_array', count=str(len(values)//stride), stride=str(stride))
    for param in params:
        element(accessor, 'param', name=param, type='Name' if names else 'float4x4' if stride == 16 else 'float')


def reference():
    doc = E.parse(ROOT/'mod/hotw/rigged/driver.dae').getroot()
    meta = json.loads((ROOT/'mod/hotw/rigged/skeleton.json').read_text())
    ids = {n.get('id'): n for n in doc.iter() if n.get('id')}
    neutral, binds = {}, {}
    for bone in meta['bones']:
        local = np.fromstring(ids[bone['id']+'_anim_pose_array'].text, sep=' ').reshape(-1,4,4)[meta['neutral']-1]
        neutral[bone['name']] = neutral[meta['bones'][bone['parent']-1]['name']] @ local if bone['parent'] else local
    for skin in doc.findall('.//'+Q('skin')):
        names = skin.find(Q('source')+'/'+Q('Name_array')).text.split()
        matrices = np.fromstring(skin.findall(Q('source')+'/'+Q('float_array'))[0].text, sep=' ').reshape(-1,4,4)
        binds.update(zip(names, matrices))
    for tag in ('library_geometries', 'library_controllers', 'library_animations', 'library_animation_clips'):
        node = doc.find(Q(tag))
        if node is not None:
            if tag in ('library_animations', 'library_animation_clips'):
                doc.remove(node)
            else:
                node.clear()
    visual = doc.find('.//'+Q('visual_scene'))
    for node in list(visual):
        if node.find(Q('instance_controller')) is not None:
            visual.remove(node)
    # Material identifiers are private to a character. Keep no SDK material bindings.
    doc.find(Q('library_materials')).clear()
    doc.find(Q('library_effects')).clear()
    return doc, meta, neutral, binds


def export_character(path, character_id, label, author='taikoro3'):
    model = read(path)
    doc, meta, neutral, reference_binds = reference()
    ids = {b['name']: b['id'] for b in meta['bones']}
    folder = ROOT/'mod/hotw/characters'/character_id
    folder.mkdir(parents=True, exist_ok=True)
    texture_folder = folder/'textures'
    texture_folder.mkdir(exist_ok=True)
    center, basis, radius, _ = wheel_reference()
    conversion = np.array([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]])
    transform = np.eye(4)
    transform[:3,:3] = np.array([[-1,0,0],[0,0,1],[0,1,0]]) @ basis.T*(.19/radius)
    transform[:3,3] = -transform[:3,:3] @ center
    transform = transform @ conversion
    inv_transform = np.linalg.inv(transform)
    materials, textures, world = {}, {}, {}
    nodes = {n['name']: n for n in model['nodes'] if n['kind'] == 1}
    for n in model['nodes']:
        local = np.array(n['matrix']).reshape(4,4).T if n['kind'] == 1 else np.eye(4)
        world[n['name']] = world.get(n['parent'], np.eye(4)) @ local
    bone_kind = {}
    for b in meta['bones']:
        parent = meta['bones'][b['parent']-1]['name'] if b['parent'] else None
        kind = bone_kind.get(parent, 'body')
        if 'RIG_Arm_' in b['name']:
            kind = 'sleeves_'+b['name'][-1]
        if 'RIG_HAND_' in b['name']:
            kind = 'gloves_'+b['name'][-1]
        if b['name'].endswith(('RIG_Nek', 'RIG_Head')):
            kind = 'neck'
        bone_kind[b['name']] = kind
    report = {'source': str(path.relative_to(ROOT)).replace('\\','/'), 'author':author,
              'meshes':[], 'armSeamTrianglesDropped':0, 'newBones':0,
              'calfSkin':{'footNodeRole':'calf_extension','vertices':0}, 'sourceTriangles':0}
    if character_id in {'senna','robocop'}:report['wristSkin']={'vertices':0}
    if character_id=='robocop':report['bootSkin']={'vertices':0,'rigid':True}
    preview = []

    def texture(name):
        if name not in textures:
            image = Image.open(BytesIO(model['textures'][name])).convert('RGBA')
            target = texture_folder/(str(len(textures))+'.png')
            image.save(target, optimize=True)
            textures[name] = target
        return '/hotw/characters/'+character_id+'/textures/'+textures[name].name

    def material(index):
        name = 'hotw_character_'+character_id.replace('-','_')+'_'+str(index)
        if name not in materials:
            original = model['materials'][index]
            stage = {'diffuseMap':texture(original['mappings']['txDiffuse']), 'diffuseColor':[1,1,1,1], 'specularPower':16}
            # Do not reinterpret packed ORM/specular maps as BeamNG maps.
            normal = original['mappings'].get('txNormal')
            if normal and normal != original['mappings']['txDiffuse']:
                stage['normalMap'] = texture(normal)
            materials[name] = {'class':'Material','name':name,'mapTo':name,'doubleSided':True,
                               'alphaTest':original['alphaTested'],'alphaRef':90,'Stages':[stage]}
            fx = element(doc.find(Q('library_effects')), 'effect', id=name+'_fx')
            tech = element(element(fx, 'profile_COMMON'), 'technique', sid='common')
            element(element(element(tech, 'phong'), 'diffuse'), 'color', '1 1 1 1')
            element(element(doc.find(Q('library_materials')), 'material', id=name, name=name), 'instance_effect', url='#'+name+'_fx')
        return name

    def export_mesh(n, indices, part, serial):
        if not indices:
            return
        used = sorted(set(indices)); remap = {old:new for new,old in enumerate(used)}
        vertices = np.array([n['vertices'][i] for i in used])
        rigid = n['kind'] == 2
        if rigid:
            parent = n['parent']
            while parent not in ids:
                parent = nodes[parent]['parent']
            names = [parent]
            # Attach rigid accessories to the same canonical skeleton.
            src_inverse = [conversion @ np.linalg.inv(world[parent]) @ inv_transform]
            vertex_transform = transform @ world[n['name']]
            weights = [[(0,1.)] for _ in used]
        else:
            names = [b['name'] for b in n['bones']]
            assert set(names) <= ids.keys(), 'Incompatible skin skeleton'
            src_inverse = [conversion @ np.array(b['inverse_bind']).reshape(4,4).T @ inv_transform for b in n['bones']]
            vertex_transform = transform
            weights = []
            for v in vertices:
                values = [(int(j),float(w)) for j,w in zip(v[15:19],v[11:15]) if w > 0]
                total = sum(w for _,w in values)
                assert total > 0 and all(0 <= j < len(names) for j,_ in values)
                weights.append([(j,w/total) for j,w in values])
        inverse = [reference_binds[ids[b]] for b in names]
        old_frames = [neutral[b] @ bind for b,bind in zip(names,src_inverse)]
        new_frames = [neutral[b] @ bind for b,bind in zip(names,inverse)]
        positions = (vertex_transform @ np.column_stack([vertices[:,:3], np.ones(len(vertices))]).T).T[:,:3]
        normals = (np.linalg.inv(vertex_transform[:3,:3]).T @ vertices[:,3:6].T).T
        # Bake the different bind poses into geometry. All runtime characters then
        # share the exact existing inverse binds and calibrated animation.
        for i,influences in enumerate(weights):
            old = sum(w*old_frames[j] for j,w in influences)
            new = sum(w*new_frames[j] for j,w in influences)
            positions[i] = np.linalg.solve(new, old @ np.r_[positions[i],1])[:3]
            normals[i] = np.linalg.solve(new[:3,:3], old[:3,:3] @ normals[i])
        if character_id=='robocop':
            from robot_boot_skin import rigid_boot_skin
            report['bootSkin']['vertices']+=rigid_boot_skin(positions,normals,weights,names,inverse,neutral)
        report['calfSkin']['vertices'] += calf_skin(positions,normals,weights,names,inverse,neutral)
        if character_id in {'senna','robocop'}:
            from wrist_skin import wrist_skin
            report['wristSkin']['vertices']+=wrist_skin(positions,normals,weights,names,inverse,neutral)
        normals /= np.maximum(1e-12,np.linalg.norm(normals,axis=1))[:,None]
        name = 'rig_hotw_'+part+'_'+character_id.replace('-','_')+'_'+str(serial)+'0'
        mat = material(n['material'])
        geo = element(doc.find(Q('library_geometries')), 'geometry', id=name, name=name)
        mesh = element(geo, 'mesh')
        source(mesh,name+'_pos',positions,3,'XYZ')
        source(mesh,name+'_norm',normals,3,'XYZ')
        source(mesh,name+'_uv',np.column_stack([vertices[:,6],1-vertices[:,7]]),2,['S','T'])
        element(element(mesh,'vertices',id=name+'_verts'),'input',semantic='POSITION',source='#'+name+'_pos')
        tri = element(mesh,'triangles',count=str(len(indices)//3),material=mat)
        for semantic,suffix,offset in [('VERTEX','verts',0),('NORMAL','norm',1),('TEXCOORD','uv',2)]:
            attrs = {'semantic':semantic,'source':'#'+name+'_'+suffix,'offset':str(offset)}
            if semantic == 'TEXCOORD':
                attrs['set'] = '0'
            element(tri,'input',**attrs)
        element(tri,'p',' '.join(str(remap[i]) for i in indices for _ in range(3)))
        skin = element(element(doc.find(Q('library_controllers')),'controller',id=name+'_skin'),'skin',source='#'+name)
        element(skin,'bind_shape_matrix',numbers(np.eye(4)))
        source(skin,name+'_joints',[ids[b] for b in names],1,['JOINT'],True)
        source(skin,name+'_binds',inverse,16,['TRANSFORM'])
        values, pairs, counts = [], [], []
        for influences in weights:
            counts.append(len(influences))
            for j,w in influences:
                pairs.extend([j,len(values)]); values.append(w)
        source(skin,name+'_weights',values,1,['WEIGHT'])
        joints = element(skin,'joints')
        element(joints,'input',semantic='JOINT',source='#'+name+'_joints')
        element(joints,'input',semantic='INV_BIND_MATRIX',source='#'+name+'_binds')
        vw = element(skin,'vertex_weights',count=str(len(weights)))
        element(vw,'input',semantic='JOINT',source='#'+name+'_joints',offset='0')
        element(vw,'input',semantic='WEIGHT',source='#'+name+'_weights',offset='1')
        element(vw,'vcount',' '.join(map(str,counts)));element(vw,'v',' '.join(map(str,pairs)))
        inst = element(element(doc.find('.//'+Q('visual_scene')),'node',id=name+'_node',name=name),'instance_controller',url='#'+name+'_skin')
        element(inst,'skeleton','#'+meta['bones'][0]['id'])
        element(element(element(inst,'bind_material'),'technique_common'),'instance_material',symbol=mat,target='#'+mat)
        report['meshes'].append({'name':name,'vertices':len(used),'triangles':len(indices)//3,'material':mat,'part':part})
        if not part.startswith('neck_cover'):
            posed = np.array([(sum(w*new_frames[j] for j,w in inf) @ np.r_[p,1])[:3] for p,inf in zip(positions,weights)])
            preview.append({'positions':posed,'uv':vertices[:,6:8], 'indices':np.array([remap[i] for i in indices]).reshape(-1,3),
                            'texture':textures[model['materials'][n['material']]['mappings']['txDiffuse']]})

    for n in model['nodes']:
        if n['kind'] == 1:
            continue
        report['sourceTriangles'] += len(n['indices'])//3
        partitions = {}
        face_mesh = 'GEO_Driver_FACE' in n['name']
        accessory = 'necklace' in model['materials'][n['material']]['name'].lower()
        if face_mesh:
            partitions['collar' if accessory else 'head'] = list(n['indices'])
        elif n['kind'] == 2:
            parent=n['parent']
            while parent not in ids:
                assert parent in nodes, 'Rigid mesh has no shared skeleton ancestor: '+n['name']
                parent=nodes[parent]['parent']
            part='head' if parent=='DRIVER:RIG_Head' else bone_kind[parent]
            partitions[part]=list(n['indices'])
        else:
            for start in range(0,len(n['indices']),3):
                face = list(n['indices'][start:start+3]); scores = []
                for i in face:
                    weights = {}
                    v = n['vertices'][i]
                    for j,w in zip(v[15:19],v[11:15]):
                        if w > 0:
                            kind = bone_kind[n['bones'][int(j)]['name']]
                            weights[kind] = weights.get(kind,0)+w
                    scores.append(weights)
                if max(w.get('neck',0) for w in scores) >= .5:
                    part = 'neck'
                else:
                    candidates = ['gloves_L','gloves_R','sleeves_L','sleeves_R']
                    part = next((c for c in candidates if min(sum(w.get(k,0) for k in ([c] if c.startswith('gloves') else [c,c.replace('sleeves','gloves')])) for w in scores)>=.5),'body')
                partitions.setdefault(part,[]).extend(face)
        for part,indices in partitions.items():
            export_mesh(n,indices,part,len(report['meshes']))
        if partitions.get('neck') and partitions.get('body'):
            cover = build_cover(n,partitions['body'],partitions['neck'],close_open=True)
            export_mesh(cover,cover['indices'],'neck_cover',len(report['meshes']))
    assert sum(m['triangles'] for m in report['meshes'] if m['part']!='neck_cover') == report['sourceTriangles']
    # Vehicle mesh discovery scans all *.dae under /hotw. Store inactive character
    # sources as XML; the renderer writes only its selected source to temp DAE.
    E.ElementTree(doc).write(folder/'fullbody.xml',encoding='utf-8',xml_declaration=True)
    (folder/'fullbody.json').write_text(json.dumps(report,indent=2)+'\n')
    (folder/'materials.json').write_text(json.dumps(materials,indent=2)+'\n')
    foot_contacts(folder)
    from native_character_shape import prepare
    prepare(doc,meta,(ROOT/'mod/lua/common/hotw/fullBodyRig.lua').read_text())
    E.ElementTree(doc).write(folder/'fullbody.xml',encoding='utf-8',xml_declaration=True)
    if character_id=='robocop':
        from character_surface_normals import polish_robocop_normals
        polish_robocop_normals(folder/'fullbody.xml')
    report['nativeReady']=True
    (folder/'fullbody.json').write_text(json.dumps(report,indent=2)+'\n')
    from split_body_visibility import split
    split(folder/'fullbody.xml',folder/'fullbody.json')
    from prepare_eye_rig import prepare_character
    prepare_character(character_id)
    from render_character_portraits import render
    thumbnail = ROOT/'mod/ui/ui-vue/mods/hotw/assets/characters'/(character_id+'.png')
    render(preview,thumbnail)
    print(character_id,report['sourceTriangles'],'triangles;',report['calfSkin']['vertices'],'prepared calf vertices',flush=True)
    return {'id':character_id,'name':label,'author':author,'nativeReady':True,'model':'/hotw/characters/'+character_id+'/fullbody.xml',
            'meshes':'/hotw/characters/'+character_id+'/fullbody.json','feet':'/hotw/characters/'+character_id+'/feet.json',
            'materials':'/hotw/characters/'+character_id+'/materials.json','thumbnail':'/ui/ui-vue/mods/hotw/assets/characters/'+character_id+'.png'}


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only',nargs='*',help='Regenerate selected character IDs (catalog still includes every model).')
    args=parser.parse_args()
    catalog = [{'id':'default','name':'Original Driver','author':'Kunos Simulazioni',
                'model':'/hotw/rigged/fullbody.dae','meshes':'/hotw/rigged/fullbody.json',
                'feet':'/hotw/rigged/feet.json','materials':'/hotw/fullbody.materials.json',
                'thumbnail':'/ui/ui-vue/mods/hotw/assets/characters/default.png'}]
    for line in (ROOT/'assets/ac_characters/info.txt').read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        filename, title = line.split(' - ',1)
        title, author = title.rsplit(' - by ',1)
        character_id=Path(filename).stem
        if args.only is None or character_id in args.only:
            entry=export_character(ROOT/'assets/ac_characters'/filename,character_id,title,author)
        else:
            entry={'id':character_id,'name':title,'author':author,'nativeReady':True,'model':'/hotw/characters/'+character_id+'/fullbody.xml',
                   'meshes':'/hotw/characters/'+character_id+'/fullbody.json','feet':'/hotw/characters/'+character_id+'/feet.json',
                   'materials':'/hotw/characters/'+character_id+'/materials.json','thumbnail':'/ui/ui-vue/mods/hotw/assets/characters/'+character_id+'.png'}
        catalog.append(entry)
    (ROOT/'mod/hotw/characters.json').write_text(json.dumps({'schema':1,'characters':catalog},indent=2)+'\n')
    from export_character_pbr import convert_all
    convert_all()


if __name__ == '__main__':
    main()
