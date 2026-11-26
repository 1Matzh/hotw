# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Seated bounds cover motion samples while preserving every rendered byte."""
from pathlib import Path
import hashlib,json,re,sys,xml.etree.ElementTree as E
import numpy as np
ROOT=Path(__file__).resolve().parents[2];MOD=ROOT/'Source/mod';sys.path.insert(0,str(ROOT/'Source/tools'))
from author_character_bounds import sampled_poses,surfaces,Q
profile,poses=sampled_poses();report=json.loads((ROOT/'Source/experiments/character-culling/authored-bounds.json').read_text());records={r['character']:r for r in report}
checks=0
for c in json.loads((MOD/'hotw/characters.json').read_text())['characters']:
 text=(MOD/c['model'].lstrip('/')).read_text();doc=E.fromstring(text);helper=doc.find('.//'+Q('node')+'[@name="bounds"]')
 assert helper is not None and helper.find(Q('instance_controller'))is None,c['id']
 info=json.loads((MOD/c['meshes'].lstrip('/')).read_text());bounds=info['cullingBounds'];assert bounds['rendered']is False
 assert not any(m['name']=='bounds'for m in info['meshes'])
 if c['id']=='default':continue
 lo,hi=np.array(bounds['min']),np.array(bounds['max'])
 for surface in surfaces(doc,profile,poses):
  for scale in (.5,1,1.5):
   assert np.all(surface*scale>=lo-1e-7)and np.all(surface*scale<=hi+1e-7),c['id']
   checks+=1
 for tag,name in [('geometry','hotw_character_cull_bounds'),('node','hotw_character_cull_bounds_node')]:
  text,count=re.subn('<'+tag+' id="'+name+'".*?</'+tag+'>','',text,flags=re.S);assert count==1
 assert hashlib.sha256(text.encode()).hexdigest()==records[c['id']]['beforeSha256'],'Rendered data changed: '+c['id']
print('PASS: all 10 models have invisible culling helpers;',checks,'posed surfaces/scales contained; all 9 community skins, meshes, UVs, materials and clocks byte-identical after removing helpers.')
