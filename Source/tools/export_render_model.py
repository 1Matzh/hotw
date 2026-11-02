# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Offline Collada export of the calibrated neutral pose; no runtime polygon uploads."""
import json
import xml.etree.ElementTree as E
from pathlib import Path
root=Path(__file__).resolve().parents[1]
cache=json.loads((root/'experiments/ac_driver/ac_preview.json').read_text())
index=cache['angles_deg'].index(0)
ns='http://www.collada.org/2005/11/COLLADASchema'
E.register_namespace('',ns)
def el(parent,tag,text=None,**attrs):
    node=E.SubElement(parent,'{'+ns+'}'+tag,attrs)
    if text is not None: node.text=str(text)
    return node
doc=E.Element('{'+ns+'}COLLADA',version='1.4.1')
asset=el(doc,'asset'); el(asset,'created','2026-09-23T00:00:00Z'); el(asset,'modified','2026-09-23T00:00:00Z')
el(asset,'unit',name='meter',meter='1'); el(asset,'up_axis','Z_UP')
effects=el(doc,'library_effects'); materials=el(doc,'library_materials')
names=['hotw_gloves','hotw_sleeves']
for name in names:
    effect=el(effects,'effect',id=name+'-fx')
    profile=el(effect,'profile_COMMON'); tech=el(profile,'technique',sid='common')
    phong=el(tech,'phong'); el(el(phong,'diffuse'),'color','1 1 1 1')
    mat=el(materials,'material',id=name,name=name); el(mat,'instance_effect',url='#'+name+'-fx')
geos=el(doc,'library_geometries'); geo=el(geos,'geometry',id='arms',name='arms'); mesh=el(geo,'mesh')
def source(name,values,stride,params):
    node=el(mesh,'source',id=name); el(node,'float_array',' '.join(f'{v:.8g}' for v in values),id=name+'-array',count=str(len(values)))
    access=el(el(node,'technique_common'),'accessor',source='#'+name+'-array',count=str(len(values)//stride),stride=str(stride))
    for p in params: el(access,'param',name=p,type='float')
def convert(values):
    return [v for i in range(0,len(values),3) for v in (values[i],-values[i+2],values[i+1])]
source('positions',convert(cache['frames'][index]),3,['X','Y','Z'])
source('normals',convert(cache['normals'][index]),3,['X','Y','Z'])
source('uvs',[v for uv in cache['uvs'] for v in uv],2,['S','T'])
el(el(mesh,'vertices',id='vertices'),'input',semantic='POSITION',source='#positions')
seen=set(); removed=0
for material,name in enumerate(names):
    indices=[]
    for i in range(0,len(cache['triangles']),3):
        if cache['materials'][i//3]!=material: continue
        ids=cache['triangles'][i:i+3]
        key=tuple(sorted(ids))
        if key in seen: removed+=1; continue
        seen.add(key)
        for j,v in enumerate(ids): indices.extend([v-1,v-1,i+j])
    tri=el(mesh,'triangles',count=str(len(indices)//9),material=name)
    for semantic,src,offset in [('VERTEX','vertices',0),('NORMAL','normals',1),('TEXCOORD','uvs',2)]:
        attrs=dict(semantic=semantic,source='#'+src,offset=str(offset))
        if semantic=='TEXCOORD': attrs['set']='0'
        el(tri,'input',**attrs)
    el(tri,'p',' '.join(map(str,indices)))
scene=el(el(doc,'library_visual_scenes'),'visual_scene',id='Scene',name='Scene')
node=el(scene,'node',id='armsNode',name='arms')
inst=el(node,'instance_geometry',url='#arms')
tech=el(el(inst,'bind_material'),'technique_common')
for name in names: el(tech,'instance_material',symbol=name,target='#'+name)
el(el(doc,'scene'),'instance_visual_scene',url='#Scene')
output=root/'mod/hotw/arms_neutral.dae'
E.ElementTree(doc).write(output,encoding='utf-8',xml_declaration=True)
(root/'mod/hotw/model.json').write_text(json.dumps({'radius_m':cache['radius_m'],'shape':'/hotw/arms_neutral.dae','mode':'neutral render validation'}))
print('Exported',output,'triangles',len(seen),'duplicate faces removed',removed)
