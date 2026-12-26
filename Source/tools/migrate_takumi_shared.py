# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Include the additional catalog character in the shared humanoid conversion."""
from pathlib import Path
import json,shutil
from PIL import Image
import migrate_character_skeleton as migration
from prepare_humanoid_assets import encode_dds
ROOT=Path(__file__).resolve().parents[2];MOD=ROOT/'Source/mod';SOURCE=ROOT/'Source/experiments/takumi-catalog-publish/characters/takumi'
TARGET=MOD/'hotw/characters/takumi';WORK=ROOT/'temp/skeleton-migration';WORK.mkdir(parents=True,exist_ok=True)
shutil.copytree(SOURCE,TARGET,dirs_exist_ok=True)
metadata=json.loads((SOURCE/'character.json').read_text())
entry={**metadata,'model':'/hotw/characters/takumi/fullbody.xml','meshes':'/hotw/characters/takumi/fullbody.json','feet':'/hotw/characters/takumi/feet.json','materials':'/hotw/characters/takumi/materials.json','thumbnail':'/ui/ui-vue/mods/hotw/assets/characters/takumi.png'}
catalog_path=MOD/'hotw/characters.json';catalog=json.loads(catalog_path.read_text());catalog['characters']=[c for c in catalog['characters']if c['id']!='takumi']+[entry];catalog_path.write_text(json.dumps(catalog,indent=2)+'\n')
shutil.copy2(SOURCE/'thumbnail.png',MOD/entry['thumbnail'].lstrip('/'))
shutil.copy2(MOD/'hotw/humanoid/rig.json',WORK/'profile.json')
original=migration.original
def source(relative):
    prefix='hotw/characters/takumi/'
    if relative.startswith(prefix):return(SOURCE/relative[len(prefix):]).read_bytes()
    if relative=='hotw/characters.json':
        data=json.loads(original(relative));data['characters'].append(entry);return json.dumps(data).encode()
    return original(relative)
migration.original=source;migration.meshes()
colors_path=MOD/'hotw/characterColors.json';colors=json.loads(colors_path.read_text());colors['characters']['takumi']=json.loads((SOURCE/'colors.json').read_text());colors_path.write_text(json.dumps(colors,indent=2)+'\n')
for path in TARGET.rglob('*.png'):
    if path.name=='thumbnail.png':continue
    kind='normal'if '.normal.'in path.name else'color'
    image=Image.open(path).convert('RGB'if kind=='normal'else'RGBA')
    if max(image.size)>2048:image.thumbnail((2048,2048),Image.Resampling.LANCZOS);image.save(path,optimize=True)
    encode_dds(path.with_suffix('.dds'),image,kind)
print('Takumi migrated and textures cooked',flush=True)
