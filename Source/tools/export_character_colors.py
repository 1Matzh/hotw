# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Author material domains; shared atlases are isolated by material, not filename."""
from pathlib import Path
import json
from PIL import Image

root=Path(__file__).resolve().parents[1]/'mod'
# Unlisted materials (eyes, teeth and transparent face overlays) stay original.
domains={
 'ada': {'clothing':[0,1,2,3,10],'skin':[4,6,8,9]},
 'brian': {'clothing':[0],'skin':[1,3,4,5]},
 'dummy_robot': {'clothing':[0,1],'skin':[]},
 'james_bond': {'clothing':[0],'skin':[1,3]},
 'rinoa': {'clothing':[1,2,6,13,14,15,16,17,19,20],'skin':[0,3,4,8,9,10,11,12,18]},
 't-800': {'clothing':[0,1,4,5],'skin':[]},
 'senna': {'clothing':list(range(7)),'skin':[7,8]},
 'robocop': {'clothing':[i for i in range(23) if i not in (14,20)],'skin':[14]},
}
result={'schema':1,'characters':{}}
catalog=json.loads((root/'hotw/characters.json').read_text())['characters']
for char in catalog:
 mats=json.loads((root/char['materials'].lstrip('/')).read_text())
 groups={}
 if char['id']=='default':
  mats.update(json.loads((root/'hotw/main.materials.json').read_text()))
  groups={**{f'hotw_full_{i}':'clothing' for i in range(5)},'hotw_full_5':'skin','hotw_sleeves':'clothing','hotw_gloves':'clothing'}
 else:
  for group,indices in domains[char['id']].items():
   for i in indices:groups[f"hotw_character_{char['id'].replace('-','_')}_{i}"]=group
 entries=[]
 for name,group in sorted(groups.items()):
  stage=mats[name]['Stages'][0];field='baseColorMap' if 'baseColorMap'in stage else 'diffuseMap'
  source=stage[field];decode=source
  if source.endswith('.dds'):
   decode=source[:-4]+'_color.png'
   Image.open(root/source.lstrip('/')).convert('RGBA').save(root/decode.lstrip('/'),optimize=True)
  entries.append({'material':name,'group':group,'map':source,'source':decode,'field':field})
 result['characters'][char['id']]=entries
target=root/'hotw/characterColors.json'
target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('Prepared independent clothing/skin domains for',len(result['characters']),'characters.')
