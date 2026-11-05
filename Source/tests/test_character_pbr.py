# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Release materials: real maps, alpha cutouts, metal/skin and source mappings."""
from pathlib import Path
from zipfile import ZipFile
import json
import struct
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1];mod=root/'mod'
catalog=json.loads((mod/'hotw/characters.json').read_text())['characters']
assert len(catalog)==9
skin={'default':{5},'ada':{4,9},'brian':{1,3,4,5},'james_bond':{1,3},'rinoa':{0,3,18},'senna':{7},'robocop':{14}}
for char in catalog:
 mats=json.loads((mod/char['materials'].lstrip('/')).read_text())
 legacy=json.loads((root/'assets/character_materials_legacy'/(char['id']+'.json')).read_text())
 assert mats.keys()==legacy.keys()
 for name,mat in mats.items():
  is_skin=int(name.rsplit('_',1)[-1])in skin.get(char['id'],set())
  is_classic=is_skin or(char['id']=='senna'and name.endswith('_8'))
  assert mat['version']==(1 if is_classic else 1.5)and mat['mapTo']==name
  stage=mat['Stages'][0];color='diffuseMap'if is_classic else'baseColorMap'
  assert color in stage
  if is_classic:
   assert 'baseColorMap'not in stage and stage['specular']==[.03,.03,.03,1]
   assert mat['castShadows']is True and mat['dynamicCubemap']is False
   assert stage['diffuseMap']==legacy[name]['Stages'][0]['diffuseMap']
   assert not any(k in stage for k in ('metallicMap','roughnessMap','metallicFactor','clearCoatFactor'))
   entries=json.loads((mod/'hotw/characterColors.json').read_text())['characters'][char['id']]
   entry=next(e for e in entries if e['material']==name)
   assert entry['field']=='diffuseMap'and entry['map']==stage['diffuseMap'],'Skin color reset switched to PBR'
  else:assert 0<=stage['metallicFactor']<=1 and 0<=stage['roughnessFactor']<=1
  for field,path in stage.items():
   if field.endswith('Map'):
    texture=mod/path.lstrip('/');assert texture.is_file(),path
    width,height=Image.open(texture).size
    assert width>=16 and height>=16 and not width&(width-1)and not height&(height-1),path
    data=texture.with_suffix('.dds').read_bytes();assert data[:4]==b'DDS ',path
    assert struct.unpack_from('<II',data,12)==(height,width),path
  pixels=Image.open(mod/stage[color].lstrip('/')).convert('RGBA')
  if mat.get('alphaTest')and 'opacityMap'in stage:
   np.testing.assert_array_equal(np.array(Image.open(mod/stage['opacityMap'].lstrip('/'))),np.array(pixels)[:,:,3])
  if char['id']=='t-800':
   index=int(name.rsplit('_',1)[-1]);assert stage['roughnessFactor']==.2
   if index!=3:assert stage['metallicFactor']==1 and 'ambientOcclusionMap'in stage
   else:
    emission=np.array(Image.open(mod/stage['emissiveMap'].lstrip('/')))
    assert 0<np.count_nonzero(emission[:,:,0])/emission.shape[0]/emission.shape[1]<.1
    assert not emission[:,:,1:].any()and stage['emissiveIntensityNits']>0
  if char['id']=='robocop'and name.endswith('_20'):assert stage['metallicFactor']==0
  if char['id']=='robocop'and int(name.rsplit('_',1)[-1])in {0,1}:
   assert stage['metallicFactor']==.8 and stage['roughnessFactor']==.5 and stage['baseColorFactor']==[3,3,3,1]
   glove=np.asarray(Image.open(mod/stage['baseColorMap'].lstrip('/')).convert('RGB'))
   assert glove.min()>=86 and glove.max()<=159,'Glove atlas regained near-black baked reflections'
   assert np.array_equal(glove[:,:,0],glove[:,:,1])and np.array_equal(glove[:,:,1],glove[:,:,2]),'Colored highlights were baked back into the glove'
   entries=json.loads((mod/'hotw/characterColors.json').read_text())['characters']['robocop']
   entry=next(e for e in entries if e['material']==name)
   assert entry['map']==entry['source']==stage['baseColorMap'],'Color reset would restore the dark glove atlas'
  if char['id']=='senna'and not is_classic:assert stage['metallicFactor']==0
  if char['id']=='senna'and int(name.rsplit('_',1)[-1])<7:
   assert mat['alphaTest']is False and 'opacityMap'not in stage,'Opaque Senna outfit was cut out'
  if char['id']=='rinoa'and name.endswith('_12'):
   assert stage['opacityFactor']==0,'Coplanar reflection shell still z-fights with hair'
  if char['id']=='ada'and name.endswith('_5'):
   assert mat['alphaTest']and stage['opacityFactor']==0,'Transparent mouth overlay became opaque'
with ZipFile(root.parent/'Dist'/('hotw-'+json.loads((root/'mod/mod_info/handsonthewheel/info.json').read_text())['version']+'.zip'))as z:
 assert not any('/video/'in n or 'hotwVideo'in n for n in z.namelist())
print('PASS: 9 characters with classic skin/PBR surfaces, actual maps/alpha, Terminator metal/eye mask, protected skin, source mappings and normal release package.')
