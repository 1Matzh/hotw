# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Add importer-only seated bounds without editing any rendered character data."""
from pathlib import Path
import argparse,hashlib,json,sys
import xml.etree.ElementTree as E
import numpy as np
ROOT=Path(__file__).resolve().parents[2];MOD=ROOT/'Source/mod'
Q=lambda tag:'{http://www.collada.org/2005/11/COLLADASchema}'+tag
E.register_namespace('','http://www.collada.org/2005/11/COLLADASchema')

def sampled_poses():
    sys.path.insert(0,str(ROOT/'Source/tools/vendor'))
    from lupa.luajit21 import LuaRuntime
    lua=LuaRuntime(unpack_returned_tuples=True)
    def table(value):
        if isinstance(value,dict):return lua.table_from({k:table(v)for k,v in value.items()})
        if isinstance(value,list):return lua.table_from([table(v)for v in value])
        return value
    lua.execute("package.path=.....'/?.lua;'..package.path",str(MOD/'lua/common').replace('\\','/'))
    adapter=lua.eval("require('hotw/humanoidRig')")
    profile=json.loads((MOD/'hotw/humanoid/rig.json').read_text());spec=table({'sizes':{'body':1,'hands':1,'feet':1}})
    adapter.prepare(spec,table(profile))
    source=json.loads((ROOT/'Source/animations/Imported_Reference/motion-samples.json').read_text())
    samples=[source['neutral']]+[clip['poses'][i]for clip in source['clips'].values()for i in sorted({0,len(clip['poses'])//2,len(clip['poses'])-1})]
    poses=[]
    for sample in samples:
        _,world=adapter.pose(spec,table(sample))
        poses.append(np.array([[world[i][j]for j in range(1,17)]for i in range(1,len(profile['nodes'])+1)]).reshape(-1,4,4))
    return profile,poses

def surfaces(doc,profile,poses):
    names={node['id']:i for i,node in enumerate(profile['nodes'])}
    geometries={node.get('id'):node for node in doc.findall('.//'+Q('geometry'))}
    for skin in doc.findall('.//'+Q('skin')):
        geometry=geometries[skin.get('source')[1:]]
        positions=geometry.find('.//'+Q('vertices')+'/'+Q('input')+'[@semantic="POSITION"]').get('source')[1:]
        points=np.fromstring(geometry.find('.//'+Q('source')+'[@id="'+positions+'"]/'+Q('float_array')).text,sep=' ').reshape(-1,3)
        points=np.column_stack([points,np.ones(len(points))])
        shape=skin.find(Q('bind_shape_matrix'))
        if shape is not None:points=points@np.fromstring(shape.text,sep=' ').reshape(4,4).T
        arrays={node.get('id'):node for node in skin.findall(Q('source'))}
        joints=skin.find(Q('joints'))
        order=arrays[joints.find(Q('input')+'[@semantic="JOINT"]').get('source')[1:]].find(Q('Name_array')).text.split()
        inverse=np.fromstring(arrays[joints.find(Q('input')+'[@semantic="INV_BIND_MATRIX"]').get('source')[1:]].find(Q('float_array')).text,sep=' ').reshape(-1,4,4)
        vw=skin.find(Q('vertex_weights'));weights=np.fromstring(arrays[vw.find(Q('input')+'[@semantic="WEIGHT"]').get('source')[1:]].find(Q('float_array')).text,sep=' ')
        counts=np.fromstring(vw.find(Q('vcount')).text,sep=' ',dtype=int)
        pairs=np.fromstring(vw.find(Q('v')).text,sep=' ',dtype=int).reshape(-1,2)
        vertices=np.repeat(np.arange(len(points)),counts)
        assert len(vertices)==len(pairs)and len(points)==len(counts)
        for pose in poses:
            transforms=pose[[names[name]for name in order]]@inverse
            contributions=np.einsum('nij,nj->ni',transforms[pairs[:,0]],points[vertices])*weights[pairs[:,1],None]
            result=np.zeros_like(points);np.add.at(result,vertices,contributions)
            yield result[:,:3]

def add_bounds(doc,lo,hi):
    name='hotw_character_cull_bounds'
    def el(parent,tag,text=None,**attributes):
        child=E.SubElement(parent,Q(tag),{k:str(v)for k,v in attributes.items()});child.text=text;return child
    geometry=E.Element(Q('geometry'),id=name,name='bounds');mesh=el(geometry,'mesh')
    corners=[[float((hi if i&(1<<axis)else lo)[axis])for axis in range(3)]for i in range(8)]
    source=el(mesh,'source',id=name+'_corners')
    el(source,'float_array',' '.join(format(v,'.9g')for corner in corners for v in corner),id=name+'_array',count=24)
    accessor=el(el(source,'technique_common'),'accessor',source='#'+name+'_array',count=8,stride=3)
    for axis in 'XYZ':el(accessor,'param',name=axis,type='float')
    el(el(mesh,'vertices',id=name+'_vertices'),'input',semantic='POSITION',source='#'+name+'_corners')
    triangles=el(mesh,'triangles',count=12);el(triangles,'input',semantic='VERTEX',source='#'+name+'_vertices',offset=0)
    el(triangles,'p','0 2 3 0 3 1 4 5 7 4 7 6 0 1 5 0 5 4 2 6 7 2 7 3 0 4 6 0 6 2 1 3 7 1 7 5')
    node=E.Element(Q('node'),id=name+'_node',name='bounds');el(node,'instance_geometry',url='#'+name)
    return geometry,node

def author(entry,profile,poses):
    path=MOD/entry['model'].lstrip('/');text=path.read_text();doc=E.fromstring(text)
    if doc.find('.//'+Q('node')+'[@name="bounds"]')is not None:return None
    lo,hi=np.zeros(3),np.zeros(3)
    for surface in surfaces(doc,profile,poses):lo=np.minimum(lo,surface.min(0));hi=np.maximum(hi,surface.max(0))
    lo=np.minimum(lo,lo*1.5)-.15;hi=np.maximum(hi,hi*1.5)+.15
    # This measured envelope also covers the default driver's supported size range.
    baseline=json.loads((MOD/'hotw/humanoid/fullbody.json').read_text())['cullingBounds']
    lo=np.minimum(lo,baseline['min']);hi=np.maximum(hi,baseline['max'])
    geometry,node=add_bounds(doc,lo,hi)
    encode=lambda item:E.tostring(item,encoding='unicode').replace(' xmlns="http://www.collada.org/2005/11/COLLADASchema"','')
    assert text.count('</library_geometries>')==text.count('</visual_scene>')==1
    updated=text.replace('</library_geometries>',encode(geometry)+'</library_geometries>').replace('</visual_scene>',encode(node)+'</visual_scene>')
    # The original text is retained verbatim apart from the two helper insertions.
    assert updated.replace(encode(geometry),'').replace(encode(node),'')==text
    path.write_text(updated,encoding='utf-8',newline='\n')
    metadata=MOD/entry['meshes'].lstrip('/');info=json.loads(metadata.read_text())
    bounds={'min':lo.tolist(),'max':hi.tolist(),'maxSize':1.5,'paddingMetres':.15,'helper':'bounds','rendered':False,'sampledPoses':len(poses),'surfaces':['shared seated motion samples']}
    info['cullingBounds']=bounds;metadata.write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
    return {'character':entry['id'],'bounds':bounds,'renderedDataUnchanged':True,'beforeSha256':hashlib.sha256(text.encode()).hexdigest(),'afterSha256':hashlib.sha256(updated.encode()).hexdigest()}

def main():
    profile,poses=sampled_poses()
    evidence=ROOT/'Source/experiments/character-culling';evidence.mkdir(parents=True,exist_ok=True)
    record=evidence/'authored-bounds.json'
    previous={r['character']:r for r in json.loads(record.read_text())}if record.exists()else{}
    report=[]
    for entry in json.loads((MOD/'hotw/characters.json').read_text())['characters']:
        result=author(entry,profile,poses)
        if result:report.append(result);print('BOUNDS',entry['id'],flush=True)
        elif entry['id']in previous:report.append(previous[entry['id']])
    (evidence/'authored-bounds.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
