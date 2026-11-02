# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Measure pedal pads and this skin's sole contacts; package vectors, not car meshes."""
from pathlib import Path
from zipfile import ZipFile
import argparse
import json
import re
import xml.etree.ElementTree as E
import numpy as np
from export_wheel_catalog import decode_jbeam
from read_cdae import read as read_cdae

ROOT = Path(__file__).resolve().parents[1]
Q = lambda tag: '{http://www.collada.org/2005/11/COLLADASchema}' + tag

def unit(v):
    return v / max(1e-12, np.linalg.norm(v))

def arrays(mesh):
    result = {}
    for source in mesh.findall(Q('source')):
        raw = source.find(Q('float_array'))
        if raw is not None:
            access = source.find('.//' + Q('accessor'))
            stride = int(access.get('stride', '1'))
            result[source.get('id')] = np.fromstring(raw.text, sep=' ').reshape(-1, stride)
    for vertices in mesh.findall(Q('vertices')):
        pos = vertices.find(Q('input') + '[@semantic="POSITION"]')
        result[vertices.get('id')] = result[pos.get('source')[1:]]
    return result

def triangles(mesh, data):
    for primitive in list(mesh):
        if primitive.tag not in (Q('triangles'), Q('polylist')):
            continue
        inputs = primitive.findall(Q('input'))
        stride = max(int(i.get('offset', '0')) for i in inputs) + 1
        vertex = next(i for i in inputs if i.get('semantic') == 'VERTEX')
        indices = np.fromstring(primitive.find(Q('p')).text, sep=' ', dtype=int).reshape(-1, stride)
        points = data[vertex.get('source')[1:]][indices[:, int(vertex.get('offset', '0'))], :3]
        counts = [3] * (len(points)//3) if primitive.tag == Q('triangles') else np.fromstring(primitive.find(Q('vcount')).text, sep=' ', dtype=int)
        start = 0
        for count in counts:
            polygon = points[start:start+count]
            for i in range(1, count-1):
                yield np.array([polygon[0], polygon[i], polygon[i+1]])
            start += count

def node_transform(node):
    out = np.eye(4)
    for child in node:
        a = np.eye(4)
        if child.tag == Q('matrix'):
            a = np.fromstring(child.text, sep=' ').reshape(4, 4)
        elif child.tag == Q('translate'):
            a[:3, 3] = np.fromstring(child.text, sep=' ')
        elif child.tag == Q('scale'):
            a[:3, :3] = np.diag(np.fromstring(child.text, sep=' '))
        elif child.tag == Q('rotate'):
            v = np.fromstring(child.text, sep=' ')
            x, y, z = unit(v[:3]); angle = np.deg2rad(v[3]); c, s = np.cos(angle), np.sin(angle)
            skew = np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
            a[:3,:3] = np.eye(3)*c+(1-c)*np.outer([x,y,z],[x,y,z])+s*skew
        else:
            continue
        out = out @ a
    return out

def measure_pad(geo, transform):
    # The imported prop already owns the node's orientation and pivot. Bake
    # scale into local points, but never add the DAE pivot a second time.
    linear = transform[:3,:3]
    scales = np.linalg.norm(linear, axis=0)
    rotation = linear @ np.diag(1/scales)
    tris=(tri*scales for tri in triangles(geo.find(Q('mesh')),arrays(geo.find(Q('mesh')))))
    return measure_triangles(tris,rotation)

def measure_triangles(tris,rotation):
    groups = []
    for tri in tris:
        normal = np.cross(tri[1]-tri[0], tri[2]-tri[0]); area = np.linalg.norm(normal)*.5
        if area < 1e-10:
            continue
        normal = unit(normal); world_normal = rotation @ normal
        # Stock vehicles use +Y rearward, +Z upward. Both hanging and floor
        # pedals expose their pad toward the driver, unlike the back/shaft.
        facing = float(world_normal @ unit(np.array([0., 1., .65])))
        if facing < .35:
            continue
        center = tri.mean(axis=0)
        group = next((g for g in groups if g['normal'] @ normal > .96 and abs((center-g['point']) @ normal) < .008), None)
        if group is None:
            group = {'normal': normal, 'point': center, 'triangles': [], 'vertices': [], 'area': 0., 'score': 0.}
            groups.append(group)
        group['triangles'].append((center, normal, area)); group['area'] += area; group['score'] += area*facing*facing
        group['vertices'].extend(tri)
    if not groups:
        return None
    lateral=rotation.T@np.array([1.,0.,0.])
    for group in groups:
        width=float(np.ptp(np.array(group['vertices'])@lateral))
        # A flat lever can have more coplanar area than each individual face
        # of a curved/ridged pad. Its narrow width identifies it as a shaft.
        group['score']*=min(width/.04,1.)**2
    group = max(groups, key=lambda g:g['score'])
    center = sum(p*a for p,n,a in group['triangles'])/group['area']
    normal = unit(sum(n*a for p,n,a in group['triangles']))
    up = rotation.T @ np.array([0.,0.,1.])
    tangent = up-normal*(up @ normal)
    if np.linalg.norm(tangent) < .15:
        up = rotation.T @ np.array([0.,-1.,0.]); tangent = up-normal*(up @ normal)
    forward=unit(tangent);side=unit(np.cross(forward,normal));vertices=np.array(group['vertices'])
    return {'position': center.tolist(), 'normal': normal.tolist(), 'forward': forward.tolist(), 'area': float(group['area']),
            'width':float(np.ptp(vertices@side)), 'length':float(np.ptp(vertices@forward))}

def cached_pads(raw,wanted):
    _,doc=read_cdae(raw);v=doc['vectors']
    def array(name,dtype):
        value=v[name]
        return np.frombuffer(value['data'],dtype=dtype).reshape(value['count'],value['size']//np.dtype(dtype).itemsize)
    objects=array('objects','<i4');nodes=array('nodes','<i4')
    translations=array('defaultTranslations','<f4');rotations=array('defaultRotations','<i2')/32767
    world=[]
    for i,node in enumerate(nodes):
        x,y,z,w=unit(rotations[i])
        # Torque's stored quaternion convention is the transpose of the
        # conventional matrix; CDAE vertices have already baked import scale.
        r=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                    [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                    [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]).T
        local=np.eye(4);local[:3,:3]=r;local[:3,3]=translations[i]
        world.append(world[node[1]]@local if node[1]>=0 else local)
    result={}
    for obj in objects:
        name=doc['names'][obj[0]]
        if name not in wanted:continue
        mesh=doc['meshes'][obj[2]]
        if mesh['type']!=0:continue
        points=np.frombuffer(mesh['verts']['data'],dtype='<f4').reshape(-1,3)
        indices=np.frombuffer(mesh['indices']['data'],dtype='<u'+str(mesh['indices']['size']))
        primitives=np.frombuffer(mesh['primitives']['data'],dtype='<u4').reshape(-1,3)
        tris=[]
        for start,count,flags in primitives:
            if int(flags)&0xc0000000:raise ValueError('Unsupported cached pedal topology')
            tris.extend(points[indices[start:start+count]].reshape(-1,3,3))
        measured=measure_triangles(tris,world[obj[3]][:3,:3])
        if measured:result[name]=measured
    return result

def foot_contacts(folder=None,write=True):
    folder = Path(folder) if folder is not None else ROOT/'mod/hotw/rigged'
    doc = E.parse(folder/('fullbody.xml' if (folder/'fullbody.xml').exists() else 'fullbody.dae')).getroot()
    shared = ROOT/'mod/hotw/rigged'
    clip = E.parse(shared/'driver.dae').getroot()
    meta = json.loads((shared/'skeleton.json').read_text())
    ids = {e.get('id'):e for e in clip.iter() if e.get('id')}
    world = {}; by_id = {}
    for bone in meta['bones']:
        a = np.fromstring(ids[bone['id']+'_anim_pose_array'].text, sep=' ').reshape(-1,4,4)[meta['neutral']-1]
        if bone['parent']:
            a = by_id[meta['bones'][bone['parent']-1]['id']] @ a
        world[bone['name']] = a; by_id[bone['id']] = a
    geometries = {g.get('id'):g for g in doc.findall('.//'+Q('geometry'))}
    surfaces = {'L':[], 'R':[]}
    info_path=folder/'fullbody.json'
    info=json.loads(info_path.read_text()) if info_path.exists() else {}
    extension=info.get('calfSkin',{}).get('footNodeRole')=='calf_extension'
    if info.get('nativeReady'):
        scale=np.linalg.norm(next(iter(world.values()))[:3,0])
        for matrix in world.values():matrix[:3,:3]/=scale
    foot_ids={side:{b['id'] for b in meta['bones'] if b['name'].endswith(('Hill_'+side,) if extension else ('Hill_'+side,'Foot_'+side))} for side in ('L','R')}
    for skin in doc.findall('.//'+Q('skin')):
        mesh = geometries[skin.get('source')[1:]].find(Q('mesh')); data = arrays(mesh)
        positions = data[next(iter(mesh.findall(Q('vertices')))).get('id')]
        sources = {s.get('id'):s for s in skin.findall(Q('source'))}
        joints = sources[skin.find(Q('joints')+'/'+Q('input')+'[@semantic="JOINT"]').get('source')[1:]].find(Q('Name_array')).text.split()
        bind_src = sources[skin.find(Q('joints')+'/'+Q('input')+'[@semantic="INV_BIND_MATRIX"]').get('source')[1:]]
        binds = np.fromstring(bind_src.find(Q('float_array')).text,sep=' ').reshape(-1,4,4)
        vw = skin.find(Q('vertex_weights')); inputs = vw.findall(Q('input'))
        weight_input = next(i for i in inputs if i.get('semantic')=='WEIGHT')
        weights = np.fromstring(sources[weight_input.get('source')[1:]].find(Q('float_array')).text,sep=' ')
        stride = max(int(i.get('offset')) for i in inputs)+1
        ji = int(next(i for i in inputs if i.get('semantic')=='JOINT').get('offset')); wi=int(weight_input.get('offset'))
        pairs = np.fromstring(vw.find(Q('v')).text,sep=' ',dtype=int).reshape(-1,stride)
        counts = np.fromstring(vw.find(Q('vcount')).text,sep=' ',dtype=int)
        start=0;posed=[];strengths={'L':[], 'R':[]}
        for p,count in zip(positions,counts):
            influences=pairs[start:start+count];start+=count
            point=sum(weights[row[wi]]*(by_id[joints[row[ji]]]@binds[row[ji]]@np.r_[p,1])[:3] for row in influences)
            posed.append(point)
            for side in ('L','R'):
                strengths[side].append(sum(weights[row[wi]] for row in influences if joints[row[ji]] in foot_ids[side]))
        for side in ('L','R'):
            # Append foot influence to each posed point so triangle traversal
            # retains its vertex membership, without matching float positions.
            vertex_data={k:np.column_stack([posed,strengths[side]]) for k in data if k==next(iter(mesh.findall(Q('vertices')))).get('id')}
            for primitive in mesh.findall(Q('triangles')):
                inputs=primitive.findall(Q('input'));stride=max(int(i.get('offset','0')) for i in inputs)+1
                v=next(i for i in inputs if i.get('semantic')=='VERTEX')
                indices=np.fromstring(primitive.find(Q('p')).text,sep=' ',dtype=int).reshape(-1,stride)[:,int(v.get('offset','0'))].reshape(-1,3)
                rows=vertex_data[v.get('source')[1:]][indices]
                surfaces[side].extend(rows[(rows[:,:,3]>.85).all(axis=1),:,:3])
    result={}
    for side in ('L','R'):
        ankle=world['DRIVER:RIG_Hill_'+side];toe=world['DRIVER:RIG_Foot_'+side][:3,3]
        hint=unit(toe-ankle[:3,3]);up_hint=unit(np.cross(hint,[1.,0.,0.]))
        groups=[]
        for tri in surfaces[side]:
            normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);area=np.linalg.norm(normal)*.5
            if area<1e-9:continue
            normal=unit(normal);center=tri.mean(axis=0)
            if normal@up_hint>-.25:continue
            group=next((g for g in groups if g['normal']@normal>.97 and abs((center-g['point'])@normal)<.004),None)
            if group is None:
                group={'normal':normal,'point':center,'faces':[],'area':0.};groups.append(group)
            group['faces'].append((tri,center,normal,area));group['area']+=area
        assert groups, 'Missing boot sole faces'
        sole=max(groups,key=lambda g:g['area'])
        up=-unit(sum(n*a for t,p,n,a in sole['faces']))
        forward=unit(hint-up*(hint@up))
        center=sum(p*a for t,p,n,a in sole['faces'])/sole['area']
        # The left boot has a separate curved toe section, not coplanar with
        # its largest sole patch. Do not mistake the end of that patch for
        # the tip of the complete shoe. Keep already-correct contacts intact.
        faces=[t for t,_,_,_ in sole['faces']]
        toe_faces=[]
        for tri in surfaces[side]:
            normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);size=np.linalg.norm(normal)
            height=(tri.mean(axis=0)-center)@up
            if size>1e-9 and normal@up/size<-.25 and -.005<height<.035:toe_faces.append(tri)
        patch_end=max(float(p@forward) for t in faces for p in t)
        if toe_faces and max(float(p@forward) for t in toe_faces for p in t)>patch_end+.03:
            faces=toe_faces
        # Use a point on the forward sole, 8 mm behind its leading edge.
        # Clip the measured sole triangles instead of projecting an arbitrary
        # point outside the boot or using the ankle/whole-sole centroid.
        leading=max(float(p@forward) for t in faces for p in t)
        plane=leading-.008
        front_faces=[]
        for tri in faces:
            polygon=[]
            for a,b in zip(tri,np.roll(tri,-1,axis=0)):
                da,db=float(a@forward-plane),float(b@forward-plane)
                if da>=0:polygon.append(a)
                if (da>=0)!=(db>=0):polygon.append(a+(b-a)*(da/(da-db)))
            for i in range(1,len(polygon)-1):
                t=np.array([polygon[0],polygon[i],polygon[i+1]])
                area=np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))*.5
                if area>1e-10:front_faces.append((t.mean(axis=0),area))
        assert front_faces,'Missing toe sole contact'
        contact=sum(p*a for p,a in front_faces)/sum(a for p,a in front_faces)
        scale=np.linalg.norm(ankle[:3,0])
        inv=np.linalg.inv(ankle[:3,:3]/scale)
        heel=contact-forward*(contact@forward-min(float(p@forward) for t in faces for p in t))
        result[side]={'position':(inv@(contact-ankle[:3,3])).tolist(), 'forward':unit(inv@forward).tolist(), 'up':unit(inv@up).tolist(), 'heel':(inv@(heel-ankle[:3,3])).tolist(), 'soleArea':float(sole['area']), 'contactRegion':'toe', 'toeInset':float(leading-contact@forward)}
    document={'schema':1,'source':'Current full-body skin, neutral sole contact relative to RIG_Hill','contacts':result}
    if write:(folder/'feet.json').write_text(json.dumps(document,indent=2)+'\n',encoding='utf-8')
    return document

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game',type=Path,default=Path('G:/SteamLibrary/steamapps/common/BeamNG.drive'))
    args=parser.parse_args(); wanted=set(); archives=sorted((args.game/'content/vehicles').glob('*.zip'))
    for archive in archives:
        with ZipFile(archive) as z:
            for path in z.namelist():
                if not path.endswith('.jbeam'):continue
                text=z.read(path).decode('utf-8-sig')
                if not re.search(r'\[\s*"(?:throttle|brake|clutch)"\s*,\s*"[^"\n]*pedal',text,re.I):continue
                # Some shipped interiors have a stray comma between a part's
                # colon and its object. BeamNG tolerates it; our strict reader
                # needs that separator removed (outside quoted strings).
                text=re.sub(r'(:\s*),\s*(?=\{)',r'\1',text)
                try: parts=decode_jbeam(text)
                except Exception as exc: raise ValueError(f'{archive.name}:{path}: {exc}') from exc
                for part in parts.values():
                    if not isinstance(part,dict):continue
                    for row in part.get('props',[]):
                        if isinstance(row,list) and len(row)>1 and row[0] in ('throttle','brake','clutch') and isinstance(row[1],str):
                            name=row[1].lower()
                            if ('pedal' in name or name.endswith(('gasp','brakep','clutchp'))) and not any(s in name for s in ('shaft','rod','_arm')):
                                wanted.add(row[1])
    contacts={}
    for archive in archives:
        with ZipFile(archive) as z:
            for path in z.namelist():
                if not path.endswith('.dae'):continue
                raw=z.read(path)
                if not any(name.encode() in raw for name in wanted-contacts.keys()):continue
                doc=E.fromstring(raw); geos={g.get('id'):g for g in doc.findall('.//'+Q('geometry'))}
                conversion=np.eye(4)
                axis=doc.find('.//'+Q('up_axis'))
                if axis is not None and axis.text=='Y_UP':conversion[:3,:3]=[[1,0,0],[0,0,-1],[0,1,0]]
                def visit(node,parent):
                    transform=parent@node_transform(node);name=node.get('name')
                    inst=node.find(Q('instance_geometry'))
                    if name in wanted and inst is not None and name not in contacts:
                        measured=measure_pad(geos[inst.get('url')[1:]],transform)
                        if measured:contacts[name]=measured
                    for child in node.findall(Q('node')):visit(child,transform)
                for scene in doc.findall('.//'+Q('visual_scene')):
                    for node in scene.findall(Q('node')):visit(node,conversion)
    # A few shipped older vehicles contain only the cached shape. Read those
    # official pad faces too rather than guessing contact at the hinge.
    for archive in archives:
        with ZipFile(archive) as z:
            for path in z.namelist():
                if not path.endswith('.cdae'):continue
                remaining=wanted-contacts.keys()
                if not remaining:break
                raw=z.read(path)
                if not any(name.encode() in raw for name in remaining):continue
                contacts.update(cached_pads(raw,remaining))
    payload={'schema':1,'source':'Measured official pedal-pad faces; prop-local meters, pivot excluded', 'pedals':dict(sorted(contacts.items()))}
    (ROOT/'mod/hotw/pedalContacts.json').write_text(json.dumps(payload,indent=2)+'\n',encoding='utf-8')
    foot_contacts()
    print(f'Measured {len(contacts)}/{len(wanted)} pedal meshes. Unresolved: {sorted(wanted-contacts.keys())}')

if __name__=='__main__':main()
