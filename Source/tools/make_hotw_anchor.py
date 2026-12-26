# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""A hidden prop anchor without any driver geometry or textures."""
from pathlib import Path
import json,xml.etree.ElementTree as E
MOD=Path(__file__).resolve().parents[1]/'mod'
NS='http://www.collada.org/2005/11/COLLADASchema';E.register_namespace('',NS)
def el(p,tag,text=None,**attrs):
 n=E.SubElement(p,'{'+NS+'}'+tag,{k:str(v)for k,v in attrs.items()});n.text=text;return n
doc=E.Element('{'+NS+'}COLLADA',version='1.4.1');asset=el(doc,'asset');el(asset,'unit',name='meter',meter=1);el(asset,'up_axis','Z_UP')
fx=el(el(doc,'library_effects'),'effect',id='hotw_anchor_fx');el(el(el(el(fx,'profile_COMMON'),'technique',sid='common'),'phong'),'diffuse')
mat=el(el(doc,'library_materials'),'material',id='hotw_anchor',name='hotw_anchor');el(mat,'instance_effect',url='#hotw_anchor_fx')
geo=el(el(doc,'library_geometries'),'geometry',id='hotw_arms_prop',name='hotw_arms_prop');mesh=el(geo,'mesh');source=el(mesh,'source',id='anchor_positions');el(source,'float_array','0 0 0 0.00001 0 0 0 0 0.00001',id='anchor_positions_array',count=9)
access=el(el(source,'technique_common'),'accessor',source='#anchor_positions_array',stride=3,count=3)
for axis in 'XYZ':el(access,'param',name=axis,type='float')
el(el(mesh,'vertices',id='anchor_vertices'),'input',semantic='POSITION',source='#anchor_positions');tri=el(mesh,'triangles',count=1,material='hotw_anchor');el(tri,'input',semantic='VERTEX',source='#anchor_vertices',offset=0);el(tri,'p','0 1 2')
visual=el(el(doc,'library_visual_scenes'),'visual_scene',id='Scene');node=el(visual,'node',id='anchor',name='hotw_arms_prop');instance=el(node,'instance_geometry',url='#hotw_arms_prop');el(el(el(instance,'bind_material'),'technique_common'),'instance_material',symbol='hotw_anchor',target='#hotw_anchor');el(el(doc,'scene'),'instance_visual_scene',url='#Scene')
E.ElementTree(doc).write(MOD/'hotw/anchor.dae',encoding='utf-8',xml_declaration=True)
(MOD/'hotw/anchor.materials.json').write_text(json.dumps({'hotw_anchor':{'class':'Material','name':'hotw_anchor','mapTo':'hotw_anchor','version':1.5,'translucent':True,'translucentBlendOp':'Lerp','castShadows':False,'Stages':[{'baseColorFactor':[0,0,0,0],'opacityFactor':0}]}},indent=2)+'\n')
