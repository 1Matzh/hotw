# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Repair the Robocop glove surface normals without changing its rig or shape."""
from pathlib import Path
import xml.etree.ElementTree as E
import numpy as np
Q=lambda tag:'{http://www.collada.org/2005/11/COLLADASchema}'+tag

def polish_robocop_normals(path):
    E.register_namespace('',Q('')[1:-1])
    tree=E.parse(path);groups={}
    for mesh in tree.getroot().findall('.//'+Q('mesh')):
        tri=mesh.find(Q('triangles'))
        if tri is None:continue
        mat=tri.get('material')
        if mat not in {'hotw_character_robocop_0','hotw_character_robocop_1'}:continue
        sources={s.get('id'):s for s in mesh.findall(Q('source'))}
        get=lambda key:np.fromstring(sources[key].find(Q('float_array')).text,sep=' ').reshape(-1,3)
        positions=get(mesh.find(Q('vertices')+'/'+Q('input')).get('source')[1:])
        inputs=tri.findall(Q('input'));stride=max(int(i.get('offset'))for i in inputs)+1
        indices=np.fromstring(tri.find(Q('p')).text,sep=' ',dtype=int).reshape(-1,3,stride)
        ni=next(i for i in inputs if i.get('semantic')=='NORMAL')
        assert np.array_equal(indices[:,:,0],indices[:,:,int(ni.get('offset'))]),'Split normals require a corner mapping'
        target=sources[ni.get('source')[1:]].find(Q('float_array'))
        groups.setdefault(mat,[]).append((positions,indices[:,:,0],target))
    for meshes in groups.values():
        sums={}
        for p,faces,_ in meshes:
            for face in faces:
                points=p[face];cross=np.cross(points[1]-points[0],points[2]-points[0]);length=np.linalg.norm(cross)
                if length<1e-14:continue
                normal=cross/length
                for corner,index in enumerate(face):
                    a=points[(corner+1)%3]-points[corner];b=points[(corner+2)%3]-points[corner]
                    angle=np.arctan2(np.linalg.norm(np.cross(a,b)),a@b)
                    key=tuple(np.round(p[index],6));sums[key]=sums.get(key,np.zeros(3))+normal*angle
        for p,_,target in meshes:
            old=np.fromstring(target.text,sep=' ').reshape(-1,3);normals=[]
            for vertex,prior in zip(p,old):
                value=sums.get(tuple(np.round(vertex,6)),prior);length=np.linalg.norm(value)
                normals.append(value/length if length>1e-10 else prior)
            target.text=' '.join(f'{x:.9g}'for x in np.asarray(normals).ravel())
    assert set(groups)=={'hotw_character_robocop_0','hotw_character_robocop_1'}
    tree.write(path,encoding='utf-8',xml_declaration=True)

if __name__=='__main__':
    polish_robocop_normals(Path(__file__).resolve().parents[1]/'mod/hotw/characters/robocop/fullbody.xml')
    print('Smoothed both Robocop glove surfaces; topology, positions, UVs and skin unchanged.')
