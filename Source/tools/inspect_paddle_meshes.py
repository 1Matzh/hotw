# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Inspect disconnected steering-mesh components in the installed vehicle assets."""
from pathlib import Path
from zipfile import ZipFile
import json,sys,xml.etree.ElementTree as E
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from export_pedal_contacts import arrays,node_transform

ROOT=Path(__file__).resolve().parents[1]
GAME=Path('G:/SteamLibrary/steamapps/common/BeamNG.drive/content/vehicles')
Q=lambda n:'{http://www.collada.org/2005/11/COLLADASchema}'+n
SOURCES={
 'etk800':('etk800_paddles',), 'etkc':('etkc_paddles',),
 'sbr':('sbr_steer_paddles','sbr_steer_paddles2'),
 'scintilla':('scintilla_steering_wheel',),
 'sunburst2':('sunburst2_paddles',),
 'vivace':('vivace_paddles',),
 'vivace/ardente':('ardente_paddles',),
 'bastion':('bastion_steeringwheel',),
 'common':('steeringwheel_modern_race_01_paddles',),
}

def geometry(doc,name):
    ids={n.get('id'):n for n in doc.iter()if n.get('id')}
    found=None
    def visit(node,parent):
        nonlocal found
        transform=parent@node_transform(node)
        if node.get('name')==name:
            instance=node.find(Q('instance_geometry'))
            if instance is not None:found=(node,ids[instance.get('url')[1:]],transform)
        for child in node.findall(Q('node')):visit(child,transform)
    conversion=np.eye(4)
    up=doc.find('.//'+Q('up_axis'))
    if up is not None and up.text=='Y_UP':conversion[:3,:3]=[[1,0,0],[0,0,-1],[0,1,0]]
    for scene in doc.findall('.//'+Q('visual_scene')):
        for node in scene.findall(Q('node')):visit(node,conversion)
    return found

def components(geo,transform):
    mesh=geo.find(Q('mesh'));data=arrays(mesh);parts=[];all_points=[];triangles=[]
    positions=next(data[n.get('id')]for n in mesh.findall(Q('vertices')))
    parents=list(range(len(positions)));weld={}
    def find(i):
        while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
        return i
    def union(a,b):parents[find(a)]=find(b)
    for i,p in enumerate(positions):
        key=tuple(np.round(p,6))
        if key in weld:union(i,weld[key])
        else:weld[key]=i
    for primitive in mesh.findall(Q('triangles')):
        stride=max(int(i.get('offset','0'))for i in primitive.findall(Q('input')))+1
        vi=int(primitive.find(Q('input')+'[@semantic="VERTEX"]').get('offset','0'))
        entries=np.fromstring(primitive.find(Q('p')).text,sep=' ',dtype=int).reshape(-1,3,stride)
        for triangle in entries[:,:,vi]:
            union(int(triangle[0]),int(triangle[1]));union(int(triangle[0]),int(triangle[2]));triangles.append(triangle)
    ids={}
    for i,p in enumerate(positions):ids.setdefault(find(i),[]).append(i)
    for key,indices in ids.items():
        points=positions[indices,:3]@transform[:3,:3].T+transform[:3,3]
        parts.append({'root':key,'indices':indices,'count':len(indices),'min':points.min(0).tolist(),'max':points.max(0).tolist(),
                      'center':((points.min(0)+points.max(0))/2).tolist()})
    return sorted(parts,key=lambda p:-p['count']),parents,find

def main():
    result={}
    for car,names in SOURCES.items():
        archive=GAME/(car.split('/')[0]+'.zip')
        with ZipFile(archive)as z:
            path='vehicles/'+car+'/'+car.split('/')[-1]+'.dae'
            if path not in z.namelist():continue
            doc=E.fromstring(z.read(path))
        for name in names:
            item=geometry(doc,name)
            if not item:print('MISSING',car,name);continue
            node,geo,transform=item;parts,_,_=components(geo,transform)
            result[name]={'car':car,'nodeMatrix':transform.ravel().tolist(),'parts':parts}
            print(name,'components',len(parts),[(p['count'],np.round(p['center'],3).tolist(),np.round(np.array(p['max'])-p['min'],3).tolist())for p in parts[:20]])
    folder=ROOT/'experiments/paddle-props';folder.mkdir(parents=True,exist_ok=True)
    (folder/'components.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
