# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Collect only the exact character texture DDS files cooked by BeamNG."""
from pathlib import Path
import argparse
import json
import shutil
import struct
from PIL import Image

root=Path(__file__).resolve().parents[1]
mod=root/'mod'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('userfolder',type=Path)
args=parser.parse_args()
catalog=json.loads((mod/'hotw/characters.json').read_text())['characters']
paths={mod/c['materials'].lstrip('/')for c in catalog}|{mod/'hotw/main.materials.json'}
textures=set()
for path in paths:
    for material in json.loads(path.read_text()).values():
        for stage in material.get('Stages',[]):
            for field,value in stage.items():
                if field.endswith('Map')and isinstance(value,str)and value.endswith('.png'):
                    textures.add(value.lstrip('/'))
missing=[];copied=[]
for ref in sorted(textures):
    relative=Path(ref).with_suffix('.dds')
    source=args.userfolder/'temp'/relative
    if not source.is_file():
        missing.append(ref)
        continue
    data=source.read_bytes();assert data[:4]==b'DDS ',source
    height,width=struct.unpack_from('<II',data,12)
    if Image.open(mod/ref).size!=(width,height):
        missing.append(ref+' (stale DDS dimensions)')
        continue
    target=mod/relative
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(source,target)
    copied.append(relative.as_posix())
manifest=sorted(p.relative_to(mod).as_posix()for p in mod.rglob('*')if p.is_file())
(root/'package-files.txt').write_text('\n'.join(manifest)+'\n',encoding='utf-8')
print(json.dumps({'copied':len(copied),'missing':missing},indent=2))
