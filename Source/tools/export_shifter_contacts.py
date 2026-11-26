# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Measure official prop grip points offline; ship vectors, never vehicle meshes."""
from pathlib import Path
from zipfile import ZipFile
import argparse
import json
import re
import xml.etree.ElementTree as E
import numpy as np
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'vendor'))
from export_pedal_contacts import arrays, node_transform
from read_cdae import read as read_cdae

ROOT=Path(__file__).resolve().parents[1]
Q=lambda name:'{http://www.collada.org/2005/11/COLLADASchema}'+name
LEVER=re.compile(r'shifter|shiftknob|gear_?lever|gear_?selector|shift_?lever',re.I)
AUX=re.compile(r'paddle|base|housing|gate|boot|details|panel|button|mount|cable|rod|decal|cover|indicator',re.I)

def grip(points,rotation,name):
    """Use the knob-sized end, rather than the origin/centre of a long shaft."""
    if 'knob' in name.lower() or 'sphere' in name.lower():
        return (points.min(0)+points.max(0))*.5
    upright=points@rotation.T
    span=np.ptp(upright,axis=0)
    if max(span)<.10:return (points.min(0)+points.max(0))*.5
    _,_,axes=np.linalg.svd(upright-upright.mean(0),full_matrices=False)
    axis=axes[0]
    if abs(axis[2])>.6 and 'column' not in name.lower():
        selected=points[upright[:,2]>=upright[:,2].max()-.055]
    else:
        # A column selector's collar can be wider than its handle. Its grasp
        # is at the free end, away from the prop-local pivot, not at the
        # thickest window near that collar (notably the Miramar).
        distance=np.linalg.norm(points,axis=1)
        selected=points[distance>=distance.max()-.05]
    return (selected.min(0)+selected.max(0))*.5

def extract(raw,wanted,measure=grip):
    doc=E.fromstring(raw);geos={g.get('id'):g for g in doc.findall('.//'+Q('geometry'))}
    conversion=np.eye(4)
    if doc.findtext('.//'+Q('up_axis'))=='Y_UP':conversion[:3,:3]=[[1,0,0],[0,0,-1],[0,1,0]]
    result={}
    def visit(node,parent):
        transform=parent@node_transform(node);name=node.get('name','')
        inst=node.find(Q('instance_geometry'))
        if name in wanted and inst is not None:
            mesh=geos[inst.get('url')[1:]].find(Q('mesh'))
            pos=mesh.find(Q('vertices')+'/'+Q('input')+'[@semantic="POSITION"]')
            points=arrays(mesh)[pos.get('source')[1:]][:,:3]
            scales=np.linalg.norm(transform[:3,:3],axis=0)
            rotation=transform[:3,:3]@np.diag(1/scales)
            # The live prop already contains its pivot/orientation; bake ONLY
            # scale, just as in the official pedal contact exporter.
            result[name]=measure(points*scales,rotation,name).round(7).tolist()
        for child in node.findall(Q('node')):visit(child,transform)
    for scene in doc.findall('.//'+Q('visual_scene')):
        for node in scene.findall(Q('node')):visit(node,conversion)
    return result

def extract_cached(raw,wanted,measure=grip):
    _,doc=read_cdae(raw);vectors=doc['vectors']
    def array(name,dtype):
        value=vectors[name]
        return np.frombuffer(value['data'],dtype=dtype).reshape(value['count'],value['size']//np.dtype(dtype).itemsize)
    nodes=array('nodes','<i4');rotations=array('defaultRotations','<i2')/32767
    world=[]
    for i,node in enumerate(nodes):
        q=rotations[i]/np.linalg.norm(rotations[i]);x,y,z,w=q
        r=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                    [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                    [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]).T
        world.append(world[node[1]]@r if node[1]>=0 else r)
    result={}
    for obj in array('objects','<i4'):
        name=doc['names'][obj[0]]
        if name not in wanted:continue
        mesh=doc['meshes'][obj[2]]
        if mesh['type'] not in (0,3):continue
        points=np.frombuffer(mesh['verts']['data'],dtype='<f4').reshape(-1,3)
        result[name]=measure(points,world[obj[3]],name).round(7).tolist()
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game',type=Path,default=Path('G:/SteamLibrary/steamapps/common/BeamNG.drive'))
    args=parser.parse_args();archives=sorted((args.game/'content/vehicles').glob('*.zip'))
    wanted=set()
    for archive in archives:
        with ZipFile(archive)as z:
            for path in z.namelist():
                if not path.endswith('.jbeam'):continue
                text=z.read(path).decode('utf-8-sig')
                for func,name in re.findall(r'^\s*\[\s*"([^"\n]+)"\s*,\s*"([^"\n]+)"\s*,',text,re.M):
                    if LEVER.search(name)and not AUX.search(name)and re.search(r'gear|axis|lever',func,re.I):wanted.add(name)
    contacts={};sources={}
    for archive in archives:
        with ZipFile(archive)as z:
            for path in z.namelist():
                if not path.endswith('.dae'):continue
                raw=z.read(path);remaining=wanted-contacts.keys()
                if not remaining or not any(n.encode()in raw for n in remaining):continue
                for name,point in extract(raw,remaining).items():contacts[name]=point;sources[name]=path
    # Some current game meshes exist only in the supplied binary; source DAE
    # files can predate them. Read those installed binaries offline as well.
    for model in ('hopper','van','nine'):
        with ZipFile(args.game/'content/vehicles'/f'{model}.zip')as z:
            for path in z.namelist():
                if not path.endswith('.cdae'):continue
                remaining=wanted-contacts.keys()
                if not remaining:break
                for name,point in extract_cached(z.read(path),remaining).items():contacts[name]=point;sources[name]=path
    document={'schema':1,'source':'Official prop-local grip measurements; scale baked, pivot/orientation supplied by live prop.',
              'props':dict(sorted(contacts.items())),'sources':dict(sorted(sources.items()))}
    (ROOT/'mod/hotw/shifterContacts.json').write_text(json.dumps(document,indent=2)+'\n',encoding='utf-8')
    print(f'Exported {len(contacts)} official prop contacts; unmeasured: {sorted(wanted-contacts.keys())}')

if __name__=='__main__':main()
