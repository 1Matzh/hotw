# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Render real textured model portraits offline with a small CPU z-buffer.

This intentionally has no runtime/game or Blender dependency. Portraits are
packaged PNGs, so opening the character menu never spawns another character.
"""
from pathlib import Path
import numpy as np
from PIL import Image
from io import BytesIO
import struct


def unit(v):
    return np.asarray(v)/np.linalg.norm(v)


def render(meshes, destination, resolution=1024, focus=None, height=.91, direction=None):
    size = int(resolution)
    assert 256 <= size <= 2048
    up = unit([0,.37460658,.92718387])
    view = unit(direction if direction is not None else [.24,-.92718387,.37460658])
    right = unit(np.cross(up,view)); up = unit(np.cross(view,right))
    points = np.concatenate([m['positions'] for m in meshes])
    upper = float(np.max(points@up))+.025
    center_x = float(np.median(points@right))
    if focus is not None:
        center_x = float(np.asarray(focus)@right)
        upper = float(np.asarray(focus)@up)+height*.5
    scale = size/height
    yy,xx = np.mgrid[0:size,0:size]
    light = np.clip(1-np.sqrt(((xx-size*.5)/size)**2+((yy-size*.3)/size)**2),0,1)
    color = np.stack([20+light*16,24+light*17,31+light*20],axis=-1)
    depth = np.full((size,size),-np.inf)
    illumination = unit(view+up*.9+right*.3)
    images = {}
    for mesh in meshes:
        points = mesh['positions']
        # Interpolate smooth vertex lighting rather than exposing every
        # triangle as a flat patch in the larger portraits.
        triangles=mesh['indices']
        face_normals=np.cross(points[triangles[:,1]]-points[triangles[:,0]],points[triangles[:,2]]-points[triangles[:,0]])
        normals=np.zeros_like(points)
        for corner in range(3):np.add.at(normals,triangles[:,corner],face_normals)
        normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-12)
        lighting=.6+.4*np.abs(normals@illumination)
        projected = np.column_stack([(points@right-center_x)*scale+size*.5,(upper-points@up)*scale,points@view])
        path = str(mesh['texture'])
        if path not in images:
            raw=bytearray(Path(path).read_bytes())
            if raw[:4]==b'DDS 'and raw[84:88]==b'DX10'and struct.unpack_from('<I',raw,128)[0]==78:struct.pack_into('<I',raw,128,77)
            image = Image.open(BytesIO(raw)).convert('RGBA')
            image.thumbnail((2048,2048))
            images[path] = np.asarray(image)
        texture = images[path]; th,tw = texture.shape[:2]
        for indices in mesh['indices']:
            p = projected[indices]
            x0 = max(0,int(np.floor(p[:,0].min())));x1 = min(size-1,int(np.ceil(p[:,0].max())))
            y0 = max(0,int(np.floor(p[:,1].min())));y1 = min(size-1,int(np.ceil(p[:,1].max())))
            if x1<x0 or y1<y0:
                continue
            a,b,c = p
            denominator = (b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(denominator)<1e-6:
                continue
            y,x = np.mgrid[y0:y1+1,x0:x1+1];x=x+.5;y=y+.5
            u = ((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/denominator
            v = ((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/denominator
            w = 1-u-v
            z = u*a[2]+v*b[2]+w*c[2]
            block = depth[y0:y1+1,x0:x1+1]
            mask = (u>=0)&(v>=0)&(w>=0)&(z>block)
            if not mask.any():
                continue
            uv = mesh['uv'][indices]
            tx = np.clip(np.mod(u*uv[0,0]+v*uv[1,0]+w*uv[2,0],1)*tw,0,tw-1).astype(int)
            ty = np.clip(np.mod(u*uv[0,1]+v*uv[1,1]+w*uv[2,1],1)*th,0,th-1).astype(int)
            samples = texture[ty,tx]
            if mesh.get('alphaTest',True):
                mask &= samples[:,:,3]>=90
            shade=u*lighting[indices[0]]+v*lighting[indices[1]]+w*lighting[indices[2]]
            rgb = np.clip(samples[:,:,:3].astype(float)*shade[:,:,None],0,255)
            color[y0:y1+1,x0:x1+1][mask] = rgb[mask]
            block[mask] = z[mask]
    destination = Path(destination)
    destination.parent.mkdir(parents=True,exist_ok=True)
    Image.fromarray(color.astype('uint8')).save(destination,optimize=True)


def from_dae(folder, pose=None):
    import json
    import xml.etree.ElementTree as E
    from export_pedal_contacts import arrays, Q
    ROOT=Path(__file__).resolve().parents[1]
    info=json.loads((Path(folder)/'fullbody.json').read_text())
    shared=info.get('skeletonProfile')=='hotw-humanoid-v4'
    if shared:
        rig=json.loads((ROOT/'mod/hotw/humanoid/rig.json').read_text());meta={'bones':rig['nodes']};neutral={n['name']:np.array(p).reshape(4,4)for n,p in zip(rig['nodes'],rig['neutralPose'])}
    else:
        from export_characters import reference
        _, meta, neutral, _ = reference()
    if info.get('nativeReady')and not shared:
        scale=np.linalg.norm(next(iter(neutral.values()))[:3,0])
        for matrix in neutral.values():matrix[:3,:3]/=scale
    poses = {b['id']:neutral[b['name']] for b in meta['bones']}
    if pose is not None:poses={b['id']:np.asarray(p).reshape(4,4) for b,p in zip(meta['bones'],pose)}
    profile_path=ROOT/'mod/hotw/eyeRig.json'
    if profile_path.exists()and not shared:
        cid='default'if Path(folder).name=='rigged'else Path(folder).name
        profile=json.loads(profile_path.read_text(encoding='utf-8'))['characters'].get(cid)
        if profile:
            for side,id in [('L','joint_55'),('R','joint_56')]:
                local=np.eye(4);local[:3,3]=profile['eyes'][side]['position'];poses[id]=poses['joint_4']@local
    filename='driver.xml'if shared and Path(folder).name=='humanoid'else'fullbody.xml'if (Path(folder)/'fullbody.xml').exists()else'fullbody.dae'
    doc = E.parse(Path(folder)/filename).getroot()
    materials_path = Path(folder)/'materials.json'
    if not materials_path.exists():
        materials_path = Path(folder).parent/'fullbody.materials.json'
    materials = json.loads(materials_path.read_text())
    if (ROOT/'mod/hotw/main.materials.json').is_file():materials.update(json.loads((ROOT/'mod/hotw/main.materials.json').read_text()))
    meshes = {n.get('id'):n.find(Q('mesh')) for n in doc.findall('.//'+Q('geometry'))}
    output = []
    for skin in doc.findall('.//'+Q('skin')):
        name = skin.get('source')[1:]
        if 'neck_cover' in name:
            continue
        mesh = meshes[name]; data = arrays(mesh)
        positions = data[mesh.find(Q('vertices')).get('id')]
        sources = {s.get('id'):s for s in skin.findall(Q('source'))}
        joints = skin.find(Q('joints'))
        names = sources[joints.find(Q('input')+'[@semantic="JOINT"]').get('source')[1:]].find(Q('Name_array')).text.split()
        inverse = np.fromstring(sources[joints.find(Q('input')+'[@semantic="INV_BIND_MATRIX"]').get('source')[1:]].find(Q('float_array')).text,sep=' ').reshape(-1,4,4)
        frames = [poses[n]@b for n,b in zip(names,inverse)]
        vw = skin.find(Q('vertex_weights'))
        weight_source = vw.find(Q('input')+'[@semantic="WEIGHT"]').get('source')[1:]
        weights = np.fromstring(sources[weight_source].find(Q('float_array')).text,sep=' ')
        counts = np.fromstring(vw.find(Q('vcount')).text,sep=' ',dtype=int)
        pairs = np.fromstring(vw.find(Q('v')).text,sep=' ',dtype=int).reshape(-1,2)
        posed = []; start=0
        for p,count in zip(positions,counts):
            posed.append((sum(weights[w]*frames[j] for j,w in pairs[start:start+count]) @ np.r_[p,1])[:3]);start+=count
        primitive = mesh.find(Q('triangles'))
        uv_input = primitive.find(Q('input')+'[@semantic="TEXCOORD"]')
        uv = data[uv_input.get('source')[1:]].copy();uv[:,1]=1-uv[:,1]
        indices = np.fromstring(primitive.find(Q('p')).text,sep=' ',dtype=int).reshape(-1,3)[:,0].reshape(-1,3)
        mat = materials[primitive.get('material')]
        stage=mat['Stages'][0]
        texture_ref=stage.get('baseColorMap',stage.get('diffuseMap'))
        prefix='/hotw/characters/'+Path(folder).name+'/'
        local=Path(folder)/texture_ref[len(prefix):]if texture_ref.startswith(prefix)else None
        texture=local if local and local.is_file()else ROOT/'mod'/texture_ref.lstrip('/')
        if texture.suffix=='.dds'and texture.with_suffix('.png').is_file():texture=texture.with_suffix('.png')
        output.append({'positions':np.array(posed),'uv':uv,'indices':indices,'alphaTest':mat.get('alphaTest',False),'texture':texture,'name':name,'material':primitive.get('material')})
    return output


if __name__ == '__main__':
    from export_characters import ROOT
    render(from_dae(ROOT/'mod/hotw/rigged'),ROOT/'mod/ui/ui-vue/mods/hotw/assets/characters/default.png')
