# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Inspect rigid skin components around the shared elbow joints."""
from pathlib import Path
import json,xml.etree.ElementTree as E
import numpy as np
from export_pedal_contacts import Q,arrays
ROOT=Path(__file__).resolve().parents[2];MOD=ROOT/'Source/mod'
rig=json.loads((MOD/'hotw/humanoid/rig.json').read_text());names=[n['name']for n in rig['nodes']];bind=np.array([n['bind']for n in rig['nodes']]).reshape(-1,4,4);neutral=np.array(rig['neutralPose']).reshape(-1,4,4)
def components(points,triangles):
    parent=list(range(len(points)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    def join(a,b):parent[find(a)]=find(b)
    lookup={}
    for i,p in enumerate(points):
        key=tuple(np.round(p,6))
        if key in lookup:join(i,lookup[key])
        lookup[key]=i
    for a,b,c in triangles:join(a,b);join(a,c)
    groups={}
    for i in range(len(points)):groups.setdefault(find(i),[]).append(i)
    return list(groups.values())
def skin_data(doc):
    meshes={n.get('id'):n.find(Q('mesh'))for n in doc.findall('.//'+Q('geometry'))}
    for skin in doc.findall('.//'+Q('skin')):
        mesh=meshes[skin.get('source')[1:]];data=arrays(mesh);points=data[mesh.find(Q('vertices')).get('id')]
        ss={s.get('id'):s for s in skin.findall(Q('source'))};vw=skin.find(Q('vertex_weights'));values=np.fromstring(ss[vw.find(Q('input')+'[@semantic="WEIGHT"]').get('source')[1:]].find(Q('float_array')).text,sep=' ');counts=np.fromstring(vw.find(Q('vcount')).text,sep=' ',dtype=int);pairs=np.fromstring(vw.find(Q('v')).text,sep=' ',dtype=int).reshape(-1,2)
        rows=[];cursor=0
        for count in counts:
            row={j:values[w]for j,w in pairs[cursor:cursor+count]};rows.append(row);cursor+=count
        tri=mesh.find(Q('triangles'));stride=max(int(x.get('offset'))for x in tri.findall(Q('input')))+1;triangles=np.fromstring(tri.find(Q('p')).text,sep=' ',dtype=int).reshape(-1,stride)[:,0].reshape(-1,3)
        yield skin,mesh,points,rows,triangles
if __name__=='__main__':
    for cid in ('ada','dummy_robot','robocop'):
        result=[]
        for skin,mesh,p,rows,tri in skin_data(E.parse(MOD/f'hotw/characters/{cid}/fullbody.xml').getroot()):
            posed=np.array([(sum(w*(neutral[j]@np.linalg.inv(bind[j]))for j,w in row.items())@np.r_[point,1])[:3]for point,row in zip(p,rows)])
            for comp in components(posed,tri):
                sums={}
                for i in comp:
                    for j,w in rows[i].items():sums[names[j]]=sums.get(names[j],0)+w
                top=sorted(sums.items(),key=lambda v:-v[1])[:4]
                if any('arm.'in n for n,_ in top):result.append({'mesh':skin.get('source'),'count':len(comp),'top':[(n,round(w/len(comp),3))for n,w in top]})
        print(cid,json.dumps(result),flush=True)
