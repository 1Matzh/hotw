# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Index paddle face selections; vehicle geometry is read locally at runtime."""
from pathlib import Path
from zipfile import ZipFile
import copy,json,xml.etree.ElementTree as E
import numpy as np
from inspect_paddle_meshes import geometry,components,Q

ROOT=Path(__file__).resolve().parents[1]
GAME=Path('G:/SteamLibrary/steamapps/common/BeamNG.drive/content/vehicles')
SOURCES=[('etk800','vehicles/etk800/etk800.dae','etk800_paddles',None),
 ('etkc','vehicles/etkc/etkc.dae','etkc_paddles',None),
 ('sbr','vehicles/sbr/sbr.dae','sbr_steer_paddles',78),
 ('sbr','vehicles/sbr/sbr.dae','sbr_steer_paddles2',78),
 ('scintilla','vehicles/scintilla/scintilla.dae','scintilla_steering_wheel',139),
 ('sunburst2','vehicles/sunburst2/sunburst2.dae','sunburst2_paddles',None),
 ('vivace','vehicles/vivace/vivace.dae','vivace_paddles',None),
 ('vivace','vehicles/vivace/ardente/ardente.dae','ardente_paddles',None),
 ('common','vehicles/common/racinginterior/steeringwheel/racingwheel.dae','steeringwheel_modern_race_01_paddles',None)]

def main():
    catalog={};sources={};cache={}
    for archive,path,name,component_count in SOURCES:
        if path not in cache:
            with ZipFile(GAME/(archive+'.zip'))as z:cache[path]=E.fromstring(z.read(path))
        doc=cache[path];found=geometry(doc,name)
        if not found:raise ValueError('Missing paddle source '+name)
        node,geo,transform=found
        parts,parents,find=components(geo,transform)
        paddles=[p for p in parts if component_count is None or p['count']==component_count]
        assert len(paddles)==2,(name,[(p['count'],p['center'])for p in parts])
        paddles.sort(key=lambda p:p['center'][0])
        roots={'R':paddles[0]['root'],'L':paddles[1]['root']}
        selections={side:[]for side in ('R','L','wheel')}
        primitives=[]
        for primitive in geo.find(Q('mesh')).findall(Q('triangles')):
            inputs=primitive.findall(Q('input'));stride=max(int(i.get('offset','0'))for i in inputs)+1
            vi=int(primitive.find(Q('input')+'[@semantic="VERTEX"]').get('offset','0'))
            entries=np.fromstring(primitive.find(Q('p')).text,sep=' ',dtype=int).reshape(-1,3,stride)
            masks={side:[]for side in selections}
            for i,triangle in enumerate(entries):
                root=find(int(triangle[0,vi]));side=next((s for s,r in roots.items()if r==root),'wheel')
                assert all(find(int(v))==root for v in triangle[:,vi])
                masks[side].append(i+1)
            for side in selections:selections[side].append(masks[side])
            primitives.append({'count':len(entries),'stride':stride})
        has_wheel=any(selections['wheel'])
        assert has_wheel==(component_count is not None)
        instance=copy.deepcopy(node.find(Q('instance_geometry')))
        for item in instance.iter():item.tag=item.tag.split('}')[-1]
        materials=[]
        targets={i.get('target')[1:]for i in instance.iter('instance_material')}
        for mat in doc.iter(Q('material')):
            if mat.get('id')in targets:materials.append({'id':mat.get('id'),'name':mat.get('name',mat.get('id'))})
        position=geo.find(Q('mesh')+'/'+Q('source')+'/'+Q('float_array'))
        catalog[name]={'path':'/'+path,'geometry':geo.get('id'),'transform':[round(float(v),10)for v in transform.ravel()],
                       'instance':E.tostring(instance,encoding='unicode'),'materials':materials,'primitives':primitives,
                       'selections':selections,'wheel':has_wheel,'positionCount':int(position.get('count'))}
        sources[name]={'rightVertices':paddles[0]['count'],'leftVertices':paddles[1]['count'],
                       'triangles':sum(p['count']for p in primitives),'wheelRetained':has_wheel}
    output=ROOT/'mod/hotw/paddleCatalog.json'
    output.write_text(json.dumps({'schema':1,'meshes':catalog},separators=(',',':')),encoding='utf-8')
    folder=ROOT/'experiments/paddle-props';folder.mkdir(parents=True,exist_ok=True)
    (folder/'catalog-report.json').write_text(json.dumps(sources,indent=2),encoding='utf-8')
    print('Indexed',len(catalog),'paddle assemblies; catalog bytes',output.stat().st_size)
if __name__=='__main__':main()
