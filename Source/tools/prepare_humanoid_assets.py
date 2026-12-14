# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Prepare the owned native driver Collada, visibility metadata and shared PBR.

Uses system Python/numpy/Pillow, including Pillow's installed native BC encoder.
No game, source .blend, runtime adapter, rig.json or catalog files are written.
"""
import argparse
from collections import defaultdict
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import struct
import xml.etree.ElementTree as E

import numpy as np
from PIL import Image
import PIL

SOURCE = Path(__file__).resolve().parents[1]
ASSET = SOURCE/'assets/hotw_driver'
OUTPUT = SOURCE/'mod/hotw/humanoid'
WORK = SOURCE.parent/'temp/humanoid-export'
NS = 'http://www.collada.org/2005/11/COLLADASchema'
E.register_namespace('', NS)
IDENTITY = np.eye(4)


def q(tag):
    return '{'+NS+'}'+tag

def bone_id(raw,index):
    return raw.get('joint_prefix','hotw_v2_')+str(index)


def el(parent, tag, text=None, **attrs):
    node = E.SubElement(parent, q(tag), {k: str(v) for k,v in attrs.items()})
    if text is not None:
        node.text = str(text)
    return node


def numbers(values):
    return ' '.join(format(float(v), '.9g') for v in np.asarray(values).ravel())


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source(parent, name, values, stride, params, names=False):
    node = el(parent, 'source', id=name)
    values = list(values) if names else np.asarray(values).ravel()
    el(node, 'Name_array' if names else 'float_array',
       ' '.join(values) if names else numbers(values), id=name+'_array', count=len(values))
    accessor = el(el(node, 'technique_common'), 'accessor', source='#'+name+'_array',
                  count=len(values)//stride, stride=stride)
    for param in params:
        el(accessor, 'param', name=param,
           type='Name' if names else 'float4x4' if stride == 16 else 'float')


def bone_part(name):
    if name.startswith(('thigh.', 'thigh_twist.', 'shin.', 'shin_twist.', 'shin_endpoint.', 'foot.', 'toe.')):
        return 'lowerbody'
    if name.startswith(('upper_arm.', 'upper_arm_twist.', 'forearm.', 'forearm_twist.',
                        'shoulder_support.', 'elbow_support.', 'hand.', 'thumb.', 'index.',
                        'middle.', 'ring.', 'pinky.', 'index_metacarpal.',
                        'middle_metacarpal.', 'ring_metacarpal.', 'pinky_metacarpal.')):
        return 'sleeves_'+name[-1]
    if name in ('neck', 'head'):
        return 'neck'
    return 'body'


def partition(raw):
    names = [b['name'] for b in raw['bones']]
    scores = []
    for entries in raw['weights']:
        score = defaultdict(float)
        for joint, weight in entries:
            score[bone_part(names[joint])] += weight
        scores.append(score)
    groups = defaultdict(list)
    for face in raw['triangles']:
        slot = raw['materials'][face['material']]['name'].removeprefix('HOTW_')
        vertices = face['vertices']
        mean_x = sum(raw['positions'][i][0] for i in vertices)/3
        side = 'L' if mean_x >= 0 else 'R'
        if slot == 'Gloves':
            part = ('sleeves_'if face.get('cuffVisibility')==2 else 'gloves_')+side
        elif slot == 'Shoes':
            part = 'lowerbody'
        elif slot.startswith('Helmet'):
            part = 'head'
        elif slot == 'Body':
            average = {key: sum(scores[i].get(key, 0) for i in vertices)/3
                       for key in ('neck', 'lowerbody', 'sleeves_L', 'sleeves_R')}
            candidate = max(average, key=average.get)
            part = candidate if average[candidate] >= .5 else 'body'
        else:
            raise ValueError('Unapproved material: '+slot)
        groups[(part, slot)].append(face)
    assert {'gloves_L', 'gloves_R', 'sleeves_L', 'sleeves_R', 'neck', 'body',
            'lowerbody', 'head'} <= {part for part, _ in groups}
    return groups


def culling_bounds(geometries, visual, raw):
    """Author importer-only bounds for the visible, seated runtime surface.

    Native node poses do not update the imported StaticShape bounds. Include
    the approved seated validation surface and the full supported 150% size,
    with a 15 cm guard for animation between sampled poses. This cube is a
    COLLADA bounds helper, not a visible mesh or a weighted deformation mesh.
    """
    # The actor is hidden until its seated pose is applied. The standing bind
    # is never a visible pose; including it would also enlarge the depth mask
    # well above the helmet. Leave the bind mesh and its inverse binds intact.
    points = np.concatenate((np.asarray(raw['validation_positions']), np.zeros((1, 3))))
    lo = np.minimum(points.min(axis=0), points.min(axis=0)*1.5)-.15
    hi = np.maximum(points.max(axis=0), points.max(axis=0)*1.5)+.15
    corners = [[(hi if i & (1 << axis) else lo)[axis] for axis in range(3)] for i in range(8)]
    name = 'hotw_driver_cull_bounds'
    mesh = el(el(geometries, 'geometry', id=name, name='bounds'), 'mesh')
    source(mesh, name+'_corners', corners, 3, 'XYZ')
    el(el(mesh, 'vertices', id=name+'_vertices'), 'input', semantic='POSITION', source='#'+name+'_corners')
    triangles = el(mesh, 'triangles', count=12)
    el(triangles, 'input', semantic='VERTEX', source='#'+name+'_vertices', offset=0)
    el(triangles, 'p', '0 2 3 0 3 1 4 5 7 4 7 6 0 1 5 0 5 4 2 6 7 2 7 3 0 4 6 0 6 2 1 3 7 1 7 5')
    el(el(visual, 'node', id=name+'_node', name='bounds'), 'instance_geometry', url='#'+name)
    return {'min': lo.tolist(), 'max': hi.tolist(), 'maxSize': 1.5,
            'paddingMetres': .15, 'helper': 'bounds', 'rendered': False,
            'surfaces': ['approved seated validation']}


def collada(raw):
    bones = raw['bones']
    binds = np.asarray([b['bind'] for b in bones]).reshape(-1,4,4)
    inverse = np.asarray([b['inverse_bind'] for b in bones]).reshape(-1,4,4)
    assert np.max(np.abs(binds @ inverse - IDENTITY)) < 1e-6
    doc = E.Element(q('COLLADA'), version='1.4.1')
    doc.append(E.Comment(' Hands on the Wheel (HOTW). Copyright (c) 2026 1Matzh. All rights reserved. See LICENSE or hotw/code-license.txt. '))
    asset = el(doc, 'asset')
    el(el(asset, 'contributor'), 'author', '1Matzh')
    el(asset, 'created', '2026-11-21T00:00:00Z')
    el(asset, 'modified', '2026-11-21T00:00:00Z')
    el(asset, 'unit', name='meter', meter=1)
    el(asset, 'up_axis', 'Z_UP')
    effects, materials = el(doc, 'library_effects'), el(doc, 'library_materials')
    material_names = {}
    for material in raw['materials']:
        slot = material['name'].removeprefix('HOTW_')
        name = 'hotw_driver_'+slot.lower()
        material_names[slot] = name
        fx = el(effects, 'effect', id=name+'_fx')
        technique = el(el(fx, 'profile_COMMON'), 'technique', sid='common')
        el(el(el(technique, 'phong'), 'diffuse'), 'color', '1 1 1 1')
        el(el(materials, 'material', id=name, name=name), 'instance_effect', url='#'+name+'_fx')
    geos, controllers = el(doc, 'library_geometries'), el(doc, 'library_controllers')
    visual = el(el(doc, 'library_visual_scenes'), 'visual_scene', id='Scene', name='Scene')
    nodes = []
    for i, bone in enumerate(bones):
        parent = bone['parent']
        # TSShape imports node.name as the native node name. Runtime setters
        # address safe IDs; human names belong in the separate rig metadata.
        joint_id = bone_id(raw,i)
        node = el(nodes[parent] if parent >= 0 else visual, 'node',
                  id=joint_id, sid=joint_id, name=joint_id, type='JOINT')
        local = np.linalg.solve(binds[parent], binds[i]) if parent >= 0 else binds[i]
        el(node, 'matrix', numbers(local), sid='transform')
        nodes.append(node)
    report = []
    for (part, slot), faces in sorted(partition(raw).items()):
        name = 'rig_hotw_'+part+'_original_'+slot.lower()+'0'
        mat = material_names[slot]
        positions, normals, uv, weights, indices, original_indices = [], [], [], [], [], []
        lookup = {}
        for face in faces:
            for vertex, loop in zip(face['vertices'], face['loops']):
                # Original vertex identity retains its exact skin. Per-corner
                # tuples prevent UV seams and hard/custom normals collapsing.
                key = (vertex, tuple(raw['normals'][loop]), tuple(raw['uv'][loop]))
                if key not in lookup:
                    lookup[key] = len(positions)
                    positions.append(raw['positions'][vertex])
                    normals.append(raw['normals'][loop])
                    uv.append(raw['uv'][loop])
                    weights.append(raw['weights'][vertex])
                    original_indices.append(vertex)
                indices.append(lookup[key])
        mesh = el(el(geos, 'geometry', id=name, name=name), 'mesh')
        source(mesh, name+'_pos', positions, 3, 'XYZ')
        source(mesh, name+'_norm', normals, 3, 'XYZ')
        source(mesh, name+'_uv', uv, 2, ['S', 'T'])
        el(el(mesh, 'vertices', id=name+'_verts'), 'input', semantic='POSITION', source='#'+name+'_pos')
        triangles = el(mesh, 'triangles', count=len(faces), material=mat)
        for semantic, suffix, offset in [('VERTEX','verts',0), ('NORMAL','norm',1), ('TEXCOORD','uv',2)]:
            attrs = dict(semantic=semantic, source='#'+name+'_'+suffix, offset=offset)
            if semantic == 'TEXCOORD':
                attrs['set'] = 0
            el(triangles, 'input', **attrs)
        el(triangles, 'p', ' '.join(str(i) for i in indices for _ in range(3)))
        skin = el(el(controllers, 'controller', id=name+'_skin'), 'skin', source='#'+name)
        el(skin, 'bind_shape_matrix', numbers(IDENTITY))
        source(skin, name+'_joints', [bone_id(raw,i) for i in range(len(bones))], 1, ['JOINT'], True)
        source(skin, name+'_binds', inverse, 16, ['TRANSFORM'])
        values, pairs, counts = [], [], []
        for entries in weights:
            counts.append(len(entries))
            for joint, weight in entries:
                pairs.extend([joint, len(values)])
                values.append(weight)
        source(skin, name+'_weights', values, 1, ['WEIGHT'])
        joints = el(skin, 'joints')
        el(joints, 'input', semantic='JOINT', source='#'+name+'_joints')
        el(joints, 'input', semantic='INV_BIND_MATRIX', source='#'+name+'_binds')
        vw = el(skin, 'vertex_weights', count=len(weights))
        el(vw, 'input', semantic='JOINT', source='#'+name+'_joints', offset=0)
        el(vw, 'input', semantic='WEIGHT', source='#'+name+'_weights', offset=1)
        el(vw, 'vcount', ' '.join(map(str, counts)))
        el(vw, 'v', ' '.join(map(str, pairs)))
        inst = el(el(visual, 'node', id=name+'_node', name=name), 'instance_controller', url='#'+name+'_skin')
        el(inst, 'skeleton', '#'+bone_id(raw,0))
        el(el(el(inst, 'bind_material'), 'technique_common'), 'instance_material', symbol=mat, target='#'+mat)
        report.append({'name': name, 'part': part, 'material': mat, 'sourceSlot': slot,
                       'vertices': len(positions), 'triangles': len(faces)})
    bounds = culling_bounds(geos, visual, raw)
    # Read only the clock definition; never normalize or replace native binds.
    from pose_clock import elements
    wrapper = elements()
    visual.append(wrapper[0])
    for node in list(wrapper)[1:]:
        doc.append(node)
    el(el(doc, 'scene'), 'instance_visual_scene', url='#Scene')
    E.ElementTree(doc).write(OUTPUT/'driver.xml', encoding='utf-8', xml_declaration=True)
    metadata = {'schema': 4, 'nativeReady': True, 'skeletonProfile': 'hotw-humanoid-v4',
                'boneCount': len(bones), 'sourceVertices': len(raw['positions']),
                'sourceTriangles': len(raw['triangles']), 'bindGeometry': 'approved standing bind',
                'meshNormals': 'approved per-corner split normals',
                'meshUVs': 'approved per-corner UVs', 'maxInfluences': max(map(len,raw['weights'])),
                'meshes': report, 'sequence': 'hotw_pose', 'clockNode': 'hotw_pose_clock',
                'jointIds': [bone_id(raw,i) for i in range(len(bones))],
                'cullingBounds': bounds,
                'gloveCuffCuts': raw.get('gloveCuffCuts', []),
                'sourceSha256': raw['source_sha256'], 'skeletonSha256': raw['skeleton_sha256']}
    dump(OUTPUT/'fullbody.json', metadata)
    return metadata


def encode_dds(path, image, kind):
    """DDS with a complete mip chain and typed DX10 BC3, BC4, or BC5 headers."""
    payloads = []
    sizes = []
    level = image
    while True:
        size = level.size
        # Native BC encoders need complete blocks, even for 2x2 and 1x1 mips.
        pixels = np.asarray(level)
        padding = [(0,max(0,4-size[1])), (0,max(0,4-size[0]))]
        if pixels.ndim == 3:
            padding.append((0,0))
        padded = Image.fromarray(np.pad(pixels, padding, mode='edge'))
        buffer = BytesIO()
        if kind == 'color':
            padded.convert('RGBA').save(buffer, format='DDS', pixel_format='DXT5')
            payload = buffer.getvalue()[128:]
        else:
            padded.convert('RGB').save(buffer, format='DDS', pixel_format='BC5')
            payload = buffer.getvalue()[148:]
            if kind == 'scalar':
                # A BC5 block consists of two independent BC4 channels.
                payload = np.frombuffer(payload,dtype=np.uint8).reshape(-1,16)[:,:8].tobytes()
        payloads.append(payload)
        sizes.append(size)
        if size == (1,1):
            break
        next_size = (max(1,size[0]//2), max(1,size[1]//2))
        if kind == 'color':
            # Filter albedo in linear light; store the resulting mip as sRGB.
            rgb = np.asarray(level.convert('RGB'), dtype=np.float32)/255
            linear = np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)
            linear = np.stack([np.asarray(Image.fromarray(linear[:,:,i]).resize(next_size, Image.Resampling.BOX))
                               for i in range(3)], axis=-1)
            rgb = np.where(linear <= .0031308, linear*12.92, 1.055*np.maximum(linear,0)**(1/2.4)-.055)
            level = Image.fromarray(np.uint8(np.clip(np.rint(rgb*255),0,255)))
        elif kind == 'normal':
            level = level.resize(next_size, Image.Resampling.BOX)
            normal = np.asarray(level, dtype=np.float32)/127.5-1
            normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-8)
            level = Image.fromarray(np.uint8(np.clip(np.rint((normal+1)*127.5),0,255)))
        else:
            level = level.resize(next_size, Image.Resampling.BOX)
    dxgi = {'color':78, 'normal':83, 'scalar':80}[kind]  # BC3 sRGB, BC5/BC4 UNORM
    header = bytearray(148)
    header[:4] = b'DDS '
    struct.pack_into('<7I', header, 4, 124, 0xA1007, image.height, image.width,
                     len(payloads[0]), 0, len(payloads))
    struct.pack_into('<II4s', header, 76, 32, 4, b'DX10')
    struct.pack_into('<I', header, 108, 0x401008)
    struct.pack_into('<5I', header, 128, dxgi, 3, 0, 1, 0)
    path.write_bytes(bytes(header)+b''.join(payloads))
    assert len(payloads) == max(image.size).bit_length()
    # Decode the actual top-level compressed surface with an independent read.
    # Pillow's reader omits the BC3_SRGB enum although its BC3 block decoder
    # supports the identical bitstream. Alias only the in-memory QA header.
    readable = bytearray(path.read_bytes())
    if kind == 'color':
        struct.pack_into('<I', readable, 128, 77)  # BC3_UNORM, same stored bytes
    with Image.open(BytesIO(readable)) as decoded:
        assert decoded.size == image.size
        decoded.load()
        original = np.asarray(image.convert('RGB'), dtype=np.float32)
        actual = np.asarray(decoded.convert('RGB'), dtype=np.float32)
        if kind == 'normal':
            original, actual = original[:,:,:2], actual[:,:,:2]
        error = float(np.mean(np.abs(actual-original)))
    return {'dxgiFormat': dxgi, 'compression': {'color':'BC3_SRGB','normal':'BC5_UNORM','scalar':'BC4_UNORM'}[kind],
            'mipLevels': len(payloads), 'bytes': path.stat().st_size, 'decodedMeanAbsoluteError8bit': error}


def painter_textures_and_materials(raw):
    """Cook independent Painter texture sets without combining their UVs."""
    folder = OUTPUT/'textures'
    folder.mkdir(exist_ok=True)
    mats, textures, editable = {}, {}, []
    for material in raw['materials']:
        source = raw['painterTextures'][material['name']]
        slot = material['name'].removeprefix('HOTW_')
        name = 'hotw_driver_'+slot.lower()
        maps = {}
        roles=[('BaseColor','color','color'),('Normal','normal','normal')]
        if slot == 'HelmetGlass':
            roles.append(('Roughness','scalar','data'))
        for role, kind, suffix in roles:
            original = Path(source['maps'][role])
            with Image.open(original) as master:
                assert max(master.size) <= 2048, (original,master.size)
                image = master.convert('RGB')
            if role == 'Normal':
                vectors = np.asarray(image,dtype=np.float32)/127.5-1
                vectors[:,:,1] *= -1
                vectors /= np.maximum(np.linalg.norm(vectors,axis=-1,keepdims=True),1e-8)
                image = Image.fromarray(np.uint8(np.clip(np.rint((vectors+1)*127.5),0,255)))
            if kind == 'scalar':
                image = image.convert('L')
            stem = 'driver_'+slot.lower()+'_'+role.lower()+'.'+suffix
            image.save(folder/(stem+'.png'),optimize=True)
            path = '/hotw/humanoid/textures/'+stem+'.dds'
            maps[role] = path
            textures[name+'_'+role] = {'sourceSha256':sha(original),'size':list(image.size),'path':path,**encode_dds(folder/(stem+'.dds'),image,kind)}
            if role == 'BaseColor' and slot != 'HelmetGlass':
                editable.append({'material':name,'group':'clothing','map':path,'source':path[:-4]+'.png','field':'baseColorMap'})
        constants = source['constants']
        # The opaque driver tag must match depthWeightedMaterialMotionBlur.cs.hlsl.
        stage = {'baseColorMap':maps['BaseColor'],'baseColorFactor':[1,1,1,1],'normalMap':maps['Normal'],'normalMapStrength':1,
                 'roughnessFactor':253/255,'metallicFactor':constants['Metallic'],'opacityFactor':1}
        if constants['Coat Weight']:
            stage.update(clearCoatFactor=constants['Coat Weight'],
                         clearCoatRoughnessFactor=constants['Coat Roughness'] if slot == 'HelmetGlass' else 1)
        mat = {'class':'Material','name':name,'mapTo':name,'version':1.5,'doubleSided':False,'alphaTest':False,'castShadows':True,'dynamicCubemap':slot.startswith('Helmet'),'materialTag0':'hotw','Stages':[stage]}
        mat.update(translucent=False,translucentBlendOp='None',translucentZWrite=False)
        if slot == 'HelmetGlass':
            stage.pop('baseColorMap')
            stage.update(baseColorFactor=[.035,.038,.043,1], normalMapStrength=.25, roughnessFactor=.22,
                         metallicFactor=.25, clearCoatFactor=.6, clearCoatRoughnessFactor=.12)
            mat.update(castShadows=False,subSurface=True,subSurfaceIntensity=3/255)
        mats[name] = mat
    assert len(mats) == 6 and len(editable) == 5
    dump(OUTPUT/'materials.json',mats)
    color_path = SOURCE/'mod/hotw/characterColors.json'
    colors = json.loads(color_path.read_text(encoding='utf-8'))
    colors['characters']['default'] = editable
    dump(color_path,colors)
    return {'encoder':'Pillow '+PIL.__version__+' native BC encoder','textureSets':6,'maximumSize':max(max(texture['size']) for texture in textures.values()),'normalConvention':'DirectX -Y BC5, normalized mip chain','ambientOcclusion':'Already included at the approved strength in BaseColor; no second multiplication','textures':textures}


def textures_and_materials(raw, texture_source=None):
    assert raw.get('painterTextures'), 'Export all six Painter material sets first'
    return painter_textures_and_materials(raw)


def sole_contacts(raw):
    positions = np.asarray(raw['positions'])
    shoe_slot = next(i for i,m in enumerate(raw['materials']) if m['name'] == 'HOTW_Shoes')
    shoe_indices = sorted({i for t in raw['triangles'] if t['material'] == shoe_slot for i in t['vertices']})
    feet, contacts = {}, {}
    for side, sign in [('L',1), ('R',-1)]:
        indices = [i for i in shoe_indices if positions[i,0]*sign > 0]
        points = positions[indices]
        sole_z = float(points[:,2].min())
        sole = points[points[:,2] <= sole_z+.012]
        # Model forward is -Y. Average the front/back sole patches rather than
        # choosing a single vertex on a bevel or a triangulation-dependent tip.
        forefoot = sole[sole[:,1] <= np.quantile(sole[:,1],.15)].mean(axis=0)
        heel = sole[sole[:,1] >= np.quantile(sole[:,1],.85)].mean(axis=0)
        index, bone = next((i,b) for i,b in enumerate(raw['bones']) if b['name'] == 'foot.'+side)
        inverse = np.asarray(bone['inverse_bind']).reshape(4,4)
        local = lambda point: (inverse @ np.r_[point,1])[:3].tolist()
        def direction(vector):
            value = inverse[:3,:3] @ vector
            return (value/np.linalg.norm(value)).tolist()
        contacts[side] = {'position': local(forefoot), 'heel': local(heel),
                          'forward': direction([0,-1,0]), 'up': direction([0,0,1])}
        feet[side] = {'bone': bone['name'], 'node': bone_id(raw,index),
                      **contacts[side], 'normal': direction([0,0,-1]),
                      'worldBindPosition': forefoot.tolist(), 'worldBindHeel': heel.tolist(),
                      'worldBindSoleZ': sole_z, 'soleBandMetres': .012,
                      'soleVertexCount': len(sole), 'shoeVertexCount': len(points)}
    dump(OUTPUT/'sole-contacts.json', {'schema': 2, 'space': 'own foot.L/R bind-local',
         'units': 'metres', 'method': 'lowest 12mm shoe band; front/back 15% patch centroids', 'feet': feet})
    dump(OUTPUT/'feet.json', {'contacts': contacts})


def validate(raw, metadata):
    doc = E.parse(OUTPUT/'driver.xml').getroot()
    ids = [n.get('id') for n in doc.iter() if n.get('id')]
    assert len(ids) == len(set(ids))
    for node in doc.iter():
        for field in ('source', 'url', 'target'):
            ref = node.get(field, '')
            if ref.startswith('#'):
                assert ref[1:] in ids, ref
    nodes = {n.get('id'): n for n in doc.iter(q('node'))}
    world = []
    for i,b in enumerate(raw['bones']):
        node = nodes[bone_id(raw,i)]
        assert node.get('id') == node.get('name') == node.get('sid') == bone_id(raw,i)
        local = np.fromstring(node.find(q('matrix')).text, sep=' ').reshape(4,4)
        world.append(world[b['parent']] @ local if b['parent'] >= 0 else local)
    pose = np.asarray(raw['validation_pose']).reshape(-1,4,4)
    bind_error = pose_error = 0.
    raw_positions = np.asarray(raw['positions'])
    raw_keys = defaultdict(list)
    for i,p in enumerate(np.round(raw_positions,7)):
        raw_keys[tuple(p)].append(i)
    max_influences = 0
    for controller in doc.findall('.//'+q('controller')):
        skin = controller.find(q('skin'))
        name = skin.get('source')[1:]
        geometry = doc.find('.//'+q('geometry')+'[@id="'+name+'"]')
        source_arrays = {s.get('id'): s for s in skin.findall(q('source'))}
        bind = np.fromstring(source_arrays[name+'_binds'].find(q('float_array')).text, sep=' ').reshape(-1,4,4)
        values = np.fromstring(source_arrays[name+'_weights'].find(q('float_array')).text, sep=' ')
        vw = skin.find(q('vertex_weights'))
        counts = np.fromstring(vw.find(q('vcount')).text, sep=' ', dtype=int)
        pairs = np.fromstring(vw.find(q('v')).text, sep=' ', dtype=int).reshape(-1,2)
        xyz = np.fromstring(geometry.find('.//'+q('float_array')+'[@id="'+name+'_pos_array"]').text, sep=' ').reshape(-1,3)
        max_influences = max(max_influences, int(counts.max()))
        cursor = 0
        for p,count in zip(xyz,counts):
            entries = pairs[cursor:cursor+count]
            cursor += count
            joints, weights = entries[:,0], values[entries[:,1]]
            assert 1 <= count <= raw.get('max_influences',4) and abs(weights.sum()-1) < 1e-7
            ph = np.r_[p,1]
            rebuilt = np.einsum('j,jab,jbc,c->a', weights, np.asarray(world)[joints], bind[joints], ph)[:3]
            bind_error = max(bind_error,float(np.linalg.norm(rebuilt-p)))
            predicted = np.einsum('j,jab,jbc,c->a', weights, pose[joints], bind[joints], ph)[:3]
            key = tuple(np.round(p,7))
            candidates = raw_keys[key] if key in raw_keys else np.flatnonzero(np.linalg.norm(raw_positions-p,axis=1)<1e-7)
            # Coincident seam vertices may differ in normal/UV, but the approved
            # rig has matched skin weights. Compare the best coincident point.
            error = min(np.linalg.norm(predicted-raw['validation_positions'][i]) for i in candidates)
            pose_error = max(pose_error,float(error))
        assert cursor == len(pairs)
    assert bind_error < 1e-6, bind_error
    assert pose_error < 1e-5, pose_error
    assert sum(m['triangles'] for m in metadata['meshes']) == len(raw['triangles'])
    bounds_node = doc.find('.//'+q('node')+'[@name="bounds"]')
    assert bounds_node is not None and bounds_node.find(q('instance_controller')) is None
    bounds_id = bounds_node.find(q('instance_geometry')).get('url')[1:]
    bounds_mesh = doc.find('.//'+q('geometry')+'[@id="'+bounds_id+'"]')
    corners = np.fromstring(bounds_mesh.find('.//'+q('float_array')).text, sep=' ').reshape(-1,3)
    assert corners.shape == (8,3)
    np.testing.assert_allclose(corners.min(axis=0), metadata['cullingBounds']['min'], atol=1e-8)
    np.testing.assert_allclose(corners.max(axis=0), metadata['cullingBounds']['max'], atol=1e-8)
    assert all(mesh['name'] != 'bounds' for mesh in metadata['meshes'])
    assert len(doc.findall('.//'+q('channel'))) == 1
    assert doc.find('.//'+q('channel')).get('target') == 'hotw_pose_clock/transform'
    assert all('hotw_pose_clock' not in n.text.split() for n in doc.findall('.//'+q('Name_array')))
    # Exercise the exact XML spellings consumed by sizeRig.shape's Lua patterns.
    text = (OUTPUT/'driver.xml').read_text(encoding='utf-8')
    for suffix in ('pos', 'binds', 'weights'):
        arrays = re.findall(r'<float_array[^>]*id="[^\"]+_'+suffix+r'_array"[^>]*>(.*?)</float_array>', text)
        assert len(arrays) == len(metadata['meshes'])
    for match in re.finditer(r'<skin source="#([^\"]+)">(.*?)</skin>', text):
        skin = match.group(2)
        joints = re.search(r'<Name_array[^>]*>(.*?)</Name_array>', skin).group(1).split()
        assert joints == [bone_id(raw,i) for i in range(len(raw['bones']))]
    rig_path = OUTPUT/'rig.json'
    rig_matches = None
    if rig_path.exists():
        runtime = json.loads(rig_path.read_text(encoding='utf-8'))['nodes']
        assert len(runtime) == len(raw['bones'])
        assert all(n['id'] == bone_id(raw,i) and n['name'] == b['name']
                   and n['parent'] == b['parent']+1
                   for i,(n,b) in enumerate(zip(runtime,raw['bones'])))
        rig_matches = True
    for material in json.loads((OUTPUT/'materials.json').read_text()).values():
        for field,ref in material['Stages'][0].items():
            if field.endswith('Map'):
                assert (SOURCE/'mod'/ref.lstrip('/')).is_file(), ref
    source_blend = Path(raw.get('source_blend', ASSET/'driver-rigged.blend'))
    skeleton_path = Path(raw.get('skeleton_path', ASSET/'skeleton-v2.json'))
    asset_roots=(ASSET.resolve(),(SOURCE/'assets/hotw_driver').resolve())
    assert any(source_blend.resolve().is_relative_to(root) for root in asset_roots)
    assert any(skeleton_path.resolve().is_relative_to(root) for root in asset_roots)
    assert sha(source_blend) == raw['source_sha256']
    assert sha(skeleton_path) == raw['skeleton_sha256']
    return {'boneCount': len(world), 'meshCount': len(metadata['meshes']),
            'sourceTriangles': len(raw['triangles']),
            'exportVertices': sum(m['vertices'] for m in metadata['meshes']),
            'maxInfluences': max_influences, 'serializedBindMaxErrorMetres': bind_error,
            'blenderFrame50MaxErrorMetres': pose_error,
            'approvedSourceUnchanged': True, 'clockOnlyAnimation': True,
            'nativeJointNamesMatchIds': True,
            'authoredCullingBounds': metadata['cullingBounds'],
            'sizeRigArrayPatternsMatch': True, 'runtimeRigIdsAndParentsMatch': rig_matches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=WORK/'bind.json')
    parser.add_argument('--skip-textures', action='store_true')
    parser.add_argument('--texture-source', type=Path, help='Reviewed 8K PBR atlas directory')
    args = parser.parse_args()
    if args.texture_source is None and (ASSET/'integration.json').exists():
        args.texture_source = ASSET/json.loads((ASSET/'integration.json').read_text())['textureSource']
    raw = json.loads(args.input.read_text(encoding='utf-8'))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    assert raw.get('schema') == 4 and len(raw['bones']) == 74, 'Export the shared HOTW humanoid rig first'
    metadata = collada(raw)
    if not args.skip_textures:
        dump(OUTPUT/'textures.json', textures_and_materials(raw, args.texture_source))
    sole_contacts(raw)
    report = validate(raw, metadata)
    dump(OUTPUT/'export-validation.json', report)
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
